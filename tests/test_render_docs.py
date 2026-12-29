"""Reference-only tests for docs/templates/ and tools/render_docs.py."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'tools/render_docs.py'
LINK_RE = re.compile(r'\[[^\]]+\]\(([^)]+)\)')
HEADING_RE = re.compile(r'^#{1,6}\s+(.*)$', re.M)


def load_tool():
    spec = importlib.util.spec_from_file_location('render_docs_tool', TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_quiet(tool, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = tool.main(argv)
    return code, out.getvalue(), err.getvalue()


def table_rows_with_unescaped_code_pipe(text):
    rows = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(('```', '~~~')):
            in_fence = not in_fence
            continue
        if in_fence or not line.startswith('|'):
            continue
        for match in re.finditer(r'(`+)(.*?)\1', line):
            if re.search(r'(?<!\\)\|', match.group(2)):
                rows.append((number, line))
                break
    return rows


class RenderDocsTests(unittest.TestCase):
    def setUp(self):
        self.tool = load_tool()
        self.ap = self.tool._agent_profile()
        self.templates = self.tool.load_templates_from_dir(ROOT)
        self.help_templates = self.tool.load_help_templates(ROOT)
        self.products = self.tool._assembler().list_products(ROOT)

    def product_profile(self, name):
        return self.ap.load(ROOT / 'products' / name / 'agent/profile.json')

    def test_templates_contain_no_agent_identifiers(self):
        identifiers = set()
        for name in self.products:
            identifiers.update(self.product_profile(name).identifiers)
        identifiers.update(self.ap.load(ROOT / 'tests/fixtures/agent/profile.json').identifiers)
        identifiers.update(self.ap.load(ROOT / 'tests/fixtures/shell-agent/profile.json').identifiers)
        pattern = re.compile('|'.join(map(re.escape, sorted(identifiers))), re.IGNORECASE)
        hits = []
        for name, text in (*self.templates.items(), *self.help_templates.items()):
            for lineno, line in enumerate(text.splitlines(), 1):
                if pattern.search(line):
                    hits.append(f'{name}:{lineno}: {line}')
        self.assertEqual([], hits)

    def test_check_renders_every_product_in_memory_and_writes_nothing(self):
        def forbidden(*args, **kwargs):
            raise AssertionError('--check wrote a file')
        with mock.patch.object(self.tool, 'write_atomic', side_effect=forbidden):
            code, _, err = run_quiet(self.tool, ['--check'])
        self.assertEqual(0, code, err)
        for rel in ('docs/setup.md', 'docs/linux.md', 'help/main.txt'):
            self.assertFalse((ROOT / rel).exists(), rel)

    def test_every_product_renders_concise_and_neutral_documents(self):
        for name in self.products:
            profile = self.product_profile(name)
            notes = (ROOT / 'products' / name / 'agent/readme-notes.md').read_text(encoding='utf-8')
            setup_notes = (ROOT / 'products' / name / 'agent/setup-notes.md').read_text(encoding='utf-8')
            agent_help = (ROOT / 'products' / name / 'agent/help.txt').read_text(encoding='ascii')
            rendered = self.tool.render_all(
                self.templates, profile, notes=notes, setup_guide=True, setup_notes=setup_notes,
                reference_tag='hull-ref-50', is_reference=False, product_definition=True)
            rendered.update(self.tool.render_help(self.help_templates, profile, agent_help=agent_help))
            self.assertLessEqual(len(rendered['README.md'].splitlines()), 160, name)
            for rel, text in rendered.items():
                self.assertNotIn('\r', text, rel)
                self.assertIsNone(self.tool.PLACEHOLDER_RE.search(text), f'{name}/{rel}')
                self.assertEqual([], table_rows_with_unescaped_code_pipe(text), f'{name}/{rel}')
                self.assertNotIn('adopted from `hull-core`', text, f'{name}/{rel}')
                self.assertNotIn('Propagation guide', text, f'{name}/{rel}')
            self.assertIn('**Contracts & maintainers:**', rendered['README.md'])
            self.assertIn('[Validation record]', rendered['README.md'])
            notice = rendered['README.md'].splitlines()[0]
            self.assertIn('Generated from docs/templates/README.md.tmpl', notice)
            self.assertNotIn('hull-core docs/templates', notice)

    def test_unknown_and_unclosed_placeholders_fail_closed(self):
        profile = self.product_profile('hull-core')
        with self.assertRaises(self.tool.RenderError):
            self.tool.render_all({'README.md.tmpl': 'Hello {{UNKNOWN_TOKEN}}\n'}, profile)
        with self.assertRaises(self.tool.RenderError):
            self.tool.render_all({'README.md.tmpl': 'Hello {{NAME\n'}, profile)
        with tempfile.TemporaryDirectory(prefix='render-docs-fail-') as tmp:
            base = Path(tmp)
            (base / 'docs/templates').mkdir(parents=True)
            shutil.copytree(ROOT / 'docs/templates/help', base / 'docs/templates/help')
            (base / 'docs/templates/README.md.tmpl').write_text('Broken {{NO_SUCH_KEY}}\n', encoding='utf-8')
            (base / 'agent').mkdir()
            shutil.copy2(ROOT / 'products/hull-core/agent/profile.json', base / 'agent/profile.json')
            code, _, err = run_quiet(self.tool, ['--target', str(base), '--templates', str(base)])
            self.assertEqual(1, code)
            self.assertIn('NO_SUCH_KEY', err)
            self.assertFalse((base / 'README.md').exists())

    def target_copy(self, tmp, profile_source, *, with_templates=True):
        copy = Path(tmp) / 'target'
        (copy / 'agent').mkdir(parents=True)
        shutil.copy2(profile_source, copy / 'agent/profile.json')
        if (profile_source.parent / 'help.txt').is_file():
            shutil.copy2(profile_source.parent / 'help.txt', copy / 'agent/help.txt')
        else:
            (copy / 'agent/help.txt').write_text('', encoding='ascii')
        if with_templates:
            shutil.copytree(ROOT / 'docs/templates', copy / 'docs/templates')
        return copy

    def test_target_renders_and_check_reports_stale_file(self):
        with tempfile.TemporaryDirectory(prefix='render-target-') as tmp:
            copy = self.target_copy(tmp, ROOT / 'products/hull-core/agent/profile.json')
            code, _, err = run_quiet(self.tool, ['--target', str(copy), '--templates', str(ROOT)])
            self.assertEqual(0, code, err)
            self.assertTrue((copy / 'README.md').is_file())
            self.assertTrue((copy / 'docs/setup.md').is_file())
            self.assertTrue((copy / 'help/main.txt').is_file())
            code, _, err = run_quiet(self.tool, ['--check', '--target', str(copy), '--templates', str(ROOT)])
            self.assertEqual(0, code, err)
            (copy / 'docs/macos.md').write_text('# stale\n', encoding='utf-8')
            code, _, err = run_quiet(self.tool, ['--check', '--target', str(copy), '--templates', str(ROOT)])
            self.assertEqual(1, code)
            self.assertIn('docs/macos.md', err)

    def test_target_without_profile_is_refused_naming_assembly(self):
        with tempfile.TemporaryDirectory(prefix='render-no-profile-') as tmp:
            target = Path(tmp) / 'no-profile'
            target.mkdir()
            for args in (['--target', str(target)], ['--check', '--target', str(target)]):
                with self.subTest(args=args):
                    code, _, err = run_quiet(self.tool, args)
                    self.assertEqual(1, code)
                    self.assertIn('tools/assemble.py build', err)
                    self.assertFalse((target / 'README.md').exists())

    def test_help_only_renders_fixture_help(self):
        for name in ('agent', 'shell-agent'):
            fixture = ROOT / 'tests/fixtures' / name
            profile = self.ap.load(fixture / 'profile.json')
            rendered = self.tool.render_help(self.help_templates, profile,
                                             agent_help=(fixture / 'help.txt').read_text(encoding='ascii'))
            for rel, text in rendered.items():
                self.assertEqual(text, (fixture / rel).read_text(encoding='ascii'), rel)
            self.assertEqual(sorted(rendered), sorted(f'help/{p.name}' for p in (fixture / 'help').iterdir()))
        with tempfile.TemporaryDirectory(prefix='render-help-only-') as tmp:
            copy = self.target_copy(tmp, ROOT / 'tests/fixtures/agent/profile.json',
                                    with_templates=False)
            code, _, err = run_quiet(self.tool, ['--help-only', '--target', str(copy),
                                                '--templates', str(ROOT)])
            self.assertEqual(0, code, err)
            self.assertTrue((copy / 'help/main.txt').is_file())
            self.assertFalse((copy / 'README.md').exists())

    def test_setup_guide_profile_facts_and_not_applicable(self):
        for fixture_name in ('shell-agent', 'agent'):
            profile = self.ap.load(ROOT / 'tests/fixtures' / fixture_name / 'profile.json')
            guide = self.tool.render_all(self.templates, profile, setup_guide=True)['docs/setup.md']
            self.assertIsNone(self.tool.PLACEHOLDER_RE.search(guide))
            self.assertIn('`offline`', guide)
            self.assertIn(f'`~/{profile.config_home}`', guide)
            self.assertNotIn('~/..', guide)
            if fixture_name == 'shell-agent':
                self.assertIn('not applicable', guide)
                self.assertIn('Approval bypass is not applicable', guide)
                self.assertNotIn('`provider`', guide)
            else:
                self.assertIn('`provider`', guide)
                self.assertIn(profile.approval_bypass_env, guide)
                for method in profile.auth:
                    self.assertIn(f'`{method}`', guide)

    def test_reference_guide_keeps_its_sections(self):
        profile = self.product_profile('hull-core')
        notes = (ROOT / 'products/hull-core/agent/setup-notes.md').read_text(encoding='utf-8')
        rendered = self.tool.render_all(
            self.templates, profile, notes='', setup_guide=True, setup_notes=notes)['docs/setup.md']
        self.assertIn('Basic setup selects `mirror` for this profile', rendered)
        self.assertIn('proposes `offline` because this profile declares no authentication methods', rendered)
        self.assertIn('Authentication methods are not applicable', rendered)
        self.assertIn('Approval bypass is not applicable', rendered)
        self.assertIn('It checks the `bash` shell;', rendered)
        self.assertIn('Login assistance is not applicable', rendered)
        self.assertIn(f'`~/{profile.config_home}`', rendered)
        self.assertNotIn('~/..', rendered)
        self.assertNotIn('hull-amber.ps1', rendered)
        self.assertNotIn('ANTHROPIC_API_KEY', rendered)

    def test_agent_setup_notes_render_in_each_product_guide(self):
        for name in self.products:
            product = ROOT / 'products' / name
            profile = self.product_profile(name)
            notes = (product / 'agent/readme-notes.md').read_text(encoding='utf-8')
            setup_notes = (product / 'agent/setup-notes.md').read_text(encoding='utf-8')
            rendered = self.tool.render_all(
                self.templates, profile, notes=notes, setup_guide=True, setup_notes=setup_notes)
            guide = rendered['docs/setup.md']
            self.assertIsNone(self.tool.PLACEHOLDER_RE.search(guide))
            for paragraph in [part.strip() for part in setup_notes.split('<!-- setup-notes:')][1:]:
                body = paragraph.split('-->', 1)[1].strip()
                if body:
                    self.assertIn(body.splitlines()[0], guide, name)

    def test_setup_notes_slot_refusals(self):
        profile = self.product_profile('hull-core')
        cases = (
            ('text\n<!-- setup-notes: intro -->\n', 'text before the first setup-notes slot'),
            ('<!-- setup-notes: intro -->\nText\n<!-- setup-notes: unknown -->\n', "unknown setup-notes slot 'unknown'"),
            ('<!-- setup-notes: intro -->\nA\n<!-- setup-notes: intro -->\nB\n',
             "repeated setup-notes slot 'intro'"),
            ('<!-- setup-notes: preparation -->\r\nText\r\n', 'carriage return'),
        )
        for notes, message in cases:
            with self.subTest(message=message):
                with self.assertRaises(self.tool.RenderError) as raised:
                    self.tool.render_all(self.templates, profile, setup_guide=True, setup_notes=notes)
                self.assertIn('agent/setup-notes.md', str(raised.exception))
                self.assertIn(message, str(raised.exception))
        with tempfile.TemporaryDirectory(prefix='render-setup-notes-') as tmp:
            copy = self.target_copy(tmp, ROOT / 'products/hull-core/agent/profile.json')
            (copy / 'agent/setup-notes.md').write_text('text\n<!-- setup-notes: intro -->\n', encoding='utf-8')
            code, _, err = run_quiet(self.tool, ['--target', str(copy), '--templates', str(ROOT)])
            self.assertEqual(1, code)
            self.assertIn('agent/setup-notes.md', err)
            self.assertIn('text before the first setup-notes slot', err)
            self.assertFalse((copy / 'docs/setup.md').exists())
            self.assertFalse((copy / 'README.md').exists())

    def test_rendered_links_in_assembled_products_resolve(self):
        spec = importlib.util.spec_from_file_location('render_test_assemble', ROOT / 'tools/assemble.py')
        assembler = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(assembler)
        for name in self.products:
            tree = assembler.product_tree(name, ROOT)
            for rel in ('README.md', 'docs/linux.md', 'docs/macos.md', 'docs/windows.md',
                        'docs/toolchains.md', 'docs/mirrors.md', 'docs/security.md', 'docs/setup.md'):
                text = tree[rel][1].decode('utf-8')
                for match in LINK_RE.finditer(text):
                    target = match.group(1)
                    if target.startswith(('http://', 'https://', 'mailto:', '#')):
                        continue
                    path_part = target.split('#', 1)[0]
                    if not path_part:
                        continue
                    resolved = (Path(rel).parent / path_part)
                    normalized = Path(*[part for part in resolved.parts if part not in ('..',)]).as_posix()
                    if path_part.startswith('../'):
                        continue
                    if normalized.startswith(('docs/validation/', 'docs/validation.md', 'docs/propagation.md',
                                              'docs/launcher-contract.md', 'docs/launcher-test-map.md',
                                              'docs/release-cycles.md', 'docs/rovo-dev-spike.md')):
                        continue
                    self.assertTrue(normalized in tree, f'{name}/{rel}: broken link {target}')
                    self.assertFalse(path_part.startswith('/'), f'{name}/{rel}: {target}')


if __name__ == '__main__':
    unittest.main()
