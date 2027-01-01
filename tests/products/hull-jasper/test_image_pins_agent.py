"""Static checks for pinned Mistral Vibe and CPython runtime inputs."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
FRAGMENT = ROOT / 'Containerfile'
POLICY = ROOT / 'agent/policies/default.json'


class ImagePins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = FRAGMENT.read_text(encoding='utf-8')
        cls.policy = json.loads(POLICY.read_text(encoding='utf-8'))

    def test_pins_urls_and_checksums(self):
        values = dict(re.findall(r'^ARG ([A-Z0-9_]+)=(\S+)$', self.text, re.M))
        self.assertEqual(values['CPYTHON_VERSION'], '3.14.11+20261215')
        self.assertEqual(values['MISTRAL_VIBE_VERSION'], '3.2.10')
        self.assertEqual(self.policy['tested']['cli'].split()[0], values['MISTRAL_VIBE_VERSION'])
        for arch, suffix in (('AMD64', 'x86_64'), ('ARM64', 'aarch64')):
            url = values['CPYTHON_URL_' + arch]
            self.assertIn('20261215/cpython-' + values['CPYTHON_VERSION'].replace('+', '%2B') + '-' + suffix, url)
            self.assertRegex(values['CPYTHON_SHA256_' + arch], r'^[a-f0-9]{64}$')
            self.assertIn('CPYTHON_SHA256_' + arch, self.text)
        self.assertNotEqual(values['CPYTHON_SHA256_AMD64'], values['CPYTHON_SHA256_ARM64'])
        self.assertIn('sha256sum --check --strict -', self.text)

    def test_binary_only_pip_pin_and_version_probe(self):
        self.assertIn('--only-binary=:all:', self.text)
        self.assertIn('mistral-vibe==${MISTRAL_VIBE_VERSION}', self.text)
        self.assertIn('/usr/local/bin/vibe --version | grep -Fx "vibe ${MISTRAL_VIBE_VERSION}"', self.text)
        self.assertNotIn('openspec', self.text.lower())

    def test_curl_and_pip_ca_bundles_are_guarded_and_removed(self):
        self.assertIn('if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> /tmp/cpython/ca.pem; fi', self.text)
        self.assertIn('if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> /tmp/pip-ca.pem; fi', self.text)
        self.assertIn('--cacert /tmp/cpython/ca.pem', self.text)
        self.assertIn('rm -rf /tmp/cpython', self.text)
        self.assertIn('rm -f /tmp/pip-ca.pem', self.text)
        broken = self.text.replace('cat /run/secrets/build-ca >> /tmp/pip-ca.pem', 'true', 1)
        self.assertNotIn('cat /run/secrets/build-ca >> /tmp/pip-ca.pem', broken)
        self.assertIn('--only-binary=:all:', broken)
