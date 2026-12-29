"""Disposable TLS fixture entrypoint using the selected production proxy code."""
import asyncio
import json
import os
from pathlib import Path
import socket
import ssl
import sys

sys.path.insert(0, '/opt/hull-egress')
import proxy
from policy import PolicyError, unique_object

original_resolver = socket.getaddrinfo
PEER_PORT = 8443


def resolve(host, port, *args, **kwargs):
    # Exact fixture-only DNS mapping. Production resolution/address validation
    # still executes against the separate protected fixture policy. Audited
    # qualification maps the port-443 fixture to the controlled TLS peer.
    if host == 'qualification.invalid':
        return original_resolver('127.0.0.1', PEER_PORT if port == 443 else port, *args, **kwargs)
    if host == 'qualification-unsafe.invalid' and port == 443:
        return original_resolver('127.0.0.1', PEER_PORT, *args, **kwargs)
    return original_resolver(host, port, *args, **kwargs)


socket.getaddrinfo = resolve


# The gate's isolated CONNECT fixture for mirror qualification: the provider
# fixture's destination with its controlled-peer address exception.
CONNECT_FIXTURE = {'schema': 1, 'destinations': [{'host': 'qualification.invalid', 'port': 8443,
                                                  'addresses': ['127.0.0.1']}]}
AUDITED_CONNECT_FIXTURE = {'schema': 1, 'audited': [{'host': 'qualification.invalid', 'port': 443,
                                                    'addresses': ['127.0.0.1']}]}


def fixed_fixture(value, key, expected):
    """The exact gate fixture, with strict JSON types and fields."""
    if (type(value) is not dict or set(value) != {'schema', key} or type(value['schema']) is not int
            or value['schema'] != 1 or type(value[key]) is not list or len(value[key]) != 1):
        return False
    entry = value[key][0]
    if type(entry) is not dict or set(entry) != {'host', 'port', 'addresses'}:
        return False
    addresses = entry['addresses']
    return (type(entry['host']) is str and entry['host'] == expected['host']
            and type(entry['port']) is int and entry['port'] == expected['port']
            and type(addresses) is list and len(addresses) == 1
            and type(addresses[0]) is str and addresses[0] == expected['addresses'][0])


def fixture_value(path):
    try:
        return json.loads(path.read_text(), object_pairs_hook=unique_object)
    except (OSError, ValueError, PolicyError):
        raise ValueError('invalid qualification CONNECT fixture') from None


def connect_fixture(mode, path=Path('/qualification/connect.json')):
    """The mirror qualification proxy's session allowlist, exactly the gate's fixture, or None."""
    if mode != 'mirror':
        return None
    if not fixed_fixture(fixture_value(path), 'destinations', CONNECT_FIXTURE['destinations'][0]):
        raise ValueError('invalid qualification CONNECT fixture')
    return CONNECT_FIXTURE['destinations']


def audited_fixture(mode, path=Path('/qualification/connect.json')):
    """The audited qualification proxy's public-rule exception, or None outside audited mode."""
    if mode != 'audited':
        return None
    if not fixed_fixture(fixture_value(path), 'audited', AUDITED_CONNECT_FIXTURE['audited'][0]):
        raise ValueError('invalid qualification CONNECT fixture')
    return {('qualification.invalid', 443): ('127.0.0.1',)}


def mirror_fixture_resolver(host, port, allowed):
    if (host, port, allowed) == ('qualification.invalid', 8443, None):
        allowed = ['127.0.0.1']
    return proxy.resolved_addresses(host, port, allowed)


async def main():
    trust = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    trust.load_cert_chain('/qualification/cert.pem', '/qualification/key.pem')
    counts = []
    requests = []
    # Plain-HTTP peer evidence carries a phase tag. Connections after the two
    # TLS checks (the plain-HTTP probe window) belong to this evidence alone,
    # whatever their first byte, so a zero-byte leak can never masquerade as
    # the expected zero-byte TLS mismatch connection in the counters.
    http_evidence = {'phase': 'pre-tls', 'connections': 0, 'bytes': 0}
    http_log = Path('/logs/qualification-http.json')

    def persist_http_evidence():
        temporary = http_log.with_name('.qualification-http.json.tmp')
        temporary.write_text(json.dumps(http_evidence))
        os.replace(temporary, http_log)

    def record_http(peek):
        http_evidence['connections'] += 1
        http_evidence['bytes'] += len(peek)
        persist_http_evidence()

    def enter_post_tls():
        http_evidence['phase'] = 'post-tls'
        persist_http_evidence()

    def record_tls_count(value):
        counts.append(value)
        Path('/logs/qualification-counts.json').write_text(json.dumps(counts))
        if len(counts) == 2:
            # The TLS positive and mismatch checks are complete; everything
            # after this is plain-HTTP probe evidence.
            enter_post_tls()

    # TLS handshake buffering must be counted before SSL consumes ClientHello.
    # A blocking listener in an independent thread provides MSG_PEEK counters.
    import threading
    listener = socket.socket()
    listener.bind(('127.0.0.1', 8443)); listener.listen(8)
    persist_http_evidence()

    def serve():
        while True:
            raw, _ = listener.accept()
            raw.settimeout(5)
            try:
                try:
                    peek = raw.recv(16384, socket.MSG_PEEK)
                except OSError:
                    peek = b''
                count = len(peek)
                if http_evidence['phase'] == 'post-tls':
                    # Every connection of the plain-HTTP window is evidence,
                    # with or without bytes, TLS or not; never a TLS counter.
                    record_http(peek)
                    continue
                if not count:
                    record_tls_count(0)
                    continue
                if peek[0] != 0x16:
                    record_http(peek)
                    continue
                try:
                    secure = trust.wrap_socket(raw, server_side=True)
                except ssl.SSLError:
                    record_http(peek)
                    continue
                with secure:
                    header = bytearray()
                    while not header.endswith(b'\r\n\r\n') and len(header) < 8192:
                        chunk = secure.recv(1024)
                        if not chunk:
                            break
                        header.extend(chunk)
                    first, *fields = header.decode('ascii').split('\r\n')
                    method, target, _ = first.split(' ')
                    if target == '/':
                        record_tls_count(count)
                        body = b'qualification-tls-positive'
                    else:
                        headers = {line.partition(':')[0].lower() for line in fields}
                        credentials = bool(headers & {'authorization', 'cookie', 'proxy-authorization', 'x-api-key'})
                        requests.append([method, target, credentials])
                        Path('/logs/qualification-mirror.json').write_text(json.dumps(requests))
                        body = b'qualification-mirror-positive'
                    secure.sendall(b'HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: '
                                   + str(len(body)).encode() + b'\r\n\r\n' + body)
            except (ssl.SSLError, OSError):
                # A broken peer must not kill the listener thread or hide other probes.
                pass
            finally:
                raw.close()

    threading.Thread(target=serve, daemon=True).start()
    mode = os.environ.get('EGRESS_MODE', 'provider')
    await proxy.main(mirror_resolver=mirror_fixture_resolver,
                     connect_fixture=connect_fixture(mode),
                     audited_fixture=audited_fixture(mode))


if __name__ == '__main__':
    asyncio.run(main())
