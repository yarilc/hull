"""Reference-only static checks for the eight product definitions (design D10)."""
import ast
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from sandbox_profile import test_setting  # noqa: E402
import test_image_pins as pin_checks  # noqa: E402
from test_image_pins import (  # noqa: E402
    DEBIAN_PROFILE, build_context_violations, client_http_proxy_violations,
    copied_python_import_violations, fragment_violations, login_path_violations,
    transport_violations, violations, workdir_violations,
)
import test_alignment  # noqa: E402
import sandbox_profile  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
agent_profile = sandbox_profile.agent_profile
PACKAGER_PATH = ROOT / '.github/scripts/package_release.py'
REFERENCE_PRODUCTS = ('hull-amber', 'hull-cobalt', 'hull-core', 'hull-jade', 'hull-jasper',
                      'hull-opal', 'hull-quartz', 'hull-slate')
FAMILY_FILES = ('LICENSE', 'VERSION', 'CHANGELOG.md', 'docs/network-contract.md',
                'setup/family-paths.json')
FAMILY_TABLE = 'setup/family-paths.json'
README_LIMIT = 160
LINK = re.compile(r'\[[^\]]+\]\(([^)]+)\)')
MOUNT = re.compile(r'\$\{?(?:home|AGENT_HOME)\}?/([^:"\s}]+)')
FLOAT_VALUES = frozenset(('latest', 'stable', 'main', 'master', 'edge', 'canary'))
RUNTIME_DEPENDENCY_VERSION_ARGS = frozenset(('CPYTHON_VERSION',))
_ASSEMBLERS = {}
_PACKAGER = None


