"""Credential-free checks that the runtime image inputs are pinned (B05)."""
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
VERSION = re.compile(r'\d+\.\d+\.\d+(?:-[A-Za-z0-9]+)?')
SHA256 = re.compile(r'[0-9a-f]{64}')
DOWNLOAD_CA = '/tmp/acli-ca.pem'
SECRET_MOUNT = 'RUN --mount=type=secret,id=build-ca,required=false'


def args(recipe):
    return dict(re.findall(r'^ARG ([A-Z_0-9]+)=(\S+)$', recipe, re.MULTILINE))


def violations(recipe, tested_cli):
    """Return every pin, architecture or transport violation in a recipe."""
    found = []
    values = args(recipe)
    bases = [line.split()[1] for line in recipe.splitlines() if line.startswith('FROM ')]
    if len(bases) != 1 or not re.fullmatch(r'[a-z0-9./:-]+@sha256:[a-f0-9]{64}', bases[0]):
        found.append('base image is not pinned by digest')
    if '/latest/' in recipe or '@latest' in recipe:
        found.append('floating latest input')
    version = values.get('ACLI_VERSION', '')
    if not VERSION.fullmatch(version):
        found.append('ACLI_VERSION is not an exact version: ' + version)
    tested = re.match(r'(\d+\.\d+\.\d+(?:-[A-Za-z0-9]+)?)\b', tested_cli)
    if not tested or tested[1] != version:
        found.append(f'pinned ACLI {version or "(none)"} differs from policy tested.cli {tested_cli!r}')
    for arch in ('AMD64', 'ARM64'):
        digest = values.get('ACLI_SHA256_' + arch, '')
        if not SHA256.fullmatch(digest):
            found.append(f'missing or invalid SHA-256 for {arch}')
    if values.get('ACLI_SHA256_AMD64') == values.get('ACLI_SHA256_ARM64'):
        found.append('the two architectures share one checksum')
    if 'ARG TARGETARCH' not in recipe or 'case "$TARGETARCH"' not in recipe:
        found.append('image does not select by target architecture')
    for arch in ('amd64', 'arm64'):
        if f'{arch}) sha="$ACLI_SHA256_{arch.upper()}" ;;' not in recipe:
            found.append(f'architecture {arch} is not bound to its own checksum')
    if 'acli_${ACLI_VERSION}_linux_${TARGETARCH}.tar.gz' not in recipe:
        found.append('versioned architecture artifact is not used')
    if 'sha256sum --check --status' not in recipe:
        found.append('downloaded artifact is not verified')
    if re.search(r'curl[^\n]*\|\s*(?:ba)?sh', recipe):
        found.append('remote installer script is executed')
    # OpenSpec comes from the operator toolchain library, never from the image.
    for name in ('OPENSPEC_VERSION', '@fission-ai/openspec'):
        if name in recipe:
            found.append('OpenSpec is bundled in the image: ' + name)
    return found


