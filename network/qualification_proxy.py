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

original_resolver = socket.getaddrinfo


def resolve(host, port, *args, **kwargs):
    # Exact fixture-only DNS mapping. Production resolution/address validation
    # still executes against the separate protected fixture policy.
    return original_resolver('127.0.0.1' if host == 'qualification.invalid' else host, port, *args, **kwargs)


socket.getaddrinfo = resolve


# The gate's isolated CONNECT fixture for mirror qualification: the provider
# fixture's destination with its controlled-peer address exception.
CONNECT_FIXTURE = {'schema': 1, 'destinations': [{'host': 'qualification.invalid', 'port': 8443,
                                                  'addresses': ['127.0.0.1']}]}


def connect_fixture(mode, path=Path('/qualification/connect.json')):
    """The mirror qualification proxy's session allowlist, exactly the gate's fixture, or None."""
    if mode != 'mirror':
        return None
    if json.loads(path.read_text()) != CONNECT_FIXTURE:
        raise ValueError('invalid qualification CONNECT fixture')
    return CONNECT_FIXTURE['destinations']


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
    await proxy.main(mirror_resolver=mirror_fixture_resolver,
                     connect_fixture=connect_fixture(os.environ.get('EGRESS_MODE', 'provider')))


if __name__ == '__main__':
    asyncio.run(main())
