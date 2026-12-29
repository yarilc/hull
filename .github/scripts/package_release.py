#!/usr/bin/env python3
"""Validate release metadata and package deterministic Hull release archives.

This script is shared across all Hull repositories via .github/ and derives
all product names and file lists dynamically from agent/profile.json and
setup/common.py --manifest.
"""
import argparse
import ast
import datetime
import gzip
import hashlib
import html
import importlib.util
import io
import json
import os
from pathlib import Path
import posixpath
import re
import stat
import subprocess
import sys
import tempfile
import tarfile
import time
from urllib.parse import quote, unquote, urlsplit, urlunsplit
import zipfile

VERSION_RE = re.compile(r'^[0-9]+\.[0-9]+\.[0-9]+([+-][A-Za-z0-9.-]+)?$')
TAG_RE = re.compile(r'^v([0-9]+\.[0-9]+\.[0-9]+(?:[+-][A-Za-z0-9.-]+)?)$')
WIN_PS1_RE = re.compile(r'^[a-z][a-z0-9-]*\.ps1$')
ARG_VERSION_RE = re.compile(r'^ARG\s+([A-Z0-9_]+_VERSION)=([^\s]+)$')
FORBIDDEN_PREFIXES = ('tests/', 'openspec/', 'tools/', '.github/', 'docs/templates/')
USER_DOCS = (
    'docs/linux.md',
    'docs/macos.md',
    'docs/windows.md',
    'docs/toolchains.md',
    'docs/mirrors.md',
    'docs/security.md',
    'docs/setup.md',
    'docs/network-contract.md',
    'docs/providers.md',
)
SOURCE_DOCS = {
    'docs/launcher-contract.md',
    'docs/launcher-test-map.md',
    'docs/propagation.md',
    'docs/validation.md',
    'network/README.md',
}
SOURCE_SPIKE = re.compile(r'docs/[^/]+-spike\.md')
GITHUB_REMOTE = re.compile(r'(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([^?#]+)')
GITHUB_REPOSITORY = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*')
GIT_COMMIT = re.compile(r'[a-f0-9]{40}')
MARKDOWN_ESCAPE = re.compile(r'\\([\x21-\x2f\x3a-\x40\x5b-\x60\x7b-\x7e])')
FENCE = re.compile(r'^ {0,3}([~]{3,}|[\x60]{3,})(.*)$')
HEADING = re.compile(r'^ {0,3}#{1,6}(?:[ \t]+(.*)|$)', re.MULTILINE)
# Recognize the inline syntax used in the guides. Consume code spans first
# so Markdown examples inside them are not treated as navigable links.
MARKDOWN_TOKEN = re.compile(
    r'(?<![\\\x60])(?P<ticks>\x60+)(?!\x60)(?:(?!\n[ \t]*\n).)*?(?<!\x60)(?P=ticks)(?!\x60)'
    r'|(?<!\\)!?\[(?P<label>(?:\\[^\n]|[^\[\]\\\n]|\[[^\[\]\n]*\])*)\]\([ \t]*'
    r'(?:<(?P<angle>[^<>\n]*)>|(?P<bare>(?:\\[^\n]|[^ \t\n()\\]|\((?:\\[^\n]|[^()\n\\])*\))*))'
    r'''(?:[ \t]+(?:"(?:\\[^\n]|[^"\\\n])*"|'(?:\\[^\n]|[^'\\\n])*'|\([^)\n]*\)))?[ \t]*\)''',
    re.DOTALL,
)
DEFAULT_EPOCH = 1700000000
# Tracked Python files under these prefixes never count as modules the payload needs.
IMPORT_EXCLUDED_PREFIXES = ('tests/', 'tools/', '.github/')
CHECKSUM_LINE = re.compile(r'([0-9a-f]{64})  ([A-Za-z0-9._+-]+)')
ARCHIVE_STEM = re.compile(r'([a-z][a-z0-9-]*)-v([0-9]+\.[0-9]+\.[0-9]+(?:[+-][A-Za-z0-9.-]+)?)')
ARCHIVE_MODES = (0o644, 0o755)
VERIFY_TIMEOUT = 60
SMOKE_RECORD = 'release-smoke.json'
SMOKE_ARCHITECTURES = ('x86_64', 'aarch64')
# Operator checks on a real host with the extracted candidate archive (docs/propagation.md).
SMOKE_CHECKS = ('setup', 'version', 'session')


class PackagingError(Exception):
    """Raised when release metadata or archive inputs fail validation."""


class MissingChangelogSection(PackagingError):
    """The untagged development version has no matching changelog section."""


