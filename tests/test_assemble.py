"""Reference-only tests for tools/assemble.py and the synthetic product fixtures."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import test_setting  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'tools/assemble.py'
FIXTURES = ROOT / 'tests/fixtures/products'
SOURCE_DIRECTORIES = ('launcher', 'network', 'setup', 'docs', 'products', 'entry')
EXPECTED_FILTER = (
    '# Admit only explicit runtime build inputs.\n'
    '**\n'
    '!Containerfile\n'
    '!.containerignore\n'
    '!network\n'
    'network/**\n'
    '!network/relay.py\n'
    '!network/mux.py\n'
    '!network/revisions.py\n'
    '# Remote Podman clients ship --secret files inside the build context under this\n'
    '# name; the secret is mounted only for its RUN step and never copied into a layer.\n'
    '!podman-build-secret*\n'
)


def copy_file(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def make_checkout(base, *, fixtures=True, root_product=False):
    """Create a synthetic checkout from the root components and fixture products."""
    checkout = Path(base)
    for name in ('launcher', 'network', 'setup'):
        shutil.copytree(ROOT / name, checkout / name,
                        ignore=shutil.ignore_patterns('__pycache__', 'bin'))
    checkout.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / 'docs/templates', checkout / 'docs/templates',
                    ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT / 'entry', checkout / 'entry',
                    ignore=shutil.ignore_patterns('__pycache__'))
    for rel in ('LICENSE', 'VERSION', 'CHANGELOG.md', 'README.md',
                'docs/network-contract.md', 'tools/render_docs.py', 'tools/assemble.py'):
        source = ROOT / rel
        if source.is_file():
            copy_file(source, checkout / rel)
    if (ROOT / 'docs').is_dir():
        for source in sorted((ROOT / 'docs').glob('*.md')):
            if source.is_file():
                copy_file(source, checkout / 'docs' / source.name)
    base_file = ROOT / 'Containerfile.base'
    if base_file.is_file():
        copy_file(base_file, checkout / 'Containerfile.base')
    else:
        (checkout / 'Containerfile.base').write_text(
            'FROM example-base\nENV SAMPLE=1\nRUN mkdir -p /workspace /home\n', encoding='utf-8')
    if root_product and (ROOT / 'products/hull-core').is_dir():
        shutil.copytree(ROOT / 'products/hull-core', checkout / 'products/hull-core',
                        ignore=shutil.ignore_patterns('__pycache__'))
    if fixtures:
        for product in sorted(FIXTURES.iterdir()):
            if product.is_dir():
                shutil.copytree(product, checkout / 'products' / product.name,
                                ignore=shutil.ignore_patterns('__pycache__'))
    return checkout


def run_cli(checkout, *args):
    return subprocess.run([sys.executable, '-I', str(checkout / 'tools/assemble.py'), *args],
                          cwd=checkout, capture_output=True, text=True, check=False)


def read_tree(root):
    root = Path(root)
    return {path.relative_to(root).as_posix(): (stat.S_IMODE(path.stat().st_mode), path.read_bytes())
            for path in sorted(root.rglob('*')) if path.is_file()}


class AssembleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template_tmp = tempfile.TemporaryDirectory(prefix='assemble-template-', dir=test_setting('TEST_TMPDIR'))
        cls.template = make_checkout(Path(cls.template_tmp.name) / 'checkout')

    @classmethod
    def tearDownClass(cls):
        cls.template_tmp.cleanup()

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='assemble-', dir=test_setting('TEST_TMPDIR')))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.checkout = self.tmp / 'checkout'
        shutil.copytree(self.template, self.checkout)

    def fresh_case(self, name='case'):
        case = self.tmp / name
        checkout = case / 'checkout'
        shutil.copytree(self.template, checkout)
        return case, checkout

    def build(self, product, checkout=None, name='dist'):
        checkout = checkout or self.checkout
        output = self.tmp / name
        result = run_cli(checkout, 'build', product, '--output', str(output))
        return result, output

    def assert_failed_build(self, checkout, product, needles, case_name='bad'):
        output = self.tmp / (case_name + '-out')
        result = run_cli(checkout, 'build', product, '--output', str(output))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        for needle in needles:
            self.assertIn(needle, result.stderr)
        self.assertFalse(output.exists())
        return result

    def test_list_prints_sorted_products(self):
        result = run_cli(self.checkout, 'list')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ['fixture-agent', 'fixture-shell'])

    def test_layout_refusals(self):
        case, checkout = self.fresh_case('layout-unlisted')
        (checkout / 'products/fixture-shell/extra.txt').write_text('extra\n', encoding='utf-8')
        self.assert_failed_build(checkout, 'fixture-shell', ['fixture-shell', 'extra.txt'], 'layout-unlisted')

        case, checkout = self.fresh_case('layout-symlink')
        (checkout / 'products/fixture-shell/agent/link').symlink_to('profile.json')
        self.assert_failed_build(checkout, 'fixture-shell', ['fixture-shell', 'link'], 'layout-symlink')

        case, checkout = self.fresh_case('layout-required')
        (checkout / 'products/fixture-shell/Containerfile.agent').unlink()
        self.assert_failed_build(checkout, 'fixture-shell',
                                 ['fixture-shell', 'Containerfile.agent'], 'layout-required')

        case, checkout = self.fresh_case('layout-install')
        (checkout / 'products/fixture-agent/container-entrypoint.sh').unlink()
        self.assert_failed_build(checkout, 'fixture-agent',
                                 ['fixture-agent', 'container-entrypoint.sh'], 'layout-install')

        case, checkout = self.fresh_case('layout-name')
        (checkout / 'products/fixture-shell').rename(checkout / 'products/wrong-name')
        self.assert_failed_build(checkout, 'wrong-name',
                                 ['wrong-name', 'agent/profile.json', 'fixture-shell'], 'layout-name')

        case, checkout = self.fresh_case('layout-guide')
        (checkout / 'products/fixture-agent/docs/setup.md').write_text('# reserved\n', encoding='utf-8')
        self.assert_failed_build(checkout, 'fixture-agent',
                                 ['fixture-agent', 'docs/setup.md'], 'layout-guide')

        case, checkout = self.fresh_case('layout-unlinked')
        (checkout / 'products/fixture-shell/docs').mkdir()
        (checkout / 'products/fixture-shell/docs/guide.md').write_text('# Guide\n', encoding='utf-8')
        self.assert_failed_build(checkout, 'fixture-shell',
                                 ['fixture-shell', 'docs/guide.md', 'README.md'], 'layout-unlinked')

        case, checkout = self.fresh_case('layout-cr')
        fragment = checkout / 'products/fixture-agent/Containerfile.agent'
        fragment.write_bytes(fragment.read_bytes().replace(b'\n', b'\r\n', 1))
        self.assert_failed_build(checkout, 'fixture-agent',
                                 ['fixture-agent', 'Containerfile.agent', 'carriage return'], 'layout-cr')

        for index, rel in enumerate(('launcher/core.sh', 'fixture-shell.ps1',
                                     'launcher/windows/core.ps1', 'help/main.txt')):
            with self.subTest(collision=rel):
                name = f'layout-collision-{index}'
                case, checkout = self.fresh_case(name)
                profile_path = checkout / 'products/fixture-shell/agent/profile.json'
                profile = json.loads(profile_path.read_text(encoding='utf-8'))
                profile['install']['files'] = [rel]
                profile_path.write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')
                target = checkout / 'products/fixture-shell' / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text('collision\n', encoding='utf-8')
                self.assert_failed_build(checkout, 'fixture-shell', ['fixture-shell', rel], name)

    def test_unsafe_destinations_are_refused_before_writing(self):
        result = run_cli(self.checkout, 'build', 'fixture-shell', '--output', str(self.checkout))
        self.assertEqual(result.returncode, 1)
        self.assertIn('unsafe destination', result.stderr)
        parent = self.tmp / 'parent'
        parent.mkdir()
        nested = parent / 'repo'
        shutil.copytree(self.template, nested)
        result = run_cli(nested, 'build', 'fixture-shell', '--output', str(parent))
        self.assertEqual(result.returncode, 1)
        self.assertIn('unsafe destination', result.stderr)
        self.assertEqual(sorted(path.name for path in parent.iterdir()), ['repo'])
        for base in SOURCE_DIRECTORIES:
            destination = self.checkout / base / 'out'
            result = run_cli(self.checkout, 'build', 'fixture-shell', '--output', str(destination))
            self.assertEqual(result.returncode, 1, base)
            self.assertIn('unsafe destination', result.stderr)
            self.assertFalse(destination.exists())
        nonempty = self.tmp / 'nonempty'
        nonempty.mkdir()
        (nonempty / 'keep.txt').write_text('keep\n', encoding='utf-8')
        result = run_cli(self.checkout, 'build', 'fixture-shell', '--output', str(nonempty))
        self.assertEqual(result.returncode, 1)
        self.assertIn('not empty', result.stderr)
        self.assertEqual([path.name for path in nonempty.iterdir()], ['keep.txt'])
        file_dest = self.tmp / 'afile'
        file_dest.write_text('x\n', encoding='utf-8')
        result = run_cli(self.checkout, 'build', 'fixture-shell', '--output', str(file_dest))
        self.assertEqual(result.returncode, 1)
        self.assertIn('unsafe destination', result.stderr)
        self.assertEqual(file_dest.read_text(encoding='utf-8'), 'x\n')

    def test_build_all_with_invalid_product_writes_nothing(self):
        checkout = self.checkout
        fragment = checkout / 'products/fixture-shell/Containerfile.agent'
        fragment.write_text('FROM example\n', encoding='utf-8')
        output = self.tmp / 'dist-all'
        result = run_cli(checkout, 'build', 'all', '--output', str(output))
        self.assertEqual(result.returncode, 1)
        self.assertIn('fixture-shell', result.stderr)
        self.assertFalse(output.exists())

    def test_build_is_deterministic_and_runs_offline(self):
        first_result, first_out = self.build('fixture-agent', name='dist1')
        self.assertEqual(first_result.returncode, 0, first_result.stderr)
        second_result, second_out = self.build('fixture-agent', name='dist2')
        self.assertEqual(second_result.returncode, 0, second_result.stderr)
        tree1 = first_out / 'fixture-agent'
        tree2 = second_out / 'fixture-agent'
        self.assertEqual(read_tree(tree1), read_tree(tree2))
        files = read_tree(tree1)
        for absent in ('agent/hooks.sh', 'agent/readme-notes.md', 'agent/setup-notes.md',
                       'Containerfile.agent'):
            self.assertNotIn(absent, files)
        self.assertIn('docs/product-guide.md', files)
        self.assertIn('container-entrypoint.sh', files)
        self.assertEqual(files['fixture-agent.sh'][0], 0o755)
        self.assertEqual(files['fixture-agent.ps1'][0], 0o644)
        self.assertEqual(files['container-entrypoint.sh'][0], 0o755)
        self.assertEqual(files['agent/launcher.sh'][0], 0o644)
        self.assertEqual(files['VERSION'][0], 0o644)
        self.assertIn(b'Fixture agent setup facts', files['docs/setup.md'][1])
        self.assertIn(b'docs/product-guide.md', files['README.md'][1])

        manifest = subprocess.run([sys.executable, '-I', '-B', 'setup/common.py', '--manifest'],
                                  cwd=tree1, capture_output=True, check=False)
        self.assertEqual(manifest.returncode, 0, manifest.stderr)
        listed = [item.decode('utf-8') for item in manifest.stdout.split(b'\0') if item]
        self.assertTrue(listed)
        self.assertEqual([rel for rel in listed if not (tree1 / rel).is_file()], [])
        home = self.tmp / 'home'
        home.mkdir()
        env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'HOME': str(home), 'LC_ALL': 'C'}
        version = subprocess.run(['bash', './fixture-agent.sh', '--hull-version'], cwd=tree1,
                                 env=env, capture_output=True, check=False)
        self.assertEqual(version.returncode, 0, version.stderr)
        self.assertEqual(version.stdout.decode(),
                         f"fixture-agent {files['VERSION'][1].decode().strip()}\n")
        help_run = subprocess.run(['bash', './fixture-agent.sh', '--hull-help'], cwd=tree1,
                                  env=env, capture_output=True, check=False)
        self.assertEqual(help_run.returncode, 0, help_run.stderr)
        self.assertEqual(help_run.stdout, files['help/main.txt'][1])

    def test_product_guide_links_are_rewritten_during_assembly(self):
        guide = self.checkout / 'products/fixture-agent/docs/product-guide.md'
        guide.write_text(guide.read_text(encoding='utf-8') + (
            '\n[Rendered](../../../docs/templates/setup.md.tmpl#fixture-setup)\n'
            '[Shared](../../../docs/network-contract.md#network-contract)\n'
            '[Sibling](other.md#sibling)\n'), encoding='utf-8')
        result, output = self.build('fixture-agent', name='guide-links')
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (output / 'fixture-agent/docs/product-guide.md').read_text(encoding='utf-8')
        self.assertIn('[Rendered](setup.md#fixture-setup)', text)
        self.assertIn('[Shared](network-contract.md#network-contract)', text)
        self.assertIn('[Sibling](other.md#sibling)', text)

    def test_composed_containerfile_and_fragment_rules(self):
        result, output = self.build('fixture-agent', name='composed')
        self.assertEqual(result.returncode, 0, result.stderr)
        tree = output / 'fixture-agent'
        base = (self.checkout / 'Containerfile.base').read_bytes().decode('utf-8')
        fragment = (self.checkout / 'products/fixture-agent/Containerfile.agent').read_bytes().decode('utf-8')
        expected = (
            '# Generated from Containerfile.base and products/fixture-agent/Containerfile.agent.\n'
            '# Edit those inputs and assemble the product again; do not edit this file.\n'
            + base + ('' if base.endswith('\n') else '\n') + '\n' + fragment)
        self.assertEqual((tree / 'Containerfile').read_text(encoding='utf-8'), expected)
        text = (tree / 'Containerfile').read_text(encoding='utf-8')
        base_start = text.index(base)
        self.assertLess(base_start, text.index('ENV FIXTURE_AGENT_FIXED=1'))
        self.assertLess(base_start, text.index('COPY container-entrypoint.sh'))
        for label, body, needle in (
            ('from', '# comment\nFROM example\n', 'FROM'),
            ('syntax', '# syntax=docker/dockerfile:1\n', 'parser directive'),
            ('escape', '# escape=`\n', 'parser directive'),
            ('check', '# check=error=true\n', 'parser directive'),
        ):
            case, checkout = self.fresh_case('fragment-' + label)
            path = checkout / 'products/fixture-agent/Containerfile.agent'
            path.write_text(body, encoding='utf-8')
            result = run_cli(checkout, 'build', 'fixture-agent', '--output', str(case / 'out'))
            self.assertEqual(result.returncode, 1, label)
            self.assertIn('fixture-agent', result.stderr)
            self.assertIn('Containerfile.agent', result.stderr)
            self.assertIn(needle, result.stderr)
            self.assertFalse((case / 'out').exists())

    def test_containerignore_generation(self):
        shell_result, shell_out = self.build('fixture-shell', name='ignore-shell')
        self.assertEqual(shell_result.returncode, 0, shell_result.stderr)
        self.assertEqual((shell_out / 'fixture-shell/.containerignore').read_text(encoding='utf-8'),
                         EXPECTED_FILTER)
        agent_result, agent_out = self.build('fixture-agent', name='ignore-agent')
        self.assertEqual(agent_result.returncode, 0, agent_result.stderr)
        self.assertEqual((agent_out / 'fixture-agent/.containerignore').read_text(encoding='utf-8'),
                         EXPECTED_FILTER + '!container-entrypoint.sh\n')

    def test_generated_launcher_matches_profile_and_alignment(self):
        from test_alignment import agent_part_mismatches
        for product, output_name in (('fixture-agent', 'launch-agent'), ('fixture-shell', 'launch-shell')):
            with self.subTest(product=product):
                result, output = self.build(product, name=output_name)
                self.assertEqual(result.returncode, 0, result.stderr)
                tree = output / product
                text = (tree / 'agent/launcher.sh').read_text(encoding='utf-8')
                lines = text.splitlines()
                self.assertEqual(lines[0], '# shellcheck shell=bash disable=SC2034,SC2154')
                notice = '\n'.join(lines[1:3])
                for needle in ('agent/profile.json', 'agent/policies/default.json',
                               'agent/hooks.sh', 'assemble the product again'):
                    self.assertIn(needle, notice)
                self.assertEqual(text.count('# shellcheck shell=bash disable=SC2034,SC2154'), 1)
                self.assertEqual(agent_part_mismatches(tree), [])
                self.assertEqual(subprocess.run(['bash', '-n', str(tree / 'agent/launcher.sh')],
                                                capture_output=True).returncode, 0)
        agent_tree = self.tmp / 'launch-agent/fixture-agent'
        agent_text = (agent_tree / 'agent/launcher.sh').read_text(encoding='utf-8')
        self.assertIn('agent_build_args() {', agent_text)
        self.assertIn('fixture_hook_marker=1', agent_text)
        self.assertIn("AGENT_DISPLAY_NAME=Fixture", agent_text)
        self.assertIn('AGENT_SESSION_ENV=(FIXTURE_ALWAYS=1)', agent_text)
        self.assertIn('AGENT_INSTALL_FILES=(container-entrypoint.sh)', agent_text)
        self.assertIn('AGENT_POLICY_HOSTS=(\n', agent_text)
        self.assertIn("    'fixture-account=api.provider.test login.provider.test'\n", agent_text)
        self.assertIn('AGENT_CREDENTIALS=(\n', agent_text)
        result = subprocess.run(['bash', '--noprofile', '--norc', '-c', 'source "$1"', '_',
                                 str(agent_tree / 'agent/launcher.sh')],
                                capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout + result.stderr, b'')

    def test_hook_file_refusals(self):
        hooks = self.checkout / 'products/fixture-agent/agent/hooks.sh'
        original = hooks.read_bytes()
        cases = (
            ('directive', b'# no directive\n', ['directive']),
            ('agent-variable', original + b'AGENT_BAD=1\n', ['AGENT_BAD']),
            ('upper-variable', original + b'BAD_UPPER=1\n', ['BAD_UPPER']),
            ('path', original + b'PATH=/nonexistent\n', ['PATH']),
            ('ifs', original + b'IFS=:\n', ['IFS']),
            ('export', original + b'export LC_ALL=POSIX\n', ['LC_ALL']),
            ('optind', original + b'OPTIND=5\n', ['OPTIND']),
            ('declare-export', original + b'declare -x UPPERX=1\n', ['UPPERX']),
            ('declare-unset-upper', original + b'declare -x UNSET_UPPER\n', ['UNSET_UPPER']),
            ('unset-path', original + b'unset PATH\n', ['PATH']),
            ('prints', original + b"printf 'noise\\n'\n", ['prints output']),
            ('agent-help', original + b'agent_help() { :; }\n', ['agent_help']),
            ('unknown-hook', original + b'agent_unknown() { :; }\n', ['agent_unknown']),
        )
        for label, body, needles in cases:
            with self.subTest(label=label):
                hooks.write_bytes(body)
                output = self.tmp / ('hooks-' + label)
                result = run_cli(self.checkout, 'build', 'fixture-agent', '--output', str(output))
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn('fixture-agent', result.stderr)
                self.assertIn('agent/hooks.sh', result.stderr)
                for needle in needles:
                    self.assertIn(needle, result.stderr)
                self.assertFalse(output.exists())
        hooks.write_bytes(original)

    def test_assembled_products_stay_isolated(self):
        checkout = make_checkout(self.tmp / 'isolated-checkout', root_product=False)
        output1 = self.tmp / 'isolated-dist1'
        result = run_cli(checkout, 'build', 'all', '--output', str(output1))
        self.assertEqual(result.returncode, 0, result.stderr)
        agent_tree = output1 / 'fixture-agent'
        shell_tree = output1 / 'fixture-shell'
        agent_files = read_tree(agent_tree)
        shell_files = read_tree(shell_tree)
        self.assertIn('docs/product-guide.md', agent_files)
        self.assertIn('container-entrypoint.sh', agent_files)
        self.assertNotIn('docs/product-guide.md', shell_files)
        self.assertNotIn('container-entrypoint.sh', shell_files)
        for rel, (_, data) in shell_files.items():
            for identifier in (b'fixture-agent', b'fixture_agent'):
                self.assertNotIn(identifier, data.lower(), rel)
        for rel, (_, data) in agent_files.items():
            for identifier in (b'fixture-shell', b'fixture_shell'):
                self.assertNotIn(identifier, data.lower(), rel)
        # Change one definition; the other product's tree stays byte-identical.
        profile_path = checkout / 'products/fixture-agent/agent/profile.json'
        profile = json.loads(profile_path.read_text(encoding='utf-8'))
        profile['display_name'] = 'Fixture Agent Edited'
        profile_path.write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')
        notes = checkout / 'products/fixture-agent/agent/readme-notes.md'
        notes.write_text(notes.read_text(encoding='utf-8') + '\nChanged note.\n', encoding='utf-8')
        setup_notes = checkout / 'products/fixture-agent/agent/setup-notes.md'
        setup_notes.write_text(setup_notes.read_text(encoding='utf-8') + '\nChanged setup note.\n',
                               encoding='utf-8')
        hooks = checkout / 'products/fixture-agent/agent/hooks.sh'
        hooks.write_text(hooks.read_text(encoding='utf-8') + '# Changed hook comment.\n', encoding='utf-8')
        fragment = checkout / 'products/fixture-agent/Containerfile.agent'
        fragment.write_text(fragment.read_text(encoding='utf-8') + '# Changed fragment.\n', encoding='utf-8')
        entrypoint = checkout / 'products/fixture-agent/container-entrypoint.sh'
        entrypoint.write_text('#!/bin/sh\nexec "$@" # changed\n', encoding='utf-8')
        entrypoint.chmod(0o755)
        output2 = self.tmp / 'isolated-dist2'
        result = run_cli(checkout, 'build', 'all', '--output', str(output2))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(read_tree(output2 / 'fixture-shell'), shell_files)
        agent_after = read_tree(output2 / 'fixture-agent')
        self.assertNotEqual(agent_after, agent_files)
        self.assertIn(b'Changed setup note.', agent_after['docs/setup.md'][1])
        # Change the other product's profile; the first product's tree stays byte-identical.
        profile_path = checkout / 'products/fixture-shell/agent/profile.json'
        profile = json.loads(profile_path.read_text(encoding='utf-8'))
        profile['display_name'] = 'Fixture Shell Edited'
        profile_path.write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')
        output3 = self.tmp / 'isolated-dist3'
        result = run_cli(checkout, 'build', 'all', '--output', str(output3))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(read_tree(output3 / 'fixture-agent'), agent_after)
        self.assertNotEqual(read_tree(output3 / 'fixture-shell'), shell_files)


class ProductGuideLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('assemble_product_guide_links', TOOL)
        cls.assemble = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.assemble)

    def rewrite(self, text):
        return self.assemble._rewrite_product_guide_links(text)

    def test_rewrites_rendered_and_shared_documents_with_suffixes(self):
        source = (
            '[Setup](../../../docs/templates/setup.md.tmpl#windows-with-podman-machine)\n'
            '[Windows](<../../../docs/templates/windows.md.tmpl?raw=1#guest> "guide")\n'
            '[Validation](../../../docs/validation/README.md#policy)\n'
            '[Network](../../../docs/network-contract.md)\n')
        self.assertEqual(self.rewrite(source), (
            '[Setup](setup.md#windows-with-podman-machine)\n'
            '[Windows](<windows.md?raw=1#guest> "guide")\n'
            '[Validation](validation/README.md#policy)\n'
            '[Network](network-contract.md)\n'))

    def test_leaves_fenced_blocks_and_inline_code_unchanged(self):
        source = (
            '`[Inline](../../../docs/templates/setup.md.tmpl)`\n'
            '```markdown\n'
            '[Fenced](../../../docs/network-contract.md)\n'
            '```\n'
            '[Real](../../../docs/templates/security.md.tmpl#included-tools)\n')
        self.assertEqual(self.rewrite(source), source.replace(
            '[Real](../../../docs/templates/security.md.tmpl#included-tools)',
            '[Real](security.md#included-tools)'))

    def test_leaves_sibling_external_and_unrendered_template_links_unchanged(self):
        source = (
            '[Sibling](providers.md#accounts)\n'
            '[External](https://example.com/../../../docs/network-contract.md)\n'
            '[Template](../../../docs/templates/README.md.tmpl)\n'
            '[Parent](../network-contract.md)\n')
        self.assertEqual(self.rewrite(source), source)


class HookSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('assemble_hook_snapshot', TOOL)
        cls.assemble = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.assemble)

    MARKER = '\0--VARS--\0'

    def snapshot(self, entries, functions=('agent_validate', 'snapshot')):
        parts = [''.join(f'declare -f {name}\n' for name in functions), self.MARKER]
        for name, decl in entries:
            parts.extend((name, '\0', decl, '\0'))
        return ''.join(parts)

    def test_multiline_and_valueless_declarations(self):
        ifs = 'declare -- IFS=" \t\n"\n'
        braces = "declare -- COMP_WORDBREAKS=\" \t\n\\\"'><=;|&(:\"\n"
        foo = 'declare -x FOO\n'
        functions, variables = self.assemble._hook_snapshot(
            self.snapshot((('IFS', ifs), ('COMP_WORDBREAKS', braces), ('FOO', foo))),
            'fixture-agent')
        self.assertEqual(functions, {'agent_validate', 'snapshot'})
        self.assertEqual(variables['IFS'], ifs[:-1])
        self.assertIn('\n', variables['IFS'])
        self.assertEqual(variables['COMP_WORDBREAKS'], braces[:-1])
        self.assertIn('\n', variables['COMP_WORDBREAKS'])
        self.assertEqual(variables['FOO'], 'declare -x FOO')

    def test_reads_raw_bytes_from_path(self):
        text = self.snapshot((('IFS', 'declare -- IFS=" \n"\n'),))
        with tempfile.TemporaryDirectory(prefix='hook-snapshot-', dir=test_setting('TEST_TMPDIR')) as temp:
            path = Path(temp) / 'snapshot'
            path.write_bytes(text.encode('utf-8'))
            functions, variables = self.assemble._hook_snapshot(path, 'fixture-agent')
        self.assertEqual(functions, {'agent_validate', 'snapshot'})
        self.assertEqual(variables['IFS'], 'declare -- IFS=" \n"')

    def test_valueless_export_fallback_when_declare_p_fails(self):
        bash = shutil.which('bash') or '/bin/bash'
        script = '''declare() {
    if [ "$1" = "-p" ] && [ "$2" = "UNSET_UPPER" ]; then return 1; fi
    builtin declare "$@"
}
''' + self.assemble.HOOK_CHECK_SCRIPT
        with tempfile.TemporaryDirectory(prefix='hook-fallback-', dir=test_setting('TEST_TMPDIR')) as temp:
            base = Path(temp)
            hook = base / 'hooks.sh'
            hook.write_text('export UNSET_UPPER\n', encoding='utf-8')
            args = [bash, '--noprofile', '--norc', '-c', script, '_',
                    str(base / 'before'), str(base / 'after'), str(hook.resolve()),
                    str(base / 'out'), str(base / 'err')]
            result = subprocess.run(['env', '-i', *args], capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            before = self.assemble._hook_snapshot(base / 'before', 'fixture-agent')
            after = self.assemble._hook_snapshot(base / 'after', 'fixture-agent')
        self.assertNotIn('UNSET_UPPER', before[1])
        self.assertEqual(after[1].get('UNSET_UPPER'), 'declare -x UNSET_UPPER')

    def test_malformed_snapshots_are_refused(self):
        cases = {
            'missing marker': 'declare -f snapshot\n',
            'multiple markers': self.snapshot((('IFS', 'declare -- IFS=x\n'),)).replace(
                self.MARKER, self.MARKER + self.MARKER),
            'bad function line': 'not a function\n' + self.MARKER,
            'bad variable name': self.snapshot((('1BAD', 'declare -x BAD\n'),)),
            'bad declaration': self.snapshot((('FOO', 'value\n'),)),
            'odd trailing token': self.MARKER + 'FOO\0declare -x FOO\n\0BAR\0',
            'missing terminal NUL': self.MARKER + 'FOO\0declare -x FOO\n',
        }
        for label, text in cases.items():
            with self.subTest(label=label):
                with self.assertRaisesRegex(self.assemble.AssembleError,
                                            'cannot parse the Bash hook check output'):
                    self.assemble._hook_snapshot(text, 'fixture-agent')


class RootConsistencyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='assemble-root-', dir=test_setting('TEST_TMPDIR')))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.checkout = make_checkout(self.tmp / 'checkout', fixtures=False, root_product=True)

    def test_consistent_checkout_passes_check(self):
        result = run_cli(self.checkout, 'check')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, '')

    def test_root_product_paths_are_refused(self):
        (self.checkout / 'hull-core.sh').write_text('#!/bin/sh\n', encoding='utf-8')
        (self.checkout / 'agent').mkdir()
        (self.checkout / 'agent/profile.json').write_text('{}\n', encoding='utf-8')
        (self.checkout / 'docs/setup.md').write_text('# setup\n', encoding='utf-8')
        result = run_cli(self.checkout, 'check')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        for rel in ('hull-core.sh', 'agent', 'docs/setup.md'):
            self.assertIn(rel, result.stderr)
        for rel in ('hull-core.sh', 'agent', 'docs/setup.md'):
            target = self.checkout / rel
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()
        self.assertEqual(run_cli(self.checkout, 'check').returncode, 0)

    def test_sync_root_is_an_unknown_command(self):
        result = run_cli(self.checkout, 'sync-root')
        self.assertEqual(result.returncode, 2)
        self.assertIn('sync-root', result.stderr)
        self.assertIn('invalid choice', result.stderr)


if __name__ == '__main__':
    unittest.main()
