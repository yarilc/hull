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

    def test_setup_auth_method_prompt_matches_profile(self):
        base = self.ap.load(ROOT / 'tests/fixtures/agent/profile.json').value
        cases = (
            (False, 2, 'selects the default authentication method `account` automatically'),
            (True, 2, 'Basic setup prompts for one of the declared authentication methods'),
            (False, 1, 'selects the only declared authentication method `account` automatically'),
            (True, 1, 'selects the only declared authentication method `account` automatically'),
        )
        for prompt, count, expected in cases:
            with self.subTest(prompt=prompt, count=count):
                value = json.loads(json.dumps(base))
                value['prompt_for_provider'] = prompt
                value['auth'] = dict(list(value['auth'].items())[:count])
                profile = self.ap.Profile(value)
                text = self.tool._setup_tokens(profile, {})['SETUP_AUTH_METHODS']
                self.assertIn(expected, text)
                self.assertIn('`--hull-advanced-setup`', text)
                self.assertIn('`account`', text)
                self.assertIn('for an API key.', text)
                if prompt and count > 1:
                    self.assertIn('A fresh install requires an explicit choice.', text)
                    self.assertNotIn('selects the default authentication method', text)
                else:
                    self.assertIn('does not prompt', text)
                    self.assertNotIn('Basic setup prompts', text)
                if count == 2:
                    self.assertIn('`api`', text)

    def test_setup_auth_assistance_never_prompts_for_keys(self):
        profile = self.ap.load(ROOT / 'tests/fixtures/agent/profile.json')
        tokens = self.tool._setup_tokens(profile, {})
        assistance = tokens['SETUP_AUTH_ASSISTANCE']
        self.assertIn('Setup never prompts for or stores API keys', assistance)
        self.assertIn('only prints instructions', assistance)
        self.assertNotIn('unless', assistance)
        self.assertIn('setup prints instructions', tokens['SETUP_WINDOWS_AUTH'])
        self.assertNotIn('asks to set', tokens['SETUP_WINDOWS_AUTH'])
        self.assertIn('selected login exited successfully', tokens['SETUP_READINESS_TABLE'])

    def test_core_help_has_egress_settings_and_direct_modes(self):
        profile = self.product_profile('hull-core')
        main = self.tool.render_help(self.help_templates, profile)['help/main.txt']
        self.assertIn('HULL_CORE_NETWORK_RUNTIME_DIR', main)
        self.assertIn('HULL_CORE_EGRESS_IMAGE', main)
        self.assertNotIn('HULL_CORE_NETWORK_PROFILE', main)
        self.assertNotIn('HULL_CORE_NETWORK_POLICY', main)
        direct = self.tool._direct_launch_section(profile)
        self.assertIn('Direct `offline`, `mirror`, or `audited` launches', direct)
        self.assertNotIn('`provider`', direct)
        agent = self.ap.load(ROOT / 'tests/fixtures/agent/profile.json')
        self.assertIn('`provider`', self.tool._direct_launch_section(agent))

    def test_windows_forwarding_covers_profile_fields(self):
        for name, prefix, exact, bypass in (
                ('hull-quartz', 'PI_', 'ANTHROPIC_API_KEY', 'HULL_QUARTZ_YOLO'),
                ('hull-slate', 'OPENCODE_', 'OPENAI_API_KEY', 'HULL_SLATE_YOLO')):
            with self.subTest(product=name):
                profile = self.product_profile(name)
                text = self.tool.render_all(
                    {'windows.md.tmpl': self.templates['windows.md.tmpl']}, profile)['docs/windows.md']
                self.assertIn('exact application variables', text)
                self.assertIn('application variable prefixes', text)
                self.assertIn(f'`{prefix}`', text)
                self.assertIn(f'`{exact}`', text)
                self.assertIn(f'`{bypass}`', text)
                self.assertNotIn('No other Windows environment variable is forwarded', text)
        core = self.product_profile('hull-core')
        text = self.tool.render_all(
            {'windows.md.tmpl': self.templates['windows.md.tmpl']}, core)['docs/windows.md']
        self.assertIn('declares no credential, additional application forwarding, or approval-bypass variables', text)
        fixture = self.ap.load(ROOT / 'tests/fixtures/agent/profile.json')
        self.assertIn('FIXTURE_API_KEY', self.tool._windows_forwarded_env(fixture))

    def test_build_hosts_and_restricted_modes_match_product(self):
        specific = {
            'hull-cobalt': 'storage.googleapis.com',
            'hull-opal': 'acli.atlassian.com',
            'hull-slate': 'github.com',
        }
        for name in self.products:
            with self.subTest(product=name):
                profile = self.product_profile(name)
                tokens = self.tool._tokens(profile, 'setup.md.tmpl')
                hosts = tokens['BUILD_HTTPS_HOSTS']
                for host in self.tool.COMMON_BUILD_HOSTS:
                    self.assertIn(f'`{host}`', hosts)
                self.assertEqual('`provider`' in tokens['RESTRICTED_MODES'], bool(profile.auth))
                for product, host in specific.items():
                    if product == name:
                        self.assertIn(f'`{host}`', hosts)
                    elif not (host == 'github.com' and name == 'hull-jasper'):
                        self.assertNotIn(f'`{host}`', hosts)
                if name == 'hull-jasper':
                    self.assertIn('`github.com`', hosts)
                    self.assertIn('`pypi.org`', hosts)
                    self.assertIn('`files.pythonhosted.org`', hosts)
                else:
                    self.assertNotIn('`pypi.org`', hosts)
                    self.assertNotIn('`files.pythonhosted.org`', hosts)
                if name == 'hull-cobalt':
                    self.assertNotIn('antigravity-cli-auto-updater', hosts)

    def test_setup_storage_upgrade_and_verification_templates(self):
        profile = self.product_profile('hull-core')
        names = ('setup.md.tmpl', 'security.md.tmpl', 'mirrors.md.tmpl', 'toolchains.md.tmpl')
        rendered = self.tool.render_all({name: self.templates[name] for name in names}, profile)
        setup = rendered['docs/setup.md']
        for needle in (
                'shared/local/', 'WRAPPER_WINDOWS_SANDBOX_CONFIG',
                'WRAPPER_WINDOWS_SANDBOX_STATE', 'WRAPPER_WINDOWS_SANDBOX_TRUSTED=1',
                'caller-supplied transport markers', 'Use native guest paths for the release',
                'ACLs, local endpoints, recipe snapshots and optional global skills stay on the',
                'python3 -I tools/product-tests.py --product hull-core --mode setup',
                'python3 -I tools/product-tests.py --product hull-core --mode runtime -k test_systemd_runs_in_nested_containers'):
            self.assertIn(needle, setup)
        for command in ('--hull-local list', '--hull-local remove <id>', '--hull-local add <endpoint>'):
            self.assertIn(command, setup)
        self.assertNotIn('bash tests/run-runtime.sh', setup)
        # The CRLF refusal keeps the renormalization command of setup/setup.py
        # and tests/test_setup.py for source checkouts, beside the product-tree
        # and release-archive guidance and the matching coverage row.
        flat = ' '.join(setup.split())
        self.assertIn('git rm -r -q --cached . && git reset --hard', setup)
        self.assertIn('`git add --renormalize .` does not help', flat)
        self.assertIn('reassemble the product tree from that LF source', flat)
        self.assertIn('an extracted release archive extracted again', flat)
        self.assertIn('CRLF manifest input refused before a release exists, with the LF re-checkout command', setup)
        self.assertNotIn('LF source verification', setup)
        security = rendered['docs/security.md']
        self.assertIn('shared/local/', security)
        self.assertIn('HULL_CORE_TRUST_HOST_CA', security)
        self.assertIn('restricted modes (`offline`, `mirror`, or `audited`)', security)
        mirrors = rendered['docs/mirrors.md']
        self.assertIn('`NO_PROXY` and `no_proxy`', mirrors)
        self.assertIn('shared local endpoint storage', mirrors)
        self.assertIn('--hull-local remove <id>', mirrors)
        toolchains = rendered['docs/toolchains.md']
        self.assertIn('HULL_CORE_TRUST_HOST_CA', toolchains)
        for command in ('--hull-mirror remove <name>', '--hull-acl remove <id>', '--hull-local remove <id>'):
            self.assertIn(command, toolchains)

    def test_platform_templates_use_current_product_tree_workflows(self):
        profile = self.product_profile('hull-core')
        names = ('windows.md.tmpl', 'macos.md.tmpl', 'linux.md.tmpl')
        rendered = self.tool.render_all({name: self.templates[name] for name in names}, profile)
        windows = rendered['docs/windows.md']
        self.assertIn('project ACLs, local endpoints and optional global skills', windows)
        self.assertIn('Running Directly from a Product Tree', windows)
        self.assertNotIn('newer checkout', windows)
        macos = rendered['docs/macos.md']
        self.assertIn('project ACLs, local endpoints and optional global skills', macos)
        self.assertIn('download and verify a newer release archive', macos)
        self.assertIn('`offline`, `mirror` and `audited` qualification', macos)
        linux = rendered['docs/linux.md']
        self.assertIn('Restricted modes (`offline`, `mirror`, or `audited`)', linux)
        self.assertIn('Managed `--hull-help` bypasses preferences and Python; managed detailed help loads', linux)
        self.assertIn('CONTAINER_NAME', linux)
        self.assertIn('no_proxy', linux)
        self.assertIn('Mirror and audited sessions', linux)
        for name in self.products:
            with self.subTest(readme=name):
                product = self.product_profile(name)
                readme = self.tool.render_all(
                    {'README.md.tmpl': self.templates['README.md.tmpl']}, product)['README.md']
                self.assertLessEqual(len(readme.splitlines()), 160)
                self.assertNotIn('clone this repository', readme)
                self.assertIn('project ACLs, local endpoints, optional global skills', readme)
                self.assertIn('never the monorepo root', readme)

    def test_help_documents_engine_image_audited_and_product_trees(self):
        for name in self.products:
            with self.subTest(product=name):
                profile = self.product_profile(name)
                rendered = self.tool.render_help(self.help_templates, profile)
                main = rendered['help/main.txt']
                self.assertIn(profile.env('ENGINE_IMAGE'), main)
                self.assertIn('assembled product tree or extracted release archive', main)
                self.assertNotIn('Direct use from a checkout', main)
                for rel in ('help/acl.txt', 'help/local.txt', 'help/mirror.txt'):
                    self.assertIn('audited', rendered[rel], rel)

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
                    if normalized.startswith(('docs/validation/', 'docs/propagation.md',
                                              'docs/launcher-contract.md', 'docs/launcher-test-map.md',
                                              'docs/release-cycles.md', 'docs/rovo-dev-spike.md')):
                        continue
                    self.assertTrue(normalized in tree, f'{name}/{rel}: broken link {target}')
                    self.assertFalse(path_part.startswith('/'), f'{name}/{rel}: {target}')


if __name__ == '__main__':
    unittest.main()
