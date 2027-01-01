"""Session-owned CONNECT proxy. Only this process can resolve upstreams."""
import asyncio
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import sys
import time
from urllib.parse import urlsplit

from mux import (Channel, IDLE_TIMEOUT as STREAM_IDLE, MAX_DATA, OPEN_OK, OPEN_ERR,
                 StreamClosed, ProtocolError, bridge, bounded, bounded_at)
import mirror
from mirror_cache import (Cache, EPHEMERAL_CAPACITY, EPHEMERAL_ENTRIES, EPHEMERAL_OBJECT_LIMIT,
                          EPHEMERAL_TTL)
import local_endpoints
import mirror_policy
from policy import PolicyError, hostname, load, resolved_addresses, revision, selected
from revisions import (GUARD_FILTERS, GUARD_REQUIRED_ABI, GUARD_REVISION, MUX_PROTOCOL,
                       TLS_ENFORCEMENT as ENFORCEMENT, linux_architecture)
from tls_client_hello import ClientHello, ServerHello, TLSRejected, STORAGE, INSPECTION_TIMEOUT, NO_RETRY, RETRY


MAX_HEADER = 8192
MAX_CONNECTIONS = 64
IDLE_TIMEOUT = 300
MAX_LIFETIME = 12 * 60 * 60


class Rejected(Exception):
    def __init__(self, reason, host='', port=0):
        self.reason, self.host, self.port = reason, host, port


def authority(request):
    try:
        lines = request.decode('ascii').split('\r\n')
        first = lines[0].split(' ')
        if len(first) != 3 or first[0] != 'CONNECT' or first[2] not in ('HTTP/1.0', 'HTTP/1.1'):
            raise ValueError()
        raw_host, raw_port = first[1].split(':')
        host = hostname(raw_host)
        if not re.fullmatch(r'[1-9][0-9]{0,4}', raw_port):
            raise ValueError()
        port = int(raw_port)
        if port > 65535 or not request.endswith(b'\r\n\r\n'):
            raise ValueError()
        for line in lines[1:-2]:
            key, value = line.split(':', 1)
            if not re.fullmatch(r'[A-Za-z0-9-]+', key) or any(ord(c) < 32 or ord(c) == 127 for c in value):
                raise ValueError()
            if key.lower() in ('content-length', 'transfer-encoding', 'upgrade', 'proxy-authorization'):
                raise ValueError()
        return host, port
    except (ValueError, PolicyError, UnicodeError):
        raise Rejected('invalid-request') from None


class InvalidRequest(Exception):
    pass


FORWARD_METHODS = frozenset(('GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'))
TOKEN = re.compile(rb"[!#$%&'*+\-.^_`|~0-9A-Za-z]+")
DIGITS = re.compile(rb'[0-9]+')
HEX_DIGITS = re.compile(rb'[0-9A-Fa-f]+')
STATUS = re.compile(rb'[1-5][0-9]{2}')
MAX_RESPONSE_HEAD = 32 * 1024
MAX_CHUNK_LINE = 1024
MAX_TRAILERS = 8 * 1024
MAX_CONTENT_LENGTH_DIGITS = 20
MAX_CHUNK_SIZE_DIGITS = 16
SYNTHETIC_502 = b'HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'
SYNTHETIC_400 = b'HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'


def parse_content_length(value):
    """Parse a bounded decimal Content-Length without version-dependent limits."""
    if len(value) > MAX_CONTENT_LENGTH_DIGITS or not DIGITS.fullmatch(value):
        raise InvalidRequest()
    try:
        return int(value)
    except ValueError:
        raise InvalidRequest() from None


def parse_chunk_size(token):
    """Parse a bounded hexadecimal chunk size without allocating huge integers."""
    if not token or len(token) > MAX_CHUNK_SIZE_DIGITS or not HEX_DIGITS.fullmatch(token):
        raise InvalidRequest()
    try:
        return int(token, 16)
    except ValueError:
        raise InvalidRequest() from None


def field_line(line):
    if b':' not in line:
        raise InvalidRequest()
    name, _, value = line.partition(b':')
    if not TOKEN.fullmatch(name):
        raise InvalidRequest()
    for byte in value:
        if byte == 9 or (32 <= byte and byte != 127):
            continue
        raise InvalidRequest()
    return name, value