def load_privacy():
    path = Path(__file__).with_name('privacy.py')
    spec = importlib.util.spec_from_file_location('release_privacy', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


privacy = load_privacy()


def enforce_privacy(check, *args):
    try:
        check(*args)
    except privacy.PrivacyError as error:
        raise PackagingError(f'publication privacy: {error}') from None


def read_text_lf(path):
    """Read a required UTF-8 file and refuse missing files or CR bytes."""
    location = privacy.safe_location(path.name)
    if not path.is_file():
        raise PackagingError(f'missing required file: {location}')
    raw = path.read_bytes()
    if b'\r' in raw:
        raise PackagingError(f'CRLF line endings found in {location}; use LF')
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        raise PackagingError(f'invalid UTF-8 in {location}') from None


def read_version(root):
    """Return the validated semantic version string from root/VERSION."""
    text = read_text_lf(root / 'VERSION')
    version = text[:-1] if text.endswith('\n') else text
    if not version or '\n' in version or not VERSION_RE.fullmatch(version):
        raise PackagingError('VERSION must contain a single semantic version line (X.Y.Z)')
    return version


def read_profile_name(root):
    """Return the product name from agent/profile.json."""
    profile_path = root / 'agent/profile.json'
    try:
        data = json.loads(read_text_lf(profile_path))
    except json.JSONDecodeError as error:
        raise PackagingError(f'invalid JSON in {profile_path}: {error}') from None
    name = data.get('name', '')
    if not isinstance(name, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', name):
        raise PackagingError(f'invalid product name in {profile_path}')
    return name


def extract_changelog_section(root, version):
    """Extract the CHANGELOG.md section body for the given version."""
    text = read_text_lf(root / 'CHANGELOG.md')
    header_re = re.compile(rf'^## \[{re.escape(version)}\](?:\s+-\s+.*)?$')
    next_re = re.compile(r'^## \[')
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if header_re.fullmatch(line.strip()):
            start = idx + 1
            break
    if start is None:
        raise MissingChangelogSection(f'CHANGELOG.md is missing a "## [{version}]" section')
    body = []
    for line in lines[start:]:
        if next_re.match(line):
            break
        body.append(line)
    while body and not body[0].strip():
        body.pop(0)
    while body and not body[-1].strip():
        body.pop()
    if not body:
        raise PackagingError(f'CHANGELOG.md section "## [{version}]" is empty')
    return '\n'.join(body) + '\n'


def has_product_definitions(root):
    root = Path(root)
    return (root / 'products').is_dir() and (root / 'tools/assemble.py').is_file()


def product_names(root):
    root = Path(root).resolve()
    if has_product_definitions(root):
        return load_assembler(root).list_products(root)
    return [read_profile_name(root)]


def current_product_digest(root, name):
    root = Path(root).resolve()
    if has_product_definitions(root):
        return dict(product_functional_hashes(root, name))[name]
    return functional_digest(root, name)


def pinned_components_markdown(root):
    """Return a concise Markdown summary of pinned runtime inputs."""
    root = Path(root)
    lines = ['### Pinned runtime components', '']
    if has_product_definitions(root):
        base = root / 'Containerfile.base'
        base_image = None
        if base.is_file():
            for line in read_text_lf(base).splitlines():
                stripped = line.strip()
                if stripped.startswith('FROM '):
                    base_image = stripped[5:].strip()
                    break
        if base_image:
            lines.append(f'- Base image: `{base_image}`')
        else:
            lines.append('- Base image: (missing)')
        lines.append('')
        for name in load_assembler(root).list_products(root):
            directory = root / 'products' / name
            pins = []
            fragment = directory / 'Containerfile.agent'
            if fragment.is_file():
                for line in read_text_lf(fragment).splitlines():
                    match = ARG_VERSION_RE.fullmatch(line.strip())
                    if match:
                        pins.append(f'  - `{match.group(1)}`: `{match.group(2)}`')
            dot_version = directory / '.version'
            if dot_version.is_file():
                cli_ver = read_text_lf(dot_version).strip()
                if cli_ver:
                    pins.append(f'  - Harness CLI (`.version`): `{cli_ver}`')
            if not pins:
                pins = ['  - shell only']
            lines.append(f'- `{name}`:')
            lines.extend(pins)
            lines.append('')
        return '\n' + '\n'.join(lines).rstrip() + '\n'
    items = []
    containerfile = root / 'Containerfile'
    if containerfile.is_file():
        for line in read_text_lf(containerfile).splitlines():
            stripped = line.strip()
            if stripped.startswith('FROM '):
                items.append(f'- Base image: `{stripped[5:].strip()}`')
            else:
                match = ARG_VERSION_RE.fullmatch(stripped)
                if match:
                    items.append(f'- `{match.group(1)}`: `{match.group(2)}`')
    dot_version = root / '.version'
    if dot_version.is_file():
        cli_ver = read_text_lf(dot_version).strip()
        if cli_ver:
            items.append(f'- Harness CLI (`.version`): `{cli_ver}`')
    if not items:
        return ''
    return '\n### Pinned runtime components\n\n' + '\n'.join(items) + '\n'


def build_release_notes(root, version, *, required=True):
    """Build GitHub Release Markdown notes from CHANGELOG.md and pinned components."""
    try:
        section = extract_changelog_section(root, version)
    except MissingChangelogSection:
        if required:
            raise
        section = ''
    notes = section + pinned_components_markdown(root)
    enforce_privacy(privacy.require_document, notes.encode('utf-8'), 'release-notes.md')
    return notes


def markdown_without_fences(markdown):
    """Mask fenced examples while retaining offsets into the original document."""
    lines = []
    fence = ''
    for line in markdown.splitlines(keepends=True):
        body = line.rstrip('\n')
        marker = FENCE.match(body)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ''
        elif marker:
            fence = marker[1]
        else:
            lines.append(line)
            continue
        lines.append(' ' * len(body) + line[len(body):])
    return ''.join(lines)


def local_links(document, markdown):
    """Yield the spans and normalized targets of inline local Markdown links."""
    for match in MARKDOWN_TOKEN.finditer(markdown_without_fences(markdown)):
        if match['ticks']:
            continue
        group = 'angle' if match['angle'] is not None else 'bare'
        destination = match[group]
        try:
            parts = urlsplit(html.unescape(MARKDOWN_ESCAPE.sub(r'\1', destination)))
            if parts.scheme or parts.netloc:
                continue
            path = unquote(parts.path, errors='strict')
        except ValueError as error:
            raise PackagingError(f'{document}: invalid link {destination!r}: {error}') from None
        if not path:
            target = document
        else:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(document), path))
        if target == '..' or target.startswith(('../', '/')):
            raise PackagingError(f'{document}: link {destination!r} escapes the archive root')
        if '\\' in path or re.search(r'[\x00-\x1f\x7f]', path):
            raise PackagingError(f'{document}: link {destination!r} has an invalid archive path')
        yield match.span(group), destination, parts, target


def markdown_headings(markdown):
    """Return unique anchors for the ATX headings used in the release guides."""
    anchors = set()
    for match in HEADING.finditer(markdown_without_fences(markdown)):
        title = re.sub(r'[ \t]+#+[ \t]*$', '', (match[1] or '').strip())
        title = MARKDOWN_TOKEN.sub(lambda token: token['label'] if token['label'] is not None else token[0], title)
        title = html.unescape(re.sub(r'</?[A-Za-z][^>]*>', '', title))
        slug = re.sub(r'[^\w \t-]', '', title.lower()).replace(' ', '-').replace('\t', '-')
        anchor = slug
        suffix = 1
        while anchor in anchors:
            anchor = f'{slug}-{suffix}'
            suffix += 1
        anchors.add(anchor)
    return anchors


def repository_only(path):
    return (privacy.repository_record(path) or path in SOURCE_DOCS or SOURCE_SPIKE.fullmatch(path) is not None
            or path.startswith('docs/validation/')
            or path == 'openspec' or path.startswith('openspec/'))


def git_output(root, *args):
    """Read local Git metadata without contacting the source repository."""
    try:
        result = subprocess.run(['git', *args], cwd=root, capture_output=True, encoding='utf-8',
                                env={**os.environ, 'GIT_ALLOW_PROTOCOL': ''})
    except FileNotFoundError:
        return None
    return result.stdout.rstrip('\n') if result.returncode == 0 else None


