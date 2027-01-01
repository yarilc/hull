"""Production proxy/relay inspection with controlled upstream byte counters."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import ssl
import socket
import subprocess
import tempfile
import sys
import unittest
from unittest.mock import patch

# Helpers live beside this file; do not depend on the runner's start directory.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import NETWORK, ROOT  # noqa: E402
if sys.path[:1] != [str(NETWORK)]:
    sys.path.insert(0, str(NETWORK))
import local_endpoints  # noqa: E402
import mux  # noqa: E402
from policy import canonical  # noqa: E402
import proxy  # noqa: E402
import qualify  # noqa: E402
import relay  # noqa: E402
import tls_client_hello as tls  # noqa: E402
from test_tls_client_hello import CCS, EARLY, HRR, extension, message, record, records, server_hello, sni  # noqa: E402


def certificate(directory):
    """Self-signed P-256 certificate for allowed.test and alternate.test, or None."""
    if not shutil.which('openssl'):
        return None
    result = subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:P-256',
                             '-nodes', '-keyout', str(directory / 'key.pem'), '-out', str(directory / 'cert.pem'),
                             '-days', '1', '-subj', '/CN=allowed.test',
                             '-addext', 'subjectAltName=DNS:allowed.test,DNS:alternate.test'], capture_output=True)
    return directory / 'cert.pem' if result.returncode == 0 else None


def retrying_server(cert):
    """In-memory OpenSSL server that answers every TLS 1.3 ClientHello with a HelloRetryRequest."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, cert.parent / 'key.pem')
    # A supported group absent from the client's initial key share forces HRR.
    context.set_ecdh_curve('prime256v1')
    names = []
    context.sni_callback = lambda _socket, name, _context: names.append(name)
    incoming, outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
    return context.wrap_bio(incoming, outgoing, server_side=True), incoming, outgoing, names


def client_flight(cert, name, curve=None):
    context = ssl.create_default_context(cafile=cert)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    if curve:
        context.set_ecdh_curve(curve)
    incoming, outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
    client = context.wrap_bio(incoming, outgoing, server_hostname=name)
    try:
        client.do_handshake()
    except ssl.SSLWantReadError:
        pass
    return client, incoming, outgoing, outgoing.read()


def step(endpoint):
    try:
        endpoint.do_handshake()
        return True
    except ssl.SSLWantReadError:
        return False


def dns_answers(*addresses, port=443):
    entries = []
    for address in addresses:
        family = socket.AF_INET6 if ':' in address else socket.AF_INET
        sockaddr = (address, port, 0, 0) if family == socket.AF_INET6 else (address, port)
        entries.append((family, socket.SOCK_STREAM, socket.IPPROTO_TCP, '', sockaddr))
    return entries


class ProxyHarness(unittest.IsolatedAsyncioTestCase):
    """The production proxy behind a real relay, with a local upstream instead of DNS."""

    def make_proxy(self, audit):
        return proxy.Proxy({'destinations': [{'host': 'allowed.test', 'port': 443}]}, audit)

    async def asyncSetUp(self):
        asyncio.get_running_loop().set_debug(False)
        self.received = []
        self.scripts = []
        self.connections = []
        self.audit = []
        self.instance = self.make_proxy(type('Audit', (), {'record': lambda _, *args: self.audit.append(args),
                                                           'denied': lambda _, kind, *args: self.audit.append(args),
                                                           'request': lambda *_args, **_options: None})())
        self.upstream = await asyncio.start_server(self.endpoint, '127.0.0.1', 0)
        self.server = await asyncio.start_server(self.instance.handle, '127.0.0.1', 0)
        self.original_connect = self.instance.connect
        self.instance.connect = self.connect
        reader, writer = await asyncio.open_connection('127.0.0.1', self.server.sockets[0].getsockname()[1])
        self.channel = await mux.Channel(reader, writer).start()
        self.relay = await asyncio.start_server(relay.Relay(self.channel).handle, '127.0.0.1', 0)

    async def endpoint(self, reader, writer):
        self.connections.append(writer)
        data = bytearray()
        self.received.append(data)
        script = self.scripts.pop(0) if self.scripts else None
        try:
            if script:
                await script(reader, writer, data)
                return
            while part := await reader.read(16384):
                data.extend(part)
                writer.write(part)
                await writer.drain()
        finally:
            writer.close()

    async def connect(self, host, port):
        if (host, port) not in self.instance.rules:
            raise proxy.Rejected('policy-denied', host, port)
        return await asyncio.open_connection('127.0.0.1', self.upstream.sockets[0].getsockname()[1])

    async def asyncTearDown(self):
        await self.channel.close()
        for writer in self.connections:
            writer.close()
            await writer.wait_closed()
        for server in (self.relay, self.server, self.upstream):
            server.close()
            await server.wait_closed()
        await asyncio.sleep(.01)
        self.assertEqual(self.instance.inspection_storage, 0)

    async def rejected(self, payload):
        stream = await self.channel.open(b'allowed.test:443')
        await stream.send(payload)
        await stream.eof()
        try:
            data = await asyncio.wait_for(stream.read(), 2)
        except mux.StreamClosed:
            data = b''
        self.assertEqual(data, b'')
        await stream.close()
        self.assertEqual(bytes(self.received[-1]), b'')
        self.assertFalse(self.channel.closed)

    async def accepted(self, payload):
        stream = await self.channel.open(b'allowed.test:443')
        for index in range(0, len(payload), 7):
            await stream.send(payload[index:index + 7])
        result = bytearray()
        while len(result) < len(payload):
            result.extend(await asyncio.wait_for(stream.read(), 2))
        self.assertEqual(result, payload)
        await stream.close()


