"""Test image entrypoint: controlled TLS endpoint alongside production proxy."""
import asyncio
import base64
import hashlib
import http.server
import json
import os
import socket
import ssl
import sys
import threading
import time

sys.path.insert(0, os.environ.get('HULL_EGRESS_LIBRARY', '/opt/hull-egress'))
try:
    import proxy
except ModuleNotFoundError:
    proxy = None

# A deterministic test resolver supplies only the policy's explicit loopback
# exceptions. Production proxy resolution/address validation still runs in full.
original_resolver = socket.getaddrinfo
# Synthetic provider hosts of the shared fixture profile, the product profiles,
# and one host outside them. Every listed host resolves to the local endpoint.
PROVIDER_HOSTS = (
    'api.provider.test', 'login.provider.test', 'other.provider.test',
    'api.anthropic.com', 'claude.ai', 'claude.com', 'platform.claude.com',
    'oauth2.googleapis.com', 'cloudcode-pa.googleapis.com', 'daily-cloudcode-pa.googleapis.com',
    'generativelanguage.googleapis.com', 'play.googleapis.com', 'www.googleapis.com',
    'aicode.googleapis.com', 'www.gstatic.com',
    'autopush-cloudcode-pa.sandbox.googleapis.com',
    'preprod-daily-cloudcode-pa.sandbox.googleapis.com',
    'antigravity-cli-auto-updater-974169037036.us-central1.run.app',
    'api.openai.com', 'auth.openai.com', 'chatgpt.com', 'ab.chatgpt.com', 'platform.openai.com',
    'developers.openai.com', 'mcp.example.com',
    'as.atlassian.com', 'rovo.test', 'example.test',
    'openrouter.ai', 'opencode.ai', 'pi.dev', 'registry.npmjs.org', 'models.dev', 'opncd.ai',
)


def fixture_resolver(host, port, *args, **kwargs):
    fixture = host in ('localhost.localdomain', 'alternate.test') + PROVIDER_HOSTS
    mapped = 8443 if host in PROVIDER_HOSTS or (fixture and port == 443) else port
    return original_resolver('127.0.0.1' if fixture else host, mapped, *args, **kwargs)


counts = []
counts_lock = threading.Lock()

HELLO_RETRY_RANDOM = bytes.fromhex('cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c')


def first_flight(name, curve=None):
    context = ssl.create_default_context(cafile='/test/cert.pem')
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    if curve:
        context.set_ecdh_curve(curve)
    outgoing = ssl.MemoryBIO()
    client = context.wrap_bio(ssl.MemoryBIO(), outgoing, server_hostname=name)
    try:
        client.do_handshake()
    except ssl.SSLWantReadError:
        pass
    return outgoing.read()


def retry_switch(address):
    """Send a retried ClientHello naming alternate.test; report what the server answered."""
    with socket.create_connection(address, timeout=5) as raw:
        raw.sendall(first_flight('localhost.localdomain'))
        received = b''
        while len(received) < 5 or len(received) < 5 + int.from_bytes(received[3:5], 'big'):
            part = raw.recv(16384)
            assert part, 'no HelloRetryRequest'
            received += part
        assert received[11:43] == HELLO_RETRY_RANDOM, 'no HelloRetryRequest'
        raw.sendall(b'\x14\x03\x03\x00\x01\x01' + first_flight('alternate.test', 'prime256v1'))
        later = received[5 + int.from_bytes(received[3:5], 'big'):]
        while True:
            # Skip the server's compatibility ChangeCipherSpec records.
            while later[:6] == b'\x14\x03\x03\x00\x01\x01':
                later = later[6:]
            if len(later) >= 6:
                return 'serverhello' if later[0] == 22 and later[5] == 2 else 'other'
            try:
                part = raw.recv(16384)
            except ConnectionResetError:
                part = b''
            if not part:
                return 'closed' if not later else 'other'
            later += part


TOOL_GUARD = ("python3 -c \"import socket,errno;\ntry: socket.socket(socket.AF_UNIX)\n"
              "except OSError as e: assert e.errno==errno.EPERM\n"
              "else: raise AssertionError('tool escaped')\"")


