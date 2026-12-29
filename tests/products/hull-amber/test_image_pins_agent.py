"""Credential-free checks that the runtime image inputs are pinned (B05)."""
import ast
import fnmatch
import json
from pathlib import Path
import re
import unittest
import hashlib
import os
import shlex
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLI_PACKAGE = '@anthropic-ai/claude-code'
VERSION = re.compile(r'\d+\.\d+\.\d+')
# OpenSpec comes from the operator toolchain library, never from the image.
OPENSPEC = ('@fission-ai/openspec', 'OPENSPEC_VERSION')
NODE_CA = 'NODE_EXTRA_CA_CERTS'
NODE_CA_EXPORT = 'if [ -s /run/secrets/build-ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/build-ca; fi'


def pins(recipe):
    """Return (base reference, {ARG name: default}, installed package specifiers)."""
    lines = recipe.replace('\\\n', ' ').splitlines()
    bases = [line.split()[1] for line in lines if line.startswith('FROM ')]
    if len(bases) != 1:
        raise ValueError('expected exactly one FROM line')
    args = dict(re.findall(r'^ARG ([A-Z_]+)=(\S+)$', recipe, re.MULTILINE))
    installs = []
    for line in lines:
        if 'npm install' in line or 'npm i ' in line:
            for command in line.split('&&'):
                if 'npm install' not in command and 'npm i ' not in command:
                    continue
                for token in command.split():
                    token = token.strip('"\'')
                    if token.startswith('@') or (not token.startswith('-') and '/' not in token
                                                 and token not in ('npm', 'install', 'i')):
                        for name, value in args.items():
                            token = token.replace('${' + name + '}', value).replace('$' + name, value)
                        installs.append(token)
    return bases[0], args, installs


def violations(recipe, tested_cli):
    found = []
    base, args, installs = pins(recipe)
    if not re.fullmatch(r'[a-z0-9./:-]+@sha256:[a-f0-9]{64}', base):
        found.append('base image is not pinned by digest: ' + base)
    seen = {}
    for spec in installs:
        name, _, version = spec.rpartition('@')
        if not name:
            found.append('unpinned package: ' + spec)
            continue
        if not VERSION.fullmatch(version):
            found.append('package is not pinned to an exact version: ' + spec)
        seen[name] = version
    if CLI_PACKAGE not in seen:
        found.append('required package is not installed with a pinned version: ' + CLI_PACKAGE)
    for name in OPENSPEC:
        if name in recipe:
            found.append('OpenSpec in the image: ' + name)
    tested = re.match(r'(\d+\.\d+\.\d+)\b', tested_cli)
    cli = seen.get(CLI_PACKAGE, '')
    if not tested or tested[1] != cli:
        found.append(f'pinned CLI {cli or "(none)"} differs from policy tested.cli {tested_cli!r}')
    return found


def node_ca_violations(recipe):
    """The optional build CA reaches the Claude Code install only through the guarded export."""
    text = recipe.replace('\\\n', ' ')
    found = []
    count = text.count(NODE_CA)
    if count != 1:
        found.append(f'{NODE_CA} appears {count} times, expected exactly 1')
    steps = re.findall(r'(?m)^RUN\b.*$', text)
    holders = [step for step in steps if NODE_CA_EXPORT in step]
    if not holders:
        found.append('guarded export is missing: ' + NODE_CA_EXPORT)
    elif len(holders) > 1:
        found.append('guarded export appears in more than one RUN step: ' + NODE_CA_EXPORT)
    else:
        step = holders[0]
        if not step.startswith('RUN --mount=type=secret,id=build-ca,required=false'):
            found.append('guarded export is not in a RUN step that mounts the optional build-ca secret')
        export_at = step.index(NODE_CA_EXPORT)
        install = re.search(r'npm install[^&]*@anthropic-ai/claude-code@', step)
        if not install or install.start() < export_at:
            found.append('Claude Code npm install does not follow the guarded export in that RUN step')
    return found


