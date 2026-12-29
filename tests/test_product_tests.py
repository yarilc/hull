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