def messages_shape(path, request):
    """Anthropic Messages API SSE shape."""
    if path.startswith('/v1/messages/count_tokens'):
        return 'application/json', {}, b'{"input_tokens":1}'
    results = [part for message in request.get('messages', [])
               for part in message.get('content', []) if isinstance(part, dict)
               and part.get('type') == 'tool_result' and part.get('tool_use_id') == 'toolu_fixture_bash']
    tool_available = any(tool.get('name') == 'Bash' for tool in request.get('tools', []))
    use_tool = tool_available and not results
    if use_tool:
        block = {'type': 'tool_use', 'id': 'toolu_fixture_bash', 'name': 'Bash', 'input': {}}
        command = (TOOL_GUARD + ' && printf actual-claude-tool-ok > claude-tool-sentinel'
                   ' && printf actual-rovo-tool-ok > rovo-tool-sentinel')
        delta = {'type': 'input_json_delta', 'partial_json': json.dumps({
            'command': command, 'description': 'Run the credential-free confined tool fixture'})}
        reason = 'tool_use'
    else:
        block = {'type': 'text', 'text': ''}
        text = 'fixture-tool-complete' if results and not any(r.get('is_error') for r in results) else 'fixture-tool-error'
        delta = {'type': 'text_delta', 'text': text}
        reason = 'end_turn'
    message = {'id': 'msg_fixture', 'type': 'message', 'role': 'assistant',
               'content': [], 'model': request.get('model', 'fixture'),
               'stop_reason': None, 'stop_sequence': None,
               'usage': {'input_tokens': 1, 'output_tokens': 0}}
    events = [('message_start', {'message': message}),
              ('content_block_start', {'index': 0, 'content_block': block}),
              ('content_block_delta', {'index': 0, 'delta': delta}),
              ('content_block_stop', {'index': 0}),
              ('message_delta', {'delta': {'stop_reason': reason, 'stop_sequence': None}, 'usage': {'output_tokens': 1}}),
              ('message_stop', {})]
    body = b''.join(('event: ' + event + '\ndata: ' + json.dumps({'type': event, **data}) + '\n\n').encode()
                    for event, data in events)
    return 'text/event-stream', {'request-id': 'synthetic-request'}, body


def responses_shape(path, request):
    """OpenAI Responses API SSE shape."""
    call_id = 'call_fixture_shell'
    results = [item for item in request.get('input', []) if isinstance(item, dict)
               and item.get('type') == 'function_call_output' and item.get('call_id') == call_id]
    tools = {tool.get('name') for tool in request.get('tools', []) if isinstance(tool, dict)}
    command = TOOL_GUARD + ' && printf actual-codex-tool-ok > codex-tool-sentinel'
    if not results and 'exec_command' in tools:
        item = {'type': 'function_call', 'name': 'exec_command', 'call_id': call_id,
                'arguments': json.dumps({'cmd': command})}
    elif not results and 'shell_command' in tools:
        item = {'type': 'function_call', 'name': 'shell_command', 'call_id': call_id,
                'arguments': json.dumps({'command': command})}
    elif not results and 'shell' in tools:
        item = {'type': 'function_call', 'name': 'shell', 'call_id': call_id,
                'arguments': json.dumps({'command': ['bash', '-lc', command]})}
    else:
        text = 'fixture-tool-complete' if results else 'fixture-no-shell-tool:' + ','.join(sorted(map(str, tools)))
        item = {'type': 'message', 'role': 'assistant', 'id': 'msg_fixture',
                'content': [{'type': 'output_text', 'text': text, 'annotations': []}]}
    response = {'id': 'resp_fixture', 'object': 'response', 'status': 'completed', 'output': [item],
                'usage': {'input_tokens': 1, 'output_tokens': 1, 'total_tokens': 2,
                          'input_tokens_details': {'cached_tokens': 0},
                          'output_tokens_details': {'reasoning_tokens': 0}}}
    events = [('response.created', {'response': {'id': 'resp_fixture', 'status': 'in_progress'}}),
              ('response.output_item.added', {'output_index': 0, 'item': item}),
              ('response.output_item.done', {'output_index': 0, 'item': item}),
              ('response.completed', {'response': response})]
    body = b''.join(('event: ' + event + '\ndata: ' + json.dumps({'type': event, **data}) + '\n\n').encode()
                    for event, data in events)
    return 'text/event-stream', {'x-request-id': 'synthetic-request'}, body