class SourceLinks:
    """Resolve repository-only targets against the source commit or an identified export."""

    def __init__(self, root, repository, revision):
        root = Path(root).resolve()
        toplevel = git_output(root, 'rev-parse', '--show-toplevel')
        self.checkout = bool(toplevel and Path(toplevel).resolve() == root)
        head = git_output(root, 'rev-parse', 'HEAD') if self.checkout else None
        self.root = root
        self.revision = revision or head
        self.repository = repository
        workspace = os.environ.get('GITHUB_WORKSPACE')
        if not self.repository and workspace and Path(workspace).resolve() == root:
            self.repository = os.environ.get('GITHUB_REPOSITORY')
        if not self.repository and self.checkout:
            origin = GITHUB_REMOTE.fullmatch(git_output(root, 'remote', 'get-url', 'origin') or '')
            if origin:
                self.repository = origin[1].rstrip('/').removesuffix('.git')
        if not GITHUB_REPOSITORY.fullmatch(self.repository or ''):
            raise PackagingError('a GitHub source repository is required (use --source-repository OWNER/REPO)')
        if not GIT_COMMIT.fullmatch(self.revision or ''):
            raise PackagingError('a full source commit ID is required (use --source-revision COMMIT)')
        if self.checkout and self.revision != head:
            raise PackagingError('the source revision must match the checkout HEAD')
        self.targets = {}
        self.headings = {}

    def url(self, parts, target):
        path = self.root / target
        if target not in self.targets:
            if self.checkout:
                kind = git_output(self.root, 'cat-file', '-t', f'{self.revision}:{target}')
            elif path.resolve().is_relative_to(self.root):
                kind = 'tree' if path.is_dir() else 'blob' if path.is_file() else None
            else:
                kind = None
            if kind not in ('blob', 'tree'):
                raise PackagingError(f'target is missing at source revision {self.revision}')
            self.targets[target] = kind
        kind = self.targets[target]
        if parts.path.endswith('/') and kind != 'tree':
            raise PackagingError('a trailing slash requires a directory target')
        if parts.fragment and kind == 'blob' and target.endswith('.md'):
            if target not in self.headings:
                if self.checkout:
                    markdown = git_output(self.root, 'show', f'{self.revision}:{target}')
                    if markdown is None:
                        raise PackagingError(f'cannot read target at source revision {self.revision}')
                else:
                    markdown = read_text_lf(path)
                self.headings[target] = markdown_headings(markdown)
            if unquote(parts.fragment) not in self.headings[target]:
                raise PackagingError(f'heading is missing at source revision {self.revision}')
        return urlunsplit(('https', 'github.com',
                           f'/{self.repository}/{kind}/{self.revision}/{quote(target)}',
                           parts.query, parts.fragment))


def render_documentation(root, files, source_repository, source_revision, link_root=None):
    """Convert repository-only links in the archive copy of each Markdown file."""
    root = Path(root).resolve()
    source = None
    documents = {}
    payload = set(files)
    for document in files:
        if not document.endswith('.md'):
            continue
        markdown = read_text_lf(root / document)
        enforce_privacy(privacy.require_document, markdown.encode('utf-8'), document)
        chunks = []
        cursor = 0
        for (start, end), destination, parts, target in local_links(document, markdown):
            if target in payload or not repository_only(target):
                continue
            try:
                if source is None:
                    source = SourceLinks(link_root or root, source_repository, source_revision)
                url = source.url(parts, target)
            except PackagingError as error:
                raise PackagingError(f'{document}: link {destination!r}: {error}') from None
            chunks.extend((markdown[cursor:start], url))
            cursor = end
        chunks.append(markdown[cursor:])
        documents[document] = ''.join(chunks).encode('utf-8')
    return documents


def manifest_files(root):
    """Return the set of paths reported by setup/common.py --manifest."""
    result = subprocess.run(
        [sys.executable, '-I', '-B', 'setup/common.py', '--manifest'],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        err = result.stderr.decode('utf-8', errors='replace').strip()
        raise PackagingError(f'setup/common.py --manifest failed: {err}')
    return {item.decode('utf-8') for item in result.stdout.split(b'\0') if item}


def collect_release_files(root):
    """Collect and validate the sorted relative paths to include in release archives."""
    root = Path(root).resolve()
    name = read_profile_name(root)
    files = manifest_files(root)
    files.add(f'{name}.ps1')
    win_dir = root / 'launcher/windows'
    if win_dir.is_dir():
        for path in sorted(win_dir.iterdir()):
            if path.is_file() and WIN_PS1_RE.fullmatch(path.name):
                files.add(f'launcher/windows/{path.name}')
    for meta in ('LICENSE', 'README.md', 'CHANGELOG.md', 'VERSION'):
        files.add(meta)
    for doc in USER_DOCS:
        if (root / doc).is_file():
            files.add(doc)
    readme = read_text_lf(root / 'README.md')
    enforce_privacy(privacy.require_document, readme.encode('utf-8'), 'README.md')
    for _, destination, _, target in local_links('README.md', readme):
        if posixpath.dirname(target) == 'docs' and target.endswith('.md') and not repository_only(target):
            guide = root / target
            if not guide.is_file() or not guide.resolve().is_relative_to(root):
                raise PackagingError(f'README.md: link {destination!r} has no guide in the checkout')
            files.add(target)

    ordered = sorted(files)
    for rel in ordered:
        enforce_privacy(privacy.require_payload_path, rel)
        if rel.startswith(FORBIDDEN_PREFIXES):
            raise PackagingError(f'forbidden path in release payload: {privacy.safe_location(rel)}')
        full = root / rel
        if not full.is_file():
            raise PackagingError(f'missing release payload file: {rel}')
        if rel.endswith('.md') and not full.resolve().is_relative_to(root):
            raise PackagingError(f'document resolves outside the checkout: {rel}')
        raw = full.read_bytes()
        if b'\0' not in raw and b'\r' in raw:
            raise PackagingError(f'CRLF line endings found in release file: {rel}')
    check_imported_modules(root, ordered)
    return name, ordered


def source_python_files(root):
    """Return the checkout's Python files: tracked ones in a Git checkout, else a walk of the tree."""
    toplevel = git_output(root, 'rev-parse', '--show-toplevel')
    if toplevel and Path(toplevel).resolve() == root:
        listing = git_output(root, 'ls-files', '-z')
        if listing is not None:
            return [rel for rel in listing.split('\0') if rel.endswith('.py')]
    found = []
    for path in root.rglob('*.py'):
        parts = path.relative_to(root).parts
        if '__pycache__' not in parts and '.git' not in parts and path.is_file():
            found.append(path.relative_to(root).as_posix())
    return sorted(found)


def imported_names(source, rel):
    """Return the top-level module names that a Python file imports anywhere in its body."""
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError as error:
        raise PackagingError(f'cannot parse {rel}: {error.msg} (line {error.lineno})') from None
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split('.')[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split('.')[0])
    return names


def check_imported_modules(root, files):
    """Refuse a payload whose Python files import a checkout module that the payload leaves out."""
    modules = {}
    for rel in source_python_files(root):
        if not rel.startswith(IMPORT_EXCLUDED_PREFIXES):
            modules.setdefault(posixpath.basename(rel)[:-3], []).append(rel)
    payload = set(files)
    missing = []
    for rel in files:
        if not rel.endswith('.py'):
            continue
        for name in sorted(imported_names(read_text_lf(root / rel), rel)):
            paths = sorted(modules.get(name, ()))
            if paths and not payload.intersection(paths):
                missing.append(f'{rel} imports {name} from {", ".join(paths)}')
    if missing:
        raise PackagingError('release payload leaves out imported modules: ' + '; '.join(missing))


def _file_mode(path, rel):
    if rel.endswith('.sh') or (path.stat().st_mode & 0o111):
        return 0o755
    return 0o644


def _sha256_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(65536), b''):
            digest.update(chunk)
    return digest.hexdigest()


