"""Shared local endpoint validation: grammar, address class and snapshots."""

from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'network'))
import local_endpoints as le  # noqa: E402
import mirror_policy  # noqa: E402
from policy import PolicyError  # noqa: E402


class EndpointGrammarTests(unittest.TestCase):
    def test_accepted_forms_are_normalized(self):
        cases = {
            'https://Host.Containers.Internal.:8443/': 'https://host.containers.internal:8443',
            'http://10.0.2.2:8000': 'http://10.0.2.2:8000',
            'https://[fd12:3456::7]:8443': 'https://[fd12:3456::7]:8443',
            'HTTP://Example.LAN:80/': 'http://example.lan:80',
            'https://[FD12:0:0::7]:443': 'https://[fd12::7]:443',
        }
        for text, normalized in cases.items():
            with self.subTest(text=text):
                self.assertEqual(le.endpoint(text), normalized)

    def test_entry_id_uses_the_acl_id_format(self):
        entry = le.entry('http://192.168.1.50:11434')
        self.assertEqual(entry['url'], 'http://192.168.1.50:11434')
        self.assertEqual(entry['id'], mirror_policy.acl_id('local:http://192.168.1.50:11434'))
        self.assertRegex(entry['id'], r'^[a-f0-9]{8}$')
        self.assertEqual(le.entry('HTTP://192.168.1.50:11434/'), entry)

    def test_refused_forms_name_the_violated_rule(self):
        cases = {
            '192.168.1.50:11434': 'http:// or https://',
            'ftp://192.168.1.50:11434': 'scheme must be http or https',
            'http://192.168.1.50': 'explicit port',
            'http://user@192.168.1.50:11434': r'userinfo',
            'http://user:secret@192.168.1.50:11434': r'userinfo',
            'http://*.lan:11434': 'wildcard',
            'http://192.168.1.0/24': 'CIDR',
            'http://192.168.1.50:11434/v1/models': 'path',
            'http://192.168.1.50:11434?x=1': 'query',
            'http://192.168.1.50:11434#top': 'fragment',
            'http://nas:11434': 'at least two labels',
            'http://localhost:11434': 'localhost',
            'http://api.localhost:11434': '.localhost',
            'http://127.1:11434': 'canonical dotted-quad',
            'http://0x7f.1:11434': 'numeric',
            'http://3232235777:11434': 'canonical dotted-quad',
            'http://[fe80::1%25eth0]:11434': 'zone',
            'http://fd12::7:8443': 'bracketed',
            'http://[192.168.1.50]:11434': 'IPv6',
            'http://192.168.1.50:011434': 'without a leading zero',
            'http://192.168.1.50:0': '1 to 65535',
            'http://192.168.1.50:65536': '1 to 65535',
            'http://example.lan:80\\api': 'backslash',
            'http://example.lan:80/a b': 'whitespace',
            '': 'http:// or https://',
            'http://café.lan:80': 'ASCII',
        }
        for text, message in cases.items():
            with self.subTest(text=text), self.assertRaisesRegex(PolicyError, message):
                le.endpoint(text)

    def test_forbidden_literals_name_the_forbidden_kind(self):
        cases = {
            'http://127.0.0.1:11434': 'loopback',
            'http://[::1]:11434': 'loopback',
            'http://0.0.0.0:80': 'unspecified',
            'http://[::]:80': 'unspecified',
            'http://169.254.169.254:80': 'cloud metadata',
            'http://169.254.170.2:80': 'cloud metadata',
            'http://169.254.170.23:80': 'cloud metadata',
            'http://100.100.100.200:80': 'cloud metadata',
            'http://[fd00:ec2::254]:80': 'cloud metadata',
            'http://[fd00:ec2::23]:80': 'cloud metadata',
            'http://224.0.0.1:80': 'multicast',
            'http://[ff02::1]:80': 'multicast',
            'http://[::ffff:10.0.0.1]:80': 'IPv4-mapped',
            'http://[fe80::1]:80': 'IPv6 link-local',
            'http://8.8.8.8:80': 'public',
            'http://[2001:4860:4860::8888]:80': 'public',
            'http://240.0.0.1:80': 'reserved',
        }
        for text, kind in cases.items():
            with self.subTest(text=text), self.assertRaisesRegex(PolicyError, kind):
                le.endpoint(text)

    def test_literal_distinguishes_ip_literals_from_names(self):
        for host in ('192.168.1.50', '10.0.2.2', 'fd12::7', '::ffff:10.0.0.1'):
            self.assertTrue(le.literal(host), host)
        for host in ('example.lan', '127.1', '0x7f.1', '192.168.1.50.', 'fd12::7%eth0',
                     '[fd12::7]', '', None):
            self.assertFalse(le.literal(host), host)

    def test_local_address_allowlist_and_metadata_exclusions(self):
        allowed = (
            '10.0.0.1', '10.255.255.255', '172.16.0.1', '172.31.255.255',
            '192.168.0.1', '192.168.255.255', '100.64.0.1', '100.127.255.254',
            '169.254.0.1', '169.254.1.2', '169.254.255.255',
            'fc00::1', 'fd00::1', 'fd12:3456::7',
        )
        for address in allowed:
            self.assertTrue(le.local_address(address), address)
        refused = (
            '127.0.0.1', '127.255.255.255', '::1', '0.0.0.0', '::', '224.0.0.1', 'ff02::1',
            '240.0.0.1', '255.255.255.255', '::ffff:10.0.0.1', 'fe80::1', 'fec0::1',
            '192.0.2.1', '198.18.0.1', '198.51.100.1', '203.0.113.1', '8.8.8.8',
            '2001:4860:4860::8888', '172.15.255.255', '172.32.0.1', '192.167.255.255',
            '100.63.255.255', '100.128.0.1', '169.253.255.255', 'fb00::1', 'fe00::1',
            '169.254.169.254', '169.254.170.2', '169.254.170.23', '100.100.100.200',
            'fd00:ec2::254', 'fd00:ec2::23', 'fd00::1%eth0', 'not-an-address',
        )
        for address in refused:
            self.assertFalse(le.local_address(address), address)

    def test_snapshot_rejects_tampering(self):
        first, second = le.entry('http://192.168.1.50:11434'), le.entry('https://llm.lan:8443')
        value = {'schema': 1, 'endpoints': [first, second]}
        self.assertEqual(le.snapshot(value), value)
        self.assertEqual(le.snapshot({'schema': 1, 'endpoints': []}), {'schema': 1, 'endpoints': []})

    def test_snapshot_tampering_cases_are_refused(self):
        first, second = le.entry('http://192.168.1.50:11434'), le.entry('https://llm.lan:8443')
        sixty_five = [le.entry(f'http://10.0.{index // 250}.{index % 250 + 1}:8000')
                      for index in range(65)]
        other_scheme = le.entry('https://192.168.1.50:11434')
        cases = (
            {'schema': 1},
            {'schema': 2, 'endpoints': []},
            {'schema': 1, 'endpoints': [], 'extra': 1},
            {'schema': True, 'endpoints': []},
            {'schema': 1, 'endpoints': {}},
            {'schema': 1, 'endpoints': sixty_five},
            {'schema': 1, 'endpoints': [dict(first, id='00000000')]},
            {'schema': 1, 'endpoints': [dict(first, url='http://192.168.1.50:11435')]},
            {'schema': 1, 'endpoints': [dict(first, url='HTTP://192.168.1.50:11434')]},
            {'schema': 1, 'endpoints': [dict(first, extra=True)]},
            {'schema': 1, 'endpoints': [{'url': first['url']}]},
            {'schema': 1, 'endpoints': [first, first]},
            {'schema': 1, 'endpoints': [first, other_scheme]},
        )
        for value in cases:
            with self.subTest(value=str(value)[:80]), self.assertRaises(PolicyError):
                le.snapshot(value)

    def test_decode_is_bounded_and_refuses_duplicate_keys(self):
        self.assertEqual(le.decode(b'{"schema":1,"endpoints":[]}'), {'schema': 1, 'endpoints': []})
        for data in (b'{"schema":1,"schema":1,"endpoints":[]}', b'not json'):
            with self.subTest(data=data), self.assertRaises(PolicyError):
                le.decode(data)
        with self.assertRaises(PolicyError):
            le.snapshot(le.decode(b'[]'))
        with self.assertRaisesRegex(PolicyError, 'size limit'):
            le.decode(b'x' * (le.MAX_SNAPSHOT + 1))

    def test_snapshot_at_capacity_fits_the_decode_limit(self):
        entries = [le.entry(f'http://h{index:02d}.example.lan:11434') for index in range(le.MAX_ENDPOINTS)]
        value = {'schema': 1, 'endpoints': entries}
        data = ('{"schema":1,"endpoints":[' + ','.join(
            '{"id":"%s","url":"%s"}' % (item['id'], item['url']) for item in entries) + ']}').encode()
        self.assertLessEqual(len(data), le.MAX_SNAPSHOT)
        self.assertTrue(re.search(rb'"id":"[a-f0-9]{8}"', data))
        self.assertEqual(le.snapshot(le.decode(data)), value)


if __name__ == '__main__':
    unittest.main()
