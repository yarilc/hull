"""Host regressions for shared runtime fixture entry points and cleanup."""
import json
import os
import pty
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from runtime_process import cleanup_process, wait_marker, qualify_then_start, shell_command, write_fault_shim, NO_ENGINE_PROGRAM


class RuntimeProcessTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory(dir=os.environ.get('HULL_TEST_TMPDIR'))
        self.addCleanup(holder.cleanup)
        self.base = Path(holder.name)

    def process(self, command, **kwargs):
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, **kwargs)
        self.addCleanup(cleanup_process, process, .1)
        return process

    def assert_clean(self, process):
        cleanup_process(process, .1)
        cleanup_process(process, .1)
        self.assertIsNotNone(process.poll())
        self.assertTrue(all(pipe.closed for pipe in (process.stdin, process.stdout, process.stderr)))

    def test_completed_and_early_exit_cleanup(self):
        for program in ('echo READY', 'echo diagnostic >&2; exit 9'):
            with self.subTest(program=program):
                process = self.process(['bash', '-c', program])
                process.wait(timeout=5)
                self.assert_clean(process)

    def test_failed_marker_and_timeout_cleanup(self):
        for program in ('echo WRONG; read -r _', 'printf partial; read -r _', 'exit 9'):
            with self.subTest(program=program):
                process = self.process(['bash', '-c', program])
                with self.assertRaises(AssertionError):
                    wait_marker(self, process, 'READY', .1)
                self.assert_clean(process)
        process = self.process(['bash', '-c', 'trap "" TERM; echo READY; read -r _; while :; do :; done'])
        wait_marker(self, process, 'READY', 5)
        self.assert_clean(process)
        self.assertEqual(process.returncode, -9)

    def test_disabled_engine_handshake(self):
        env = {key: value for key, value in os.environ.items() if key not in ('CONTAINER_HOST', 'DOCKER_HOST')}
        old = self.process(['bash'], env=env)
        old.stdin.write(NO_ENGINE_PROGRAM)
        old.stdin.flush()
        wait_marker(self, old, 'NO_ENGINE_READY', 5)
        stdout, stderr = old.communicate('\n', timeout=5)
        self.assertNotIn('NO_ENGINE_OK', stdout)
        self.assertEqual(old.returncode, 0, stderr)
        new = self.process(['bash', '-c', NO_ENGINE_PROGRAM, 'bash'], env=env)
        wait_marker(self, new, 'NO_ENGINE_READY', 5)
        stdout, stderr = new.communicate('\n', timeout=5)
        self.assertEqual(new.returncode, 0, stderr)
        self.assertEqual(stdout, 'NO_ENGINE_OK\n')
        self.assert_clean(new)

    def test_explicit_shell_command_for_both_profiles(self):
        for profile in ('shell', 'agent'):
            wrapper = self.base / profile
            log = self.base / (profile + '.argv')
            fallback = 'exec bash "$@"' if profile == 'shell' else 'exit 99'
            wrapper.write_text('#!/bin/bash\nprintf "%s\\n" "$1" "$2" > "$ARG_LOG"\n'
                               'if [[ $1 == --hull-shell ]]; then shift; exec bash "$@"; fi\n' + fallback + '\n')
            wrapper.chmod(0o700)
            env = os.environ | {'ARG_LOG': str(log)}
            args = ('space value', '', '--help')
            command = shell_command(wrapper, 'printf "[%s]" "$@"; exit 37', *args)
            result = subprocess.run(command, env=env, input='synthetic stdin', capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 37, result.stderr)
            self.assertEqual(result.stdout, ''.join(f'[{arg}]' for arg in args))
            self.assertEqual(log.read_text().splitlines(), ['--hull-shell', '-c'])
            master, slave = pty.openpty()
            try:
                command = shell_command(wrapper, 'test -t 0 || exit 98; printf "[%s]" "$@"; exit 37', '--tty-probe')
                result = subprocess.run(command, env=env, stdin=slave, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 37, result.stderr)
                self.assertEqual(result.stdout, '[--tty-probe]')
                self.assertEqual(log.read_text().splitlines(), ['--hull-shell', '-c'])
            finally:
                os.close(slave)
                os.close(master)

    def test_qualification_precedes_shell_and_failure_prevents_launch(self):
        wrapper = self.base / 'wrapper'
        log = self.base / 'commands'
        wrapper.write_text('#!/bin/bash\nprintf "%s %s\\n" "$1" "$IDENTITY" >> "$LOG"\n'
                           'if [[ $1 == --hull-qualify ]]; then exit "$STATUS"; fi\ncat\n')
        env = os.environ | {'LOG': str(log), 'IDENTITY': 'sha256:fixture', 'STATUS': '17'}
        with self.assertRaises(AssertionError):
            qualify_then_start(self, wrapper, self.base, env)
        self.assertEqual(log.read_text().splitlines(), ['--hull-qualify sha256:fixture'])
        process = qualify_then_start(self, wrapper, self.base, env | {'STATUS': '0'})
        stdout, stderr = process.communicate('payload\n', timeout=5)
        self.assertEqual(process.returncode, 0, stderr)
        self.assertEqual(stdout, 'payload\n')
        self.assertEqual(log.read_text().splitlines(), ['--hull-qualify sha256:fixture'] * 2 + ['--hull-shell sha256:fixture'])

    def test_fault_shims_pass_sanitized_commands_and_scope_injections(self):
        real = self.base / 'real-podman'
        real.write_text('#!' + sys.executable + '\nimport json,sys\n'
                        'print("session.owned" if sys.argv[1]=="inspect" else json.dumps(sys.argv[1:]))\n')
        real.chmod(0o700)
        runtime = self.base / 'runtime'
        session = runtime / 'session.owned'
        (session / 'transport').mkdir(parents=True)
        (session / 'proxy.id').write_text('owned')
        ready = session / 'transport/ready'
        identity = 'policy guard=digest mux=4 tls=revision'
        ready.write_text(identity)
        shim = self.base / 'podman'
        marker = self.base / 'marker'
        env = {'PATH': os.environ['PATH']}
        owned = ['create', '--cidfile', str(session / 'proxy.cid'), '--label', 'role=owned']
        foreign = ['create', '--cidfile', str(self.base / 'foreign.cid'), '--label', 'role=foreign']
        controls = {'NETWORK_ROLE': 'role', 'NETWORK_PHASE': 'before', 'NETWORK_MARKER': str(marker),
                    'NETWORK_INJECTED_BIND': str(self.base), 'NETWORK_READY_CASE': 'protocol'}
        for fault in ('creation', 'bootstrap', 'stalled', 'readiness'):
            with self.subTest(fault=fault):
                with patch('runtime_process.shutil.which', return_value=str(real)):
                    write_fault_shim(shim, fault, runtime, protocol=4)
                for args in (['info'], owned, ['start', 'owned'], ['rm', 'owned']):
                    result = subprocess.run([str(shim), *args], env=env, capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), args)
                for args in (foreign, ['start', 'foreign'], ['rm', 'foreign']):
                    result = subprocess.run([str(shim), *args], env=env | controls, capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), args)
                if fault == 'creation':
                    result = subprocess.run([str(shim), *owned], env=env | controls, capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, 17)
                    result = subprocess.run([str(shim), *owned], env=env | controls | {'NETWORK_PHASE': 'after'},
                                            capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, 17)
                    self.assertEqual(marker.read_text(), 'created')
                    marker.unlink()
                    process = self.process([str(shim), *owned], env=env | controls | {'NETWORK_PHASE': 'interrupt'})
                    deadline = time.monotonic() + 5
                    while not marker.exists() and process.poll() is None and time.monotonic() < deadline:
                        time.sleep(.01)
                    self.assertEqual(marker.read_text(), 'created')
                    self.assertIsNone(process.poll())
                    self.assert_clean(process)
                elif fault == 'bootstrap':
                    result = subprocess.run([str(shim), *owned], env=env | controls, capture_output=True, text=True, timeout=5)
                    self.assertEqual(json.loads(result.stdout), ['create', '--volume', str(self.base) + ':/tmp/untrusted-nested:rw', *owned[1:]])
                elif fault == 'readiness':
                    for case, expected in (
                            ('tls', 'policy guard=digest mux=4'),
                            ('guard', 'policy guard=wrongdigest mux=4 tls=revision'),
                            ('protocol', 'policy guard=digest mux=3 tls=revision'),
                            ('policy', 'wrong-policy ' + identity)):
                        ready.write_text(identity)
                        result = subprocess.run([str(shim), 'start', 'owned'], env=env | controls | {'NETWORK_READY_CASE': case},
                                                capture_output=True, text=True, timeout=5)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(ready.read_text(), expected)
                else:
                    process = self.process([str(shim), 'rm', 'owned'], env=env | controls)
                    with self.assertRaises(subprocess.TimeoutExpired):
                        process.wait(timeout=.5)
                    self.assert_clean(process)
