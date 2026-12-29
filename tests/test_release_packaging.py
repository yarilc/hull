"""Shared unit tests for deterministic GitHub release packaging."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import PROFILE, ROOT, test_setting  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGER_PATH = REPO_ROOT / '.github/scripts/package_release.py'


def load_packager():
    spec = importlib.util.spec_from_file_location('hull_package_release', PACKAGER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


packager = load_packager()


def build_synthetic_repo(base, *, extra_files=None):
    """Create a self-contained synthetic checkout from the shared fixture root."""
    repo = base / 'repo'
    for sub in ('network', 'setup', 'launcher', 'agent', 'help', 'tests'):
        shutil.copytree(ROOT / sub, repo / sub, ignore=shutil.ignore_patterns('__pycache__', 'bin'))
    for top in ('Containerfile', '.containerignore'):
        if (ROOT / top).is_file():
            shutil.copyfile(ROOT / top, repo / top)
    shutil.copyfile(ROOT / PROFILE.wrapper, repo / PROFILE.wrapper)
    (repo / PROFILE.wrapper).chmod(0o755)
    (repo / f'{PROFILE.name}.ps1').write_text('# synthetic ps1\n', encoding='utf-8')
    (repo / 'VERSION').write_text('1.0.0\n', encoding='utf-8')
    (repo / 'LICENSE').write_text('MIT License\n', encoding='utf-8')
    (repo / 'README.md').write_text(
        f'# {PROFILE.name}\n\nSee [product guide](docs/product-guide.md) and '
        '[maintainer notes](docs/maintainer.md).\n', encoding='utf-8'
    )
    (repo / 'CHANGELOG.md').write_text(
        '# Changelog\n\n## [1.0.0] - 2026-12-07\n\n### Added\n\n- Initial 1.0.0 release.\n',
        encoding='utf-8',
    )
    (repo / 'docs/templates').mkdir(parents=True)
    (repo / 'docs/templates/README.md.tmpl').write_text('# template\n', encoding='utf-8')
    (repo / 'docs/linux.md').write_text('# Linux guide\n', encoding='utf-8')
    (repo / 'docs/product-guide.md').write_text(
        '# Product guide\n\nSee [maintainer notes](maintainer.md).\n', encoding='utf-8'
    )
    (repo / 'docs/maintainer.md').write_text('# Maintainer notes\n', encoding='utf-8')
    (repo / 'openspec/specs').mkdir(parents=True)
    (repo / 'openspec/specs/sample.md').write_text('# spec\n', encoding='utf-8')
    (repo / 'tools').mkdir()
    (repo / 'tools/helper.py').write_text('# tool\n', encoding='utf-8')
    (repo / '.github/workflows').mkdir(parents=True)
    (repo / '.github/workflows/ci.yml').write_text('name: CI\n', encoding='utf-8')
    for rel, content in (extra_files or {}).items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding='utf-8')
    return repo


def commit_source(repo):
    """Give the synthetic source tree a local commit and a GitHub origin."""
    subprocess.run(['git', 'init', '-q', str(repo)], check=True)
    subprocess.run(['git', 'remote', 'add', 'origin', 'https://github.com/example/project.git'], cwd=repo, check=True)
    subprocess.run(['git', 'add', '.'], cwd=repo, check=True)
    subprocess.run(['git', '-c', 'user.email=packaging@example.invalid', '-c', 'user.name=Packaging Test',
                    '-c', 'commit.gpgsign=false', 'commit', '-qm', 'fixture'], cwd=repo, check=True)
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True).strip()


def write_archive_pair(directory, stem, files, *, tar_extra=(), zip_extra=(), zip_files=None):
    """Write <stem>.tar.gz, <stem>.zip and SHA256SUMS from {relative path: (mode, bytes)}.

    tar_extra and zip_extra add raw members (TarInfo with data, or ZipInfo with data).
    zip_files replaces the ZIP's file set, to make the two formats differ.
    """
    directory.mkdir(parents=True, exist_ok=True)
    tar_path = directory / f'{stem}.tar.gz'
    zip_path = directory / f'{stem}.zip'
    with tarfile.open(tar_path, 'w:gz') as tar:
        for rel, (mode, data) in sorted(files.items()):
            info = tarfile.TarInfo(f'{stem}/{rel}')
            info.size, info.mode = len(data), mode
            tar.addfile(info, io.BytesIO(data))
        for info, data in tar_extra:
            tar.addfile(info, io.BytesIO(data) if data is not None else None)
    with zipfile.ZipFile(zip_path, 'w') as zf:
        for rel, (mode, data) in sorted((files if zip_files is None else zip_files).items()):
            info = zipfile.ZipInfo(f'{stem}/{rel}')
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | mode) << 16
            zf.writestr(info, data)
        for info, data in zip_extra:
            zf.writestr(info, data)
    lines = [f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n' for path in (tar_path, zip_path)]
    (directory / 'SHA256SUMS').write_text(''.join(lines), encoding='utf-8')
    return tar_path, zip_path


def archive_files(tarball):
    """Return {relative path: (mode, bytes)} of a packaged tarball."""
    with tarfile.open(tarball, 'r:gz') as tar:
        return {member.name.split('/', 1)[1]: (member.mode, tar.extractfile(member).read())
                for member in tar.getmembers() if member.isreg()}


def second_product_files(name='second-product', version='1.0.0'):
    """A minimal valid product tree for a second archive pair."""
    paths = ['VERSION', f'{name}.sh', 'help/main.txt', 'setup/common.py', 'agent/profile.json',
             'README.md', 'CHANGELOG.md', 'LICENSE']
    manifest = ('import sys\nfor item in ' + repr(paths) + ':\n'
                '    sys.stdout.buffer.write(item.encode() + b"\\0")\n').encode()
    script = (f'#!/bin/bash\nif [ "$1" = --hull-version ]; then echo "{name} {version}"; '
              'else cat help/main.txt; fi\n').encode()
    return {
        'VERSION': (0o644, f'{version}\n'.encode()),
        f'{name}.ps1': (0o644, b'# thin entry\n'),
        'agent/profile.json': (0o644, json.dumps({'name': name}).encode()),
        f'{name}.sh': (0o755, script),
        'help/main.txt': (0o644, b'Second product help\n'),
        'setup/common.py': (0o644, manifest),
        'README.md': (0o644, b'# Second product\n'),
        'CHANGELOG.md': (0o644, b'# Changelog\n'),
        'LICENSE': (0o644, b'MIT\n'),
    }


def write_combined_checksums(directory):
    names = sorted(path.name for path in directory.iterdir() if path.name != 'SHA256SUMS')
    lines = [f'{hashlib.sha256((directory / name).read_bytes()).hexdigest()}  {name}\n' for name in names]
    (directory / 'SHA256SUMS').write_text(''.join(lines), encoding='utf-8')


class ReleasePackagingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='hull-pkg-', dir=test_setting('TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_archives_are_deterministic_lf_clean_and_filtered(self):
        repo = build_synthetic_repo(self.base)
        out1 = self.base / 'out1'
        out2 = self.base / 'out2'
        res1 = packager.package_release(repo, out1, tag='v1.0.0', source_date_epoch=1700000123)
        res2 = packager.package_release(repo, out2, tag='v1.0.0', source_date_epoch=1700000123)

        self.assertEqual(res1['tarball'].read_bytes(), res2['tarball'].read_bytes())
        self.assertEqual(res1['zipfile'].read_bytes(), res2['zipfile'].read_bytes())
        self.assertEqual(res1['checksums'].read_bytes(), res2['checksums'].read_bytes())

        prefix = f'{PROFILE.name}-v1.0.0/'
        with tarfile.open(res1['tarball'], 'r:gz') as tar:
            members = tar.getmembers()
            names = [m.name for m in members]
            for required in (
                'VERSION',
                PROFILE.wrapper,
                f'{PROFILE.name}.ps1',
                'launcher/core.sh',
                'launcher/windows/core.ps1',
                'setup/common.py',
                'LICENSE',
                'README.md',
                'CHANGELOG.md',
                'docs/linux.md',
                'docs/product-guide.md',
                'docs/maintainer.md',
            ):
                self.assertIn(prefix + required, names)
            for forbidden in ('tests/', 'openspec/', 'tools/', '.github/', 'docs/templates/'):
                self.assertFalse(any(n.startswith(prefix + forbidden) for n in names), forbidden)
            for member in members:
                if member.name.endswith('.sh'):
                    self.assertEqual(member.mode & 0o777, 0o755, member.name)
                raw = tar.extractfile(member).read()
                if b'\0' not in raw:
                    self.assertNotIn(b'\r', raw, member.name)

        with zipfile.ZipFile(res1['zipfile'], 'r') as zf:
            znames = zf.namelist()
            self.assertEqual(sorted(names), sorted(znames))
            for info in zf.infolist():
                raw = zf.read(info.filename)
                if b'\0' not in raw:
                    self.assertNotIn(b'\r', raw, info.filename)
                if info.filename.endswith('.sh'):
                    perm = (info.external_attr >> 16) & 0o777
                    self.assertEqual(perm, 0o755, info.filename)
            self.assertEqual(
                zf.read(prefix + 'docs/product-guide.md'),
                (repo / 'docs/product-guide.md').read_bytes(),
            )

        lines = res1['checksums'].read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(lines), 2)
        for line in lines:
            digest, fname = line.split('  ', 1)
            self.assertEqual(digest, hashlib.sha256((out1 / fname).read_bytes()).hexdigest())

    def test_archived_markdown_matches_between_formats(self):
        repo = build_synthetic_repo(self.base)
        result = packager.package_release(repo, self.base / 'docs-out', tag='v1.0.0', source_date_epoch=1700000123)
        with tarfile.open(result['tarball'], 'r:gz') as tar, zipfile.ZipFile(result['zipfile']) as zf:
            tar_docs = {
                Path(member.name).relative_to(f'{PROFILE.name}-v1.0.0').as_posix(): tar.extractfile(member).read()
                for member in tar.getmembers()
                if member.isfile() and member.name.endswith('.md')
            }
            zip_docs = {name.removeprefix(f'{PROFILE.name}-v1.0.0/'): zf.read(name)
                        for name in zf.namelist() if name.endswith('.md')}
        self.assertEqual(tar_docs, zip_docs)

    def test_markdown_links_inside_archives_are_verified(self):
        repo = build_synthetic_repo(self.base, extra_files={
            'README.md': '# Product\n\n[Guide](docs/product-guide.md#setup) and [code](docs/product-guide.md#setup).\n',
            'docs/product-guide.md': '# Product guide\n\n## Setup\n\nUse `[](missing.md)` literally.\n\n```md\n[example](missing.md)\n```\n',
        })
        result = packager.package_release(repo, self.base / 'links-out', tag='v1.0.0', source_date_epoch=1700000123)
        with tarfile.open(result['tarball'], 'r:gz') as tar:
            readme = tar.extractfile(f'{PROFILE.name}-v1.0.0/README.md').read().decode()
            guide = tar.extractfile(f'{PROFILE.name}-v1.0.0/docs/product-guide.md').read().decode()
        self.assertIn('[Guide](docs/product-guide.md#setup)', readme)
        self.assertIn('`[](missing.md)`', guide)
        self.assertIn('```md\n[example](missing.md)\n```', guide)

    def test_repository_only_links_are_pinned_to_verified_source_revision(self):
        repo = build_synthetic_repo(self.base, extra_files={
            'README.md': '# Product\n\n[Propagation](docs/propagation.md?view=full#archive-link-gate) and [specs](openspec/).\n',
            'docs/propagation.md': '# Publication\n\n## Archive link gate\n',
            'openspec/specs/github-releases/spec.md': '# GitHub releases\n\n## Archive link gate\n',
        })
        revision = commit_source(repo)
        original_readme = (repo / 'README.md').read_bytes()
        for workspace, repository in ((self.base, 'example/project'), (repo, 'example/ci')):
            with self.subTest(workspace=workspace), patch.dict(os.environ, {
                'GITHUB_WORKSPACE': str(workspace), 'GITHUB_REPOSITORY': 'example/ci',
            }):
                result = packager.package_release(repo, self.base / 'source-out', tag='v1.0.0',
                                                  source_date_epoch=1700000123)
                with tarfile.open(result['tarball'], 'r:gz') as tar:
                    readme = tar.extractfile(f'{PROFILE.name}-v1.0.0/README.md').read().decode()
                    self.assertFalse(any(m.name.endswith('/docs/propagation.md') for m in tar.getmembers()))
                source_url = f'https://github.com/{repository}'
                self.assertIn(f'{source_url}/blob/{revision}/docs/propagation.md?view=full#archive-link-gate', readme)
                self.assertIn(f'{source_url}/tree/{revision}/openspec', readme)
        self.assertEqual((repo / 'README.md').read_bytes(), original_readme)

    def test_missing_repository_only_source_target_fails(self):
        repo = build_synthetic_repo(self.base, extra_files={
            'README.md': '# Product\n\n[Missing](docs/validation/README.md)\n',
        })
        commit_source(repo)
        (repo / 'docs/validation').mkdir()
        (repo / 'docs/validation/README.md').write_text('# Validation outside the source commit\n', encoding='utf-8')
        run = subprocess.run(
            [sys.executable, '-I', '-B', str(PACKAGER_PATH), '--root', str(repo),
             '--output-dir', str(self.base / 'missing-source-out')],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(run.returncode, 0, run.stdout)
        self.assertIn('README.md', run.stderr)
        self.assertIn('docs/validation/README.md', run.stderr)

    def test_gitless_checkout_packages_without_repository_links(self):
        repo = build_synthetic_repo(self.base)
        self.assertFalse((repo / '.git').exists())
        result = packager.package_release(repo, self.base / 'gitless-out', tag='v1.0.0', source_date_epoch=1700000123)
        self.assertTrue(result['tarball'].is_file())
        self.assertTrue(result['zipfile'].is_file())

    def test_privacy_checks_the_finished_tar_and_zip_independently(self):
        repo = build_synthetic_repo(self.base)
        sentinel = b'/Users/sentinel-profile/checkout\n'
        addfile = tarfile.TarFile.addfile
        writestr = zipfile.ZipFile.writestr

        def tar_only(archive, member, stream):
            if member.name.endswith('/help/main.txt'):
                member.size = len(sentinel)
                stream = io.BytesIO(sentinel)
            return addfile(archive, member, stream)

        def zip_only(archive, member, data):
            if member.filename.endswith('/help/main.txt'):
                data = sentinel
            return writestr(archive, member, data)

        for owner, method, inject in ((tarfile.TarFile, 'addfile', tar_only),
                                      (zipfile.ZipFile, 'writestr', zip_only)):
            with self.subTest(format=owner.__name__), patch.object(owner, method, inject):
                out = self.base / owner.__name__
                with self.assertRaisesRegex(packager.PackagingError, 'personal profile path at help/main.txt') as ctx:
                    packager.package_release(repo, out)
                self.assertNotIn(sentinel.decode().strip(), str(ctx.exception))
                self.assertEqual(list(out.iterdir()), [])

    def test_repository_records_in_the_product_manifest_are_refused(self):
        repo = build_synthetic_repo(self.base)
        manifest = repo / 'setup/common.py'
        for forbidden in sorted(packager.privacy.REPOSITORY_RECORDS):
            with self.subTest(forbidden=forbidden):
                (repo / forbidden).write_text('Repository record\n')
                manifest.write_text(f'import sys\nsys.stdout.buffer.write({(forbidden + chr(0)).encode()!r})\n')
                with self.assertRaisesRegex(packager.PackagingError, 'Forbidden repository record'):
                    packager.package_release(repo, self.base / 'out')
        self.assertFalse((self.base / 'out').exists())

    def test_generated_pins_are_checked_before_writing_notes_or_archives(self):
        sentinel = 'sentinel-mailbox@invalid-contact.demo'
        repo = build_synthetic_repo(self.base, extra_files={'.version': sentinel + '\n'})
        cli = [sys.executable, '-I', '-B', str(PACKAGER_PATH), '--root', str(repo)]
        for command in (['--extract-notes', '1.0.0'], ['--output-dir', str(self.base / 'out')]):
            result = subprocess.run(cli + command, capture_output=True, text=True, check=False)
            self.assertNotIn(sentinel, result.stdout + result.stderr)
            self.assertEqual(result.returncode, 1)
            self.assertIn('personal mailbox at release-notes.md', result.stderr)
        self.assertFalse((self.base / 'out').exists())

    def test_development_dry_run_allows_missing_release_section(self):
        repo = build_synthetic_repo(self.base)
        (repo / 'VERSION').write_text('1.0.1\n')
        result = packager.package_release(repo, self.base / 'development')
        self.assertTrue(result['tarball'].is_file())
        with self.assertRaisesRegex(packager.PackagingError, 'missing a "## \\[1.0.1\\]" section'):
            packager.package_release(repo, self.base / 'tagged', tag='v1.0.1')

    def test_gitless_export_uses_explicit_source_identity(self):
        repo = build_synthetic_repo(self.base, extra_files={
            'README.md': '# Product\n\n[Validation](docs/validation/README.md).\n',
            'docs/validation/README.md': '# Validation\n',
        })
        revision = 'a' * 40
        result = packager.package_release(
            repo, self.base / 'identified-export-out', tag='v1.0.0', source_date_epoch=1700000123,
            source_repository='example/project', source_revision=revision,
        )
        with zipfile.ZipFile(result['zipfile']) as zf:
            readme = zf.read(f'{PROFILE.name}-v1.0.0/README.md').decode()
        self.assertIn(f'https://github.com/example/project/blob/{revision}/docs/validation/README.md', readme)

    def test_invalid_archive_links_fail_with_referrer_and_destination(self):
        bad_links = ('missing.md', 'docs/missing-guide.md', 'docs/product-guide.md#absent-heading',
                     '../outside.md', '%2e%2e/outside.md')
        for index, destination in enumerate(bad_links):
            with self.subTest(destination=destination):
                root = self.base / f'bad-{index}'
                root.mkdir()
                repo = build_synthetic_repo(root, extra_files={
                    'README.md': f'# Product\n\n[Guide](docs/product-guide.md) [Bad]({destination})\n',
                })
                run = subprocess.run(
                    [sys.executable, '-I', '-B', str(PACKAGER_PATH), '--root', str(repo),
                     '--output-dir', str(root / 'out'), '--tag', 'v1.0.0'],
                    capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(run.returncode, 0, run.stdout)
                self.assertIn('README.md', run.stderr)
                self.assertIn(destination, run.stderr)

    def test_payload_that_leaves_out_an_imported_module_fails(self):
        for committed in (False, True):
            with self.subTest(committed=committed):
                root = self.base / f'imports-{committed}'
                root.mkdir()
                repo = build_synthetic_repo(root, extra_files={'setup/helper.py': 'VALUE = 1\n'})
                setup_py = repo / 'setup/setup.py'
                setup_py.write_text(setup_py.read_text() + '\n\ndef _probe():\n    import helper\n')
                if committed:
                    commit_source(repo)
                out = root / 'out'
                with self.assertRaises(packager.PackagingError) as raised:
                    packager.package_release(repo, out, tag='v1.0.0', source_date_epoch=1700000123)
                self.assertIn('setup/setup.py imports helper from setup/helper.py', str(raised.exception))
                self.assertEqual(list(out.glob('*.tar.gz')) + list(out.glob('*.zip')), [])

    def test_standard_library_and_test_only_imports_package(self):
        repo = build_synthetic_repo(self.base, extra_files={
            'tests/only_for_tests.py': 'VALUE = 1\n',
            'tests/uses_helper.py': 'import only_for_tests\nimport tool_helper\n',
            'tools/tool_helper.py': 'VALUE = 2\n',
        })
        setup_py = repo / 'setup/setup.py'
        setup_py.write_text(setup_py.read_text() + (
            '\n\ndef _probe():\n    try:\n        import json\n        from os import path\n'
            '    except ImportError:\n        pass\n'))
        commit_source(repo)
        result = packager.package_release(repo, self.base / 'out', tag='v1.0.0', source_date_epoch=1700000123)
        self.assertTrue(result['tarball'].is_file())

    def test_extract_notes_and_pinned_components(self):
        repo = build_synthetic_repo(self.base, extra_files={'.version': '9.9.9\n'})
        notes = packager.build_release_notes(repo, '1.0.0')
        self.assertIn('Initial 1.0.0 release.', notes)
        self.assertIn('### Pinned runtime components', notes)
        self.assertIn('Base image:', notes)
        self.assertIn('Harness CLI (`.version`): `9.9.9`', notes)

    def test_cli_validation_rejects_mismatches_crlf_and_missing_changelog(self):
        repo = build_synthetic_repo(self.base)
        ok = subprocess.run(
            [sys.executable, '-I', '-B', str(PACKAGER_PATH), '--root', str(repo), '--check-tag', 'v1.0.0'],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)

        bad_tag = subprocess.run(
            [sys.executable, '-I', '-B', str(PACKAGER_PATH), '--root', str(repo), '--check-tag', 'v1.0.1'],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(bad_tag.returncode, 1)
        self.assertIn('does not match VERSION', bad_tag.stderr)

        (repo / 'CHANGELOG.md').write_text('# Changelog\n\n## [Unreleased]\n\n- Pending.\n', encoding='utf-8')
        missing_cl = subprocess.run(
            [sys.executable, '-I', '-B', str(PACKAGER_PATH), '--root', str(repo), '--check-tag', 'v1.0.0'],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(missing_cl.returncode, 1)
        self.assertIn('missing a "## [1.0.0]" section', missing_cl.stderr)

        (repo / 'CHANGELOG.md').write_text(
            '# Changelog\n\n## [1.0.0] - 2026-12-07\n\n- Ok.\n', encoding='utf-8'
        )
        (repo / 'VERSION').write_bytes(b'1.0.0\r\n')
        with self.assertRaisesRegex(packager.PackagingError, 'CRLF'):
            packager.package_release(repo, self.base / 'out-crlf')


class FunctionalDigestTests(unittest.TestCase):
    """The functional payload digest (design D11)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='hull-digest-', dir=test_setting('TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.repo = build_synthetic_repo(self.base)

    def test_metadata_and_markdown_changes_keep_the_digest(self):
        before = packager.functional_digest(self.repo)
        for rel, text in (('VERSION', '1.0.1\n'), ('CHANGELOG.md', '# Changed\n'),
                          ('README.md', '# Changed\n'), ('docs/linux.md', '# Changed\n')):
            with self.subTest(rel=rel):
                original = (self.repo / rel).read_bytes()
                (self.repo / rel).write_text(text, encoding='utf-8')
                self.assertEqual(packager.functional_digest(self.repo), before)
                (self.repo / rel).write_bytes(original)

    def test_functional_file_and_mode_changes_change_the_digest(self):
        before = packager.functional_digest(self.repo)
        for rel in ('launcher/core.sh', 'agent/launcher.sh', f'{PROFILE.name}.ps1',
                    'launcher/windows/core.ps1'):
            with self.subTest(rel=rel):
                original = (self.repo / rel).read_bytes()
                (self.repo / rel).write_bytes(original + b'\n# changed\n')
                self.assertNotEqual(packager.functional_digest(self.repo), before)
                (self.repo / rel).write_bytes(original)
        mode_path = self.repo / 'setup/setup.py'
        original_mode = mode_path.stat().st_mode & 0o777
        try:
            mode_path.chmod(0o755)
            self.assertNotEqual(packager.functional_digest(self.repo), before)
        finally:
            mode_path.chmod(original_mode)

    def test_checkout_digest_matches_archive_and_cli(self):
        out = self.base / 'out'
        packager.package_release(self.repo, out, tag='v1.0.0', source_date_epoch=1700000123)
        digest = packager.functional_digest(self.repo)
        verified = packager.verify_archives(out)
        self.assertEqual(verified['functional_sha256'], digest)
        run = subprocess.run(
            [sys.executable, '-I', '-B', str(PACKAGER_PATH), '--root', str(self.repo), '--functional-hash'],
            capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.strip(), f'{PROFILE.name} {digest}')


class ArchiveSelfCheckTests(unittest.TestCase):
    """The extracted-archive self-check (--verify-archives)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='hull-verify-', dir=test_setting('TEST_TMPDIR'))
        base = Path(cls.tmp.name)
        repo = build_synthetic_repo(base)
        cls.repo = repo
        result = packager.package_release(repo, base / 'valid', tag='v1.0.0', source_date_epoch=1700000123)
        cls.valid = base / 'valid'
        cls.stem = f'{PROFILE.name}-v1.0.0'
        cls.files = archive_files(result['tarball'])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.case = Path(tempfile.mkdtemp(prefix='case-', dir=self.tmp.name))

    def assert_refused(self, directory, *fragments):
        with patch.object(packager, 'write_tree', wraps=packager.write_tree) as writes:
            with self.assertRaises(packager.PackagingError) as raised:
                packager.verify_archives(directory)
        for fragment in fragments:
            self.assertIn(fragment, str(raised.exception))
        self.assertEqual([p.name for p in directory.iterdir() if p.name.startswith('.verify-')], [])
        return writes, str(raised.exception)

    def test_packaged_archives_pass_through_the_cli(self):
        run = subprocess.run([sys.executable, '-I', '-B', str(PACKAGER_PATH), '--verify-archives', str(self.valid)],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(f'Verified {self.stem}.tar.gz and {self.stem}.zip', run.stdout)
        self.assertIn(f"Functional digest: {PROFILE.name} {packager.functional_digest(self.repo)}", run.stdout)
        self.assertEqual(sorted(p.name for p in self.valid.iterdir()),
                         ['SHA256SUMS', f'{self.stem}.tar.gz', f'{self.stem}.zip'])

    def test_macos_help_paragraph_passes_on_macos_only(self):
        # Always take the Darwin branch so the extracted entry runs launcher/macos/entry.py.
        entry = self.files[PROFILE.wrapper][1]
        dispatch = b'[[ $(/usr/bin/uname -s) == Darwin ]]'
        self.assertEqual(entry.count(dispatch), 1)
        files = {**self.files, PROFILE.wrapper: (0o755, entry.replace(dispatch, b'true'))}
        write_archive_pair(self.case, self.stem, files)

        self.assertEqual(packager.verify_archives(self.case, platform='darwin')['stem'], self.stem)
        with self.assertRaisesRegex(packager.PackagingError, '--hull-help did not print help/main.txt'):
            packager.verify_archives(self.case, platform='linux')

    def test_macos_self_check_requires_paragraph_and_exact_common_help(self):
        mac = f'{PROFILE.name} on macOS uses a machine.\\nMore.\\n\\n'

        def verify_help(label, body):
            entry = (f'#!/bin/bash\nif [ "$1" = --hull-version ]; then echo "{PROFILE.name} 1.0.0"; exit; fi\n'
                     f'{body}\n').encode()
            directory = self.case / label
            files = {**self.files, PROFILE.wrapper: (0o755, entry)}
            write_archive_pair(directory, self.stem, files)
            return packager.verify_archives(directory, platform='darwin')

        self.assertEqual(verify_help('control', f"printf '{mac}'; cat help/main.txt")['stem'], self.stem)
        cases = {
            'other-help': f"printf '{mac}Other help\\n'",
            'no-common-help': f"printf '{mac}'",
            'other-paragraph': "printf 'Something else.\\n\\n'; cat help/main.txt",
            'extra-output': f"printf '{mac}'; cat help/main.txt; echo extra",
            'failed': f"printf '{mac}'; cat help/main.txt; exit 1",
            'no-paragraph': 'cat help/main.txt',
        }
        for label, body in cases.items():
            with self.subTest(label=label):
                with self.assertRaisesRegex(packager.PackagingError, '--hull-help did not print help/main.txt'):
                    verify_help(label, body)

    def test_unsafe_tar_members_are_refused_before_extraction(self):
        link = tarfile.TarInfo(f'{self.stem}/link')
        link.type, link.linkname = tarfile.SYMTYPE, '/etc/passwd'
        cases = {'symlink': link}
        for label, name in (('absolute', '/tmp/hull-escape'), ('parent', f'{self.stem}/../escape'),
                            ('outside', 'other-v1.0.0/file')):
            info = tarfile.TarInfo(name)
            info.size = 1
            cases[label] = info
        for label, info in cases.items():
            with self.subTest(label=label):
                directory = self.case / label
                data = None if info.issym() else b'x'
                write_archive_pair(directory, self.stem, self.files, tar_extra=[(info, data)])
                writes, message = self.assert_refused(directory, f'{self.stem}.tar.gz', 'unsafe member')
                self.assertEqual(writes.call_count, 0)

    def test_unsafe_zip_member_is_refused(self):
        info = zipfile.ZipInfo(f'{self.stem}/link')
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        write_archive_pair(self.case, self.stem, self.files, zip_extra=[(info, b'/etc/passwd')])
        self.assert_refused(self.case, f'{self.stem}.zip', 'unsafe member')

    def test_formats_that_differ_are_refused(self):
        changed = dict(self.files)
        mode, data = changed['VERSION']
        cases = {
            'bytes': ({**changed, 'VERSION': (mode, data + b'\n')}, 'differs in bytes'),
            'mode': ({**changed, 'VERSION': (0o755, data)}, 'differs in mode'),
            'paths': ({k: v for k, v in changed.items() if k != 'LICENSE'}, 'LICENSE is only in'),
        }
        for label, (zip_files, message) in cases.items():
            with self.subTest(label=label):
                directory = self.case / label
                write_archive_pair(directory, self.stem, self.files, zip_files=zip_files)
                self.assert_refused(directory, f'{self.stem}/', message)

    def test_wrong_checksum_is_refused(self):
        write_archive_pair(self.case, self.stem, self.files)
        with (self.case / f'{self.stem}.zip').open('ab') as handle:
            handle.write(b'tampered')
        self.assert_refused(self.case, f'{self.stem}.zip', 'checksum does not match')

    def test_unexpected_mode_is_refused(self):
        files = {**self.files, 'VERSION': (0o4755, self.files['VERSION'][1])}
        write_archive_pair(self.case, self.stem, files)
        self.assert_refused(self.case, 'VERSION', 'mode 4755')

    def test_extracted_product_failures_are_named(self):
        entry = PROFILE.wrapper
        cases = {
            'manifest': ({k: v for k, v in self.files.items() if k != 'setup/smoke.py'},
                         ['manifest paths missing', 'setup/smoke.py']),
            'version': ({**self.files, entry: (0o755, b'#!/bin/bash\necho "wrong 0.0.0"\n')},
                        ['--hull-version did not print', 'wrong 0.0.0']),
            'help': ({**self.files, entry: (0o755, (
                '#!/bin/bash\nif [ "$1" = --hull-version ]; then echo "%s 1.0.0"; else echo "Other help"; fi\n'
                % PROFILE.name).encode())}, ['--hull-help did not print help/main.txt', 'Other help']),
            'metadata': ({**self.files, 'VERSION': (0o644, b'1.0.1\n')}, ['does not match the archive name']),
        }
        for label, (files, fragments) in cases.items():
            with self.subTest(label=label):
                directory = self.case / label
                write_archive_pair(directory, self.stem, files)
                self.assert_refused(directory, self.stem, *fragments)

    def test_kit_mode_runs_nothing(self):
        files = {f'{key}': value for key, value in self.files.items() if key != PROFILE.wrapper}
        write_archive_pair(self.case, 'sample-toolchain-v1.0.0', files)
        with patch.object(packager, 'run_extracted') as runs:
            result = packager.verify_archives(self.case, product=False)
        self.assertEqual(result['stem'], 'sample-toolchain-v1.0.0')
        runs.assert_not_called()


    def test_several_pairs_pass_through_the_cli(self):
        directory = self.case / 'two'
        second_stem = 'second-product-v1.0.0'
        write_archive_pair(directory, self.stem, self.files)
        write_archive_pair(directory, second_stem, second_product_files())
        write_combined_checksums(directory)
        pairs = packager.read_release_assets(directory)
        self.assertEqual([pair[0] for pair in pairs], sorted([self.stem, second_stem]))
        results = packager.verify_archives(directory)
        self.assertEqual([result['stem'] for result in results], sorted([self.stem, second_stem]))
        self.assertEqual(results[0]['functional_sha256'], packager.functional_digest(self.repo))
        run = subprocess.run(
            [sys.executable, '-I', '-B', str(PACKAGER_PATH), '--verify-archives', str(directory)],
            capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        for result in results:
            self.assertIn(f"Verified {result['stem']}.tar.gz and {result['stem']}.zip", run.stdout)
            self.assertIn(f"Functional digest: {result['name']} {result['functional_sha256']}", run.stdout)

    def test_missing_zip_is_refused_before_extraction(self):
        directory = self.case / 'missing-zip'
        write_archive_pair(directory, self.stem, self.files)
        lines = [line for line in (directory / 'SHA256SUMS').read_text(encoding='utf-8').splitlines()
                 if not line.endswith('.zip')]
        (directory / 'SHA256SUMS').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        (directory / f'{self.stem}.zip').unlink()
        writes, message = self.assert_refused(directory, f'{self.stem}.tar.gz', f'{self.stem}.zip')
        self.assertEqual(writes.call_count, 0)

    def test_mixed_versions_are_refused_before_extraction(self):
        directory = self.case / 'mixed-versions'
        second_stem = 'second-product-v1.0.1'
        write_archive_pair(directory, self.stem, self.files)
        write_archive_pair(directory, second_stem, second_product_files(version='1.0.1'))
        write_combined_checksums(directory)
        writes, message = self.assert_refused(directory, 'mixed versions', f'{self.stem}.tar.gz', second_stem)
        self.assertEqual(writes.call_count, 0)

    def test_repeated_product_is_refused_before_extraction(self):
        directory = self.case / 'repeated-product'
        other = f'{PROFILE.name}-v1.0.1'
        write_archive_pair(directory, self.stem, self.files)
        write_archive_pair(directory, other, self.files)
        write_combined_checksums(directory)
        writes, message = self.assert_refused(directory, f"product {PROFILE.name!r} is repeated",
                                              f'{self.stem}.tar.gz', other)
        self.assertEqual(writes.call_count, 0)


class SmokeRecordTests(unittest.TestCase):
    """The schema 2 operator smoke record (--record-smoke, --check-smoke, --report-smoke)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='hull-smoke-', dir=test_setting('TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.repo = build_synthetic_repo(Path(self.tmp.name))
        self.candidate = commit_source(self.repo)
        self.name = packager.read_profile_name(self.repo)
        self.digest = packager.functional_digest(self.repo)

    def git(self, *args):
        subprocess.run(['git', '-c', 'user.email=packaging@example.invalid', '-c', 'user.name=Packaging Test',
                        '-c', 'commit.gpgsign=false', *args], cwd=self.repo, check=True, capture_output=True)

    def run_entry(self, **changes):
        entry = {'commit': self.candidate, 'date': '2026-12-13', 'functional_sha256': self.digest,
                 'host': 'synthetic host', 'operator': 'operator',
                 'tests': {'setup': 'pass', 'version': 'pass', 'session': 'pass'}, 'version': '1.0.0'}
        entry.update(changes)
        return entry

    def record_data(self, products=None):
        if products is None:
            products = {self.name: {'x86_64': self.run_entry(), 'aarch64': self.run_entry()}}
        return {'products': products, 'schema': 2}

    def record(self, data, message='Record smoke'):
        (self.repo / 'release-smoke.json').write_text(packager.canonical_smoke_record(data), encoding='utf-8')
        self.git('add', 'release-smoke.json')
        self.git('commit', '-qm', message)

    def cli(self, *args):
        return subprocess.run([sys.executable, '-I', '-B', str(PACKAGER_PATH), '--root', str(self.repo), *args],
                              capture_output=True, text=True, check=False)

    def test_canonical_writer_and_record_smoke(self):
        run = self.run_entry(host='hôte', operator='op')
        run_file = Path(self.tmp.name) / 'run.json'
        run_file.write_text(json.dumps(run, ensure_ascii=False) + '\n', encoding='utf-8')
        result = self.cli('--record-smoke', self.name, 'x86_64', str(run_file))
        self.assertEqual(result.returncode, 0, result.stderr)
        record_path = self.repo / 'release-smoke.json'
        expected = json.dumps({'products': {self.name: {'x86_64': run}}, 'schema': 2},
                              indent=2, sort_keys=True, ensure_ascii=True) + '\n'
        self.assertEqual(record_path.read_text(encoding='utf-8'), expected)
        self.assertEqual(record_path.read_bytes(), expected.encode('utf-8'))
        self.assertIn(b'\\u00f4', record_path.read_bytes())
        result = self.cli('--record-smoke', self.name, 'aarch64', str(run_file))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(record_path.read_text())['products'][self.name].keys(),
                         {'x86_64', 'aarch64'})

    def test_record_smoke_refuses_bad_run_and_unknown_product(self):
        run_file = Path(self.tmp.name) / 'bad.json'
        run_file.write_text('{"tests": {}}\n', encoding='utf-8')
        for args, needle in (
            (('--record-smoke', self.name, 'x86_64', str(run_file)), 'missing field'),
            (('--record-smoke', 'ghost', 'x86_64', str(run_file)), 'unknown product'),
            (('--record-smoke', self.name, 'arm64', str(run_file)), 'unknown architecture'),
        ):
            with self.subTest(args=args):
                result = self.cli(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(needle, result.stderr)
        self.assertFalse((self.repo / 'release-smoke.json').exists())

    def test_valid_record_is_accepted_and_report_ready(self):
        private_operator = 'sentinel-mailbox@invalid-contact.demo'
        data = self.record_data({self.name: {
            'x86_64': self.run_entry(operator=private_operator),
            'aarch64': self.run_entry(),
        }})
        self.record(data)
        run = self.cli('--check-smoke', 'v1.0.0')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(f'{self.name} x86_64: confirmed at {self.candidate}', run.stdout)
        self.assertIn(f'{self.name} aarch64: confirmed at {self.candidate}', run.stdout)
        self.assertNotIn(private_operator, run.stdout + run.stderr)
        report = self.cli('--report-smoke')
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn(f'{self.name} x86_64: ready ({self.candidate})', report.stdout)
        self.assertIn(f'{self.name} aarch64: ready ({self.candidate})', report.stdout)

    def test_unchanged_digest_accepts_an_older_recorded_version(self):
        self.record(self.record_data({self.name: {
            'x86_64': self.run_entry(version='0.9.0'), 'aarch64': self.run_entry(version='0.9.0')}}))
        run = self.cli('--check-smoke', 'v1.0.0')
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_payload_change_is_stale_with_reason_per_architecture(self):
        self.record(self.record_data())
        core = self.repo / 'launcher/core.sh'
        core.write_text(core.read_text() + '\n# changed after smoke\n')
        self.git('add', 'launcher/core.sh')
        self.git('commit', '-qm', 'Change payload after smoke')
        run = self.cli('--check-smoke', 'v1.0.0')
        self.assertEqual(run.returncode, 1)
        self.assertIn(f'{self.name} x86_64: functional_sha256 is stale', run.stderr)
        self.assertIn(f'{self.name} aarch64: functional_sha256 is stale', run.stderr)
        report = self.cli('--report-smoke')
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn(f'{self.name} x86_64: stale (', report.stdout)
        self.assertIn(f'{self.name} aarch64: stale (', report.stdout)

    def test_missing_or_failed_run_is_rejected_and_reported(self):
        self.record(self.record_data({self.name: {
            'x86_64': self.run_entry(tests={'setup': 'pass', 'version': 'pass', 'session': 'fail'})}}))
        run = self.cli('--check-smoke', 'v1.0.0')
        self.assertEqual(run.returncode, 1)
        self.assertIn(f'{self.name} x86_64: lacks a pass for session', run.stderr)
        self.assertIn(f'{self.name} aarch64: missing run', run.stderr)
        report = self.cli('--report-smoke')
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn(f'{self.name} x86_64: failing (lacks a pass for session)', report.stdout)
        self.assertIn(f'{self.name} aarch64: missing (no run recorded)', report.stdout)

    def test_missing_field_short_commit_and_bad_values_are_rejected(self):
        cases = {
            'missing field': self.run_entry(host=''),
            'key missing': {k: v for k, v in self.run_entry().items() if k != 'date'},
            'short commit': self.run_entry(commit='abc123'),
            'bad digest': self.run_entry(functional_sha256='0' * 63),
            'bad date': self.run_entry(date='2026-13-40'),
            'bad status': self.run_entry(tests={'setup': 'pass', 'version': 'maybe', 'session': 'pass'}),
        }
        for label, entry in cases.items():
            with self.subTest(label=label):
                self.git('reset', '-q', '--hard', self.candidate)
                self.record(self.record_data({self.name: {'x86_64': entry, 'aarch64': self.run_entry()}}))
                run = self.cli('--check-smoke', 'v1.0.0')
                self.assertEqual(run.returncode, 1, run.stdout)
                self.assertIn(f'{self.name} x86_64:', run.stderr)

    def test_record_unknown_product_and_schema_1_are_rejected(self):
        unknown = self.record_data({self.name: {'x86_64': self.run_entry(), 'aarch64': self.run_entry()},
                                    'ghost-product': {'x86_64': self.run_entry(), 'aarch64': self.run_entry()}})
        self.record(unknown)
        run = self.cli('--check-smoke', 'v1.0.0')
        self.assertEqual(run.returncode, 1)
        self.assertIn('ghost-product: unknown product', run.stderr)
        report = self.cli('--report-smoke')
        self.assertEqual(report.returncode, 0)
        self.assertIn('ghost-product x86_64: failing (unknown product)', report.stdout)
        self.git('reset', '-q', '--hard', self.candidate)
        old = {'version': '1.0.0', 'runs': []}
        (self.repo / 'release-smoke.json').write_text(json.dumps(old) + '\n')
        self.git('add', 'release-smoke.json')
        self.git('commit', '-qm', 'Old schema')
        run = self.cli('--check-smoke', 'v1.0.0')
        self.assertEqual(run.returncode, 1)
        self.assertIn('schema 2', run.stderr)
        report = self.cli('--report-smoke')
        self.assertEqual(report.returncode, 0)
        self.assertIn('schema 2', report.stdout)

    def test_missing_or_malformed_record_note_and_exit_zero(self):
        report = self.cli('--report-smoke')
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn('note: missing required file', report.stdout)
        run = self.cli('--check-smoke', 'v1.0.0')
        self.assertEqual(run.returncode, 1)
        self.assertIn('release-smoke.json', run.stderr)
        (self.repo / 'release-smoke.json').write_text('{bad json\n')
        report = self.cli('--report-smoke')
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn('note: invalid JSON', report.stdout)

    def test_not_ancestor_commit_is_rejected(self):
        entry = self.run_entry(commit='0' * 40)
        self.record(self.record_data({self.name: {'x86_64': entry, 'aarch64': self.run_entry()}}))
        run = self.cli('--check-smoke', 'v1.0.0')
        self.assertEqual(run.returncode, 1)
        self.assertIn('is not an ancestor of HEAD', run.stderr)

    def test_extract_notes_with_fixture_changelog_lists_shared_and_product_entries(self):
        root = Path(self.tmp.name) / 'monorepo'
        root.mkdir()
        shutil.copytree(REPO_ROOT / 'products', root / 'products',
                        ignore=shutil.ignore_patterns('__pycache__'))
        (root / 'tools').mkdir()
        shutil.copy2(REPO_ROOT / 'tools/assemble.py', root / 'tools/assemble.py')
        shutil.copy2(REPO_ROOT / 'Containerfile.base', root / 'Containerfile.base')
        product = packager.load_assembler(root).list_products(root)[0]
        (root / 'CHANGELOG.md').write_text(
            '# Changelog\n\n## [1.3.0] - 2026-12-29\n\n### Added\n\n'
            f'- Shared launcher change.\n- **{product}**: Product migration.\n', encoding='utf-8')
        notes = packager.build_release_notes(root, '1.3.0')
        self.assertIn('Shared launcher change.', notes)
        self.assertIn(f'**{product}**: Product migration.', notes)
        self.assertIn('### Pinned runtime components', notes)
        for name in packager.load_assembler(root).list_products(root):
            self.assertIn(f'`{name}`', notes)
        self.assertIn('Base image:', notes)
        self.assertEqual(notes.count('- Base image:'), 1)

    def test_extract_notes_lists_products_and_pins_in_the_monorepo(self):
        notes = packager.build_release_notes(REPO_ROOT, '1.2.0')
        self.assertIn('### Pinned runtime components', notes)
        self.assertIn('Base image:', notes)
        self.assertEqual(notes.count('- Base image:'), 1)
        for name in packager.product_names(REPO_ROOT):
            self.assertIn(f'`{name}`', notes)
        self.assertIn('shell only', notes)
        self.assertRegex(notes, r'`[A-Z][A-Z0-9_]*_VERSION`')
        self.assertIn('Harness CLI (`.version`): `1.12.0`', notes)


class WorkflowTests(unittest.TestCase):
    """The family release and monorepo CI workflows."""

    def test_release_workflow_publishes_family_release(self):
        text = (REPO_ROOT / '.github/workflows/release.yml').read_text(encoding='utf-8')
        names = packager.load_assembler(REPO_ROOT).list_products(REPO_ROOT)
        for name in names:
            self.assertNotIn(name, text)
        self.assertNotIn('/hull', text)
        for needle in ('--check-smoke "$tag"', '--product all', '--verify-archives dist',
                       '--extract-notes "$version"', 'Hull $tag', "subject-path: 'dist/*'",
                       '--tag "$tag" --output-dir dist', 'sha256sum -c SHA256SUMS'):
            self.assertIn(needle, text)
        uses = re.findall(r'(?m)^\s*uses:\s*(\S+)', text)
        self.assertTrue(uses)
        for action in uses:
            if action.startswith('./'):
                continue
            self.assertRegex(action, r'^[^@]+@[0-9a-f]{40}$')

    def test_ci_workflow_covers_monorepo_products(self):
        text = (REPO_ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8')
        names = packager.load_assembler(REPO_ROOT).list_products(REPO_ROOT)
        for name in names:
            self.assertNotIn(name, text)
        self.assertNotIn('if [ -f tools/render_docs.py ]', text)
        self.assertNotIn('dist-dry', text)
        self.assertNotIn('agent/profile.json', text)
        for needle in ('--report-smoke', '--product all', '--verify-archives',
                       'LC_ALL=C sort -c -k2,2', 'smoke_candidate_tests.ps1',
                       'python3 -I tools/render_docs.py --check', 'python3 -I tools/product-tests.py --product all'):
            self.assertIn(needle, text)


if __name__ == '__main__':
    unittest.main()