SOURCES = '/etc/apt/sources.list.d/debian.sources'
BOOTSTRAP_CA = '/tmp/apt-bootstrap-ca.pem'
INSECURE_APT = re.compile(r'Verify-(?:Peer|Host)\s*[= ]\s*"?(?:false|no|0)\b'
                          r'|AllowInsecureRepositories|--allow-insecure|--allow-unauthenticated'
                          r'|trusted=yes|\[trusted', re.IGNORECASE)


def transport_violations(recipe):
    """Return package-source transport violations (Debian over verified HTTPS only)."""
    text = recipe.replace('\\\n', ' ')
    found = []
    if re.search(r'http://deb\.debian\.org', text):
        found.append('plain-HTTP Debian source: http://deb.debian.org')
    for match in INSECURE_APT.finditer(text):
        found.append('apt TLS or signature verification disabled: ' + match[0])
    rewrite = re.search(r"sed -i '?s\|\^URIs: http://\|URIs: https://\|'? " + re.escape(SOURCES), text)
    update = re.search(r'apt-get\b[^&]*\bupdate\b', text)
    if not rewrite:
        found.append('Debian sources are not rewritten to HTTPS')
    elif update and update.start() < rewrite.start():
        found.append('Debian sources are rewritten to HTTPS only after apt-get update')
    # Bootstrap trust comes only from the pinned base's Node roots and is removed in the same step.
    bootstrap = re.search(r'rootCertificates[^&]*>\s*' + re.escape(BOOTSTRAP_CA), text)
    if not bootstrap or (rewrite and bootstrap.start() > rewrite.start()):
        found.append('bootstrap CA bundle is not exported from the base Node roots before the rewrite')
    for command in re.findall(r'apt-get\b[^&]*', text):
        if re.search(r'\b(update|install)\b', command) and 'Acquire::https::CAInfo=' + BOOTSTRAP_CA not in command:
            found.append('apt-get fetch without the bootstrap CA: ' + command.split(' -y')[0].strip())
    # The optional host CA arrives only as a build secret, never as a copied file.
    if not re.search(r'RUN --mount=type=secret,id=build-ca,required=false\b', text):
        found.append('optional build-ca secret mount is missing')
    for match in re.finditer(r'(?im)^(?:COPY|ADD)\b[^\n]*(?:\.pem|\.crt|ca-?bundle|certs?\b)', text):
        found.append('CA material copied into the image: ' + match[0])
    if 'build-ca' in text and not re.search(r'cat /run/secrets/build-ca >> ' + re.escape(BOOTSTRAP_CA), text):
        found.append('build-ca secret is not appended to the bootstrap CA bundle')
    steps = [line for line in text.splitlines() if BOOTSTRAP_CA in line]
    if not steps or len(steps) != 1 or 'rm -f ' + BOOTSTRAP_CA not in steps[0]:
        found.append('bootstrap CA bundle is not removed in the step that creates it')
    return found


def workdir_violations(recipe):
    """WORKDIR must name a directory created by an earlier build step, never by the engine at start."""
    text = recipe.replace('\\\n', ' ')
    found = []
    for match in re.finditer(r'(?m)^WORKDIR\s+(\S+)\s*$', text):
        path = match[1]
        before = text[:match.start()]
        created = any(re.search(r'\bmkdir\s+(?:-\S+\s+)*(?:\S+\s+)*' + re.escape(path) + r'(?=\s|$)', step)
                      for step in re.findall(r'(?m)^RUN\b.*$', before))
        if not created:
            found.append('WORKDIR is not created by a build step: ' + path)
    return found