def functional_digest(root, name=None):
    """Return the functional payload digest: manifest paths without VERSION plus Windows entry files."""
    root = Path(root).resolve()
    if name is None:
        name = read_profile_name(root)
    paths = {path for path in manifest_files(root) if path != 'VERSION'}
    paths.add(f'{name}.ps1')
    win_dir = root / 'launcher/windows'
    if win_dir.is_dir():
        for path in sorted(win_dir.iterdir()):
            if path.is_file() and WIN_PS1_RE.fullmatch(path.name):
                paths.add(f'launcher/windows/{path.name}')
    lines = ['hull-functional-sha256 v1\n']
    for rel in sorted(paths):
        path = root / rel
        if not path.is_file():
            raise PackagingError(f'missing functional payload file: {rel}')
        lines.append(f'{_file_mode(path, rel):04o} {_sha256_file(path)} {rel}\n')
    return hashlib.sha256(''.join(lines).encode('utf-8')).hexdigest()


def check_archive_documents(archive, members, read, stem, files):
    """Validate path and heading targets against the members of this archive."""
    enforce_privacy(privacy.check_archive_members, members, read, stem)
    prefix = stem + '/'
    if sorted(members) != [prefix + path for path in files]:
        raise PackagingError(f'{archive}: archive members differ from the release payload')
    directories = {'.'}
    documents = {}
    for member in files:
        parent = posixpath.dirname(member)
        while parent and parent not in directories:
            directories.add(parent)
            parent = posixpath.dirname(parent)
        if member.endswith('.md'):
            documents[member] = read(prefix + member).decode('utf-8')
    paths = set(files)
    headings = {}
    for document, markdown in documents.items():
        for _, destination, parts, target in local_links(document, markdown):
            if target not in directories and (target not in paths or parts.path.endswith('/')):
                raise PackagingError(f'{archive}: {document}: link {destination!r} has no archive target')
            if parts.fragment and target in documents:
                if target not in headings:
                    headings[target] = markdown_headings(documents[target])
                if unquote(parts.fragment) not in headings[target]:
                    raise PackagingError(f'{archive}: {document}: link {destination!r} has no archive heading')
    return documents


def write_archives(root, output_dir, stem, files, documents, epoch):
    """Write both formats using the same prepared documentation."""
    zip_time = time.gmtime(epoch)[:6]
    tar_path = output_dir / f'{stem}.tar.gz'
    zip_path = output_dir / f'{stem}.zip'

    with tar_path.open('wb') as raw_out:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw_out, mtime=0) as gz_out:
            with tarfile.open(fileobj=gz_out, mode='w', format=tarfile.PAX_FORMAT) as tar:
                for rel in files:
                    src = root / rel
                    data = documents[rel] if rel in documents else src.read_bytes()
                    info = tarfile.TarInfo(name=f'{stem}/{rel}')
                    info.size = len(data)
                    info.mode = _file_mode(src, rel)
                    info.mtime = epoch
                    info.uid = 0
                    info.gid = 0
                    info.uname = ''
                    info.gname = ''
                    tar.addfile(info, io.BytesIO(data))

    with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in files:
            src = root / rel
            data = documents[rel] if rel in documents else src.read_bytes()
            info = zipfile.ZipInfo(filename=f'{stem}/{rel}', date_time=zip_time)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | _file_mode(src, rel)) << 16
            zf.writestr(info, data)

    with tarfile.open(tar_path, 'r:gz') as tar:
        def read_member(name):
            member = tar.getmember(name)
            if not member.isfile():
                raise OSError('Expected a regular tar member')
            with tar.extractfile(member) as item:
                return item.read()

        tar_documents = check_archive_documents(tar_path.name, tar.getnames(), read_member, stem, files)
    with zipfile.ZipFile(zip_path) as zf:
        def read_member(name):
            member = zf.getinfo(name)
            if not stat.S_ISREG(member.external_attr >> 16):
                raise OSError('Expected a regular ZIP member')
            return zf.read(member)

        zip_documents = check_archive_documents(zip_path.name, zf.namelist(), read_member, stem, files)
    if tar_documents != zip_documents:
        raise PackagingError('documentation differs between the tar and ZIP archives')
    return tar_path, zip_path


def package_tree(tree_root, output_dir, *, tag=None, source_date_epoch=None, source_repository=None,
                 source_revision=None, link_root=None):
    """Package one assembled or checkout tree into deterministic archives and SHA256SUMS."""
    tree_root = Path(tree_root).resolve()
    output_dir = Path(output_dir).resolve()
    version = read_version(tree_root)
    if tag is not None:
        match = TAG_RE.fullmatch(tag)
        if not match:
            raise PackagingError(f'invalid release tag {tag!r}; expected v<X.Y.Z>')
        if match.group(1) != version:
            raise PackagingError(f'tag {tag} does not match VERSION {version}')
    build_release_notes(tree_root, version, required=tag is not None)

    name, files = collect_release_files(tree_root)
    epoch_raw = source_date_epoch if source_date_epoch is not None else os.environ.get('SOURCE_DATE_EPOCH')
    epoch = int(epoch_raw) if epoch_raw is not None else DEFAULT_EPOCH
    stem = f'{name}-v{version}'
    documents = render_documentation(tree_root, files, source_repository, source_revision, link_root=link_root)
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.package-', dir=output_dir) as temporary:
        staging = Path(temporary)
        tar_path, zip_path = write_archives(tree_root, staging, stem, files, documents, epoch)
        checksums = staging / 'SHA256SUMS'
        lines = [f'{_sha256_file(artifact)}  {artifact.name}\n' for artifact in (tar_path, zip_path)]
        checksums.write_text(''.join(lines), encoding='utf-8')
        for artifact in (tar_path, zip_path, checksums):
            artifact.replace(output_dir / artifact.name)
    return {
        'name': name,
        'version': version,
        'tarball': output_dir / tar_path.name,
        'zipfile': output_dir / zip_path.name,
        'checksums': output_dir / checksums.name,
    }


def package_release(root, output_dir, *, tag=None, source_date_epoch=None, source_repository=None,
                    source_revision=None, product=None):
    """Create deterministic .tar.gz, .zip, and SHA256SUMS in output_dir."""
    if product is not None:
        return package_products(root, product, output_dir, tag=tag, source_date_epoch=source_date_epoch,
                                source_repository=source_repository, source_revision=source_revision)
    return package_tree(root, output_dir, tag=tag, source_date_epoch=source_date_epoch,
                        source_repository=source_repository, source_revision=source_revision, link_root=root)


def load_assembler(root):
    root = Path(root).resolve()
    tool = root / 'tools/assemble.py'
    if not (root / 'products').is_dir() or not tool.is_file():
        raise PackagingError('product packaging requires products/ and tools/assemble.py in the checkout root')
    spec = importlib.util.spec_from_file_location('hull_assemble_for_packaging', tool)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference_product(root):
    root = Path(root)
    if (root / 'products').is_dir() and (root / 'tools/assemble.py').is_file():
        return load_assembler(root).REFERENCE_PRODUCT
    return read_profile_name(root)