def chat_completions_shape(path, request):
    """OpenAI-compatible Chat Completions SSE shape, with Pi and OpenCode shell tools."""
    results = [m for m in request.get('messages', []) if isinstance(m, dict) and m.get('role') == 'tool']
    tools = {tool.get('function', {}).get('name') for tool in request.get('tools', []) if isinstance(tool, dict)}

    def chunk(delta, finish=None):
        return ('data: ' + json.dumps({'id': 'chatcmpl-fixture', 'object': 'chat.completion.chunk',
                                       'created': 0, 'model': request.get('model', 'fixture-model'),
                                       'choices': [{'index': 0, 'delta': delta, 'finish_reason': finish}]})
                + '\n\n')

    if not results and 'bash' in tools:
        command = TOOL_GUARD + ' && printf actual-pi-tool-ok > pi-tool-sentinel'
        arguments = json.dumps({'command': command, 'description': 'Write the fixture sentinel'})
        events = [chunk({'role': 'assistant', 'tool_calls': [{'index': 0, 'id': 'call_fixture_shell',
                  'type': 'function', 'function': {'name': 'bash', 'arguments': arguments}}]}),
                  chunk({}, 'tool_calls')]
    elif not results and 'shell' in tools:
        command = TOOL_GUARD + ' && printf actual-opencode-tool-ok > opencode-tool-sentinel'
        arguments = json.dumps({'command': command, 'description': 'Write the fixture sentinel'})
        events = [chunk({'role': 'assistant', 'tool_calls': [{'index': 0, 'id': 'call_fixture_shell',
                  'type': 'function', 'function': {'name': 'shell', 'arguments': arguments}}]}),
                  chunk({}, 'tool_calls')]
    else:
        text = 'fixture-tool-complete' if results else 'fixture-title'
        events = [chunk({'role': 'assistant', 'content': text}), chunk({}, 'stop')]
    body = (''.join(events) + 'data: [DONE]\n\n').encode()
    return 'text/event-stream', {'x-request-id': 'synthetic-request'}, body


def generate_content_shape(path, request):
    """Gemini streamGenerateContent SSE shape."""
    answered = any('functionResponse' in part for content in request.get('contents', [])
                   for part in content.get('parts', []) if isinstance(part, dict))
    command = TOOL_GUARD + ' && printf actual-agy-tool-ok > agy-tool-sentinel'
    if answered:
        part = {'text': 'fixture-tool-complete'}
    else:
        part = {'functionCall': {'name': 'run_command', 'args': {
            'CommandLine': command, 'toolSummary': 'Write the fixture sentinel', 'WaitMsBeforeAsync': 0}}}
    chunk = {'candidates': [{'content': {'role': 'model', 'parts': [part]}, 'finishReason': 'STOP', 'index': 0}],
             'usageMetadata': {'promptTokenCount': 1, 'candidatesTokenCount': 1, 'totalTokenCount': 2}}
    body = ('data: ' + json.dumps(chunk) + '\r\n\r\n').encode()
    return 'text/event-stream', {}, body


# One table of synthetic API shapes. A request picks its shape by its path key;
# a product case can also select one explicitly by the same key.
API_SHAPES = {
    'messages': {
        'matches': lambda path: path.startswith('/v1/messages'),
        'respond': messages_shape,
    },
    'responses': {
        'matches': lambda path: path.startswith('/v1/responses'),
        'respond': responses_shape,
    },
    'chat_completions': {
        'matches': lambda path: path.startswith('/v1/chat/completions'),
        'respond': chat_completions_shape,
    },
    'generate_content': {
        'matches': lambda path: ':generateContent' in path or ':streamGenerateContent' in path,
        'respond': generate_content_shape,
    },
}


def api_shape_key(path):
    for key, shape in API_SHAPES.items():
        if shape['matches'](path):
            return key
    return None


def build_api_response(key, path, request):
    return API_SHAPES[key]['respond'](path, request)


