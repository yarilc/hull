"""Credential-free checks that the checkout image inputs are pinned (B05)."""
import ast
import fnmatch
import hashlib
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import REAL_PROFILE as PROFILE, REAL_ROOT as ROOT  # noqa: E402

# A profile whose image is a plain shell has no agent CLI installed.
AGENT_CLIS = ('@anthropic-ai/claude-code', '@openai/codex', 'opencode-ai', '@mariozechner/pi-coding-agent')
# OpenSpec comes from the operator toolchain library, never from the image.
OPENSPEC = ('@fission-ai/openspec', 'OPENSPEC_VERSION')


def pins(recipe):
    """Return (base reference, {ARG name: default}, installed npm package specifiers)."""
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


def violations(recipe):
    found = []
    base, _, installs = pins(recipe)
    if not re.fullmatch(r'[a-z0-9./:-]+@sha256:[a-f0-9]{64}', base):
        found.append('base image is not pinned by digest: ' + base)
    for spec in installs:
        found.append('npm package installed in the reference image: ' + spec)
    for name in OPENSPEC:
        if name in recipe:
            found.append('OpenSpec in the reference image: ' + name)
    for package in AGENT_CLIS:
        if package in recipe:
            found.append('agent CLI installed in the reference image: ' + package)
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
    # Each package-fetch step verifies against a temporary bundle built from the
    # image roots (the base step from the Node roots) plus the optional secret.
    for step in (line for line in text.splitlines() if re.match(r'^\s*RUN\b', line)):
        for command in re.findall(r'apt-get\b[^&]*', step):
            if not re.search(r'\b(update|install)\b', command):
                continue
            match = re.search(r'Acquire::https::CAInfo=(\S+)', command)
            if match is None:
                found.append('apt-get fetch without a CA bundle: ' + command.split(' -y')[0].strip())
                continue
            bundle = match.group(1)
            if bundle == BOOTSTRAP_CA:
                built = re.search(r'rootCertificates[^&]*>\s*' + re.escape(bundle), step)
            else:
                built = re.search(r'cat /etc/ssl/certs/ca-certificates\.crt > ' + re.escape(bundle), step)
            if not built:
                found.append('apt-get fetch uses a CA bundle not built from image roots: ' + bundle)
            if not re.search(r'\brm\s+(?:-\S+\s+)*' + re.escape(bundle) + r'(?:\s|$)', step):
                found.append('apt CA bundle is not removed in its step: ' + bundle)
            guarded = ('if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> '
                       + bundle + '; fi')
            if '/run/secrets/build-ca' in step and guarded not in step:
                found.append('optional build-ca secret is not appended guardedly to ' + bundle)
    # The optional host CA arrives only as a build secret, never as a copied file.
    if not re.search(r'RUN --mount=type=secret,id=build-ca,required=false\b', text):
        found.append('optional build-ca secret mount is missing')
    if re.search(r'--mount=type=secret,id=build-ca(?!,required=false)', text):
        found.append('build-ca secret mount must be optional')
    for match in re.finditer(r'(?im)^(?:COPY|ADD)\b[^\n]*(?:\.pem|\.crt|ca-?bundle|certs?\b)', text):
        found.append('CA material copied into the image: ' + match[0])
    guarded_append = [match for match in re.finditer(
        r'if \[ -s /run/secrets/build-ca \]; then cat /run/secrets/build-ca >> \S+; fi', text)]
    for match in re.finditer(r'cat /run/secrets/build-ca >>', text):
        if not any(item.start() <= match.start() < item.end() for item in guarded_append):
            found.append('unguarded build-ca append: ' + match.group(0))
    guarded_export = [match for match in re.finditer(
        r'if \[ -s /run/secrets/build-ca \]; then export NODE_EXTRA_CA_CERTS=/run/secrets/build-ca; fi', text)]
    for match in re.finditer(r'export NODE_EXTRA_CA_CERTS=/run/secrets/build-ca', text):
        if not any(item.start() <= match.start() < item.end() for item in guarded_export):
            found.append('unguarded NODE_EXTRA_CA_CERTS export')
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