def selected_products(root, product):
    assembler = load_assembler(root)
    names = assembler.list_products(root)
    if not names:
        raise PackagingError('no product definitions found in products/')
    if product == 'all':
        return assembler, names
    if product not in names:
        raise PackagingError(f'unknown product {product!r}; available: ' + ', '.join(names))
    return assembler, [product]


def _write_product_tree(target, tree):
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    for rel, (mode, data) in sorted(tree.items()):
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode)


def product_functional_hashes(root, product):
    """Return [(name, digest)] for the selected product definitions."""
    root = Path(root).resolve()
    assembler, names = selected_products(root, product)
    trees = [(name, assembler.product_tree(name, root)) for name in names]
    results = []
    with tempfile.TemporaryDirectory(prefix='.product-hash-') as temporary:
        for name, tree in trees:
            target = Path(temporary) / name
            _write_product_tree(target, tree)
            results.append((name, functional_digest(target, name)))
    return results


def package_products(root, product, output_dir, *, tag=None, source_date_epoch=None, source_repository=None,
                     source_revision=None):
    """Assemble selected products and package them with one combined SHA256SUMS."""
    root = Path(root).resolve()
    output_dir = Path(output_dir).resolve()
    assembler, names = selected_products(root, product)
    trees = [(name, assembler.product_tree(name, root)) for name in names]
    version = read_version(root)
    if tag is not None:
        match = TAG_RE.fullmatch(tag)
        if not match:
            raise PackagingError(f'invalid release tag {tag!r}; expected v<X.Y.Z>')
        if match.group(1) != version:
            raise PackagingError(f'tag {tag} does not match VERSION {version}')
    output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix='.staging-', dir=output_dir) as temporary:
        staging = Path(temporary)
        archive_dir = staging / 'archives'
        archive_dir.mkdir()
        for name, tree in trees:
            tree_root = staging / 'trees' / name
            _write_product_tree(tree_root, tree)
            result = package_tree(tree_root, archive_dir, tag=tag, source_date_epoch=source_date_epoch,
                                  source_repository=source_repository, source_revision=source_revision,
                                  link_root=root)
            if result['name'] != name:
                raise PackagingError(f'assembled tree {name!r} names product {result["name"]!r}')
            results.append(result)
        archives = sorted((path for path in archive_dir.iterdir() if path.name != 'SHA256SUMS'),
                          key=lambda path: path.name)
        lines = [f'{_sha256_file(artifact)}  {artifact.name}\n' for artifact in archives]
        checksums = archive_dir / 'SHA256SUMS'
        checksums.write_text(''.join(lines), encoding='utf-8')
        for artifact in [*archives, checksums]:
            artifact.replace(output_dir / artifact.name)
    return results


def read_release_assets(directory):
    """Check SHA256SUMS in directory and return [(stem, tar path, zip path)] sorted by stem."""
    directory = Path(directory)
    entries = {}
    for line in read_text_lf(directory / 'SHA256SUMS').splitlines():
        match = CHECKSUM_LINE.fullmatch(line)
        if not match:
            raise PackagingError(f'SHA256SUMS: malformed line {line!r}')
        name, digest = match[2], match[1]
        if name in entries:
            raise PackagingError(f'SHA256SUMS: repeated archive line {name!r}')
        entries[name] = digest
    if not entries:
        raise PackagingError('SHA256SUMS must list at least one <name>-vX.Y.Z.tar.gz and its matching .zip')
    products = {}
    for filename, digest in sorted(entries.items()):
        if filename.endswith('.tar.gz'):
            stem, suffix = filename[:-7], '.tar.gz'
        elif filename.endswith('.zip'):
            stem, suffix = filename[:-4], '.zip'
        else:
            raise PackagingError(f'SHA256SUMS: archive name {filename!r} is not <name>-vX.Y.Z.tar.gz or .zip')
        match = ARCHIVE_STEM.fullmatch(stem)
        if not match:
            raise PackagingError(f'SHA256SUMS: archive name {filename!r} is not <name>-vX.Y.Z.tar.gz or .zip')
        product, version = match.groups()
        products.setdefault(product, []).append((suffix, stem, filename, version, digest))
    versions = set()
    pairs = []
    for product, items in sorted(products.items()):
        tars = [item for item in items if item[0] == '.tar.gz']
        zips = [item for item in items if item[0] == '.zip']
        names = ', '.join(sorted(item[2] for item in items))
        if len(tars) > 1 or len(zips) > 1:
            raise PackagingError(f'SHA256SUMS: product {product!r} is repeated: {names}')
        if len(tars) != 1 or len(zips) != 1:
            present = tars[0][2] if tars else zips[0][2]
            expected = (tars[0][1] + '.zip') if tars else (zips[0][1] + '.tar.gz')
            raise PackagingError(f'SHA256SUMS: {present} is missing its matching {expected}')
        if tars[0][1] != zips[0][1]:
            raise PackagingError(f'SHA256SUMS: {tars[0][2]} and {zips[0][2]} name different versions of {product!r}')
        versions.add(tars[0][3])
        pairs.append((tars[0][1], directory / tars[0][2], directory / zips[0][2],
                      tars[0][2], zips[0][2], tars[0][4], zips[0][4]))
    if len(versions) != 1:
        raise PackagingError('SHA256SUMS: archives of mixed versions: ' + ', '.join(sorted(entries)))
    for _, tar_path, zip_path, tar_name, zip_name, tar_digest, zip_digest in pairs:
        for name, path, digest in ((tar_name, tar_path, tar_digest), (zip_name, zip_path, zip_digest)):
            if not path.is_file():
                raise PackagingError(f'{name}: listed in SHA256SUMS but missing')
            if _sha256_file(path) != digest:
                raise PackagingError(f'{name}: checksum does not match SHA256SUMS')
    return sorted((stem, tar_path, zip_path) for stem, tar_path, zip_path, *_ in pairs)


def member_path(archive, name, stem, directory):
    """Return the member's path below stem, refusing absolute, parent and foreign paths."""
    text = name[:-1] if directory and name.endswith('/') else name
    parts = text.split('/')
    if ('\\' in name or '\0' in name or name.startswith('/') or parts[0] != stem
            or any(part in ('', '.', '..') for part in parts)):
        raise PackagingError(f'{archive}: unsafe member {name!r}')
    if len(parts) == 1 and not directory:
        raise PackagingError(f'{archive}: member {name!r} is not inside {stem}/')
    return '/'.join(parts[1:])


def checked_mode(archive, name, mode):
    if mode not in ARCHIVE_MODES:
        raise PackagingError(f'{archive}: member {name!r} has mode {mode:o}, expected 644 or 755')
    return mode