def load_assembler(root):
    key = str(Path(root).resolve())
    if key not in _ASSEMBLERS:
        path = Path(root) / 'tools/assemble.py'
        spec = importlib.util.spec_from_file_location(
            'products_assemble_' + str(abs(hash(key))), path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _ASSEMBLERS[key] = module
    return _ASSEMBLERS[key]


def load_packager():
    global _PACKAGER
    if _PACKAGER is None:
        spec = importlib.util.spec_from_file_location('products_package_release', PACKAGER_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _PACKAGER = module
    return _PACKAGER


def read_tree(root):
    root = Path(root)
    return {path.relative_to(root).as_posix(): (stat.S_IMODE(path.stat().st_mode), path.read_bytes())
            for path in sorted(root.rglob('*')) if path.is_file()}


def copy_checkout(source, target):
    """Copy the files assembling and rendering the product definitions need."""
    source, target = Path(source), Path(target)
    target.mkdir(parents=True)
    ignore = shutil.ignore_patterns('__pycache__', 'bin')
    for name in ('launcher', 'network', 'setup', 'products', 'entry'):
        shutil.copytree(source / name, target / name, ignore=ignore)
    shutil.copytree(source / 'docs/templates', target / 'docs/templates', ignore=ignore)
    (target / 'docs').mkdir(parents=True, exist_ok=True)
    for src in sorted((source / 'docs').glob('*.md')):
        shutil.copy2(src, target / 'docs' / src.name)
    if (source / 'docs/validation').is_dir():
        shutil.copytree(source / 'docs/validation', target / 'docs/validation', ignore=ignore)
    (target / 'tools').mkdir(parents=True, exist_ok=True)
    for rel in ('LICENSE', 'VERSION', 'CHANGELOG.md', 'README.md', 'Containerfile.base',
                'tools/assemble.py', 'tools/render_docs.py'):
        src = source / rel
        if src.is_file():
            place = target / rel
            place.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, place)
    return target


def product_runtime_class_problems(root):
    problems = []
    directory = Path(root) / 'tests/products'
    if not directory.is_dir():
        return problems
    for path in sorted(directory.rglob('*.py')):
        rel = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(path.read_text(encoding='utf-8'))
        except (OSError, SyntaxError) as error:
            problems.append(f'{rel}: cannot read: {error}')
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name in ('SessionEngineTests', 'CommonRuntimeTests'):
                problems.append(f'{rel}: defines its own {node.name}; import the shared class')
    return problems


def parity_kits(root=ROOT):
    spec = importlib.util.spec_from_file_location('products_parity', Path(root) / 'tools/parity.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.KITS


def kit_template_urls(root=ROOT):
    template = (Path(root) / 'docs/templates/toolchains.md.tmpl').read_text(encoding='utf-8')
    urls = {}
    for kit in parity_kits(root):
        match = re.search(rf'^\| \[`{re.escape(kit)}`\]\((https://[^)\s]+)\)', template, re.M)
        if not match:
            raise ValueError(f'toolchains template has no link to kit {kit}')
        urls[kit] = match.group(1)
    return urls


def landing_page_row(lines, name):
    cell = rf'(?:`{re.escape(name)}`|\[{re.escape(name)}\]\([^)]+\))'
    pattern = re.compile(rf'^\| {cell} \|')
    return next((line for line in lines if pattern.match(line)), None)


def landing_page_problems(root=ROOT, text=None):
    root = Path(root)
    readme = (root / 'README.md').read_text(encoding='utf-8') if text is None else text
    lines = readme.splitlines()
    problems = []
    if 'eight products: `hull-core`' not in readme or 'plus seven AI coding agents' not in readme:
        problems.append('README.md: does not introduce hull-core plus seven AI coding agents as eight products')
    for name in load_assembler(root).list_products(root):
        profile = profile_of(root, name)
        row = landing_page_row(lines, name)
        if row is None:
            problems.append(f'README.md: missing product row for {name}')
            continue
        if f'| {profile.display_name} |' not in row:
            problems.append(f'README.md: {name} row does not name display name {profile.display_name}')
        if profile.harness and f'| {profile.harness["name"]} |' not in row:
            problems.append(f'README.md: {name} row does not name harness {profile.harness["name"]}')
        if f'`{name}-vX.Y.Z.tar.gz`' not in row or f'`{name}-vX.Y.Z.zip`' not in row:
            problems.append(f'README.md: {name} row does not name both archives')
    urls = kit_template_urls(root)
    for kit in parity_kits(root):
        if f'[{kit}]({urls[kit]})' not in readme:
            problems.append(f'README.md: missing link to kit {kit}')
    return problems


def shared_launcher_problems(root, trees):
    root = Path(root)
    problems = []
    for directory in ('launcher/windows', 'launcher/macos'):
        expected = {rel: data for rel, (_, data) in read_tree(root / directory).items()}
        prefix = directory + '/'
        for name in sorted(trees):
            actual = {rel[len(prefix):]: data for rel, (_, data) in trees[name].items()
                      if rel.startswith(prefix)}
            for rel in sorted(set(expected) | set(actual)):
                path = prefix + rel
                if rel not in actual:
                    problems.append(f'{name}: missing {path}')
                elif rel not in expected:
                    problems.append(f'{name}: unexpected {path}')
                elif actual[rel] != expected[rel]:
                    problems.append(f'{name}: {path} differs from the monorepo shared file')
    for name in sorted(trees):
        for target, entry in ((f'{name}.sh', 'entry/hull.sh'), (f'{name}.ps1', 'entry/hull.ps1')):
            expected = (root / entry).read_bytes()
            if target not in trees[name]:
                problems.append(f'{name}: missing {target}')
            elif trees[name][target][1] != expected:
                problems.append(f'{name}: {target} differs from {entry}')
    return problems


def profile_of(root, name):
    return agent_profile.load(Path(root) / 'products' / name / 'agent/profile.json')


def policy_of(root, name):
    return json.loads((Path(root) / 'products' / name / 'agent/policies/default.json').read_text(
        encoding='utf-8'))


def definition_files(root, name):
    directory = Path(root) / 'products' / name
    return [path.relative_to(directory).as_posix() for path in sorted(directory.rglob('*'))
            if path.is_file()]


def first_cli_pin(policy):
    return str(policy.get('tested', {}).get('cli', '')).strip().split()[0]


def cli_pin_problems(root, name):
    """Problems of a product's CLI version pin against its policy tested.cli."""
    problems = []
    try:
        profile = profile_of(root, name)
        policy = policy_of(root, name)
    except Exception as error:
        return [f'{name}: CLI pin: cannot read product definition: {error}']
    fragment = (Path(root) / 'products' / name / 'Containerfile.agent').read_text(encoding='utf-8')
    expected = first_cli_pin(policy)
    arg_pins = dict(re.findall(r'^ARG\s+([A-Z0-9_]+_VERSION)=(\S+)\s*$', fragment, re.M))
    version_file = Path(root) / 'products' / name / '.version'
    file_pin = version_file.read_text(encoding='utf-8').strip() if version_file.is_file() else ''
    if not profile.auth:
        if expected != 'none':
            problems.append(f'{name}: CLI pin: reference policy tested.cli must start with none')
        if arg_pins or file_pin:
            problems.append(f'{name}: CLI pin: reference definition declares a CLI pin')
        return problems
    cli_arg_pins = {arg: value for arg, value in arg_pins.items()
                    if arg not in RUNTIME_DEPENDENCY_VERSION_ARGS}
    for arg, value in sorted(arg_pins.items()):
        if value.lower() in FLOAT_VALUES or '$' in value:
            problems.append(f'{name}: CLI pin: {arg} is a floating pin: {value}')
        elif arg not in RUNTIME_DEPENDENCY_VERSION_ARGS and value != expected:
            problems.append(f'{name}: CLI pin: {arg} is {value}, policy tested.cli is {expected}')
    if file_pin:
        if file_pin.lower() in FLOAT_VALUES:
            problems.append(f'{name}: CLI pin: .version is a floating pin: {file_pin}')
        elif file_pin != expected:
            problems.append(f'{name}: CLI pin: .version is {file_pin}, policy tested.cli is {expected}')
    if not cli_arg_pins and not file_pin:
        problems.append(f'{name}: CLI pin: no version pin matches policy tested.cli {expected}')
    if cli_arg_pins and file_pin:
        problems.append(f'{name}: CLI pin: definition declares both an ARG pin and .version')
    for number, line in enumerate(fragment.splitlines(), 1):
        if line.lstrip().startswith('#'):
            continue
        for token in re.findall(r'\S+', line):
            lowered = token.lower().strip('"\'')
            if lowered.endswith(':latest') or '/latest/' in lowered or lowered.startswith('latest:'):
                problems.append(f'{name}: CLI pin: floating download reference at fragment:{number}: {token}')
    return problems


def download_problems(root, name):
    """Problems of download trust, HTTPS-only URLs, and recorded architecture checksums."""
    problems = []
    fragment = (Path(root) / 'products' / name / 'Containerfile.agent').read_text(encoding='utf-8')
    text = fragment.replace('\\\n', ' ')
    for number, line in enumerate(fragment.splitlines(), 1):
        if line.lstrip().startswith('#'):
            continue
        if 'http://' in line:
            problems.append(f'{name}: download trust: plain HTTP URL at fragment:{number}: {line.strip()}')
    checksum_arch = {'AMD64': [], 'ARM64': []}
    for match in re.finditer(r'^ARG\s+([A-Z0-9_]*SHA(?:256|512))_(AMD64|ARM64)=([a-f0-9]+)\s*$', fragment, re.M):
        checksum_arch[match.group(2)].append((match.group(1), match.group(3)))
    steps = [line for line in text.splitlines() if re.match(r'^\s*RUN\b', line)]
    curl_steps = [step for step in steps if 'curl ' in step or 'curl\t' in step or step.rstrip().endswith('curl')]
    for step in curl_steps:
        if '--mount=type=secret,id=build-ca,required=false' not in step:
            problems.append(f'{name}: download trust: curl step does not mount option build-ca')
        if not re.search(r'--proto-redir\s+[\'"]?=https[\'"]?(?:\s|$)', step):
            problems.append(f'{name}: download trust: curl step does not restrict redirects to HTTPS')
        cacert = re.search(r'--cacert\s+(\S+)', step)
        if cacert is None:
            problems.append(f'{name}: download bundle: curl step has no --cacert bundle')
        else:
            bundle = cacert.group(1)
            if f'cat /etc/ssl/certs/ca-certificates.crt > {bundle}' not in step:
                problems.append(f'{name}: download bundle: bundle {bundle} is not built from system roots')
            guarded = (f'if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> '
                       f'{bundle}; fi')
            if guarded not in step:
                problems.append(f'{name}: download bundle: build-ca is not appended guardedly to {bundle}')
            removed_paths = re.findall(r'\brm\s+(?:-\S+\s+)+([^\s;&]+)', step)
            if not any(path == bundle or bundle.startswith(path.rstrip('/') + '/')
                       for path in removed_paths):
                problems.append(f'{name}: download bundle: bundle {bundle} is not removed in its step')
        if not re.search(r'\bsha(?:256|512)sum\s+--check\b', step):
            problems.append(f'{name}: download checksum: curl step does not verify a recorded checksum')
        if len(checksum_arch['AMD64']) == 0 or len(checksum_arch['ARM64']) == 0:
            problems.append(f'{name}: download checksum: missing AMD64 or ARM64 checksum record')
        if not re.search(r'(?:uname -m|TARGETARCH)', step):
            problems.append(f'{name}: download checksum: download does not select an architecture')
    # An architecture checksum table must be selected and checked when a product
    # records one, even if a future rewrite moves curl into a helper.
    if (checksum_arch['AMD64'] or checksum_arch['ARM64']) and not curl_steps:
        problems.append(f'{name}: download checksum: checksum records without a curl download')
    if any(checksum_arch.values()):
        all_sha = ''.join(value for pairs in checksum_arch.values() for _, value in pairs)
        for match in re.finditer(r'^ARG\s+([A-Z0-9_]*SHA(?:256|512))_(AMD64|ARM64)=([a-f0-9]+)\s*$',
                                 fragment, re.M):
            name_arg, arch, digest = match.groups()
            expected_len = 128 if 'SHA512' in name_arg else 64
            if len(digest) != expected_len:
                problems.append(f'{name}: download checksum: {name_arg}_{arch} has the wrong digest length')
        if not all_sha:
            problems.append(f'{name}: download checksum: no recorded digest')
    return problems


def npm_ca_problems(name, fragment):
    """Problems of NODE_EXTRA_CA_CERTS handling around npm installs."""
    problems = []
    text = fragment.replace('\\\n', ' ')
    guarded = 'if [ -s /run/secrets/build-ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/build-ca; fi'
    steps = [line for line in text.splitlines() if re.match(r'^\s*RUN\b', line)]
    npm_steps = [step for step in steps if re.search(r'\bnpm\s+(?:install|i)\b', step)]
    if re.search(r'^\s*(?:ENV|ARG)\b[^\n]*NODE_EXTRA_CA_CERTS', fragment, re.M):
        problems.append(f'{name}: npm CA handling: NODE_EXTRA_CA_CERTS is set with ENV or ARG')
    for step in steps:
        if 'NODE_EXTRA_CA_CERTS' not in step:
            continue
        if not re.search(r'\bnpm\s+(?:install|i)\b', step):
            problems.append(f'{name}: npm CA handling: NODE_EXTRA_CA_CERTS is set outside the npm step')
            continue
        install = re.search(r'\bnpm\s+(?:install|i)\b', step).start()
        if guarded not in step:
            problems.append(f'{name}: npm CA handling: NODE_EXTRA_CA_CERTS export is not guarded by a nonempty secret')
        elif step.index(guarded) > install:
            problems.append(f'{name}: npm CA handling: NODE_EXTRA_CA_CERTS export follows npm install')
        if '--mount=type=secret,id=build-ca,required=false' not in step:
            problems.append(f'{name}: npm CA handling: npm step does not mount option build-ca')
    for step in npm_steps:
        if 'NODE_EXTRA_CA_CERTS' not in step:
            problems.append(f'{name}: npm CA handling: npm step does not export NODE_EXTRA_CA_CERTS')
    stripped = fragment.replace('\\\n', ' ')
    occurrences = len(re.findall(r'NODE_EXTRA_CA_CERTS', stripped))
    guarded_count = stripped.count(guarded)
    if occurrences > guarded_count:
        problems.append(f'{name}: npm CA handling: misplaced or unguarded NODE_EXTRA_CA_CERTS occurrence')
    return problems


def pip_ca_problems(name, fragment):
    """Problems of temporary build-ca trust around binary-only pip installs."""
    problems = []
    text = fragment.replace('\\\n', ' ')
    steps = [line for line in text.splitlines() if re.match(r'^\s*RUN\b', line)]
    pip_steps = [step for step in steps if re.search(r'\bpip\s+install\b', step)]
    if re.search(r'(?m)^\s*(?:ENV|ARG)\b[^\n]*(?:PIP_CERT|SSL_CERT_FILE|REQUESTS_CA_BUNDLE)', text):
        problems.append(f'{name}: pip CA handling: CA bundle is set with ENV or ARG')
    if re.search(r'(?im)^(?:COPY|ADD)\b[^\n]*(?:build-ca|\.pem\b|\.crt\b|ca-?bundle|\bcerts?\b)', text):
        problems.append(f'{name}: pip CA handling: CA/build-ca material is copied into the image')
    for step in pip_steps:
        bundle = '/tmp/pip-ca.pem'
        if '--mount=type=secret,id=build-ca,required=false' not in step:
            problems.append(f'{name}: pip CA handling: pip step does not mount option build-ca')
        if f'cp /etc/ssl/certs/ca-certificates.crt {bundle}' not in step:
            problems.append(f'{name}: pip CA handling: temporary bundle omits system roots')
        guarded = f'if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> {bundle}; fi'
        if guarded not in step:
            problems.append(f'{name}: pip CA handling: build-ca is not appended guardedly')
        if not re.search(rf'PIP_CERT={re.escape(bundle)}\s+[^;&]*pip\s+install\b', step):
            problems.append(f'{name}: pip CA handling: pip install does not receive PIP_CERT')
        if '--only-binary=:all:' not in step:
            problems.append(f'{name}: pip CA handling: pip install is not binary-only')
        install = re.search(r'\bpip\s+install\b', step)
        removal = re.search(r'\brm\s+-f\s+' + re.escape(bundle) + r'\b', step)
        if removal is None or install is None or removal.start() < install.end():
            problems.append(f'{name}: pip CA handling: temporary bundle is not removed after pip install in its step')
    return problems


def nanorc_problems(name, fragment):
    """Problems of a fragment writing nano's history setting."""
    problems = []
    for number, line in enumerate(fragment.splitlines(), 1):
        if line.lstrip().startswith('#'):
            continue
        if '/etc/nanorc' in line:
            problems.append(f'{name}: fragment /etc/nanorc: fragment writes /etc/nanorc at line {number}')
    return problems


def containers_conf_problems(name, fragment):
    """Problems of a fragment overwriting Podman's client containers.conf."""
    problems = []
    for number, line in enumerate(fragment.splitlines(), 1):
        if line.lstrip().startswith('#'):
            continue
        if '/etc/containers/containers.conf' in line:
            problems.append(
                f'{name}: fragment /etc/containers/containers.conf: '
                f'fragment references /etc/containers/containers.conf at line {number}'
            )
    return problems


def readme_length_problems(name, tree):
    text = tree['README.md'][1].decode('utf-8')
    lines = len(text.splitlines())
    if lines > README_LIMIT:
        return [f'{name}: README length: README.md has {lines} lines (maximum {README_LIMIT})']
    return []


def _cached_headings(packager, cache, key, text):
    if key not in cache:
        cache[key] = packager.markdown_headings(text)
    return cache[key]


def source_document_link_problems(root=ROOT, trees=None):
    """Check local links in the landing page and monorepo product guides."""
    root = Path(root)
    assembler = load_assembler(root)
    if trees is None:
        trees = {name: assembler.product_tree(name, root) for name in assembler.list_products(root)}
    documents = [root / 'README.md'] + sorted((root / 'products').glob('*/docs/*.md'))
    packager = load_packager()
    problems = []
    headings = {}
    for path in documents:
        document = path.relative_to(root).as_posix()
        text = path.read_text(encoding='utf-8')
        try:
            links = list(packager.local_links(document, text))
        except packager.PackagingError as error:
            problems.append(str(error))
            continue
        product = document.split('/')[1] if document.startswith('products/') else None
        for _, destination, parts, target in links:
            prefix = f'{document}: link {destination!r}'
            target_path = root / target
            if not target_path.exists():
                problems.append(f'{prefix} has no monorepo target {target}')
                continue
            if parts.path.endswith('/') and not target_path.is_dir():
                problems.append(f'{prefix} requires a directory target {target}')
                continue
            if target.endswith('.md.tmpl'):
                match = re.fullmatch(r'docs/templates/([a-z0-9][a-z0-9_-]*)\.md\.tmpl', target)
                names = [product] if product else sorted(trees)
                if not match or match[1] not in assembler.RENDERED_GUIDES:
                    problems.append(f'{prefix} has no rendered guide target {target}')
                    continue
                for name in names:
                    rendered = f'docs/{match[1]}.md'
                    tree = trees.get(name, {})
                    if rendered not in tree:
                        problems.append(f'{prefix} has no rendered target {rendered} for {name}')
                        continue
                    if parts.fragment:
                        key = ('assembled', name, rendered)
                        anchors = _cached_headings(
                            packager, headings, key, tree[rendered][1].decode('utf-8'))
                        if unquote(parts.fragment) not in anchors:
                            problems.append(f'{prefix} has no heading in {rendered} for {name}')
                continue
            if target_path.is_dir():
                continue
            if parts.fragment and target.endswith('.md'):
                key = ('monorepo', str(root), target)
                anchors = _cached_headings(
                    packager, headings, key, target_path.read_text(encoding='utf-8'))
                if unquote(parts.fragment) not in anchors:
                    problems.append(f'{prefix} has no heading in {target}')
    return problems


def document_link_problems(name, tree, root=ROOT):
    """Check the assembled README and every direct docs/*.md document."""
    root = Path(root)
    packager = load_packager()
    problems = []
    headings = {}
    documents = ['README.md'] + sorted(
        rel for rel in tree if rel.startswith('docs/') and rel.count('/') == 1 and rel.endswith('.md'))
    for document in documents:
        text = tree[document][1].decode('utf-8')
        try:
            links = list(packager.local_links(document, text))
        except packager.PackagingError as error:
            problems.append(f'{name}: {error}')
            continue
        for _, destination, parts, target in links:
            prefix = f'{name}: {document}: link {destination!r}'
            if target in tree:
                if parts.path.endswith('/'):
                    problems.append(f'{prefix} requires a directory target {target}')
                elif parts.fragment and target.endswith('.md'):
                    key = ('assembled', name, target)
                    anchors = _cached_headings(
                        packager, headings, key, tree[target][1].decode('utf-8'))
                    if unquote(parts.fragment) not in anchors:
                        problems.append(f'{prefix} has no heading in {target}')
                continue
            if target == '.' or any(rel.startswith(target.rstrip('/') + '/') for rel in tree):
                continue
            if packager.repository_only(target):
                target_path = root / target
                if not target_path.exists():
                    problems.append(f'{prefix} has no monorepo target {target}')
                    continue
                if parts.path.endswith('/') and not target_path.is_dir():
                    problems.append(f'{prefix} requires a directory target {target}')
                    continue
                if target_path.is_dir():
                    continue
                if parts.fragment and target.endswith('.md'):
                    key = ('monorepo', str(root), target)
                    anchors = _cached_headings(
                        packager, headings, key, target_path.read_text(encoding='utf-8'))
                    if unquote(parts.fragment) not in anchors:
                        problems.append(f'{prefix} has no heading in monorepo {target}')
                continue
            problems.append(f'{prefix} has no target in the assembled tree')
    return problems


def help_problems(root, name, tree):
    problems = []
    profile = profile_of(root, name)
    policy = policy_of(root, name)
    help_text = tree['help/main.txt'][1].decode('ascii')
    bypass = profile.approval_bypass_env
    if bypass and bypass not in help_text:
        problems.append(f'{name}: help content: help/main.txt does not name {bypass}')
    for profile_name, item in sorted(policy.get('profiles', {}).items()):
        if profile_name not in help_text:
            problems.append(f'{name}: help content: help/main.txt does not name policy profile {profile_name}')
        for destination in item.get('destinations', ()):
            host = destination['host']
            if host not in help_text:
                problems.append(f'{name}: help content: help/main.txt does not name host {host}')
    return problems


def family_table_problems(root, trees):
    problems = []
    table = json.loads((Path(root) / FAMILY_TABLE).read_text(encoding='utf-8')).get('products', {})
    names = sorted(trees)
    for name in names:
        if name not in table:
            problems.append(f'{name}: family table: products/ defines it but {FAMILY_TABLE} does not list it')
    for name in sorted(table):
        if name not in trees:
            problems.append(f'{name}: family table: {FAMILY_TABLE} lists a product that products/ does not define')
    for name in names:
        if name not in table:
            continue
        profile = profile_of(root, name)
        mounts = set()
        launcher = trees[name].get('agent/launcher.sh', (0, b''))[1].decode('utf-8')
        for line in launcher.splitlines():
            if 'agent_mount_specs' in line:
                mounts.update(MOUNT.findall(line))
        expected = {
            'config': profile.config_home,
            'shared_dirs': list(profile.shared_dirs),
            'cache_dirs': [item['path'] for item in profile.cache_dirs],
            'scratch_dirs': list(profile.scratch_dirs),
            'agent_mounts': sorted(mounts),
        }
        for key, value in expected.items():
            listed = table[name].get(key)
            if listed != value:
                problems.append(f'{name}: family table: {key} is {listed!r}, definition declares {value!r}')
    return problems


def recipe_problems(root, name, tree):
    problems = []
    fragment = (Path(root) / 'products' / name / 'Containerfile.agent').read_text(encoding='utf-8')
    recipe = tree['Containerfile'][1].decode('utf-8')
    base = (Path(root) / 'Containerfile.base').read_text(encoding='utf-8')
    if base not in recipe:
        problems.append(f'{name}: composed recipe: Containerfile.base text is not kept byte for byte')
    for violation in fragment_violations(fragment):
        problems.append(f'{name}: composed recipe: {violation}')
    for violation in nanorc_problems(name, fragment):
        problems.append(violation)
    for violation in containers_conf_problems(name, fragment):
        problems.append(violation)
    for violation in transport_violations(recipe):
        problems.append(f'{name}: composed recipe: {violation}')
    for violation in login_path_violations(recipe):
        problems.append(f'{name}: composed recipe: {violation}')
    for violation in client_http_proxy_violations(recipe):
        problems.append(f'{name}: composed recipe: {violation}')
    for violation in workdir_violations(recipe):
        problems.append(f'{name}: composed recipe: {violation}')
    reference = load_assembler(root).REFERENCE_PRODUCT
    if name != reference:
        for number, line in enumerate(fragment.splitlines(), 1):
            if line.lstrip().startswith('#'):
                continue
            if re.search(r'\b(?:EDITOR|VISUAL)=', line):
                problems.append(f'{name}: composed recipe: fragment repeats EDITOR or VISUAL at line {number}')
    if "unset historylog' >> /etc/nanorc" not in base or "echo 'unset historylog' >> /etc/nanorc" not in base:
        problems.append(f'{name}: composed recipe: base step does not append unset historylog to /etc/nanorc')
    return problems


def definition_problems(root, name, tree):
    problems = []
    try:
        profile_of(root, name)
        policy_of(root, name)
    except Exception as error:
        problems.append(f'{name}: definition: {error}')
    launcher = tree.get('agent/launcher.sh')
    if launcher is None:
        problems.append(f'{name}: definition: generated launcher missing')
        return problems
    hooks_path = Path(root) / 'products' / name / 'agent/hooks.sh'
    hooks = hooks_path.read_text(encoding='utf-8') if hooks_path.is_file() else ''
    has_build_hook = bool(re.search(r'(?m)^agent_build_args\s*\(\)', hooks))
    profile = profile_of(root, name)
    if profile.auth:
        if name == 'hull-quartz':
            if not has_build_hook:
                problems.append(f'{name}: definition: hull-quartz must define agent_build_args')
            if 'agent_build_inputs' in hooks:
                problems.append(f'{name}: definition: hull-quartz agent_build_args declares build inputs')
            if ".version" not in hooks or 'PI_VERSION' not in hooks:
                problems.append(f'{name}: definition: hull-quartz build hook does not pass PI_VERSION from .version')
        elif has_build_hook:
            problems.append(f'{name}: definition: unexpected agent_build_args hook')
    elif has_build_hook:
        problems.append(f'{name}: definition: reference definition defines agent_build_args')
    return problems


class ProductRecipeTests(unittest.TestCase):
    def setUp(self):
        self.base = (ROOT / 'Containerfile.base').read_text()
        assembler = load_assembler(ROOT)
        self.recipe = assembler.product_tree(assembler.REFERENCE_PRODUCT, ROOT)['Containerfile'][1].decode('utf-8')

    def test_base_holds_the_only_from_and_fragments_obey_their_rules(self):
        self.assertEqual(violations(self.base), [])
        self.assertEqual(transport_violations(self.base), [])
        self.assertEqual(login_path_violations(self.base), [])
        self.assertEqual(client_http_proxy_violations(self.base), [])
        self.assertEqual(len(re.findall(r'(?m)^FROM ', self.base)), 1)
        self.assertIn(self.base, self.recipe)
        self.assertEqual(len(re.findall(r'(?m)^FROM ', self.recipe)), 1)
        fragments = sorted((ROOT / 'products').glob('*/Containerfile.agent'))
        fragments += sorted((ROOT / 'tests/fixtures/products').glob('*/Containerfile.agent'))
        self.assertTrue(fragments)
        for path in fragments:
            with self.subTest(fragment=str(path.relative_to(ROOT))):
                text = path.read_bytes().decode('utf-8')
                self.assertEqual(fragment_violations(text), [])
                self.assertEqual(containers_conf_problems(path.parent.name, text), [])

    def test_crlf_fragment_file_is_not_masked_by_universal_newlines(self):
        with tempfile.TemporaryDirectory(prefix='fragment-crlf-') as directory:
            path = Path(directory) / 'Containerfile.agent'
            path.write_bytes(b'# fragment\r\nENV A=1\r\n')
            self.assertTrue(any('carriage return' in item
                                for item in fragment_violations(path.read_bytes().decode('utf-8'))))

    def test_fragment_violations_are_detected(self):
        cases = {
            'from': ('FROM example\n# comment\n', 'FROM at line 1'),
            'syntax': ('# syntax=docker/dockerfile:1\n', 'parser directive'),
            'escape': ('# escape=`\n', 'parser directive'),
            'check': ('# check=error=true\n', 'parser directive'),
            'carriage return': ('ENV A=1\r\n', 'carriage return'),
        }
        for label, (text, message) in cases.items():
            with self.subTest(label=label):
                self.assertTrue(any(message in item for item in fragment_violations(text)))


class StaticProductTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='hull-products-', dir=test_setting('TEST_TMPDIR'))
        cls.base = Path(cls.tmp.name)
        cls.assembled = cls.base / 'assembled'
        assembler = load_assembler(ROOT)
        cls.names = assembler.list_products(ROOT)
        cls.trees = {name: assembler.product_tree(name, ROOT) for name in cls.names}
        assembler.build('all', cls.assembled, root=ROOT)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_eight_product_definitions_and_launcher_data(self):
        self.assertEqual(self.names, list(REFERENCE_PRODUCTS))
        for name in self.names:
            with self.subTest(product=name):
                tree = self.trees[name]
                problems = definition_problems(ROOT, name, tree)
                self.assertEqual(problems, [])
                launcher = self.assembled / name / 'agent/launcher.sh'
                self.assertEqual(subprocess.run(['bash', '-n', str(launcher)],
                                                capture_output=True).returncode, 0)
                self.assertEqual(test_alignment.agent_part_mismatches(self.assembled / name), [])

    def test_composed_recipes_pass_their_rules(self):
        for name in self.names:
            with self.subTest(product=name):
                self.assertEqual(recipe_problems(ROOT, name, self.trees[name]), [])

    def test_cli_pins_match_policy_and_are_not_floating(self):
        for name in self.names:
            with self.subTest(product=name):
                self.assertEqual(cli_pin_problems(ROOT, name), [])

    def test_downloads_and_npm_installs_trust_only_optional_host_ca(self):
        for name in self.names:
            with self.subTest(product=name):
                fragment = (ROOT / 'products' / name / 'Containerfile.agent').read_text(encoding='utf-8')
                problems = (download_problems(ROOT, name) + npm_ca_problems(name, fragment)
                            + pip_ca_problems(name, fragment))
                self.assertEqual(problems, [])

    def test_build_contexts_admit_copy_inputs(self):
        for name in self.names:
            with self.subTest(product=name):
                context = self.assembled / name
                recipe_text = (context / 'Containerfile').read_text(encoding='utf-8')
                problems = build_context_violations(context)
                problems += copied_python_import_violations(context, recipe_text, context / 'network')
                self.assertEqual(problems, [])

    def test_readme_budget_and_links(self):
        for name in self.names:
            with self.subTest(product=name):
                tree = self.trees[name]
                self.assertEqual(readme_length_problems(name, tree), [])
                self.assertEqual(document_link_problems(name, tree, ROOT), [])

    def test_monorepo_document_links(self):
        self.assertEqual(source_document_link_problems(ROOT, self.trees), [])

    def test_document_link_mutations_name_document_and_destination(self):
        copy = copy_checkout(ROOT, self.base / 'document-link-mutations')
        readme = copy / 'README.md'
        original_readme = readme.read_text(encoding='utf-8')
        readme.write_text(original_readme + '\n[Missing](docs/missing.md)\n', encoding='utf-8')
        problems = source_document_link_problems(copy, self.trees)
        self.assertTrue(any('README.md' in item and 'docs/missing.md' in item for item in problems), problems)

        readme.write_text(original_readme, encoding='utf-8')
        guide = copy / 'products/hull-cobalt/docs/antigravity.md'
        original_guide = guide.read_text(encoding='utf-8')
        guide.write_text(original_guide.replace(
            '../../../docs/templates/setup.md.tmpl#windows-with-podman-machine',
            '../../../docs/templates/setup.md.tmpl#missing-anchor'), encoding='utf-8')
        problems = source_document_link_problems(copy, self.trees)
        self.assertTrue(any('products/hull-cobalt/docs/antigravity.md' in item
                            and 'missing-anchor' in item for item in problems), problems)

        original = self.trees['hull-cobalt']['docs/antigravity.md']
        for label, old, new, needle in (
                ('target', '(setup.md#windows-with-podman-machine)',
                 '(missing.md#windows-with-podman-machine)', 'missing.md'),
                ('anchor', '(setup.md#windows-with-podman-machine)',
                 '(setup.md#missing-anchor)', 'missing-anchor')):
            with self.subTest(assembled=label):
                tree = dict(self.trees['hull-cobalt'])
                changed = original[1].decode('utf-8').replace(old, new)
                tree['docs/antigravity.md'] = (original[0], changed.encode('utf-8'))
                problems = document_link_problems('hull-cobalt', tree, ROOT)
                self.assertTrue(any('docs/antigravity.md' in item and needle in item
                                    for item in problems), problems)

    def test_help_documents_bypass_and_profile_hosts(self):
        for name in self.names:
            with self.subTest(product=name):
                self.assertEqual(help_problems(ROOT, name, self.trees[name]), [])

    def test_family_table_matches_every_product(self):
        self.assertEqual(family_table_problems(ROOT, self.trees), [])

    def test_family_table_mutations_name_product_and_path(self):
        cases = {
            'shared_dirs': ('.cache/hull-amber-extra',
                            lambda native: native['shared_dirs'].append('.cache/hull-amber-extra')),
            'cache_dirs': ('.local/share/hull-amber-cache',
                           lambda native: native.setdefault('cache_dirs', []).append(
                               {'path': '.local/share/hull-amber-cache', 'exec': False})),
            'scratch_dirs': ('.local/state/hull-amber-scratch',
                             lambda native: native.setdefault('scratch_dirs', []).append(
                                 '.local/state/hull-amber-scratch')),
        }
        for key, (path, mutate) in cases.items():
            with self.subTest(key=key):
                copy = copy_checkout(ROOT, self.base / ('family-' + key))
                profile_path = copy / 'products/hull-amber/agent/profile.json'
                data = json.loads(profile_path.read_text(encoding='utf-8'))
                mutate(data['native'])
                profile_path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
                problems = family_table_problems(copy, self.trees)
                self.assertTrue(any('hull-amber' in item and path in item for item in problems), problems)

    def test_family_table_reports_unlisted_and_missing_definitions(self):
        copy = copy_checkout(ROOT, self.base / 'family-ghost')
        shutil.copytree(copy / 'products/hull-amber', copy / 'products/hull-ghost')
        profile_path = copy / 'products/hull-ghost/agent/profile.json'
        data = json.loads(profile_path.read_text(encoding='utf-8'))
        data['name'] = 'hull-ghost'
        profile_path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        names = load_assembler(copy).list_products(copy)
        trees = dict(self.trees)
        trees['hull-ghost'] = self.trees['hull-amber']
        problems = family_table_problems(copy, {name: trees[name] for name in names})
        self.assertTrue(any('hull-ghost' in item and FAMILY_TABLE in item and 'does not list' in item
                            for item in problems), problems)

        table_path = copy / FAMILY_TABLE
        table = json.loads(table_path.read_text(encoding='utf-8'))
        table['products']['hull-ghost'] = table['products']['hull-amber']
        table_path.write_text(json.dumps(table, indent=2) + '\n', encoding='utf-8')
        problems = family_table_problems(copy, self.trees)
        self.assertTrue(any('hull-ghost' in item and 'does not define' in item for item in problems), problems)

    def test_family_table_ignores_former_wrapper_checkouts(self):
        workspace = self.base / 'family-wrappers'
        copy = copy_checkout(ROOT, workspace / 'hull')
        wrapper = workspace / 'hull-amber' / 'agent'
        wrapper.mkdir(parents=True)
        (wrapper / 'profile.json').write_text(json.dumps(
            {'name': 'hull-amber', 'native': {'config_home': '.wrong', 'shared_dirs': ['.wrong']}}))
        self.assertEqual(family_table_problems(copy, self.trees), [])

    def test_product_runtime_files_do_not_define_shared_classes(self):
        self.assertEqual(product_runtime_class_problems(ROOT), [])
        with tempfile.TemporaryDirectory(prefix='hull-product-runtime-', dir=test_setting('TEST_TMPDIR')) as temp:
            copy = Path(temp)
            target = copy / 'tests/products/hull-amber/test_runtime_agent.py'
            target.parent.mkdir(parents=True)
            target.write_text('import unittest\n\nclass SessionEngineTests(unittest.TestCase):\n    pass\n')
            self.assertEqual(product_runtime_class_problems(copy),
                             ['tests/products/hull-amber/test_runtime_agent.py: defines its own '
                              'SessionEngineTests; import the shared class'])

    def test_landing_page_lists_products_and_kits(self):
        self.assertEqual(landing_page_problems(ROOT), [])
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        missing = landing_page_row(text.splitlines(), 'hull-quartz')
        self.assertIsNotNone(missing)
        problems = landing_page_problems(ROOT, text.replace(missing + '\n', '', 1))
        self.assertTrue(any('hull-quartz' in item for item in problems), problems)
        kit = 'go-toolchain'
        kit_line = next(line for line in text.splitlines() if line.startswith(f'- [{kit}]('))
        problems = landing_page_problems(ROOT, text.replace(kit_line + '\n', '', 1))
        self.assertTrue(any(f'missing link to kit {kit}' in item for item in problems), problems)

    def test_monorepo_reference_tree_is_built_and_removed(self):
        checkout = copy_checkout(ROOT, self.base / 'reference-checkout')
        shutil.copytree(ROOT / 'tests', checkout / 'tests',
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        tmp = self.base / 'reference-tmp'
        tmp.mkdir(mode=0o700)
        env = os.environ | {'HULL_TEST_TMPDIR': str(tmp), 'PYTHONDONTWRITEBYTECODE': '1'}
        code = ("import sys; sys.path.insert(0, 'tests'); import sandbox_profile; "
                "print(sandbox_profile.REAL_PROFILE.name); print(sandbox_profile.REAL_ROOT); "
                "print((sandbox_profile.REAL_ROOT / 'tests/test_wrapper.py').is_file()); "
                "print((sandbox_profile.REAL_ROOT / 'tests/products').exists())")
        result = subprocess.run([sys.executable, '-B', '-c', code], cwd=checkout, env=env,
                                capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(lines[0], 'hull-core')
        self.assertTrue(Path(lines[1]).is_relative_to(tmp.resolve()))
        self.assertEqual(lines[2:], ['True', 'False'])
        self.assertFalse(Path(lines[1]).exists())


class RealProductIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='hull-isolation-', dir=test_setting('TEST_TMPDIR'))
        cls.base = Path(cls.tmp.name)
        cls.assembler = load_assembler(ROOT)
        cls.names = cls.assembler.list_products(ROOT)
        cls.trees = {name: cls.assembler.product_tree(name, ROOT) for name in cls.names}
        cls.checkout = copy_checkout(ROOT, cls.base / 'checkout')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_eight_real_trees_stay_isolated(self):
        definitions = {name: set(definition_files(ROOT, name)) for name in self.names}
        profiles = {name: profile_of(ROOT, name) for name in self.names}
        reference = self.assembler.REFERENCE_PRODUCT
        agent_products = [name for name in self.names if name != reference]
        for own in self.names:
            tree = self.trees[own]
            with self.subTest(product=own):
                for other in self.names:
                    if other == own:
                        continue
                    for rel in sorted(definitions[other] - definitions[own]):
                        self.assertNotIn(rel, tree, f'{own} holds {other} file {rel}')
                allowed = set(FAMILY_FILES)
                if own == reference:
                    allowed.update(('README.md', 'docs/setup.md'))
                for other in agent_products:
                    if other == own:
                        continue
                    values = (other, profiles[other].env_prefix, profiles[other].label_namespace)
                    for rel, (_, data) in tree.items():
                        if rel in allowed:
                            continue
                        lowered = data.decode('utf-8', errors='replace').lower()
                        for value in values:
                            self.assertNotIn(value.lower(), lowered,
                                             f'{own}/{rel} names {other} as {value}')

    def test_shared_launchers_and_entries_match_the_monorepo(self):
        self.assertEqual(shared_launcher_problems(ROOT, self.trees), [])
        mutated = {name: dict(files) for name, files in self.trees.items()}
        name, shim = 'hull-amber', 'launcher/windows/core.ps1'
        mode, data = mutated[name][shim]
        mutated[name][shim] = (mode, data[:-1] + bytes([data[-1] ^ 1]))
        problems = shared_launcher_problems(ROOT, mutated)
        self.assertIn(f'{name}: {shim} differs from the monorepo shared file', problems)
        mutated = {name: dict(files) for name, files in self.trees.items()}
        entry = f'{name}.sh'
        mode, data = mutated[name][entry]
        mutated[name][entry] = (mode, data + b'\n')
        problems = shared_launcher_problems(ROOT, mutated)
        self.assertIn(f'{name}: {entry} differs from entry/hull.sh', problems)

    def test_changing_one_real_definition_leaves_the_others_unchanged(self):
        before = self.base / 'before'
        self.assembler.build('all', before, root=ROOT)
        checkout = copy_checkout(ROOT, self.base / 'changed')
        profile_path = checkout / 'products/hull-jade/agent/profile.json'
        profile = json.loads(profile_path.read_text(encoding='utf-8'))
        profile['display_name'] = 'Codex Edited'
        profile_path.write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')
        after = self.base / 'after'
        changed_assembler = load_assembler(checkout)
        changed_assembler.build('all', after, root=checkout)
        before_tree = read_tree(before)
        after_tree = read_tree(after)
        for name in self.names:
            with self.subTest(product=name):
                prefix = name + '/'
                self.assertEqual(
                    {rel: value for rel, value in before_tree.items() if rel.startswith(prefix)},
                    {rel: value for rel, value in after_tree.items() if rel.startswith(prefix)}
                ) if name != 'hull-jade' else self.assertNotEqual(
                    {rel: value for rel, value in before_tree.items() if rel.startswith(prefix)},
                    {rel: value for rel, value in after_tree.items() if rel.startswith(prefix)})


class ProductMutationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='hull-product-mut-', dir=test_setting('TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.checkout = copy_checkout(ROOT, self.base / 'checkout')

    def assert_named(self, problems, product, rule):
        self.assertTrue(problems, f'{product}: mutation was not detected')
        self.assertTrue(any(message.startswith(f'{product}:') and rule in message for message in problems),
                        problems)

    def test_floating_pin_mutation_fails_and_names_product_and_rule(self):
        fragment = self.checkout / 'products/hull-slate/Containerfile.agent'
        text = fragment.read_text(encoding='utf-8')
        self.assertIn('ARG OPENCODE_VERSION=2.6.5', text)
        fragment.write_text(text.replace('ARG OPENCODE_VERSION=2.6.5', 'ARG OPENCODE_VERSION=latest', 1),
                            encoding='utf-8')
        problems = cli_pin_problems(self.checkout, 'hull-slate')
        self.assert_named(problems, 'hull-slate', 'CLI pin')
        self.assertTrue(any('floating' in message for message in problems), problems)

    def test_tested_cli_mismatch_mutation_fails_and_names_product_and_rule(self):
        policy_path = self.checkout / 'products/hull-jade/agent/policies/default.json'
        policy = json.loads(policy_path.read_text(encoding='utf-8'))
        policy['tested']['cli'] = policy['tested']['cli'].replace('0.180.0', '0.179.9', 1)
        policy_path.write_text(json.dumps(policy, indent=2) + '\n', encoding='utf-8')
        problems = cli_pin_problems(self.checkout, 'hull-jade')
        self.assert_named(problems, 'hull-jade', 'CLI pin')

    def test_runtime_dependency_floating_pin_mutation_fails(self):
        fragment = self.checkout / 'products/hull-jasper/Containerfile.agent'
        text = fragment.read_text(encoding='utf-8')
        fragment.write_text(text.replace('ARG CPYTHON_VERSION=3.14.11+20261215',
                                         'ARG CPYTHON_VERSION=latest', 1), encoding='utf-8')
        self.assert_named(cli_pin_problems(self.checkout, 'hull-jasper'), 'hull-jasper', 'CLI pin')

    def test_runtime_dependency_version_does_not_mask_cli_mismatch(self):
        fragment = self.checkout / 'products/hull-jasper/Containerfile.agent'
        text = fragment.read_text(encoding='utf-8')
        fragment.write_text(text.replace('ARG MISTRAL_VIBE_VERSION=3.2.10',
                                         'ARG MISTRAL_VIBE_VERSION=3.2.9', 1), encoding='utf-8')
        self.assert_named(cli_pin_problems(self.checkout, 'hull-jasper'), 'hull-jasper', 'CLI pin')

    def test_broken_pip_ca_mutation_fails(self):
        fragment = self.checkout / 'products/hull-jasper/Containerfile.agent'
        text = fragment.read_text(encoding='utf-8').replace(
            'if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> /tmp/pip-ca.pem; fi',
            'true', 1)
        fragment.write_text(text, encoding='utf-8')
        self.assert_named(pip_ca_problems('hull-jasper', text), 'hull-jasper', 'pip CA handling')

    def test_pip_ca_mutations_are_rejected(self):
        source = (self.checkout / 'products/hull-jasper/Containerfile.agent').read_text(encoding='utf-8')
        guarded = 'if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> /tmp/pip-ca.pem; fi'
        cases = {
            'multiline ENV': source.replace('ENV VIBE_HOME=',
                'ENV PIP_CERT=/tmp/pip-ca.pem \\\n    VIBE_HOME=', 1),
            'remove before install': source.replace(
                'PIP_CERT=/tmp/pip-ca.pem /opt/vibe-venv/bin/pip install',
                'rm -f /tmp/pip-ca.pem; PIP_CERT=/tmp/pip-ca.pem /opt/vibe-venv/bin/pip install', 1)
                .replace('    rm -f /tmp/pip-ca.pem; \\\n', '    true; \\\n', 1),
            'copied build-ca': source.replace('COPY network/relay.py',
                'COPY build-ca.pem /tmp/build-ca.pem\nCOPY network/relay.py', 1),
            'unguarded append': source.replace(guarded, 'cat /run/secrets/build-ca >> /tmp/pip-ca.pem', 1),
            'missing binary-only': source.replace('--only-binary=:all: ', '', 1),
        }
        expected = {
            'multiline ENV': 'CA bundle is set with ENV or ARG',
            'remove before install': 'not removed after pip install',
            'copied build-ca': 'CA/build-ca material',
            'unguarded append': 'appended guardedly',
            'missing binary-only': 'not binary-only',
        }
        for label, mutated in cases.items():
            with self.subTest(label=label):
                problems = pip_ca_problems('hull-jasper', mutated)
                self.assert_named(problems, 'hull-jasper', 'pip CA handling')
                self.assertTrue(any(expected[label] in item for item in problems), problems)

    def test_unguarded_node_extra_ca_certs_mutation_fails_and_names_product_and_rule(self):
        fragment_path = self.checkout / 'products/hull-amber/Containerfile.agent'
        fragment = fragment_path.read_text(encoding='utf-8')
        old = '    if [ -s /run/secrets/build-ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/build-ca; fi \\\n'
        self.assertIn(old, fragment)
        fragment_path.write_text(fragment.replace(
            old, '    export NODE_EXTRA_CA_CERTS=/run/secrets/build-ca \\\n', 1), encoding='utf-8')
        problems = npm_ca_problems('hull-amber', fragment_path.read_text(encoding='utf-8'))
        self.assert_named(problems, 'hull-amber', 'npm CA handling')

    def test_download_without_checksum_mutation_fails_and_names_product_and_rule(self):
        fragment_path = self.checkout / 'products/hull-cobalt/Containerfile.agent'
        fragment = fragment_path.read_text(encoding='utf-8')
        old = "    && printf '%s  /tmp/agy/agy.tar.gz\\n' \"$agy_sha512\" | sha512sum --check --strict - \\\n"
        self.assertIn(old, fragment)
        fragment_path.write_text(fragment.replace(old, '    && true \\\n', 1), encoding='utf-8')
        problems = download_problems(self.checkout, 'hull-cobalt')
        self.assert_named(problems, 'hull-cobalt', 'download checksum')

    def test_download_without_bundle_mutation_fails_and_names_product_and_rule(self):
        fragment_path = self.checkout / 'products/hull-slate/Containerfile.agent'
        fragment = fragment_path.read_text(encoding='utf-8')
        old = '    && cat /etc/ssl/certs/ca-certificates.crt > /tmp/opencode-install/ca.pem \\\n'
        self.assertIn(old, fragment)
        fragment = fragment.replace(old, '    && true \\\n', 1)
        fragment = fragment.replace(
            "    && if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> /tmp/opencode-install/ca.pem; fi \\\n",
            '    && true \\\n', 1)
        fragment_path.write_text(fragment, encoding='utf-8')
        problems = download_problems(self.checkout, 'hull-slate')
        self.assert_named(problems, 'hull-slate', 'download bundle')

    def test_fragment_write_to_nanorc_mutation_fails_and_names_product_and_rule(self):
        fragment_path = self.checkout / 'products/hull-quartz/Containerfile.agent'
        fragment = fragment_path.read_text(encoding='utf-8')
        fragment += "RUN echo 'set historylog' >> /etc/nanorc\n"
        fragment_path.write_text(fragment, encoding='utf-8')
        problems = nanorc_problems('hull-quartz', fragment)
        self.assert_named(problems, 'hull-quartz', 'fragment /etc/nanorc')

    def test_fragment_write_to_containers_conf_mutation_fails_and_names_product_and_rule(self):
        fragment_path = self.checkout / 'products/hull-quartz/Containerfile.agent'
        fragment = fragment_path.read_text(encoding='utf-8')
        fragment += "RUN printf '[containers]\\nhttp_proxy = true\\n' > /etc/containers/containers.conf\n"
        fragment_path.write_text(fragment, encoding='utf-8')
        problems = containers_conf_problems('hull-quartz', fragment)
        self.assert_named(problems, 'hull-quartz', 'fragment /etc/containers/containers.conf')

    def test_readme_over_160_lines_mutation_fails_and_names_product_and_rule(self):
        notes = self.checkout / 'products/hull-quartz/agent/readme-notes.md'
        notes.write_text(notes.read_text(encoding='utf-8') + '\n' + '\n'.join(
            f'Extra README line {index}.' for index in range(30)) + '\n', encoding='utf-8')
        assembler = load_assembler(self.checkout)
        tree = assembler.product_tree('hull-quartz', self.checkout)
        problems = readme_length_problems('hull-quartz', tree)
        self.assert_named(problems, 'hull-quartz', 'README length')




class FamilyReservedPathsTests(unittest.TestCase):
    """A schema 3 recipe cannot declare state that overlaps another product's paths."""

    def test_another_products_paths_are_reserved(self):
        product = 'hull-' + 'opal'
        config = '.' + 'rovo' + 'dev'
        shared = '.config/acli'
        cache = '.local/share/acli'
        table = json.loads((ROOT / FAMILY_TABLE).read_text(encoding='utf-8'))['products']
        self.assertEqual(table[product], {'config': config, 'shared_dirs': [shared], 'cache_dirs': [cache],
                                          'scratch_dirs': [], 'agent_mounts': []})
        setup_dir = str(ROOT / 'setup')
        sys.path.insert(0, setup_dir)
        try:
            import toolchains
        finally:
            sys.path.remove(setup_dir)
        reserved = toolchains.family_paths()
        for path, owner in ((config, 'the configuration directory of ' + product),
                            (shared, 'a shared directory of ' + product),
                            (cache, 'a guest cache directory of ' + product),
                            ('.agents', 'the reserved global skills mount (.agents)')):
            with self.subTest(path=path):
                recipe = {'name': 'kit', 'version': '1', 'state': [path + '/child']}
                conflicts = toolchains.state_conflicts(recipe, reserved=reserved)
                self.assertIn((path + '/child', path, owner), conflicts)
                with self.assertRaisesRegex(Exception, re.escape(owner)):
                    toolchains.refuse_conflicts(recipe, conflicts)


AGENT_CAPABILITY_PREFIX = 'agent-'


def pending_capability_names(root):
    """Active change capabilities that have not yet been synced to main specs."""
    changes = Path(root) / 'openspec/changes'
    if not changes.is_dir():
        return set()
    pending = set()
    for path in changes.glob('*/specs/agent-*/spec.md'):
        if path.relative_to(changes).parts[0] != 'archive':
            pending.add(path.parent.name)
    return pending


def agent_capability_problems(product_names, reference_name, capability_names, pending_capability_names=()):
    """Products need an active capability; main-spec capabilities cannot be orphaned."""
    products = set(product_names)
    capabilities = set(capability_names)
    pending = set(pending_capability_names)
    problems = []
    for product in sorted(products - {reference_name}):
        capability = AGENT_CAPABILITY_PREFIX + product
        if capability not in capabilities and capability not in pending:
            problems.append(f'product {product} has no {capability} capability')
    for capability in sorted(name for name in capabilities if name.startswith(AGENT_CAPABILITY_PREFIX)):
        product = capability[len(AGENT_CAPABILITY_PREFIX):]
        if product not in products:
            problems.append(f'capability {capability} names no product {product} in products/')
    return problems


class AgentCapabilities(unittest.TestCase):
    """wrapper-spec-alignment, "Agent capabilities stay in the monorepo"."""

    def capabilities(self):
        self.specs = ROOT / 'openspec/specs'
        return {path.parent.name for path in self.specs.glob('*/spec.md')}

    def products(self):
        return set(load_assembler(ROOT).list_products(ROOT))

    def test_real_agent_capabilities_match_products(self):
        reference = load_assembler(ROOT).REFERENCE_PRODUCT
        self.assertEqual(agent_capability_problems(self.products(), reference, self.capabilities(),
                                                   pending_capability_names(ROOT)), [])

    def test_product_without_its_capability_is_named(self):
        problems = agent_capability_problems({'hull-core', 'example'}, 'hull-core', {'agent-hull-core'})
        self.assertTrue(any('example' in problem and 'agent-example' in problem for problem in problems),
                        problems)

    def test_capability_without_its_product_is_named(self):
        problems = agent_capability_problems({'hull-core'}, 'hull-core', {'agent-example'})
        self.assertTrue(any('agent-example' in problem for problem in problems), problems)

    def test_matching_product_and_capability_pass(self):
        self.assertEqual(
            agent_capability_problems({'hull-core', 'example'}, 'hull-core', {'agent-example'}), [])

    def test_product_capability_in_active_change_passes(self):
        self.assertEqual(agent_capability_problems({'hull-core', 'example'}, 'hull-core', set(),
                                                   {'agent-example'}), [])

    def test_archive_only_product_capability_fails(self):
        self.assertTrue(agent_capability_problems({'hull-core', 'example'}, 'hull-core', set()),
                        'archived capabilities are not passed as pending')

    def test_active_change_capability_without_product_is_not_orphaned(self):
        self.assertEqual(agent_capability_problems({'hull-core'}, 'hull-core', set(), {'agent-example'}), [])

    def test_orphan_main_capability_still_fails_with_pending_capability(self):
        problems = agent_capability_problems({'hull-core'}, 'hull-core', {'agent-example'}, {'agent-other'})
        self.assertTrue(any('agent-example' in problem for problem in problems), problems)

    def test_pending_names_come_only_from_active_change_specs(self):
        with tempfile.TemporaryDirectory(prefix='agent-capabilities-') as directory:
            root = Path(directory)
            active = root / 'openspec/changes/add-example/specs/agent-example/spec.md'
            archived = root / 'openspec/changes/archive/2027-01-01-old/specs/agent-old/spec.md'
            for path in (active, archived):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('# capability\n', encoding='utf-8')
            pending = pending_capability_names(root)
            self.assertEqual(pending, {'agent-example'})
            self.assertEqual(agent_capability_problems({'hull-core', 'example'}, 'hull-core', set(), pending), [])
            self.assertTrue(any('agent-old' in problem for problem in agent_capability_problems(
                {'hull-core', 'old'}, 'hull-core', set(), pending)))
            self.assertEqual(agent_capability_problems({'hull-core'}, 'hull-core', set(), pending), [])
            main_orphan = root / 'openspec/specs/agent-orphan/spec.md'
            main_orphan.parent.mkdir(parents=True)
            main_orphan.write_text('# capability\n', encoding='utf-8')
            main_names = {path.parent.name for path in (root / 'openspec/specs').glob('*/spec.md')}
            self.assertTrue(any('agent-orphan' in problem for problem in agent_capability_problems(
                {'hull-core'}, 'hull-core', main_names, pending)))


if __name__ == '__main__':
    unittest.main()
