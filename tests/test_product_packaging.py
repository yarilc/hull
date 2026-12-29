"""Reference-only tests for packaging assembled products with --product."""
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import test_setting  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGER_PATH = ROOT / '.github/scripts/package_release.py'
REVISION = 'a' * 40
REPOSITORY = 'example/project'
EPOCH = 1700000123


def load_packager():
    import importlib.util
    spec = importlib.util.spec_from_file_location('hull_product_package_release', PACKAGER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


packager = load_packager()


def copy_checkout(target):
    """Copy the tracked and new checkout files and add the fixture products."""
    target = Path(target)
    target.mkdir(parents=True)
    listing = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-z', '--cached', '--others',
                              '--exclude-standard'], capture_output=True, check=True).stdout
    for rel in (name.decode('utf-8') for name in listing.split(b'\0') if name):
        source = ROOT / rel
        if not source.is_file():
            continue
        place = target / rel
        place.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, place)
    for product in sorted((ROOT / 'tests/fixtures/products').iterdir()):
        if product.is_dir():
            shutil.copytree(product, target / 'products' / product.name)
    return target


def run_cli(*args, env=None):
    return subprocess.run([sys.executable, '-I', '-B', str(PACKAGER_PATH), *args],
                          capture_output=True, text=True, check=False, env=env)


def archive_names(path):
    import tarfile
    with tarfile.open(path, 'r:gz') as tar:
        return [member.name for member in tar.getmembers() if member.isreg()]


class ProductPackagingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='hull-product-pkg-', dir=test_setting('TEST_TMPDIR'))
        cls.base = Path(cls.tmp.name)
        cls.checkout = copy_checkout(cls.base / 'checkout')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_hull_core_product_packages_from_its_definition(self):
        product_out = self.base / 'product-out'
        result = packager.package_release(self.checkout, product_out, product='hull-core',
                                          source_date_epoch=EPOCH, source_repository=REPOSITORY,
                                          source_revision=REVISION)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['name'], 'hull-core')
        version = (self.checkout / 'VERSION').read_text(encoding='utf-8').strip()
        self.assertEqual(sorted(path.name for path in product_out.iterdir()),
                         sorted(['SHA256SUMS', f'hull-core-v{version}.tar.gz', f'hull-core-v{version}.zip']))
        names = archive_names(product_out / f'hull-core-v{version}.tar.gz')
        self.assertIn(f'hull-core-v{version}/hull-core.sh', names)
        self.assertIn(f'hull-core-v{version}/help/main.txt', names)

    def test_product_all_packages_root_and_fixture_products(self):
        output = self.base / 'all-out'
        results = packager.package_release(
            self.checkout, output, product='all', source_date_epoch=EPOCH,
            source_repository=REPOSITORY, source_revision=REVISION)
        assembler = packager.load_assembler(self.checkout)
        names = sorted(assembler.list_products(self.checkout))
        self.assertEqual(sorted(result['name'] for result in results), names)
        expected_files = []
        version = (self.checkout / 'VERSION').read_text(encoding='utf-8').strip()
        for name in names:
            expected_files.extend([f'{name}-v{version}.tar.gz', f'{name}-v{version}.zip'])
        expected_files.append('SHA256SUMS')
        self.assertEqual(sorted(path.name for path in output.iterdir()), sorted(expected_files))
        lines = (output / 'SHA256SUMS').read_text(encoding='utf-8').splitlines()
        self.assertEqual([line.split('  ', 1)[1] for line in lines], sorted(expected_files[:-1]))
        shells = archive_names(output / f'fixture-shell-v{version}.tar.gz')
        self.assertTrue(all(name.startswith(f'fixture-shell-v{version}/') for name in shells))
        self.assertFalse(any(name.endswith('/docs/product-guide.md') for name in shells))
        self.assertFalse(any(name.endswith('/container-entrypoint.sh') for name in shells))
        agent_archive = output / f'fixture-agent-v{version}.tar.gz'
        agent_names = archive_names(agent_archive)
        self.assertIn(f'fixture-agent-v{version}/docs/product-guide.md', agent_names)
        self.assertIn(f'fixture-agent-v{version}/container-entrypoint.sh', agent_names)
        import tarfile
        with tarfile.open(agent_archive, 'r:gz') as tar:
            profile = json.loads(tar.extractfile(f'fixture-agent-v{version}/agent/profile.json').read())
        self.assertEqual(profile['name'], 'fixture-agent')

        verified = packager.verify_archives(output)
        self.assertEqual(sorted(result['stem'] for result in verified), sorted(
            f'{name}-v{version}' for name in names))
        archive_digests = {result['name']: result['functional_sha256'] for result in verified}
        tree_hashes = dict(packager.product_functional_hashes(self.checkout, 'all'))
        self.assertEqual(archive_digests, tree_hashes)
        self.assertEqual(archive_digests['hull-core'],
                         dict(packager.product_functional_hashes(self.checkout, 'all'))['hull-core'])
        run = run_cli('--verify-archives', str(output))
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        for name in names:
            self.assertIn(f'Functional digest: {name} {archive_digests[name]}', run.stdout)

    def test_product_mode_options_functional_hash_and_refusals(self):
        digest = dict(packager.product_functional_hashes(self.checkout, 'hull-core'))['hull-core']
        run = run_cli('--root', str(self.checkout), '--product', 'hull-core', '--functional-hash')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.strip(), f'hull-core {digest}')
        run = run_cli('--root', str(self.checkout), '--product', 'all', '--functional-hash')
        self.assertEqual(run.returncode, 0, run.stderr)
        hashes = dict(line.split(' ', 1) for line in run.stdout.splitlines())
        self.assertEqual(hashes, dict(packager.product_functional_hashes(self.checkout, 'all')))

        unknown_out = self.base / 'unknown-out'
        run = run_cli('--root', str(self.checkout), '--product', 'missing', '--output-dir', str(unknown_out),
                      '--source-repository', REPOSITORY, '--source-revision', REVISION)
        self.assertEqual(run.returncode, 1)
        self.assertIn('unknown product', run.stderr)
        self.assertIn('missing', run.stderr)
        self.assertFalse(unknown_out.exists())

        plain = self.base / 'plain-checkout'
        plain.mkdir()
        plain_out = self.base / 'plain-out'
        run = run_cli('--root', str(plain), '--product', 'hull-core', '--output-dir', str(plain_out))
        self.assertEqual(run.returncode, 1)
        self.assertIn('products/', run.stderr)
        self.assertIn('tools/assemble.py', run.stderr)
        self.assertFalse(plain_out.exists())

        refused_out = self.base / 'refused-out'
        cases = (
            (['--product', 'hull-core', '--output-dir', str(refused_out), '--check-version'],
             '--check-version'),
            (['--product', 'hull-core', '--output-dir', str(refused_out), '--report-smoke'],
             '--report-smoke'),
            (['--product', 'hull-core', '--output-dir', str(refused_out), '--verify-archives', str(self.base)],
             '--verify-archives'),
            (['--product', 'hull-core', '--output-dir', str(refused_out), '--extract-notes', '1.2.0'],
             '--extract-notes'),
            (['--product', 'hull-core', '--output-dir', str(refused_out), '--check-tag', 'v1.2.0'],
             '--check-tag'),
        )
        for extra, flag in cases:
            with self.subTest(flag=flag):
                run = run_cli('--root', str(self.checkout), *extra)
                self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                self.assertIn('--product cannot be combined with', run.stderr)
                self.assertIn(flag, run.stderr)
                self.assertFalse(refused_out.exists())
        run = run_cli('--root', str(self.checkout), '--product', 'hull-core')
        self.assertEqual(run.returncode, 1)
        self.assertIn('--product requires --output-dir or --functional-hash', run.stderr)


    def test_monorepo_packaging_rules_and_check_version(self):
        refused = self.base / 'refused-out'
        for args in (['--root', str(self.checkout), '--output-dir', str(refused)],
                     ['--root', str(self.checkout), '--functional-hash']):
            with self.subTest(args=args):
                run = run_cli(*args)
                self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                self.assertIn('--product', run.stderr)
                self.assertFalse(refused.exists())
        version = (self.checkout / 'VERSION').read_text(encoding='utf-8').strip()
        ok = run_cli('--root', str(self.checkout), '--check-version')
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn(version, ok.stdout)
        built = self.base / 'rules-tree'
        packager.load_assembler(self.checkout).build('hull-core', built, root=self.checkout)
        tree_hash = run_cli('--root', str(built / 'hull-core'), '--functional-hash')
        self.assertEqual(tree_hash.returncode, 0, tree_hash.stderr)
        self.assertTrue(tree_hash.stdout.startswith('hull-core '))
        fragment = self.checkout / 'products/fixture-agent/Containerfile.agent'
        original = fragment.read_bytes()
        try:
            fragment.write_text('FROM example\n', encoding='utf-8')
            broken = run_cli('--root', str(self.checkout), '--check-version')
            self.assertEqual(broken.returncode, 1, broken.stdout + broken.stderr)
            self.assertIn('fixture-agent', broken.stderr)
        finally:
            fragment.write_bytes(original)

    def test_repository_only_uses_the_validation_prefix(self):
        for path in ('docs/validation/README.md', 'docs/validation/archive/hull-amber.md',
                     'docs/validation/v1.3.md', 'AGENTS.md', 'release-smoke.json'):
            self.assertTrue(packager.repository_only(path), path)
        self.assertFalse(packager.repository_only('docs/validation.md.example'))

    def test_agent_guide_links_its_product_validation_record(self):
        output = self.base / 'cobalt-record-out'
        results = packager.package_release(
            self.checkout, output, product='hull-cobalt', source_date_epoch=EPOCH,
            source_repository=REPOSITORY, source_revision=REVISION)
        self.assertEqual(len(results), 1)
        version = (self.checkout / 'VERSION').read_text(encoding='utf-8').strip()
        tar_path = output / f'hull-cobalt-v{version}.tar.gz'
        prefix = f'hull-cobalt-v{version}/'
        source = f'https://github.com/{REPOSITORY}/blob/{REVISION}/docs/validation/hull-cobalt.md'
        with tarfile.open(tar_path, 'r:gz') as tar:
            names = [member.name for member in tar.getmembers() if member.isreg()]
            contents = {name[len(prefix):]: tar.extractfile(name).read().decode('utf-8')
                        for name in names if name.endswith('.md') or name.endswith('help/main.txt')}
        self.assertFalse(any('/docs/validation/' in name for name in names), names)
        for rel in ('README.md', 'docs/antigravity.md', 'docs/security.md', 'docs/macos.md'):
            self.assertIn(source, contents[rel], rel)
            self.assertNotIn('](validation/hull-cobalt.md', contents[rel], rel)
        self.assertIn('docs/validation/hull-cobalt.md', contents['docs/setup.md'])
        self.assertIn('docs/validation/hull-cobalt.md', contents['help/main.txt'])
        self.assertIn('docs/validation/hull-cobalt.md', contents['docs/antigravity.md'])

    def test_missing_product_validation_record_fails_and_names_referrer_and_destination(self):
        checkout = copy_checkout(self.base / 'missing-record-checkout')
        (checkout / 'docs/validation/hull-cobalt.md').unlink()
        output = self.base / 'missing-record-out'
        with self.assertRaises(packager.PackagingError) as raised:
            packager.package_release(
                checkout, output, product='hull-cobalt', source_date_epoch=EPOCH,
                source_repository=REPOSITORY, source_revision=REVISION)
        message = str(raised.exception)
        self.assertIn('validation/hull-cobalt.md', message)
        self.assertTrue('README.md' in message or 'docs/antigravity.md' in message, message)
        self.assertEqual(list(output.iterdir()) if output.exists() else [], [])

if __name__ == '__main__':
    unittest.main()