def parse_forward_head(head):
    """Parse and validate a plain-HTTP absolute-form request head (design D7 step 1)."""
    if not isinstance(head, (bytes, bytearray)) or not head or len(head) > MAX_HEADER or not head.endswith(b'\r\n\r\n'):
        raise InvalidRequest()
    lines = bytes(head[:-4]).split(b'\r\n')
    if any(b'\r' in line or b'\n' in line for line in lines) or not lines or not lines[0]:
        raise InvalidRequest()
    if lines[0][:1] in (b' ', b'\t'):
        raise InvalidRequest()
    parts = lines[0].split(b' ')
    if len(parts) != 3:
        raise InvalidRequest()
    method_bytes, target, version = parts
    if version != b'HTTP/1.1' or any(byte < 33 or byte > 126 for byte in target):
        raise InvalidRequest()
    try:
        method = method_bytes.decode('ascii')
    except UnicodeDecodeError:
        raise InvalidRequest() from None
    if method not in FORWARD_METHODS or not target.startswith(b'http://') or b'#' in target:
        raise InvalidRequest()
    uri = target[len(b'http://'):].decode('ascii')
    cut = len(uri)
    for index, char in enumerate(uri):
        if char in '/?':
            cut = index
            break
    authority_text, suffix = uri[:cut], uri[cut:]
    if not authority_text:
        raise InvalidRequest()
    try:
        host, port, _address = local_endpoints.authority(authority_text, default_port=80)
    except PolicyError:
        raise InvalidRequest() from None
    if any(ord(char) < 33 or ord(char) > 126 for char in suffix) or '#' in suffix:
        raise InvalidRequest()
    path_part, qmark, query_part = suffix.partition('?')
    if path_part and not path_part.startswith('/'):
        raise InvalidRequest()
    if method == 'OPTIONS' and path_part == '' and not qmark:
        origin = '*'
    else:
        origin = (path_part or '/') + (('?' + query_part) if qmark else '')
    header_lines = lines[1:]
    if len(header_lines) > 100:
        raise InvalidRequest()
    fields = []
    host_values = []
    connection_tokens = set()
    content_length = None
    content_length_seen = False
    transfer_encoding = None
    expect_seen = 0
    for line in header_lines:
        if not line or line[:1] in (b' ', b'\t'):
            raise InvalidRequest()
        name, raw_value = field_line(line)
        lower = name.lower()
        value = raw_value.strip(b' \t')
        fields.append((lower, line))
        if lower == b'host':
            host_values.append(value)
        elif lower in (b'upgrade', b'http2-settings'):
            raise InvalidRequest()
        elif lower == b'transfer-encoding':
            if transfer_encoding is not None:
                raise InvalidRequest()
            transfer_encoding = value
        elif lower == b'content-length':
            if content_length_seen:
                raise InvalidRequest()
            content_length_seen = True
            content_length = parse_content_length(value)
        elif lower == b'expect':
            expect_seen += 1
            if expect_seen > 1 or value.lower() != b'100-continue':
                raise InvalidRequest()
        elif lower == b'te':
            choices = value.split(b',')
            if not choices or any(choice.strip(b' \t').lower() != b'trailers' for choice in choices):
                raise InvalidRequest()
        elif lower == b'connection':
            for token in value.split(b','):
                token = token.strip(b' \t')
                if not token or not TOKEN.fullmatch(token):
                    raise InvalidRequest()
                connection_tokens.add(token.decode('ascii').lower())
    if len(host_values) != 1:
        raise InvalidRequest()
    try:
        host_authority = local_endpoints.authority(host_values[0].decode('ascii'), default_port=80)
    except (UnicodeError, PolicyError):
        raise InvalidRequest() from None
    if host_authority[:2] != (host, port):
        raise InvalidRequest()
    chunked = False
    if transfer_encoding is not None:
        if transfer_encoding.lower() != b'chunked':
            raise InvalidRequest()
        chunked = True
    if chunked and content_length is not None:
        raise InvalidRequest()
    if connection_tokens & {'host', 'content-length', 'transfer-encoding', 'expect', 'upgrade', 'http2-settings'}:
        raise InvalidRequest()
    stripped = {b'connection', b'keep-alive', b'proxy-connection', b'proxy-authorization', b'proxy-authenticate',
                b'te', b'trailer', b'transfer-encoding', b'expect', b'host'} | {
                    token.encode('ascii') for token in connection_tokens}
    host_out = ('[' + host + ']' if ':' in host else host) + ':' + str(port)
    output = [f'{method} {origin} HTTP/1.1\r\n'.encode('ascii'),
              f'Host: {host_out}\r\n'.encode('ascii')]
    for lower, line in fields:
        if lower in stripped or lower.startswith(b'proxy-'):
            continue
        output.append(line + b'\r\n')
    if chunked:
        output.append(b'Transfer-Encoding: chunked\r\n')
    output.append(b'Connection: close\r\n\r\n')
    return {'method': method, 'host': host, 'port': port, 'origin': origin, 'head': b''.join(output),
            'chunked': chunked, 'content_length': content_length, 'expect_continue': bool(expect_seen)}


def parse_response_head(head):
    if not head or len(head) > MAX_RESPONSE_HEAD or not head.endswith(b'\r\n\r\n'):
        raise InvalidRequest()
    lines = head[:-4].split(b'\r\n')
    if any(b'\r' in line or b'\n' in line for line in lines) or not lines or not lines[0]:
        raise InvalidRequest()
    if lines[0][:1] in (b' ', b'\t'):
        raise InvalidRequest()
    parts = lines[0].split(b' ', 2)
    if len(parts) < 2 or parts[0] not in (b'HTTP/1.1', b'HTTP/1.0') or not STATUS.fullmatch(parts[1]):
        raise InvalidRequest()
    if len(parts) == 3 and any(byte != 9 and (byte < 32 or byte == 127) for byte in parts[2]):
        raise InvalidRequest()
    code = int(parts[1])
    fields = []
    connection_tokens = set()
    for line in lines[1:]:
        if not line or line[:1] in (b' ', b'\t'):
            raise InvalidRequest()
        name, raw_value = field_line(line)
        lower = name.lower()
        if lower == b'connection':
            for token in raw_value.strip(b' \t').split(b','):
                token = token.strip(b' \t')
                if not token or not TOKEN.fullmatch(token):
                    raise InvalidRequest()
                connection_tokens.add(token.decode('ascii').lower())
        fields.append((lower, line))
    stripped = {b'connection', b'keep-alive', b'proxy-connection'} | {
        token.encode('ascii') for token in connection_tokens}
    return code, lines[0], [line for lower, line in fields if lower not in stripped]