DEBIAN_PROFILE = r'''# /etc/profile: system-wide .profile file for the Bourne shell (sh(1))
# and Bourne compatible shells (bash(1), ksh(1), ash(1), ...).

if [ "$(id -u)" -eq 0 ]; then
  PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
else
  PATH="/usr/local/bin:/usr/bin:/bin:/usr/local/games:/usr/games"
fi
export PATH

if [ "${PS1-}" ]; then
  if [ "${BASH-}" ] && [ "$BASH" != "/bin/sh" ]; then
    # The file bash.bashrc already sets the default PS1.
    # PS1='\h:\w\$ '
    if [ -f /etc/bash.bashrc ]; then
      . /etc/bash.bashrc
    fi
  else
    if [ "$(id -u)" -eq 0 ]; then
      PS1='# '
    else
      PS1='$ '
    fi
  fi
fi

if [ -d /etc/profile.d ]; then
  for i in /etc/profile.d/*.sh; do
    if [ -r $i ]; then
      . $i
    fi
  done
  unset i
fi
'''
SED_IF = r'''s|^if \[ "$(id -u)" -eq 0 ]; then$|# Keep an inherited PATH whose entries are all absolute.\ncase ":${PATH-}:" in *:[!/]*)\n&|'''
SED_EXPORT = r'''s|^export PATH$|;; esac\n&|'''
SED_EXPRESSIONS = (SED_IF, SED_EXPORT)
PATH_PROBE_ABSOLUTE = '''[ "$(env PATH=/hull-path-probe:/usr/bin:/bin "$login_shell" -lc 'printf %s "$PATH"')" = /hull-path-probe:/usr/bin:/bin ]'''
PATH_PROBE_RELATIVE = '''[ "$(env PATH=/usr/bin:/bin:. "$login_shell" -lc 'printf %s "$PATH"')" = /usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin ]'''
SED_EDIT = re.compile(r"sed -i\s+((?:-e\s+'[^']*'\s*)+)/etc/profile")
LOGIN_PATH_LOOP = re.compile(r'for login_shell in ([^;\n]+); do(.*?)\bdone\b', re.DOTALL)


def sed_expressions(recipe):
    """Return the -e expressions of the recipe's /etc/profile sed edit."""
    match = SED_EDIT.search(recipe.replace('\\\n', ' '))
    return None if match is None else re.findall(r"-e\s+'([^']*)'", match.group(1))


def login_path_violations(recipe):
    """Return violations of the login-shell PATH rule and its build-time check."""
    text = recipe.replace('\\\n', ' ')
    found = []
    steps = list(re.finditer(r'(?m)^RUN\b.*$', text))
    package = next((step for step in steps if 'apt-get' in step.group() and 'install' in step.group()), None)

    def in_package(match):
        return package is not None and package.start() <= match.start() < package.end()

    edits = list(SED_EDIT.finditer(text))
    edit_position = None
    if not edits:
        found.append('no sed -i edit of /etc/profile')
    else:
        inside = [match for match in edits if in_package(match)]
        edit = (inside or edits)[0]
        edit_position = edit.start()
        if not inside:
            found.append('the /etc/profile edit is outside the package step')
        expressions = re.findall(r"-e\s+'([^']*)'", edit.group(1))
        if expressions != list(SED_EXPRESSIONS):
            found.append('the /etc/profile sed edit differs from the expected expressions')

    loops = list(LOGIN_PATH_LOOP.finditer(text))
    if not loops:
        found.append('no login-shell check loop')
    else:
        inside = [match for match in loops if in_package(match)]
        loop = (inside or loops)[0]
        if not inside:
            found.append('the login-shell check is outside the package step')
        if edit_position is not None and loop.start() < edit_position:
            found.append('the login-shell check runs before the /etc/profile edit')
        names = loop.group(1).split()
        if '/bin/sh' not in names or '/bin/bash' not in names:
            found.append('the login-shell check loop does not cover both /bin/sh and /bin/bash')
        if PATH_PROBE_ABSOLUTE not in loop.group(2):
            found.append('the login-shell check lacks the absolute PATH probe')
        if PATH_PROBE_RELATIVE not in loop.group(2):
            found.append('the login-shell check lacks the relative PATH probe')
        if 'exit 1' not in loop.group(2):
            found.append('the login-shell check lacks the failing exit 1')
    return found


