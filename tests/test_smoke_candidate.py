"""Checks for tools/smoke-candidate.sh against stub archives and a fake HOME."""
import os
from pathlib import Path
import pty
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import test_setting  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'tools/smoke-candidate.sh'
FIXTURES = ROOT / 'tests/fixtures/smoke'
PRODUCTS = ('hull-amber', 'hull-jade')


def run_pty(argv, env, cwd):
    master, slave = pty.openpty()
    process = subprocess.Popen(argv, stdin=slave, stdout=slave, stderr=slave, env=env, cwd=cwd)
    os.close(slave)
    output = b''
    try:
        while True:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            if not chunk:
                break
            output += chunk
    finally:
        os.close(master)
    return process.wait(), output.decode('utf-8', errors='replace')


class SmokeCandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='hull-smoke-candidate-',
                                               dir=test_setting('TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.repo = self.base / 'repo'
        for directory in ('tools', '.github/scripts'):
            (self.repo / directory).mkdir(parents=True)
        shutil.copy2(TOOL, self.repo / 'tools/smoke-candidate.sh')
        for name in ('package_release.py', 'privacy.py'):
            shutil.copy2(ROOT / '.github/scripts' / name, self.repo / '.github/scripts' / name)
        shutil.copy2(ROOT / 'tools/assemble.py', self.repo / 'tools/assemble.py')
        for name in PRODUCTS:
            profile = self.repo / 'products' / name / 'agent/profile.json'
            profile.parent.mkdir(parents=True)
            profile.write_text('{"name": "%s"}\n' % name, encoding='utf-8')
        self.archives = self.base / 'archives'
        shutil.copytree(FIXTURES / 'archives', self.archives)
        self.home = self.base / 'home'
        shutil.copytree(FIXTURES / 'home', self.home)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        uname = self.bin / 'uname'
        uname.write_text(
            '#!/bin/sh\n'
            'if [ "${1:-}" = -m ]; then printf "x86_64\\n"; else printf "%s\\n" "${SMOKE_UNAME_S:-Linux}"; fi\n',
            encoding='utf-8')
        uname.chmod(0o755)
        self.env = os.environ.copy()
        self.env.update({
            'HOME': str(self.home),
            'HULL_SMOKE_DATE': '2026-12-29',
            'PATH': str(self.bin) + ':' + os.environ['PATH'],
        })
        self.record = self.repo / 'release-smoke.json'

    def run_helper(self, *args, env=None, pty_run=True):
        argv = ['bash', str(self.repo / 'tools/smoke-candidate.sh'), *args]
        run_env = self.env if env is None else env
        if pty_run:
            return run_pty(argv, run_env, self.repo)
        result = subprocess.run(argv, env=run_env, cwd=self.repo, capture_output=True,
                                text=True, timeout=120)
        return result.returncode, result.stdout + result.stderr

    def test_all_products_and_golden_record(self):
        code, output = self.run_helper('--operator', 'operator', '--host', 'smoke host',
                                       '--product', 'all', '--archives', str(self.archives))
        self.assertEqual(code, 0, output)
        self.assertIn('hull-amber x86_64: setup=pass version=pass session=pass', output)
        self.assertIn('hull-jade x86_64: setup=pass version=pass session=pass', output)
        self.assertEqual(self.record.read_bytes(), (FIXTURES / 'golden/all-pass.json').read_bytes())
        self.assertTrue((self.archives / 'candidates.json').is_file())

    def test_one_product_selection_and_golden_record(self):
        code, output = self.run_helper('--operator', 'operator', '--host', 'smoke host',
                                       '--product', 'hull-amber', '--archives', str(self.archives))
        self.assertEqual(code, 0, output)
        self.assertEqual(self.record.read_bytes(), (FIXTURES / 'golden/one-product.json').read_bytes())

    def test_stale_selection_runs_only_missing_products(self):
        shutil.copyfile(FIXTURES / 'golden/one-product.json', self.record)
        code, output = self.run_helper('--operator', 'operator', '--host', 'smoke host',
                                       '--product', 'stale', '--archives', str(self.archives))
        self.assertEqual(code, 0, output)
        self.assertEqual(self.record.read_bytes(), (FIXTURES / 'golden/all-pass.json').read_bytes())
        self.assertNotIn('hull-amber x86_64:', output)
        self.assertIn('hull-jade x86_64:', output)
        self.assertFalse((self.home / '.local/bin/hull-amber').exists())
        self.assertTrue((self.home / '.local/bin/hull-jade').is_file())

    def test_failed_version_check_is_recorded_and_exits_nonzero(self):
        (self.home / '.smoke-stub-fail-version-hull-amber').write_text('fail\n')
        code, output = self.run_helper('--operator', 'operator', '--host', 'smoke host',
                                       '--product', 'all', '--archives', str(self.archives))
        self.assertNotEqual(code, 0, output)
        self.assertIn('hull-amber x86_64: setup=pass version=fail session=pass', output)
        self.assertEqual(self.record.read_bytes(), (FIXTURES / 'golden/version-fail.json').read_bytes())

    def test_macos_work_dir_uses_home_cache_when_tmpdir_not_shared(self):
        env = dict(self.env, SMOKE_UNAME_S='Darwin', TMPDIR='/var/folders/zz/hull-smoke-test/T/')
        cache = self.home / '.cache'
        self.assertFalse(cache.exists())
        code, output = self.run_helper('--operator', 'operator', '--host', 'smoke host',
                                       '--product', 'hull-amber', '--archives', str(self.archives),
                                       '--keep', env=env)
        self.assertEqual(code, 0, output)
        self.assertEqual(self.record.read_bytes(), (FIXTURES / 'golden/one-product.json').read_bytes())
        self.assertTrue(cache.is_dir())
        self.assertEqual(stat.S_IMODE(cache.stat().st_mode), 0o700)
        match = re.search(r'kept work directory (\S+)', output)
        self.assertIsNotNone(match, output)
        kept = Path(match.group(1))
        self.addCleanup(shutil.rmtree, kept, True)
        self.assertTrue(str(kept).startswith(str(cache / 'hull-smoke-candidate.')), str(kept))

    def test_macos_work_dir_keeps_tmpdir_under_home(self):
        shared_tmp = self.home / 'shared-tmp'
        shared_tmp.mkdir(mode=0o700)
        env = dict(self.env, SMOKE_UNAME_S='Darwin', TMPDIR=str(shared_tmp) + '/')
        code, output = self.run_helper('--operator', 'operator', '--host', 'smoke host',
                                       '--product', 'hull-amber', '--archives', str(self.archives),
                                       '--keep', env=env)
        self.assertEqual(code, 0, output)
        match = re.search(r'kept work directory (\S+)', output)
        self.assertIsNotNone(match, output)
        kept = Path(match.group(1))
        self.addCleanup(shutil.rmtree, kept, True)
        self.assertEqual(kept.parent, shared_tmp)

    def test_linux_work_dir_keeps_tmpdir_outside_home(self):
        outside_tmp = self.base / 'linux-tmp'
        outside_tmp.mkdir(mode=0o700)
        env = dict(self.env, SMOKE_UNAME_S='Linux', TMPDIR=str(outside_tmp))
        code, output = self.run_helper('--operator', 'operator', '--host', 'smoke host',
                                       '--product', 'hull-amber', '--archives', str(self.archives),
                                       '--keep', env=env)
        self.assertEqual(code, 0, output)
        match = re.search(r'kept work directory (\S+)', output)
        self.assertIsNotNone(match, output)
        kept = Path(match.group(1))
        self.addCleanup(shutil.rmtree, kept, True)
        self.assertEqual(kept.parent, outside_tmp)

    def test_non_terminal_refused(self):
        code, output = self.run_helper('--operator', 'operator', '--host', 'smoke host',
                                       '--archives', str(self.archives), pty_run=False)
        self.assertNotEqual(code, 0)
        self.assertIn('terminal', output)
        self.assertFalse(self.record.exists())

    def test_dirty_checkout_refused_before_packaging(self):
        git = self.bin / 'git'
        git.write_text('#!/bin/sh\nif [ "$3" = status ]; then printf " M stray.txt\\n"; fi\n', encoding='utf-8')
        git.chmod(0o755)
        output_dir = self.base / 'packaged'
        code, output = self.run_helper('--package-only', '--output', str(output_dir), pty_run=False)
        self.assertNotEqual(code, 0, output)
        self.assertIn('stray.txt', output)
        self.assertFalse(output_dir.exists())

    def test_package_only_writes_candidates_json(self):
        git = self.bin / 'git'
        git.write_text(
            '#!/bin/sh\n'
            'if [ "$3" = status ]; then exit 0; fi\n'
            'if [ "$3" = rev-parse ]; then printf "1111111111111111111111111111111111111111\\n"; exit 0; fi\n'
            'if [ "$3" = log ]; then printf "1700000123\\n"; exit 0; fi\n'
            'exit 1\n', encoding='utf-8')
        git.chmod(0o755)
        (self.repo / 'VERSION').write_text('1.3.0\n', encoding='utf-8')
        stub = self.repo / '.github/scripts/package_release.py'
        stub.write_text(
            'import json, shutil, sys\n'
            'from pathlib import Path\n'
            'args = sys.argv[1:]\n'
            'if "--product" in args:\n'
            '    out = Path(args[args.index("--output-dir") + 1])\n'
            '    out.mkdir(parents=True, exist_ok=True)\n'
            '    src = Path(' + repr(str(FIXTURES / 'archives')) + ')\n'
            '    for path in sorted(src.iterdir()):\n'
            '        if path.name.endswith((".tar.gz", ".zip", "SHA256SUMS")):\n'
            '            shutil.copyfile(path, out / path.name)\n'
            '    sys.exit(0)\n'
            'if "--verify-archives" in args:\n'
            '    data = json.loads(Path(' + repr(str(FIXTURES / 'archives/candidates.json')) + ').read_text())\n'
            '    for name, digest in sorted(data["products"].items()):\n'
            '        print(f"Verified {name}-v1.3.0.tar.gz and {name}-v1.3.0.zip (10 files): identical trees")\n'
            '        print(f"Functional digest: {name} {digest}")\n'
            '    sys.exit(0)\n'
            'sys.exit(1)\n', encoding='utf-8')
        output_dir = self.base / 'packaged'
        code, output = self.run_helper('--package-only', '--output', str(output_dir), pty_run=False)
        self.assertEqual(code, 0, output)
        self.assertEqual((output_dir / 'candidates.json').read_bytes(),
                         (FIXTURES / 'archives/candidates.json').read_bytes())
        self.assertEqual(sorted(path.name for path in output_dir.iterdir()),
                         ['SHA256SUMS', 'candidates.json',
                          'hull-amber-v1.3.0.tar.gz', 'hull-amber-v1.3.0.zip',
                          'hull-jade-v1.3.0.tar.gz', 'hull-jade-v1.3.0.zip'])


if __name__ == '__main__':
    unittest.main()