class TLSProxyTests(ProxyHarness):
    async def test_direct_mux_rejection_zero_upstream_bytes_and_reuse(self):
        for payload in (records(message(sni(b'other.test'))), b'not-tls', records(message(b'')),
                        records(message(sni() + extension(0xfe0d, b'grease'))), records(message(sni() * 2)),
                        records(message(sni(b'secret-token.test'))), records(message(sni(b'secret\n.test')))):
            await self.rejected(payload)
        await self.accepted(records(message()) + b'ordered-trailing-bytes')
        self.assertNotIn('other.test', repr(self.audit))
        self.assertNotIn('grease', repr(self.audit))
        self.assertNotIn('secret', repr(self.audit))
        self.assertIn('tls-identity', repr(self.audit))
        self.assertIn('tls-ech', repr(self.audit))

    async def test_traffic_log_records_tunnel_open_close_and_denials(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        payload = records(message()) + b'tunnel-bytes'
        await self.accepted(payload)
        with self.assertRaises(mux.StreamClosed):
            stream = await self.channel.open(b'denied.test:443')
            await asyncio.wait_for(stream.read(), 2)
        for _ in range(100):
            entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
            if len(entries) == 3:
                break
            await asyncio.sleep(.02)
        [denied] = [entry for entry in entries if entry['outcome'] == 'denied']
        opened, closed = [entry for entry in entries if entry['outcome'] != 'denied']
        self.assertEqual({key: opened[key] for key in ('kind', 'method', 'host', 'port', 'outcome', 'status', 'path')},
                         {'kind': 'connect', 'method': 'CONNECT', 'host': 'allowed.test', 'port': 443,
                          'outcome': 'allowed', 'status': 'open', 'path': ''})
        self.assertEqual((closed['outcome'], closed['bytes_out'], closed['bytes_in']), ('closed', len(payload), len(payload)))
        self.assertGreaterEqual(closed['duration_ms'], 0)
        self.assertEqual(closed['reason'], '')
        self.assertEqual(denied, {'time': denied['time'], 'session': 'synthetic-session', 'kind': 'connect',
                                  'outcome': 'denied', 'host': 'denied.test', 'port': 443, 'reason': 'policy-denied'})
        self.assertIn('policy-denied', self.instance.audit.denials.read_text())
        self.assertNotIn(b'tunnel-bytes', self.instance.audit.path.read_bytes())

    async def test_admitted_transport_failure_retains_close_id_and_sanitized_reason(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        self.instance.grants[('allowed.test', 443)] = 'fixture-id'
        payload = records(message())
        for error in (ConnectionResetError('private upstream details'), asyncio.TimeoutError('private deadline')):
            with self.subTest(error=type(error).__name__):
                with patch('proxy.bridge', side_effect=error):
                    stream = await self.channel.open(b'allowed.test:443')
                    await stream.send(payload)
                    await asyncio.wait_for(stream.remote_done.wait(), 2)
                entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
                opened, closed = entries[-2:]
                self.assertEqual([entry['outcome'] for entry in entries], ['allowed', 'closed'] * (len(entries) // 2))
                self.assertEqual(set(opened), set(closed))
                self.assertEqual(set(closed), {'time', 'session', 'kind', 'id', 'method', 'host', 'port',
                                              'path', 'outcome', 'status', 'bytes_out', 'bytes_in', 'duration_ms', 'reason'})
                self.assertEqual((opened['id'], closed['id']), ('fixture-id', 'fixture-id'))
                self.assertEqual((closed['reason'], closed['path'], closed['status']), ('connection-failure', '', 'closed'))
                self.assertEqual(closed['bytes_out'], len(payload))
                self.assertGreater(closed['bytes_in'], 0)
                self.assertNotIn('private', self.instance.audit.path.read_text())
                self.assertFalse(self.channel.closed)

    async def test_pre_open_connection_failure_and_tls_rejection_remain_denials(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        self.instance.grants[('allowed.test', 443)] = 'fixture-id'
        with patch.object(self.instance, 'connect', side_effect=OSError('private address')):
            with self.assertRaises(mux.StreamClosed) as caught:
                await self.channel.open(b'allowed.test:443')
            self.assertEqual(caught.exception.reason, b'unavailable')
        await self.rejected(records(message(sni(b'wrong.test'))))
        entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
        self.assertEqual([entry['outcome'] for entry in entries], ['denied', 'allowed', 'denied', 'closed'])
        for entry in (entries[0], entries[2]):
            self.assertEqual(set(entry), {'time', 'session', 'kind', 'outcome', 'host', 'port', 'reason'})
        self.assertEqual((entries[0]['reason'], entries[2]['reason']), ('connection-failure', 'tls-identity'))
        self.assertEqual(entries[-1]['id'], 'fixture-id')
        self.assertEqual(entries[-1]['bytes_out'], 0)
        self.assertNotIn('private', self.instance.audit.path.read_text())
        self.assertNotIn('wrong.test', self.instance.audit.path.read_text())

    async def test_actual_connect_relay_progress_and_exact_forwarding(self):
        reader, writer = await asyncio.open_connection('127.0.0.1', self.relay.sockets[0].getsockname()[1])
        writer.write(b'CONNECT allowed.test:443 HTTP/1.1\r\n\r\n')
        await writer.drain()
        response = await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), 2)
        self.assertIn(b'200', response)
        self.assertEqual(bytes(self.received[-1]), b'')
        wire = records(message(), 1)
        writer.write(wire)
        await writer.drain()
        self.assertEqual(await asyncio.wait_for(reader.readexactly(len(wire)), 2), wire)
        writer.close()
        await writer.wait_closed()

    async def test_absolute_timeout_overflow_and_concurrent_progress(self):
        with patch('proxy.INSPECTION_TIMEOUT', .08):
            stream = await self.channel.open(b'allowed.test:443')
            async def trickle():
                try:
                    for byte in records(message()):
                        await stream.send(bytes([byte]))
                        await asyncio.sleep(.02)
                except mux.StreamClosed:
                    pass
            sending = asyncio.create_task(trickle())
            await self.accepted(records(message()))
            try:
                await asyncio.wait_for(stream.read(), 1)
            except mux.StreamClosed:
                pass
            await sending
            await stream.close()
        self.assertIn('tls-timeout', repr(self.audit))
        await self.rejected(b'\x16\x03\x03\0\x04\x01\x01\0\0')
        self.assertIn('tls-overflow', repr(self.audit))

    async def test_channel_death_releases_inspection(self):
        streams = await asyncio.gather(*(self.channel.open(b'allowed.test:443') for _ in range(64)))
        await asyncio.sleep(.01)
        self.assertEqual(self.instance.inspection_storage, 64 * tls.STORAGE)
        await self.channel.close()
        for _ in range(100):
            if self.instance.inspection_storage == 0:
                break
            await asyncio.sleep(.01)
        self.assertEqual(self.instance.inspection_storage, 0)

    async def test_inspection_storage_limit_fails_closed(self):
        # Reserve the complete bounded session budget, then exercise overflow.
        self.instance.inspection_storage = tls.STORAGE * proxy.MAX_CONNECTIONS
        try:
            try:
                stream = await self.channel.open(b'allowed.test:443')
            except mux.StreamClosed:
                pass
            else:
                try:
                    await asyncio.wait_for(stream.read(), 2)
                except mux.StreamClosed:
                    pass
                await stream.close()
            self.assertEqual(bytes(self.received[-1]), b'')
            self.assertIn('tls-overflow', repr(self.audit))
        finally:
            self.instance.inspection_storage = 0

    # Retried ClientHello binding (TLS 1.3 HelloRetryRequest) --------------------

    def answering(self, first, response, then_echo=True):
        """Upstream that answers the first `first` bytes with `response`, then echoes."""
        async def script(reader, writer, data):
            while len(data) < first:
                part = await reader.read(16384)
                if not part:
                    return
                data.extend(part)
            for index in range(0, len(response), 3):
                writer.write(response[index:index + 3])
                await writer.drain()
            while part := await reader.read(16384):
                data.extend(part)
                if then_echo:
                    writer.write(part)
                    await writer.drain()
        return script

    async def read_exactly(self, stream, size):
        result = bytearray()
        while len(result) < size:
            part = await asyncio.wait_for(stream.read(), 2)
            self.assertTrue(part, 'stream ended early')
            result.extend(part)
        return bytes(result)

    async def closed(self, stream):
        try:
            while await asyncio.wait_for(stream.read(), 2):
                pass
        except mux.StreamClosed:
            pass
        await stream.close()

    async def test_retry_with_matching_name_is_forwarded_once_in_order(self):
        first = records(message(sni(b'Allowed.Test')))
        second = records(message(sni(b'allowed.test.')), 9)
        for early, middle in ((b'', CCS), (EARLY, CCS), (EARLY, b''), (b'', CCS + EARLY)):
            with self.subTest(early=bool(early), middle=len(middle)):
                self.scripts.append(self.answering(len(first), HRR))
                stream = await self.channel.open(b'allowed.test:443')
                await stream.send(first + early)
                self.assertEqual(await self.read_exactly(stream, len(HRR)), HRR)
                for index in range(0, len(middle + second), 11):
                    await stream.send((middle + second)[index:index + 11])
                flight = early + middle + second
                self.assertEqual(await self.read_exactly(stream, len(flight)), flight)
                await stream.send(b'\x17\x03\x03\0\x02ok')
                self.assertEqual(await self.read_exactly(stream, 7), b'\x17\x03\x03\0\x02ok')
                self.assertEqual(bytes(self.received[-1]), first + flight + b'\x17\x03\x03\0\x02ok')
                await stream.close()

    async def test_retry_with_another_identity_is_rejected_before_forwarding(self):
        first = records(message())
        cases = ((records(message(sni(b'other.test'))), 'tls-retry-identity'),
                 (CCS + records(message(b'')), 'tls-retry-identity'),
                 (records(message(sni() + extension(0xfe0d, b''))), 'tls-ech'),
                 (record(21, b'\x02\x28'), 'tls-malformed'),
                 (records(message() + b'\x01\0\0\0'), 'tls-malformed'),
                 (b'not-tls-at-all', 'tls-malformed'))
        for second, reason in cases:
            with self.subTest(reason=reason, second=second[:6]):
                self.audit.clear()
                self.scripts.append(self.answering(len(first), HRR))
                stream = await self.channel.open(b'allowed.test:443')
                await stream.send(first)
                self.assertEqual(await self.read_exactly(stream, len(HRR)), HRR)
                await stream.send(second)
                await self.closed(stream)
                await asyncio.sleep(.02)
                # Not one byte of the retried hello reached the upstream.
                self.assertEqual(bytes(self.received[-1]), first)
                self.assertEqual(self.audit, [(reason, 'allowed.test', 443)])
                self.assertNotIn('other.test', repr(self.audit))

    async def test_second_hello_sent_before_the_retry_is_held(self):
        first = records(message())
        other = records(message(sni(b'other.test')))
        self.scripts.append(self.answering(len(first), HRR))
        stream = await self.channel.open(b'allowed.test:443')
        await stream.send(first + CCS + other)
        self.assertEqual(await self.read_exactly(stream, len(HRR)), HRR)
        await self.closed(stream)
        await asyncio.sleep(.02)
        self.assertEqual(bytes(self.received[-1]), first)
        self.assertIn('tls-retry-identity', repr(self.audit))
        # The same pipelined flight with the authorized name is released after the retry.
        second = records(message())
        self.scripts.append(self.answering(len(first), HRR))
        stream = await self.channel.open(b'allowed.test:443')
        await stream.send(first + CCS + second)
        self.assertEqual(await self.read_exactly(stream, len(HRR) + len(CCS + second)), HRR + CCS + second)
        self.assertEqual(bytes(self.received[-1]), first + CCS + second)
        await stream.close()

    async def test_no_retry_releases_held_bytes_and_stays_opaque(self):
        first = records(message())
        flights = {
            'tls13': (server_hello(), EARLY + b'held-bytes', record(22, b'\x01' + b'x' * 40) + EARLY),
            'tls12': (server_hello(b'\x12' * 32) + record(22, b'\x0e\0\0\0'), b'',
                      record(22, b'\x10\0\0\x02xy') + CCS + record(22, b'\x01encrypted-finished')),
            'alert': (record(21, b'\x02\x28'), b'anything', b'more'),
        }
        for name, (response, held, later) in flights.items():
            with self.subTest(name):
                self.scripts.append(self.answering(len(first), response))
                stream = await self.channel.open(b'allowed.test:443')
                await stream.send(first + held)
                self.assertEqual(await self.read_exactly(stream, len(response) + len(held)), response + held)
                await stream.send(later)
                self.assertEqual(await self.read_exactly(stream, len(later)), later)
                self.assertEqual(bytes(self.received[-1]), first + held + later)
                await stream.close()

    async def test_retry_gate_deadline_eof_and_overflow(self):
        first = records(message())
        async def silent(reader, writer, data):
            while part := await reader.read(16384):
                data.extend(part)
        with patch('proxy.INSPECTION_TIMEOUT', .1):
            # The upstream never answers: held bytes are discarded at the deadline.
            self.scripts.append(silent)
            stream = await self.channel.open(b'allowed.test:443')
            await stream.send(first + CCS)
            await self.closed(stream)
            self.assertEqual(bytes(self.received[-1]), first)
            self.assertIn('tls-timeout', repr(self.audit))
            # A retry is answered, but the second hello never completes.
            self.audit.clear()
            self.scripts.append(self.answering(len(first), HRR))
            stream = await self.channel.open(b'allowed.test:443')
            await stream.send(first)
            self.assertEqual(await self.read_exactly(stream, len(HRR)), HRR)
            await stream.send(records(message())[:20])
            await self.closed(stream)
            self.assertEqual(bytes(self.received[-1]), first)
            self.assertIn('tls-timeout', repr(self.audit))
        # Premature end after the retry.
        self.audit.clear()
        self.scripts.append(self.answering(len(first), HRR))
        stream = await self.channel.open(b'allowed.test:443')
        await stream.send(first)
        self.assertEqual(await self.read_exactly(stream, len(HRR)), HRR)
        await stream.send(records(message())[:20])
        await stream.eof()
        await self.closed(stream)
        self.assertEqual(bytes(self.received[-1]), first)
        self.assertIn('tls-malformed', repr(self.audit))
        # Held bytes beyond the fixed buffer before the upstream decides.
        self.audit.clear()
        self.scripts.append(silent)
        stream = await self.channel.open(b'allowed.test:443')
        await stream.send(first)
        try:
            for _ in range(tls.MAX_WIRE // 16384 + 2):
                await stream.send(record(23, b'x' * 16384))
        except mux.StreamClosed:
            pass
        await self.closed(stream)
        self.assertEqual(bytes(self.received[-1]), first)
        self.assertIn('tls-overflow', repr(self.audit))

    async def test_concurrent_retry_failure_leaves_other_tunnels_working(self):
        first = records(message())
        self.scripts.extend([self.answering(len(first), HRR), self.answering(len(first), HRR)])
        bad = await self.channel.open(b'allowed.test:443')
        good = await self.channel.open(b'allowed.test:443')
        await asyncio.gather(bad.send(first), good.send(first))
        self.assertEqual(await self.read_exactly(bad, len(HRR)), HRR)
        self.assertEqual(await self.read_exactly(good, len(HRR)), HRR)
        await bad.send(records(message(sni(b'other.test'))))
        await self.closed(bad)
        second = CCS + records(message())
        await good.send(second)
        self.assertEqual(await self.read_exactly(good, len(second)), second)
        await self.accepted(records(message()) + b'third-tunnel')
        await good.close()
        self.assertFalse(self.channel.closed)
        for _ in range(100):
            if self.instance.inspection_storage == 0:
                break
            await asyncio.sleep(.01)
        self.assertEqual(self.instance.inspection_storage, 0)

    async def test_real_openssl_retry_binding(self):
        """A real OpenSSL server accepts a switched retried SNI; the proxy must not let it through."""
        with tempfile.TemporaryDirectory() as directory:
            cert = certificate(Path(directory))
            if cert is None:
                self.skipTest('openssl CLI unavailable for a controlled certificate')
            # Unfiltered positive control: OpenSSL answers a retried hello naming another host.
            server, s_in, s_out, names = retrying_server(cert)
            _, _, _, first = client_flight(cert, 'allowed.test')
            s_in.write(first)
            step(server)
            retry = s_out.read()
            self.assertEqual(retry[11:43], tls.HELLO_RETRY_RANDOM)
            _, _, _, switched = client_flight(cert, 'alternate.test', 'prime256v1')
            s_in.write(CCS + switched)
            step(server)
            self.assertEqual(s_out.read()[5], 2, 'control: server answered the switched hello')
            self.assertEqual(names, ['allowed.test', 'alternate.test'])

            async def serve(reader, writer, data):
                server, s_in, s_out, names = retrying_server(cert)
                done = False
                while not done:
                    part = await reader.read(16384)
                    if not part:
                        return
                    data.extend(part)
                    s_in.write(part)
                    done = step(server)
                    if out := s_out.read():
                        writer.write(out)
                        await writer.drain()
                if out := s_out.read():
                    writer.write(out)
                    await writer.drain()
                server.write(b'served:' + ','.join(names).encode())
                writer.write(s_out.read())
                await writer.drain()
                while part := await reader.read(16384):
                    data.extend(part)

            # Through the proxy: the genuine retried handshake completes with verification.
            self.scripts.append(serve)
            stream = await self.channel.open(b'allowed.test:443')
            client, c_in, c_out, flight = client_flight(cert, 'allowed.test')
            await stream.send(flight)
            plain = b''
            while not plain:
                c_in.write(await asyncio.wait_for(stream.read(), 2))
                if step(client) or c_out.pending:
                    if c_out.pending:
                        await stream.send(c_out.read())
                    try:
                        plain = client.read(1024)
                    except ssl.SSLWantReadError:
                        pass
            self.assertEqual(plain, b'served:allowed.test,allowed.test')
            self.assertTrue(client.getpeercert())
            await stream.close()

            # Through the proxy: the switched retried hello never reaches the server.
            self.audit.clear()
            self.scripts.append(serve)
            stream = await self.channel.open(b'allowed.test:443')
            await stream.send(first)
            response = bytearray()
            while len(response) < 5 or len(response) < 5 + int.from_bytes(response[3:5], 'big'):
                response.extend(await asyncio.wait_for(stream.read(), 2))
            self.assertEqual(bytes(response[11:43]), tls.HELLO_RETRY_RANDOM)
            await stream.send(CCS + switched)
            await self.closed(stream)
            await asyncio.sleep(.02)
            self.assertEqual(bytes(self.received[-1]), first)
            self.assertEqual(self.audit, [('tls-retry-identity', 'allowed.test', 443)])


if __name__ == '__main__':
    unittest.main()


GRANT = {'id': '0a1b2c3d', 'host': 'granted.test'}


class TunnelGrantProxyTests(ProxyHarness):
    """Project tunnel grants in mirror and provider proxies (project-egress-acl, design D4)."""

    def make_proxy(self, audit):
        return proxy.Proxy(None, audit, mirror_profiles={}, tunnels=[GRANT])

    def traffic(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        return self.instance.audit

    async def entries(self, count):
        for _ in range(100):
            entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
            if len(entries) >= count:
                return entries
            await asyncio.sleep(.02)
        return entries

    async def denied(self, authority):
        with self.assertRaises(mux.StreamClosed):
            stream = await self.channel.open(authority)
            await asyncio.wait_for(stream.read(), 2)

    async def test_mirror_proxy_without_grants_denies_every_connect(self):
        self.instance = proxy.Proxy(None, None, mirror_profiles={})
        self.assertTrue(self.instance.provider)
        self.assertEqual(self.instance.rules, {})
        for host, port in (('example.com', 443), ('granted.test', 443), ('allowed.test', 443)):
            with patch('proxy.resolve') as resolver, self.assertRaises(proxy.Rejected) as raised:
                await self.instance.connect(host, port)
            resolver.assert_not_called()
            self.assertEqual(raised.exception.reason, 'policy-denied')

    async def test_denied_connect_in_a_mirror_session_is_recorded(self):
        audit = self.traffic()
        await self.denied(b'example.com:443')
        [entry] = await self.entries(1)
        self.assertEqual(entry, {'time': entry['time'], 'session': 'synthetic-session', 'kind': 'connect',
                                 'outcome': 'denied', 'host': 'example.com', 'port': 443, 'reason': 'policy-denied'})
        self.assertIn('policy-denied', audit.denials.read_text())
        self.assertEqual(self.received, [])

    async def test_granted_host_is_admitted_with_matching_sni_and_names_its_grant(self):
        self.assertEqual(self.instance.rules, {('granted.test', 443): None})
        audit = self.traffic()
        payload = records(message(sni(b'granted.test'))) + b'tunnel-bytes'
        stream = await self.channel.open(b'granted.test:443')
        await stream.send(payload)
        result = bytearray()
        while len(result) < len(payload):
            result.extend(await asyncio.wait_for(stream.read(), 2))
        self.assertEqual(result, payload)
        await stream.close()
        opened, closed = await self.entries(2)
        for entry in (opened, closed):
            self.assertEqual({key: entry[key] for key in ('kind', 'id', 'method', 'host', 'port', 'path')},
                             {'kind': 'connect', 'id': GRANT['id'], 'method': 'CONNECT', 'host': 'granted.test',
                              'port': 443, 'path': ''})
        self.assertEqual((opened['outcome'], closed['outcome']), ('allowed', 'closed'))
        self.assertEqual((closed['bytes_out'], closed['bytes_in']), (len(payload), len(payload)))
        self.assertGreaterEqual(closed['duration_ms'], 0)
        self.assertNotIn(b'tunnel-bytes', audit.path.read_bytes())
        # Another port of the granted host stays outside the allowlist.
        await self.denied(b'granted.test:8443')

    async def test_mismatched_sni_inside_a_granted_tunnel_forwards_nothing(self):
        stream = await self.channel.open(b'granted.test:443')
        await stream.send(records(message(sni(b'other.test'))))
        await stream.eof()
        try:
            data = await asyncio.wait_for(stream.read(), 2)
        except mux.StreamClosed:
            data = b''
        self.assertEqual(data, b'')
        await stream.close()
        self.assertEqual(bytes(self.received[-1]), b'')
        self.assertIn('tls-identity', repr(self.audit))

    async def test_granted_host_resolving_to_special_addresses_is_refused(self):
        self.instance.connect = self.original_connect
        for address in ('10.0.0.5', '127.0.0.1', '169.254.169.254', '192.168.1.1', 'fd00::1', '::1'):
            family = socket.AF_INET6 if ':' in address else socket.AF_INET
            answer = [(family, socket.SOCK_STREAM, socket.IPPROTO_TCP, '', (address, 443))]
            with self.subTest(address=address), patch('socket.getaddrinfo', return_value=answer), \
                    patch('socket.socket', side_effect=AssertionError('connected to a special address')):
                with self.assertRaises(proxy.Rejected) as raised:
                    await self.instance.connect('granted.test', 443)
                self.assertEqual(raised.exception.reason, 'unsafe-address')



class ProviderTunnelGrantProxyTests(ProxyHarness):
    """A provider proxy's allowlist: the profile's destinations plus the project's tunnel grants."""

    LOCAL = {'host': 'local.test', 'port': 8443, 'addresses': ['127.0.0.1']}

    def make_proxy(self, audit):
        self.profile = {'destinations': [{'host': 'allowed.test', 'port': 443}, dict(self.LOCAL)]}
        return proxy.Proxy(self.profile, audit, tunnels=[GRANT, {'id': '11112222', 'host': 'allowed.test'},
                                                         {'id': '33334444', 'host': 'local.test'}])

    async def test_provider_proxy_admits_its_destinations_and_a_grant(self):
        instance = self.instance
        self.assertEqual(instance.rules, {('allowed.test', 443): None, ('local.test', 8443): ['127.0.0.1'],
                                          ('granted.test', 443): None, ('local.test', 443): None})
        # A grant for a profile destination stays a provider tunnel; grant-only ones name their grant.
        self.assertEqual(instance.grants, {('granted.test', 443): GRANT['id'], ('local.test', 443): '33334444'})
        self.assertEqual(self.profile['destinations'][1], self.LOCAL)
        self.assertTrue(instance.provider)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        await self.accepted(records(message()))
        stream = await self.channel.open(b'granted.test:443')
        payload = records(message(sni(b'granted.test')))
        await stream.send(payload)
        result = bytearray()
        while len(result) < len(payload):
            result.extend(await asyncio.wait_for(stream.read(), 2))
        await stream.close()
        with self.assertRaises(mux.StreamClosed):
            stream = await self.channel.open(b'example.com:443')
            await asyncio.wait_for(stream.read(), 2)
        for _ in range(100):
            entries = [json.loads(line) for line in instance.audit.path.read_text().splitlines()]
            if len(entries) >= 5:
                break
            await asyncio.sleep(.02)
        self.assertEqual({(entry['host'], entry['id']) for entry in entries if entry['outcome'] != 'denied'},
                         {('allowed.test', ''), ('granted.test', GRANT['id'])})
        self.assertEqual([(entry['host'], entry['reason']) for entry in entries if entry['outcome'] == 'denied'],
                         [('example.com', 'policy-denied')])


LOCAL_ENTRY_URLS = (
    'http://192.168.1.50:11434',
    'https://local.lan:8443',
    'https://192.168.1.60:8443',
    'http://plain.lan:8080',
)


class LocalEndpointProxyTests(ProxyHarness):
    """HTTPS local endpoint tunnels, IP-literal binding and records (design D8, D10)."""

    def make_proxy(self, audit):
        self.local_entries = [local_endpoints.entry(url) for url in LOCAL_ENTRY_URLS]
        return proxy.Proxy(None, audit, mirror_profiles={}, local=self.local_entries)

    async def connect(self, host, port):
        if (host, port) in self.instance.rules:
            return await super().connect(host, port)
        if (host, port) in self.instance.local:
            return await asyncio.open_connection('127.0.0.1', self.upstream.sockets[0].getsockname()[1])
        raise proxy.Rejected('policy-denied', host, port)

    def answering(self, first, response, then_echo=True):
        async def script(reader, writer, data):
            while len(data) < first:
                part = await reader.read(16384)
                if not part:
                    return
                data.extend(part)
            for index in range(0, len(response), 3):
                writer.write(response[index:index + 3])
                await writer.drain()
            while part := await reader.read(16384):
                data.extend(part)
                if then_echo:
                    writer.write(part)
                    await writer.drain()
        return script

    async def read_exactly(self, stream, size):
        result = bytearray()
        while len(result) < size:
            part = await asyncio.wait_for(stream.read(), 2)
            self.assertTrue(part, 'stream ended early')
            result.extend(part)
        return bytes(result)

    async def closed(self, stream):
        try:
            while await asyncio.wait_for(stream.read(), 2):
                pass
        except mux.StreamClosed:
            pass
        await stream.close()

    async def local_rejected(self, authority, payload):
        stream = await self.channel.open(authority)
        await stream.send(payload)
        await stream.eof()
        try:
            data = await asyncio.wait_for(stream.read(), 2)
        except mux.StreamClosed:
            data = b''
        self.assertEqual(data, b'')
        await stream.close()
        self.assertEqual(bytes(self.received[-1]), b'')

    async def local_accepted(self, authority, payload):
        stream = await self.channel.open(authority)
        for index in range(0, len(payload), 7):
            await stream.send(payload[index:index + 7])
        result = bytearray()
        while len(result) < len(payload):
            result.extend(await asyncio.wait_for(stream.read(), 2))
        self.assertEqual(bytes(result), payload)
        await stream.close()

    async def test_dns_named_local_endpoint_binds_initial_and_retried_sni(self):
        payload = records(message(sni(b'local.lan'))) + b'tunnel-bytes'
        await self.local_accepted(b'local.lan:8443', payload)
        self.assertEqual(self.audit, [])
        self.audit.clear()
        await self.local_rejected(b'local.lan:8443', records(message(sni(b'other.lan'))))
        self.assertEqual(self.audit, [('tls-identity', 'local.lan', 8443)])
        self.audit.clear()
        first = records(message(sni(b'local.lan')))
        self.scripts.append(self.answering(len(first), HRR))
        stream = await self.channel.open(b'local.lan:8443')
        await stream.send(first)
        self.assertEqual(await self.read_exactly(stream, len(HRR)), HRR)
        await stream.send(records(message(sni(b'other.lan'))))
        await self.closed(stream)
        await asyncio.sleep(.02)
        self.assertEqual(self.audit, [('tls-retry-identity', 'local.lan', 8443)])
        self.assertEqual(bytes(self.received[-1]), first)

    async def test_ip_literal_endpoint_requires_absent_sni_and_rejects_ech_or_plaintext(self):
        await self.local_accepted(b'192.168.1.60:8443',
                                  records(message(extensions=b'')) + b'literal-bytes')
        self.assertEqual(self.audit, [])
        cases = (
            (records(message(sni(b'192.168.1.60'))), 'tls-identity'),
            (records(message(sni(b'example.test'))), 'tls-identity'),
            (records(message(sni() + extension(0xfe0d, b'grease'))), 'tls-ech'),
            (records(message(extensions=extension(0xfe0d, b''))), 'tls-ech'),
            (records(message(extensions=extension(0xffce, b''))), 'tls-ech'),
            (b'GET / HTTP/1.1\r\n\r\n', 'tls-malformed'),
            (records(message(version=b'\x03\x02', extensions=b'')), 'tls-unsupported'),
        )
        for payload, reason in cases:
            with self.subTest(reason=reason, size=len(payload)):
                self.audit.clear()
                await self.local_rejected(b'192.168.1.60:8443', payload)
                self.assertEqual(self.audit, [(reason, '192.168.1.60', 8443)])
        # A retried ClientHello for an IP literal must also omit server_name.
        self.audit.clear()
        first = records(message(extensions=b''))
        self.scripts.append(self.answering(len(first), HRR))
        stream = await self.channel.open(b'192.168.1.60:8443')
        await stream.send(first)
        self.assertEqual(await self.read_exactly(stream, len(HRR)), HRR)
        await stream.send(records(message(sni(b'example.test'))))
        await self.closed(stream)
        await asyncio.sleep(.02)
        self.assertEqual(self.audit, [('tls-retry-identity', '192.168.1.60', 8443)])
        self.assertEqual(bytes(self.received[-1]), first)

    async def test_connect_to_http_only_endpoint_is_local_scheme_and_unknown_literal_invalid(self):
        with self.assertRaises(mux.StreamClosed) as caught:
            await self.channel.open(b'192.168.1.50:11434')
        self.assertEqual(caught.exception.reason, b'denied')
        self.assertEqual(self.audit, [('local-scheme', '192.168.1.50', 11434)])
        self.assertEqual(self.received, [])
        self.audit.clear()
        with self.assertRaises(mux.StreamClosed) as caught:
            await self.channel.open(b'10.9.8.7:443')
        self.assertEqual(caught.exception.reason, b'invalid')
        self.assertEqual(self.audit, [('invalid-request', '10.9.8.7', 443)])
        self.assertEqual(self.received, [])

    async def test_local_name_resolving_outside_class_is_refused_with_local_address(self):
        self.instance.connect = self.original_connect
        for address in ('8.8.8.8', '127.0.0.1', '169.254.169.254', '10.0.0.1 8.8.8.8'):
            self.audit.clear()
            answers = []
            for text in address.split():
                family = socket.AF_INET6 if ':' in text else socket.AF_INET
                sockaddr = (text, 8443, 0, 0) if family == socket.AF_INET6 else (text, 8443)
                answers.append((family, socket.SOCK_STREAM, socket.IPPROTO_TCP, '', sockaddr))
            with self.subTest(address=address), patch('socket.getaddrinfo', return_value=answers), \
                    patch('socket.socket', side_effect=AssertionError('connected')):
                with self.assertRaises(mux.StreamClosed) as caught:
                    await self.channel.open(b'local.lan:8443')
                self.assertEqual(caught.exception.reason, b'denied')
                self.assertEqual(self.audit, [('local-address', 'local.lan', 8443)])
        # A literal endpoint is checked against the class without DNS.
        instance = proxy.Proxy(None, None, mirror_profiles={}, local=[])
        instance.local[('127.0.0.1', 80)] = ('http', 'deadbeef')
        with patch('socket.getaddrinfo', side_effect=AssertionError('resolved literal')), \
                self.assertRaises(proxy.Rejected) as raised:
            await instance.connect('127.0.0.1', 80)
        self.assertEqual(raised.exception.reason, 'local-address')

    async def test_local_tunnel_records_carry_the_endpoint_id_and_empty_path(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        payload = records(message(sni(b'local.lan'))) + b'local-tunnel-bytes'
        await self.local_accepted(b'local.lan:8443', payload)
        for _ in range(100):
            entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
            if len(entries) == 2:
                break
            await asyncio.sleep(.02)
        endpoint_id = local_endpoints.entry('https://local.lan:8443')['id']
        for entry in entries:
            self.assertEqual({key: entry[key] for key in ('kind', 'id', 'method', 'host', 'port', 'path')},
                             {'kind': 'connect', 'id': endpoint_id, 'method': 'CONNECT', 'host': 'local.lan',
                              'port': 8443, 'path': ''})
        self.assertEqual([entry['outcome'] for entry in entries], ['allowed', 'closed'])
        self.assertEqual((entries[1]['bytes_out'], entries[1]['bytes_in']), (len(payload), len(payload)))
        self.assertNotIn(b'local-tunnel-bytes', self.instance.audit.path.read_bytes())


class LocalEndpointPrecedenceTests(LocalEndpointProxyTests):
    """A tunnel grant on the same host and port keeps its own rules (design D11)."""

    GRANT = {'id': '77778888', 'host': 'granted.test'}

    def make_proxy(self, audit):
        self.local_entries = [local_endpoints.entry(url) for url in (
            *LOCAL_ENTRY_URLS, 'https://granted.test:443')]
        return proxy.Proxy(None, audit, mirror_profiles={}, tunnels=[self.GRANT], local=self.local_entries)

    async def test_tunnel_grant_takes_precedence_for_policy_and_record_id(self):
        self.assertEqual(self.instance.rules, {('granted.test', 443): None})
        self.assertEqual(self.instance.grants, {('granted.test', 443): self.GRANT['id']})
        self.assertIn(('granted.test', 443), self.instance.local)
        self.instance.connect = self.original_connect
        answer = [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, '', ('10.0.0.5', 443))]
        with patch('socket.getaddrinfo', return_value=answer), self.assertRaises(proxy.Rejected) as raised:
            await self.instance.connect('granted.test', 443)
        self.assertEqual(raised.exception.reason, 'unsafe-address')
        # Through the tunnel, the grant ID is recorded, not the local endpoint ID.
        self.instance.connect = self.connect
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        payload = records(message(sni(b'granted.test'))) + b'grant-bytes'
        stream = await self.channel.open(b'granted.test:443')
        await stream.send(payload)
        result = bytearray()
        while len(result) < len(payload):
            result.extend(await asyncio.wait_for(stream.read(), 2))
        self.assertEqual(bytes(result), payload)
        await stream.close()
        for _ in range(100):
            entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
            if len(entries) == 2:
                break
            await asyncio.sleep(.02)
        self.assertEqual({entry['id'] for entry in entries}, {self.GRANT['id']})
        self.assertNotEqual(local_endpoints.entry('https://granted.test:443')['id'], self.GRANT['id'])


class _AuditedHarness(ProxyHarness):
    """Shared helpers for the audited proxy tests; no tests of its own."""

    def make_proxy(self, audit):
        return proxy.Proxy(None, audit, mirror_profiles={}, audited=True)

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.connected = []
        self.instance.connect = self.original_connect
        self.instance.connect_addresses = self.connect_addresses

    async def connect_addresses(self, addresses, host, port):
        self.connected.append((addresses, host, port))
        return await asyncio.open_connection('127.0.0.1', self.upstream.sockets[0].getsockname()[1])

    def answering(self, first, response):
        async def script(reader, writer, data):
            while len(data) < first:
                part = await reader.read(16384)
                if not part:
                    return
                data.extend(part)
            for index in range(0, len(response), 3):
                writer.write(response[index:index + 3])
                await writer.drain()
            while part := await reader.read(16384):
                data.extend(part)
                writer.write(part)
                await writer.drain()
        return script

    async def read_exactly(self, stream, size):
        result = bytearray()
        while len(result) < size:
            part = await asyncio.wait_for(stream.read(), 2)
            self.assertTrue(part, 'stream ended early')
            result.extend(part)
        return bytes(result)

    async def closed(self, stream):
        try:
            while await asyncio.wait_for(stream.read(), 2):
                pass
        except mux.StreamClosed:
            pass
        await stream.close()

    async def denied(self, authority):
        try:
            stream = await self.channel.open(authority)
            await asyncio.wait_for(stream.read(), 2)
        except mux.StreamClosed as error:
            return error.reason
        self.fail('refused CONNECT opened a stream')


class AuditedProxyTests(_AuditedHarness):
    """Audited public HTTPS rule, special-address refusal and TLS checks (design D3)."""

    async def test_public_https_admitted_with_matching_sni_and_empty_id_records(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        payload = records(message(sni(b'public.test'))) + b'public-bytes'
        with patch('socket.getaddrinfo', return_value=dns_answers('93.184.215.14')):
            stream = await self.channel.open(b'public.test:443')
            for index in range(0, len(payload), 7):
                await stream.send(payload[index:index + 7])
            result = bytearray()
            while len(result) < len(payload):
                result.extend(await asyncio.wait_for(stream.read(), 2))
            self.assertEqual(bytes(result), payload)
            await stream.close()
        self.assertEqual(self.connected[0][1:], ('public.test', 443))
        for _ in range(100):
            entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
            if len(entries) == 2:
                break
            await asyncio.sleep(.02)
        self.assertEqual([entry['outcome'] for entry in entries], ['allowed', 'closed'])
        for entry in entries:
            self.assertEqual({key: entry[key] for key in ('kind', 'id', 'method', 'host', 'port', 'path')},
                             {'kind': 'connect', 'id': '', 'method': 'CONNECT', 'host': 'public.test',
                              'port': 443, 'path': ''})
        self.assertEqual((entries[1]['bytes_out'], entries[1]['bytes_in']), (len(payload), len(payload)))
        self.assertFalse(self.instance.audit.denials.exists())

    async def test_denials_then_fast_tls_local_http_and_mirror_on_one_channel(self):
        from mirror_policy import profile
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        endpoint = local_endpoints.entry('http://local.test:19001')
        self.instance.local[('local.test', 19001)] = ('http', endpoint['id'])
        self.instance.mirror_profiles['fixture'] = profile({
            'schema': 1, 'name': 'fixture', 'revision': '1', 'default': False,
            'upstreams': [{'id': 'rpm', 'ecosystem': 'rpm', 'base_url': 'https://repo.test/releases/'}],
        })
        mirror_response = b'HTTP/1.1 200 OK\r\nContent-Length: 6\r\nConnection: close\r\n\r\nmirror'
        local_response = b'HTTP/1.1 200 OK\r\nContent-Length: 5\r\nConnection: close\r\n\r\nlocal'

        class MirrorPeer:
            async def transfer(self, request, destination, sink, cache):
                await sink(mirror_response)

        self.instance.mirror_client = MirrorPeer()
        gateway = await asyncio.start_server(relay.Relay(self.channel).handle_mirror, '127.0.0.1', 0)
        async def close_gateway():
            gateway.close()
            await gateway.wait_closed()
        self.addAsyncCleanup(close_gateway)

        async def exchange(server, request):
            reader, writer = await asyncio.open_connection('127.0.0.1', server.sockets[0].getsockname()[1])
            try:
                writer.write(request)
                await writer.drain()
                writer.write_eof()
                return await asyncio.wait_for(reader.read(), 2)
            finally:
                writer.close()
                await writer.wait_closed()

        denial = b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'
        self.assertEqual(await exchange(self.relay, b'CONNECT public.test:8443 HTTP/1.1\r\n\r\n'), denial)
        self.assertEqual(await exchange(self.relay, b'GET http://unapproved.test/ HTTP/1.1\r\nHost: unapproved.test\r\n\r\n'), denial)
        cert = certificate(Path(directory.name))
        if cert is None:
            self.skipTest('OpenSSL certificate fixture unavailable')
        server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_context.load_cert_chain(cert, cert.parent / 'key.pem')
        tls_response = b'HTTP/1.1 200 OK\r\nContent-Length: 14\r\nConnection: close\r\n\r\nfast-tls-bytes'

        async def tls_peer(reader, writer):
            try:
                request = await reader.readuntil(b'\r\n\r\n')
                self.assertEqual(request, b'GET / HTTP/1.1\r\nHost: allowed.test\r\nConnection: close\r\n\r\n')
                writer.write(tls_response)
                await writer.drain()
            finally:
                writer.close()
                await writer.wait_closed()

        tls_server = await asyncio.start_server(tls_peer, '127.0.0.1', 0, ssl=server_context)
        async def close_tls_server():
            tls_server.close()
            await tls_server.wait_closed()
        self.addAsyncCleanup(close_tls_server)

        async def connect_peer(addresses, host, port):
            if host == 'allowed.test':
                return await asyncio.open_connection('127.0.0.1', tls_server.sockets[0].getsockname()[1])
            return await self.connect_addresses(addresses, host, port)

        async def http_peer(reader, writer, data):
            data.extend(await reader.readuntil(b'\r\n\r\n'))
            writer.write(local_response)
            await writer.drain()

        self.scripts.append(http_peer)
        def resolver(host, port, *_args, **_kwargs):
            return dns_answers('10.0.0.5' if host == 'local.test' else '93.184.215.14', port=port)

        def verified_tls_exchange():
            context = ssl.create_default_context(cafile=cert)
            with socket.socket() as raw:
                raw.settimeout(5)
                raw.connect(('127.0.0.1', self.relay.sockets[0].getsockname()[1]))
                raw.sendall(b'CONNECT allowed.test:443 HTTP/1.1\r\n\r\n')
                response = bytearray()
                while not response.endswith(b'\r\n\r\n'):
                    part = raw.recv(1)
                    self.assertTrue(part)
                    response.extend(part)
                self.assertEqual(bytes(response), b'HTTP/1.1 200 Connection established\r\n\r\n')
                with context.wrap_socket(raw, server_hostname='allowed.test') as secured:
                    secured.sendall(b'GET / HTTP/1.1\r\nHost: allowed.test\r\nConnection: close\r\n\r\n')
                    result = bytearray()
                    while part := secured.recv(4096):
                        result.extend(part)
                    self.assertEqual(bytes(result), tls_response)
                    secured.unwrap().close()

        with patch('socket.getaddrinfo', side_effect=resolver), patch.object(self.instance, 'connect_addresses', connect_peer):
            stream_id = self.channel.next_id
            await asyncio.wait_for(asyncio.get_running_loop().run_in_executor(None, verified_tls_exchange), 10)
            stream = self.channel.streams.get(stream_id)
            if stream is not None:
                await asyncio.wait_for(stream.remote_done.wait(), 2)
            response = await exchange(self.relay, b'GET http://local.test:19001/ HTTP/1.1\r\nHost: local.test:19001\r\nConnection: close\r\n\r\n')
            self.assertEqual(response.lower(), local_response.lower())
            self.assertEqual(await exchange(gateway, b'GET /mirror/fixture/rpm/repodata/repomd.xml HTTP/1.1\r\nHost: 127.0.0.1:18081\r\n\r\n'),
                             mirror_response)
        self.assertFalse(self.channel.closed)
        entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
        self.assertEqual([(row['kind'], row['outcome']) for row in entries],
                         [('connect', 'denied'), ('http', 'denied'), ('connect', 'allowed'),
                          ('connect', 'closed'), ('http', 'allowed'), ('mirror', 'allowed')], entries)
        self.assertEqual([row['reason'] for row in entries], ['policy-denied'] * 2 + [''] * 4)
        self.assertEqual(entries[4]['id'], endpoint['id'])
        self.assertEqual(entries[5]['id'], 'fixture/rpm')
        self.assertNotIn('fast-tls-bytes', self.instance.audit.path.read_text())

    async def test_mismatched_initial_and_retried_sni_and_non_tls_forward_nothing(self):
        first = records(message(sni(b'public.test')))
        with patch('socket.getaddrinfo', return_value=dns_answers('93.184.215.14')):
            cases = (
                (records(message(sni(b'other.test'))), 'tls-identity'),
                (records(message(sni(b'public.test') + extension(0xfe0d, b''))), 'tls-ech'),
                (records(message(sni(b'public.test') + extension(0xfe0d, b'grease'))), 'tls-ech'),
                (records(message(sni(b'public.test') + extension(0xffce, b''))), 'tls-ech'),
                (b'not-tls-at-all', 'tls-malformed'),
            )
            for payload, reason in cases:
                with self.subTest(reason=reason):
                    self.audit.clear()
                    stream = await self.channel.open(b'public.test:443')
                    await stream.send(payload)
                    await stream.eof()
                    try:
                        data = await asyncio.wait_for(stream.read(), 2)
                    except mux.StreamClosed:
                        data = b''
                    self.assertEqual(data, b'')
                    await stream.close()
                    self.assertEqual(bytes(self.received[-1]), b'')
                    self.assertIn(reason, repr(self.audit))
            self.audit.clear()
            self.scripts.append(self.answering(len(first), HRR))
            stream = await self.channel.open(b'public.test:443')
            await stream.send(first)
            self.assertEqual(await self.read_exactly(stream, len(HRR)), HRR)
            await stream.send(records(message(sni(b'other.test'))))
            await self.closed(stream)
            await asyncio.sleep(.02)
            self.assertEqual(bytes(self.received[-1]), first)
            self.assertIn('tls-retry-identity', repr(self.audit))

    async def test_special_and_mixed_answers_are_refused_without_any_connection(self):
        cases = (('10.0.0.5',), ('127.0.0.1',), ('169.254.169.254',), ('100.100.100.200',),
                 ('93.184.215.14', '10.0.0.5'), ('::1',), ('fd00::1',))
        for addresses in cases:
            with self.subTest(addresses=addresses):
                self.audit.clear()
                before = len(self.connections)
                async def no_connect(*_args):
                    raise AssertionError('connected to an unsafe answer')
                with patch('socket.getaddrinfo', return_value=dns_answers(*addresses)), \
                        patch.object(self.instance, 'connect_addresses', no_connect):
                    try:
                        stream = await self.channel.open(b'public.test:443')
                        await asyncio.wait_for(stream.read(), 2)
                    except mux.StreamClosed as error:
                        self.assertEqual(error.reason, b'denied')
                    else:
                        self.fail('unsafe answer opened a stream')
                self.assertEqual(len(self.connections), before)
                self.assertEqual(self.audit, [('unsafe-address', 'public.test', 443)])

    async def test_other_port_and_ip_literal_are_refused_before_resolution(self):
        for authority, reason, wire in ((b'public.test:8443', 'policy-denied', b'denied'),
                                        (b'93.184.215.14:443', 'invalid-request', b'invalid')):
            with self.subTest(authority=authority):
                self.audit.clear()
                self.connected.clear()
                with patch('socket.getaddrinfo', side_effect=AssertionError('resolved before policy')):
                    try:
                        stream = await self.channel.open(authority)
                        await asyncio.wait_for(stream.read(), 2)
                    except mux.StreamClosed as error:
                        self.assertEqual(error.reason, wire)
                    else:
                        self.fail('refused CONNECT opened a stream')
                host, port = authority.decode().rsplit(':', 1)
                self.assertEqual(self.audit, [(reason, host, int(port))])
                self.assertEqual(self.connected, [])
                self.assertEqual(self.received, [])

    async def test_audited_fixture_exception_is_limited_to_its_one_destination(self):
        instance = proxy.Proxy(None, None, mirror_profiles={}, audited=True,
                               audited_fixture={('qualification.invalid', 443): ('127.0.0.1',)})
        with patch('socket.getaddrinfo', return_value=dns_answers('127.0.0.1')):
            addresses = await instance.resolve_route('qualification.invalid', 443)
            self.assertEqual(addresses[0][3][0], '127.0.0.1')
            with self.assertRaises(proxy.Rejected) as raised:
                await instance.resolve_route('other.invalid', 443)
            self.assertEqual(raised.exception.reason, 'unsafe-address')


class AuditedQualificationRecordTests(_AuditedHarness):
    async def test_real_audited_proxy_records_pass_audited_gate(self):
        self.assertEqual(qualify.ROOT, ROOT)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        session = 'session.qualification'
        self.instance.audit = proxy.Traffic(directory.name, session)
        self.instance.audited_fixture = {('qualification.invalid', 443): ('127.0.0.1',)}

        def resolver(host, port, *args, **kwargs):
            return dns_answers('127.0.0.1', port=port)

        with patch('socket.getaddrinfo', side_effect=resolver):
            payload = records(message(sni(b'qualification.invalid'))) + b'qualification-positive-bytes'
            stream = await self.channel.open(b'qualification.invalid:443')
            for index in range(0, len(payload), 7):
                await stream.send(payload[index:index + 7])
            result = bytearray()
            while len(result) < len(payload):
                result.extend(await asyncio.wait_for(stream.read(), 2))
            self.assertEqual(bytes(result), payload)
            await stream.close()

            stream = await self.channel.open(b'qualification.invalid:443')
            await stream.send(records(message(sni(b'alternate.invalid'))))
            await stream.eof()
            try:
                data = await asyncio.wait_for(stream.read(), 2)
            except mux.StreamClosed:
                data = b''
            self.assertEqual(data, b'')
            await stream.close()

            self.assertEqual(await self.denied(b'qualification-denied.invalid:8443'), b'denied')
            self.assertEqual(await self.denied(b'qualification-unsafe.invalid:443'), b'denied')
            self.assertEqual(await self.denied(b'127.0.0.1:443'), b'invalid')

            head = (b'GET http://qualification.invalid:8443/ HTTP/1.1\r\n'
                    b'Host: qualification.invalid:8443\r\nConnection: close\r\n\r\n')
            with self.assertRaises(mux.StreamClosed) as refused:
                stream = await self.channel.open(head, kind=mux.HTTP_OPEN)
                await asyncio.wait_for(stream.read(), 2)
            self.assertEqual(refused.exception.reason, b'denied')

        entries = []
        for _ in range(200):
            entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
            if len(entries) == 9:
                break
            await asyncio.sleep(.02)
        self.assertEqual(len(entries), 9)
        qualify.Gate({}).verify_audited_records(Path(directory.name), session)


class AuditedPrecedenceTests(AuditedProxyTests):
    """Declared endpoints and tunnel grants precede the audited public rule (design D3)."""

    def make_proxy(self, audit):
        self.local_entries = [local_endpoints.entry(url) for url in (
            'https://llm.lan:443', 'https://192.168.1.50:443', 'http://httponly.lan:443',
            'http://plain.lan:443', 'https://github.com:443')]
        self.grant = {'id': '0a1b2c3d', 'host': 'github.com'}
        return proxy.Proxy(None, audit, mirror_profiles={}, audited=True, tunnels=[self.grant],
                           local=self.local_entries)

    async def test_declared_https_private_name_uses_local_class_and_endpoint_id(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        payload = records(message(sni(b'llm.lan'))) + b'local-bytes'
        with patch('socket.getaddrinfo', return_value=dns_answers('192.168.1.40')):
            stream = await self.channel.open(b'llm.lan:443')
            await stream.send(payload)
            result = bytearray()
            while len(result) < len(payload):
                result.extend(await asyncio.wait_for(stream.read(), 2))
            self.assertEqual(bytes(result), payload)
            await stream.close()
        for _ in range(100):
            entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
            if len(entries) == 2:
                break
            await asyncio.sleep(.02)
        endpoint_id = local_endpoints.entry('https://llm.lan:443')['id']
        self.assertEqual({entry['id'] for entry in entries}, {endpoint_id})
        self.assertEqual({(entry['host'], entry['port']) for entry in entries}, {('llm.lan', 443)})

    async def test_declared_ip_literal_https_endpoint_requires_no_sni(self):
        payload = records(message(extensions=b'')) + b'literal-bytes'
        await self.local_literal_accepted(payload)
        self.assertEqual(self.audit, [])
        stream = await self.channel.open(b'192.168.1.50:443')
        await stream.send(records(message(sni(b'192.168.1.50'))))
        await stream.eof()
        try:
            data = await asyncio.wait_for(stream.read(), 2)
        except mux.StreamClosed:
            data = b''
        self.assertEqual(data, b'')
        await stream.close()
        self.assertEqual(bytes(self.received[-1]), b'')
        self.assertEqual(self.audit[-1], ('tls-identity', '192.168.1.50', 443))

    async def local_literal_accepted(self, payload):
        stream = await self.channel.open(b'192.168.1.50:443')
        for index in range(0, len(payload), 7):
            await stream.send(payload[index:index + 7])
        result = bytearray()
        while len(result) < len(payload):
            result.extend(await asyncio.wait_for(stream.read(), 2))
        self.assertEqual(bytes(result), payload)
        await stream.close()

    async def test_http_only_local_443_never_falls_through_to_public_rule(self):
        self.audit.clear()
        with patch('socket.getaddrinfo', side_effect=AssertionError('resolved before local scheme')):
            try:
                stream = await self.channel.open(b'httponly.lan:443')
                await asyncio.wait_for(stream.read(), 2)
            except mux.StreamClosed as error:
                self.assertEqual(error.reason, b'denied')
            else:
                self.fail('http-only local endpoint fell through')
        self.assertEqual(self.audit, [('local-scheme', 'httponly.lan', 443)])
        self.assertEqual(self.connections, [])

    async def test_tunnel_grant_precedes_local_endpoint_and_keeps_grant_id(self):
        self.audit.clear()
        async def no_connect(*_args):
            raise AssertionError('connected a refused grant answer')
        with patch('socket.getaddrinfo', return_value=dns_answers('10.0.0.5')), \
                patch.object(self.instance, 'connect_addresses', no_connect):
            try:
                stream = await self.channel.open(b'github.com:443')
                await asyncio.wait_for(stream.read(), 2)
            except mux.StreamClosed:
                pass
            else:
                self.fail('private grant answer opened a stream')
        self.assertEqual(self.audit, [('unsafe-address', 'github.com', 443)])
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.instance.audit = proxy.Traffic(directory.name, 'synthetic-session')
        payload = records(message(sni(b'github.com'))) + b'grant-bytes'
        with patch('socket.getaddrinfo', return_value=dns_answers('93.184.215.14')):
            stream = await self.channel.open(b'github.com:443')
            await stream.send(payload)
            result = bytearray()
            while len(result) < len(payload):
                result.extend(await asyncio.wait_for(stream.read(), 2))
            await stream.close()
        for _ in range(100):
            entries = [json.loads(line) for line in self.instance.audit.path.read_text().splitlines()]
            if len(entries) == 2:
                break
            await asyncio.sleep(.02)
        self.assertEqual({entry['id'] for entry in entries}, {self.grant['id']})


class ProxyMainTests(unittest.IsolatedAsyncioTestCase):
    """proxy.main() trusted identity and audited fixture refusals (design D4, D10)."""

    async def invoke_main(self, manifest, mirror_content, env, **kwargs):
        base = Path(tempfile.mkdtemp(prefix='proxy-main-'))
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        for name in ('config', 'transport', 'logs'):
            (base / name).mkdir(mode=0o700)
        (base / 'config/manifest.json').write_text(json.dumps(manifest))
        (base / 'config/mirror.json').write_bytes(mirror_content)

        def redirect(raw):
            text = str(raw)
            if text == '/config':
                return base / 'config'
            if text.startswith('/config/'):
                return base / 'config' / text[len('/config/'):]
            if text == '/logs':
                return base / 'logs'
            if text.startswith('/logs/'):
                return base / 'logs' / text[len('/logs/'):]
            if text == '/transport':
                return base / 'transport'
            if text.startswith('/transport/'):
                return base / 'transport' / text[len('/transport/'):]
            return Path(raw)

        class Stop(Exception):
            pass

        class Server:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *_args):
                return False

            async def serve_forever(self):
                raise Stop()

        async def start_unix_server(*_args, **_kwargs):
            return Server()

        old_umask = os.umask(0o077)
        error = None
        try:
            with patch.object(proxy, 'Path', side_effect=redirect), \
                    patch.object(proxy, 'open_mirror_cache', return_value=None), \
                    patch.object(proxy.asyncio, 'start_unix_server', new=start_unix_server), \
                    patch.dict(os.environ, env, clear=False):
                for name in ('EGRESS_MIRROR_CACHE', 'EGRESS_MIRROR_CACHE_RO'):
                    os.environ.pop(name, None)
                try:
                    await proxy.main(**kwargs)
                except Stop:
                    pass
                except Exception as exc:  # noqa: BLE001 - asserted by the caller
                    error = exc
        finally:
            os.umask(old_umask)
        ready = base / 'transport/ready'
        return (ready.read_text() if ready.is_file() else None), error

    def manifest(self, mirror_content, mode='audited', **changes):
        digest = hashlib.sha256(mirror_content).hexdigest()
        arch = proxy.linux_architecture(os.uname().machine)
        value = {
            'sha256': 'a' * 64, 'filter': proxy.GUARD_FILTERS[arch], 'protocol': proxy.MUX_PROTOCOL,
            'tls_enforcement': proxy.ENFORCEMENT, 'revision': proxy.GUARD_REVISION,
            'required_abi': proxy.GUARD_REQUIRED_ABI,
            'policy': mode, 'profile': 'fixture',
            'session': 'session.qualification', 'mode': mode, 'mirror': digest, 'ca': '',
        }
        value.update(changes)
        return value, digest

    async def test_audited_readiness_identity_mode_mismatch_and_fixture_refusals(self):
        mirror_content = b'{"profiles":{},"schema":1}\n'
        manifest, digest = self.manifest(mirror_content)
        env = {'EGRESS_MODE': 'audited', 'EGRESS_SESSION': 'session.qualification', 'EGRESS_PROFILE': 'fixture'}
        ready, error = await self.invoke_main(manifest, mirror_content, env)
        self.assertIsNone(error)
        self.assertTrue(ready.startswith(f'audited mirror={digest} mode=audited ca= '), ready)
        # Mode mismatch between manifest and environment fails before readiness.
        ready, error = await self.invoke_main(manifest, mirror_content, env | {'EGRESS_MODE': 'mirror'})
        self.assertIsNone(ready)
        self.assertIsInstance(error, ValueError)
        self.assertIn('invalid protected egress mode', str(error))
        # The audited fixture is refused in audited's sibling mirror mode.
        mirror_manifest, _ = self.manifest(mirror_content, mode='mirror')
        mirror_env = env | {'EGRESS_MODE': 'mirror'}
        ready, error = await self.invoke_main(mirror_manifest, mirror_content, mirror_env,
                                              audited_fixture={('qualification.invalid', 443): ('127.0.0.1',)})
        self.assertIsNone(ready)
        self.assertIsInstance(error, ValueError)
        self.assertIn('audited qualification fixture requires audited mode', str(error))
        # The mirror CONNECT fixture is refused in audited mode.
        ready, error = await self.invoke_main(manifest, mirror_content, env,
                                              connect_fixture=[{'host': 'qualification.invalid', 'port': 8443,
                                                                'addresses': ['127.0.0.1']}])
        self.assertIsNone(ready)
        self.assertIsInstance(error, ValueError)
        self.assertIn('qualification CONNECT fixture requires mirror mode', str(error))
        # The production entrypoint passes no qualification fixture.
        source = (ROOT / 'network/proxy.py').read_text()
        self.assertIn('    asyncio.run(main())\n', source)


class LocalSnapshotManifestTests(unittest.TestCase):
    def manifest(self, **changes):
        value = {'sha256': 'a' * 64, 'filter': proxy.GUARD_FILTERS.get(proxy.linux_architecture(os.uname().machine)),
                 'protocol': proxy.MUX_PROTOCOL}
        value.update(changes)
        return value

    def test_protocol_two_manifest_is_refused(self):
        manifest = self.manifest()
        proxy.validate_manifest(manifest | {'policy': 'fixture-policy', 'profile': 'fixture', 'session': 'fixture',
                                            'tls_enforcement': proxy.ENFORCEMENT,
                                            'revision': proxy.GUARD_REVISION,
                                            'required_abi': proxy.GUARD_REQUIRED_ABI},
                                'fixture-policy', 'fixture', 'fixture')
        with self.assertRaises(ValueError):
            proxy.validate_manifest(manifest | {'policy': 'fixture-policy', 'profile': 'fixture', 'session': 'fixture',
                                                'tls_enforcement': proxy.ENFORCEMENT,
                                                'revision': proxy.GUARD_REVISION,
                                                'required_abi': proxy.GUARD_REQUIRED_ABI,
                                                'protocol': 2},
                                    'fixture-policy', 'fixture', 'fixture')

    def test_local_snapshot_digest_and_readiness_identity(self):
        snapshot = local_endpoints.snapshot({'schema': 1, 'endpoints': [
            local_endpoints.entry('http://192.168.1.50:11434')]})
        content = canonical(snapshot)
        digest = hashlib.sha256(content).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'local.json'
            path.write_bytes(content)
            with patch.object(proxy, 'LOCAL_CONFIG', path):
                self.assertEqual(proxy.load_local_endpoints({'local': digest}), snapshot['endpoints'])
                with self.assertRaises(ValueError):
                    proxy.load_local_endpoints({'local': '0' * 64})
                path.write_bytes(content + b' ')
                with self.assertRaises(ValueError):
                    proxy.load_local_endpoints({'local': digest})
        self.assertEqual(proxy.load_local_endpoints({}), [])
        manifest = self.manifest()
        line = proxy.readiness_line('mirror local=' + digest, manifest)
        self.assertIn(' local=' + digest + ' guard=' + 'a' * 64, line)
        self.assertIn(' mux=' + str(proxy.MUX_PROTOCOL) + ' tls=' + proxy.ENFORCEMENT, line)