class ImagePinTests(unittest.TestCase):
    def setUp(self):
        self.recipe = (ROOT / 'Containerfile').read_text()
        self.tested_cli = json.loads((ROOT / 'agent/policies/default.json').read_text())['tested']['cli']

    def test_shipped_recipe_is_pinned_and_matches_policy(self):
        self.assertEqual(violations(self.recipe, self.tested_cli), [])
        _, args, _ = pins(self.recipe)
        self.assertEqual(args['CLAUDE_CODE_VERSION'], self.tested_cli.split()[0])
        self.assertNotIn('@fission-ai/openspec', self.recipe)
        self.assertNotIn('OPENSPEC_VERSION', self.recipe)
        self.assertRegex(self.recipe, r'(?m)^\s+DISABLE_AUTOUPDATER=1$')

    def test_mutated_recipes_are_rejected(self):
        _, args, _ = pins(self.recipe)
        cli_version = args['CLAUDE_CODE_VERSION']
        series, _, patch = cli_version.rpartition('.')
        diverging_version = f'{series}.{int(patch) + 1}'
        version_arg = f'ARG CLAUDE_CODE_VERSION={cli_version}'
        digest = re.search(r'@sha256:[a-f0-9]{64}', self.recipe)
        anchor = "    && echo 'unset historylog' >> /etc/nanorc \\\n"
        def install(specifier):
            return self.recipe.replace(anchor, '    && npm install --global --omit=dev --ignore-scripts '
                                       + specifier + ' \\\n' + anchor, 1)
        cases = {
            'tag-only base': self.recipe.replace(digest[0], '') if digest else self.recipe,
            'unversioned package': self.recipe.replace('"@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}"',
                                                       '@anthropic-ai/claude-code'),
            'version range': self.recipe.replace(version_arg, f'ARG CLAUDE_CODE_VERSION=^{cli_version}'),
            'diverging cli': self.recipe.replace(version_arg, f'ARG CLAUDE_CODE_VERSION={diverging_version}'),
            'pinned openspec': install('"@fission-ai/openspec@2.3.0"'),
            'openspec version argument': self.recipe.replace('\nENV ', '\nARG OPENSPEC_VERSION=2.3.0\n\nENV ', 1),
        }
        for name, recipe in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(recipe, self.recipe)
                self.assertTrue(violations(recipe, self.tested_cli))
        message = violations(cases['diverging cli'], self.tested_cli)
        self.assertTrue(any(diverging_version in item and cli_version in item for item in message), message)
        self.assertTrue(any('OpenSpec' in item for item in violations(cases['pinned openspec'], self.tested_cli)))
        self.assertTrue(any('OpenSpec' in item for item in
                            violations(cases['openspec version argument'], self.tested_cli)))


    def test_cli_install_trusts_the_optional_build_ca(self):
        self.assertEqual(node_ca_violations(self.recipe), [])
        export_line = '    ' + NODE_CA_EXPORT + ' \\\n'
        install_line = '    && npm install --global --omit=dev "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" \\\n'
        removed = self.recipe.replace(export_line, '', 1)
        swapped = self.recipe.replace(export_line + install_line,
                                       install_line + '    && ' + NODE_CA_EXPORT + ' \\\n', 1)
        unguarded = self.recipe.replace(
            NODE_CA_EXPORT, 'export NODE_EXTRA_CA_CERTS=/run/secrets/build-ca', 1)
        persisted = self.recipe.replace(
            'ENV DEBIAN_FRONTEND=noninteractive \\\n',
            'ENV DEBIAN_FRONTEND=noninteractive NODE_EXTRA_CA_CERTS=/run/secrets/build-ca \\\n', 1)
        separate = removed.replace(
            'WORKDIR /workspace\n', 'RUN ' + NODE_CA_EXPORT + '\nWORKDIR /workspace\n', 1)
        cases = {
            'export removed': removed,
            'export after the cli install': swapped,
            'unguarded export': unguarded,
            'persisted in the image': persisted,
            'separate step': separate,
        }
        for name, recipe in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(recipe, self.recipe)
                self.assertTrue(node_ca_violations(recipe), name)
                self.assertEqual(violations(recipe, self.tested_cli), [], name)


TOOLCHAIN_CA = '/tmp/apk-bootstrap-ca.pem'


