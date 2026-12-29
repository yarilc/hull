"""Unit checks for the synthetic API shape table of tests/network_tls_fixture.py."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/network_tls_fixture.py'


def load_fixture():
    spec = importlib.util.spec_from_file_location('network_tls_fixture_unit', FIXTURE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ApiShapeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = load_fixture()

    def test_shape_table_keys_and_path_selection(self):
        self.assertEqual(set(self.fixture.API_SHAPES),
                         {'messages', 'responses', 'chat_completions', 'generate_content'})
        for key, path in (('messages', '/v1/messages'),
                          ('messages', '/v1/messages/count_tokens'),
                          ('responses', '/v1/responses'),
                          ('chat_completions', '/v1/chat/completions'),
                          ('generate_content', '/v1beta/models/fixture:streamGenerateContent')):
            with self.subTest(key=key, path=path):
                self.assertEqual(self.fixture.api_shape_key(path), key)
        self.assertIsNone(self.fixture.api_shape_key('/unknown'))

    def test_messages_shape(self):
        content_type, headers, body = self.fixture.build_api_response(
            'messages', '/v1/messages', {'tools': [{'name': 'Bash'}], 'messages': []})
        self.assertEqual(content_type, 'text/event-stream')
        self.assertEqual(headers.get('request-id'), 'synthetic-request')
        text = body.decode()
        self.assertIn('tool_use', text)
        self.assertIn('claude-tool-sentinel', text)
        self.assertIn('rovo-tool-sentinel', text)
        content_type, headers, body = self.fixture.build_api_response(
            'messages', '/v1/messages/count_tokens', {})
        self.assertEqual(content_type, 'application/json')
        self.assertEqual(json.loads(body), {'input_tokens': 1})

    def test_responses_shape(self):
        content_type, headers, body = self.fixture.build_api_response(
            'responses', '/v1/responses',
            {'tools': [{'name': 'shell'}], 'input': []})
        self.assertEqual(content_type, 'text/event-stream')
        self.assertEqual(headers.get('x-request-id'), 'synthetic-request')
        text = body.decode()
        self.assertIn('response.output_item.done', text)
        self.assertIn('function_call', text)
        self.assertIn('codex-tool-sentinel', text)

    def test_chat_completions_shape(self):
        for tool, sentinel in (('bash', 'pi-tool-sentinel'), ('shell', 'opencode-tool-sentinel')):
            with self.subTest(tool=tool):
                content_type, headers, body = self.fixture.build_api_response(
                    'chat_completions', '/v1/chat/completions',
                    {'tools': [{'function': {'name': tool}}], 'messages': []})
                self.assertEqual(content_type, 'text/event-stream')
                self.assertEqual(headers.get('x-request-id'), 'synthetic-request')
                text = body.decode()
                self.assertIn('chat.completion.chunk', text)
                self.assertIn(sentinel, text)
                self.assertTrue(text.endswith('data: [DONE]\n\n'))

    def test_generate_content_shape(self):
        content_type, headers, body = self.fixture.build_api_response(
            'generate_content', '/v1beta/models/fixture:streamGenerateContent',
            {'contents': [{'role': 'user', 'parts': [{'text': 'fixture'}]}]})
        self.assertEqual(content_type, 'text/event-stream')
        self.assertEqual(headers, {})
        text = body.decode()
        self.assertIn('functionCall', text)
        self.assertIn('agy-tool-sentinel', text)
        self.assertIn('data: ', text)


if __name__ == '__main__':
    unittest.main()
