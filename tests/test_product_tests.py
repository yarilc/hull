"""Checks for tools/product-tests.py: product trees, selection and runner modes."""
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
from sandbox_profile import test_setting  # noqa: E402
import test_products  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'tools/product-tests.py'


def load_tool():
    spec = importlib.util.spec_from_file_location('product_tests_module', TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ProductTestsToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = load_tool()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='hull-product-tests-',
                                               dir=test_setting('TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.hull_tmp = self.base / 'tmp'
        self.hull_tmp.mkdir(mode=0o700)

    def test_tree_layout_and_overlay(self):
        destination = self.base / 'product-tests' / 'hull-amber'
        tree = self.tool.prepare_tree(ROOT, 'hull-amber', destination)
        self.assertEqual(tree, destination)
        self.assertTrue((tree / 'hull-amber.sh').is_file())
        self.assertTrue((tree / 'hull-amber.sh').stat().st_mode & 0o111)
        profile = json.loads((tree / 'agent/profile.json').read_text(encoding='utf-8'))
        self.assertEqual(profile['name'], 'hull-amber')
        self.assertIn('CLAUDE_CODE_VERSION', (tree / 'Containerfile').read_text(encoding='utf-8'))
        tests = tree / 'tests'
        self.assertTrue((tests / 'test_wrapper.py').is_file())
        self.assertTrue((tests / 'wrapper_harness.py').is_file())
        self.assertFalse((tests / 'products').exists())
        overlay_file = tests / 'test_wrapper_agent.py'
        self.assertTrue(overlay_file.is_file())
        self.assertEqual(overlay_file.read_bytes(),
                         (ROOT / 'tests/products/hull-amber/test_wrapper_agent.py').read_bytes())
        self.assertFalse((tests / 'test_policy_agent.py').exists())
        modules = self.tool.host_module_names(tree)
        self.assertEqual(modules[:3], ['test_wrapper', 'test_setup_wrapper', 'test_image_pins'])
        self.assertIn('test_wrapper_agent', modules)
        self.assertNotIn('test_policy_agent', modules)

    def test_refusal_of_unknown_product(self):
        env = os.environ | {'HULL_TEST_TMPDIR': str(self.hull_tmp)}
        result = subprocess.run(
            [sys.executable, '-I', str(TOOL), '--product', 'no-such-product'],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unknown product: no-such-product', result.stderr)
        self.assertFalse((self.hull_tmp / 'product-tests').exists())

    def test_reference_product_and_all_selection(self):
        names = self.tool.select_products(ROOT, 'all')
        self.assertIn('hull-core', names)
        self.assertEqual(self.tool.select_products(ROOT, 'hull-core'), ['hull-core'])
        modules = self.tool.host_module_names(ROOT)
        self.assertIn('test_wrapper', modules)

    def test_prepare_writes_the_tree_and_runs_nothing(self):
        destination = self.base / 'prepared'
        destination.mkdir(mode=0o700)
        env = os.environ | {'HULL_TEST_TMPDIR': str(self.hull_tmp)}
        result = subprocess.run(
            [sys.executable, '-I', str(TOOL), '--product', 'hull-core', '--prepare', str(destination)],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, '')
        profile = json.loads((destination / 'agent/profile.json').read_text(encoding='utf-8'))
        self.assertEqual(profile['name'], 'hull-core')
        self.assertTrue((destination / 'hull-core.sh').is_file())
        self.assertTrue((destination / 'tests/test_wrapper.py').is_file())
        self.assertFalse((destination / 'tests/products').exists())
        version = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
        version_run = subprocess.run(['bash', str(destination / 'hull-core.sh'), '--hull-version'],
                                     cwd=destination, capture_output=True, text=True, timeout=60)
        self.assertEqual(version_run.returncode, 0, version_run.stdout + version_run.stderr)
        self.assertIn(f'hull-core {version}', version_run.stdout)

    def test_assembly_work_directory_default_and_override(self):
        from unittest.mock import patch
        with patch.dict(os.environ, {'HULL_TEST_TMPDIR': ''}):
            base, holder = self.tool.work_directory()
            self.addCleanup(holder.cleanup)
            self.assertTrue(base.is_dir())
            self.assertEqual(base.parent.stat().st_mode & 0o777, 0o700)
        with patch.dict(os.environ, {'HULL_TEST_TMPDIR': str(self.hull_tmp)}):
            base, holder = self.tool.work_directory()
            self.assertEqual(base, self.hull_tmp / 'product-tests')
            self.assertIsNone(holder)

    def test_runner_staging_and_cleanup(self):
        bin_dir = self.base / 'bin'
        bin_dir.mkdir()
        podman = bin_dir / 'podman'
        podman.write_text('#!' + sys.executable + '\n' + r'''import json, os, signal, sys
from pathlib import Path
args = sys.argv[1:]
with open(os.environ['LOG'], 'a') as log:
    log.write(json.dumps(args) + '\n')
if args[0] == 'info':
    print({'{{.Host.Security.Rootless}}': 'true',
           '{{.Host.RemoteSocket.Path}}': '/run/user/1000/podman.sock',
           '{{.Host.Security.SELinuxEnabled}}': os.environ['SELINUX']}[args[-1]])
elif args[:2] == ['volume', 'create']:
    count = Path(os.environ['COUNT'])
    number = int(count.read_text()) + 1 if count.exists() else 1
    count.write_text(str(number))
    print('volume-' + str(number))
elif args[:2] == ['volume', 'inspect']:
    bad = os.environ['FAIL'] == 'bad-state' and args[-1] == 'volume-1' or os.environ['FAIL'] == 'bad-copy' and args[-1] == 'volume-2'
    print(('/tmp/' if bad else '/native/') + args[-1])
elif args[0] == 'run':
    if '--network=none' in args:
        sys.stdin.buffer.read()
        sys.exit(12 if os.environ['FAIL'] == 'copy' else 0)
    if os.environ['FAIL'] == 'interrupt':
        os.kill(os.getppid(), signal.SIGTERM)
    sys.exit(13 if os.environ['FAIL'] == 'runner' else 0)
''')
        podman.chmod(0o700)
        with tempfile.TemporaryDirectory(dir='/tmp') as reserved:
            for kind, selinux, failure, staged in (
                    ('safe', 'false', '', False), ('reserved', 'false', '', True),
                    ('writable', 'false', '', True), ('safe', 'true', '', True),
                    ('safe', 'true', 'copy', True), ('safe', 'true', 'runner', True),
                    ('safe', 'true', 'interrupt', True), ('safe', 'true', 'bad-state', False),
                    ('safe', 'true', 'bad-copy', True)):
                with self.subTest(kind=kind, selinux=selinux, failure=failure):
                    parent = Path(reserved) if kind == 'reserved' else self.base / 'tmp-similar'
                    parent.mkdir(exist_ok=True)
                    parent.chmod(0o777 if kind == 'writable' else 0o700)
                    checkout = parent / 'checkout'
                    checkout.mkdir(exist_ok=True)
                    (checkout / 'agent').mkdir(exist_ok=True)
                    shutil.copyfile(ROOT / 'products/hull-core/agent/profile.json', checkout / 'agent/profile.json')
                    (checkout / 'tests').mkdir(exist_ok=True)
                    shutil.copyfile(ROOT / 'tests/run-runtime.sh', checkout / 'tests/run-runtime.sh')
                    log, count = self.base / 'runner.log', self.base / 'count'
                    log.unlink(missing_ok=True)
                    count.unlink(missing_ok=True)
                    env = os.environ | {'PATH': str(bin_dir) + ':' + os.environ['PATH'],
                                        'LOG': str(log), 'COUNT': str(count), 'SELINUX': selinux, 'FAIL': failure}
                    env.pop('CONTAINER_HOST', None)
                    result = subprocess.run(['bash', str(checkout / 'tests/run-runtime.sh')], env=env,
                                            capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, {'': 0, 'copy': 12, 'runner': 13, 'interrupt': 143, 'bad-state': 1, 'bad-copy': 1}[failure],
                                     result.stdout + result.stderr)
                    commands = [json.loads(line) for line in log.read_text().splitlines()]
                    self.assertEqual(commands.count(['volume', 'create']), 2 if staged else 1)
                    self.assertIn(['volume', 'rm', '--force', 'volume-1'], commands)
                    if failure in ('bad-state', 'bad-copy'):
                        self.assertIn('overlaps a reserved guest mount', result.stderr)
                        self.assertFalse(any(a[0] == 'run' for a in commands))
                        if staged:
                            self.assertIn(['volume', 'rm', '--force', 'volume-2'], commands)
                        continue
                    copies = [a for a in commands if '--network=none' in a]
                    self.assertEqual(len(copies), int(staged))
                    if staged:
                        self.assertIn(['volume', 'rm', '--force', 'volume-2'], commands)
                        self.assertIn('/native/volume-2:/native/volume-2:rw' + (',z' if selinux == 'true' else ''), copies[0])
                        self.assertIn('/native/volume-1:/native/volume-1:rw' + (',z' if selinux == 'true' else ''), copies[0])
                    runners = [a for a in commands if a[0] == 'run' and '--network=none' not in a]
                    if failure == 'copy':
                        self.assertFalse(runners)
                    else:
                        expected = '/native/volume-2' if staged else str(checkout.resolve())
                        self.assertIn(f'{expected}:{expected}:rw', runners[0])
                        self.assertIn('/native/volume-1:/native/volume-1:rw' + (',z' if selinux == 'true' else ''), runners[0])
                        self.assertIn('/run/user/1000/podman.sock:/run/podman/podman.sock:rw', runners[0])
                        self.assertEqual('label=disable' in runners[0], selinux == 'true')

    def test_build_runs_hull_build_under_maintenance(self):
        tree = self.base / 'fake-build-tree'
        tree.mkdir()
        log = self.base / 'build.log'
        wrapper = tree / 'hull-core.sh'
        wrapper.write_text('#!/bin/sh\n'
                           'printf "%s|%s|%s|%s\\n" "$HULL_CORE_NETWORK" "$HULL_CORE_MAINTENANCE" "$PWD" "$*" > "$BUILD_LOG"\n')
        wrapper.chmod(0o755)
        env = {'PATH': os.environ['PATH'], 'BUILD_LOG': str(log)}
        profile = {'name': 'hull-core', 'wrapper': 'hull-core.sh', 'env_prefix': 'HULL_CORE'}
        code = self.tool.run_build(tree, profile, env)
        self.assertEqual(code, 0)
        self.assertEqual(log.read_text(encoding='utf-8').strip(),
                         f'unrestricted|1|{tree}|--hull-build')

    def test_runner_mode_without_an_image_prints_the_build_command(self):
        bin_dir = self.base / 'bin'
        bin_dir.mkdir()
        log = self.base / 'podman.log'
        podman = bin_dir / 'podman'
        podman.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$PODMAN_LOG"\nexit 1\n')
        podman.chmod(0o755)
        env = os.environ | {'HULL_TEST_TMPDIR': str(self.hull_tmp), 'PODMAN_LOG': str(log),
                            'PATH': str(bin_dir) + ':' + os.environ['PATH']}
        result = subprocess.run(
            [sys.executable, '-I', str(TOOL), '--product', 'hull-amber', '--mode', 'network'],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        output = result.stdout + result.stderr
        self.assertIn('localhost/hull-amber:latest', output)
        self.assertIn('HULL_AMBER_NETWORK=unrestricted HULL_AMBER_MAINTENANCE=1 '
                      './hull-amber.sh --hull-build', output)
        self.assertEqual(log.read_text(encoding='utf-8').strip(), 'image exists localhost/hull-amber:latest')
        self.assertFalse((self.hull_tmp / 'product-tests').exists())

    def test_failing_product_case_returns_nonzero(self):
        checkout = test_products.copy_checkout(ROOT, self.base / 'checkout')
        shutil.copy2(ROOT / 'tools/parallel_tests.py', checkout / 'tools/parallel_tests.py')
        shutil.copy2(TOOL, checkout / 'tools/product-tests.py')
        ignore = shutil.ignore_patterns('__pycache__', '*.pyc')
        shutil.copytree(ROOT / 'tests', checkout / 'tests', ignore=ignore)
        overlay = checkout / 'tests/products/hull-amber/test_failing_agent.py'
        overlay.write_text('import unittest\n\n'
                           'class FailingAgentCase(unittest.TestCase):\n'
                           '    def test_forced_failure(self):\n'
                           '        self.fail("synthetic failing product case")\n', encoding='utf-8')
        env = os.environ | {'HULL_TEST_TMPDIR': str(self.hull_tmp)}
        result = subprocess.run(
            [sys.executable, '-I', str(checkout / 'tools/product-tests.py'),
             '--product', 'hull-amber', '-k', 'test_forced_failure'],
            cwd=checkout, env=env, capture_output=True, text=True, timeout=180)
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn('test_forced_failure', output)
        self.assertIn('synthetic failing product case', output)

    def test_default_run_does_not_discover_tests_products(self):
        for directory in (ROOT / 'tests/products').rglob('__init__.py'):
            self.assertTrue(directory.is_relative_to(ROOT / 'tests/products'))
            self.fail(f'products test directory must not be a package: {directory}')
        result = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'tools/parallel_tests.py'),
             '-p', 'test_*_agent.py', '--durations', '0'],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 5, result.stdout + result.stderr)
        self.assertIn('NO TESTS RAN', result.stdout)
        self.assertNotIn('_agent', result.stdout)


if __name__ == '__main__':
    unittest.main()