def download_ca_violations(recipe):
    """The ACLI download trusts the optional build CA through a removed bundle."""
    text = recipe.replace('\\\n', ' ')
    steps = re.findall(r'(?m)^RUN\b.*$', text)
    holders = [step for step in steps if '/tmp/acli.tar.gz' in step]
    if len(holders) != 1:
        return [f'expected exactly one RUN step naming /tmp/acli.tar.gz, found {len(holders)}']
    step = holders[0]
    found = []
    if not step.startswith(SECRET_MOUNT):
        found.append('ACLI download step is not ' + SECRET_MOUNT)
    base = 'cat /etc/ssl/certs/ca-certificates.crt > ' + DOWNLOAD_CA
    append = f'if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> {DOWNLOAD_CA}; fi'
    base_at = step.find(base)
    append_at = step.find(append)
    if base_at < 0 or append_at < base_at:
        found.append('ACLI download step needs ' + base + ' followed by the guarded append of '
                     '/run/secrets/build-ca to ' + DOWNLOAD_CA)
    curls = [match.group(0) for match in re.finditer(r'\bcurl\b[^;]*', step)]
    download = [command for command in curls if '/tmp/acli.tar.gz' in command]
    curl = download[0] if download else None
    if curl is None:
        found.append('no curl command writes /tmp/acli.tar.gz')
    else:
        curl_at = step.find(curl)
        if '--cacert ' + DOWNLOAD_CA not in curl:
            found.append('curl command does not verify with --cacert ' + DOWNLOAD_CA)
        if base_at >= 0 and append_at >= base_at and curl_at < append_at:
            found.append('curl command runs before the temporary CA bundle is ready')
        if "--proto-redir '=https'" not in curl:
            found.append("curl command does not restrict redirects with --proto-redir '=https'")
        if re.search(r'(?:^|\s)(?:-k|--insecure)(?=\s|$)', curl):
            found.append('curl command disables certificate verification')
    curl_at = step.find(curl) if curl is not None else -1
    rm_at = step.find('rm -f ' + DOWNLOAD_CA)
    if rm_at < 0 or (curl_at >= 0 and rm_at < curl_at):
        found.append('ACLI download step does not remove ' + DOWNLOAD_CA + ' after curl')
    if sum(DOWNLOAD_CA in line for line in text.splitlines()) > 1:
        found.append(DOWNLOAD_CA + ' appears on more than one recipe line')
    for line in text.splitlines():
        if re.match(r'^(?:COPY|ADD)\s', line) and re.search(
                r'(?:\.(?:pem|crt|cer)\b|ca-certificates|build-ca)', line):
            found.append('CA material is copied or added into the image: ' + line.strip())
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
        self.assertEqual(args(self.recipe)['ACLI_VERSION'], self.tested_cli.split()[0])
        self.assertNotIn('npm install', self.recipe)
        self.assertNotIn('openspec', self.recipe.lower())

    def test_floating_and_drifted_inputs_are_rejected(self):
        version = args(self.recipe)['ACLI_VERSION']
        cases = {
            'floating URL': self.recipe.replace(
                'acli.atlassian.com/linux/$ACLI_VERSION', 'acli.atlassian.com/linux/latest'),
            'bundled openspec': self.recipe.replace(
                'WORKDIR /workspace',
                'RUN npm install --global "@fission-ai/openspec@2.3.0"\nWORKDIR /workspace'),
            'openspec version argument': 'ARG OPENSPEC_VERSION=2.3.0\n' + self.recipe,
            'version drift': self.recipe.replace(f'ARG ACLI_VERSION={version}',
                                                 'ARG ACLI_VERSION=9.9.9-stable'),
            'missing checksum': self.recipe.replace('ARG ACLI_SHA256_ARM64=', 'ARG UNUSED_ARM64='),
            'short checksum': self.recipe.replace('ARG ACLI_SHA256_AMD64=' + args(self.recipe)['ACLI_SHA256_AMD64'],
                                                  'ARG ACLI_SHA256_AMD64=abcd'),
            'shared checksum': self.recipe.replace('ARG ACLI_SHA256_ARM64=' + args(self.recipe)['ACLI_SHA256_ARM64'],
                                                   'ARG ACLI_SHA256_ARM64=' + args(self.recipe)['ACLI_SHA256_AMD64']),
            'architecture mismatch': self.recipe.replace('arm64) sha="$ACLI_SHA256_ARM64" ;;',
                                                        'arm64) sha="$ACLI_SHA256_AMD64" ;;'),
            'no checksum verification': self.recipe.replace('sha256sum --check --status', 'true'),
            'remote installer': re.sub(
                r'curl [^;]*--output /tmp/acli\.tar\.gz',
                'curl --fail --silent --show-error --location "$url" | sh',
                self.recipe, count=1),
            'tag-only base image': re.sub(r'@sha256:[a-f0-9]{64}', '', self.recipe, count=1),
        }
        for name, mutated in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(mutated, self.recipe)
                self.assertTrue(violations(mutated, self.tested_cli), name)


class DownloadCaTests(unittest.TestCase):
    def setUp(self):
        self.recipe = (ROOT / 'Containerfile').read_text()
        self.tested_cli = json.loads((ROOT / 'agent/policies/default.json').read_text())['tested']['cli']

    def test_acli_download_trusts_the_optional_build_ca(self):
        self.assertEqual(download_ca_violations(self.recipe), [])
        append_line = ('    if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> '
                       + DOWNLOAD_CA + '; fi; \\\n')
        cases = {
            'secret not mounted': self.recipe.replace(
                SECRET_MOUNT + ' \\\n    set -eu; \\\n', 'RUN set -eu; \\\n', 1),
            'secret required': self.recipe.replace(
                SECRET_MOUNT + ' \\\n    set -eu;',
                'RUN --mount=type=secret,id=build-ca,required=true \\\n    set -eu;', 1),
            'secret not appended': self.recipe.replace(append_line, '', 1),
            'unguarded append': self.recipe.replace(
                append_line, '    cat /run/secrets/build-ca >> ' + DOWNLOAD_CA + '; \\\n', 1),
            'curl without the bundle': self.recipe.replace(
                "--proto-redir '=https' --cacert " + DOWNLOAD_CA + ' "$url"',
                "--proto-redir '=https' \"$url\"", 1),
            'redirects to http': self.recipe.replace(
                "--location --proto-redir '=https' --cacert", '--location --cacert', 1),
            'insecure curl': self.recipe.replace(
                'curl --fail --silent --show-error --location',
                'curl --fail --silent --show-error --location --insecure', 1),
            'bundle kept': self.recipe.replace('    rm -f ' + DOWNLOAD_CA + '; \\\n', '', 1),
            'bundle copied': self.recipe.replace(
                'WORKDIR /workspace', 'COPY ca.pem /etc/ssl/certs/\nWORKDIR /workspace', 1),
        }
        for name, recipe in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(recipe, self.recipe)
                self.assertTrue(download_ca_violations(recipe), name)
                self.assertEqual(violations(recipe, self.tested_cli), [], name)


if __name__ == '__main__':
    unittest.main()
