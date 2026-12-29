"""Setup checks through this checkout's own wrapper and profile.

These tests launch the wrapper or its managed launcher with synthetic engine
state. The profile supplies the default mode, authentication methods, command
and approval-bypass variable. Module-level setup checks live in
tests/test_setup.py.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import REAL_PROFILE as PROFILE, REAL_ROOT as ROOT, REAL_WRAPPER as WRAPPER, \
    real_env as name
from wrapper_harness import (CONFIG_HOME, HARNESS, PROVIDER_METHOD, PTY_EOF, SetupHarness, pty_run)


class SetupWrapperTests(SetupHarness, unittest.TestCase):
    def test_setup_entry_rejects_pipes_and_mixed_arguments_but_help_is_independent(self):
        for args in (['--hull-setup'], ['--hull-setup', '--version'],
                     ['--hull-shell', '--hull-setup'], ['--hull-advanced-setup'],
                     ['--hull-advanced-setup', '--version'], ['--hull-shell', '--hull-advanced-setup'],
                     ['--hull-setup', '--hull-advanced-setup']):
            with self.subTest(args=args):
                result = subprocess.run(['bash', str(WRAPPER), *args],
                                        env=self.env, capture_output=True, text=True, cwd=self.workspace)
                self.assertNotEqual(result.returncode, 0)
        for args in (['--hull-setup', '--hull-help'], ['--hull-help', '--hull-setup'],
                     ['--hull-advanced-setup', '--hull-help'],
                     ['--hull-help', '--hull-advanced-setup']):
            with self.subTest(args=args):
                result = subprocess.run(['bash', str(WRAPPER), *args], env=self.env | {
                    name('NETWORK'): 'invalid'}, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0)
                self.assertIn('--hull-setup', result.stdout)
                self.assertIn('--hull-advanced-setup', result.stdout)
        self.assertFalse(self.calls())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_offline_default_keeps_help_setup_and_fixed_qualification_dispatch(self):
        # The profile's default mode applies when no protected installation exists;
        # only the ordinary launch receives setup guidance.
        cases = (
            (['--hull-setup'], 'requires an interactive terminal'),
            (['--hull-setup', '--version'], 'must be used alone'),
            (['--hull-advanced-setup'], 'requires an interactive terminal'),
            (['--hull-advanced-setup', '--version'], 'must be used alone'),
            (['--hull-setup', '--hull-advanced-setup'], 'must be used alone'),
            (['--hull-qualify'], 'qualification requires an explicit same-host Unix endpoint'),
            (['--hull-qualify', 'application'], 'must be used alone'),
            (['--hull-qualify-probe', 'application'], 'must be used alone'),
            (['--hull-qualify-probe'], 'setup required:'),
        )
        invalid = ({PROFILE.approval_bypass_env: 'invalid'} if PROFILE.approval_bypass_env
                   else {name('NETWORK_PROFILE'): 'invalid'})
        for mode in (None, ''):
            env = self.env.copy()
            if mode is not None:
                env[name('NETWORK')] = mode
            for args, message in cases:
                with self.subTest(mode=mode, args=args):
                    result = subprocess.run(['/bin/bash', str(WRAPPER), *args],
                                            cwd=self.workspace, env=env, text=True,
                                            capture_output=True, timeout=10)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(message, result.stderr)
                    self.assertEqual(result.stdout, '')
                    if args != ['--hull-qualify-probe']:
                        self.assertNotIn('setup required:', result.stderr)
            result = subprocess.run(['/bin/bash', str(WRAPPER),
                                     '--hull-setup', '--hull-advanced-setup', '--hull-qualify', '--hull-help'],
                                    cwd=self.workspace, env=env | invalid,
                                    text=True, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Session options:', result.stdout)
            self.assertIn('--hull-advanced-setup', result.stdout)
            code, output = pty_run(['/bin/bash', str(WRAPPER)],
                                   env, self.workspace, [])
            self.assertEqual(code, 1, output)
            self.assertIn('setup required:', output)
        self.assertFalse(self.calls())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_basic_pty_reuses_acknowledgement_after_failed_refresh(self):
        release = self.release()
        request = {'op': 'basic-refresh-failure', 'source': str(release)}
        command = [sys.executable, '-I', '-c', HARNESS, str(ROOT), json.dumps(request)]
        mode = 'provider' if PROFILE.auth else 'mirror'
        ack = 'Acknowledge that approved mirror'
        questions = [('Agent memory limit', ''), ('Agent CPU limit', ''),
                     ('Agent process limit', ''), ('Trust a host CA bundle', '')]
        for first in (True, False):
            answers = ([(ack, 'yes')] if first and not PROFILE.auth else []) + questions
            code, output = pty_run(command, self.env, self.workspace, answers)
            self.assertEqual(code, 19, output)
            self.assertEqual(ack in output, first and not PROFILE.auth, output)
            self.assertNotIn('Acknowledge that allowed provider hosts', output)
            self.assertIn('network: ' + mode, output)
            self.assertIn('Injected refresh failure after selecting a candidate', output)
            self.assertNotIn('Apply this installation and authorize', output)
            self.assertNotIn('Session lifetime in seconds', output)
            self.assertNotIn('Protected native installation directory', output)
            self.assertNotIn('CA bundle file', output)
            self.assertEqual((release.parent.parent / 'current').resolve(), release)
            self.assertEqual(list(release.parent.iterdir()), [release])

    def test_basic_requires_a_verified_service_without_asking_or_mutating(self):
        result, output = pty_run(['bash', str(WRAPPER), '--hull-setup'],
                                 self.env, self.workspace, [])
        self.assertEqual(result, 1, output)
        self.assertIn('No verified same-host Podman launch service', output)
        self.assertIn('--hull-advanced-setup', output)
        self.assertNotIn('Continue with unrestricted networking', output)
        self.assertFalse(self.calls())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_pty_questionnaire_before_invalid_provider_runtime_and_missing_image(self):
        env = self.env | {name('NETWORK'): 'provider', 'SETUP_TEST_MISSING': '1',
                          'SETUP_TEST_ENGINE': 'true linux false'}
        answers = self.answers() + [('Refresh prepared images', 'no'), ('Apply this installation', 'no')]
        code, output = pty_run(['bash', str(WRAPPER), '--hull-advanced-setup'], env,
                               self.workspace, answers)
        self.assertEqual(code, 1, output)
        self.assertIn('prepare/build missing image', output)
        self.assertIn('cancelled before', output)
        self.assertFalse(Path(self.value['installation']).exists())
        self.assertFalse(any(c['args'][0] in ('build', 'pull', 'tag') for c in self.calls()))

    def test_setup_plan_names_unenforced_budgets_without_a_question(self):
        rlimit = ('agent process budget enforced through the process rlimit (1024 tasks of the session user, '
                  'threads included): cgroup controller pids is not delegated')
        for controllers, kernel, notices in (
                ('[memory pids]', None, ['agent CPU budget not enforced: cgroup controller cpu']),
                ('[cpu pids]', None, ['agent memory budget not enforced: cgroup controller memory']),
                ('[cpu memory]', None, [rlimit]),
                ('[cpu memory]', '5.10.0-28-amd64', ['agent process budget not enforced: cgroup controller pids',
                                                     'kernel 5.10.0-28-amd64 counts the process rlimit per user']),
                ('[cpu memory pids]', None, []),
                ('[cpuset cpu io memory hugetlb pids rdma]', 'cgroupfs',
                 ['enforced agent budgets: none',
                  'agent memory budget not enforced: the rootless engine uses the cgroupfs cgroup manager',
                  'agent CPU budget not enforced: the rootless engine uses the cgroupfs cgroup manager',
                  'agent process budget enforced through the process rlimit (1024 tasks of the session user, '
                  'threads included): the rootless engine uses the cgroupfs cgroup manager'])):
            with self.subTest(controllers=controllers, kernel=kernel):
                env = self.env | {name('NETWORK'): 'provider', 'SETUP_TEST_MISSING': '1',
                                  'SETUP_TEST_ENGINE': 'true linux false', 'SETUP_TEST_CONTROLLERS': controllers}
                if kernel == 'cgroupfs':
                    env['SETUP_TEST_CGROUP_MANAGER'] = kernel
                elif kernel:
                    env['SETUP_TEST_KERNEL'] = kernel
                answers = self.answers() + [('Refresh prepared images', 'no'), ('Apply this installation', 'no')]
                code, output = pty_run(['bash', str(WRAPPER), '--hull-advanced-setup'], env,
                                       self.workspace, answers)
                self.assertEqual(code, 1, output)
                if kernel != 'cgroupfs':
                    self.assertIn('enforced agent budgets: ' + ', '.join(controllers[1:-1].split()), output)
                for notice in notices:
                    self.assertIn(notice, output)
                if not notices:
                    self.assertNotIn('budget not enforced', output)
                    self.assertNotIn('process rlimit', output)
                # This questionnaire selects unrestricted mode, which has no proxy.
                self.assertNotIn('proxy memory budget', output)
                self.assertNotIn('proxy process budget', output)
                self.assertIn('cancelled before', output)

    def test_setup_without_a_launch_service_offers_only_unrestricted_networking(self):
        # As in a Podman machine distribution: no socket and a failing user manager.
        (self.bin / 'systemctl').write_text('#!/bin/sh\nexit 1\n')
        runtime = str(self.base / 'wslg-runtime-dir')
        env = self.env | {'XDG_RUNTIME_DIR': runtime, 'SETUP_TEST_MISSING': '1'}
        answers = [('Protected native installation directory', self.value['installation']),
                   ('Continue with unrestricted networking', 'yes')]
        if PROFILE.auth:
            answers += [('Authentication method', PROVIDER_METHOD)]
        answers += [('State mode', 'isolated'), ('Private isolated state directory', str(self.base / 'state'))]
        if PROFILE.approval_bypass_env:
            answers += [('Enable ' + PROFILE.display_name + ' permission bypass', 'no')]
        answers += [('Use parent-directory worktree scope', 'no'), ('Agent memory limit', ''),
                    ('Agent CPU limit', ''), ('Agent process limit', ''), ('Session lifetime in seconds', ''),
                    ('Trust a host CA bundle', 'no'), ('Managed launch command path', self.value['command']),
                    ('Refresh prepared images', 'no'), ('Apply this installation', 'no')]
        code, output = pty_run(['bash', str(WRAPPER), '--hull-advanced-setup'], env, self.workspace, answers)
        self.assertEqual(code, 1, output)
        for text in ('No same-host Podman launch service answers', 'network: unrestricted', 'endpoint: local',
                     'cancelled before'):
            self.assertIn(text, output)
        for text in ('Network mode [', 'Delegate the host Podman API', 'Podman launch endpoint', runtime):
            self.assertNotIn(text, output)
        self.assertFalse(Path(self.value['installation']).exists())
        # Declining ends setup before any engine query or installation change.
        self.log.unlink(missing_ok=True)
        code, output = pty_run(['bash', str(WRAPPER), '--hull-advanced-setup'], env, self.workspace,
                               answers[:1] + [('Continue with unrestricted networking', 'no')])
        self.assertEqual(code, 1, output)
        self.assertIn('Unrestricted networking not confirmed', output)
        self.assertIn('CONTAINER_HOST', output)
        self.assertFalse(self.calls())
        self.assertFalse(Path(self.value['installation']).exists())

    def test_questionnaire_cancellation_has_no_mutation(self):
        code, output = pty_run(['bash', str(WRAPPER), '--hull-advanced-setup'],
                               self.env, self.workspace, [('Protected native installation directory', None)])
        self.assertEqual(code, 130, output)
        self.assertFalse(self.calls())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_managed_real_wrapper_applies_saved_modes_and_the_offline_default(self):
        release = self.release()
        initial = json.loads((release / 'setup.json').read_text())
        self.assertEqual(initial['schema_version'], 3)
        self.assertNotIn('podman', initial)
        self.assertNotIn('delegation_socket', initial)
        self.assertIn('engine_image', initial)
        # Saved delegation from an earlier schema stops managed launches before any engine query.
        legacy = {k: v for k, v in initial.items() if k != 'engine_image'} | {
            'schema_version': 2, 'podman': True, 'delegation_socket': 'default'}
        (release / 'setup.json').write_text(json.dumps(legacy))
        self.log.unlink(missing_ok=True)
        result = subprocess.run([str(Path(self.value['command'])), '--version'], cwd=self.workspace,
                                env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('invalid or unsafe managed configuration', result.stderr)
        self.assertIn('--hull-setup', result.stderr)
        self.assertFalse(self.calls())
        (release / 'setup.json').write_text(json.dumps(initial))
        command = Path(self.value['command'])
        # Only the presence of the guard manifest is checked before the engine;
        # the shared helper validates the installation later.
        (release / 'network/bin').mkdir(mode=0o700, exist_ok=True)
        (release / 'network/bin/guard.sha256').write_text('c' * 64 + '\n')
        modes = ('offline', 'mirror', 'audited', 'unrestricted') + (('provider',) if PROFILE.auth else ())
        overrides = (None, '', 'unrestricted', 'invalid') + (() if PROFILE.auth else ('provider',))
        for mode in modes:
            saved = self.value | {'network': mode,
                                  'auth': 'none' if mode in ('offline', 'mirror') else PROVIDER_METHOD,
                                  'endpoint': 'default' if mode != 'unrestricted' else 'local',
                                  'state_dir': str(self.base / 'state'),
                                  'runtime_dir': str(self.base / 'egress'),
                                  'proxy_image': 'sha256:' + 'b' * 64}
            (release / 'setup.json').write_text(json.dumps(saved))
            for override in overrides:
                with self.subTest(saved_mode=mode, override=override):
                    self.log.unlink(missing_ok=True)
                    env = self.env | {'SETUP_TEST_FAIL': 'query'}
                    if override is not None:
                        env[name('NETWORK')] = override
                    result = subprocess.run([str(command), '--version'], cwd=self.workspace,
                                            env=env, capture_output=True, text=True, timeout=10)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertEqual(result.stdout, '')
                    if (override == '' and PROFILE.default_mode == 'provider'
                            and mode in ('offline', 'mirror')):
                        # The empty override selects the default mode, never the saved mode;
                        # saved offline and mirror modes have no provider settings.
                        self.assertIn('setup required: provider sessions', result.stderr)
                        self.assertFalse(self.calls())
                    elif override == 'provider' and not PROFILE.auth:
                        self.assertIn('invalid or unsafe managed configuration', result.stderr)
                        self.assertFalse(self.calls())
                    elif override == 'invalid':
                        allowed = ('offline, mirror, audited, provider, or unrestricted' if PROFILE.auth
                                   else 'offline, mirror, audited or unrestricted')
                        self.assertIn(allowed, result.stderr)
                        self.assertFalse(self.calls())
                    else:
                        # Deliberately fail the first engine query: reaching it
                        # proves admission without faking restricted readiness.
                        self.assertIn('cannot query Podman', result.stderr)
                        self.assertEqual(len(self.calls()), 1)
                        self.assertEqual(self.calls()[0]['args'][0], 'info')
                        endpoint = self.calls()[0]['endpoint']
                        self.assertEqual(bool(endpoint), mode != 'unrestricted')
                    self.assertFalse((self.base / 'state').exists())
                    self.assertFalse((self.home / CONFIG_HOME).exists())
        # Without the guard manifest the default mode gives setup guidance.
        (release / 'network/bin/guard.sha256').unlink()
        self.log.unlink(missing_ok=True)
        result = subprocess.run([str(command), '--version'], cwd=self.workspace, env=self.env | {name('NETWORK'): ''},
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertIn('setup required: ' + PROFILE.default_mode + ' sessions need a protected installation',
                      result.stderr)
        self.assertFalse(self.calls())

    def test_managed_help_bypasses_corrupt_json_python_and_podman(self):
        release = self.release()
        command = Path(self.value['command'])
        (release / 'setup.json').write_text('invalid preferences')
        help_bin = self.base / 'help-bin'
        help_bin.mkdir()
        (help_bin / 'cat').symlink_to(shutil.which('cat'))
        for option in ('--hull-setup', '--hull-advanced-setup'):
            with self.subTest(option=option):
                result = subprocess.run(['/bin/bash', str(command), option, '--hull-help'],
                                        env={'PATH': str(help_bin), 'HOME': str(self.home)},
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('--hull-setup', result.stdout)
                self.assertIn('--hull-advanced-setup', result.stdout)
        self.assertFalse(self.calls())

    def test_managed_rerun_reviews_saved_defaults_without_inheriting_launch_values(self):
        release = self.release()
        command = Path(self.value['command'])
        for mode in ('unrestricted', 'offline'):
            with self.subTest(mode=mode):
                saved = self.value | {'network': mode, 'auth': 'none' if mode == 'offline' else PROVIDER_METHOD,
                                      'endpoint': 'default' if mode == 'offline' else 'local'}
                (release / 'setup.json').write_text(json.dumps(saved))
                code, output = pty_run([str(command), '--hull-advanced-setup'],
                                       self.env | {name('NETWORK'): 'invalid'}, self.workspace,
                                       [('Protected native installation directory', ''), ('Network mode', PTY_EOF)])
                self.assertEqual(code, 130, output)
                self.assertIn('Network mode [' + mode + ']', output)
        self.assertFalse(self.calls())


if __name__ == '__main__':
    unittest.main()