def tar_members(path, stem):
    """Validate every tar member, then return {relative path: (mode, bytes)}."""
    files = {}
    with tarfile.open(path, 'r:gz') as tar:
        members = tar.getmembers()
        for member in members:
            if not (member.isreg() or member.isdir()):
                raise PackagingError(f'{path.name}: unsafe member {member.name!r} (not a regular file or directory)')
            rel = member_path(path.name, member.name, stem, member.isdir())
            if member.isreg():
                if rel in files:
                    raise PackagingError(f'{path.name}: repeated member {member.name!r}')
                files[rel] = checked_mode(path.name, member.name, member.mode & 0o7777)
        for member in members:
            if member.isreg():
                rel = member_path(path.name, member.name, stem, False)
                with tar.extractfile(member) as item:
                    files[rel] = (files[rel], item.read())
    return files


def zip_members(path, stem):
    """Validate every ZIP member, then return {relative path: (mode, bytes)}."""
    files = {}
    with zipfile.ZipFile(path) as zf:
        infos = zf.infolist()
        for info in infos:
            unix = info.external_attr >> 16
            kind = stat.S_IFMT(unix)
            directory = info.is_dir()
            if info.create_system != 3 or kind not in ((stat.S_IFDIR,) if directory else (stat.S_IFREG,)):
                raise PackagingError(f'{path.name}: unsafe member {info.filename!r} (not a regular file or directory)')
            rel = member_path(path.name, info.filename, stem, directory)
            if not directory:
                if rel in files:
                    raise PackagingError(f'{path.name}: repeated member {info.filename!r}')
                files[rel] = checked_mode(path.name, info.filename, stat.S_IMODE(unix))
        for info in infos:
            if not info.is_dir():
                rel = member_path(path.name, info.filename, stem, False)
                files[rel] = (files[rel], zf.read(info))
    return files


def write_tree(target, files):
    for rel, (mode, data) in sorted(files.items()):
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode)


def read_tree(target):
    found = {}
    for path in sorted(target.rglob('*')):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise PackagingError(f'extracted tree holds an unexpected entry: {path}')
        if path.is_file():
            found[path.relative_to(target).as_posix()] = (stat.S_IMODE(path.stat().st_mode), path.read_bytes())
    return found


def extract_archive_pair(stem, tar_path, zip_path, staging):
    """Verify both formats extract to identical trees; return the extracted tree path."""
    trees = {}
    for label, path, reader in (('tar', tar_path, tar_members), ('zip', zip_path, zip_members)):
        files = reader(path, stem)
        if not files:
            raise PackagingError(f'{path.name}: archive holds no files')
        target = staging / label / stem
        target.mkdir(parents=True)
        write_tree(target, files)
        trees[label] = (path.name, read_tree(target))
    (tar_name, tar_tree), (zip_name, zip_tree) = trees['tar'], trees['zip']
    for rel in sorted(set(tar_tree) | set(zip_tree)):
        if rel not in tar_tree or rel not in zip_tree:
            raise PackagingError(f'{stem}/{rel} is only in {tar_name if rel in tar_tree else zip_name}')
        if tar_tree[rel][1] != zip_tree[rel][1]:
            raise PackagingError(f'{stem}/{rel} differs in bytes between {tar_name} and {zip_name}')
        if tar_tree[rel][0] != zip_tree[rel][0]:
            raise PackagingError(f'{stem}/{rel} differs in mode between {tar_name} and {zip_name}')
    return staging / 'tar' / stem


def run_extracted(tree, home, command):
    """Run command from the extracted tree with a minimal environment and a timeout."""
    env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'LC_ALL': 'C', 'HOME': str(home)}
    try:
        return subprocess.run(command, cwd=tree, env=env, capture_output=True, timeout=VERIFY_TIMEOUT, check=False)
    except subprocess.TimeoutExpired:
        raise PackagingError(f'{" ".join(command)}: no exit within {VERIFY_TIMEOUT} seconds') from None


def describe(result):
    output = (result.stdout + result.stderr).decode('utf-8', errors='replace').strip()
    return f'exit {result.returncode}: {output[-2000:]!r}'


def verify_product_tree(tree, stem, home, *, platform=sys.platform):
    """Check that the extracted product is complete and starts offline; return its file count."""
    name, version = ARCHIVE_STEM.fullmatch(stem).groups()
    if read_profile_name(tree) != name or read_version(tree) != version:
        raise PackagingError(f'{stem}: VERSION or agent/profile.json does not match the archive name')
    manifest = run_extracted(tree, home, [sys.executable, '-I', '-B', 'setup/common.py', '--manifest'])
    if manifest.returncode != 0:
        raise PackagingError(f'{stem}: setup/common.py --manifest failed, {describe(manifest)}')
    listed = [item.decode('utf-8') for item in manifest.stdout.split(b'\0') if item]
    missing = [rel for rel in listed if not (tree / rel).is_file()]
    if not listed or missing:
        raise PackagingError(f'{stem}: manifest paths missing from the archive: {", ".join(missing) or "(empty manifest)"}')
    version_run = run_extracted(tree, home, ['bash', f'./{name}.sh', '--hull-version'])
    if version_run.returncode != 0 or version_run.stdout != f'{name} {version}\n'.encode():
        raise PackagingError(f'{stem}: --hull-version did not print "{name} {version}", {describe(version_run)}')
    help_run = run_extracted(tree, home, ['bash', f'./{name}.sh', '--hull-help'])
    common_help = help_run.stdout
    prefix_valid = True
    if platform == 'darwin':
        paragraph, separator, common_help = common_help.partition(b'\n\n')
        prefix_valid = bool(separator) and paragraph.startswith(f'{name} on macOS '.encode())
    if help_run.returncode != 0 or not prefix_valid or common_help != (tree / 'help/main.txt').read_bytes():
        raise PackagingError(f'{stem}: --hull-help did not print help/main.txt, {describe(help_run)}')
    return len(listed)


class VerificationResults(list):
    """Archive verification results; a single result keeps the old dict-style indexing."""

    def __getitem__(self, key):
        if isinstance(key, str):
            if len(self) != 1:
                raise KeyError(key)
            return super().__getitem__(0)[key]
        return super().__getitem__(key)


def verify_archives(directory, *, product=True, platform=sys.platform):
    """Verify every archive pair in SHA256SUMS; run product checks unless product is False."""
    directory = Path(directory).resolve()
    if not directory.is_dir():
        raise PackagingError(f'no release asset directory at {directory}')
    pairs = read_release_assets(directory)
    results = VerificationResults()
    with tempfile.TemporaryDirectory(prefix='.verify-', dir=directory) as temporary:
        staging = Path(temporary)
        for index, (stem, tar_path, zip_path) in enumerate(pairs):
            pair_dir = staging / str(index)
            pair_dir.mkdir()
            tree = extract_archive_pair(stem, tar_path, zip_path, pair_dir)
            files = len(read_tree(tree))
            name, version = ARCHIVE_STEM.fullmatch(stem).groups()
            digest = None
            if product:
                home = pair_dir / 'home'
                home.mkdir()
                verify_product_tree(tree, stem, home, platform=platform)
                digest = functional_digest(tree, name)
            results.append({'stem': stem, 'name': name, 'version': version, 'files': files,
                            'functional_sha256': digest})
    return results


