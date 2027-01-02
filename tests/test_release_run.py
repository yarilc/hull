"""Credential-free checks for tools/release-run.sh, with stub podman, Python and checkout tools.

Reference-only. Each case uses a disposable monorepo checkout at an annotated
v1.3.0 tag, with stub tools/select-tests.py, tools/product-tests.py,
tools/assemble.py, product wrappers, tests/run-runtime.sh and lint tools. The
stubs need executable storage: HULL_TEST_TMPDIR overrides the temporary
directory when /tmp is mounted noexec.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNNER_TOOL = ROOT / 'tools/release-run.sh'
AGENT_PRODUCTS = ('hull-amber', 'hull-cobalt', 'hull-jade', 'hull-opal', 'hull-quartz', 'hull-slate', 'hull-jasper')
PRODUCTS = ('hull-core', *AGENT_PRODUCTS)
GUIDELINES = 'python3 -I tools/parity.py check block'
REFERENCE_MODES = ('setup-runtime', 'runtime', 'mux', 'network')
AGENT_MODES = ('setup-runtime', 'runtime', 'network')


def mode_command(product, mode):
    return f'python3 -I tools/product-tests.py --product {product} --mode {mode}'


def checklist_lines():
    lines = [
        ('image', 'runtime', 'localhost/hull-core:latest'),
        ('image', 'toolchain', 'localhost/hull-core-guard-toolchain:development'),
        *[('image', p, f'localhost/{p}:latest') for p in AGENT_PRODUCTS],
        ('prepare', 'engine', 'podman build --pull=never --tag localhost/hull-core-engine:latest launcher/engine'),
        ('unit', 'unit', 'python3 -B tools/parallel_tests.py'),
        ('lint', 'shellcheck', 'bash tools/shellcheck.sh .'),
        ('check', 'diff', 'git diff --check'),
        ('workspace', 'guidelines', GUIDELINES),
        *[('mode', m, mode_command('hull-core', m)) for m in REFERENCE_MODES],
        *[('mode', f'{p}-{m}', mode_command(p, m)) for p in AGENT_PRODUCTS for m in AGENT_MODES],
        ('manual', 'macos', 'verify setup and launch on Apple Silicon'),
        ('manual', 'windows', 'run tools/windows-validate.ps1 on Windows PowerShell 5.1'),
    ]
    return '\n'.join('\t'.join(fields) for fields in lines) + '\n'


CHECKLIST = checklist_lines()
SELECTOR = f"""import os, sys
with open(os.environ['STUB_LOG'], 'a') as log:
    log.write('select-tests ' + ' '.join(sys.argv[1:]) + '\\n')
sys.stdout.write({CHECKLIST!r})
"""
ASSEMBLER = """REFERENCE_PRODUCT = 'hull-core'


def list_products(root=None):
    import pathlib
    root = pathlib.Path(root or '.')
    return sorted(path.parents[1].name for path in (root / 'products').glob('*/agent/profile.json'))
