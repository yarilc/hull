"""Credential-free runtime network policy checks for Mistral Vibe."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'network'))
import agent_profile  # noqa: E402
import policy  # noqa: E402
sys.path.insert(0, str(ROOT / 'tests'))
import qualification_records as records  # noqa: E402


class NetworkPolicyRuntime(unittest.TestCase):
    def test_checkout_installation_holds_qualified_shared_code(self):
        missing = [name for name in records.SHARED_CODE
                   if name not in ('network/bin/' + records.GUARD,
                                   'network/bin/' + records.GUARD + '.sha256') and not (ROOT / name).is_file()]
        self.assertEqual(missing, [])

    def test_provider_profiles_admit_only_the_documented_hosts(self):
        profile = agent_profile.load(ROOT / 'agent/profile.json')
        value = policy.load(ROOT / 'agent/policies/default.json', profile.policy_rules())
        account = {item['host'] for item in value['profiles']['mistral-account']['destinations']}
        api = {item['host'] for item in value['profiles']['mistral-api']['destinations']}
        self.assertEqual(account, {'auth.mistral.ai', 'api.mistral.ai', 'console.mistral.ai'})
        self.assertEqual(api, {'api.mistral.ai'})
        for host in ('chat.mistral.ai', 'api.eu.mistral.ai', 'api.us.mistral.ai',
                     'experiments.mistral.services', 'o4507101628137472.ingest.de.sentry.io', 'pypi.org'):
            self.assertNotIn(host, account)
            self.assertNotIn(host, api)

    def test_provider_environment_controls_are_fixed(self):
        profile = json.loads((ROOT / 'agent/profile.json').read_text(encoding='utf-8'))
        env = profile['native']['environment']
        self.assertIn('VIBE_DISABLE_EXTERNAL_MONITORING=1', env['provider'])
        self.assertIn('VIBE_ENABLE_TELEMETRY=false', env['provider'])
        self.assertNotIn('VIBE_EXPERIMENTS__ENABLE', str(env))