def response_head_bytes(status_line, headers, *, close):
    lines = [status_line, *headers]
    if close:
        lines.append(b'Connection: close')
    return b'\r\n'.join(lines) + b'\r\n\r\n'


class BodyBuffer:
    """Bounded incremental reader over a mux stream for request-body framing."""

    def __init__(self, stream):
        self.stream = stream
        self.buffer = bytearray()

    async def fill(self):
        data = await self.stream.read()
        if not data:
            raise InvalidRequest()
        self.buffer.extend(data)

    async def read_line(self, limit):
        while True:
            index = self.buffer.find(b'\r\n')
            if index >= 0:
                if index > limit:
                    raise InvalidRequest()
                line = bytes(self.buffer[:index])
                del self.buffer[:index + 2]
                return line
            if len(self.buffer) > limit + 1:
                raise InvalidRequest()
            await self.fill()

    async def read_exactly(self, count):
        result = bytearray()
        while len(result) < count:
            if self.buffer:
                take = min(count - len(result), len(self.buffer))
                result.extend(self.buffer[:take])
                del self.buffer[:take]
            else:
                data = await self.stream.read()
                if not data:
                    raise InvalidRequest()
                take = min(count - len(result), len(data))
                result.extend(data[:take])
                if take < len(data):
                    self.buffer.extend(data[take:])
        return bytes(result)

    async def read_upto(self, count):
        if not self.buffer:
            data = await self.stream.read()
            if not data:
                raise InvalidRequest()
            self.buffer.extend(data)
        take = min(count, len(self.buffer))
        data = bytes(self.buffer[:take])
        del self.buffer[:take]
        return data


async def read_response_head(reader, buffer):
    while True:
        index = buffer.find(b'\r\n\r\n')
        if index >= 0:
            if index + 4 > MAX_RESPONSE_HEAD:
                raise InvalidRequest()
            head = bytes(buffer[:index + 4])
            del buffer[:index + 4]
            return head
        if len(buffer) >= MAX_RESPONSE_HEAD:
            raise InvalidRequest()
        part = await bounded(reader.read(min(MAX_DATA, MAX_RESPONSE_HEAD - len(buffer))), IDLE_TIMEOUT)
        if not part:
            raise InvalidRequest()
        buffer.extend(part)


def resolve(host, port, exception=None, local=False):
    try:
        return resolved_addresses(host, port, exception, local=local)
    except PolicyError as error:
        raise Rejected(str(error), host, port) from None


TRAFFIC_LIMIT = 5 * 1024 * 1024
DENIAL_LIMIT = 1024 * 1024
MAX_PATH = 512
REASON = re.compile(r'[a-z0-9][a-z0-9-]{0,63}')


def append(path, entry):
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'a') as log:
        log.write(entry)


def size_of(path):
    try:
        return os.stat(path, follow_symlinks=False).st_size
    except FileNotFoundError:
        return 0


def reason_code(value):
    """Fixed reason codes only; anything else is reported as one generic code."""
    return value if isinstance(value, str) and REASON.fullmatch(value) else 'rejected'


def clean_path(value):
    """A normalized route path, bounded and free of control characters and queries."""
    value = value.split('?', 1)[0].split('#', 1)[0]
    value = ''.join(char for char in value if 32 < ord(char) < 127)
    return value[:MAX_PATH]


class Traffic:
    """The session traffic log written by the trusted proxy (egress-traffic-log).

    One append-only ``traffic.jsonl`` holds a record per mirror or ACL request
    and per CONNECT open and close. Only normalized hostnames, ports, route
    paths of admitted reads and fixed reason codes reach a record; headers,
    credentials, queries, bodies and raw rejected input never do. Denials are
    also written to ``denials.jsonl``, the denial-only view diagnostics read.
    """

    def __init__(self, directory, session, *, limit=TRAFFIC_LIMIT):
        directory = Path(directory)
        self.path, self.denials, self.session = directory / 'traffic.jsonl', directory / 'denials.jsonl', session
        self.limit = limit
        self.size = size_of(self.path)
        self.truncated = False

    def write(self, value):
        if self.truncated:
            return
        entry = json.dumps({'time': round(time.time(), 3), 'session': self.session, **value},
                           separators=(',', ':')) + '\n'
        if self.size + len(entry) > self.limit:
            # One marker, then nothing: the session continues without records.
            self.truncated = True
            entry = json.dumps({'time': round(time.time(), 3), 'session': self.session, 'kind': 'log',
                                'outcome': 'truncated', 'reason': 'traffic-log-limit'},
                               separators=(',', ':')) + '\n'
        self.size += len(entry)
        append(self.path, entry)

    def record(self, reason, host='', port=0):
        """A denial or transport event, in the denial-only view."""
        # Only normalized hostnames reach this point. Never use raw request data.
        if size_of(self.denials) >= DENIAL_LIMIT:
            return
        append(self.denials, json.dumps({'session': self.session, 'reason': reason_code(reason),
                                         'host': host[:253], 'port': port, 'time': int(time.time())}) + '\n')

    def denied(self, kind, reason, host='', port=0):
        """A refused request: destination, port, session and reason only, never its path."""
        self.record(reason, host, port)
        self.write({'kind': kind, 'outcome': 'denied', 'host': host[:253], 'port': port,
                    'reason': reason_code(reason)})

    def request(self, kind, *, ident, method, host, port, path, outcome, status, received, sent, started,
                reason=''):
        """An admitted request or tunnel event, with its normalized route path."""
        self.write({'kind': kind, 'id': ident, 'method': method, 'host': host[:253], 'port': port,
                    'path': clean_path(path), 'outcome': outcome, 'status': status, 'bytes_out': received,
                    'bytes_in': sent, 'duration_ms': int((time.monotonic() - started) * 1000),
                    'reason': reason_code(reason) if reason else ''})