"""
PRODUCT_TESTS = r'''import json
import os
import pathlib
import sys

def load_assembler(root):
    import importlib.util
    spec = importlib.util.spec_from_file_location('assembler', root / 'tools/assemble.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def select_products(root, selection):
    return load_assembler(root).list_products(root)

def product_definition(root, name):
    return json.loads((root / 'products' / name / 'agent/profile.json').read_text())

def product_images(profile, env):
    name, prefix = profile['name'], profile['env_prefix']
    return {'agent': env.get(prefix + '_IMAGE') or 'localhost/' + name + ':latest',
            'engine': env.get(prefix + '_ENGINE_IMAGE') or 'localhost/' + name + '-engine:latest',
            'toolchain': env.get('HULL_GUARD_TOOLCHAIN') or 'localhost/' + name + '-guard-toolchain:development'}

def main():
    args = sys.argv[1:]
    log = os.environ['STUB_LOG']
    with open(log, 'a') as handle:
        handle.write('product-tests ' + ' '.join(args) + '\n')
    if '--build' in args:
        name = args[args.index('--product') + 1]
        if os.environ.get('STUB_RUNTIME_FAIL') == name or (name == 'hull-core' and os.environ.get('STUB_GUARD_FAIL') == '1'):
            print('build of ' + name + ' failed: Error: base image not known')
            sys.exit(17)
        images = product_images(product_definition(pathlib.Path.cwd(), name), os.environ)
        store = pathlib.Path(os.environ['STUB_LOG'] + '.images')
        with store.open('a') as handle:
            for image in images.values(): handle.write(image + '\n')
        sys.exit(0)
    if '--prepare' in args:
        destination = pathlib.Path(args[args.index('--prepare') + 1])
        selected = args[args.index('--product') + 1] if '--product' in args else 'all'
        names = sorted(path.parents[1].name for path in pathlib.Path('products').glob('*/agent/profile.json'))
        if selected != 'all':
            names = [selected]
        destination.mkdir(parents=True, exist_ok=True)
        for name in names:
            profile = json.loads((pathlib.Path('products') / name / 'agent/profile.json').read_text())
            prefix = profile['env_prefix']
            tree = destination / name
            tree.mkdir(parents=True, exist_ok=True)
            wrapper = tree / (name + '.sh')
            wrapper.write_text(
                '#!/usr/bin/env bash\n'
                f"printf 'product-build {name} dir=%s args=%s network=%s maintenance=%s\\n' "
                f'"$(basename "$PWD")" "$*" "${{{prefix}_NETWORK:-}}" "${{{prefix}_MAINTENANCE:-}}" >> "$STUB_LOG"\n'
                f'if [[ "${{STUB_RUNTIME_FAIL:-}}" == "{name}" ]]; then\n'
                f'    echo "build of {name} failed" >&2\n'
                '    exit 17\n'
                'fi\n'
                'exit 0\n'
            )
            wrapper.chmod(0o755)
        print('prepared ' + ' '.join(names))
        sys.exit(0)
    if '--mode' in args:
        product = args[args.index('--product') + 1]
        images = product_images(product_definition(pathlib.Path.cwd(), product), os.environ)
        prepared = pathlib.Path(os.environ['STUB_LOG'] + '.images').read_text().splitlines()
        assert all(image in prepared for image in images.values())
        mode = args[args.index('--mode') + 1]
        print('test_x (tests.m.C.test_x) ... ok')
        print("test_y (tests.m.C.test_y) ... skipped 'opt-in check'")
        if os.environ.get('STUB_FAIL') == mode:
            print('\nFAILED (failures=1)')
            sys.exit(1)
        print('\nOK (skipped=1)')
        sys.exit(0)
    print('unexpected product-tests arguments: ' + ' '.join(args), file=sys.stderr)
    sys.exit(2)

if __name__ == '__main__':
    main()
'''
LINT = r"""#!/usr/bin/env bash
printf 'shellcheck %s\n' "$*" >> "$STUB_LOG"
"""
UNIT_OUTPUT = r"""printf 'ok  test_a.T.test_a  (0.010s)\n'
printf "skip 'opt-in check'  test_a.T.test_skip  (0.001s)\n"
if [[ "${STUB_UNPREPARED:-0}" == 1 ]]; then
    printf "skip 'prepare docker.io/library/alpine in the engine first'  test_b.T.test_b  (0.001s)\n"
fi
printf -- '----------------------------------------------------------------------\n'
printf 'Ran 2 tests in 0.100s with 4 workers\n\nOK (skipped=1)\n'
"""
# Every call is appended to $STUB_LOG. STUB_GUARD_FAIL=1 fails the guard toolchain build.
PODMAN = r"""#!/usr/bin/env bash
printf 'podman %s\n' "$*" >> "$STUB_LOG"
case "$1 ${2:-}" in
    'image inspect') echo "sha256:id-${!#}" ;;
    'images '*) echo 'localhost/hull-core:latest' ;;
    'build '*)
        if [[ "$*" == *guard-build.Containerfile* && "${STUB_GUARD_FAIL:-0}" == 1 ]]; then
            echo 'Error: base image not known' >&2
            exit 125
        fi
        echo 'sha256:feed' ;;
    'run '*)
""" + UNIT_OUTPUT + r"""        ;;
    *) echo "podman stub: $*" ;;
esac
"""
# The host Python: -c answers the version check (STUB_OLD=1 for Python 3.9).
PYTHON = r"""#!/usr/bin/env bash
if [[ "$1" == -c ]]; then exit "${STUB_OLD:-0}"; fi
if [[ "$1" == --version ]]; then
    [[ "${STUB_OLD:-0}" == 1 ]] && echo 'Python 3.9.18' || echo 'Python 3.12.3'
    exit 0