CONTAINERS_CONF_PATH = '/etc/containers/containers.conf'
CONTAINERS_CONF_WRITE = re.compile(
    r"printf\s+'\[containers\]\\nhttp_proxy\s*=\s*false\\n'\s*>\s*" + re.escape(CONTAINERS_CONF_PATH)
)
CONTAINERS_CONF_CHMOD = re.compile(
    r'\bchmod\s+(\S+)\s+' + re.escape(CONTAINERS_CONF_PATH) + r'(?:\s|$)'
)
CONTAINERS_CONF_CHECK = re.compile(
    r'\{\s*\[\s*"\$\(stat -c %a ' + re.escape(CONTAINERS_CONF_PATH) + r'\)"\s*=\s*644\s*\](?:[^}]|\{[^}]*\})*\}',
    re.DOTALL,
)


def client_http_proxy_violations(recipe):
    """Return violations of the Podman client http_proxy = false rule and its build-time check."""
    text = recipe.replace('\\\n', ' ')
    found = []
    steps = list(re.finditer(r'(?m)^RUN\b.*$', text))
    package = next((step for step in steps if 'apt-get' in step.group() and 'install' in step.group()), None)

    def in_package(match):
        return package is not None and package.start() <= match.start() < package.end()

    writes = list(CONTAINERS_CONF_WRITE.finditer(text))
    write_position = None
    if not writes:
        if CONTAINERS_CONF_PATH not in text:
            found.append('no /etc/containers/containers.conf write')
        else:
            found.append('missing [containers] http_proxy = false in /etc/containers/containers.conf')
    else:
        inside = [match for match in writes if in_package(match)]
        write = (inside or writes)[0]
        write_position = write.start()
        if not inside:
            found.append('the /etc/containers/containers.conf write is outside the package step')

    chmods = list(CONTAINERS_CONF_CHMOD.finditer(text))
    if not chmods:
        found.append('no chmod on /etc/containers/containers.conf')
    else:
        inside = [match for match in chmods if in_package(match)]
        chmod = (inside or chmods)[0]
        if not inside:
            found.append('the /etc/containers/containers.conf chmod is outside the package step')
        if chmod.group(1) not in ('644', '0644'):
            found.append('/etc/containers/containers.conf mode is not 0644: ' + chmod.group(1))
        if write_position is not None and chmod.start() < write_position:
            found.append('the /etc/containers/containers.conf chmod runs before writing the file')

    checks = list(CONTAINERS_CONF_CHECK.finditer(text))
    if not checks:
        found.append('no podman client http_proxy build-time check')
    else:
        inside = [match for match in checks if in_package(match)]
        check = (inside or checks)[0]
        body = check.group(0)
        if not inside:
            found.append('the podman client http_proxy check is outside the package step')
        if write_position is not None and check.start() < write_position:
            found.append('the podman client http_proxy check runs before writing the file')
        if 'env -u CONTAINER_HOST -u DOCKER_HOST -u CONTAINERS_CONF HOME=/tmp podman run --help' not in body:
            found.append('the podman client http_proxy check lacks the isolated podman run --help probe')
        if '--http-proxy' not in body:
            found.append('the podman client http_proxy check lacks --http-proxy')
        if r'\(default true\)' not in body:
            found.append('the podman client http_proxy check lacks the (default true) guard')
        if 'exit 1' not in body:
            found.append('the podman client http_proxy check lacks the failing exit 1')
    return found


def fragment_violations(recipe):
    """Return violation messages for a product Containerfile.agent fragment."""
    found = []
    if '\r' in recipe:
        found.append('carriage return in fragment')
    for number, line in enumerate(recipe.splitlines(), 1):
        stripped = line.strip()
        if re.match(r'^#\s*(?:syntax|escape|check)\s*=', stripped, re.I):
            found.append(f'parser directive at line {number}: {line}')
        tokens = stripped.split()
        if tokens and tokens[0].upper() == 'FROM':
            found.append(f'FROM at line {number}: {line}')
    return found


