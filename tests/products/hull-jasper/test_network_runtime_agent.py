"""Credential-free Mistral provider policy checks, with opt-in guarded runtime traffic."""
import json
import os
from collections import Counter
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'network'))
import agent_profile  # noqa: E402
import policy  # noqa: E402
sys.path.insert(0, str(ROOT / 'tests'))
import qualification_records as records  # noqa: E402

GUARD_FILES = ('network/bin/' + records.GUARD, 'network/bin/' + records.GUARD + '.sha256')
DENIED = ('api.eu.mistral.ai', 'api.us.mistral.ai',
          'experiments.mistral.services', 'o4507101628137472.ingest.de.sentry.io', 'pypi.org')
API_DENIED = DENIED + ('auth.mistral.ai', 'console.mistral.ai', 'chat.mistral.ai')


def clean_environment(home, settings=None, *, ambient=None, tmpdir=None):
    """Allow only test settings and the runner's Podman socket into child processes."""
    source = os.environ if ambient is None else ambient
    result = {'PATH': os.defpath, 'HOME': str(home)}
    if source.get('CONTAINER_HOST'):
        result['CONTAINER_HOST'] = source['CONTAINER_HOST']
    if tmpdir is not None:
        result['TMPDIR'] = str(tmpdir)
    result.update(settings or {})
    return result


def installation_files():
    """Return every qualified shared path plus the Jasper launch and policy inputs."""
    names = list(records.SHARED_CODE)
    names += ['hull-jasper.sh', 'agent/launcher.sh', 'agent/profile.json', 'agent/policies/default.json',
              'setup/common.py', 'setup/local.py', 'setup/toolchains.py', 'setup/mirrors.py', 'setup/engine.py',
              'Containerfile', '.containerignore', 'launcher/core.sh', 'network/resolv.conf']
    names += ['network/' + path.name for path in (ROOT / 'network').glob('*.py')]
    return {name: ROOT / name for name in dict.fromkeys(names)}


def install(root, guard_dir):
    """Copy the complete product install, including every qualified shared file."""
    for relative, source in installation_files().items():
        if relative in GUARD_FILES:
            source = Path(guard_dir) / Path(relative).name
        target = root / relative
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    (root / 'network/bin' / records.GUARD).chmod(0o500)