fi
printf 'python %s tmpdir=%s\n' "$*" "$HULL_TEST_TMPDIR" >> "$STUB_LOG"
[[ -d "$HULL_TEST_TMPDIR" ]] && echo 'private storage present' >> "$STUB_LOG"
""" + UNIT_OUTPUT


class ReleaseRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='release-run-', dir=os.environ.get('HULL_TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        base_dir = Path(self.tmp.name)
        # No toolchain kit checkout sits beside the fixture checkout.
        self.checkout, self.home = base_dir / 'checkout', base_dir / 'home'
        self.stubs, self.log = base_dir / 'stubs', base_dir / 'stub.log'
        for path in (self.checkout, self.home, self.stubs):
            path.mkdir()
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')
        self.write({
            'VERSION': '1.3.0\n',
            'tools/select-tests.py': SELECTOR,
            'tools/product-tests.py': PRODUCT_TESTS,
            'tools/assemble.py': ASSEMBLER,
            'tools/shellcheck.sh': LINT,
            'network/guard-build.Containerfile': 'FROM scratch\n',
            'launcher/engine/Containerfile': 'FROM scratch\n',
        })
        for name in AGENT_PRODUCTS:
            self.write({'products/' + name + '/agent/profile.json': json.dumps({'name': name, 'env_prefix': self.prefix(name)})})
        self.write({'products/hull-core/agent/profile.json': json.dumps({'name': 'hull-core', 'env_prefix': 'HULL_CORE'})})
        (self.checkout / 'tools/shellcheck.sh').chmod(0o755)
        self.commit('release')
        self.tag('v1.3.0')
        for name, text in (('podman', PODMAN), ('python', PYTHON)):
            (self.stubs / name).write_text(text)
            (self.stubs / name).chmod(0o755)

    @staticmethod
    def prefix(product):
        return product.replace('-', '_').upper()

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.checkout), *args], check=True,
                              capture_output=True, text=True).stdout

    def write(self, files):
        for name, text in files.items():
            target = self.checkout / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding='utf-8')

    def commit(self, message):
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', message)

    def tag(self, name, annotated=True):
        self.git('tag', *(('-a', '-m', name) if annotated else ()), name)

    def head(self):
        return self.git('rev-parse', 'HEAD').strip()

    def run_tool(self, *args, tag='v1.3.0', **env):
        status, head = self.git('status', '--porcelain'), self.head()
        values = dict(os.environ, HOME=str(self.home), PATH=f'{self.stubs}:{os.environ["PATH"]}',
                      STUB_LOG=str(self.log), HULL_RELEASE_CHECKOUT=str(self.checkout),
                      HULL_RELEASE_HOST_PYTHON=str(self.stubs / 'python'), HULL_RELEASE_MIN_FREE_KIB='0')
        values.update(env)
        result = subprocess.run(['bash', str(RUNNER_TOOL), *args, *((tag,) if tag else ())],
                                capture_output=True, text=True, env=values, timeout=120)
        # The runner never changes the checkout.
        self.assertEqual(self.git('status', '--porcelain'), status)
        self.assertEqual(self.head(), head)
        return result

    def runs(self):
        return sorted(path for path in self.home.glob('hull-v1.3.0-*') if path.is_dir())

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def summary(self, logs=None):
        return ((logs or self.runs()[-1]) / 'summary.txt').read_text()

    def test_tag_gate_refuses_before_anything_runs(self):
        def lightweight():
            self.tag('v1.3.1', annotated=False)
            return 'v1.3.1', 'not an annotated tag'

        def moved():
            self.commit('later')
            return 'v1.3.0', 'run git switch --detach v1.3.0'

        def untracked():
            (self.checkout / 'notes.txt').write_text('x\n')
            return 'v1.3.0', '?? notes.txt'

        def malformed():
            self.tag('v1.3')
            return 'v1.3', 'vX.Y.Z'

        def former_reference_tag():
            return 'hull-ref-25', 'vX.Y.Z'

        def mismatch():
            self.tag('v1.4.0')
            return 'v1.4.0', 'does not match VERSION (1.3.0)'

        def missing():
            return 'v9.9.9', 'not an annotated tag'

        for case in (lightweight, moved, untracked, malformed, former_reference_tag, mismatch, missing):
            with self.subTest(case=case.__name__):
                tag, message = case()
                commit = self.git('rev-parse', tag + '^{commit}').strip() if case is moved else ''
                result = self.run_tool(tag=tag)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(message, result.stderr)
                if case is moved:
                    self.assertIn(self.head(), result.stderr)
                    self.assertIn(commit, result.stderr)
                self.assertEqual(self.runs(), [])
                self.assertEqual(list(self.home.iterdir()), [])
                self.assertEqual(self.calls(), [])
                self.git('reset', '-q', '--hard', 'v1.3.0')
                self.git('clean', '-qfd')
                if tag != 'v1.3.0':
                    subprocess.run(['git', '-C', str(self.checkout), 'tag', '-d', tag],
                                   capture_output=True, text=True)
        result = self.run_tool(tag=None)
        self.assertEqual(result.returncode, 2)
        self.assertIn('Usage: bash tools/release-run.sh [--only <name>[,<name>...]] <tag>', result.stderr)
        self.assertIn('git switch --detach <tag>', result.stderr)

    def test_full_run(self):
        result = self.run_tool()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (logs,) = self.runs()
        host = subprocess.run(['hostname', '-s'], capture_output=True, text=True).stdout.strip()
        self.assertTrue(logs.name.startswith(f'hull-v1.3.0-{host}-'), logs.name)
        self.assertNotIn('hull-core', logs.name)
        self.assertTrue(Path(str(logs) + '.tar.gz').is_file())
        self.assertEqual((logs / 'checklist.txt').read_text(), CHECKLIST)
        names = ['env.txt', 'images-before.txt', 'images-after.txt', *[f'prepare-{p}.log' for p in PRODUCTS], 'unit.log', 'shellcheck.log', 'diff.log',
                 *[f'{m}.log' for m in REFERENCE_MODES],
                 *[f'{p}-{m}.log' for p in AGENT_PRODUCTS for m in AGENT_MODES]]
        for name in names:
            self.assertTrue((logs / name).is_file(), name)
        self.assertFalse((logs / 'guidelines.log').exists())
        for entry in ('setup-runtime', *[f'{p}-setup-runtime' for p in AGENT_PRODUCTS]):
            self.assertTrue((logs / f'tags-{entry}-before.txt').is_file(), entry)
            self.assertTrue((logs / f'tags-{entry}-after.txt').is_file(), entry)
            self.assertTrue((logs / f'tags-{entry}-diff.txt').is_file(), entry)
        env = (logs / 'env.txt').read_text()
        self.assertIn('tag: v1.3.0', env)
        self.assertIn(f'commit: {self.head()}', env)
        summary = self.summary(logs)
        expected = []
        for p in ('hull-core', *sorted(AGENT_PRODUCTS)):
            expected.append(f'prepare {p} exit=0')
            for role, image in (('agent', f'localhost/{p}:latest'), ('engine', f'localhost/{p}-engine:latest'),
                                ('toolchain', f'localhost/{p}-guard-toolchain:development')):
                expected.append(f'image {p} {role}: sha256:id-{image}')
        expected.append('unit exit=0 OK (skipped=1) (host Python 3.12.3)')
        lines = summary.splitlines()
        self.assertEqual(lines[:len(expected)], expected)
        for line in ('  skipped: test_a.T.test_skip: opt-in check',
                     'shellcheck exit=0 no result line', 'diff exit=0 no result line',
                     f'workspace: guidelines: {GUIDELINES} (not run)',
                     'setup-runtime exit=0 OK (skipped=1)', 'setup-runtime tags: equal before and after',
                     'hull-amber-setup-runtime tags: equal before and after',
                     '  skipped: test_y (tests.m.C.test_y): opt-in check',
                     'runtime exit=0 OK (skipped=1)', 'mux exit=0 OK (skipped=1)',
                     'network exit=0 OK (skipped=1)',
                     'hull-jade-runtime exit=0 OK (skipped=1)',
                     'manual: verify setup and launch on Apple Silicon (not run)',
                     'manual: run tools/windows-validate.ps1 on Windows PowerShell 5.1 (not run)',
                     'result: passed', f'archive: {logs}.tar.gz'):
            self.assertIn(line, lines)
        calls = self.calls()
        self.assertEqual(calls[0], 'select-tests --full --checklist')
        builds = [call for call in calls if call.startswith('product-tests ') and ' --build' in call]
        self.assertEqual(builds, [f'product-tests --product {p} --build' for p in ('hull-core', *sorted(AGENT_PRODUCTS))])
        self.assertFalse(any(call.startswith('podman build') for call in calls))
        entries = [call for call in calls if call.startswith(('python ', 'shellcheck ', 'product-tests --product'))
                   and ' --prepare ' not in call and ' --build' not in call]
        expected_entries = ['python -B tools/parallel_tests.py', 'shellcheck .']
        expected_entries += [f'product-tests --product hull-core --mode {m}' for m in REFERENCE_MODES]
        expected_entries += [f'product-tests --product {p} --mode {m}' for p in AGENT_PRODUCTS for m in AGENT_MODES]
        self.assertEqual([call.split(' tmpdir=')[0] for call in entries], expected_entries)
        self.assertLess(calls.index(builds[-1]), calls.index(entries[0]))
        private = entries[0].split('tmpdir=')[1]
        self.assertTrue(private.startswith(str(self.home / '.sbx-test-')), private)
        self.assertIn('private storage present', calls)
        self.assertFalse(Path(private).exists())
        self.assertEqual(list(self.home.glob('.hull-release-*')), [])
        self.assertFalse([call for call in calls if call.startswith(('podman rmi', 'podman rm ', 'podman pull'))])

    def test_failed_guard_build_runs_no_entry(self):
        result = self.run_tool(STUB_GUARD_FAIL='1')
        self.assertEqual(result.returncode, 1)
        (logs,) = self.runs()
        self.assertTrue(Path(str(logs) + '.tar.gz').is_file())
        summary = self.summary(logs)
        self.assertIn('prepare hull-core failed, see prepare-hull-core.log\n', summary)
        self.assertIn('Error: base image not known', (logs / 'prepare-hull-core.log').read_text())
        self.assertIn('reference preparation failed: no entry run\n', summary)
        self.assertIn('result: failed\n', summary)
        self.assertNotIn('image toolchain:', summary)
        self.assertFalse([call for call in self.calls()
                          if call.startswith(('python ', 'shellcheck ', 'product-tests --product'))
                          and ' --prepare ' not in call and ' --build' not in call])

    def test_one_product_build_failure_skips_only_its_modes(self):
        result = self.run_tool(STUB_RUNTIME_FAIL='hull-cobalt')
        self.assertEqual(result.returncode, 1)
        (logs,) = self.runs()
        summary = self.summary(logs)
        self.assertIn('prepare hull-cobalt failed, see prepare-hull-cobalt.log\n', summary)
        self.assertIn('build of hull-cobalt failed', (logs / 'prepare-hull-cobalt.log').read_text())
        self.assertIn('hull-cobalt-runtime: not run (product image build failed)', summary)
        self.assertIn('hull-cobalt-network: not run (product image build failed)', summary)
        self.assertIn('hull-amber-runtime exit=0 OK (skipped=1)', summary)
        self.assertIn('result: failed\n', summary)
        mode_calls = [call for call in self.calls() if call.startswith('product-tests --product')
                      and ' --prepare ' not in call and ' --build' not in call]
        self.assertFalse([call for call in mode_calls if ' --product hull-cobalt ' in call])
        self.assertIn('product-tests --product hull-amber --mode runtime', mode_calls)
        self.assertFalse((logs / 'hull-cobalt-runtime.log').exists())
        self.assertTrue((logs / 'hull-amber-runtime.log').is_file())

    def test_custom_image_identities_and_reference_failure(self):
        result = self.run_tool('--only', 'unit', HULL_CORE_IMAGE='custom:runtime',
                               HULL_CORE_ENGINE_IMAGE='custom:engine', HULL_GUARD_TOOLCHAIN='custom:toolchain')
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = self.summary()
        for role, image in (('agent', 'custom:runtime'), ('engine', 'custom:engine'), ('toolchain', 'custom:toolchain')):
            self.assertIn(f'image hull-core {role}: sha256:id-{image}', summary)
        result = self.run_tool(STUB_RUNTIME_FAIL='hull-core')
        self.assertEqual(result.returncode, 1)
        self.assertIn('reference preparation failed: no entry run', result.stdout)

    def test_low_free_space_builds_nothing(self):
        result = self.run_tool(HULL_RELEASE_MIN_FREE_KIB=str(10 ** 15))
        self.assertEqual(result.returncode, 1)
        (logs,) = self.runs()
        self.assertTrue(Path(str(logs) + '.tar.gz').is_file())
        summary = self.summary(logs)
        self.assertIn('KiB free in', summary)
        self.assertIn('preflight failed: nothing built or run\n', summary)
        self.assertFalse([call for call in self.calls()
                          if call.startswith(('product-build ', 'podman build', 'python ', 'product-tests --product'))])

    def test_old_host_python_runs_the_unit_tests_in_the_runtime_image(self):
        result = self.run_tool('--only', 'unit', STUB_OLD='1')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        summary = self.summary()
        self.assertIn('unit exit=0 OK (skipped=1) (runtime image localhost/hull-core:latest '
                      '(host Python 3.9.18 is older than 3.11))\n', summary)
        run = next(call for call in self.calls() if call.startswith('podman run '))
        self.assertIn('--network=none', run)
        self.assertIn(f'--volume {self.checkout}:{self.checkout} --workdir {self.checkout}', run)
        self.assertTrue(run.endswith('--env HULL_TEST_TMPDIR=/hull-test-tmp --entrypoint python3 '
                                     'localhost/hull-core:latest -B tools/parallel_tests.py'), run)
        self.assertFalse([call for call in self.calls() if call.startswith('python ')])

    def test_failing_mode_does_not_stop_the_later_ones(self):
        result = self.run_tool(STUB_FAIL='mux')
        self.assertEqual(result.returncode, 1)
        lines = self.summary().splitlines()
        self.assertIn('mux exit=1 FAILED (failures=1)', lines)
        self.assertGreater(lines.index('network exit=0 OK (skipped=1)'), lines.index('mux exit=1 FAILED (failures=1)'))
        self.assertIn('result: failed', lines)

    def test_skip_for_an_image_not_prepared_fails_the_run(self):
        result = self.run_tool(STUB_UNPREPARED='1')
        self.assertEqual(result.returncode, 1)
        summary = self.summary()
        self.assertIn('  NOT PREPARED: test_b.T.test_b: prepare docker.io/library/alpine in the engine first\n', summary)
        self.assertIn('unit exit=0 OK (skipped=1)', summary)
        self.assertIn('result: failed\n', summary)

    def test_second_run_writes_a_new_archive(self):
        self.assertEqual(self.run_tool().returncode, 0)
        (first,) = self.runs()
        archive = Path(str(first) + '.tar.gz')
        before = archive.read_bytes()
        self.assertEqual(self.run_tool().returncode, 0)
        runs = self.runs()
        self.assertEqual(len(runs), 2)
        self.assertTrue(all(Path(str(path) + '.tar.gz').is_file() for path in runs))
        self.assertEqual(archive.read_bytes(), before)

    def test_only_reruns_chosen_product_mode_after_the_builds(self):
        result = self.run_tool('--only', 'hull-jade-runtime')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (logs,) = self.runs()
        expected_logs = sorted([*[f'prepare-{p}.log' for p in PRODUCTS], 'hull-jade-runtime.log'])
        logs_on_disk = sorted(path.name for path in logs.iterdir() if path.is_file() and path.suffix == '.log')
        self.assertEqual(logs_on_disk, expected_logs)
        calls = self.calls()
        self.assertEqual([call for call in calls if call.startswith('product-tests --product')
                          and ' --prepare ' not in call and ' --build' not in call],
                         ['product-tests --product hull-jade --mode runtime'])
        self.assertEqual(len([call for call in calls if call.startswith('product-tests ') and ' --build' in call]), len(PRODUCTS))
        self.assertIn('only: hull-jade-runtime', (logs / 'env.txt').read_text())
        self.log.unlink()
        result = self.run_tool('--only', 'hull-jade-runtime,bogus')
        self.assertEqual(result.returncode, 2)
        self.assertIn('no checklist entry bogus', result.stderr)
        self.assertIn('hull-jade-runtime', result.stderr)
        self.assertEqual(len(self.runs()), 1)
        self.assertEqual(self.calls(), ['select-tests --full --checklist'])


if __name__ == '__main__':
    unittest.main()