class ImagePinTests(unittest.TestCase):
    def setUp(self):
        self.recipe = (ROOT / 'Containerfile').read_text()

    @unittest.skipUnless(PROFILE.command in ('bash', 'sh'), 'the reference shell image starts Bash')
    def test_shipped_recipe_is_pinned_and_starts_bash(self):
        self.assertEqual(violations(self.recipe), [])
        _, args, installs = pins(self.recipe)
        self.assertEqual(installs, [])
        self.assertNotIn('OPENSPEC_VERSION', args)
        self.assertNotIn('npm install', self.recipe)
        self.assertIn('ENTRYPOINT ["bash"]', self.recipe)
        self.assertRegex(self.recipe, r'(?m)^\s+HOME=/hull-home$')

    @unittest.skipUnless(PROFILE.command in ('bash', 'sh'), 'the reference shell image has no agent CLI')
    def test_mutated_recipes_are_rejected(self):
        digest = re.search(r'@sha256:[a-f0-9]{64}', self.recipe)
        anchor = "    && echo 'unset historylog' >> /etc/nanorc \\\n"
        def install(specifier):
            return self.recipe.replace(anchor, '    && npm install --global --ignore-scripts ' + specifier
                                       + ' \\\n' + anchor, 1)
        cases = {
            'tag-only base': self.recipe.replace(digest[0], '') if digest else self.recipe,
            'npm package': install('left-pad@1.3.0'),
            'pinned openspec': install('"@fission-ai/openspec@2.3.0"'),
            'openspec version argument': self.recipe.replace('\nENV ', '\nARG OPENSPEC_VERSION=2.3.0\n\nENV ', 1),
            'agent cli': install('@anthropic-ai/claude-code@2.1.316'),
        }
        for name, recipe in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(recipe, self.recipe)
                self.assertTrue(violations(recipe))
        message = violations(cases['agent cli'])
        self.assertTrue(any('agent CLI' in item for item in message), message)
        message = violations(cases['pinned openspec'])
        self.assertTrue(any('OpenSpec' in item for item in message), message)
        self.assertTrue(any('npm package' in item for item in violations(cases['npm package'])))

    def test_shipped_recipe_keeps_login_shell_path(self):
        self.assertEqual(login_path_violations(self.recipe), [])

    def test_login_path_recipes_are_rejected(self):
        recipe = self.recipe
        self.assertIsNotNone(SED_EDIT.search(recipe.replace('\\\n', ' ')),
                             'the shipped recipe lacks the /etc/profile sed edit')
        edit_start = recipe.index("    && sed -i -e '")
        edit_end = recipe.index('/etc/profile \\\n', edit_start) + len('/etc/profile \\\n')
        edit_block = recipe[edit_start:edit_end]
        loop_start = recipe.index('    && for login_shell in ')
        loop_end = recipe.index('    done \\\n', loop_start) + len('    done \\\n')
        loop_block = recipe[loop_start:loop_end]
        relative_line = next(line for line in loop_block.splitlines(keepends=True)
                             if 'PATH=/usr/bin:/bin:.' in line)
        cases = {
            'edit removed': (
                recipe.replace(edit_block, ''),
                'no sed -i edit of /etc/profile',
            ),
            'guard replaced by emptiness': (
                recipe.replace('case ":${PATH-}:" in *:[!/]*)', 'if [ -z "${PATH:-}" ]; then', 1),
                'sed edit differs from the expected expressions',
            ),
            'anchor changed': (
                recipe.replace('s|^export PATH$|', 's|^export PATH |', 1),
                'sed edit differs from the expected expressions',
            ),
            'check removed': (
                recipe.replace(loop_block, ''),
                'no login-shell check loop',
            ),
            '/bin/bash dropped': (
                recipe.replace(loop_block, loop_block.replace('/bin/sh /bin/bash', '/bin/sh'), 1),
                'does not cover both /bin/sh and /bin/bash',
            ),
            'relative probe dropped': (
                recipe.replace(loop_block, loop_block.replace(relative_line, ''), 1),
                'lacks the relative PATH probe',
            ),
            'exit 1 replaced by true': (
                recipe.replace(loop_block, loop_block.replace('exit 1;', 'true;'), 1),
                'lacks the failing exit 1',
            ),
        }
        for name, (mutated, message) in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(mutated, recipe)
                violations = login_path_violations(mutated)
                self.assertTrue(any(message in item for item in violations), (message, violations))

    def test_shipped_recipe_disables_podman_client_http_proxy(self):
        self.assertEqual(client_http_proxy_violations(self.recipe), [])

    def test_client_http_proxy_recipes_are_rejected(self):
        recipe = self.recipe
        write_line = "    && printf '[containers]\\nhttp_proxy = false\\n' > /etc/containers/containers.conf \\\n"
        chmod_line = '    && chmod 0644 /etc/containers/containers.conf \\\n'
        check_start = recipe.index('    && { \\\n        [ "$(stat -c %a /etc/containers/containers.conf)" = 644 ]')
        check_end = recipe.index('    } \\\n', check_start) + len('    } \\\n')
        check_block = recipe[check_start:check_end]
        default_true_line = next(line for line in check_block.splitlines(keepends=True) if r'\(default true\)' in line)
        cases = {
            'config write removed': (
                recipe.replace(write_line, ''),
                'missing [containers] http_proxy = false',
            ),
            'http_proxy set to true': (
                recipe.replace('http_proxy = false', 'http_proxy = true', 1),
                'missing [containers] http_proxy = false',
            ),
            'chmod removed': (
                recipe.replace(chmod_line, ''),
                'no chmod on /etc/containers/containers.conf',
            ),
            'chmod non-0644': (
                recipe.replace('chmod 0644 /etc/containers/containers.conf',
                               'chmod 0600 /etc/containers/containers.conf', 1),
                'mode is not 0644',
            ),
            'build check removed': (
                recipe.replace(check_block, ''),
                'no podman client http_proxy build-time check',
            ),
            'default true guard dropped': (
                recipe.replace(check_block, check_block.replace(default_true_line, ''), 1),
                'lacks the (default true) guard',
            ),
            'exit 1 replaced by true': (
                recipe.replace(check_block, check_block.replace('exit 1;', 'true;'), 1),
                'lacks the failing exit 1',
            ),
        }
        for name, (mutated, message) in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(mutated, recipe)
                found = client_http_proxy_violations(mutated)
                self.assertTrue(any(message in item for item in found), (message, found))

    def test_debian_profile_is_bookworm_profile(self):
        self.assertEqual(hashlib.sha256(DEBIAN_PROFILE.encode()).hexdigest(),
                         '75656c9c0f960573c7530d29286d273f6cef68d9b17cfeb0d74c712860d56b74')

    def test_login_path_edit_behaves_under_sh_and_bash(self):
        sed = shutil.which('sed')
        if sed is None or 'GNU sed' not in subprocess.run(
                [sed, '--version'], capture_output=True, text=True).stdout:
            self.skipTest('GNU sed is required')
        for shell in ('/bin/sh', '/bin/bash'):
            if not os.access(shell, os.X_OK):
                self.skipTest(shell + ' is required')
        expressions = sed_expressions(self.recipe)
        if not expressions:
            self.fail('the shipped recipe lacks the /etc/profile sed edit')
        root_default = '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'
        nonroot_default = '/usr/local/bin:/usr/bin:/bin:/usr/local/games:/usr/games'
        test_default = root_default if os.geteuid() == 0 else nonroot_default
        absolute = '/probe/bin:/usr/local/bin:/usr/bin:/bin'
        relative_paths = ('/usr/bin:/bin:.', '/usr/bin::/bin', '/usr/bin:/bin:', 'rel/bin:/usr/bin:/bin')
        parent = os.environ.get('HULL_TEST_TMPDIR')
        with tempfile.TemporaryDirectory(prefix='login-profile-', dir=parent) as temporary:
            root = Path(temporary).resolve()
            profile_d = root / 'profile.d'
            profile_d.mkdir()
            (profile_d / 'marker.sh').write_text('MARKER_RAN=ran\n')

            def profile_file(name, edited):
                path = root / name
                path.write_text(DEBIAN_PROFILE.replace('/etc/profile.d', str(profile_d)))
                if edited:
                    command = [sed, '-i']
                    for expression in expressions:
                        command.extend(['-e', expression])
                    command.append(str(path))
                    result = subprocess.run(command, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                return path

            edited = profile_file('profile-edited', True)
            unedited = profile_file('profile-unedited', False)

            def probe(shell, path, start, profile):
                environment = {'LC_ALL': 'C'}
                if start is not None:
                    environment['PATH'] = start
                command = ('. ' + shlex.quote(str(profile))
                           + '; printf "%s|%s\\n" "${PATH-}" "${MARKER_RAN-}"')
                result = subprocess.run([shell, '-c', command], env=environment,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, (shell, path, result.stderr))
                value, marker = result.stdout.rstrip('\n').split('|', 1)
                self.assertEqual(marker, 'ran', (shell, path, result.stderr))
                return value

            for shell in ('/bin/sh', '/bin/bash'):
                with self.subTest(shell=shell, path='absolute'):
                    self.assertEqual(probe(shell, 'absolute', absolute, edited), absolute)
                for start in relative_paths:
                    with self.subTest(shell=shell, path=start):
                        self.assertEqual(probe(shell, start, start, edited), test_default)
                with self.subTest(shell=shell, path='empty'):
                    self.assertEqual(probe(shell, 'empty', '', edited), nonroot_default)
                with self.subTest(shell=shell, path='unset'):
                    value = probe(shell, 'unset', None, edited)
                    self.assertTrue(value)
                    self.assertTrue(all(part.startswith('/') for part in value.split(':')), value)
                with self.subTest(shell=shell, defect='unedited'):
                    self.assertEqual(probe(shell, 'unedited', absolute, unedited), test_default)
                with self.subTest(shell=shell, syntax='check'):
                    result = subprocess.run([shell, '-n', str(edited)], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_workdir_exists_in_the_image(self):
        self.assertEqual(workdir_violations(self.recipe), [])
        self.assertIn('WORKDIR /workspace', self.recipe)
        mutated = self.recipe.replace('mkdir -p /hull-home /workspace', 'mkdir -p /hull-home')
        mutated = mutated.replace('mkdir -p /workspace', 'mkdir -p /other')
        self.assertNotEqual(mutated, self.recipe)
        self.assertEqual(workdir_violations(mutated), ['WORKDIR is not created by a build step: /workspace'])
        self.assertTrue(workdir_violations('FROM x@sha256:' + 'a' * 64 + '\nRUN mkdir -p /other\nWORKDIR /workspace\n'))

    def test_package_sources_use_verified_https(self):
        self.assertEqual(transport_violations(self.recipe), [])

    def test_insecure_transport_recipes_are_rejected(self):
        rewrite = "sed -i 's|^URIs: http://|URIs: https://|' " + SOURCES
        option = '-o Acquire::https::CAInfo=' + BOOTSTRAP_CA
        cases = {
            'plain http restored': self.recipe.replace(rewrite, 'true'),
            'peer verification disabled': self.recipe.replace(option, option + ' -o Acquire::https::Verify-Peer=false', 1),
            'host verification disabled': self.recipe.replace(option, option + ' -o Acquire::https::Verify-Host=false', 1),
            'insecure repositories': self.recipe.replace(option, option + ' -o Acquire::AllowInsecureRepositories=true', 1),
            'rewrite after update': self.recipe.replace('    && ' + rewrite + ' \\\n', '').replace(
                "    && echo 'unset historylog'", '    && ' + rewrite + " \\\n    && echo 'unset historylog'", 1),
            'literal http source': self.recipe.replace(rewrite, rewrite + ' && echo http://deb.debian.org/debian'),
            'fetch without bootstrap ca': self.recipe.replace(option + ' update', 'update', 1),
            'bootstrap ca kept': self.recipe.replace('    && rm -f ' + BOOTSTRAP_CA + ' \\\n', ''),
            'secret mount required': self.recipe.replace('id=build-ca,required=false', 'id=build-ca,required=true'),
            'secret not appended': self.recipe.replace('cat /run/secrets/build-ca >> ', 'true ', 1),
            'bundle copied': self.recipe.replace('WORKDIR /workspace', 'COPY bundle.pem /etc/ssl/certs/host.pem\nWORKDIR /workspace'),
        }
        for name, recipe in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(recipe, self.recipe)
                self.assertTrue(transport_violations(recipe))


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


class ToolchainRecipeTests(unittest.TestCase):
    def test_toolchain_recipe_is_pinned_and_takes_ca_only_as_secret(self):
        recipe = (ROOT / 'network/guard-build.Containerfile').read_text()
        self.assertEqual(toolchain_violations(recipe), [])
        cases = {
            'unpinned package': re.sub(
                r'(?m)^((?![ \t]*#)[^\n]*?\bapk add\b[^&\n]*?[ \t])gcc=\S+',
                r'\1gcc', recipe, count=1),
            'required secret': recipe.replace('required=false', 'required=true'),
            'bundle kept': recipe.replace('    && rm -f ' + TOOLCHAIN_CA, '    && true'),
            'no bootstrap trust': recipe.replace('SSL_CERT_FILE=' + TOOLCHAIN_CA + ' ', ''),
            'untrusted packages': recipe.replace('apk add --no-cache', 'apk add --allow-untrusted --no-cache'),
            'copied bundle': recipe.replace('ENV LC_ALL', 'COPY bundle.pem /etc/ssl/certs/host.pem\nENV LC_ALL'),
        }
        for name, mutated in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(mutated, recipe)
                self.assertTrue(toolchain_violations(mutated))
        ignore = (ROOT / 'network/.containerignore').read_text().splitlines()
        self.assertIn('!podman-build-secret*', ignore)


SYSTEMD_SAMPLES = ('tests/systemd-sample.x86_64.Containerfile', 'tests/systemd-sample.aarch64.Containerfile')


def systemd_sample_violations(recipe):
    """What makes the systemd sample unrepeatable: an unpinned base, or any build step."""
    lines = [line for line in recipe.replace('\\\n', ' ').splitlines() if line.strip() and not line.startswith('#')]
    bases = [line.split()[1] for line in lines if line.startswith('FROM ')]
    found = []
    if len(bases) != 1 or not re.fullmatch(
            r'docker\.io/rockylinux/rockylinux:9-ubi-init@sha256:[a-f0-9]{64}', bases[0]):
        found.append("the base must be Rocky Linux 9's init image pinned by digest")
    for line in lines:
        if line.split()[0].upper() not in ('FROM', 'STOPSIGNAL', 'CMD', 'LABEL'):
            found.append('build step: ' + line)
    return found


class SystemdSampleRecipeTests(unittest.TestCase):
    # support-nested-systemd-containers, design D6: the fixture of the systemd cases.
    def test_systemd_sample_is_pinned_and_has_no_build_step(self):
        for path in SYSTEMD_SAMPLES:
            with self.subTest(path=path):
                recipe = (ROOT / path).read_text()
                self.assertEqual(systemd_sample_violations(recipe), [])
                base = re.search(r'(?m)^FROM (\S+)$', recipe).group(1)
                cases = {
                    'tag only': recipe.replace(base, base.split('@')[0]),
                    'other base': recipe.replace('rockylinux:9-ubi-init@', 'rockylinux:9-minimal@'),
                    'package install': recipe + 'RUN dnf -y install systemd\n',
                    'copied file': recipe + 'COPY unit.service /etc/systemd/system/\n',
                    'second base': recipe + 'FROM docker.io/library/alpine@sha256:' + 'a' * 64 + '\n',
                }
                for name, mutated in cases.items():
                    with self.subTest(name=name):
                        self.assertNotEqual(mutated, recipe)
                        self.assertTrue(systemd_sample_violations(mutated))

    def test_systemd_sample_recipes_differ_only_in_the_base_digest(self):
        x86, arm = ((ROOT / path).read_text() for path in SYSTEMD_SAMPLES)

        def without_digest(recipe):
            return re.sub(r'(?m)(^FROM \S+@sha256:)[a-f0-9]{64}$', r'\1<digest>', recipe)

        self.assertNotEqual(x86, arm)
        self.assertEqual(without_digest(x86), without_digest(arm))
        for line in ('STOPSIGNAL SIGRTMIN+3', 'CMD ["/sbin/init"]'):
            with self.subTest(line=line):
                self.assertIn(line, arm)
                self.assertNotEqual(without_digest(x86), without_digest(arm.replace(line, '', 1)))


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


class BuildContextTests(unittest.TestCase):
    def test_shipped_containerfiles_match_containerignore_and_local_imports(self):
        for relative in ('.', 'network', 'launcher/engine'):
            context_dir = ROOT if relative == '.' else ROOT / relative
            with self.subTest(context=relative):
                self.assertEqual(build_context_violations(context_dir), [])
        self.assertEqual(
            copied_python_import_violations(ROOT / 'network', (ROOT / 'network/Containerfile').read_text(), ROOT / 'network'),
            [],
        )
        self.assertEqual(
            copied_python_import_violations(ROOT, (ROOT / 'Containerfile').read_text(), ROOT / 'network'),
            [],
        )

    def test_missing_containerignore_entry_or_copied_import_is_detected(self):
        net_ignore = (ROOT / 'network/.containerignore').read_text()
        self.assertTrue(build_context_violations(ROOT / 'network', ignore_text=net_ignore.replace('!mirror.py\n', '')))

        root_ignore = (ROOT / '.containerignore').read_text()
        self.assertTrue(build_context_violations(ROOT, ignore_text=root_ignore.replace('!network/revisions.py\n', '')))
        self.assertTrue(build_context_violations(ROOT, ignore_text=root_ignore.replace('!network\n', '')))

        engine_ignore = (ROOT / 'launcher/engine/.containerignore').read_text()
        self.assertTrue(build_context_violations(ROOT / 'launcher/engine', ignore_text=engine_ignore.replace('!entrypoint.sh\n', '')))

        root_recipe = (ROOT / 'Containerfile').read_text()
        self.assertTrue(copied_python_import_violations(ROOT, root_recipe.replace(' network/revisions.py', ''), ROOT / 'network'))

        net_recipe = (ROOT / 'network/Containerfile').read_text()
        self.assertTrue(copied_python_import_violations(ROOT / 'network', net_recipe.replace(' mirror_metadata.py', ''), ROOT / 'network'))


if __name__ == '__main__':
    unittest.main()