class NetworkPolicyRuntime(unittest.TestCase):
    def test_runner_socket_is_preserved_and_ambient_agent_values_are_stripped(self):
        socket = 'unix:///run/podman/podman.sock'
        values = clean_environment('/synthetic/home', {'HULL_JASPER_IMAGE': 'synthetic'},
                                   ambient={'CONTAINER_HOST': socket, 'MISTRAL_API_KEY': 'secret',
                                            'VIBE_TOKEN_STORE': 'ambient', 'HULL_JASPER_NETWORK': 'ambient',
                                            'CONTAINER_CONNECTION': 'ambient'},
                                   tmpdir='/synthetic/tmp')
        self.assertEqual(values['CONTAINER_HOST'], socket)
        self.assertEqual(values['HULL_JASPER_IMAGE'], 'synthetic')
        self.assertEqual(values['TMPDIR'], '/synthetic/tmp')
        for name in ('MISTRAL_API_KEY', 'VIBE_TOKEN_STORE', 'HULL_JASPER_NETWORK', 'CONTAINER_CONNECTION'):
            self.assertNotIn(name, values)

    def test_network_setup_passes_runner_socket_and_pins_override(self):
        socket = 'unix:///run/podman/podman.sock'
        override = 'localhost/existing-egress:fixture'

        def result(command, **_kwargs):
            output = 'true linux' if command[:2] == ['podman', 'info'] else (
                'sha256:' + 'e' * 64 if command[:3] == ['podman', 'image', 'inspect'] else '')
            return subprocess.CompletedProcess(command, 0, stdout=output, stderr='')

        ambient = {'CONTAINER_HOST': socket, 'HULL_JASPER_IMAGE': 'localhost/hull-jasper:test',
                   'HULL_JASPER_EGRESS_IMAGE': override}
        with mock.patch.dict(os.environ, ambient, clear=True), mock.patch(
                'subprocess.run', side_effect=result) as run:
            try:
                NetworkRuntime.setUpClass()
                info_env = run.call_args_list[0].kwargs['env']
                self.assertEqual(info_env['CONTAINER_HOST'], socket)
                inspect = next(call for call in run.call_args_list
                               if call.args[0][:3] == ['podman', 'image', 'inspect'])
                self.assertEqual(inspect.kwargs['env']['CONTAINER_HOST'], socket)
                self.assertEqual(NetworkRuntime.egress, 'sha256:' + 'e' * 64)
            finally:
                NetworkRuntime.doClassCleanups()

    def test_checkout_installation_copies_every_qualified_file(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('HULL_TEST_TMPDIR')) as directory:
            scratch = Path(directory)
            guard = scratch / 'guard'
            guard.mkdir()
            for name in (records.GUARD, records.GUARD + '.sha256'):
                (guard / name).write_text('synthetic qualification placeholder\n', encoding='utf-8')
            install(scratch / 'installed', guard)
            missing = [name for name in records.SHARED_CODE if not (scratch / 'installed' / name).is_file()]
            self.assertEqual(missing, [])
            network = scratch / 'installed' / 'network'
            result = subprocess.run([sys.executable, '-I', '-B', '-c',
                                     'import sys; sys.path.insert(0, sys.argv[1]); import qualify', str(network)],
                                    capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_provider_profiles_and_denials_match_the_exact_inventory(self):
        profile = agent_profile.load(ROOT / 'agent/profile.json')
        value = policy.load(ROOT / 'agent/policies/default.json', profile.policy_rules())
        account = {(item['host'], item['port']) for item in value['profiles']['mistral-account']['destinations']}
        api = {(item['host'], item['port']) for item in value['profiles']['mistral-api']['destinations']}
        self.assertEqual(account, {('auth.mistral.ai', 443), ('api.mistral.ai', 443), ('console.mistral.ai', 443), ('chat.mistral.ai', 443)})
        self.assertEqual(api, {('api.mistral.ai', 443)})
        for host in DENIED:
            self.assertNotIn((host, 443), account)
            self.assertNotIn((host, 443), api)
        for host in ('auth.mistral.ai', 'console.mistral.ai', 'chat.mistral.ai'):
            self.assertNotIn((host, 443), api)


@unittest.skipUnless(os.environ.get('HULL_RUNTIME_TESTS') == '1', 'requires an opt-in rootless Podman runtime')
class NetworkRuntime(unittest.TestCase):
    """Run the production Jasper guard, relay and proxy with no credentials."""
    @classmethod
    def setUpClass(cls):
        cls.podman_home = tempfile.TemporaryDirectory(prefix='jasper-network-home-')
        cls.addClassCleanup(cls.podman_home.cleanup)
        cls.podman_env = clean_environment(cls.podman_home.name, tmpdir=cls.podman_home.name)
        info = subprocess.run(['podman', 'info', '--format', '{{.Host.Security.Rootless}} {{.Host.OS}}'],
                              env=cls.podman_env, capture_output=True, text=True, timeout=20)
        if info.returncode or info.stdout.strip() != 'true linux':
            raise AssertionError('Real Linux rootless Podman is required: ' + info.stdout + info.stderr)
        cls.guard = tempfile.TemporaryDirectory(prefix='jasper-network-guard-',
                                                dir=os.environ.get('HULL_TEST_STATE_ROOT'))
        cls.addClassCleanup(cls.guard.cleanup)
        built = subprocess.run(['bash', str(ROOT / 'network/build-guard.sh'), cls.guard.name],
                               env=cls.podman_env | {'HULL_JASPER_MAINTENANCE': '1'},
                               capture_output=True, text=True, timeout=90)
        if built.returncode:
            raise AssertionError(built.stdout + built.stderr)
        cls.image = os.environ.get('HULL_JASPER_IMAGE', 'localhost/hull-jasper:latest')
        if subprocess.run(['podman', 'image', 'exists', cls.image], env=cls.podman_env, timeout=20).returncode:
            raise AssertionError('Build the Jasper runtime image before opting into network checks: ' + cls.image)
        cls.egress_tag = os.environ.get('HULL_JASPER_EGRESS_IMAGE') or (
            'localhost/hull-jasper-egress-test-' + uuid.uuid4().hex)
        if os.environ.get('HULL_JASPER_EGRESS_IMAGE'):
            image_id = subprocess.run(['podman', 'image', 'inspect', '--format', '{{.Id}}', cls.egress_tag],
                                      env=cls.podman_env, capture_output=True, text=True, timeout=20)
            if image_id.returncode:
                raise AssertionError(image_id.stdout + image_id.stderr)
            cls.egress = image_id.stdout.strip()
        else:
            built_proxy = subprocess.run(['podman', 'build', '--pull=never', '--tag', cls.egress_tag,
                                          '--file', str(ROOT / 'network/Containerfile'),
                                          str(ROOT / 'network')], env=cls.podman_env,
                                         capture_output=True, text=True, timeout=180)
            if built_proxy.returncode:
                raise AssertionError(built_proxy.stdout + built_proxy.stderr)
            cls.addClassCleanup(subprocess.run, ['podman', 'rmi', '--force', cls.egress_tag],
                                env=cls.podman_env, capture_output=True, text=True, timeout=60)
            image_id = subprocess.run(['podman', 'image', 'inspect', '--format', '{{.Id}}', cls.egress_tag],
                                      env=cls.podman_env, capture_output=True, text=True, timeout=20)
            if image_id.returncode:
                raise AssertionError(image_id.stdout + image_id.stderr)
            cls.egress = image_id.stdout.strip()

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix='jasper-network-', dir=os.environ.get('HULL_TEST_STATE_ROOT')))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.install_root = self.base / 'install'
        self.install_root.mkdir(mode=0o700)
        install(self.install_root, self.guard.name)
        self.wrapper = self.install_root / 'hull-jasper.sh'
        self.wrapper.chmod(0o700)
        self.project = self.base / 'project'
        self.project.mkdir()
        self.home = self.base / 'home'
        self.home.mkdir(mode=0o700)
        self.tmpdir = self.base / 'tmp'
        self.tmpdir.mkdir(mode=0o700)
        self.state = self.base / 'state'
        self.runtime = self.base / 'egress-runtime'
        self.runtime.mkdir(mode=0o700)
        self.env = clean_environment(self.home, {
            'HULL_JASPER_IMAGE': self.image, 'HULL_JASPER_NETWORK': 'provider',
            'HULL_JASPER_NETWORK_PROFILE': 'mistral-account',
            'HULL_JASPER_NETWORK_POLICY': str(self.install_root / 'agent/policies/default.json'),
            'HULL_JASPER_EGRESS_IMAGE': self.egress, 'HULL_JASPER_NETWORK_RUNTIME_DIR': str(self.runtime),
            'HULL_JASPER_STATE_DIR': str(self.state), 'HULL_JASPER_ENGINE': '0', 'HULL_JASPER_YOLO': '0',
        }, tmpdir=self.tmpdir)
        self.qualified = set()

    def qualify(self, profile):
        env = self.env | {'HULL_JASPER_NETWORK_PROFILE': profile}
        if profile in self.qualified:
            return env
        check = subprocess.run(['python3', '-I', str(self.install_root / 'network/qualify.py'), 'check'],
                               cwd=self.project, env=env, capture_output=True, text=True, timeout=360)
        if check.returncode:
            result = subprocess.run([str(self.wrapper), '--hull-qualify'], cwd=self.project, env=env,
                                    capture_output=True, text=True, timeout=360)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.qualified.add(profile)
        return env

    def shell(self, profile, script):
        env = self.qualify(profile)
        result = subprocess.run([str(self.wrapper), '--hull-shell'], cwd=self.project, env=env,
                                input='set -Eeuo pipefail\n' + script, capture_output=True,
                                text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_provider_profiles_enforce_hosts_and_environment_inside_container(self):
        script_template = """
[ "$VIBE_TOKEN_STORE" = file ]
[ "$VIBE_CLI_OIDC_FLOW" = device ]
[ "$VIBE_EXPERIMENTAL_SHARED_APP_SERVER" = 0 ]
[ "$VIBE_ENABLE_UPDATE_CHECKS" = false ]
[ "$VIBE_DISABLE_EXTERNAL_MONITORING" = 1 ]
[ "$VIBE_ENABLE_TELEMETRY" = false ]
[ -z "${DBUS_SESSION_BUS_ADDRESS+x}" ]
[ -z "${MISTRAL_API_KEY+x}" ]
python3 - <<'PY'
import socket, ssl
allowed, denied = %r, %r
for host in allowed:
    connection = socket.create_connection(('127.0.0.1', 18080), 8)
    connection.settimeout(12)
    connection.sendall(('CONNECT ' + host + ':443 HTTP/1.1\\r\\n\\r\\n').encode())
    response = b''
    while not response.endswith(b'\\r\\n\\r\\n'):
        part = connection.recv(1)
        if not part:
            raise AssertionError((host, 'EOF before complete CONNECT response', response))
        response += part
    assert response.startswith(b'HTTP/1.1 200'), (host, response)
    secure = ssl.create_default_context().wrap_socket(connection, server_hostname=host)
    secure.close()
for host in denied:
    connection = socket.create_connection(('127.0.0.1', 18080), 5)
    connection.settimeout(8)
    connection.sendall(('CONNECT ' + host + ':443 HTTP/1.1\\r\\n\\r\\n').encode())
    response = b''
    while not response.endswith(b'\\r\\n\\r\\n'):
        part = connection.recv(1)
        if not part:
            break
        response += part
    assert not response.startswith(b'HTTP/1.1 200'), (host, response)
    connection.close()
print('all-excluded-hosts-denied')
PY
"""
        account_script = script_template % (('auth.mistral.ai', 'api.mistral.ai', 'console.mistral.ai', 'chat.mistral.ai'), DENIED)
        account = self.shell('mistral-account', account_script)
        self.assertIn('all-excluded-hosts-denied', account.stdout)
        self.assert_denials(DENIED)
        self.assertNotIn('MISTRAL_API_KEY', self.env)
        self.assertNotIn('MISTRAL_API_KEY', account.stderr)
        api_script = script_template % (('api.mistral.ai',), API_DENIED)
        api = self.shell('mistral-api', api_script)
        self.assertIn('all-excluded-hosts-denied', api.stdout)
        self.assert_denials(API_DENIED)
        self.assertNotIn('MISTRAL_API_KEY', self.env)
        self.assertNotIn('MISTRAL_API_KEY', api.stderr)

    def assert_denials(self, expected_hosts):
        logs = sorted(self.runtime.rglob('*.jsonl'), key=lambda path: path.stat().st_mtime_ns)
        self.assertTrue(logs, 'the wrapper did not retain a traffic log')
        rows = [json.loads(line) for line in logs[-1].read_text(encoding='utf-8').splitlines()]
        denied = [row for row in rows if row.get('kind') == 'connect' and row.get('outcome') == 'denied']
        actual = Counter((row.get('host'), row.get('port'), row.get('reason')) for row in denied)
        expected = Counter((host, 443, 'policy-denied') for host in expected_hosts)
        self.assertEqual(actual, expected)
        for row in denied:
            self.assertEqual(set(row), {'time', 'session', 'kind', 'outcome', 'host', 'port', 'reason'})


if __name__ == '__main__':
    unittest.main()
