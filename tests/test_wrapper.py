"""Launcher checks through this checkout's wrapper and its profile.

The shared launcher tests cover the core with fixture agent parts. These cases
cover what the checkout's own profile shows: help, the default network mode,
argument forwarding, shell mode, the shell history location and symlink
invocation. Reference-only cases are selected by profile facts.
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT_MODULE = os.path.dirname(os.path.abspath(__file__))
if ROOT_MODULE not in sys.path:
    sys.path.insert(0, ROOT_MODULE)
from sandbox_profile import REAL_ROOT as ROOT, REAL_PROFILE as PROFILE, REAL_WRAPPER as WRAPPER  # noqa: E402
from wrapper_harness import LauncherHarness, name  # noqa: E402


class WrapperTests(LauncherHarness, unittest.TestCase):
    def test_help_without_podman_or_side_effects(self):
        help_bin = self.base / 'help-bin'
        help_bin.mkdir()
        (help_bin / 'cat').symlink_to('/bin/cat')
        result = subprocess.run(
            ['/bin/bash', str(WRAPPER), '--hull-help'],
            env=self.env | {'PATH': str(help_bin)},
            text=True, capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn('Host Podman delegation was removed: ' + name('PODMAN') + '=1 stops startup.',
                      result.stdout)
        self.assertIn(name('AGENTS_DIR'), result.stdout)
        self.assertIn('HULL_CACHE_DIR', result.stdout)
        self.assertIn('HULL_SCRATCH_DIR', result.stdout)
        for suffix in ('ENGINE_IMAGE', 'NETWORK_RUNTIME_DIR', 'EGRESS_IMAGE'):
            self.assertIn(name(suffix), result.stdout)
        self.assertIn('--hull-cache', result.stdout)
        self.assertIn('details: --hull-cache help', result.stdout)
        cache_help = subprocess.run(
            ['/bin/bash', str(WRAPPER), '--hull-cache', 'help'],
            env=self.env | {'PATH': str(help_bin)},
            text=True, capture_output=True)
        self.assertEqual(cache_help.returncode, 0, cache_help.stderr)
        self.assertIn('Usage: <wrapper> --hull-cache', cache_help.stdout)
        for command in ('acl', 'local', 'mirror'):
            with self.subTest(command=command):
                detailed = subprocess.run(
                    ['/bin/bash', str(WRAPPER), f'--hull-{command}', 'help'],
                    env=self.env | {'PATH': str(help_bin)},
                    text=True, capture_output=True)
                self.assertEqual(detailed.returncode, 0, detailed.stderr)
                self.assertIn('audited', detailed.stdout)
        self.assertFalse(self.calls())
        self.assertFalse(self.state.exists())

    def test_missing_mode_defaults_to_offline_and_needs_an_installation(self):
        for mode in (None, ''):
            with self.subTest(mode=mode):
                env = self.env.copy()
                env.pop(name('NETWORK'))
                if mode is not None:
                    env[name('NETWORK')] = mode
                result = subprocess.run(['/bin/bash', str(WRAPPER)], cwd=self.project,
                                        env=env, input='input payload', text=True,
                                        capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn('setup required: ' + PROFILE.default_mode
                              + ' sessions need a protected installation; run bash ', result.stderr)
                self.assertIn('--hull-setup', result.stderr)
                self.assertIn(name('NETWORK') + '=unrestricted', result.stderr)
                self.assertEqual(result.stdout, '')
                self.assertFalse(self.calls())
                self.assertFalse(self.state.exists())
                self.assertFalse(Path(env['HOME']).exists())

    def test_argument_forwarding_and_defaults(self):
        result = self.run_wrapper('-p', 'hello world', '', '--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        create = self.create()
        self.assertIn(PROFILE.image('agent', 'latest'), create)
        self.assertEqual(create[-4:], ['-p', 'hello world', '', '--help'])
        self.assertNotIn('--tty', create)
        self.assertNotIn('--dangerously-skip-permissions', create)
        unsets = [a for i, a in enumerate(create[1:]) if create[i] == '--unsetenv']
        self.assertIn('CONTAINER_HOST', unsets)
        self.assertIn('CONTAINER_CONNECTION', unsets)
        self.assertIn('stdin:input payload', result.stdout)
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o700)

    @unittest.skipUnless(PROFILE.command in ('bash', 'sh'),
                         'a profile with an agent command has distinct shell mode')
    def test_shell_option_is_equivalent(self):
        creates = []
        for flags in ((), ('--hull-shell',)):
            self.log.unlink(missing_ok=True)
            result = self.run_wrapper(*flags, '-c', 'echo "$0"', '')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('stdin:input payload', result.stdout)
            create = self.create()
            # The cidfile, ownership label and per-session scratch paths carry the session token.
            normalized = [re.sub(r'/session\.[A-Za-z0-9]+', '/session.<token>', a)
                          for i, a in enumerate(create) if i == 0 or create[i - 1] not in ('--cidfile', '--label')]
            creates.append(normalized)
        self.assertEqual(creates[0], creates[1])
        self.assertEqual(creates[0][creates[0].index('--entrypoint'):creates[0].index('--entrypoint') + 2],
                         ['--entrypoint', '/bin/bash'])
        self.assertIn('CONTAINER_NAME=my-project-0', creates[0])
        self.assertEqual(creates[0][-4:], [PROFILE.image('agent', 'latest'),
                                           '-c', 'echo "$0"', ''])

    def test_shell_state_and_history_location(self):
        (Path(self.env['HOME']) / '.config/openspec').mkdir(mode=0o700, parents=True, exist_ok=True)
        for isolated in ('', str(self.state)):
            with self.subTest(isolated=isolated):
                self.log.unlink(missing_ok=True)
                result = self.run_wrapper(**{name('STATE_DIR'): isolated})
                self.assertEqual(result.returncode, 0, result.stderr)
                environment = self.environment()
                self.assertIn('HOME=' + PROFILE.home, environment)
                self.assertIn(PROFILE.config_dir_env + '=' + PROFILE.home + '/' + PROFILE.config_home,
                              environment)
                self.assertIn('HULL_CACHE_DIR=/hull-cache', environment)
                self.assertIn('HULL_SCRATCH_DIR=/hull-scratch', environment)
                for entry in PROFILE.environment['session']:
                    self.assertIn(entry, environment)
                volumes = self.volumes()
                self.assertTrue(any(v.endswith(':/hull-cache:rw,nosuid,nodev,noexec') for v in volumes), volumes)
                self.assertTrue(any(v.endswith(':/hull-scratch:rw,nosuid,nodev') for v in volumes), volumes)
                if isolated:
                    self.assertIn(f'{self.state}:{PROFILE.home}:rw', volumes)
                    self.assertTrue(any(v.endswith(f':{PROFILE.home}/.cache:rw,nosuid,nodev,noexec')
                                        for v in volumes), volumes)
                    self.assertTrue(any(v.endswith(f':{PROFILE.home}/.npm:rw,nosuid,nodev,noexec')
                                        for v in volumes), volumes)
                else:
                    home = Path(self.env['HOME'])
                    self.assertIn(f'{home}/{PROFILE.config_home}:{PROFILE.home}/{PROFILE.config_home}:rw',
                                  volumes)
                    # Host OpenSpec configuration stays out of the session.
                    self.assertFalse([volume for volume in volumes if '.config/openspec' in volume], volumes)

    def test_agents_dir_opt_in_mounts_read_only(self):
        agents = Path(self.env['HOME']) / '.agents'
        result = self.run_wrapper(**{name('AGENTS_DIR'): '1'})
        self.assertEqual(result.returncode, 1)
        self.assertIn(name('AGENTS_DIR'), result.stderr)
        self.assertFalse(self.calls())
        agents.mkdir(parents=True, mode=0o700)
        result = self.run_wrapper(**{name('AGENTS_DIR'): '1'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f'{agents.resolve()}:{PROFILE.home}/.agents:ro,nosuid,nodev', self.volumes())

    def test_symlink_invocation_and_native_permissions(self):
        alias = self.base / PROFILE.command
        alias.symlink_to(WRAPPER)
        result = subprocess.run([str(alias), '--hull-build', '--dangerously-skip-permissions'],
                                cwd=self.project, env=self.env, input='', text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        build = next(c for c in self.calls() if c[0] == 'build')
        self.assertEqual(build[-3:], ['--file', str(ROOT / 'Containerfile'), str(ROOT)])
        self.assertEqual(self.create()[-1], '--dangerously-skip-permissions')


if __name__ == '__main__':
    unittest.main()
