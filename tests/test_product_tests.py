"""Checks for tools/product-tests.py: product trees, selection and runner modes."""
import importlib.util
import json
import shlex
from unittest.mock import patch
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

    def test_runner_forwards_product_images_and_guard_flags(self):
        tree = self.base / 'runner-tree'
        (tree / 'agent').mkdir(parents=True)
        (tree / 'tests').mkdir()
        shutil.copyfile(ROOT / 'products/hull-jasper/agent/profile.json', tree / 'agent/profile.json')
        shutil.copyfile(ROOT / 'tests/run-runtime.sh', tree / 'tests/run-runtime.sh')
        bin_dir = self.base / 'runner-bin'
        bin_dir.mkdir()
        log = self.base / 'runner-args'
        stub = bin_dir / 'podman'
        stub.write_text('#!' + sys.executable + '\n' + r'''import json,sys,os
args=sys.argv[1:]
with open(os.environ['RUNNER_LOG'],'a') as f: f.write(json.dumps(args)+'\n')
if args[0]=='info': print('false' if 'SELinux' in args[-1] else ('true' if 'Rootless' in args[-1] else '/run/podman.sock'))
elif args[:2]==['volume','create']: print('owned')
elif args[:2]==['volume','inspect']: print('/native/owned')
elif args[:2]==['image','inspect']: print('sha256:immutable')
elif args[0]=='run' and '--network=none' in args: sys.stdin.buffer.read()
''')
        stub.chmod(0o700)
        for mode in ('runtime', 'network', 'qualification', 'guard', 'guard-idle'):
            for engine in ('custom engine', ''):
                log.unlink(missing_ok=True)
                env = os.environ | {'PATH': str(bin_dir) + ':' + os.environ['PATH'], 'RUNNER_LOG': str(log),
                                    'HULL_JASPER_ENGINE_IMAGE': engine, 'HULL_GUARD_TOOLCHAIN': 'custom toolchain'}
                env.pop('CONTAINER_HOST', None)
                result = subprocess.run(['bash', str(tree / 'tests/run-runtime.sh'), *([] if mode == 'runtime' else ['--'+mode])],
                                        env=env, capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
                commands = [json.loads(line) for line in log.read_text().splitlines()]
                runner = next(args for args in commands if args[0]=='run' and '--network=none' not in args)
                values = [runner[index+1] for index, value in enumerate(runner[:-1]) if value=='--env']
                self.assertEqual([v for v in values if v.startswith('HULL_JASPER_ENGINE_IMAGE=')],
                                 ['HULL_JASPER_ENGINE_IMAGE='+engine] if engine else [])
                self.assertEqual([v for v in values if v.startswith('HULL_GUARD_TOOLCHAIN=')],
                                 ['HULL_GUARD_TOOLCHAIN='+('sha256:immutable' if mode.startswith('guard') else 'custom toolchain')])
                self.assertEqual('HULL_GUARD_TESTS=1' in values, mode.startswith('guard'))
                self.assertEqual('HULL_IDLE_TESTS=1' in values, mode=='guard-idle')
        for caller in ('direct', 'run_mode'):
            for engine in ('custom engine', ''):
                with self.subTest(caller=caller, engine=engine):
                    log.unlink(missing_ok=True)
                    env = os.environ | {'PATH': str(bin_dir) + ':' + os.environ['PATH'], 'RUNNER_LOG': str(log),
                                        'HULL_JASPER_ENGINE_IMAGE': engine, 'HULL_GUARD_TOOLCHAIN': 'custom toolchain'}
                    env.pop('CONTAINER_HOST', None)
                    if caller == 'direct':
                        result = subprocess.run(['bash', str(tree / 'tests/run-runtime.sh'), '-k', 'example'],
                                                env=env, capture_output=True, text=True, timeout=30)
                        self.assertEqual(result.returncode, 0, result.stderr)
                    else:
                        self.assertEqual(self.tool.run_mode(ROOT, 'hull-jasper', tree, 'runtime', 'example', env=env), 0)
                    commands = [json.loads(line) for line in log.read_text().splitlines()]
                    runner = next(args for args in commands if args[0] == 'run' and '--network=none' not in args)
                    values = [runner[index + 1] for index, value in enumerate(runner[:-1]) if value == '--env']
                    self.assertEqual([v for v in values if v.startswith('HULL_JASPER_ENGINE_IMAGE=')],
                                     ['HULL_JASPER_ENGINE_IMAGE=' + engine] if engine else [])
                    self.assertEqual([v for v in values if v.startswith('HULL_GUARD_TOOLCHAIN=')],
                                     ['HULL_GUARD_TOOLCHAIN=custom toolchain'])
                    self.assertEqual(runner[-5:], ['-p', 'test_runtime*.py', '-v', '-k', 'example'])

    def test_build_runs_hull_build_under_maintenance(self):
        tree = self.base / 'fake-build-tree'
        tree.mkdir()
        log = self.base / 'build.log'
        wrapper = tree / 'hull-core.sh'
        wrapper.write_text('#!/bin/sh\n'
                           'printf "%s|%s|%s|%s\\n" "$HULL_CORE_NETWORK" "$HULL_CORE_MAINTENANCE" "$PWD" "$*" > "$BUILD_LOG"\n')
        wrapper.chmod(0o755)
        env = {'PATH': os.environ['PATH'], 'BUILD_LOG': str(log)}
        profile = self.tool.product_definition(ROOT, 'hull-core')
        real_run = subprocess.run
        def run(command, **kwargs):
            if command[0].startswith('./'):
                return real_run(command, **kwargs)
            return subprocess.CompletedProcess(command, 0)
        with patch.object(self.tool.subprocess, 'run', side_effect=run), patch.object(self.tool, 'image_exists', return_value=True):
            code = self.tool.run_build(tree, profile, env)
        self.assertEqual(code, 0)
        self.assertEqual(log.read_text(encoding='utf-8').strip(),
                         f'unrestricted|1|{tree.resolve()}|--hull-build')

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
        self.assertIn('python3 -I tools/product-tests.py --product hull-amber --build', output)
        self.assertEqual(log.read_text(encoding='utf-8').splitlines(),
                         ['image exists localhost/hull-amber:latest', 'image exists localhost/hull-amber-engine:latest',
                          'image exists localhost/hull-amber-guard-toolchain:development'])
        self.assertFalse((self.hull_tmp / 'product-tests').exists())

    def test_image_resolution_and_shell_safe_preparation(self):
        profile = self.tool.product_definition(ROOT, 'hull-jasper')
        defaults = self.tool.product_images(profile, {})
        self.assertEqual(defaults, {'agent': 'localhost/hull-jasper:latest', 'engine': 'localhost/hull-jasper-engine:latest',
                                    'toolchain': 'localhost/hull-jasper-guard-toolchain:development'})
        env = {'HULL_JASPER_IMAGE': 'custom runtime; echo bad', 'HULL_JASPER_ENGINE_IMAGE': 'custom engine',
               'HULL_GUARD_TOOLCHAIN': 'tool$(touch bad)'}
        command = shlex.split(self.tool.build_command(profile, env))
        self.assertEqual(command[1:4], [key + '=' + value for key, value in env.items()])
        self.assertEqual(self.tool.product_images(profile, dict.fromkeys(env, '')), defaults)

    def test_every_mode_checks_all_prerequisites_before_assembly(self):
        profile = self.tool.product_definition(ROOT, 'hull-core')
        images = self.tool.product_images(profile, {})
        for mode in self.tool.RUNNER_MODES:
            roles = ('agent', 'engine', 'toolchain') if mode in ('runtime', 'network', 'qualification') else (
                ('agent', 'toolchain') if mode in ('guard', 'guard-idle') else ('agent',))
            self.assertEqual(self.tool.MODE_ROLES[mode], roles)
            for missing in roles:
                with self.subTest(mode=mode, missing=missing), patch.dict(os.environ, {}, clear=True), \
                        patch.object(self.tool, 'image_exists', side_effect=lambda image, env: image != images[missing]), \
                        patch.object(self.tool, 'work_directory') as work:
                    self.assertEqual(self.tool.main(['--product', 'hull-core', '--mode', mode, '-k', 'one'], ROOT), 1)
                    work.assert_not_called()

    def test_all_products_missing_prerequisites_are_reported_together(self):
        import contextlib
        import io
        error = io.StringIO()
        with patch.object(self.tool, 'image_exists', return_value=False), \
                patch.object(self.tool, 'work_directory') as work, contextlib.redirect_stderr(error):
            self.assertEqual(self.tool.main(['--product', 'all', '--mode', 'network', '-k', 'one'], ROOT), 1)
        work.assert_not_called()
        for name in self.tool.select_products(ROOT, 'all'):
            profile = self.tool.product_definition(ROOT, name)
            for role, image in self.tool.product_images(profile, os.environ).items():
                self.assertIn(f'{name} {role} image {image} is missing', error.getvalue())
            self.assertEqual(error.getvalue().count('--product '+name+' --build'), 1)

    def test_build_roles_stop_at_failed_role_and_verify_availability(self):
        profile = self.tool.product_definition(ROOT, 'hull-core')
        for failed in (None, 'agent', 'engine', 'toolchain'):
            calls = []
            def run(command, **kwargs):
                role = 'agent' if command[0].startswith('./') else ('engine' if command[-2].startswith('launcher') else 'toolchain')
                calls.append((role, command, kwargs))
                return subprocess.CompletedProcess(command, 17 if failed == role else 0)
            with self.subTest(failed=failed), patch.object(self.tool.subprocess, 'run', side_effect=run), \
                    patch.object(self.tool, 'image_exists', return_value=True):
                code = self.tool.run_build(self.base, profile, {'PATH': os.environ['PATH']})
            self.assertEqual(code, 17 if failed else 0)
            expected = ['agent', 'engine', 'toolchain']
            if failed: expected = expected[:expected.index(failed) + 1]
            self.assertEqual([role for role, _, _ in calls], expected)
            self.assertTrue(all(call[2]['env']['HULL_CORE_MAINTENANCE'] == '1' for call in calls))
            if not failed:
                self.assertEqual(calls[1][1][-2], 'launcher/engine/Containerfile')
                self.assertEqual(calls[2][1][-2], 'network/guard-build.Containerfile')

    def test_auxiliary_helper_ca_selection_and_isolated_product_imports(self):
        for product in ('hull-core', 'hull-jasper'):
            tree = self.base / product
            (tree / 'setup').mkdir(parents=True)
            log = tree / 'calls.json'
            bundle = tree / 'ca.pem'
            bundle.write_text('fixture CA')
            prefix = product.replace('-', '_').upper()
            (tree / 'setup/setup.py').write_text(
                'import json,os\nfrom pathlib import Path\n'
                'class SetupError(Exception): pass\n'
                f'class Profile:\n def env(self, name): return {prefix!r}+"_"+name\n'
                'PROFILE=Profile()\n'
                f'def system_ca_bundle(): return {str(bundle)!r}\n'
                'def selinux_enabled(env): return True\n'
                f'def build_image(root, recipe, tag, env, ca, *, selinux):\n Path({str(log)!r}).write_text(json.dumps([str(root),recipe,tag,ca,selinux]))\n')
            for recipe in ('launcher/engine/Containerfile', 'network/guard-build.Containerfile'):
                for trust in ('', '0', '1', 'invalid'):
                    env = os.environ | {prefix + '_TRUST_HOST_CA': trust}
                    result = subprocess.run([sys.executable, '-I', '-c', self.tool.AUXILIARY_BUILD, str(tree), recipe, 'custom-tag'],
                                            env=env, capture_output=True, text=True, timeout=10)
                    invalid = trust == 'invalid' and recipe.startswith('network')
                    self.assertEqual(result.returncode, int(invalid), result.stderr)
                    if not invalid:
                        opted_in = trust == '1' and recipe.startswith('network')
                        self.assertEqual(json.loads(log.read_text()), [str(tree), recipe, 'custom-tag',
                                                                      str(bundle) if opted_in else '', opted_in])
            env = os.environ | {prefix + '_TRUST_HOST_CA': '1', prefix + '_CA_BUNDLE': str(tree / 'missing')}
            result = subprocess.run([sys.executable, '-I', '-c', self.tool.AUXILIARY_BUILD, str(tree),
                                     'network/guard-build.Containerfile', 'tag'], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('readable regular file', result.stderr)

    def test_auxiliary_real_helper_builds_pinned_context_and_cleans_ca(self):
        tree = self.tool.prepare_tree(ROOT, 'hull-core', self.base / 'auxiliary-tree')
        stub = self.base / 'aux-bin'
        stub.mkdir()
        log = self.base / 'aux.jsonl'
        podman = stub / 'podman'
        podman.write_text('#!' + sys.executable + '\n' + r'''import json,os,sys
from pathlib import Path
args=sys.argv[1:]
with open(os.environ['AUX_LOG'],'a') as f: f.write(json.dumps(args)+'\n')
if args[:2]==['image','exists']:
    if os.environ.get('AUX_COLD')=='1' and '@sha256:' in args[-1] and not Path(os.environ['AUX_LOG']+'.pulled').exists(): sys.exit(1)
elif args[:2]==['image','inspect']:
    template=args[args.index('--format')+1]
    if template=='{{.Id}}':
        print('sha256:'+'1'*64)
    elif 'Architecture' in template:
        import platform
        print('linux '+('unsupported' if os.environ.get('AUX_NATIVE')=='bad' else ('arm64' if platform.machine()=='aarch64' else 'amd64')))
    else: print('linux')
elif args[0]=='pull':
    if os.environ.get('AUX_PULL_FAIL')=='1': sys.exit(17)
    Path(os.environ['AUX_LOG']+'.pulled').write_text(args[-1])
elif args[0]=='info': print('false')
elif args[0]=='build':
    if '--secret' in args:
        secret=Path(args[args.index('--secret')+1].split('src=',1)[1])
        assert secret.read_text()=='fixture CA'
        assert secret.stat().st_mode & 0o777==0o400
    sys.exit(int(os.environ.get('AUX_FAIL','0')))
''')
        podman.chmod(0o700)
        bundle = self.base / 'bundle.pem'
        bundle.write_text('fixture CA')
        env = os.environ | {'PATH': str(stub) + ':' + os.environ['PATH'], 'AUX_LOG': str(log),
                            'HULL_CORE_TRUST_HOST_CA': '1', 'HULL_CORE_CA_BUNDLE': str(bundle), 'TMPDIR': str(self.base)}
        for failure in ('0', '17'):
            log.unlink(missing_ok=True)
            result = subprocess.run([sys.executable, '-I', '-c', self.tool.AUXILIARY_BUILD, str(tree),
                                     'network/guard-build.Containerfile', 'fixture:tag'], env=env | {'AUX_FAIL': failure},
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0 if failure == '0' else 1, result.stderr)
            commands = [json.loads(line) for line in log.read_text().splitlines()]
            builds = [args for args in commands if args[0] == 'build']
            self.assertEqual(len(builds), 1)
            command = builds[0]
            self.assertIn('--pull=never', command)
            self.assertNotIn('--no-cache', command)
            self.assertIn('io.hull.product=hull-core', command)
            self.assertEqual(command[-1], str(tree / 'network'))
            secret = Path(command[command.index('--secret')+1].split('src=',1)[1])
            self.assertFalse(secret.exists())
            self.assertEqual(bundle.read_text(), 'fixture CA')
        for controls, success in (({'AUX_COLD': '1'}, True), ({'AUX_COLD': '1', 'AUX_PULL_FAIL': '1'}, False),
                                  ({'AUX_NATIVE': 'bad'}, False)):
            log.unlink(missing_ok=True)
            Path(str(log)+'.pulled').unlink(missing_ok=True)
            result = subprocess.run([sys.executable, '-I', '-c', self.tool.AUXILIARY_BUILD, str(tree),
                                     'launcher/engine/Containerfile', 'engine-tag'], env=env | controls,
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode == 0, success, result.stderr)
            commands = [json.loads(line) for line in log.read_text().splitlines()]
            pulls = [args for args in commands if args[0]=='pull']
            if controls.get('AUX_COLD'):
                self.assertEqual(len(pulls), 1)
                self.assertIn('@sha256:', pulls[0][1])
            if not success:
                self.assertFalse(any(args[0]=='build' for args in commands))
            self.assertFalse(any('--secret' in args for args in commands))

    def test_all_product_build_failure_continues_and_cleans_temporary_storage(self):
        holder = tempfile.TemporaryDirectory(dir=self.base)
        location = Path(holder.name)
        products = self.tool.select_products(ROOT, 'all')
        calls = []
        def build(tree, profile, env):
            calls.append(profile['name'])
            return 17 if profile['name'] == products[0] else 0
        with patch.object(self.tool, 'work_directory', return_value=(location, holder)), \
                patch.object(self.tool, 'prepare_tree', side_effect=lambda root, name, dest: dest), \
                patch.object(self.tool, 'run_build', side_effect=build):
            self.assertEqual(self.tool.main(['--product', 'all', '--build'], ROOT), 1)
        self.assertEqual(calls, products)
        self.assertFalse(location.exists())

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
