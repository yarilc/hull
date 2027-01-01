"""Opt-in Jasper runtime checks through the assembled production wrapper."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import re

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / 'hull-jasper.sh'
IMAGE = os.environ.get('HULL_JASPER_IMAGE', 'localhost/hull-jasper:latest')
ENABLED = os.environ.get('HULL_RUNTIME_TESTS') == '1'


@unittest.skipUnless(ENABLED, 'set HULL_RUNTIME_TESTS=1 for real rootless Podman checks')
class JasperRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.podman_home = tempfile.TemporaryDirectory(prefix='jasper-runtime-home-')
        cls.addClassCleanup(cls.podman_home.cleanup)
        cls.podman_env = {'PATH': os.defpath, 'HOME': cls.podman_home.name,
                          'CONTAINER_HOST': f'unix:///run/user/{os.getuid()}/podman/podman.sock'}
        info = subprocess.run(['podman', 'info', '--format', '{{.Host.Security.Rootless}} {{.Host.OS}}'],
                              env=cls.podman_env, capture_output=True, text=True, timeout=20)
        if info.returncode or info.stdout.strip() != 'true linux':
            raise AssertionError('Real Linux rootless Podman is required: ' + info.stdout + info.stderr)
        if subprocess.run(['podman', 'image', 'exists', IMAGE], env=cls.podman_env, timeout=20).returncode:
            raise AssertionError('Build the runtime image before opting into tests: ' + IMAGE)

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix='jasper-runtime-', dir=os.environ.get('HULL_TEST_STATE_ROOT')))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.project = self.base / 'workspace with spaces'
        self.project.mkdir()
        self.host_home = self.base / 'host-home'
        self.host_home.mkdir(mode=0o700)
        self.state = self.base / 'state'
        self.state.mkdir(mode=0o700)
        self.env = {'PATH': os.defpath,
                    'CONTAINER_HOST': f'unix:///run/user/{os.getuid()}/podman/podman.sock',
                    'HOME': str(self.host_home), 'HULL_JASPER_IMAGE': IMAGE,
                    'HULL_JASPER_NETWORK': 'unrestricted', 'HULL_JASPER_STATE_DIR': str(self.state),
                    'HULL_JASPER_YOLO': '0', 'HULL_JASPER_ENGINE': '0'}

    def shell(self, script):
        return subprocess.run(['bash', str(WRAPPER), '--hull-shell'], cwd=self.project,
                              env=self.env, input='set -Eeuo pipefail\n' + script,
                              capture_output=True, text=True, timeout=90)

    def test_build_context_admits_only_required_inputs(self):
        context = self.base / 'context'
        context.mkdir()
        shutil.copyfile(ROOT / '.containerignore', context / '.containerignore')
        sentinels = ('.git/config', '.vibe/oidc_tokens.json', '.vibe/mcp_oauth_tokens.json', '.env',
                     'docs/sentinel', 'tests/sentinel', 'agent/profile.json', 'unknown-file',
                     'network/other.py', 'nested/Containerfile', 'nested/.env')
        for relative in sentinels:
            path = context / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('SYNTHETIC-SENTINEL', encoding='utf-8')
        for name in ('mux.py', 'relay.py', 'revisions.py'):
            (context / 'network' / name).write_text('# allowed build input\n', encoding='utf-8')
        expected = './.containerignore ./Containerfile ./network/mux.py ./network/relay.py ./network/revisions.py '
        (context / 'Containerfile').write_text(
            'FROM ' + IMAGE + '\nCOPY . /context\n'
            'RUN cd /context && test "$(find . -mindepth 1 -type f | sort | tr \'\\n\' \' \')" = '
            '"' + expected + '"\n', encoding='utf-8')
        iidfile = self.base / 'image-id'
        self.addCleanup(lambda: subprocess.run(['podman', 'rmi', '--force', iidfile.read_text().strip()],
                                               capture_output=True) if iidfile.exists() else None)
        result = subprocess.run(['podman', 'build', '--no-cache', '--iidfile', str(iidfile),
                                 '--file', str(context / 'Containerfile'), str(context)],
                                capture_output=True, text=True, timeout=180)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_production_wrapper_pins_vibe_and_applies_fixed_environment(self):
        fragment = (ROOT / 'Containerfile').read_text(encoding='utf-8')
        pin = re.search(r'^ARG MISTRAL_VIBE_VERSION=(\S+)$', fragment, re.M)
        self.assertIsNotNone(pin)
        result = subprocess.run(['bash', str(WRAPPER), '--version'], cwd=self.project,
                                env=self.env, capture_output=True, text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), 'vibe ' + pin.group(1))
        check = self.shell('''
[ "$VIBE_HOME" = /hull-home/.vibe ]
[ "$VIBE_TOKEN_STORE" = file ]
[ "$VIBE_CLI_OIDC_FLOW" = device ]
[ "$VIBE_EXPERIMENTAL_SHARED_APP_SERVER" = 0 ]
[ "$VIBE_ENABLE_UPDATE_CHECKS" = false ]
[ -z "${DBUS_SESSION_BUS_ADDRESS+x}" ]
[ -z "${MISTRAL_API_KEY+x}" ]
findmnt -no OPTIONS /tmp | tr ',' '\\n' | grep -Fx noexec
''')
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)


if __name__ == '__main__':
    unittest.main()
