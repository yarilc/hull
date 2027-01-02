#!/usr/bin/env python3
"""Run a product's tests in its assembled product test tree.

Usage (from the repository root):

    python3 -I tools/product-tests.py [--product NAME|all] [--mode MODE] [-k PATTERN]
    python3 -I tools/product-tests.py [--product NAME|all] --build
    python3 -I tools/product-tests.py [--product NAME|all] --prepare DIR

Without --mode the host suites run with tools/parallel_tests.py: the generic
test_wrapper, test_setup_wrapper and test_image_pins modules plus the product's
own test_*_agent.py modules. With --mode the product's assembled tree runs
tests/run-runtime.sh for that runner mode against the product image; when the
required image is missing, its product preparation command is printed instead.
--build prepares runtime, engine and guard toolchain images, and
--prepare writes the test tree into an empty directory and runs nothing. Every
product definition, including the reference product, runs in its own tree.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
GENERIC_HOST_MODULES = ('test_wrapper', 'test_setup_wrapper', 'test_image_pins')
RUNNER_MODES = ('runtime', 'wrapper', 'setup', 'setup-runtime', 'qualification',
                'network-feasibility', 'network', 'network-policy', 'mux', 'guard', 'guard-idle')
MODE_ROLES = {mode: ('agent',) for mode in RUNNER_MODES}
for _mode in ('runtime', 'network', 'qualification'):
    MODE_ROLES[_mode] = ('agent', 'engine', 'toolchain')
for _mode in ('guard', 'guard-idle'):
    MODE_ROLES[_mode] = ('agent', 'toolchain')
_ASSEMBLERS = {}


class ProductTestsError(Exception):
    """A selected product, mode or test tree cannot be used."""


def load_assembler(root=ROOT):
    root = Path(root).resolve()
    key = str(root)
    if key not in _ASSEMBLERS:
        path = root / 'tools/assemble.py'
        spec = importlib.util.spec_from_file_location('product_tests_assemble_' + str(abs(hash(key))), path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _ASSEMBLERS[key] = module
    return _ASSEMBLERS[key]


def select_products(root, selection):
    assembler = load_assembler(root)
    names = assembler.list_products(root)
    if not names:
        raise ProductTestsError('no product definitions found')
    if selection == 'all':
        return names
    if selection not in names:
        raise ProductTestsError(f'unknown product: {selection}')
    return [selection]


def product_definition(root, name):
    path = Path(root) / 'products' / name / 'agent/profile.json'
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise ProductTestsError(f'{name}: cannot read {path}: {error}') from None


def copy_tree(source, destination, *, ignore=None, symlinks=False):
    """Copy a tree with directories, mode-preserving files and optional symlinks."""
    source = Path(source)
    destination = Path(destination)
    names = sorted(os.listdir(source))
    skipped = set(ignore(source, names)) if ignore is not None else set()
    os.makedirs(destination, exist_ok=True)
    for name in names:
        if name in skipped:
            continue
        src = source / name
        dst = destination / name
        if src.is_symlink() and symlinks:
            os.symlink(os.readlink(src), dst)
        elif src.is_dir():
            copy_tree(src, dst, ignore=ignore, symlinks=symlinks)
        else:
            shutil.copy(src, dst)


def prepare_tree(root, name, destination):
    """Assemble ``name`` at ``destination`` and overlay its product test files."""
    root = Path(root)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    holder = Path(tempfile.mkdtemp(prefix='.assemble-', dir=str(destination.parent)))
    try:
        load_assembler(root).build(name, holder, root=root)
        built = holder / name
        if destination.is_symlink() or destination.is_file():
            destination.unlink()
        elif destination.exists():
            shutil.rmtree(destination)
        os.replace(str(built), str(destination))
    finally:
        shutil.rmtree(holder, ignore_errors=True)

    tests = root / 'tests'
    if not tests.is_dir():
        raise ProductTestsError(f'{name}: missing tests directory: {tests}')
    target_tests = destination / 'tests'

    def ignore(directory, entries):
        ignored = {'__pycache__'}
        if Path(directory).resolve() == tests.resolve():
            ignored.add('products')
        return [entry for entry in entries if entry in ignored or entry.endswith('.pyc')]

    copy_tree(tests, target_tests, ignore=ignore, symlinks=True)
    overlay = tests / 'products' / name
    if overlay.is_dir():
        for path in sorted(overlay.rglob('*')):
            relative = path.relative_to(overlay)
            if any(part == '__pycache__' for part in relative.parts) or path.suffix == '.pyc':
                continue
            target = target_tests / relative
            if path.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, target)
    return destination


def host_module_names(tree):
    tests = Path(tree) / 'tests'
    names = [module for module in GENERIC_HOST_MODULES if (tests / (module + '.py')).is_file()]
    names += sorted({path.stem for path in tests.glob('test_*_agent.py') if path.is_file()})
    return list(dict.fromkeys(names))


def runner_mode_argument(mode):
    normalized = mode[2:] if mode.startswith('--') else mode
    if normalized not in RUNNER_MODES:
        raise ProductTestsError(f'unknown runner mode: {mode}')
    if normalized == 'runtime':
        return []
    return ['--' + normalized]


def product_images(profile, env):
    prefix = profile['env_prefix']
    images = profile['images']
    return {
        'agent': env.get(prefix + '_IMAGE') or images['agent'] + ':latest',
        'engine': env.get(prefix + '_ENGINE_IMAGE') or (images.get('engine') or images['agent'] + '-engine') + ':latest',
        'toolchain': env.get('HULL_GUARD_TOOLCHAIN') or images['toolchain'] + ':development',
    }


def product_image(profile, env):
    return product_images(profile, env)['agent']


def image_exists(image, env):
    try:
        result = subprocess.run(['podman', 'image', 'exists', image], env=env,
                                capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def build_command(profile, env=None):
    env = {} if env is None else env
    defaults = product_images(profile, {})
    images = product_images(profile, env)
    variables = {'agent': profile['env_prefix'] + '_IMAGE',
                 'engine': profile['env_prefix'] + '_ENGINE_IMAGE', 'toolchain': 'HULL_GUARD_TOOLCHAIN'}
    assignments = [variables[role] + '=' + images[role] for role in variables if images[role] != defaults[role]]
    return shlex.join(['env', *assignments, 'python3', '-I', 'tools/product-tests.py',
                       '--product', profile['name'], '--build'])


AUXILIARY_BUILD = """
import importlib.util, os, sys
from pathlib import Path
root, recipe, tag = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
spec = importlib.util.spec_from_file_location('product_setup', root / 'setup/setup.py')
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)
env = dict(os.environ)
try:
    ca = ''
    if recipe == 'network/guard-build.Containerfile':
        trust = env.get(setup.PROFILE.env('TRUST_HOST_CA'), '')
        if trust not in ('', '0', '1'):
            raise setup.SetupError('Host CA trust must be 0 or 1.')
        if trust == '1':
            ca = env.get(setup.PROFILE.env('CA_BUNDLE')) or setup.system_ca_bundle()
            if not Path(ca).is_file() or not os.access(ca, os.R_OK):
                raise setup.SetupError('The selected CA bundle must be a readable regular file: ' + ca)
    setup.build_image(root, recipe, tag, env, ca, selinux=setup.selinux_enabled(env) if ca else False)
