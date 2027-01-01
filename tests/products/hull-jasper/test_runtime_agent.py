"""Opt-in runtime checks for the Mistral Vibe product image."""
import json
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = os.environ.get('HULL_JASPER_IMAGE', 'localhost/hull-jasper:latest')
ENABLED = os.environ.get('HULL_RUNTIME_TESTS') == '1'


@unittest.skipUnless(ENABLED, 'set HULL_RUNTIME_TESTS=1 for real rootless Podman checks')
class JasperRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        info = subprocess.run(['podman', 'info', '--format', '{{.Host.Security.Rootless}} {{.Host.OS}}'],
                              capture_output=True, text=True, timeout=20)
        if info.returncode or info.stdout.strip() != 'true linux':
            raise AssertionError('Real Linux rootless Podman is required: ' + info.stdout + info.stderr)
        if subprocess.run(['podman', 'image', 'exists', IMAGE], timeout=20).returncode:
            raise AssertionError('Build the runtime image before opting into tests: ' + IMAGE)

    def test_pinned_vibe_version(self):
        result = subprocess.run(['podman', 'run', '--rm', '--network=none', IMAGE, '--version'],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('3.2.10', result.stdout)

    def test_vibe_home_defaults_and_tmp_is_noexec(self):
        result = subprocess.run(['podman', 'run', '--rm', '--network=none', '--entrypoint', '/bin/sh', IMAGE,
                                 '-c', 'printf "%s\\n" "$VIBE_HOME" "$VIBE_TOKEN_STORE" "$VIBE_CLI_OIDC_FLOW" "$VIBE_EXPERIMENTAL_SHARED_APP_SERVER" "$VIBE_ENABLE_UPDATE_CHECKS"; findmnt -no OPTIONS /tmp'],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('/hull-home/.vibe', result.stdout)
        self.assertIn('file', result.stdout)
        self.assertIn('device', result.stdout)
        self.assertIn('noexec', result.stdout)

    def test_build_context_does_not_include_secret_or_local_state(self):
        ignored = (ROOT / '.containerignore').read_text(encoding='utf-8')
        for entry in ('**/.env', '**/.vibe', '**/oidc_tokens.json', '**/mcp_oauth_tokens.json'):
            self.assertIn(entry, ignored)