def toolchain_violations(recipe):
    """The guard toolchain keeps exact pins and takes the host CA only as an optional build secret."""
    text = recipe.replace('\\\n', ' ')
    found = []
    if not re.search(r'(?m)^FROM docker\.io/library/alpine@sha256:[a-f0-9]{64}$', recipe):
        found.append('toolchain base is not pinned by digest')
    for package in re.findall(r'apk add --no-cache ([^&\n]+)', text):
        for spec in package.split():
            if not re.fullmatch(r'[a-z0-9-]+=[0-9][A-Za-z0-9._-]*', spec):
                found.append('toolchain package is not pinned: ' + spec)
    if not re.search(r'RUN --mount=type=secret,id=build-ca,required=false\b', text):
        found.append('optional build-ca secret mount is missing')
    if not re.search(r'SSL_CERT_FILE=' + re.escape(TOOLCHAIN_CA) + r' apk add\b', text):
        found.append('apk does not verify against the bootstrap bundle')
    if 'rm -f ' + TOOLCHAIN_CA not in text or len([l for l in text.splitlines() if TOOLCHAIN_CA in l]) != 1:
        found.append('toolchain bootstrap bundle is not removed in the step that creates it')
    if INSECURE_APT.search(text) or re.search(r'--allow-untrusted|--no-check-certificate|http://', text):
        found.append('toolchain fetch verification weakened')
    if re.search(r'(?im)^(?:COPY|ADD)\b', recipe):
        found.append('toolchain recipe copies host files')
    return found


def copied_sources(recipe):
    """Return local source paths copied by COPY instructions (excluding --from stages)."""
    sources = []
    for raw in recipe.replace('\\\n', ' ').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        tokens = line.split()
        if tokens[0].upper() != 'COPY':
            continue
        flags = [tok for tok in tokens[1:] if tok.startswith('--')]
        if any(flag.startswith('--from=') for flag in flags):
            continue
        operands = [tok for tok in tokens[1:] if not tok.startswith('--')]
        if len(operands) >= 2:
            sources.extend(op.removeprefix('./').removeprefix('/') for op in operands[:-1])
    return sources


def _ignore_rule_matches(pattern, path):
    if pattern == '**':
        return True
    if pattern.endswith('/**'):
        prefix = pattern[:-3]
        return path.startswith(prefix + '/')
    return fnmatch.fnmatchcase(path, pattern)


def _ignore_path_admitted(rules, path):
    admitted = True
    for negated, pattern in rules:
        if _ignore_rule_matches(pattern, path):
            admitted = negated
    return admitted


def containerignore_admits(ignore_text, relative_path):
    """Evaluate a .containerignore allowlist for relative_path and its parent directories."""
    rules = []
    for raw in ignore_text.splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        negated = line.startswith('!')
        pattern = (line[1:] if negated else line).removeprefix('./').removeprefix('/')
        rules.append((negated, pattern))
    parts = relative_path.strip('/').split('/')
    for depth in range(1, len(parts) + 1):
        candidate = '/'.join(parts[:depth])
        if not _ignore_path_admitted(rules, candidate):
            return False
    return True


def build_context_violations(context_dir, recipe_text=None, ignore_text=None):
    """Verify Containerfile COPY inputs exist and are admitted by the sibling .containerignore."""
    recipe_text = (context_dir / 'Containerfile').read_text() if recipe_text is None else recipe_text
    ignore_text = (context_dir / '.containerignore').read_text() if ignore_text is None else ignore_text
    found = []
    for meta in ('Containerfile', '.containerignore'):
        if not containerignore_admits(ignore_text, meta):
            found.append(f'build context excludes {meta}')
    for source in copied_sources(recipe_text):
        if not (context_dir / source).is_file():
            found.append(f'missing COPY source: {source}')
        elif not containerignore_admits(ignore_text, source):
            found.append(f'COPY source excluded by .containerignore: {source}')
    return found


def copied_python_import_violations(context_dir, recipe_text, module_dir):
    """Verify every local Python module imported by copied .py files is also copied into the image."""
    py_sources = [source for source in copied_sources(recipe_text) if source.endswith('.py')]
    copied_modules = {Path(source).stem for source in py_sources}
    local_modules = {path.stem for path in module_dir.glob('*.py')}
    found = []
    for source in py_sources:
        path = context_dir / source
        if not path.is_file():
            continue
        tree = ast.parse(path.read_text(), filename=str(path))
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name.split('.')[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module.split('.')[0])
        for missing in sorted((imports & local_modules) - copied_modules):
            found.append(f'{source} imports uncopied local module {missing}')
    return found


if __name__ == '__main__':
    unittest.main()
