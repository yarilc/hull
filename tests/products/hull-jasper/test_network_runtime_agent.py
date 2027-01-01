"""Credential-free Mistral provider policy checks, with opt-in guarded runtime traffic."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'network'))
import agent_profile  # noqa: E402
import policy  # noqa: E402
sys.path.insert(0, str(ROOT / 'tests'))
import qualification_records as records  # noqa: E402

GUARD_FILES = ('network/bin/' + records.GUARD, 'network/bin/' + records.GUARD + '.sha256')
DENIED = ('chat.mistral.ai', 'api.eu.mistral.ai', 'api.us.mistral.ai',
          'experiments.mistral.services', 'o4507101628137472.ingest.de.sentry.io', 'pypi.org')


def installation_files():
    """Return every qualified shared path plus the Jasper launch and policy inputs."""
    names = list(records.SHARED_CODE)
    names += ['hull-jasper.sh', 'agent/launcher.sh', 'agent/profile.json', 'agent/policies/default.json',
              'Containerfile', '.containerignore', 'launcher/core.sh', 'network/resolv.conf']
    names += ['network/' + path.name for path in (ROOT / 'network').glob('*.py')]
    return tuple(dict.fromkeys(names))


def install(root, guard_dir):
    """Copy the complete product install, including every qualified shared file."""
    for relative in installation_files():
        source = (Path(guard_dir) / Path(relative).name if relative in GUARD_FILES else ROOT / relative)
        target = root / relative
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    (root / 'network/bin' / records.GUARD).chmod(0o500)


class NetworkPolicyRuntime(unittest.TestCase):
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

    def test_provider_profiles_and_denials_match_the_exact_inventory(self):
        profile = agent_profile.load(ROOT / 'agent/profile.json')
        value = policy.load(ROOT / 'agent/policies/default.json', profile.policy_rules())
        account = {(item['host'], item['port']) for item in value['profiles']['mistral-account']['destinations']}
        api = {(item['host'], item['port']) for item in value['profiles']['mistral-api']['destinations']}
        self.assertEqual(account, {('auth.mistral.ai', 443), ('api.mistral.ai', 443), ('console.mistral.ai', 443)})
        self.assertEqual(api, {('api.mistral.ai', 443)})
        for host in DENIED:
            self.assertNotIn((host, 443), account)
            self.assertNotIn((host, 443), api)


@unittest.skipUnless(os.environ.get('HULL_RUNTIME_TESTS') == '1', 'requires an opt-in rootless Podman runtime')
class NetworkRuntime(unittest.TestCase):
    """Run the production Jasper guard, relay and proxy with no credentials."""
    @classmethod
    def setUpClass(cls):
        info = subprocess.run(['podman', 'info', '--format', '{{.Host.Security.Rootless}} {{.Host.OS}}'],
                              capture_output=True, text=True, timeout=20)
        if info.returncode or info.stdout.strip() != 'true linux':
            raise AssertionError('Real Linux rootless Podman is required: ' + info.stdout + info.stderr)
        cls.guard = tempfile.TemporaryDirectory(prefix='jasper-network-guard-',
                                                dir=os.environ.get('HULL_TEST_STATE_ROOT'))
        cls.addClassCleanup(cls.guard.cleanup)
        built = subprocess.run(['bash', str(ROOT / 'network/build-guard.sh'), cls.guard.name],
                               capture_output=True, text=True, timeout=90)
        if built.returncode:
            raise AssertionError(built.stdout + built.stderr)
        cls.image = os.environ.get('HULL_JASPER_IMAGE', 'localhost/hull-jasper:latest')
        if subprocess.run(['podman', 'image', 'exists', cls.image], timeout=20).returncode:
            raise AssertionError('Build the Jasper runtime image before opting into network checks: ' + cls.image)
        cls.egress = os.environ.get('HULL_JASPER_EGRESS_IMAGE', '')
        if not cls.egress:
            raise AssertionError('HULL_JASPER_EGRESS_IMAGE must name the prepared production proxy image')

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
        self.state = self.base / 'state'
        self.runtime = self.base / 'egress-runtime'
        self.runtime.mkdir(mode=0o700)
        self.env = os.environ.copy() | {
            'HOME': str(self.home), 'HULL_JASPER_IMAGE': self.image, 'HULL_JASPER_NETWORK': 'provider',
            'HULL_JASPER_NETWORK_PROFILE': 'mistral-account',
            'HULL_JASPER_NETWORK_POLICY': str(self.install_root / 'agent/policies/default.json'),
            'HULL_JASPER_EGRESS_IMAGE': self.egress, 'HULL_JASPER_NETWORK_RUNTIME_DIR': str(self.runtime),
            'HULL_JASPER_STATE_DIR': str(self.state), 'HULL_JASPER_ENGINE': '0', 'HULL_JASPER_YOLO': '0',
        }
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
python3 - <<'PY'
import socket, ssl
allowed, denied = %r, %r
for host in allowed:
    connection = socket.create_connection(('127.0.0.1', 18080), 8)
    connection.settimeout(12)
    connection.sendall(('CONNECT ' + host + ':443 HTTP/1.1\\r\\n\\r\\n').encode())
    response = b''
    while not response.endswith(b'\\r\\n\\r\\n'):
        response += connection.recv(1)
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
        account_script = script_template % (('auth.mistral.ai', 'api.mistral.ai', 'console.mistral.ai'), DENIED)
        account = self.shell('mistral-account', account_script)
        self.assertIn('all-excluded-hosts-denied', account.stdout)
        self.assertIn('policy-denied', account.stderr)
        for host in DENIED:
            self.assertIn(host, account.stderr)
        self.assertNotIn('MISTRAL_API_KEY', account.stderr)
        api_script = script_template % (('api.mistral.ai',), DENIED)
        api = self.shell('mistral-api', api_script)
        self.assertIn('all-excluded-hosts-denied', api.stdout)
        self.assertIn('policy-denied', api.stderr)
        for host in DENIED:
            self.assertIn(host, api.stderr)
        self.assertNotIn('MISTRAL_API_KEY', api.stderr)


if __name__ == '__main__':
    unittest.main()
