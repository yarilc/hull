"""Trusted plain-HTTP forward path: validation, framing, streaming and records."""

import asyncio
import json
from pathlib import Path
import socket
import sys
import tempfile
import time
import tracemalloc
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'network'))
import local_endpoints  # noqa: E402
import mux  # noqa: E402
import proxy  # noqa: E402
import relay  # noqa: E402


class Audit:
    def __init__(self):
        self.requests = []
        self.denials = []
        self.records = []

    def request(self, *args, **kwargs):
        self.requests.append((args, kwargs))

    def denied(self, kind, reason, host='', port=0):
        self.denials.append((kind, reason, host, port))

    def record(self, *args):
        self.records.append(args)


class ForwardHarness(unittest.IsolatedAsyncioTestCase):
    ENDPOINTS = ('http://llm.lan:11434', 'https://secure.lan:8443', 'http://192.168.1.50:11434',
                 'http://[fd12:3456::7]:8443')

    async def asyncSetUp(self):
        asyncio.get_running_loop().set_debug(False)
        self.scripts = []
        self.connections = []
        self.received = []
        self.upstream_heads = []
        self.upstream_bodies = []
        self.audit = Audit()
        self.upstream = await asyncio.start_server(self.endpoint, '127.0.0.1', 0)
        self.upstream_port = self.upstream.sockets[0].getsockname()[1]
        self.endpoint_entries = [local_endpoints.entry(url) for url in self.ENDPOINTS]
        self.instance = proxy.Proxy({'destinations': []}, self.audit, local=self.endpoint_entries)
        self.resolved = []
        self.resolver_patch = patch('proxy.resolve', side_effect=self.resolve)
        self.resolver_patch.start()
        self.server = await asyncio.start_server(self.instance.handle, '127.0.0.1', 0)
        reader, writer = await asyncio.open_connection('127.0.0.1', self.server.sockets[0].getsockname()[1])
        self.channel = await mux.Channel(reader, writer).start()
        self.relay = await asyncio.start_server(relay.Relay(self.channel).handle, '127.0.0.1', 0)
        self.clients = []

    def resolve(self, host, port, exception=None, local=False):
        self.resolved.append((host, port, exception, local))
        return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, ('127.0.0.1', self.upstream_port))]

    async def asyncTearDown(self):
        self.resolver_patch.stop()
        for writer in self.clients:
            if not writer.is_closing():
                writer.close()
        for writer in self.connections:
            if not writer.is_closing():
                writer.close()
        await self.channel.close()
        for server in (self.relay, self.server, self.upstream):
            server.close()
        for server in (self.relay, self.server, self.upstream):
            await server.wait_closed()
        await asyncio.sleep(.01)

    async def endpoint(self, reader, writer, data=None):
        if data is None:
            data = bytearray()
        self.connections.append(writer)
        self.received.append(data)
        script = self.scripts.pop(0) if self.scripts else self.default_endpoint
        try:
            await script(reader, writer, data)
        except (OSError, asyncio.IncompleteReadError):
            pass
        finally:
            writer.close()

    async def default_endpoint(self, reader, writer, data):
        while b'\r\n\r\n' not in data:
            part = await reader.read(4096)
            if not part:
                return
            data.extend(part)
        await self.respond(writer, b'ok')

    async def respond(self, writer, body=b'ok', status=b'200 OK', extra=b''):
        writer.write(b'HTTP/1.1 ' + status + b'\r\nContent-Length: ' + str(len(body)).encode()
                     + b'\r\nConnection: close\r\n' + extra + b'\r\n' + body)
        await writer.drain()

    async def connect(self):
        reader, writer = await asyncio.open_connection('127.0.0.1', self.relay.sockets[0].getsockname()[1])
        self.clients.append(writer)
        return reader, writer

    async def exchange(self, data, timeout=10):
        reader, writer = await self.connect()
        writer.write(data)
        await writer.drain()
        try:
            return await asyncio.wait_for(reader.read(), timeout)
        finally:
            writer.close()
            await writer.wait_closed()

    async def wait_for(self, predicate, timeout=5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return
            await asyncio.sleep(.01)
        self.fail('expected forward-path event did not occur')

    def request_head(self, method='GET', target='http://llm.lan:11434/v1', host='llm.lan:11434', extra=''):
        return (f'{method} {target} HTTP/1.1\r\nHost: {host}\r\n{extra}\r\n').encode('ascii')

    async def reading_script(self, body=b'ok'):
        async def script(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            index = bytes(data).index(b'\r\n\r\n') + 4
            self.upstream_heads.append(bytes(data[:index]))
            await self.respond(writer, body)
        return script


class PlainHttpGrantTests(ForwardHarness):
    async def test_audited_plain_http_denies_public_and_forwards_declared_local(self):
        self.instance.audited = True
        self.instance.provider = True
        response = await self.exchange(self.request_head(target='http://example.org/',
                                                         host='example.org'))
        self.assertTrue(response.startswith(b'HTTP/1.1 403 Forbidden\r\n'), response)
        self.assertEqual(self.audit.denials, [('http', 'policy-denied', 'example.org', 80)])
        self.assertEqual(self.connections, [])
        self.assertEqual(self.resolved, [])
        self.audit.denials.clear()
        response = await self.exchange(self.request_head(target='http://secure.lan:8443/v1',
                                                         host='secure.lan:8443'))
        self.assertTrue(response.startswith(b'HTTP/1.1 403 Forbidden\r\n'), response)
        self.assertEqual(self.audit.denials, [('http', 'local-scheme', 'secure.lan', 8443)])
        self.audit.denials.clear()
        self.scripts.append(await self.reading_script(b'audited-ok'))
        response = await self.exchange(self.request_head(target='http://llm.lan:11434/v1',
                                                         host='llm.lan:11434') + b'')
        self.assertIn(b'200 OK', response)
        self.assertTrue(response.endswith(b'audited-ok'))
        self.assertEqual(self.audit.requests[-1][1]['host'], 'llm.lan')
        self.assertEqual(self.audit.requests[-1][1]['port'], 11434)
        self.assertEqual(self.audit.requests[-1][1]['path'], '')
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        before = len(self.connections)
        response = await self.exchange(self.request_head(target='http://example.org/', host='example.org'))
        self.assertTrue(response.startswith(b'HTTP/1.1 403 Forbidden\r\n'), response)
        self.assertEqual(len(self.connections), before)
        entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
        self.assertEqual(len(entries), 1)
        self.assertEqual({key: entries[0][key] for key in ('session', 'kind', 'outcome', 'host', 'port', 'reason')},
                         {'session': 'synthetic-session', 'kind': 'http', 'outcome': 'denied',
                          'host': 'example.org', 'port': 80, 'reason': 'policy-denied'})

    async def test_plain_http_to_public_or_undeclared_is_denied_with_403_and_recorded(self):
        for target, host, host_out, port in (
                ('http://example.com/', 'example.com', 'example.com', 80),
                ('http://other.lan:8000/v1', 'other.lan:8000', 'other.lan', 8000)):
            response = await self.exchange(self.request_head(target=target, host=host))
            self.assertTrue(response.startswith(b'HTTP/1.1 403 Forbidden\r\n'), response)
            self.assertIn(b'Content-Length: 0', response)
            self.assertIn(b'Connection: close', response)
        self.assertEqual(self.audit.denials,
                         [('http', 'policy-denied', 'example.com', 80),
                          ('http', 'policy-denied', 'other.lan', 8000)])
        self.assertEqual(self.connections, [])
        self.assertEqual(self.resolved, [])

    async def test_plain_http_to_https_only_endpoint_is_denied_with_local_scheme(self):
        response = await self.exchange(self.request_head(target='http://secure.lan:8443/v1',
                                                          host='secure.lan:8443'))
        self.assertTrue(response.startswith(b'HTTP/1.1 403 Forbidden\r\n'), response)
        self.assertEqual(self.audit.denials, [('http', 'local-scheme', 'secure.lan', 8443)])
        self.assertEqual(self.connections, [])

    async def test_plain_http_positive_post_and_origin_form_rewrite(self):
        self.scripts.append(await self.reading_script(b'{"ok":true}'))
        head = self.request_head('POST', 'http://LLM.LAN.:11434/api/generate?key=secret',
                                 'llm.lan:11434', 'Content-Length: 4\r\n')
        response = await self.exchange(head + b'body')
        self.assertIn(b'200 OK', response)
        self.assertTrue(response.endswith(b'{"ok":true}'))
        received = self.upstream_heads[0]
        self.assertTrue(received.startswith(b'POST /api/generate?key=secret HTTP/1.1\r\n'), received)
        self.assertIn(b'\r\nHost: llm.lan:11434\r\n', received)
        self.assertIn(b'\r\nConnection: close\r\n', received)
        self.assertEqual(self.audit.requests[0][1]['host'], 'llm.lan')
        self.assertEqual(self.audit.requests[0][1]['port'], 11434)
        self.assertEqual(self.audit.requests[0][1]['path'], '')
        self.assertEqual(self.audit.requests[0][1]['method'], 'POST')
        self.assertEqual(self.audit.requests[0][1]['status'], 200)

    async def test_options_with_empty_path_uses_asterisk_origin_form(self):
        self.scripts.append(await self.reading_script(b'ok'))
        response = await self.exchange(self.request_head('OPTIONS', 'http://llm.lan:11434',
                                                          'llm.lan:11434'))
        self.assertIn(b'200 OK', response)
        self.assertTrue(self.upstream_heads[0].startswith(b'OPTIONS * HTTP/1.1\r\n'), self.upstream_heads[0])
        self.assertIn(b'\r\nHost: llm.lan:11434\r\n', self.upstream_heads[0])

    async def test_smuggling_shaped_heads_are_refused_with_400_and_no_forward(self):
        cases = {
            'two-hosts': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\nHost: llm.lan:11434\r\n\r\n',
            'mismatched-host': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: other.lan:11434\r\n\r\n',
            'missing-host': b'GET http://llm.lan:11434/ HTTP/1.1\r\n\r\n',
            'obsolete-fold': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n X: y\r\n\r\n',
            'leading-space-line': b'GET http://llm.lan:11434/ HTTP/1.1\r\n Host: llm.lan:11434\r\n\r\n',
            'authority-form-target': b'GET llm.lan:11434 HTTP/1.1\r\nHost: llm.lan:11434\r\n\r\n',
            'origin-form-target': b'GET /v1 HTTP/1.1\r\nHost: llm.lan:11434\r\n\r\n',
            'asterisk-form-target': b'GET * HTTP/1.1\r\nHost: llm.lan:11434\r\n\r\n',
            'http10': b'GET http://llm.lan:11434/ HTTP/1.0\r\nHost: llm.lan:11434\r\n\r\n',
            'bad-method': b'TRACE http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n\r\n',
            'upgrade': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\nUpgrade: websocket\r\n\r\n',
            'http2-settings': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\nHTTP2-Settings: A\r\n\r\n',
            'control-in-value': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\nX: a\x00b\r\n\r\n',
            'bad-field-name': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\nBad Name: x\r\n\r\n',
            'userinfo': b'GET http://user@llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n\r\n',
            'fragment': b'GET http://llm.lan:11434/a#b HTTP/1.1\r\nHost: llm.lan:11434\r\n\r\n',
            'wildcard': b'GET http://*.lan:11434/ HTTP/1.1\r\nHost: *.lan:11434\r\n\r\n',
            'localhost': b'GET http://localhost:11434/ HTTP/1.1\r\nHost: localhost:11434\r\n\r\n',
            'expect-other': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\nExpect: 102-processing\r\n\r\n',
            'te-gzip': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\nTE: gzip\r\n\r\n',
            'te-list': b'GET http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\nTE: trailers, deflate\r\n\r\n',
        }
        for name, data in cases.items():
            with self.subTest(name=name):
                response = await self.exchange(data)
                self.assertTrue(response.startswith(b'HTTP/1.1 400 Bad Request\r\n'), (name, response))
        self.assertEqual(self.connections, [])
        self.assertTrue(self.audit.denials)
        self.assertTrue(all(item == ('http', 'invalid-request', '', 0) for item in self.audit.denials))

    async def test_conflicting_framing_is_refused_with_400_before_any_connection(self):
        cases = {
            'cl-and-te': b'POST http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                         b'Content-Length: 4\r\nTransfer-Encoding: chunked\r\n\r\n',
            'repeated-cl': b'POST http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                           b'Content-Length: 4\r\nContent-Length: 4\r\n\r\n',
            'different-cl': b'POST http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                            b'Content-Length: 4\r\nContent-Length: 5\r\n\r\n',
            'te-list': b'POST http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                       b'Transfer-Encoding: gzip, chunked\r\n\r\n',
            'te-other': b'POST http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                        b'Transfer-Encoding: gzip\r\n\r\n',
            'cl-invalid': b'POST http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                          b'Content-Length: +4\r\n\r\n',
            'connection-framing': b'POST http://llm.lan:11434/ HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                                  b'Connection: Content-Length\r\nContent-Length: 4\r\n\r\n',
        }
        for name, data in cases.items():
            with self.subTest(name=name):
                response = await self.exchange(data)
                self.assertTrue(response.startswith(b'HTTP/1.1 400 Bad Request\r\n'), (name, response))
        self.assertEqual(self.connections, [])

    async def test_proxy_credentials_and_connection_fields_are_stripped(self):
        script = await self.reading_script(b'ok')
        captured = script

        async def recording(reader, writer, data):
            await captured(reader, writer, data)

        self.scripts.append(recording)
        extra = ('Proxy-Authorization: Basic psecret\r\nProxy-Connection: keep-alive\r\n'
                 'Connection: X-Secret\r\nX-Secret: xsecret\r\nProxy-Authenticate: Basic asecret\r\n'
                 'Proxy-Custom: csecret\r\nTE: trailers\r\nTrailer: X-T\r\n')
        data = self.request_head('GET', 'http://llm.lan:11434/v1?key=qsecret', 'llm.lan:11434', extra)
        response = await self.exchange(data)
        self.assertIn(b'200 OK', response)
        upstream = self.upstream_heads[0]
        for forbidden in (b'Proxy-', b'proxy-', b'X-Secret', b'xsecret', b'psecret', b'asecret', b'csecret',
                          b'TE:', b'Trailer:'):
            self.assertNotIn(forbidden, upstream)
        self.assertIn(b'Connection: close\r\n', upstream)
        self.assertIn(b'GET /v1?key=qsecret HTTP/1.1\r\n', upstream)
        self.assertEqual(self.audit.requests[0][1]['path'], '')
        self.assertNotIn('secret', repr(self.audit.requests))

    def test_head_limits_host_default_port_ipv6_and_options_parse(self):
        host = b'Host: llm.lan:80\r\n'
        base = b'GET http://llm.lan:80/x HTTP/1.1\r\n' + host + b'\r\n'
        self.assertEqual(len(proxy.parse_forward_head(base)['head']),
                         len(b'GET /x HTTP/1.1\r\nHost: llm.lan:80\r\nConnection: close\r\n\r\n'))
        # Exactly 100 header fields (including Host) are accepted; 101 are refused.
        fields = b'Host: llm.lan:80\r\n' + b''.join(b'X-%d: y\r\n' % index for index in range(99))
        parsed = proxy.parse_forward_head(b'GET http://llm.lan:80/ HTTP/1.1\r\n' + fields + b'\r\n')
        self.assertEqual(parsed['host'], 'llm.lan')
        too_many = b'GET http://llm.lan:80/ HTTP/1.1\r\nHost: llm.lan:80\r\n' + \
                   b''.join(b'X-%d: y\r\n' % index for index in range(100)) + b'\r\n'
        with self.assertRaises(proxy.InvalidRequest):
            proxy.parse_forward_head(too_many)
        # Exactly 8 KiB is accepted; larger is refused.
        prefix = b'GET http://llm.lan:80/ HTTP/1.1\r\nHost: llm.lan:80\r\nX-Pad: '
        suffix = b'\r\n\r\n'
        pad = 8192 - len(prefix) - len(suffix)
        exact = prefix + b'a' * pad + suffix
        self.assertEqual(len(exact), 8192)
        self.assertEqual(proxy.parse_forward_head(exact)['method'], 'GET')
        with self.assertRaises(proxy.InvalidRequest):
            proxy.parse_forward_head(exact[:-4] + b'a' + suffix)
        # Host with and without the default port both match; a mismatched port is refused.
        for host_value in (b'llm.lan', b'llm.lan:80', b'LLM.LAN.:80'):
            request = b'GET http://llm.lan:80/x HTTP/1.1\r\nHost: ' + host_value + b'\r\nTE: trailers\r\n\r\n'
            parsed = proxy.parse_forward_head(request)
            self.assertEqual((parsed['host'], parsed['port'], parsed['origin']), ('llm.lan', 80, '/x'))
            self.assertNotIn(b'TE:', parsed['head'])
        with self.assertRaises(proxy.InvalidRequest):
            proxy.parse_forward_head(b'GET http://llm.lan:80/x HTTP/1.1\r\nHost: llm.lan:81\r\n\r\n')
        # IPv6 literal target with a bracketed matching Host.
        parsed = proxy.parse_forward_head(
            b'GET http://[FD12:3456::7]:8443/v1?x=1 HTTP/1.1\r\nHost: [fd12:3456::7]:8443\r\n\r\n')
        self.assertEqual((parsed['host'], parsed['port'], parsed['origin']),
                         ('fd12:3456::7', 8443, '/v1?x=1'))
        self.assertIn(b'Host: [fd12:3456::7]:8443\r\n', parsed['head'])
        # OPTIONS with an empty path becomes the asterisk origin form.
        parsed = proxy.parse_forward_head(b'OPTIONS http://llm.lan:80 HTTP/1.1\r\nHost: llm.lan\r\n\r\n')
        self.assertEqual(parsed['origin'], '*')
        self.assertTrue(parsed['head'].startswith(b'OPTIONS * HTTP/1.1\r\n'))

    def test_response_head_limit_is_32_kib(self):
        line = b'HTTP/1.1 200 OK\r\nX-Pad: '
        middle = b'\r\n\r\n'
        head = line + b'a' * (32768 - len(line) - len(middle)) + middle
        self.assertEqual(len(head), 32768)
        code, _, _ = proxy.parse_response_head(head)
        self.assertEqual(code, 200)
        with self.assertRaises(proxy.InvalidRequest):
            proxy.parse_response_head(line + b'a' * (32769 - len(line) - len(middle)) + middle)


class RequestBodyTests(ForwardHarness):
    async def test_large_post_with_expect_continue(self):
        size = 50 * 1024 * 1024
        seen = {'received': 0, 'expect': None}

        async def script(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            index = bytes(data).index(b'\r\n\r\n') + 4
            head = bytes(data[:index])
            seen['head'] = head
            seen['expect'] = b'Expect:' in head
            body = bytearray(data[index:])
            while len(body) < size:
                part = await reader.read(65536)
                if not part:
                    break
                body.extend(part)
            seen['received'] = len(body)
            await self.respond(writer, b'accepted')

        self.scripts.append(script)
        reader, writer = await self.connect()
        head = (b'POST http://llm.lan:11434/api/generate HTTP/1.1\r\n'
                b'Host: llm.lan:11434\r\nExpect: 100-continue\r\nContent-Length: '
                + str(size).encode() + b'\r\n\r\n')
        writer.write(head)
        await writer.drain()
        interim = await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), 5)
        self.assertEqual(interim, b'HTTP/1.1 100 Continue\r\n\r\n')
        block = b'x' * 65536
        for _ in range(size // len(block)):
            writer.write(block)
            await writer.drain()
        response = bytearray()
        while True:
            part = await asyncio.wait_for(reader.read(4096), 5)
            if not part:
                break
            response.extend(part)
        writer.close()
        await writer.wait_closed()
        self.assertIn(b'200 OK', response)
        self.assertTrue(response.endswith(b'accepted'))
        self.assertEqual(seen['received'], size)
        self.assertFalse(seen['expect'])
        self.assertNotIn(b'Expect:', seen['head'])
        self.assertEqual(self.audit.requests[0][1]['status'], 200)
        self.assertEqual(self.audit.requests[0][1]['method'], 'POST')
        self.assertEqual(self.audit.requests[0][1]['outcome'], 'allowed')

    async def test_chunked_upload_is_canonicalized_and_trailers_dropped(self):
        async def script(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            index = bytes(data).index(b'\r\n\r\n') + 4
            head = bytes(data[:index])
            body = bytearray(data[index:])
            while not bytes(body).endswith(b'0\r\n\r\n'):
                part = await reader.read(4096)
                if not part:
                    break
                body.extend(part)
            self.upstream_heads.append(head)
            self.upstream_bodies.append(bytes(body))
            await self.respond(writer, b'done')

        self.scripts.append(script)
        request = (b'POST http://llm.lan:11434/upload HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                   b'Transfer-Encoding: chunked\r\n\r\n'
                   b'A;extension=1\r\n0123456789\r\n'
                   b'3\r\nabc\r\n'
                   b'0\r\nX-Trace: dropped\r\nX-Other: dropped\r\n\r\n')
        response = await self.exchange(request)
        self.assertIn(b'200 OK', response)
        self.assertIn(b'Transfer-Encoding: chunked\r\n', self.upstream_heads[0])
        self.assertEqual(self.upstream_bodies[0],
                         b'a\r\n0123456789\r\n3\r\nabc\r\n0\r\n\r\n')
        self.assertEqual(self.audit.requests[0][1]['outcome'], 'allowed')

    async def test_content_length_and_chunk_size_parsers_are_bounded(self):
        for value in (b'', b'+4', b'9' * 21, b'9' * 5000):
            with self.subTest(value_length=len(value)), self.assertRaises(proxy.InvalidRequest):
                proxy.parse_content_length(value)
        self.assertEqual(proxy.parse_content_length(b'9' * 20), int('9' * 20))
        for token in (b'', b'zz', b'f' * 17, b'f' * 1000):
            with self.subTest(hex_length=len(token)), self.assertRaises(proxy.InvalidRequest):
                proxy.parse_chunk_size(token)
        self.assertEqual(proxy.parse_chunk_size(b'f' * 16), 2 ** 64 - 1)

    async def test_malformed_first_chunk_line_is_denied_before_any_connection(self):
        for first in (b'zz', b'f' * 1000, b'1' * 1100):
            with self.subTest(first=first[:3]):
                self.audit.requests.clear()
                self.audit.denials.clear()
                self.scripts.append(self._silent_script)
                request = (b'POST http://llm.lan:11434/upload HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                           b'Transfer-Encoding: chunked\r\n\r\n' + first + b'\r\nbody\r\n0\r\n\r\n')
                response = await self.exchange(request)
                self.assertTrue(response.startswith(b'HTTP/1.1 400 Bad Request\r\n'), response[:80])
                self.assertIn(b'Connection: close', response)
                await self.wait_for(lambda: self.audit.denials)
                self.assertEqual(self.audit.denials, [('http', 'invalid-request', 'llm.lan', 11434)])
                self.assertEqual(self.audit.requests, [])
                self.assertEqual(self.connections, [])

    async def test_first_chunk_denial_is_recorded_even_when_the_client_is_gone(self):
        original = mux.Stream.send

        async def refusing(self, data):
            if data == proxy.SYNTHETIC_400:
                raise mux.StreamClosed()
            return await original(self, data)

        self.scripts.append(self._silent_script)
        request = (b'POST http://llm.lan:11434/upload HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                   b'Transfer-Encoding: chunked\r\n\r\nzz\r\nbody\r\n0\r\n\r\n')
        with patch.object(mux.Stream, 'send', refusing):
            response = await self.exchange(request)
            self.assertEqual(response, b'')
        await self.wait_for(lambda: self.audit.denials)
        self.assertEqual(self.audit.denials, [('http', 'invalid-request', 'llm.lan', 11434)])
        self.assertEqual(self.audit.requests, [])
        self.assertEqual(self.connections, [])

    async def test_malformed_second_chunk_after_a_valid_first_still_aborts_midstream(self):
        async def script(reader, writer, data):
            while True:
                part = await reader.read(4096)
                if not part:
                    return

        self.scripts.append(script)
        request = (b'POST http://llm.lan:11434/upload HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                   b'Transfer-Encoding: chunked\r\n\r\n5\r\nfirst\r\nzz\r\nbody\r\n\r\n')
        reader, writer = await self.connect()
        writer.write(request)
        await writer.drain()
        response = await asyncio.wait_for(reader.read(), 5)
        writer.close()
        await writer.wait_closed()
        self.assertNotIn(b'200 OK', response)
        await self.wait_for(lambda: self.audit.requests)
        entry = self.audit.requests[0][1]
        self.assertEqual((entry['outcome'], entry['reason']), ('failed', 'invalid-request'))
        self.assertEqual(entry['path'], '')
        self.assertEqual(len(self.connections), 1)

    async def test_chunked_upload_with_expect_continue_and_empty_chunked_body(self):
        async def script(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            index = bytes(data).index(b'\r\n\r\n') + 4
            head = bytes(data[:index])
            body = bytearray(data[index:])
            while not bytes(body).endswith(b'0\r\n\r\n'):
                part = await reader.read(4096)
                if not part:
                    break
                body.extend(part)
            self.upstream_heads.append(head)
            self.upstream_bodies.append(bytes(body))
            await self.respond(writer, b'done')

        for body, canonical in ((b'8\r\npayload!\r\n0\r\n\r\n', b'8\r\npayload!\r\n0\r\n\r\n'),
                                (b'0\r\n\r\n', b'0\r\n\r\n')):
            with self.subTest(body=body):
                self.scripts.append(script)
                request = (b'POST http://llm.lan:11434/upload HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                           b'Expect: 100-continue\r\nTransfer-Encoding: chunked\r\n\r\n' + body)
                reader, writer = await self.connect()
                writer.write(request)
                await writer.drain()
                interim = await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), 5)
                self.assertTrue(interim.startswith(b'HTTP/1.1 100 Continue\r\n'), interim)
                rest = await asyncio.wait_for(reader.read(), 5)
                writer.close()
                await writer.wait_closed()
                self.assertIn(b'200 OK', rest)
                self.assertEqual(self.upstream_bodies[-1], canonical)
                self.assertNotIn(b'Expect:', self.upstream_heads[-1])
        self.assertEqual(self.audit.requests[0][1]['outcome'], 'allowed')

    async def test_oversized_chunk_line_and_trailers_abort(self):
        for body, first_line_valid in ((b'1' * 1100 + b'\r\nx\r\n0\r\n\r\n', False),
                                       (b'0\r\nX-Big: ' + b'a' * 9000 + b'\r\n\r\n', True)):
            with self.subTest(size=len(body)):
                self.audit.requests.clear()
                self.audit.denials.clear()
                self.scripts.append(self._silent_script)
                request = (b'POST http://llm.lan:11434/upload HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                           b'Transfer-Encoding: chunked\r\n\r\n' + body)
                response = await self.exchange(request)
                self.assertNotIn(b'200 OK', response)
                if first_line_valid:
                    # A valid first chunk connects; the oversized trailer aborts midstream.
                    await self.wait_for(lambda: self.audit.requests)
                    self.assertEqual(self.audit.requests[0][1]['reason'], 'invalid-request')
                    self.assertEqual(len(self.connections), 1)
                else:
                    # An oversized first chunk-size line is denied before connecting.
                    self.assertTrue(response.startswith(b'HTTP/1.1 400 Bad Request\r\n'), response[:80])
                    await self.wait_for(lambda: self.audit.denials)
                    self.assertEqual(self.audit.denials, [('http', 'invalid-request', 'llm.lan', 11434)])
                    self.assertEqual(self.connections, [])

    async def _silent_script(self, reader, writer, data):
        while True:
            part = await reader.read(4096)
            if not part:
                return

    async def test_pipelined_second_request_never_reaches_upstream(self):
        script = await self.reading_script(b'first')
        self.scripts.append(script)
        first = b'GET http://llm.lan:11434/one HTTP/1.1\r\nHost: llm.lan:11434\r\n\r\n'
        second = b'GET http://llm.lan:11434/two HTTP/1.1\r\nHost: llm.lan:11434\r\n\r\n'
        response = await self.exchange(first + second)
        self.assertIn(b'200 OK', response)
        self.assertTrue(response.endswith(b'first'))
        self.assertEqual(len(self.upstream_heads), 1)
        self.assertIn(b'GET /one HTTP/1.1', self.upstream_heads[0])
        self.assertNotIn(b'/two', self.upstream_heads[0])

    async def test_sse_response_is_delivered_event_by_event(self):
        release = asyncio.Event()

        async def script(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            writer.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nConnection: close\r\n\r\n')
            writer.write(b'data: one\n\n')
            await writer.drain()
            await release.wait()
            writer.write(b'data: two\n\n')
            await writer.drain()

        self.scripts.append(script)
        reader, writer = await self.connect()
        writer.write(b'GET http://llm.lan:11434/stream HTTP/1.1\r\nHost: llm.lan:11434\r\n\r\n')
        await writer.drain()
        head = await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), 5)
        first = await asyncio.wait_for(reader.readuntil(b'data: one\n\n'), 5)
        self.assertTrue(head.startswith(b'HTTP/1.1 200 OK'))
        self.assertIn(b'Connection: close\r\n', head)
        self.assertEqual(first, b'data: one\n\n')
        self.assertFalse(release.is_set())
        release.set()
        rest = await asyncio.wait_for(reader.read(), 5)
        self.assertEqual(rest, b'data: two\n\n')
        writer.close()
        await writer.wait_closed()

    async def test_head_request(self):
        async def script(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            self.upstream_heads.append(bytes(data[:bytes(data).index(b'\r\n\r\n') + 4]))
            writer.write(b'HTTP/1.1 200 OK\r\nContent-Length: 123\r\nConnection: close\r\n\r\n')
            await writer.drain()

        self.scripts.append(script)
        response = await self.exchange(self.request_head('HEAD', 'http://llm.lan:11434/resource'))
        self.assertTrue(response.startswith(b'HTTP/1.1 200 OK\r\n'))
        self.assertTrue(response.endswith(b'\r\n\r\n'))
        self.assertTrue(self.upstream_heads[0].startswith(b'HEAD /resource HTTP/1.1\r\n'))
        self.assertEqual(self.audit.requests[0][1]['method'], 'HEAD')
        self.assertEqual(self.audit.requests[0][1]['status'], 200)

    async def test_interim_responses_are_forwarded_and_101_is_refused(self):
        async def interim(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            writer.write(b'HTTP/1.1 103 Early Hints\r\nLink: </a.css>\r\nConnection: keep-alive\r\n\r\n')
            writer.write(b'HTTP/1.1 102 Processing\r\nProxy-Connection: keep-alive\r\n\r\n')
            writer.write(b'HTTP/1.1 100 Continue\r\nX-A: b\r\n\r\n')
            await self.respond(writer, b'final')

        self.scripts.append(interim)
        response = await self.exchange(self.request_head())
        self.assertTrue(response.startswith(b'HTTP/1.1 103 Early Hints\r\n'))
        self.assertNotIn(b'Connection: keep-alive', response)
        self.assertNotIn(b'Proxy-Connection', response)
        self.assertIn(b'HTTP/1.1 102 Processing\r\n\r\n', response)
        self.assertIn(b'HTTP/1.1 100 Continue\r\nX-A: b\r\n\r\n', response)
        self.assertTrue(response.endswith(b'final'))
        self.assertEqual(self.audit.requests[0][1]['status'], 200)

        async def upgrade(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            writer.write(b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n')
            await writer.drain()

        self.scripts.append(upgrade)
        response = await self.exchange(self.request_head())
        self.assertTrue(response.startswith(b'HTTP/1.1 502 Bad Gateway\r\n'), response)
        await self.wait_for(lambda: len(self.audit.requests) == 2)
        self.assertEqual(self.audit.requests[1][1]['reason'], 'upstream-invalid')
        self.assertEqual(self.audit.requests[1][1]['status'], 502)

    async def test_oversized_response_head_gives_502_upstream_invalid(self):
        async def script(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            writer.write(b'HTTP/1.1 200 OK\r\nX-Big: ' + b'a' * 40000 + b'\r\n\r\n')
            try:
                await writer.drain()
            except OSError:
                pass

        self.scripts.append(script)
        response = await self.exchange(self.request_head())
        self.assertTrue(response.startswith(b'HTTP/1.1 502 Bad Gateway\r\n'), response[:80])
        await self.wait_for(lambda: self.audit.requests)
        entry = self.audit.requests[0][1]
        self.assertEqual((entry['outcome'], entry['status'], entry['reason']), ('failed', 502, 'upstream-invalid'))

    async def test_large_streaming_response_peak_buffering_stays_bounded(self):
        total = 4 * 1024 * 1024

        async def script(reader, writer, data):
            while b'\r\n\r\n' not in data:
                part = await reader.read(4096)
                if not part:
                    return
                data.extend(part)
            writer.write(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n')
            block = b'y' * 16384
            for _ in range(total // len(block)):
                writer.write(b'4000\r\n' + block + b'\r\n')
                await writer.drain()
            writer.write(b'0\r\n\r\n')
            await writer.drain()

        self.scripts.append(script)
        reader, writer = await self.connect()
        writer.write(self.request_head())
        await writer.drain()
        received = 0
        tracemalloc.start()
        try:
            while True:
                part = await asyncio.wait_for(reader.read(65536), 10)
                if not part:
                    break
                received += len(part)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        writer.close()
        await writer.wait_closed()
        self.assertGreater(received, total)
        self.assertLess(peak, 4 * 1024 * 1024)
        self.assertEqual(self.audit.requests[0][1]['status'], 200)


class TrafficRecordTests(ForwardHarness):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.instance.audit = proxy.Traffic(self.directory.name, 'synthetic-session')

    def entries(self):
        path = Path(self.directory.name) / 'traffic.jsonl'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    async def test_inference_request_record_has_endpoint_id_empty_path_and_no_secrets(self):
        async def connect_local(addresses, host, port):
            return await asyncio.open_connection('127.0.0.1', self.upstream_port)

        self.instance.connect_addresses = connect_local
        script = await self.reading_script(b'{"response":"ok"}')
        self.scripts.append(script)
        extra = ('Authorization: Bearer headersecret\r\nProxy-Authorization: Basic proxysecret\r\n'
                 'Content-Length: 11\r\n')
        data = self.request_head('POST', 'http://192.168.1.50:11434/api/generate?key=qsecret',
                                 '192.168.1.50:11434', extra) + b'body-secret'
        response = await self.exchange(data)
        self.assertIn(b'200 OK', response)
        self.assertTrue(response.endswith(b'{"response":"ok"}'))
        endpoint_id = local_endpoints.entry('http://192.168.1.50:11434')['id']
        await self.wait_for(lambda: len(self.entries()) == 1)
        [record] = self.entries()
        self.assertEqual({key: record[key] for key in ('kind', 'id', 'method', 'host', 'port', 'path',
                                                       'outcome', 'status', 'reason')},
                         {'kind': 'http', 'id': endpoint_id, 'method': 'POST', 'host': '192.168.1.50',
                          'port': 11434, 'path': '', 'outcome': 'allowed', 'status': 200, 'reason': ''})
        self.assertGreater(record['bytes_out'], 0)
        self.assertGreater(record['bytes_in'], 0)
        self.assertGreaterEqual(record['duration_ms'], 0)
        raw = (Path(self.directory.name) / 'traffic.jsonl').read_text()
        for secret in ('qsecret', 'headersecret', 'proxysecret', 'body-secret', '/api/generate'):
            self.assertNotIn(secret, raw)
        denials = Path(self.directory.name) / 'denials.jsonl'
        self.assertFalse(denials.exists() and denials.read_text())

    async def test_oversized_content_length_digits_are_refused_before_any_connection(self):
        head = self.request_head('POST', 'http://llm.lan:11434/v1', 'llm.lan:11434',
                                 'Content-Length: ' + '9' * 5000 + '\r\n')
        self.assertLess(len(head), proxy.MAX_HEADER)
        response = await self.exchange(head)
        self.assertTrue(response.startswith(b'HTTP/1.1 400 Bad Request\r\n'), response[:80])
        self.assertIn(b'Content-Length: 0', response)
        self.assertIn(b'Connection: close', response)
        await self.wait_for(lambda: len(self.entries()) == 1)
        [record] = self.entries()
        self.assertEqual((record['kind'], record['outcome'], record['host'], record['port'], record['reason']),
                         ('http', 'denied', '', 0, 'invalid-request'))
        denials = [json.loads(line) for line in
                   (Path(self.directory.name) / 'denials.jsonl').read_text().splitlines()]
        self.assertEqual(len(denials), 1)
        self.assertEqual((denials[0]['reason'], denials[0]['host'], denials[0]['port']),
                         ('invalid-request', '', 0))
        self.assertEqual(self.connections, [])
        self.assertEqual(self.resolved, [])

    async def test_oversized_first_chunk_size_is_denied_before_any_connection(self):
        request = (b'POST http://llm.lan:11434/upload HTTP/1.1\r\nHost: llm.lan:11434\r\n'
                   b'Transfer-Encoding: chunked\r\n\r\n' + b'f' * 1000 + b'\r\nbody\r\n0\r\n\r\n')
        self.assertLess(request.index(b'\r\n\r\n'), proxy.MAX_HEADER)
        response = await self.exchange(request)
        self.assertTrue(response.startswith(b'HTTP/1.1 400 Bad Request\r\n'), response[:80])
        self.assertIn(b'Content-Length: 0', response)
        self.assertIn(b'Connection: close', response)
        await self.wait_for(lambda: len(self.entries()) == 1)
        [record] = self.entries()
        self.assertEqual((record['kind'], record['outcome'], record['host'], record['port'], record['reason']),
                         ('http', 'denied', 'llm.lan', 11434, 'invalid-request'))
        denials = [json.loads(line) for line in
                   (Path(self.directory.name) / 'denials.jsonl').read_text().splitlines()]
        self.assertEqual(len(denials), 1)
        self.assertEqual((denials[0]['reason'], denials[0]['host'], denials[0]['port']),
                         ('invalid-request', 'llm.lan', 11434))
        self.assertEqual(self.connections, [])
        self.assertEqual(len(self.resolved), 1)

    async def test_denied_plain_request_record_holds_only_kind_host_port_session_and_reason(self):
        response = await self.exchange(self.request_head('GET', 'http://example.com/secret?token=x',
                                                          'example.com'))
        self.assertTrue(response.startswith(b'HTTP/1.1 403 Forbidden\r\n'))
        await self.wait_for(lambda: len(self.entries()) == 1)
        [record] = self.entries()
        self.assertEqual(record, {'time': record['time'], 'session': 'synthetic-session', 'kind': 'http',
                                  'outcome': 'denied', 'host': 'example.com', 'port': 80,
                                  'reason': 'policy-denied'})
        self.assertNotIn('secret', json.dumps(record))
        self.assertIn('policy-denied', (Path(self.directory.name) / 'denials.jsonl').read_text())


if __name__ == '__main__':
    unittest.main()
