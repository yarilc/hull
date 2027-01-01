"""Mistral Vibe profile, help, hook, and launcher integration checks."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / 'hull-jasper.sh'
PROFILE = ROOT / 'agent/profile.json'
POLICY = ROOT / 'agent/policies/default.json'
HOOKS = ROOT / 'agent/launcher.sh'


class JasperWrapperTests(unittest.TestCase):
    def test_help_names_profiles_hosts_and_variables(self):
        result = subprocess.run(['bash', str(WRAPPER), '--hull-help'], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        for value in ('mistral-account', 'auth.mistral.ai', 'console.mistral.ai', 'mistral-api',
                      'api.mistral.ai', 'MISTRAL_API_KEY', 'HULL_JASPER_YOLO'):
            self.assertIn(value, result.stdout)

    def test_profile_separates_credentials_and_fixed_environment(self):
        profile = json.loads(PROFILE.read_text(encoding='utf-8'))
        policy = json.loads(POLICY.read_text(encoding='utf-8'))
        self.assertEqual(profile['native']['config_dir_env'], 'VIBE_HOME')
        self.assertEqual(profile['native']['config_home'], '.vibe')
        self.assertEqual(profile['auth']['account']['login_args'], ['--setup'])
        self.assertEqual(profile['auth']['api']['credential_env'], 'MISTRAL_API_KEY')
        self.assertEqual(profile['auth']['account']['policy_profile'], 'mistral-account')
        self.assertEqual(profile['auth']['api']['policy_profile'], 'mistral-api')
        self.assertNotIn('credential_env', profile['auth']['account'])
        self.assertEqual(set(policy['profiles']['mistral-api']['destinations'][0]), {'host', 'port'})
        env = profile['native']['environment']
        self.assertEqual(env['session'], ['VIBE_TOKEN_STORE=file', 'VIBE_CLI_OIDC_FLOW=device',
                                          'VIBE_EXPERIMENTAL_SHARED_APP_SERVER=0',
                                          'VIBE_ENABLE_UPDATE_CHECKS=false'])
        self.assertEqual(env['provider'], ['VIBE_DISABLE_EXTERNAL_MONITORING=1',
                                           'VIBE_ENABLE_TELEMETRY=false'])
        self.assertEqual(env['unset'], ['DBUS_SESSION_BUS_ADDRESS'])
        self.assertEqual(len(env['reserved']), 6)
        self.assertNotIn('VIBE_EXPERIMENTS__ENABLE', str(env))
        self.assertEqual(profile['native']['protected_env'], ['VIBE_', 'MISTRAL_'])

    def test_approval_bypass_only_applies_to_restricted_sessions(self):
        script = 'source "$1"; args=("$2"); agent_approval_bypass provider; printf \'%s\\n\' "${agent_bypass_args[*]}"'
        for argument, expected in (('', '--auto-approve'), ('exec', '--auto-approve'),
                                   ('-h', ''), ('--help', ''), ('-v', ''), ('--version', ''),
                                   ('--setup', ''), ('--check-upgrade', ''), ('help', ''),
                                   ('mcp', ''), ('config', ''), ('logout', ''), ('update', '')):
            result = subprocess.run(['bash', '-c', script, 'test', str(HOOKS), argument],
                                    env={'HULL_JASPER_YOLO': '1'}, capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), expected)

    def test_state_and_agents_mount_controls_are_declared(self):
        text = (ROOT / 'agent/profile.json').read_text(encoding='utf-8')
        self.assertIn('"config_dir_env": "VIBE_HOME"', text)
        self.assertIn('"shared_dirs": []', text)
        docs = (ROOT / 'docs/mistral-vibe.md').read_text(encoding='utf-8')
        self.assertIn('HULL_JASPER_STATE_DIR', docs)
        self.assertIn('HULL_JASPER_AGENTS_DIR=1', docs)
        core = (ROOT / 'launcher/core.sh').read_text(encoding='utf-8')
        self.assertIn('AGENTS_DIR', core)
        self.assertIn('! shell_mode && ! qualification_probe', core)
        self.assertIn('network/revisions.py', (ROOT / 'Containerfile').read_text(encoding='utf-8'))
        self.assertIn('network/revisions.py', (ROOT / 'Containerfile').read_text(encoding='utf-8'))
