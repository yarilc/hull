"""Reference tests for tools/verify-published-release.py with a fake gh."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import PROFILE, test_setting  # noqa: E402
from test_release_packaging import (archive_files, build_synthetic_repo, packager, second_product_files,
                                     write_archive_pair, write_combined_checksums)  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL = REPO_ROOT / 'tools/verify-published-release.py'
COMMIT = 'c' * 40

FAKE_GH = '''#!PYTHON
"""Fake gh: serves releases from $FAKE_GH_ROOT/<repo>/ and logs every call."""
import json, os, shutil, sys
from pathlib import Path
root = Path(os.environ['FAKE_GH_ROOT'])
args = sys.argv[1:]
with (root / 'calls.log').open('a') as log:
    log.write(json.dumps(args) + '\\n')
def repo():
    return Path(root / args[args.index('--repo') + 1].split('/', 1)[1])
if args[:2] == ['release', 'view']:
    assets = [{'name': p.name} for p in sorted((repo() / 'assets').iterdir())]
    print(json.dumps({'url': 'https://github.example/release', 'tagName': args[2], 'assets': assets}))
elif args[:2] == ['release', 'download']:
    target = Path(args[args.index('--dir') + 1])
    for path in (repo() / 'assets').iterdir():
        shutil.copyfile(path, target / path.name)
elif args[0] == 'api':
    if '--jq' in args:
        print(os.environ.get('FAKE_GH_CANONICAL', args[1].split('/', 1)[1]))
    elif '/git/ref/tags/' in args[1]:
        print(json.dumps({'object': {'type': 'tag', 'sha': 't' * 40}}))
    else:
        print(json.dumps({'object': {'type': 'commit', 'sha': 'COMMIT'}}))
elif args[:2] == ['attestation', 'verify']:
    if (repo() / 'attestation-fails').exists():
        print('no matching attestation', file=sys.stderr)
        sys.exit(1)
    print('verified')
else:
    print('unexpected call', args, file=sys.stderr)
    sys.exit(2)
'''


def load_tool():
    spec = importlib.util.spec_from_file_location('hull_verify_published_release', TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VerifyPublishedReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='hull-published-', dir=test_setting('TEST_TMPDIR'))
        base = Path(cls.tmp.name)
        repo = build_synthetic_repo(base)
        result = packager.package_release(repo, base / 'valid', tag='v1.0.0', source_date_epoch=1700000123)
        cls.files = archive_files(result['tarball'])
        cls.product = PROFILE.name

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.case = Path(tempfile.mkdtemp(prefix='case-', dir=self.tmp.name))
        self.gh_root = self.case / 'github'
        self.gh_root.mkdir()
        self.bin = self.case / 'bin'
        self.bin.mkdir()
        gh = self.bin / 'gh'
        gh.write_text(FAKE_GH.replace('PYTHON', sys.executable).replace('COMMIT', COMMIT))
        gh.chmod(0o755)
        self.marker = self.case / 'entry-ran'

    def publish(self, repo, files, *, extra_asset=False, missing_zip=False, attestation_fails=False):
        assets = self.gh_root / repo / 'assets'
        tarball, zipball = write_archive_pair(assets, f'{repo}-v1.0.0', files)
        if extra_asset:
            (assets / 'notes.txt').write_text('extra\n')
        if missing_zip:
            zipball.unlink()
        if attestation_fails:
            (self.gh_root / repo / 'attestation-fails').touch()
        return assets

    def run_tool(self, *args, path=None):
        env = {**os.environ, 'FAKE_GH_ROOT': str(self.gh_root),
               'PATH': path if path is not None else f'{self.bin}{os.pathsep}{os.environ.get("PATH", "")}'}
        owner_args = [] if '--repo' in args else ['--owner', 'example']
        return subprocess.run([sys.executable, '-I', '-B', str(TOOL), *owner_args, '--dest',
                               str(self.case / 'dest'), *args], capture_output=True, text=True, env=env,
                              cwd=self.case, check=False)

    def calls(self):
        log = self.gh_root / 'calls.log'
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def marked_entry(self):
        """Product files whose entry script leaves a marker when it runs."""
        entry = f'#!/bin/bash\ntouch {self.marker}\necho "{self.product} 1.0.0"\n'.encode()
        return {**self.files, PROFILE.wrapper: (0o755, entry)}

    def test_valid_product_release(self):
        self.publish(self.product, self.files)
        run = self.run_tool('--kit', 'v1.0.0', self.product)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn(f'example/{self.product} v1.0.0: OK', run.stdout)
        self.assertIn('formats identical, nothing run', run.stdout)
        self.assertIn(f'tag commit {COMMIT}', run.stdout)
        self.assertIn('release https://github.example/release', run.stdout)
        attestations = [call for call in self.calls() if call[:2] == ['attestation', 'verify']]
        self.assertEqual(len(attestations), 2)
        for call in attestations:
            self.assertEqual(call[call.index('--signer-workflow') + 1],
                             f'example/{self.product}/.github/workflows/release.yml')
            self.assertEqual(call[call.index('--repo') + 1], f'example/{self.product}')
        self.assertEqual(sorted(p.name for p in (self.case / 'dest' / self.product).iterdir()),
                         ['SHA256SUMS', f'{self.product}-v1.0.0.tar.gz', f'{self.product}-v1.0.0.zip'])

    def test_kit_release_runs_nothing(self):
        files = {rel: value for rel, value in self.marked_entry().items()}
        self.publish('sample-toolchain', files)
        run = self.run_tool('--kit', 'v1.0.0', 'sample-toolchain')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn('formats identical, nothing run', run.stdout)
        self.assertFalse(self.marker.exists())

    def test_failures_name_repository_and_check(self):
        cases = {
            'extra': ({'extra_asset': True}, 'assets: missing none; unexpected notes.txt'),
            'missing': ({'missing_zip': True}, f'assets: missing {self.product}-v1.0.0.zip'),
            'attestation': ({'attestation_fails': True}, 'no matching attestation'),
        }
        for label, (options, message) in cases.items():
            with self.subTest(label=label):
                shutil.rmtree(self.gh_root)
                self.gh_root.mkdir()
                shutil.rmtree(self.case / 'dest', ignore_errors=True)
                self.publish(self.product, self.marked_entry(), **options)
                run = self.run_tool('--kit', 'v1.0.0', self.product)
                self.assertEqual(run.returncode, 1, run.stdout)
                self.assertIn(f'example/{self.product} v1.0.0: FAILED', run.stdout)
                self.assertIn(message, run.stdout)
                self.assertIn(f'FAILED: {self.product}', run.stderr)
                self.assertFalse(self.marker.exists(), 'an archive file ran before its checks passed')

    def test_checksum_mismatch_fails_before_attestation(self):
        assets = self.publish(self.product, self.marked_entry())
        with (assets / f'{self.product}-v1.0.0.tar.gz').open('ab') as handle:
            handle.write(b'tampered')
        run = self.run_tool('--kit', 'v1.0.0', self.product)
        self.assertEqual(run.returncode, 1)
        self.assertIn('checksums: ', run.stdout)
        self.assertIn('checksum does not match SHA256SUMS', run.stdout)
        self.assertFalse([call for call in self.calls() if call[0] == 'attestation'])
        self.assertFalse(self.marker.exists())

    def test_family_self_check_failure_names_product(self):
        names = self.publish_family('renamed')
        target = 'hull-amber' if 'hull-amber' in names else names[0]
        assets = self.gh_root / 'renamed' / 'assets'
        files = second_product_files(target, '1.0.0')
        broken = dict(files)
        broken[f'{target}.sh'] = (0o755,
            f'#!/bin/bash\nif [ "$1" = --hull-version ]; then echo "{target} 1.0.0"; else echo wrong; fi\n'.encode())
        write_archive_pair(assets, f'{target}-v1.0.0', broken)
        write_combined_checksums(assets)
        run = self.run_tool('--repo', 'example/renamed', 'v1.0.0')
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn('FAILED', run.stdout)
        self.assertIn('self-check:', run.stdout)
        self.assertIn(target, run.stdout)

    def publish_family(self, repo_name, *, missing=None, attestation_fails=False):
        names = packager.load_assembler(REPO_ROOT).list_products(REPO_ROOT)
        assets = self.gh_root / repo_name / 'assets'
        assets.mkdir(parents=True)
        for name in names:
            files = second_product_files(name, '1.0.0')
            write_archive_pair(assets, f'{name}-v1.0.0', files)
        write_combined_checksums(assets)
        if missing is not None:
            (assets / missing).unlink()
        if attestation_fails:
            (self.gh_root / repo_name / 'attestation-fails').touch()
        return names

    def test_family_release_verifies_all_products_and_resolves_slug(self):
        names = self.publish_family('renamed')
        env_extra = {'FAKE_GH_CANONICAL': 'example/renamed'}
        env = {**os.environ, 'FAKE_GH_ROOT': str(self.gh_root),
               'PATH': f'{self.bin}{os.pathsep}{os.environ.get("PATH", "")}', **env_extra}
        result = subprocess.run([sys.executable, '-I', '-B', str(TOOL), '--repo', 'example/old',
                                 '--dest', str(self.case / 'family-dest'), 'v1.0.0'],
                                capture_output=True, text=True, env=env, cwd=self.case, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Resolved repository: example/renamed', result.stdout)
        self.assertIn('example/renamed v1.0.0: OK', result.stdout)
        self.assertIn(f'{len(names)} products, self-check passed', result.stdout)
        attestations = [call for call in self.calls() if call[:2] == ['attestation', 'verify']]
        self.assertEqual(len(attestations), len(names) * 2)
        for call in attestations:
            self.assertEqual(call[call.index('--repo') + 1], 'example/renamed')
            self.assertEqual(call[call.index('--signer-workflow') + 1],
                             'example/renamed/.github/workflows/release.yml')
        assets = self.case / 'family-dest'
        self.assertEqual(len(list(assets.iterdir())), len(names) * 2 + 1)

    def test_family_missing_archive_names_product(self):
        self.publish_family('renamed', missing='hull-jade-v1.0.0.zip')
        result = self.run_tool('--repo', 'example/renamed', 'v1.0.0')
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn('FAILED', result.stdout)
        self.assertIn('hull-jade-v1.0.0.zip', result.stdout)
        self.assertFalse([call for call in self.calls() if call[0] == 'attestation'])

    def test_family_origin_slug_and_owner_defaults(self):
        tool = load_tool()
        checkout = self.case / 'origin-checkout'
        checkout.mkdir()
        subprocess.run(['git', 'init', '-q', str(checkout)], check=True)
        subprocess.run(['git', 'remote', 'add', 'origin', 'git@github.com:old/name.git'],
                       cwd=checkout, check=True)
        self.assertEqual(tool.origin_slug(checkout), 'old/name')
        self.assertEqual(tool.default_owner(checkout), 'old')

    def test_missing_gh(self):
        empty = self.case / 'empty-bin'
        empty.mkdir()
        run = self.run_tool('--kit', 'v1.0.0', self.product, path=str(empty))
        self.assertEqual(run.returncode, 2)
        self.assertIn('gh is required', run.stderr)

    def test_one_failure_still_verifies_the_others(self):
        self.publish('sample-toolchain', self.files, attestation_fails=True)
        self.publish(self.product, self.files)
        run = self.run_tool('--kit', 'v1.0.0', 'sample-toolchain', self.product)
        self.assertEqual(run.returncode, 1)
        self.assertIn('example/sample-toolchain v1.0.0: FAILED', run.stdout)
        self.assertIn(f'example/{self.product} v1.0.0: OK', run.stdout)
        self.assertIn('FAILED: sample-toolchain', run.stderr)

    def test_owner_defaults_to_the_origin_remote(self):
        tool = load_tool()
        checkout = self.case / 'checkout'
        checkout.mkdir()
        subprocess.run(['git', 'init', '-q', str(checkout)], check=True)
        for url, owner in (('git@github.com:someone/hull-core.git', 'someone'),
                           ('https://github.com/other/hull-core.git', 'other')):
            with self.subTest(url=url):
                subprocess.run(['git', 'remote', 'remove', 'origin'], cwd=checkout, capture_output=True)
                subprocess.run(['git', 'remote', 'add', 'origin', url], cwd=checkout, check=True)
                self.assertEqual(tool.default_owner(checkout), owner)
        subprocess.run(['git', 'remote', 'set-url', 'origin', 'https://example.invalid/x/y.git'], cwd=checkout,
                       check=True)
        with self.assertRaisesRegex(tool.VerifyError, 'use --owner'):
            tool.default_owner(checkout)


if __name__ == '__main__':
    unittest.main()
