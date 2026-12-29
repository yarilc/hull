#!/usr/bin/env python3
"""Run an agent product's tests in its assembled product test tree.

Usage (from the repository root):

    python3 -I tools/product-tests.py [--product NAME|all] [--mode MODE] [-k PATTERN]

Without --mode the host suites run with tools/parallel_tests.py: the generic
test_wrapper, test_setup_wrapper and test_image_pins modules plus the product's
own test_*_agent.py modules. With --mode the product's assembled tree runs
tests/run-runtime.sh for that runner mode against the product image; when the
image is missing, the product's --hull-build command is printed instead. The
reference product is tested by the ordinary run, never here.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
GENERIC_HOST_MODULES = ('test_wrapper', 'test_setup_wrapper', 'test_image_pins')
RUNNER_MODES = ('runtime', 'wrapper', 'setup', 'setup-runtime', 'qualification',
                'network-feasibility', 'network', 'network-policy', 'mux', 'guard', 'guard-idle')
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


def reference_name(root=ROOT):
    try:
        return json.loads((Path(root) / 'agent/profile.json').read_text(encoding='utf-8'))['name']
    except (OSError, ValueError, KeyError):
        raise ProductTestsError('cannot read the reference product name from agent/profile.json') from None


def select_products(root, selection):
    assembler = load_assembler(root)
    names = assembler.list_products(root)
    reference = reference_name(root)
    if selection == 'all':
        selected = [name for name in names if name != reference]
        if not selected:
            raise ProductTestsError('no agent products to test')
        return selected
    if selection == reference:
        raise ProductTestsError(
            f'{selection}: the reference product is tested by the ordinary run, not product-tests')
    if selection not in names:
        raise ProductTestsError(f'unknown product: {selection}')
    return [selection]


def product_definition(root, name):
    path = Path(root) / 'products' / name / 'agent/profile.json'
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise ProductTestsError(f'{name}: cannot read {path}: {error}') from None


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

    shutil.copytree(tests, target_tests, ignore=ignore, symlinks=True)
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
            shutil.copy2(path, target)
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


def product_image(profile, env):
    image = env.get(profile['env_prefix'] + '_IMAGE')
    return image or profile['images']['agent'] + ':latest'


def image_exists(image, env):
    try:
        result = subprocess.run(['podman', 'image', 'exists', image], env=env,
                                capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def build_command(profile, image=None):
    prefix = profile['env_prefix']
    default = profile['images']['agent'] + ':latest'
    assignments = [prefix + '_NETWORK=unrestricted', prefix + '_MAINTENANCE=1']
    if image and image != default:
        assignments.append(prefix + '_IMAGE=' + image)
    return ' '.join(assignments + ['./' + profile['wrapper'], '--hull-build'])


def work_directory():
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
    parser.add_argument('--product', default='all', help='product name or all (default: all agent products)')
    parser.add_argument('--mode', help='runner mode to execute in the product image')
    parser.add_argument('-k', dest='pattern', default=None, help='select tests matching this pattern')
    args = parser.parse_args(argv)
    root = Path(root).resolve() if root is not None else ROOT
    env = os.environ.copy()
    env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    try:
        selected = select_products(root, args.product)
        if args.mode:
            runner_mode_argument(args.mode)
            missing = []
            for name in selected:
                profile = product_definition(root, name)
                image = product_image(profile, env)
                if not image_exists(image, env):
                    missing.append((profile, image))
            if missing:
                for profile, image in missing:
                    print(f'product-tests: {profile["name"]} image {image} is missing; '
                          'build it from the assembled tree:', file=sys.stderr)
                    print('  ' + build_command(profile, image), file=sys.stderr)
                return 1
        base, temporary = work_directory()
        try:
            failed = []
            for name in selected:
                tree = prepare_tree(root, name, base / name)
                if args.mode:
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
