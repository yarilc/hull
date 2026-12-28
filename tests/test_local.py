"""Global local endpoint store, command and banner with synthetic inputs."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
import unittest.mock

from sandbox_profile import ROOT, env as setting, test_setting

sys.path.insert(0, str(ROOT / 'setup'))
sys.path.insert(0, str(ROOT / 'network'))
import common  # noqa: E402
from common import SetupError  # noqa: E402
import local  # noqa: E402
import local_endpoints  # noqa: E402
from local_endpoints import entry  # noqa: E402
from policy import PolicyError  # noqa: E402


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=test_setting('TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.project = self.base / 'work' / 'project'
        self.project.mkdir(parents=True)
        self.state = self.base / 'state'
        self.state.mkdir()
        self.env = {'HOME': str(self.base / 'home'), 'XDG_DATA_HOME': str(self.base / 'data'),
                    setting('STATE_DIR'): str(self.state)}
        self.store = local.store_path(self.env)
        previous = Path.cwd()
        os.chdir(self.project)
        self.addCleanup(os.chdir, previous)

    def run_command(self, *args):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(local.main(list(args), self.env), 0)
        return output.getvalue()

    def launch(self, operation, writable=None):
        with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as error:
            self.assertEqual(local.main([operation, '--writable', str(writable or self.project)], self.env), 0)
        return output.getvalue(), error.getvalue()

    def stored_path(self):
        return self.store / 'endpoints.json'

    def test_store_location_follows_the_host_root(self):
        self.assertEqual(self.store, self.base / 'data' / 'hull-local')
        self.assertEqual(local.store_path({'HOME': '/home/u'}), Path('/home/u/.local/share/hull-local'))
        self.assertEqual(local.store_path({'HOME': '/home/u', 'XDG_DATA_HOME': '/data'}),
                         Path('/data/hull-local'))
        self.assertEqual(local.store_path({'HOME': '/home/u', 'XDG_DATA_HOME': 'relative'}),
                         Path('/home/u/.local/share/hull-local'))
        self.assertEqual(local.store_path({'HOME': '/home/u', 'WRAPPER_HOST_SANDBOX_DIR': '/Users/u/.config/hull'}),
                         Path('/Users/u/.config/hull/shared/local'))

    def test_host_backed_store_is_never_a_writable_shared_directory(self):
        host_root = self.base / 'host-root'
        for path in (host_root / 'shared' / 'local', host_root / 'shared' / 'local' / 'nested', host_root / 'shared'):
            with self.subTest(path=path):
                self.assertFalse(common.allowed_host_sandbox_mount(path, host_root, is_shared_dir=True))
        self.assertTrue(common.allowed_host_sandbox_mount(host_root / 'shared' / 'localx', host_root,
                                                          is_shared_dir=True))
        self.assertFalse(common.allowed_host_sandbox_mount(
            '/mnt/C/Users/me/.config/hull/shared/Local', '/mnt/c/Users/me/.config/hull', is_shared_dir=True))

    def test_add_lists_endpoint_and_list_and_remove_with_disclosure(self):
        output = self.run_command('add', 'http://192.168.1.50:11434')
        stored = entry('http://192.168.1.50:11434')
        self.assertIn(f"Local endpoint {stored['id']} http://192.168.1.50:11434 admits http traffic", output)
        self.assertIn('two-way channel to everything the service on that host and port serves', output)
        self.assertIn('from every project and wrapper on this machine', output)
        self.assertIn('unencrypted and is not inspected beyond its request head', output)
        self.assertEqual(self.store.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.stored_path().stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(self.stored_path().read_text()),
                         {'schema': 1, 'endpoints': [stored]})
        listing = self.run_command('list')
        self.assertIn(f"{stored['id']}\thttp\thttp://192.168.1.50:11434\n", listing)
        self.assertIn('unencrypted and is not inspected beyond its request head', listing)
        self.assertIn('two-way channel to everything the service on that host and port serves', listing)
        self.assertIn(f"Removed local endpoint {stored['id']}", self.run_command('remove', stored['id']))
        self.assertIn('No local endpoints are declared.', self.run_command('list'))
        self.assertFalse(self.stored_path().exists())
        with self.assertRaisesRegex(SetupError, 'No local endpoint'):
            self.run_command('remove', stored['id'])

    def test_https_disclosure_names_trust_host_ca(self):
        output = self.run_command('add', 'https://Host.Containers.Internal.:8443/')
        stored = entry('https://host.containers.internal:8443')
        self.assertIn(f"Local endpoint {stored['id']} https://host.containers.internal:8443 admits https", output)
        self.assertIn('private or self-signed HTTPS certificate must be trusted through TRUST_HOST_CA', output)
        self.assertIn('certificate verification is never skipped', output)
        listing = self.run_command('list')
        self.assertIn(f"{stored['id']}\thttps\thttps://host.containers.internal:8443\n", listing)
        self.assertIn('TRUST_HOST_CA', listing)

    def test_add_prints_before_storing(self):
        printed = []
        write = local.write

        def recording(*args, **kwargs):
            printed.append(output.getvalue())
            return write(*args, **kwargs)

        with redirect_stdout(io.StringIO()) as output, unittest.mock.patch.object(local, 'write', recording):
            self.assertEqual(local.main(['add', 'http://192.168.1.50:11434'], self.env), 0)
        [before] = printed
        self.assertIn('http://192.168.1.50:11434', before)
        self.assertIn(entry('http://192.168.1.50:11434')['id'], before)
        self.assertIn('unencrypted and is not inspected', before)
        self.assertNotIn('Added local endpoint', before)

    def test_duplicate_other_scheme_and_store_limit_refusals(self):
        self.run_command('add', 'http://llm.lan:8000')
        with self.assertRaisesRegex(SetupError, 'already stored'):
            self.run_command('add', 'HTTP://LLM.LAN:8000/')
        with self.assertRaisesRegex(SetupError, 'one scheme'):
            self.run_command('add', 'https://llm.lan:8000')
        self.assertEqual(len(json.loads(self.stored_path().read_text())['endpoints']), 1)

    def test_store_limit_accepts_64_and_refuses_the_65th(self):
        endpoints = [entry(f'http://10.0.0.{index + 1}:8000') for index in range(64)]
        self.store.mkdir(mode=0o700, parents=True)
        local.write(self.store, {'schema': 1, 'endpoints': endpoints}, env=self.env)
        with self.assertRaisesRegex(SetupError, 'at most 64'):
            self.run_command('add', 'http://10.0.1.1:8000')
        self.assertEqual(len(json.loads(self.stored_path().read_text())['endpoints']), 64)

    def test_invalid_rule_stores_nothing(self):
        for endpoint in ('http://192.168.1.50', 'http://user@192.168.1.50:80', 'http://*.lan:80',
                         'http://127.0.0.1:80', 'http://8.8.8.8:80', 'ftp://192.168.1.50:80'):
            with self.subTest(endpoint=endpoint), self.assertRaises(PolicyError):
                self.run_command('add', endpoint)
        self.assertFalse(self.store.exists())

    def test_usage_errors_name_help(self):
        for args in ((), ('add',), ('remove', 'BAD'), ('remove',), ('list', 'x'), ('unknown',),
                     ('add', '--help'), ('remove', 'deadbeef', 'extra')):
            with self.subTest(args=args), self.assertRaisesRegex(SetupError, 'usage: --hull-local.*help'):
                self.run_command(*args)

    def test_unsafe_store_and_file_are_refused_without_repair(self):
        self.run_command('add', 'http://192.168.1.50:11434')
        stored = self.stored_path()
        stored.chmod(0o644)
        with self.assertRaisesRegex(SetupError, 'group/other access'):
            self.run_command('add', 'http://192.168.1.51:11434')
        with self.assertRaisesRegex(SetupError, 'group/other access'):
            self.launch('snapshot')
        self.assertEqual(stored.stat().st_mode & 0o777, 0o644)
        stored.chmod(0o600)
        self.store.chmod(0o755)
        with self.assertRaisesRegex(SetupError, 'Private caller-owned directory'):
            self.run_command('list')
        self.assertEqual(self.store.stat().st_mode & 0o777, 0o755)
        self.store.chmod(0o700)
        target = self.base / 'elsewhere.json'
        stored.rename(target)
        stored.symlink_to(target)
        for call in (lambda: self.run_command('add', 'http://192.168.1.51:11434'),
                     lambda: self.run_command('list'),
                     lambda: self.launch('snapshot'),
                     lambda: self.launch('count')):
            with self.assertRaisesRegex(SetupError, 'symbolic link'):
                call()
        stored.unlink()
        os.link(target, stored)
        with self.assertRaisesRegex(SetupError, 'single link'):
            self.launch('count')
        stored.unlink()
        stored.write_text('{"schema":1,"endpoints":[]}')
        stored.chmod(0o600)
        os.link(stored, self.base / 'extra-link')
        with self.assertRaisesRegex(SetupError, 'single link'):
            self.run_command('list')

    def test_unsafe_file_errors_name_the_path(self):
        self.run_command('add', 'http://192.168.1.50:11434')
        stored = self.stored_path()
        stored.chmod(0o666)
        with self.assertRaisesRegex(SetupError, str(stored)):
            self.run_command('list')
        stored.chmod(0o600)
        stored.write_text('x' * (local.MAX_FILE + 1))
        with self.assertRaisesRegex(SetupError, str(stored)):
            self.launch('snapshot')

    def test_symlinked_store_is_refused(self):
        real = self.base / 'real-store'
        real.mkdir(mode=0o700)
        self.store.parent.mkdir(parents=True)
        self.store.symlink_to(real)
        with self.assertRaisesRegex(SetupError, 'symbolic link'):
            self.run_command('add', 'http://192.168.1.50:11434')
        self.assertEqual(list(real.iterdir()), [])

    def test_store_inside_a_writable_mount_is_refused(self):
        self.env['XDG_DATA_HOME'] = str(self.project)
        with self.assertRaisesRegex(SetupError, 'writable workspace or state'):
            self.run_command('add', 'http://192.168.1.50:11434')
        self.assertFalse(local.store_path(self.env).exists())

    def test_tampered_file_is_refused(self):
        self.run_command('add', 'http://192.168.1.50:11434')
        stored = self.stored_path()
        value = json.loads(stored.read_text())
        value['endpoints'][0]['url'] = 'http://192.168.1.51:11434'
        stored.write_text(json.dumps(value))
        with self.assertRaisesRegex(SetupError, 'does not match its endpoint'):
            self.launch('snapshot')
        value = json.loads(stored.read_text())
        value['endpoints'][0]['url'] = 'http://192.168.1.50:11434'
        value['endpoints'][0]['id'] = '00000000'
        stored.write_text(json.dumps(value))
        with self.assertRaisesRegex(SetupError, 'does not match its endpoint'):
            self.launch('count')

    def test_snapshot_banner_and_count_for_launches(self):
        output, error = self.launch('snapshot')
        self.assertEqual(json.loads(output), {'schema': 1, 'endpoints': []})
        self.assertIn('local endpoints: none', error)
        self.assertIn('--hull-local add', error)
        self.assertEqual(self.launch('count')[0], '0\n')
        self.run_command('add', 'http://192.168.1.50:11434')
        self.run_command('add', 'https://llm.lan:8443')
        output, error = self.launch('snapshot')
        snapshot = local_endpoints.snapshot(json.loads(output))
        self.assertEqual(json.loads(output), snapshot)
        self.assertEqual([item['url'] for item in snapshot['endpoints']],
                         ['http://192.168.1.50:11434', 'https://llm.lan:8443'])
        self.assertIn('local endpoints (2):', error)
        self.assertIn('http://192.168.1.50:11434', error)
        self.assertIn('https://llm.lan:8443', error)
        self.assertIn('unencrypted and is not inspected beyond its request head', error)
        self.assertIn('private or self-signed HTTPS certificate must be trusted through TRUST_HOST_CA', error)
        self.assertEqual(self.launch('count')[0], '2\n')

    def test_write_removes_file_when_empty(self):
        self.store.mkdir(mode=0o700, parents=True)
        local.write(self.store, {'schema': 1, 'endpoints': [entry('http://192.168.1.50:11434')]}, env=self.env)
        self.assertTrue(self.stored_path().is_file())
        local.write(self.store, {'schema': 1, 'endpoints': []}, env=self.env)
        self.assertFalse(self.stored_path().exists())


if __name__ == '__main__':
    unittest.main()