class Counted:
    """Counts the bytes of an upstream connection in each direction for the close record."""

    def __init__(self, reader, writer):
        self.reader, self.writer = reader, writer
        self.received = self.sent = 0

    async def read(self, size=-1):
        data = await self.reader.read(size)
        self.received += len(data)
        return data

    def write(self, data):
        self.sent += len(data)
        self.writer.write(data)

    def __getattr__(self, name):
        return getattr(self.writer, name)


class Proxy:
    def __init__(self, profile, audit, *, mirror_profiles=None, mirror_client=None, mirror_cache=None, acls=(),
                 tunnels=(), local=(), audited=False, audited_fixture=None):
        # Every provider or mirror-enabled session accepts CONNECT (design D3 of
        # add-acl-tunnel-grants); a mirror session without tunnel grants has an
        # empty allowlist, so each CONNECT is denied and recorded.
        self.provider = profile is not None or mirror_profiles is not None or audited
        self.audited = audited
        self.audited_fixture = dict(audited_fixture or {})
        self.local = {}
        for item in local:
            scheme, host, port = local_endpoints.origin(item['url'])
            self.local[(host, port)] = (scheme, item['id'])
        self.rules = {(d['host'], d['port']): d.get('addresses') for d in (profile or {}).get('destinations', ())}
        # A tunnel grant adds its host on port 443 without an address exception,
        # so every special-range denial applies. A destination the provider
        # profile already holds keeps its entry and stays a provider tunnel (D4).
        self.grants = {}
        for entry in tunnels:
            destination = (entry['host'], mirror_policy.TUNNEL_PORT)
            if destination not in self.rules:
                self.rules[destination] = None
                self.grants[destination] = entry['id']
        self.audit = audit
        self.active = 0
        self.dns_pending = 0
        self.inspection_storage = 0
        self.mirror_profiles = mirror_profiles
        self.mirror_client = mirror_client
        self.mirror_cache = mirror_cache
        self.acls = list(acls)

    def reserve(self):
        if self.inspection_storage + STORAGE > STORAGE * MAX_CONNECTIONS:
            raise TLSRejected('tls-overflow')
        self.inspection_storage += STORAGE

    async def inspect(self, stream, writer, expected):
        """Forward only the validated initial ClientHello; later bytes stay held in the parser."""
        parser = ClientHello(expected)

        async def collect():
            while not parser.done:
                data = await stream.read()
                if not data:
                    parser.finish()
                parser.feed(data)

        try:
            await bounded(collect(), INSPECTION_TIMEOUT)
        except asyncio.TimeoutError:
            raise TLSRejected('tls-timeout') from None
        writer.write(parser.original())
        await asyncio.wait_for(writer.drain(), 30)
        return parser

    async def retry_gate(self, stream, reader, writer, parser):
        """Bind a TLS 1.3 retried ClientHello to the authorized host (RFC 8446 section 4.1.4).

        Client bytes after the initial ClientHello are held until the upstream's
        first handshake message shows whether it is a HelloRetryRequest. Upstream
        bytes are classified before they are relayed, so the client can never
        answer a retry the proxy has not seen. Without a retry, held bytes are
        forwarded unchanged and the tunnel continues opaquely.
        """
        observer = ServerHello()
        decided = asyncio.Event()
        state = {'reading': False, 'stop': False}

        async def upstream():
            while not state['stop']:
                state['reading'] = True
                data = await bounded(reader.read(MAX_DATA), STREAM_IDLE)
                state['reading'] = False
                if not data:
                    observer.eof()
                    decided.set()
                    return
                if observer.feed(data):
                    decided.set()
                await stream.send(data)

        relay = asyncio.create_task(upstream())
        decision = asyncio.create_task(decided.wait())
        waiter = None
        succeeded = False
        retrying = False

        async def classify():
            nonlocal waiter, retrying
            while observer.decision != NO_RETRY and not (retrying and parser.done):
                if observer.decision == RETRY and not retrying:
                    # Everything held so far must form the retried ClientHello.
                    retrying = True
                    parser.next_hello()
                    continue
                if relay.done() and relay.exception():
                    raise relay.exception()
                waiter = waiter or asyncio.create_task(stream.readable())
                pending = {waiter} | {task for task in (relay, decision) if not task.done()}
                await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                if waiter.done():
                    waiter.result()
                    waiter = None
                    data = await stream.read()
                    if not data or (retrying and parser.done):
                        raise TLSRejected('tls-malformed')
                    if retrying:
                        parser.feed(data)
                    else:
                        parser.hold(data)

        try:
            await bounded(classify(), INSPECTION_TIMEOUT)
            succeeded = True
        except asyncio.TimeoutError:
            raise TLSRejected('tls-timeout') from None
        except TLSRejected as error:
            if str(error) == 'tls-identity':
                raise TLSRejected('tls-retry-identity') from None
            raise
        finally:
            for task in (waiter, decision):
                if task:
                    task.cancel()
            state['stop'] = True
            # On clean exit, let an in-flight relay send finish; on failure or while reading, cancel promptly.
            if state['reading'] or not succeeded:
                relay.cancel()
            await asyncio.gather(relay, return_exceptions=True)
        writer.write(parser.held() if retrying else parser.surplus())
        await asyncio.wait_for(writer.drain(), 30)

    async def resolve_route(self, host, port):
        """Resolve and validate the destination before any upstream connection."""
        if (host, port) in self.rules:
            exception, local = self.rules[(host, port)], False
        elif (host, port) in self.local:
            exception, local = None, True
        elif self.audited and port == 443 and not local_endpoints.literal(host):
            exception, local = self.audited_fixture.get((host, 443)), False
        else:
            raise Rejected('policy-denied', host, port)
        loop = asyncio.get_running_loop()
        if local and local_endpoints.literal(host):
            address = ipaddress.ip_address(host)
            if not local_endpoints.local_address(address):
                raise Rejected('local-address', host, port)
            family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
            sockaddr = (host, port, 0, 0) if address.version == 6 else (host, port)
            return [(family, socket.SOCK_STREAM, socket.IPPROTO_TCP, sockaddr)]
        # A timeout cannot cancel getaddrinfo in a worker thread. Keep its slot
        # occupied until the worker actually returns, preventing queue growth.
        if self.dns_pending >= 16:
            raise Rejected('dns-unavailable', host, port)
        self.dns_pending += 1
        future = loop.run_in_executor(None, resolve, host, port, exception, local)
        def released(_):
            self.dns_pending -= 1
        future.add_done_callback(released)
        return await asyncio.wait_for(asyncio.shield(future), 10)

    async def connect_addresses(self, addresses, host, port):
        """Open the upstream TCP connection to already-resolved addresses."""
        loop = asyncio.get_running_loop()
        for family, kind, proto, address in addresses:
            try:
                # A kernel without the family (EAFNOSUPPORT, e.g. ipv6.disable=1)
                # moves on to the next validated address.
                upstream = socket.socket(family, kind, proto)
            except OSError:
                continue
            upstream.setblocking(False)
            try:
                # sock_connect receives a numeric sockaddr; never resolve again.
                await asyncio.wait_for(loop.sock_connect(upstream, address), 5)
                return await asyncio.open_connection(sock=upstream)
            except OSError:
                upstream.close()
            except BaseException:
                upstream.close()
                raise
        raise Rejected('upstream-unavailable', host, port)

    async def connect(self, host, port):
        return await self.connect_addresses(await self.resolve_route(host, port), host, port)

    async def tunnel(self, stream, raw_authority):
        upstream_writer = None
        counted = None
        admitted = False
        close_reason = ''
        host, port, endpoint_id = '', 0, ''
        started = time.monotonic()
        try:
            try:
                if not isinstance(raw_authority, (bytes, bytearray)) or len(raw_authority) > 512:
                    raise ValueError()
                host, port, address = local_endpoints.authority(raw_authority.decode('ascii'))
            except (ValueError, UnicodeError, PolicyError):
                raise Rejected('invalid-request') from None
            is_literal = address is not None
            if (host, port) in self.rules:
                # Provider rules and tunnel grants keep precedence and their own rules.
                endpoint_id = self.grants.get((host, port), '')
                expected = host
            elif (host, port) in self.local:
                scheme, endpoint_id = self.local[(host, port)]
                if scheme != 'https':
                    raise Rejected('local-scheme', host, port)
                expected = None if is_literal else host
            elif self.audited:
                if is_literal:
                    raise Rejected('invalid-request', host, port)
                if port != 443:
                    raise Rejected('policy-denied', host, port)
                endpoint_id = ''
                expected = host
            else:
                raise Rejected('invalid-request' if is_literal else 'policy-denied', host, port)
            upstream_reader, upstream_writer = await self.connect(host, port)
            if stream.closed:
                return
            stream.opened = True
            await stream.channel.frame(OPEN_OK, stream.ident, stream=stream)
            counted = Counted(upstream_reader, upstream_writer)
            upstream_reader = upstream_writer = counted
            self.audit.request('connect', ident=endpoint_id, method='CONNECT', host=host,
                               port=port, path='', outcome='allowed', status='open', received=0, sent=0,
                               started=started)
            self.reserve()
            try:
                parser = await self.inspect(stream, upstream_writer, expected)
                await self.retry_gate(stream, upstream_reader, upstream_writer, parser)
                admitted = True
            finally:
                parser = None
                self.inspection_storage -= STORAGE
            await bridge(stream, upstream_reader, upstream_writer)
        except TLSRejected as error:
            self.audit.denied('connect', str(error), host, port)
        except Rejected as error:
            self.audit.denied('connect', error.reason, error.host, error.port)
            if not stream.closed:
                if error.reason == 'invalid-request':
                    reason = b'invalid'
                elif error.reason in ('policy-denied', 'unsafe-address', 'local-scheme', 'local-address'):
                    reason = b'denied'
                else:
                    reason = b'unavailable'
                await stream.channel.frame(OPEN_ERR, stream.ident, reason, stream=stream)
        except (OSError, asyncio.TimeoutError):
            if admitted:
                close_reason = 'connection-failure'
                raise StreamClosed() from None
            else:
                self.audit.denied('connect', 'connection-failure', host, port)
                if not stream.opened and not stream.closed:
                    await stream.channel.frame(OPEN_ERR, stream.ident, b'unavailable', stream=stream)
        finally:
            if upstream_writer:
                try:
                    upstream_writer.close()
                except (OSError, asyncio.TimeoutError):
                    if admitted:
                        close_reason = 'connection-failure'
            if counted is not None:
                if close_reason:
                    self.audit.record(close_reason, host, port)
                self.audit.request('connect', ident=endpoint_id, method='CONNECT', host=host,
                                   port=port, path='', outcome='closed', status='closed', received=counted.sent,
                                   sent=counted.received, started=started, reason=close_reason)

    async def http_forward(self, stream, head):
        """Forward one plain-HTTP exchange to a declared local endpoint (design D7)."""
        began = time.monotonic()
        method = host = endpoint_id = ''
        port = 0
        received = sent = 0
        status = ''
        recorded = False
        upstream_writer = None

        def record(outcome, status_value, reason):
            nonlocal recorded
            if recorded:
                return
            recorded = True
            self.audit.request('http', ident=endpoint_id, method=method, host=host, port=port, path='',
                               outcome=outcome, status=status_value, received=received, sent=sent,
                               started=began, reason=reason)

        async def deny(reason, payload, with_host=True):
            self.audit.denied('http', reason, host if with_host else '', port if with_host else 0)
            if not stream.closed:
                await stream.channel.frame(OPEN_ERR, stream.ident, payload, stream=stream)

        async def write_upstream(data):
            nonlocal received
            upstream_writer.write(data)
            await bounded(upstream_writer.drain(), 30)
            received += len(data)

        async def write_client(data):
            nonlocal sent
            await stream.send(data)
            sent += len(data)

        async def stream_chunk(body, size):
            """Stream one validated chunk; True once the terminal chunk completed."""
            if size == 0:
                total = 0
                while True:
                    trailer = await body.read_line(MAX_TRAILERS)
                    total += len(trailer) + 2
                    if total > MAX_TRAILERS or trailer[:1] in (b' ', b'\t'):
                        raise InvalidRequest()
                    if not trailer:
                        break
                    field_line(trailer)
                await write_upstream(b'0\r\n\r\n')
                return True
            await write_upstream(f'{size:x}\r\n'.encode('ascii'))
            remaining = size
            while remaining:
                part = await body.read_upto(remaining)
                await write_upstream(part)
                remaining -= len(part)
            if await body.read_exactly(2) != b'\r\n':
                raise InvalidRequest()
            await write_upstream(b'\r\n')
            return False

        try:
            try:
                request = parse_forward_head(head)
            except InvalidRequest:
                await deny('invalid-request', b'invalid', with_host=False)
                return
            method, host, port = request['method'], request['host'], request['port']
            # Existing provider destinations and tunnel grants keep precedence (D11).
            if (host, port) in self.rules or (host, port) not in self.local:
                await deny('policy-denied', b'denied')
                return
            scheme, endpoint_id = self.local[(host, port)]
            if scheme != 'http':
                await deny('local-scheme', b'denied')
                return
            # The destination is resolved and validated before admission, so
            # head, policy, scheme and local-address refusals never open an
            # upstream socket. A chunked body is frame-checked on its first
            # chunk-size line before the upstream connection is opened too.
            try:
                addresses = await self.resolve_route(host, port)
                if not request['chunked']:
                    upstream_reader, upstream_writer = await self.connect_addresses(addresses, host, port)
            except Rejected as error:
                payload = b'denied' if error.reason in (
                    'policy-denied', 'local-address', 'local-scheme', 'unsafe-address') else (
                    b'invalid' if error.reason == 'invalid-request' else b'unavailable')
                await deny(error.reason, payload)
                return
            except (OSError, asyncio.TimeoutError):
                await deny('connection-failure', b'unavailable')
                return
            if stream.closed:
                record('failed', status, 'connection-failure')
                return
            stream.opened = True
            await stream.channel.frame(OPEN_OK, stream.ident, stream=stream)
            body = BodyBuffer(stream)
            try:
                done = False
                if request['chunked']:
                    if request['expect_continue']:
                        await write_client(b'HTTP/1.1 100 Continue\r\n\r\n')
                    try:
                        first_line = await body.read_line(MAX_CHUNK_LINE)
                        first_size = parse_chunk_size(first_line.split(b';', 1)[0])
                    except InvalidRequest:
                        # A malformed body framing is denied before any upstream
                        # byte leaves the trusted path. The denial row is
                        # already durable; a vanished client cannot add a
                        # second failed row on top of it.
                        self.audit.denied('http', 'invalid-request', host, port)
                        try:
                            if not stream.closed:
                                await write_client(SYNTHETIC_400)
                        except (StreamClosed, OSError, asyncio.TimeoutError):
                            pass
                        return
                    try:
                        upstream_reader, upstream_writer = await self.connect_addresses(addresses, host, port)
                    except Rejected:
                        await write_client(SYNTHETIC_502)
                        record('failed', 502, 'upstream-unavailable')
                        return
                    except (OSError, asyncio.TimeoutError):
                        await write_client(SYNTHETIC_502)
                        record('failed', 502, 'connection-failure')
                        return
                    await write_upstream(request['head'])
                    done = await stream_chunk(body, first_size)
                    while not done:
                        line = await body.read_line(MAX_CHUNK_LINE)
                        done = await stream_chunk(body, parse_chunk_size(line.split(b';', 1)[0]))
                else:
                    await write_upstream(request['head'])
                    if request['expect_continue']:
                        await write_client(b'HTTP/1.1 100 Continue\r\n\r\n')
                    if request['content_length'] is not None:
                        remaining = request['content_length']
                        while remaining:
                            part = await body.read_upto(remaining)
                            await write_upstream(part)
                            remaining -= len(part)
                response_buffer = bytearray()

                async def bad_upstream():
                    nonlocal status
                    try:
                        await write_client(SYNTHETIC_502)
                    except (StreamClosed, OSError, asyncio.TimeoutError):
                        pass
                    status = 502
                    record('failed', 502, 'upstream-invalid')

                while True:
                    try:
                        response_head = await read_response_head(upstream_reader, response_buffer)
                        code, status_line, headers = parse_response_head(response_head)
                    except (InvalidRequest, OSError, asyncio.TimeoutError):
                        await bad_upstream()
                        return
                    if code == 101 or (100 <= code < 200 and code not in (100, 102, 103)):
                        await bad_upstream()
                        return
                    if code in (100, 102, 103):
                        await write_client(response_head_bytes(status_line, headers, close=False))
                        continue
                    status = code
                    await write_client(response_head_bytes(status_line, headers, close=True))
                    break
                if response_buffer:
                    chunk = bytes(response_buffer)
                    response_buffer.clear()
                    await write_client(chunk)
                while True:
                    chunk = await bounded(upstream_reader.read(MAX_DATA), IDLE_TIMEOUT)
                    if not chunk:
                        break
                    await write_client(chunk)
                await stream.eof()
                record('allowed', status, '')
            except InvalidRequest:
                record('failed', status, 'invalid-request')
            except (OSError, asyncio.TimeoutError, StreamClosed, asyncio.IncompleteReadError):
                record('failed', status, 'connection-failure')
        finally:
            if upstream_writer is not None:
                upstream_writer.close()

    async def dependency(self, stream, data):
        began = time.monotonic()
        # The request line's target only selects the record kind and, for an
        # ACL request, its normalized destination; it is never recorded itself.
        first = data.split(b'\r\n', 1)[0].split(b' ')
        target = first[1].decode('ascii', 'replace') if len(first) == 3 else ''
        kind = 'acl' if target.startswith(mirror.ACL_PREFIX) else 'mirror'
        try:
            request = mirror.parse_request(data)
            if request.target.startswith(mirror.ACL_PREFIX):
                destination = mirror.acl_route(request.target, self.acls)
            else:
                destination = mirror.route(request.target, self.mirror_profiles)
        except mirror.Rejected as error:
            host, port = mirror.acl_destination(target) if kind == 'acl' else ('', 0)
            self.audit.denied(kind, str(error), host, port)
            await stream.channel.frame(OPEN_ERR, stream.ident, b'denied', stream=stream)
            return
        stream.opened = True
        await stream.channel.frame(OPEN_OK, stream.ident, stream=stream)
        started = False
        status = ''
        sent = 0

        async def sink(data):
            nonlocal started, status, sent
            if not started:
                match = re.match(rb'HTTP/1\.1 ([0-9]{3}) ', data)
                status = int(match[1]) if match else ''
            started = True
            sent += len(data)
            await stream.send(data)

        url = urlsplit(destination.url)
        ident = (destination.revision if kind == 'acl'
                 else f"{destination.profile}/{destination.upstream.get('id', '')}")
        outcome, reason = 'allowed', ''
        try:
            await self.mirror_client.transfer(request, destination, sink, self.mirror_cache)
        except (mirror.Rejected, OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError) as error:
            reason = str(error) if isinstance(error, mirror.Rejected) else 'mirror-upstream-failure'
            outcome = 'failed'
            self.audit.record(reason)
            if not started:
                await sink(mirror.response_head((502, {}, 0, False)))
        self.audit.request(kind, ident=ident, method=request.method, host=url.hostname or '', port=url.port or 443,
                           path=url.path, outcome=outcome, status=status, received=len(data), sent=sent,
                           started=began, reason=reason)
        await stream.eof()

    async def handle(self, reader, writer):
        # The proxy is session-owned. Only the single bootstrap channel is used;
        # no channel reconnect or protocol administration is supported.
        if self.active:
            writer.close()
            return
        self.active += 1
        channel = Channel(reader, writer, on_open=self.tunnel if self.provider else None, audit=self.audit,
                          on_mirror=self.dependency if self.mirror_profiles is not None else None,
                          on_http=self.http_forward if self.provider else None)
        try:
            await channel.start()
            await channel.receiver
        except (OSError, ProtocolError, asyncio.TimeoutError, asyncio.IncompleteReadError):
            self.audit.record('transport-unavailable')
        finally:
            await channel.close()
            # Do not accept a replacement channel after the bootstrap disconnects.