def check_tag(root, tag):
    """Return the version when tag is v<VERSION> and CHANGELOG.md has its section."""
    version = read_version(root)
    match = TAG_RE.fullmatch(tag)
    if not match or match.group(1) != version:
        raise PackagingError(f'tag {tag!r} does not match VERSION {version!r}')
    extract_changelog_section(root, version)
    return version


def git_required(root, *args):
    output = git_output(root, *args)
    if output is None:
        raise PackagingError(f'git {" ".join(args)} failed in {root}')
    return output


SMOKE_STATUSES = ('pass', 'fail', 'not-run')
SMOKE_DIGEST_RE = re.compile(r'^[0-9a-f]{64}$')
SMOKE_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def canonical_smoke_record(record):
    """Return the canonical JSON bytes of a schema 2 smoke record."""
    return json.dumps(record, indent=2, sort_keys=True, ensure_ascii=True) + '\n'


def validate_smoke_run(run):
    """Validate and normalize one product/architecture smoke run."""
    if not isinstance(run, dict):
        raise PackagingError('run must be a JSON object')
    required = ('commit', 'date', 'functional_sha256', 'host', 'operator', 'tests', 'version')
    missing = [key for key in required if key not in run]
    if missing:
        raise PackagingError('run is missing field(s): ' + ', '.join(missing))
    extra = sorted(set(run) - set(required))
    if extra:
        raise PackagingError('run has unknown field(s): ' + ', '.join(extra))
    checks = run['tests']
    if not isinstance(checks, dict) or set(checks) != set(SMOKE_CHECKS):
        raise PackagingError('tests must hold setup, version and session results')
    for check in SMOKE_CHECKS:
        if checks[check] not in SMOKE_STATUSES:
            raise PackagingError(f'tests.{check} must be pass, fail or not-run')
    commit = run['commit']
    if not isinstance(commit, str) or not GIT_COMMIT.fullmatch(commit):
        raise PackagingError('commit must be a full 40-character lowercase hex commit')
    date = run['date']
    if not isinstance(date, str) or not SMOKE_DATE_RE.fullmatch(date):
        raise PackagingError('date must be YYYY-MM-DD')
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        raise PackagingError('date must be a valid YYYY-MM-DD date') from None
    digest = run['functional_sha256']
    if not isinstance(digest, str) or not SMOKE_DIGEST_RE.fullmatch(digest):
        raise PackagingError('functional_sha256 must be 64 lowercase hex characters')
    version = run['version']
    if not isinstance(version, str) or not VERSION_RE.fullmatch(version):
        raise PackagingError('version must be a semantic version')
    for field in ('host', 'operator'):
        value = run[field]
        if not isinstance(value, str) or not value.strip():
            raise PackagingError(f'{field} must be a nonempty string')
    return {key: run[key] for key in required}


def load_smoke_record(root, *, missing_ok=False):
    path = Path(root) / SMOKE_RECORD
    if not path.is_file():
        if missing_ok:
            return None
        raise PackagingError(f'missing required file: {SMOKE_RECORD}')
    try:
        data = json.loads(read_text_lf(path))
    except json.JSONDecodeError as error:
        raise PackagingError(f'invalid JSON in {SMOKE_RECORD}: {error}') from None
    if not isinstance(data, dict):
        raise PackagingError(f'{SMOKE_RECORD} must hold a JSON object')
    if data.get('schema') != 2 or isinstance(data.get('schema'), bool):
        raise PackagingError(f'{SMOKE_RECORD} must use schema 2, found {data.get("schema")!r}')
    products = data.get('products')
    if not isinstance(products, dict):
        raise PackagingError(f'{SMOKE_RECORD}: products must be an object')
    for product, arches in products.items():
        if not isinstance(product, str) or not isinstance(arches, dict):
            raise PackagingError(f'{SMOKE_RECORD}: product entries must map architectures to runs')
        for arch in arches:
            if arch not in SMOKE_ARCHITECTURES:
                raise PackagingError(f'{SMOKE_RECORD}: unknown architecture {arch!r} for {product}')
    return data


def write_smoke_record(path, record):
    path = Path(path)
    path.write_text(canonical_smoke_record(record), encoding='utf-8')