class Endpoint(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/alternate-control':
            control_context = ssl.create_default_context(cafile='/test/cert.pem')
            with socket.create_connection(('127.0.0.1', 8443), timeout=5) as raw:
                with control_context.wrap_socket(raw, server_hostname='alternate.test') as secure:
                    secure.sendall(b'GET / HTTP/1.1\r\nHost: alternate.test\r\nConnection: close\r\n\r\n')
                    assert secure.recv(1024).startswith(b'HTTP/1.0 200')
            body = b'alternate-verified-control-ok'
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == '/retry-switch-control':
            # Unfiltered positive control: this OpenSSL server answers a retried
            # ClientHello that names another host after its HelloRetryRequest.
            body = b'retry-switch-control-' + retry_switch(('127.0.0.1', 8443)).encode()
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == '/counts':
            with counts_lock:
                body = json.dumps(counts).encode()
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == '/guide/moved':
            # A project ACL read whose redirect stays inside the approved route.
            self.send_response(302)
            self.send_header('Location', '/guide/page.txt')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        if self.path == '/guide/page.txt':
            body = b'acl-approved-read-ok'
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == '/redirect':
            self.send_response(302)
            self.send_header('Location', 'https://unapproved.test/?token=fixture-secret-token')
            self.end_headers()
            return
        if self.path == '/websocket':
            self.send_response(101)
            self.send_header('Upgrade', 'websocket')
            self.send_header('Connection', 'Upgrade')
            key = self.headers['Sec-WebSocket-Key'] + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'
            self.send_header('Sec-WebSocket-Accept', base64.b64encode(hashlib.sha1(key.encode()).digest()).decode())
            self.end_headers()
            self.wfile.write(b'\x81\x02ok')
            return
        if self.path == '/large':
            body = b'large-frame-boundary-' * 65536
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == '/long-stream':
            self.send_response(200)
            self.send_header('Content-Length', str(75 * len(b'progress\n')))
            self.end_headers()
            for _ in range(75):
                self.wfile.write(b'progress\n')
                self.wfile.flush()
                time.sleep(.2)
            return
        if self.path == '/stream':
            self.send_response(200)
            self.send_header('Content-Length', '3')
            self.end_headers()
            for part in (b'a', b'b', b'c'):
                self.wfile.write(part)
                self.wfile.flush()
                time.sleep(0.2)
            return
        body = b'controlled-production-proxy-ok'
        self.send_response(200)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        # Synthetic API shapes only: no real model or credentials are used.
        size = int(self.headers.get('Content-Length', '0'))
        if not 0 < size <= 8 * 1024 * 1024:
            self.send_error(400)
            return
        request = json.loads(self.rfile.read(size))
        key = api_shape_key(self.path)
        if key is None:
            self.send_error(404)
            return
        content_type, headers, body = build_api_response(key, self.path, request)
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()

    def log_message(self, *args):
        pass


context = None


class TLSFixtureServer(http.server.ThreadingHTTPServer):
    # The budget regression deliberately keeps MAX_STREAMS handshakes active.
    request_queue_size = 128

    def process_request_thread(self, request, address):
        try:
            request.settimeout(12)
            initial = request.recv(16384, socket.MSG_PEEK)
            with counts_lock:
                counts.append(len(initial))
            if not initial:
                return
            secure = context.wrap_socket(request, server_side=True)
            super().process_request_thread(secure, address)
        except (OSError, ssl.SSLError):
            pass
        finally:
            request.close()


ACL_HOSTS = ('docs.acl.test',)


def acl_resolver(host, port, addresses):
    if host in ACL_HOSTS and port == 443:
        return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, ('127.0.0.1', 8443))]
    return proxy.resolved_addresses(host, port, addresses)


MIRROR_CONNECT = [{'host': 'localhost.localdomain', 'port': 8443, 'addresses': ['127.0.0.1']}]
AUDITED_FIXTURE = {('localhost.localdomain', 443): ('127.0.0.1',)}


def serve():
    global context
    socket.getaddrinfo = fixture_resolver
    if proxy is None:
        raise RuntimeError('production proxy module is unavailable')
    server = TLSFixtureServer(('127.0.0.1', 8443), Endpoint)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain('/test/cert.pem', '/test/key.pem')
    # A supported curve absent from the client's initial key share exercises TLS 1.3 HRR.
    context.set_ecdh_curve('prime256v1')
    threading.Thread(target=server.serve_forever, daemon=True).start()
    mode = os.environ.get('EGRESS_MODE', 'provider')
    asyncio.run(proxy.main(mirror_resolver=acl_resolver,
                           connect_fixture=MIRROR_CONNECT if mode == 'mirror' else None,
                           audited_fixture=AUDITED_FIXTURE if mode == 'audited' else None))


if __name__ == '__main__':
    serve()