def validate_manifest(manifest, policy_identity, profile, session):
    expected_filter = GUARD_FILTERS.get(linux_architecture(os.uname().machine))
    if (not expected_filter or manifest.get('filter') != expected_filter or
            manifest.get('policy') != policy_identity or manifest.get('profile') != profile or
            manifest.get('session') != session or manifest.get('protocol') != MUX_PROTOCOL or
            manifest.get('tls_enforcement') != ENFORCEMENT or
            manifest.get('revision') != GUARD_REVISION or manifest.get('required_abi') != GUARD_REQUIRED_ABI or
            not re.fullmatch(r'[a-f0-9]{64}', manifest.get('sha256', ''))):
        raise ValueError('invalid protected session manifest')


def open_mirror_cache(manifest, env=None, *, logs_dir=Path('/logs'), cache_dir=Path('/cache')):
    environ = os.environ if env is None else env
    mode = manifest.get('mirror_cache', '')
    env_cache = environ.get('EGRESS_MIRROR_CACHE', '')
    env_ro = environ.get('EGRESS_MIRROR_CACHE_RO', '')
    if mode not in ('', 'rw', 'ro') or env_ro not in ('', '1'):
        raise ValueError('invalid protected mirror cache configuration')
    if mode in ('rw', 'ro'):
        if env_cache != str(cache_dir) or (env_ro == '1') != (mode == 'ro'):
            raise ValueError('invalid protected mirror cache configuration')
        if cache_dir.is_symlink() or not cache_dir.is_dir():
            raise ValueError('invalid protected mirror cache directory')
        return Cache(cache_dir, read_only=(mode == 'ro'))
    if env_cache or env_ro:
        raise ValueError('invalid protected mirror cache configuration')
    directory = logs_dir / 'cache'
    directory.mkdir(mode=0o700, exist_ok=True)
    return Cache(directory, capacity=EPHEMERAL_CAPACITY, object_limit=EPHEMERAL_OBJECT_LIMIT,
                 entries=EPHEMERAL_ENTRIES, ttl=EPHEMERAL_TTL)



