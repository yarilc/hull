"""Checks for tools/parity.py, the family workspace block check, on a disposable workspace."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import test_setting  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'tools/parity.py'
KITS = ('al2023-systemd-toolchain', 'bbrelay-toolchain', 'docgen-toolchain', 'go-toolchain',
        'jvm-toolchain', 'node-toolchain', 'openspec-toolchain', 'powershell-toolchain',
        'python-toolchain', 'rocky9-systemd-toolchain', 'rust-toolchain')
BLOCK = ('<!-- family-workspace:start -->\n'
         'The Hull repositories are sibling checkouts.\n'
         '\n'
         '- Shared rule.\n'
         '<!-- family-workspace:end -->')


def agents(title='# Repository Guidelines', before='Own text.'):
    return f'{title}\n\n{before}\n\n## Family workspace\n\n{BLOCK}\n\n## Other rules\n\nMore text.\n'


class ParityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='hull-parity-', dir=test_setting('TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.workspace = Path(self.tmp.name)
        self.checkout = self.workspace / 'hull-core'
        (self.checkout / 'tools').mkdir(parents=True)
        shutil.copy2(TOOL, self.checkout / 'tools/parity.py')
        self.write('hull-core/AGENTS.md', agents(before='Source rules.'))
        self.write('hull-core/CLAUDE.md', '@AGENTS.md\n')
        self.write('AGENTS.md', '# Workspace guidelines\n\nNot versioned.\n\n## Family workspace\n\n' + BLOCK + '\n')
        self.write('CLAUDE.md', '@AGENTS.md\n')
        for kit in KITS:
            self.write(f'{kit}/AGENTS.md', agents(before='Kit rules.'))
            self.write(f'{kit}/CLAUDE.md', '@AGENTS.md\n')

    def write(self, path, text):
        target = self.workspace / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')

    def read(self, path):
        return (self.workspace / path).read_text(encoding='utf-8')

    def edit(self, path, old, new):
        text = self.read(path)
        self.assertEqual(text.count(old), 1, (path, old))
        self.write(path, text.replace(old, new))

    def snapshot(self):
        return {str(path.relative_to(self.workspace)): path.read_bytes()
                for path in sorted(self.workspace.rglob('*')) if path.is_file()}

    def run_tool(self, *args, tool=None):
        path = self.checkout / 'tools/parity.py' if tool is None else Path(tool)
        return subprocess.run([sys.executable, '-I', str(path), '--workspace', str(self.workspace), *args],
                              capture_output=True, text=True, timeout=60)

    def test_aligned_workspace(self):
        result = self.run_tool('check')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('block: aligned', result.stdout.splitlines())
        self.assertIn('claude: aligned', result.stdout.splitlines())
        result = self.run_tool('check', 'block')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.run_tool('check')
        self.assertNotIn('table:', result.stdout)
        self.assertNotIn('section:', result.stdout)

    def test_checkout_named_hull_gives_same_result(self):
        checked_out = self.workspace / 'hull'
        shutil.copytree(self.checkout, checked_out)
        result = self.run_tool('check', tool=checked_out / 'tools/parity.py')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('block: aligned', result.stdout.splitlines())

    def test_kit_block_difference_is_reported_and_synced(self):
        expected = self.read('go-toolchain/AGENTS.md')
        self.edit('go-toolchain/AGENTS.md', '- Shared rule.', '- Shared rule, edited by hand.')
        self.write('AGENTS.md', self.read('AGENTS.md').replace('sibling checkouts.', 'changed root.'))
        result = self.run_tool('check', 'block')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        lines = result.stdout.splitlines()
        self.assertTrue(any('go-toolchain' in line and 'AGENTS.md' in line for line in lines), lines)
        self.assertTrue(any('AGENTS.md' in line and 'workspace' not in line or line.startswith('block: AGENTS.md')
                            for line in lines if line.startswith('block: ')), lines)
        self.assertIn('block: 2 copies differ', lines)
        result = self.run_tool('sync')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('wrote go-toolchain/AGENTS.md (block)', result.stdout.splitlines())
        self.assertIn('wrote AGENTS.md (block)', result.stdout.splitlines())
        self.assertIn('wrote 2 files', result.stdout.splitlines())
        self.assertEqual(self.read('go-toolchain/AGENTS.md'), expected)
        self.assertEqual(self.run_tool('check').returncode, 0)

    def test_claude_difference_is_reported_and_never_written(self):
        self.write('go-toolchain/CLAUDE.md', '@AGENTS.md\nAlso read this.\n')
        self.write('CLAUDE.md', '')
        result = self.run_tool('check', 'block')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('claude: go-toolchain/CLAUDE.md does not hold only @AGENTS.md', result.stdout.splitlines())
        self.assertIn('claude: CLAUDE.md does not hold only @AGENTS.md', result.stdout.splitlines())
        self.assertIn('claude: 2 copies differ', result.stdout.splitlines())
        before = self.snapshot()
        result = self.run_tool('sync')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('nothing to write', result.stdout.splitlines())
        self.assertIn('claude: go-toolchain/CLAUDE.md does not hold only @AGENTS.md (not written)',
                      result.stdout.splitlines())
        self.assertEqual(self.snapshot(), before)

    def test_nothing_to_write(self):
        before = self.snapshot()
        result = self.run_tool('sync')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.splitlines()[-1], 'nothing to write')
        self.assertEqual(self.snapshot(), before)

    def test_retired_items_exit_two_and_write_nothing(self):
        self.edit('go-toolchain/AGENTS.md', '- Shared rule.', '- Edited.')
        before = self.snapshot()
        for item in ('table', 'section', 'specs'):
            with self.subTest(item=item):
                result = self.run_tool('check', item)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(item, result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_unreadable_inputs_are_refused_before_any_write(self):
        cases = {
            'missing kit': lambda: shutil.rmtree(self.workspace / 'rust-toolchain'),
            'missing root AGENTS.md': lambda: (self.workspace / 'AGENTS.md').unlink(),
            'missing markers': lambda: self.edit('go-toolchain/AGENTS.md', '<!-- family-workspace:end -->', ''),
            'repeated markers': lambda: self.edit(
                'jvm-toolchain/AGENTS.md', BLOCK, BLOCK + '\n\n' + BLOCK),
        }
        for label, mutate in cases.items():
            with self.subTest(label=label):
                backup = self.workspace.parent / (self.workspace.name + '-backup')
                if backup.exists():
                    shutil.rmtree(backup)
                shutil.copytree(self.workspace, backup)
                try:
                    mutate()
                    before = self.snapshot()
                    result = self.run_tool('sync')
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertEqual(self.snapshot(), before)
                finally:
                    shutil.rmtree(self.workspace)
                    shutil.move(str(backup), str(self.workspace))

    def test_kits_match_the_propagation_guide(self):
        text = (ROOT / 'docs/propagation.md').read_text(encoding='utf-8')
        match = re.search(r'## Toolchain kits\n\n(.*?)(?:\n\n)', text, re.S)
        self.assertIsNotNone(match)
        paragraph = match.group(1)
        kits = tuple(sorted(re.findall(r'`([a-z0-9-]+-toolchain)`', paragraph)))
        import importlib.util
        spec = importlib.util.spec_from_file_location('parity_tool', TOOL)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(tuple(sorted(module.KITS)), kits)


if __name__ == '__main__':
    unittest.main()
