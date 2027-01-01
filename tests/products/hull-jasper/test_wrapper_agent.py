"""Mistral Vibe launcher checks through disposable fake-Podman installations."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / 'hull-jasper.sh'
FAKE = (ROOT / 'tests/fake_podman.py').read_text(encoding='utf-8')
sys.path.insert(0, str(ROOT / 'tests'))
from wrapper_harness import build_inputs_hash, synthetic_install  # noqa: E402

BYPASS = '--auto-approve'
FIXED = ('VIBE_TOKEN_STORE=file', 'VIBE_CLI_OIDC_FLOW=device',
         'VIBE_EXPERIMENTAL_SHARED_APP_SERVER=0', 'VIBE_ENABLE_UPDATE_CHECKS=false')
PROVIDER = ('VIBE_DISABLE_EXTERNAL_MONITORING=1', 'VIBE_ENABLE_TELEMETRY=false')
RESERVED = ('VIBE_TOKEN_STORE', 'VIBE_CLI_OIDC_FLOW', 'VIBE_EXPERIMENTAL_SHARED_APP_SERVER',
            'VIBE_ENABLE_UPDATE_CHECKS', 'VIBE_DISABLE_EXTERNAL_MONITORING', 'VIBE_ENABLE_TELEMETRY')
EXCLUDED = ('-h', '--help', '-v', '--version', '--setup', '--check-upgrade',
            'help', 'mcp', 'config', 'logout', 'update')


class JasperWrapperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='jasper-wrapper-', dir=os.environ.get('HULL_TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        podman = self.bin / 'podman'
        podman.write_text(FAKE, encoding='utf-8')
        podman.chmod(0o755)
        self.project = self.base / 'parent with spaces' / 'workspace'
        self.project.mkdir(parents=True)
        self.home = self.base / 'host-home'
        self.home.mkdir(mode=0o700)
        self.log = self.base / 'calls.jsonl'
        self.env = {'PATH': str(self.bin) + ':' + os.environ['PATH'], 'HOME': str(self.home),
                    'HULL_JASPER_NETWORK': 'unrestricted', 'HULL_JASPER_MAINTENANCE': '1',
                    'HULL_JASPER_ENGINE': '0', 'FAKE_LABEL_HASH': build_inputs_hash(ROOT, ('network/revisions.py',)),
                    'FAKE_LOG': str(self.log)}
        self.wrapper = synthetic_install(self.base, ROOT, WRAPPER.name)
        self.policy = self.wrapper.parent / 'agent/policies/default.json'
        self.runtime = self.base / 'runtime'
        self.runtime.mkdir(mode=0o700)

    def run_wrapper(self, *args, **env):
        self.log.unlink(missing_ok=True)
        return subprocess.run([str(self.wrapper), *args], cwd=self.project, env=self.env | env,
                              input='input payload', capture_output=True, text=True, timeout=30)

    def calls(self):
        return [json.loads(line) for line in self.log.read_text(encoding='utf-8').splitlines()] if self.log.exists() else []

    def create(self):
        return next(call for call in self.calls() if call[0] == 'create' and not any('.egress=' in arg for arg in call))

    @staticmethod
    def envs(create):
        return [create[index + 1] for index, value in enumerate(create) if value == '--env']

    @staticmethod
    def tail(create):
        return create

    def run_mode(self, mode, *args, profile='mistral-api', **env):
        values = {'HULL_JASPER_NETWORK': mode, 'FAKE_NETWORK': '1', 'FAKE_INFO': 'true linux true',
                  'CONTAINER_HOST': 'unix:///run/service.sock', 'HULL_JASPER_NETWORK_RUNTIME_DIR': str(self.runtime),
                  'HULL_JASPER_EGRESS_IMAGE': 'sha256:' + 'e' * 64}
        if mode == 'provider':
            values.update(HULL_JASPER_NETWORK_PROFILE=profile, HULL_JASPER_NETWORK_POLICY=str(self.policy))
        return self.run_wrapper(*args, **(values | env))

    def test_help_names_yolo_credentials_profiles_and_hosts(self):
        result = self.run_wrapper('--hull-help')
        self.assertEqual(result.returncode, 0, result.stderr)
        for value in ('HULL_JASPER_YOLO', 'MISTRAL_API_KEY', 'mistral-account',
                      'mistral-api', 'auth.mistral.ai', 'api.mistral.ai', 'console.mistral.ai', 'chat.mistral.ai'):
            self.assertIn(value, result.stdout)

    def test_yolo_precedes_unchanged_arguments_in_both_session_types(self):
        for mode in ('unrestricted', 'offline', 'mirror', 'audited', 'provider'):
            with self.subTest(mode=mode):
                result = self.run_mode(mode, '-p', 'a b', '', HULL_JASPER_YOLO='1')
                self.assertEqual(result.returncode, 0, result.stderr)
                tail = self.tail(self.create())
                self.assertIn(BYPASS, tail)
                index = tail.index(BYPASS)
                self.assertEqual(tail[index + 1:], ['-p', 'a b', ''])
                self.assertLess(index, tail.index('-p'))
        for mode in ('unrestricted', 'offline', 'mirror', 'audited', 'provider'):
            with self.subTest(mode=mode, bare=True):
                result = self.run_mode(mode, HULL_JASPER_YOLO='1')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(BYPASS, self.tail(self.create()))

    def test_yolo_omits_non_session_commands_shell_and_probe(self):
        for token in EXCLUDED:
            with self.subTest(token=token):
                result = self.run_mode('unrestricted', token, '--opaque', 'value', HULL_JASPER_YOLO='1')
                self.assertEqual(result.returncode, 0, result.stderr)
                create = self.create()
                self.assertNotIn(BYPASS, create)
                self.assertEqual(create[-3:], [token, '--opaque', 'value'])
        result = self.run_mode('offline', '--hull-shell', '-c', 'echo ok', HULL_JASPER_YOLO='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.create()
        self.assertNotIn(BYPASS, create)
        self.assertEqual(create[create.index('--entrypoint') + 1], '/opt/hull-egress/guard')
        self.assertEqual(create[-3:], ['/bin/bash', '-c', 'echo ok'])
        # The probe dispatch is exercised with a synthetic canonical input and remains a fixed helper.
        for name in ('qualification_probe.py', 'qualification_runtime.py'):
            shutil.copyfile(ROOT / 'network' / name, self.wrapper.parent / 'network' / name)
        phase = self.wrapper.parent.parent / ('.hull-jasper-qualification-' + 'e' * 32 + '-test') / 'isolated'
        project, home = phase / 'project', phase / 'home'
        for path in (phase.parent, phase, project, home):
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
        input_file = phase / 'input.json'
        input_file.write_text('{}', encoding='utf-8')
        input_file.chmod(0o600)
        self.project = project
        result = self.run_mode('offline', '--hull-qualify-probe', HULL_JASPER_YOLO='1', HOME=str(home),
                               XDG_CACHE_HOME='', XDG_STATE_HOME='', HULL_JASPER_STATE_DIR=str(phase / 'state'),
                               HULL_JASPER_QUALIFICATION_INPUT=str(input_file))
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.create()
        self.assertNotIn(BYPASS, create)
        self.assertEqual(create[-4:], ['/usr/bin/python3', '-I', '/opt/hull-egress/qualification_probe.py', 'probe'])

    def test_disabled_yolo_forwards_native_flags_unchanged(self):
        for native in ('--auto-approve', '--yolo'):
            result = self.run_mode('unrestricted', native, '-p', 'x', HULL_JASPER_YOLO='0')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.tail(self.create())[-3:], [native, '-p', 'x'])

    def test_fixed_environment_and_provider_only_controls_across_network_modes(self):
        for mode in ('offline', 'mirror', 'audited', 'provider', 'unrestricted'):
            with self.subTest(mode=mode):
                result = self.run_mode(mode, 'prompt', DBUS_SESSION_BUS_ADDRESS='unix:path=/tmp/fake-bus')
                self.assertEqual(result.returncode, 0, result.stderr)
                values = self.envs(self.create())
                create = self.create()
                for expected in FIXED:
                    self.assertIn(expected, values)
                self.assertFalse(any(value.startswith('DBUS_SESSION_BUS_ADDRESS=') for value in values))
                self.assertIn('--unsetenv', create)
                self.assertIn('DBUS_SESSION_BUS_ADDRESS', create[create.index('--unsetenv') + 1:])
                for expected in PROVIDER:
                    self.assertEqual(expected in values, mode == 'provider')
                forwarded = self.run_mode(mode, 'prompt', DBUS_SESSION_BUS_ADDRESS='unix:path=/tmp/fake-bus',
                                          HULL_JASPER_ENV_VARS='DBUS_SESSION_BUS_ADDRESS')
                self.assertEqual(forwarded.returncode, 0, forwarded.stderr)
                self.assertFalse(any(value == 'DBUS_SESSION_BUS_ADDRESS' or
                                     value.startswith('DBUS_SESSION_BUS_ADDRESS=')
                                     for value in self.envs(self.create())))
                self.assertIn('skipping DBUS_SESSION_BUS_ADDRESS', forwarded.stderr)

    def test_reserved_vibe_variables_cannot_be_overridden(self):
        values = ' '.join(RESERVED)
        for mode in ('offline', 'mirror', 'audited', 'provider', 'unrestricted'):
            with self.subTest(mode=mode):
                result = self.run_mode(mode, 'prompt', HULL_JASPER_ENV_VARS=values,
                                       **{name: 'operator-value' for name in RESERVED})
                self.assertEqual(result.returncode, 0, result.stderr)
                create = self.create()
                launch_env = self.envs(create)
                for name in RESERVED:
                    self.assertFalse(any(value == name or value == name + '=operator-value' for value in launch_env))
                    for index, value in enumerate(create):
                        if value == '--env':
                            self.assertNotIn(create[index + 1], (name, name + '=operator-value'))
                    self.assertIn(name, result.stderr)

    def test_mistral_api_key_scope(self):
        for mode, profile, explicit, expected in (
                ('provider', 'mistral-api', False, True), ('provider', 'mistral-account', True, False),
                ('offline', 'mistral-api', False, False), ('mirror', 'mistral-api', False, False),
                ('audited', 'mistral-api', False, False), ('unrestricted', 'mistral-api', False, False),
                ('offline', 'mistral-api', True, True), ('mirror', 'mistral-api', True, True),
                ('audited', 'mistral-api', True, True), ('unrestricted', 'mistral-api', True, True)):
            settings = {'MISTRAL_API_KEY': 'synthetic-key'}
            if explicit:
                settings['HULL_JASPER_ENV_VARS'] = 'MISTRAL_API_KEY'
            result = self.run_mode(mode, 'prompt', profile=profile, **settings)
            self.assertEqual(result.returncode, 0, result.stderr)
            names = [entry.split('=', 1)[0] for entry in self.envs(self.create())]
            self.assertEqual('MISTRAL_API_KEY' in names, expected)
            self.assertNotIn('synthetic-key', ' '.join(self.create()))

    def test_state_conflict_fails_before_launch(self):
        result = self.run_mode('unrestricted', 'prompt', VIBE_HOME=str(self.home / '.vibe'),
                               HULL_JASPER_STATE_DIR=str(self.base / 'state'))
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(call[0] == 'create' for call in self.calls()))

    def test_agents_directory_is_read_only_only_when_enabled(self):
        agents = self.home / '.agents'
        agents.mkdir(mode=0o700)
        result = self.run_mode('unrestricted', 'prompt', HULL_JASPER_AGENTS_DIR='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(any(value.startswith(str(agents) + ':/hull-home/.agents:ro') for value in self.create()))
        result = self.run_mode('unrestricted', 'prompt', HULL_JASPER_AGENTS_DIR='0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(any('/hull-home/.agents' in arg for arg in self.create()))

    def test_stale_revision_input_refuses_launch_and_names_build(self):
        with (self.wrapper.parent / 'network/revisions.py').open('a', encoding='utf-8') as file:
            file.write('\n# stale synthetic runtime input\n')
        result = self.run_mode('unrestricted', 'prompt')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('--hull-build', result.stderr)
        self.assertFalse(any(call[0] in ('create', 'build', 'pull') for call in self.calls()))


if __name__ == '__main__':
    unittest.main()