LOCAL_CONFIG = Path('/config/local.json')


def load_local_endpoints(manifest):
    """Verify the protected local endpoint snapshot and return its entries."""
    if 'local' not in manifest:
        return []
    if not re.fullmatch(r'[a-f0-9]{64}', manifest.get('local', '')):
        raise ValueError('invalid protected local endpoint identity')
    content = LOCAL_CONFIG.read_bytes()
    if hashlib.sha256(content).hexdigest() != manifest['local']:
        raise ValueError('invalid protected local endpoint identity')
    return local_endpoints.snapshot(local_endpoints.decode(content, local_endpoints.MAX_SNAPSHOT))['endpoints']


def readiness_line(policy_identity, manifest):
    return f"{policy_identity} guard={manifest['sha256']} mux={MUX_PROTOCOL} tls={ENFORCEMENT} filter={manifest['filter']}\n"


async def main(*, mirror_resolver=None, connect_fixture=None, audited_fixture=None):
    manifest = json.loads(Path('/config/manifest.json').read_text())
    mode = manifest.get('mode', 'provider')
    if mode not in ('provider', 'mirror', 'audited') or mode != os.environ.get('EGRESS_MODE', 'provider'):
        raise ValueError('invalid protected egress mode')
    profile, policy_identity = None, 'audited' if mode == 'audited' else 'mirror'
    if mode == 'provider':
        policy = load('/config/policy.json')
        profile, policy_identity = selected(policy, os.environ['EGRESS_PROFILE']), revision(policy)
    validate_manifest(manifest, policy_identity, os.environ['EGRESS_PROFILE'], os.environ['EGRESS_SESSION'])
    if connect_fixture is not None:
        # Only the qualification fixture entrypoint passes this (design D5 of
        # add-acl-tunnel-grants): its isolated destination as the mirror session's
        # allowlist. The production entrypoint passes none and reads no policy.
        if mode != 'mirror':
            raise ValueError('the qualification CONNECT fixture requires mirror mode')
        profile = {'destinations': connect_fixture}
    if audited_fixture is not None and mode != 'audited':
        raise ValueError('the audited qualification fixture requires audited mode')
    profiles = client = cache = None
    acls, tunnels = [], []
    os.umask(0o077)
    if 'mirror' in manifest:
        content = Path('/config/mirror.json').read_bytes()
        if hashlib.sha256(content).hexdigest() != manifest['mirror']:
            raise ValueError('invalid protected mirror identity')
        limit = mirror_policy.MAX_PROFILE * mirror_policy.MAX_NAMES
        profiles = mirror_policy.snapshot(mirror_policy.decode(content, limit))['profiles']
        ca = Path('/config/ca.pem')
        ca_identity = hashlib.sha256(ca.read_bytes()).hexdigest() if ca.is_file() else ''
        if ca_identity != manifest['ca']:
            raise ValueError('invalid protected mirror CA identity')
        client = mirror.Client(ca if ca_identity else None, ca_identity=ca_identity,
                               **({'resolver': mirror_resolver} if mirror_resolver else {}))
        cache = open_mirror_cache(manifest)
        policy_identity += f" mirror={manifest['mirror']} mode={mode} ca={ca_identity}"
        if 'acl' in manifest:
            content = Path('/config/acl.json').read_bytes()
            if hashlib.sha256(content).hexdigest() != manifest['acl']:
                raise ValueError('invalid protected ACL identity')
            snapshot = mirror_policy.acl_snapshot(mirror_policy.decode(content, mirror_policy.MAX_ACL_SNAPSHOT))
            acls, tunnels = snapshot['acls'], snapshot['tunnels']
            policy_identity += f" acl={manifest['acl']}"
    elif mode in ('mirror', 'audited'):
        raise ValueError('missing protected mirror snapshot')
    elif os.environ.get('EGRESS_MIRROR_CACHE') or os.environ.get('EGRESS_MIRROR_CACHE_RO'):
        raise ValueError('invalid protected mirror cache configuration')
    local = load_local_endpoints(manifest)
    if 'local' in manifest:
        policy_identity += f" local={manifest['local']}"
    proxy = Proxy(profile, Traffic('/logs', os.environ['EGRESS_SESSION']),
                  mirror_profiles=profiles, mirror_client=client, mirror_cache=cache, acls=acls, tunnels=tunnels,
                  local=local, audited=(mode == 'audited'), audited_fixture=audited_fixture)
    server = await asyncio.start_unix_server(proxy.handle, '/transport/proxy.sock', limit=MAX_HEADER)
    Path('/transport/ready').write_text(readiness_line(policy_identity, manifest))
    async with server:
        await server.serve_forever()


if __name__ == '__main__':
    asyncio.run(main())
