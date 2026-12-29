#!/usr/bin/env python3
"""Assemble a Hull product from its definition under products/<name>/.

Usage (from the repository root):
  python3 -I tools/assemble.py list
  python3 -I tools/assemble.py build <name|all> --output DIR
  python3 -I tools/assemble.py check
  python3 -I tools/assemble.py sync-root

The tool uses only the standard library and runs on Python 3.9 or later.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PRODUCTS_DIR = 'products'
CONTAINERFILE_BASE = 'Containerfile.base'
WRAPPER_ENTRY_SH = 'hull-core.sh'
WRAPPER_ENTRY_PS1 = 'hull-core.ps1'
SHARED_DIRECTORIES = ('launcher', 'network', 'setup')
FAMILY_FILES = ('LICENSE', 'VERSION', 'CHANGELOG.md', 'docs/network-contract.md')
REQUIRED_FILES = ('agent/profile.json', 'agent/policies/default.json', 'agent/help.txt', 'Containerfile.agent')
OPTIONAL_FILES = ('agent/readme-notes.md', 'agent/setup-notes.md', 'agent/hooks.sh')
SOURCE_DIRECTORIES = ('launcher', 'network', 'setup', 'docs', 'products', 'agent', 'help')
RENDERED_GUIDES = ('linux', 'macos', 'windows', 'toolchains', 'mirrors', 'security', 'setup')
FAMILY_DOCUMENTS = ('network-contract',)
MAINTAINER_DOCUMENTS = ('launcher-contract', 'launcher-test-map', 'propagation', 'validation', 'release-cycles')
RESERVED_DOCUMENT_NAMES = frozenset(RENDERED_GUIDES + FAMILY_DOCUMENTS + MAINTAINER_DOCUMENTS)
GUIDE_NAME = re.compile(r'[a-z0-9][a-z0-9._-]*\.md')
SKIPPED_PARTS = frozenset(('__pycache__', 'bin'))
SCALARS = ('AGENT_NAME', 'AGENT_DISPLAY_NAME', 'AGENT_WRAPPER', 'AGENT_ENV_PREFIX', 'AGENT_LABEL_NAMESPACE',
           'AGENT_IMAGE', 'AGENT_PROXY_IMAGE', 'AGENT_HOME', 'AGENT_COMMAND', 'AGENT_EXEC', 'AGENT_CONFIG_DIR_ENV',
           'AGENT_CONFIG_HOME', 'AGENT_PRIVATE_SHARED_DIRS', 'AGENT_APPROVAL_BYPASS_ENV', 'AGENT_EXEC_TMP')
ARRAYS = ('AGENT_SHARED_DIRS', 'AGENT_CACHE_DIRS', 'AGENT_SCRATCH_DIRS', 'AGENT_INSTALL_FILES',
          'AGENT_CREDENTIALS', 'AGENT_POLICY_HOSTS', 'AGENT_SESSION_ENV', 'AGENT_RESTRICTED_ENV',
          'AGENT_PROVIDER_ENV', 'AGENT_UNSET_ENV', 'AGENT_RESERVED_ENV')
DOCUMENTED_HOOKS = frozenset(('agent_validate', 'agent_approval_bypass', 'agent_command_args',
                              'agent_environment', 'agent_mounts', 'agent_build_args'))
BARE_VALUE = re.compile(r'[A-Za-z0-9_./:=@%+,-]+')
SHELLCHECK_DIRECTIVE = '# shellcheck shell=bash disable=SC2034,SC2154'
HOOK_PRINT_LIMIT = 400
_MODULES = {}


class AssembleError(Exception):
    """A product definition, destination or root consistency error."""


def _module(root, name):
    key = (str(Path(root).resolve()), name)
    if key not in _MODULES:
        path = Path(root) / 'network' / (name + '.py')
        module_name = 'assemble_' + name + '_' + str(abs(hash(key)))
        spec = importlib.util.spec_from_file_location(module_name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _MODULES[key] = module
    return _MODULES[key]


def _render_docs_module(root):
    key = (str(Path(root).resolve()), 'render_docs')
    if key not in _MODULES:
        path = Path(root) / 'tools' / 'render_docs.py'
        module_name = 'assemble_render_docs_' + str(abs(hash(key)))
        spec = importlib.util.spec_from_file_location(module_name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _MODULES[key] = module
    return _MODULES[key]


def _root_profile_name(root):
    path = Path(root) / 'agent/profile.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        name = data['name']
    except (OSError, ValueError, KeyError, TypeError):
        raise AssembleError(f'cannot read the root product name from {path}') from None
    if not isinstance(name, str) or not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', name):
        raise AssembleError(f'invalid root product name in {path}')
    return name


def _product_names(root):
    directory = Path(root) / PRODUCTS_DIR
    if not directory.is_dir():
        return []
    return sorted(path.name for path in directory.iterdir() if path.is_dir())


def list_products(root=ROOT):
    """Return the sorted product definition names."""
    return _product_names(root)


def _read_bytes(path, product, where):
    try:
        return path.read_bytes()
    except OSError as error:
        raise AssembleError(f'product {product!r}: cannot read {where}: {error}') from None


def _definition_files(directory, product):
    """Walk the definition, refusing symlinks and returning relative file paths."""
    files = []
    for current, directories, names in os.walk(directory, followlinks=False):
        current_path = Path(current)
        for name in list(directories) + list(names):
            path = current_path / name
            rel = path.relative_to(directory).as_posix()
            if path.is_symlink():
                raise AssembleError(f'product {product!r}: symbolic link not allowed: {rel}')
        for name in names:
            path = current_path / name
            files.append(path.relative_to(directory).as_posix())
    return sorted(files)


def _validate_definition(name, root):
    root = Path(root)
    directory = root / PRODUCTS_DIR / name
    if not directory.is_dir():
        raise AssembleError(f'product {name!r}: definition directory missing: {PRODUCTS_DIR}/{name}')
    if directory.is_symlink():
        raise AssembleError(f'product {name!r}: definition directory is a symbolic link: {PRODUCTS_DIR}/{name}')
    files = _definition_files(directory, name)
    file_set = set(files)
    for required in REQUIRED_FILES:
        if required not in file_set:
            raise AssembleError(f'product {name!r}: missing required file: {required}')
    for rel in files:
        data = _read_bytes(directory / rel, name, rel)
        if b'\r' in data and b'\0' not in data:
            raw_lines = data.split(b'\n')
            number = next(index for index, line in enumerate(raw_lines, 1) if b'\r' in line)
            offending = raw_lines[number - 1].decode('utf-8', errors='replace').strip()[:120]
            raise AssembleError(f'product {name!r}: carriage return in {rel}:{number}: {offending}')
    profile_path = directory / 'agent/profile.json'
    agent_profile = _module(root, 'agent_profile')
    try:
        profile = agent_profile.load(profile_path)
    except Exception as error:
        raise AssembleError(f'product {name!r}: agent/profile.json: {error}') from None
    if profile.name != name:
        raise AssembleError(f"product {name!r}: agent/profile.json names {profile.name!r}")
    policy_path = directory / 'agent/policies/default.json'
    try:
        policy_value = json.loads(_read_bytes(policy_path, name, 'agent/policies/default.json').decode('utf-8'))
    except (UnicodeDecodeError, ValueError) as error:
        raise AssembleError(f'product {name!r}: agent/policies/default.json: {error}') from None
    policy_module = _module(root, 'policy')
    try:
        policy_module.validate(policy_value, profile.policy_rules())
    except Exception as error:
        raise AssembleError(f'product {name!r}: agent/policies/default.json: {error}') from None
    allowed = set(REQUIRED_FILES) | set(OPTIONAL_FILES) | set(profile.install_files)
    guides = []
    for rel in files:
        parts = rel.split('/')
        if len(parts) == 2 and parts[0] == 'docs' and GUIDE_NAME.fullmatch(parts[1]):
            stem = parts[1][:-3]
            if stem in RESERVED_DOCUMENT_NAMES:
                raise AssembleError(f'product {name!r}: product guide reuses a reserved name: {rel}')
            allowed.add(rel)
            guides.append(rel)
    for rel in files:
        if rel not in allowed:
            raise AssembleError(f'product {name!r}: unlisted file: {rel}')
    collision_directories = ('launcher', 'network', 'setup', 'agent', 'docs', 'help')
    reserved_paths = frozenset((
        'VERSION', 'LICENSE', 'CHANGELOG.md', f'{name}.sh', f'{name}.ps1',
        'Containerfile', '.containerignore', 'README.md'))
    for rel in profile.install_files:
        if rel not in file_set:
            raise AssembleError(f'product {name!r}: install file missing: {rel}')
        normalized = posixpath.normpath(rel)
        if normalized in reserved_paths or any(
                normalized == directory or normalized.startswith(directory + '/')
                for directory in collision_directories):
            raise AssembleError(f'product {name!r}: install file collides with an assembled path: {rel}')
    return {
        'directory': directory,
        'files': file_set,
        'profile': profile,
        'policy': policy_value,
        'agent_profile': agent_profile,
        'guides': sorted(guides),
    }


def _normal_mode(path):
    mode = path.stat().st_mode
    return 0o755 if mode & 0o111 else 0o644


def _quote_scalar(value):
    if value == '':
        return ''
    if BARE_VALUE.fullmatch(value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"


def _quote_entry(value):
    if BARE_VALUE.fullmatch(value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"


def _array_line(name, entries):
    if not entries:
        return name + '=()'
    quoted = [_quote_entry(entry) for entry in entries]
    if len(quoted) == 1:
        return name + '=(' + quoted[0] + ')'
    lines = [name + '=(']
    lines.extend('    ' + entry for entry in quoted)
    lines.append(')')
    return '\n'.join(lines)


BASH_DYNAMIC_VARIABLES = frozenset((
    '_', 'BASHPID', 'BASH_ARGC', 'BASH_ARGV', 'BASH_COMMAND', 'BASH_LINENO', 'BASH_SOURCE',
    'BASH_SUBSHELL', 'EPOCHREALTIME', 'EPOCHSECONDS', 'FUNCNAME', 'LINENO', 'PIPESTATUS',
    'RANDOM', 'SECONDS', 'SRANDOM'))
HOOK_CHECK_SCRIPT = r"""
snapshot() {
    declare -F
    printf '%s\n' --VARS--
    while IFS= read -r n; do
        case "$n" in
            _|BASHPID|BASH_ARGC|BASH_ARGV|BASH_COMMAND|BASH_LINENO|BASH_SOURCE|BASH_SUBSHELL|EPOCHREALTIME|EPOCHSECONDS|FUNCNAME|LINENO|PIPESTATUS|RANDOM|SECONDS|SRANDOM) continue ;;
        esac
        case "$n" in
            *[A-Z]*) ;;
            *) continue ;;
        esac
        declare -p "$n" 2>/dev/null || true
    done < <(compgen -v)
}
readonly -f snapshot
snapshot > "$1"
source "$3" > "$4" 2> "$5" || exit 42
snapshot > "$2"
"""


def _hook_snapshot(text, product):
    lines = text.splitlines()
    try:
        marker = lines.index('--VARS--')
    except ValueError:
        raise AssembleError(f'product {product!r}: cannot parse the Bash hook check output') from None
    functions = {line.split()[-1] for line in lines[:marker] if line.startswith('declare -f ')}
    variables = {}
    for line in lines[marker + 1:]:
        if not line:
            continue
        match = re.match(r'^declare -\S+ ([A-Za-z_][A-Za-z0-9_]*)=', line)
        if not match:
            raise AssembleError(f'product {product!r}: cannot parse the Bash hook check output')
        variables[match.group(1)] = line
    return functions, variables


def _check_hooks(path, data, product):
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise AssembleError(f'product {product!r}: agent/hooks.sh is not UTF-8') from None
    lines = text.split('\n')
    if not lines or lines[0] != SHELLCHECK_DIRECTIVE:
        raise AssembleError(f'product {product!r}: agent/hooks.sh must start with the ShellCheck directive: {SHELLCHECK_DIRECTIVE}')
    bash = shutil.which('bash') or '/bin/bash'
    with tempfile.TemporaryDirectory(prefix='assemble-hooks-') as temporary:
        base = Path(temporary)
        before_path = base / 'before'
        after_path = base / 'after'
        out_path = base / 'stdout'
        err_path = base / 'stderr'
        hook_path = Path(path)
        result = subprocess.run(
            ['env', '-i', bash, '--noprofile', '--norc', '-c', HOOK_CHECK_SCRIPT, '_',
             str(before_path), str(after_path), str(hook_path), str(out_path), str(err_path)],
            capture_output=True)
        if result.returncode != 0:
            raise AssembleError(f'product {product!r}: agent/hooks.sh failed to source in Bash')
        printed = b''
        for output in (out_path, err_path):
            if output.is_file():
                printed += output.read_bytes()
        if printed:
            sample = printed.decode('utf-8', errors='replace').strip().splitlines()
            detail = sample[0][:HOOK_PRINT_LIMIT] if sample else 'whitespace'
            raise AssembleError(f'product {product!r}: agent/hooks.sh prints output: {detail}')
        base_funcs, base_vars = _hook_snapshot(before_path.read_text(errors='replace'), product)
        after_funcs, after_vars = _hook_snapshot(after_path.read_text(errors='replace'), product)
        for function in sorted(base_funcs - after_funcs):
            raise AssembleError(f'product {product!r}: agent/hooks.sh removes function: {function}')
        for function in sorted(after_funcs - base_funcs):
            if function == 'agent_help':
                raise AssembleError(f'product {product!r}: agent/hooks.sh defines the removed hook agent_help')
            if function.startswith('agent_') and function not in DOCUMENTED_HOOKS:
                raise AssembleError(f'product {product!r}: agent/hooks.sh defines undocumented hook: {function}')
        changed = sorted(set(base_vars) ^ set(after_vars)
                         | {name for name in set(base_vars) & set(after_vars) if base_vars[name] != after_vars[name]})
        if changed:
            raise AssembleError(f"product {product!r}: agent/hooks.sh changes variable: {', '.join(changed)}")
    return text


def _compose_containerfile(product, fragment, base):
    try:
        fragment_text = fragment.decode('utf-8')
    except UnicodeDecodeError:
        raise AssembleError(f'product {product!r}: Containerfile.agent is not UTF-8') from None
    for number, line in enumerate(fragment_text.splitlines(), 1):
        stripped = line.strip()
        if re.match(r'^#\s*(?:syntax|escape|check)\s*=', stripped, re.I):
            raise AssembleError(f'product {product!r}: Containerfile.agent:{number}: parser directive not allowed: {line}')
        tokens = stripped.split()
        if tokens and tokens[0].upper() == 'FROM':
            raise AssembleError(f'product {product!r}: Containerfile.agent:{number}: FROM not allowed: {line}')
    try:
        base_text = base.decode('utf-8')
    except UnicodeDecodeError:
        raise AssembleError('Containerfile.base is not UTF-8') from None
    header = (f'# Generated from Containerfile.base and products/{product}/Containerfile.agent.\n'
              '# Edit those files and run tools/assemble.py sync-root; do not edit this file.\n')
    if base_text and not base_text.endswith('\n'):
        base_text += '\n'
    if fragment_text and not fragment_text.endswith('\n'):
        fragment_text += '\n'
    return header + base_text + '\n' + fragment_text


def _containerignore_text(profile):
    lines = [
        '# Admit only explicit runtime build inputs.',
        '**',
        '!Containerfile',
        '!.containerignore',
        '!network',
        'network/**',
        '!network/relay.py',
        '!network/mux.py',
        '!network/revisions.py',
        '# Remote Podman clients ship --secret files inside the build context under this',
        '# name; the secret is mounted only for its RUN step and never copied into a layer.',
        '!podman-build-secret*',
    ]
    lines.extend('!' + path for path in profile.install_files)
    return '\n'.join(lines) + '\n'


def _launcher_text(root, profile, hooks_text, policy_data):
    agent_profile = _module(root, 'agent_profile')
    values = agent_profile.agent_part_data(profile, policy_data)
    lines = [
        SHELLCHECK_DIRECTIVE,
        '# Generated from agent/profile.json, agent/policies/default.json and agent/hooks.sh.',
        '# Edit those inputs and run tools/assemble.py sync-root; do not edit this file.',
    ]
    for name in SCALARS:
        value = values[name]
        lines.append(f'{name}={_quote_scalar(str(value))}')
    for name in ARRAYS:
        lines.append(_array_line(name, values[name]))
    data = '\n'.join(lines) + '\n'
    if hooks_text:
        remainder = hooks_text.split('\n', 1)[1] if '\n' in hooks_text else ''
        data += remainder
        if data and not data.endswith('\n'):
            data += '\n'
    return data


def _check_guide_links(product, readme, guides):
    for rel in guides:
        filename = rel.split('/', 1)[1]
        pattern = re.compile(r'\]\(\s*<?(?:\./)?docs/' + re.escape(filename) + r'(?:#[^)>\s]*)?>?\s*\)')
        if not pattern.search(readme):
            raise AssembleError(f'product {product!r}: rendered README.md does not link product guide {rel}')


def product_tree(name, root=ROOT):
    """Return {relative path: (mode, bytes)} for one product, validating its definition."""
    root = Path(root).resolve()
    definition = _validate_definition(name, root)
    profile = definition['profile']
    directory = definition['directory']
    files = definition['files']
    sources = {}
    origins = {}

    def add(rel, mode, data, origin):
        if rel in sources:
            raise AssembleError(
                f'product {name!r}: duplicate tree path {rel}: {origins[rel]} and {origin}')
        sources[rel] = (mode, data)
        origins[rel] = origin

    for base in SHARED_DIRECTORIES:
        base_dir = root / base
        if not base_dir.is_dir():
            raise AssembleError(f'product {name!r}: missing shared directory: {base}/')
        for path in sorted(base_dir.rglob('*')):
            if not path.is_file() or path.is_symlink():
                continue
            rel = path.relative_to(root).as_posix()
            parts = path.relative_to(root).parts
            if any(part in SKIPPED_PARTS for part in parts):
                continue
            add(rel, _normal_mode(path), path.read_bytes(), f'shared directory {base}/')

    for rel in FAMILY_FILES:
        path = root / rel
        if not path.is_file():
            raise AssembleError(f'product {name!r}: missing family file: {rel}')
        add(rel, _normal_mode(path), path.read_bytes(), f'family file {rel}')

    root_name = _root_profile_name(root)
    for suffix in ('.sh', '.ps1'):
        source = root / (root_name + suffix)
        if not source.is_file():
            raise AssembleError(f'product {name!r}: missing root entry: {root_name}{suffix}')
        mode = 0o755 if suffix == '.sh' else _normal_mode(source)
        add(name + suffix, mode, source.read_bytes(), f'root entry {root_name}{suffix}')

    for required in ('agent/profile.json', 'agent/policies/default.json', 'agent/help.txt'):
        add(required, _normal_mode(directory / required), (directory / required).read_bytes(),
            f'definition {required}')
    for guide in definition['guides']:
        add(guide, _normal_mode(directory / guide), (directory / guide).read_bytes(),
            f'product guide {guide}')
    for rel in profile.install_files:
        add(rel, _normal_mode(directory / rel), (directory / rel).read_bytes(),
            f'install file {rel}')

    render = _render_docs_module(root)
    try:
        templates = render.load_templates_from_dir(root)
        help_templates = render.load_help_templates(root)
    except render.RenderError as error:
        raise AssembleError(f'product {name!r}: {error}') from None
    notes_path = directory / 'agent/readme-notes.md'
    notes = ''
    if notes_path.is_file():
        try:
            notes = notes_path.read_bytes().decode('utf-8')
        except UnicodeDecodeError:
            raise AssembleError(f'product {name!r}: agent/readme-notes.md is not UTF-8') from None
    setup_notes_path = directory / 'agent/setup-notes.md'
    setup_notes = ''
    if setup_notes_path.is_file():
        try:
            setup_notes = setup_notes_path.read_bytes().decode('utf-8')
        except UnicodeDecodeError:
            raise AssembleError(f'product {name!r}: agent/setup-notes.md is not UTF-8') from None
    help_text = sources['agent/help.txt'][1].decode('utf-8', errors='replace')
    has_record = (root / 'docs/validation' / f'{name}.md').is_file()
    try:
        rendered = render.render_all(
            templates, profile, notes=notes, is_reference=(name == root_name),
            setup_guide=True, setup_notes=setup_notes, product_definition=has_record)
        rendered.update(render.render_help(help_templates, profile, agent_help=help_text,
                                           product_definition=has_record,
                                           is_reference=(name == root_name)))
    except render.RenderError as error:
        raise AssembleError(f'product {name!r}: {error}') from None
    _check_guide_links(name, rendered['README.md'], definition['guides'])
    for rel, text in rendered.items():
        add(rel, 0o644, text.encode('utf-8'), f'rendered document {rel}')

    base_path = root / CONTAINERFILE_BASE
    if not base_path.is_file():
        raise AssembleError(f'product {name!r}: missing {CONTAINERFILE_BASE}')
    fragment = (directory / 'Containerfile.agent').read_bytes()
    containerfile = _compose_containerfile(name, fragment, base_path.read_bytes())
    add('Containerfile', 0o644, containerfile.encode('utf-8'), 'generated Containerfile')
    add('.containerignore', 0o644, _containerignore_text(profile).encode('utf-8'),
        'generated .containerignore')

    hooks_text = ''
    if 'agent/hooks.sh' in files:
        hooks_text = _check_hooks(directory / 'agent/hooks.sh', (directory / 'agent/hooks.sh').read_bytes(), name)
    launcher = _launcher_text(root, profile, hooks_text, definition['policy'])
    add('agent/launcher.sh', 0o644, launcher.encode('utf-8'), 'generated agent/launcher.sh')
    return sources


def _validate_destination(destination, root):
    root = Path(root).resolve()
    dest = Path(destination).resolve()
    if dest == root or dest in root.parents:
        raise AssembleError(f'unsafe destination: {destination} equals or contains the repository root')
    for base in SOURCE_DIRECTORIES:
        source = (root / base).resolve()
        if dest == source or source in dest.parents:
            raise AssembleError(f'unsafe destination: {destination} is inside {base}/')
    if dest.exists():
        if not dest.is_dir():
            raise AssembleError(f'unsafe destination: {destination} is not an empty directory')
        if any(dest.iterdir()):
            raise AssembleError(f'unsafe destination: {destination} is not empty')


def _write_tree(target, tree):
    for rel, (mode, data) in sorted(tree.items()):
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode)


def build(products, destination, root=ROOT):
    """Assemble selected products into DIR/<name>/ through a private temporary directory."""
    root = Path(root).resolve()
    destination = Path(destination)
    names = list_products(root) if products == 'all' else [products]
    if not names:
        raise AssembleError('no product definitions found')
    if products != 'all' and products not in list_products(root):
        raise AssembleError(f'unknown product: {products}')
    trees = [(name, product_tree(name, root)) for name in names]
    _validate_destination(destination, root)
    dest = destination.resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix='.' + dest.name + '.', dir=str(dest.parent)))
    temporary.chmod(0o700)
    try:
        for name, tree in trees:
            target = temporary / name
            target.mkdir(mode=0o755)
            _write_tree(target, tree)
            target.chmod(0o755)
        if dest.exists():
            dest.rmdir()
        os.replace(str(temporary), str(dest))
    except BaseException:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def _root_differences(root, root_name, tree):
    differences = []
    for rel in sorted(tree):
        mode, data = tree[rel]
        path = Path(root) / rel
        if not path.is_file():
            differences.append(rel)
            continue
        actual_mode = _normal_mode(path)
        if path.read_bytes() != data or actual_mode != mode:
            differences.append(rel)
    directory = Path(root) / PRODUCTS_DIR / root_name
    for notes in ('agent/readme-notes.md', 'agent/setup-notes.md'):
        definition = directory / notes
        target = Path(root) / notes
        if definition.is_file():
            if not target.is_file() or target.read_bytes() != definition.read_bytes():
                differences.append(notes)
        elif target.exists():
            differences.append(notes)
    return sorted(set(differences))


def check(root=ROOT):
    """Validate every definition and require the root product to match its definition."""
    root = Path(root).resolve()
    names = list_products(root)
    if not names:
        raise AssembleError('no product definitions found')
    trees = {name: product_tree(name, root) for name in names}
    root_name = _root_profile_name(root)
    if root_name not in trees:
        raise AssembleError(f'root product {root_name!r} has no definition in {PRODUCTS_DIR}/')
    differences = _root_differences(root, root_name, trees[root_name])
    if differences:
        lines = [f'root files differ from {PRODUCTS_DIR}/{root_name}:']
        lines.extend('  ' + rel for rel in differences)
        lines.append('Run python3 -I tools/assemble.py sync-root to regenerate them.')
        raise AssembleError('\n'.join(lines))


def sync_root(root=ROOT):
    """Rewrite only the root files that differ from the root product's definition."""
    root = Path(root).resolve()
    root_name = _root_profile_name(root)
    tree = product_tree(root_name, root)
    differences = _root_differences(root, root_name, tree)
    changed = []
    for rel in differences:
        path = root / rel
        if rel in ('agent/readme-notes.md', 'agent/setup-notes.md'):
            definition = root / PRODUCTS_DIR / root_name / rel
            if definition.is_file():
                data = definition.read_bytes()
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                path.chmod(_normal_mode(definition))
            elif path.exists():
                path.unlink()
            changed.append(rel)
            continue
        mode, data = tree[rel]
        if not path.is_file() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        path.chmod(mode)
        changed.append(rel)
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description='Assemble Hull products from products/<name>/ definitions.')
    subparsers = parser.add_subparsers(dest='command', required=True)
    subparsers.add_parser('list', help='print product definition names')
    build_parser = subparsers.add_parser('build', help='assemble one product or all products')
    build_parser.add_argument('product', help='product name or all')
    build_parser.add_argument('--output', required=True, metavar='DIR', help='destination directory')
    subparsers.add_parser('check', help='validate definitions and the root product')
    subparsers.add_parser('sync-root', help='rewrite differing root files from the root product')
    args = parser.parse_args(argv)
    try:
        if args.command == 'list':
            for name in list_products():
                print(name)
            return 0
        if args.command == 'build':
            build(args.product, args.output)
            return 0
        if args.command == 'check':
            check()
            return 0
        if args.command == 'sync-root':
            for rel in sync_root():
                print(rel)
            return 0
    except AssembleError as error:
        print(f'assemble: {error}', file=sys.stderr)
        return 1
    return 2


if __name__ == '__main__':
    sys.exit(main())