except setup.SetupError as error:
    print(str(error), file=sys.stderr)
    sys.exit(1)
"""


def work_directory():
    """Honor assembly storage; run-runtime stages unsuitable paths independently."""
    parent = os.environ.get('HULL_TEST_TMPDIR')
    if parent:
        base = Path(parent) / 'product-tests'
        base.mkdir(parents=True, exist_ok=True)
        return base, None
    temporary = tempfile.TemporaryDirectory(prefix='hull-product-tests-')
    base = Path(temporary.name) / 'product-tests'
    base.mkdir(mode=0o700)
    return base, temporary


def run_host(root, name, tree, pattern=None):
    modules = host_module_names(tree)
    command = [sys.executable, '-B', str(Path(root) / 'tools/parallel_tests.py'),
               '-s', str(Path(tree) / 'tests')]
    if pattern:
        command += ['-k', pattern]
    command += modules
    env = os.environ.copy()
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    print(f'==> {name}: host product tests', flush=True)
    return subprocess.run(command, env=env).returncode


def run_build(tree, profile, env):
    env = dict(env)
    prefix = profile['env_prefix']
    env[prefix + '_NETWORK'] = 'unrestricted'
    env[prefix + '_MAINTENANCE'] = '1'
    images = product_images(profile, env)
    commands = {
        'agent': ['./' + profile['wrapper'], '--hull-build'],
        'engine': [sys.executable, '-I', '-c', AUXILIARY_BUILD, str(tree), 'launcher/engine/Containerfile', images['engine']],
        'toolchain': [sys.executable, '-I', '-c', AUXILIARY_BUILD, str(tree), 'network/guard-build.Containerfile', images['toolchain']],
    }
    for role, command in commands.items():
        print(f'==> {profile["name"]}: build {role} {images[role]}', flush=True)
        try:
            code = subprocess.run(command, cwd=str(tree), env=env).returncode
        except OSError as error:
            print(f'product-tests: {profile["name"]} {role}: {error}', file=sys.stderr)
            return 1
        if code or not image_exists(images[role], env):
            print(f'product-tests: {profile["name"]} {role} preparation failed: {images[role]}', file=sys.stderr)
            return code or 1
    return 0


def run_mode(root, name, tree, mode, pattern=None, env=None):
    env = os.environ.copy() if env is None else dict(env)
    runner_args = runner_mode_argument(mode)
    command = ['bash', str(Path(tree) / 'tests/run-runtime.sh'), *runner_args]
    if pattern:
        command += ['-k', pattern]
    print(f'==> {name}: runner mode {mode}', flush=True)
    return subprocess.run(command, env=env, cwd=tree).returncode


def main(argv=None, root=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--product', default='all', help='product name or all (default: all products)')
    parser.add_argument('--mode', help='runner mode to execute in the product image')
    parser.add_argument('--build', action='store_true', help='prepare runtime, engine and guard toolchain images')
    parser.add_argument('--prepare', metavar='DIR', help='write the test tree into an empty directory and stop')
    parser.add_argument('-k', dest='pattern', default=None, help='select tests matching this pattern')
    args = parser.parse_args(argv)
    root = Path(root).resolve() if root is not None else ROOT
    env = os.environ.copy()
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    try:
        if args.build and args.mode:
            raise ProductTestsError('--build cannot be combined with --mode')
        if args.prepare and (args.mode or args.build):
            raise ProductTestsError('--prepare cannot be combined with --mode or --build')
        selected = select_products(root, args.product)
        if args.prepare:
            destination = Path(args.prepare).resolve()
            if destination.exists() and (destination.is_symlink() or not destination.is_dir()
                                         or any(destination.iterdir())):
                raise ProductTestsError(f'--prepare destination must be an empty directory: {destination}')
            if len(selected) == 1:
                prepare_tree(root, selected[0], destination)
            else:
                destination.mkdir(parents=True, exist_ok=True)
                for name in selected:
                    prepare_tree(root, name, destination / name)
            return 0
        if args.mode:
            runner_mode_argument(args.mode)
            missing = []
            mode = args.mode.removeprefix('--')
            for name in selected:
                profile = product_definition(root, name)
                images = product_images(profile, env)
                absent = [(role, images[role]) for role in MODE_ROLES[mode] if not image_exists(images[role], env)]
                if absent:
                    missing.append((profile, absent))
            if missing:
                for profile, absent in missing:
                    for role, image in absent:
                        print(f'product-tests: {profile["name"]} {role} image {image} is missing', file=sys.stderr)
                    print('  From the monorepo root: ' + build_command(profile, env), file=sys.stderr)
                return 1
        base, temporary = work_directory()
        try:
            failed = []
            for name in selected:
                tree = prepare_tree(root, name, base / name)
                profile = product_definition(root, name)
                if args.build:
                    code = run_build(tree, profile, env)
                elif args.mode:
                    code = run_mode(root, name, tree, args.mode, args.pattern, env)
                else:
                    code = run_host(root, name, tree, args.pattern)
                if code != 0:
                    failed.append(name)
            if failed:
                print('product-tests: failed: ' + ', '.join(failed), file=sys.stderr)
                return 1
            return 0
        finally:
            if temporary is not None:
                temporary.cleanup()
    except ProductTestsError as error:
        print(f'product-tests: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