def record_smoke(root, product, arch, run_file):
    """Validate one run and update release-smoke.json canonically."""
    root = Path(root).resolve()
    if arch not in SMOKE_ARCHITECTURES:
        raise PackagingError(f'unknown architecture: {arch}')
    names = product_names(root)
    if product not in names:
        raise PackagingError(f'unknown product: {product}')
    try:
        run_data = json.loads(Path(run_file).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise PackagingError(f'cannot read run file {run_file}: {error}') from None
    run = validate_smoke_run(run_data)
    record = load_smoke_record(root, missing_ok=True)
    if record is None:
        record = {'products': {}, 'schema': 2}
    products = {name: dict(arches) for name, arches in record['products'].items()}
    products.setdefault(product, {})[arch] = run
    record = {'products': products, 'schema': 2}
    write_smoke_record(root / SMOKE_RECORD, record)
    return record


def smoke_run_problems(root, run, digest, head):
    problems = []
    try:
        validated = validate_smoke_run(run)
    except PackagingError as error:
        return [str(error)]
    if validated['functional_sha256'] != digest:
        problems.append('functional_sha256 is stale')
    failed = [check for check in SMOKE_CHECKS if validated['tests'][check] != 'pass']
    if failed:
        problems.append('lacks a pass for ' + ', '.join(failed))
    if subprocess.run(['git', 'merge-base', '--is-ancestor', validated['commit'], head], cwd=root,
                      capture_output=True).returncode != 0:
        problems.append(f'commit {validated["commit"]} is not an ancestor of HEAD')
    return problems


def check_smoke(root, tag):
    """Validate release-smoke.json for tag against every product's current digest."""
    root = Path(root).resolve()
    check_tag(root, tag)
    record = load_smoke_record(root)
    names = product_names(root)
    products = record['products']
    problems = []
    for product in sorted(set(products) - set(names)):
        problems.append(f'{product}: unknown product')
    digests = {name: current_product_digest(root, name) for name in names}
    head = git_required(root, 'rev-parse', 'HEAD')
    accepted = {}
    for name in names:
        entry = products.get(name)
        if not isinstance(entry, dict):
            entry = {}
        for arch in SMOKE_ARCHITECTURES:
            if arch not in entry:
                problems.append(f'{name} {arch}: missing run')
                continue
            reasons = smoke_run_problems(root, entry[arch], digests[name], head)
            if reasons:
                for reason in reasons:
                    problems.append(f'{name} {arch}: {reason}')
            else:
                accepted.setdefault(name, {})[arch] = entry[arch]
    if problems:
        raise PackagingError(f'{SMOKE_RECORD} does not confirm {tag}: ' + ' | '.join(problems))
    return accepted


def report_smoke(root):
    """Print the smoke readiness report; never fails."""
    root = Path(root).resolve()
    try:
        record = load_smoke_record(root)
        names = product_names(root)
        digests = {name: current_product_digest(root, name) for name in names}
        head = git_required(root, 'rev-parse', 'HEAD')
    except PackagingError as error:
        print(f'note: {error}')
        return 0
    products = record['products']
    for name in names:
        entry = products.get(name)
        if not isinstance(entry, dict):
            entry = {}
        for arch in SMOKE_ARCHITECTURES:
            if arch not in entry:
                print(f'{name} {arch}: missing (no run recorded)')
                continue
            run = entry[arch]
            try:
                validated = validate_smoke_run(run)
            except PackagingError as error:
                print(f'{name} {arch}: failing ({error})')
                continue
            failed = [check for check in SMOKE_CHECKS if validated['tests'][check] != 'pass']
            if failed:
                print(f'{name} {arch}: failing (lacks a pass for {", ".join(failed)})')
                continue
            if validated['functional_sha256'] != digests[name]:
                print(f'{name} {arch}: stale (functional_sha256 mismatch)')
                continue
            if subprocess.run(['git', 'merge-base', '--is-ancestor', validated['commit'], head],
                              cwd=root, capture_output=True).returncode != 0:
                print(f'{name} {arch}: failing (commit is not an ancestor of HEAD)')
                continue
            print(f'{name} {arch}: ready ({validated["commit"]})')
    for name in sorted(set(products) - set(names)):
        entry = products.get(name)
        if not isinstance(entry, dict):
            entry = {}
        for arch in SMOKE_ARCHITECTURES:
            if arch in entry:
                print(f'{name} {arch}: failing (unknown product)')
    return 0
def main(argv=None):
    parser = argparse.ArgumentParser(description='Validate and package Hull release archives.')
    parser.add_argument('--root', default=str(Path(__file__).resolve().parents[2]),
                        help='repository root directory')
    parser.add_argument('--check-version', action='store_true',
                        help='validate VERSION and product profile name')
    parser.add_argument('--check-tag', metavar='TAG',
                        help='validate that TAG equals v<VERSION> and CHANGELOG.md has a section for it')
    parser.add_argument('--check-smoke', metavar='TAG',
                        help='validate that release-smoke.json confirms the operator smoke checks for TAG')
    parser.add_argument('--report-smoke', action='store_true',
                        help='report whether release-smoke.json confirms v<VERSION>; never fails on a missing record')
    parser.add_argument('--extract-notes', metavar='VERSION',
                        help='print release notes for VERSION extracted from CHANGELOG.md')
    parser.add_argument('--record-smoke', nargs=3, metavar=('PRODUCT', 'ARCH', 'RUN_FILE'),
                        help='validate one operator run and rewrite release-smoke.json canonically')
    parser.add_argument('--output-dir', metavar='DIR',
                        help='build deterministic release archives and SHA256SUMS in DIR')
    parser.add_argument('--tag', metavar='TAG',
                        help='optional release tag to cross-check during --output-dir packaging')
    parser.add_argument('--source-repository', metavar='OWNER/REPO',
                        help='GitHub source repository for documentation links')
    parser.add_argument('--source-revision', metavar='COMMIT',
                        help='full source commit for documentation links in an exported checkout')
    parser.add_argument('--verify-archives', metavar='DIR',
                        help='verify both archives and SHA256SUMS in DIR, then start the extracted product offline')
    parser.add_argument('--functional-hash', action='store_true',
                        help='print the product name and functional payload digest')
    parser.add_argument('--product', metavar='NAME|all',
                        help='assemble and package selected product definitions')
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    try:
        if args.record_smoke:
            for flag, value in (('--check-version', args.check_version), ('--check-tag', args.check_tag),
                                ('--check-smoke', args.check_smoke), ('--report-smoke', args.report_smoke),
                                ('--extract-notes', args.extract_notes), ('--output-dir', args.output_dir),
                                ('--verify-archives', args.verify_archives), ('--product', args.product),
                                ('--functional-hash', args.functional_hash)):
                if value:
                    raise PackagingError(f'--record-smoke cannot be combined with {flag}')
            record_smoke(root, *args.record_smoke)
            return 0
        if args.product is not None:
            forbidden = []
            for flag, value in (('--check-version', args.check_version), ('--check-tag', args.check_tag),
                                ('--check-smoke', args.check_smoke), ('--report-smoke', args.report_smoke),
                                ('--extract-notes', args.extract_notes), ('--verify-archives', args.verify_archives)):
                if value is not None and value is not False:
                    forbidden.append(flag)
            if forbidden:
                raise PackagingError('--product cannot be combined with ' + ', '.join(forbidden))
            if not args.functional_hash and not args.output_dir:
                raise PackagingError('--product requires --output-dir or --functional-hash')
            if args.functional_hash:
                for name, digest in product_functional_hashes(root, args.product):
                    print(f'{name} {digest}')
                return 0
            results = package_products(root, args.product, args.output_dir, tag=args.tag,
                                       source_repository=args.source_repository,
                                       source_revision=args.source_revision)
            for result in results:
                print(f"Packaged {Path(result['tarball']).name} and {Path(result['zipfile']).name}")
            return 0
        if args.check_version:
            version = read_version(root)
            if has_product_definitions(root):
                assembler = load_assembler(root)
                assembler.check(root)
                print(f'{assembler.REFERENCE_PRODUCT} {version}')
            else:
                name = read_profile_name(root)
                print(f'{name} {version}')
            return 0
        if args.check_tag:
            check_tag(root, args.check_tag)
            print(f'{reference_product(root)} {args.check_tag}')
            return 0
        if args.check_smoke:
            accepted = check_smoke(root, args.check_smoke)
            for name in sorted(accepted):
                for arch in SMOKE_ARCHITECTURES:
                    print(f'{name} {arch}: confirmed at {accepted[name][arch]["commit"]}')
            return 0
        if args.report_smoke:
            return report_smoke(root)
        if args.extract_notes:
            sys.stdout.write(build_release_notes(root, args.extract_notes))
            return 0
        if args.functional_hash:
            if has_product_definitions(root):
                raise PackagingError('--functional-hash requires --product in a checkout with product definitions')
            name = read_profile_name(root)
            print(f'{name} {functional_digest(root, name)}')
            return 0
        if args.verify_archives:
            results = verify_archives(args.verify_archives)
            for result in results:
                print(f"Verified {result['stem']}.tar.gz and {result['stem']}.zip ({result['files']} files): "
                      'identical trees, manifest complete, --hull-version and --hull-help passed')
                print(f"Functional digest: {result['name']} {result['functional_sha256']}")
            return 0
        if args.output_dir:
            if has_product_definitions(root):
                raise PackagingError('--output-dir requires --product in a checkout with product definitions')
            result = package_release(root, args.output_dir, tag=args.tag, source_repository=args.source_repository,
                                     source_revision=args.source_revision)
            print(f"Packaged {result['tarball'].name} and {result['zipfile'].name}")
            return 0
        parser.print_help(sys.stderr)
        return 2
    except PackagingError as error:
        print(f'package_release: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
