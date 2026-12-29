"""Fake-Podman launch harness for the product end-to-end tests.

The tests launch the checkout's own wrapper with a synthetic Podman client,
using the checkout profile's command, images, variables and default mode.
Product-specific cases import the same helpers, so the generic modules and a
product's overlay modules share one implementation.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox_profile import (REAL_PROFILE as PROFILE, REAL_ROOT as ROOT, REAL_WRAPPER as WRAPPER,  # noqa: E402
                             real_env as name, test_setting)
from test_launcher import build_inputs_hash, synthetic_install  # noqa: E402,F401
from test_setup import FAKE_PODMAN_TEMPLATE, install_fake_systemctl, pty_run  # noqa: E402,F401

COMMAND = PROFILE.name
CONFIG_HOME = PROFILE.config_home
PROVIDER_METHOD = next(iter(PROFILE.auth), 'none')
FAKE = (ROOT / 'tests/fake_podman.py').read_text()
FAKE_PODMAN = FAKE_PODMAN_TEMPLATE.replace('@MAINTENANCE@', name('MAINTENANCE'))
PTY_EOF = '\x04'
# The checkout's own setup modules run in a separate process: this test process
# has already imported the shared modules of the fixture profile.
HARNESS = r'''
import importlib.util, json, sys
from pathlib import Path
root = Path(sys.argv[1])
sys.path.insert(0, str(root / 'setup'))
import common
spec = importlib.util.spec_from_file_location('sandbox_setup', root / 'setup/setup.py')
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)
request = json.loads(sys.argv[2])
if request['op'] == 'defaults':
    print(json.dumps(common.defaults(Path(request['installation']))))
elif request['op'] == 'basic-refresh-failure':
    setup.SOURCE = Path(request['source'])
    def fail_refresh(value, previous, release, env, images, refresh, *args, **kwargs):
        assert refresh and previous and images['runtime']
        print('Injected refresh failure after selecting a candidate')
        raise SystemExit(19)
    setup.prepare_artifacts = fail_refresh
    # This PTY test isolates the questionnaire and apply path from the engine.
    setup.verify_socket = lambda *args: None
    setup.verify_engine = lambda *args: None
    setup.main(advanced=False)
elif request['op'] == 'basic':
    # Keep the questionnaire and release transaction while stubbing engine work.
    setup.verify_socket = lambda *args: None
    setup.verify_engine = lambda *args: None
    setup.reverify_toolchains = lambda *args: None
    if 'source' in request:
        setup.SOURCE = Path(request['source'])
    if 'ca_bundle' in request:
        setup.system_ca_bundle = lambda: request['ca_bundle']
    def prepare(value, previous, release, env, images, refresh, *args, **kwargs):
        assert refresh and images['runtime']
        if request.get('fail_refresh'):
            assert previous
            print('Injected refresh failure after selecting a candidate')
            raise SystemExit(19)
        value['proxy_image'] = 'a' * 64
    def smoke(value, release, selinux):
        assert common.load(release / 'setup.json') == value
        if request.get('fail_smoke'):
            raise setup.SetupError('synthetic candidate smoke failure')
    setup.prepare_artifacts = prepare
    setup.smoke = smoke
    setup.main(advanced=False)
else:
    value = request['value']
    install = Path(value['installation'])
    (install / 'releases').mkdir(mode=0o700, parents=True, exist_ok=True)
    release = install / 'releases' / request['name']
    release.mkdir(mode=0o700)
    setup.copy_inputs(release)
    common.save(release / 'setup.json', value)
    setup.activate(install, release, Path(value['command']))
    print(json.dumps(str(release)))
'''


class LauncherHarness:
    """setUp and fake-Podman helpers for tests that launch the checkout wrapper."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix=PROFILE.name + '-wrapper-',
                                              dir=os.environ.get('HULL_TEST_TMPDIR'))
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        podman = self.bin / 'podman'
        podman.write_text(FAKE)
        podman.chmod(0o755)
        self.project = self.base / 'parent with spaces' / 'my project'
        self.project.mkdir(parents=True)
        self.log = self.base / 'calls.jsonl'
        self.state = self.base / 'state'
        # The shared launcher tests cover the session container engine; these
        # checks start without it (always-start-session-engine, design D8).
        self.env = {'PATH': os.environ['PATH'], 'HOME': str(self.base / 'host-home'),
                    name('NETWORK'): 'unrestricted', name('MAINTENANCE'): '1',
                    name('ENGINE'): '0', 'FAKE_LABEL_HASH': build_inputs_hash(ROOT, PROFILE.install_files)}
        self.env.pop(PROFILE.config_dir_env, None)
        self.env.update(PATH=str(self.bin) + ':' + self.env['PATH'],
                        FAKE_LOG=str(self.log),
                        **{name('STATE_DIR'): str(self.state)})
        fstype = subprocess.run(['findmnt', '-n', '-o', 'FSTYPE', '-T', str(self.base)],
                                text=True, capture_output=True).stdout.strip()
        if fstype in ('virtiofs', 'drvfs', '9p', 'vboxsf', 'fuse.osxfs'):
            native_tmp = tempfile.TemporaryDirectory(prefix=PROFILE.name + '-native-')
            self.addCleanup(native_tmp.cleanup)
            native_base = Path(native_tmp.name)
            (native_base / 'cache').mkdir(mode=0o700)
            (native_base / 'state').mkdir(mode=0o700)
            self.env['XDG_CACHE_HOME'] = str(native_base / 'cache')
            self.env['XDG_STATE_HOME'] = str(native_base / 'state')
        self.library = self.base / 'host-home/.local/share/hull-toolchains'

    def run_wrapper(self, *args, cwd=None, caller_umask=-1, wrapper=None, **env):
        target = wrapper if wrapper is not None else getattr(self, 'wrapper', WRAPPER)
        return subprocess.run([str(target), *args], cwd=cwd or self.project,
                              env=self.env | env, input='input payload',
                              text=True, capture_output=True, timeout=25, umask=caller_umask)

    def calls(self):
        return [json.loads(s) for s in self.log.read_text().splitlines()] if self.log.exists() else []

    def create(self):
        return next(c for c in self.calls() if c[0] == 'create')

    def volumes(self):
        create = self.create()
        return [create[i + 1] for i, a in enumerate(create) if a == '--volume']

    def environment(self):
        create = self.create()
        return [create[i + 1] for i, a in enumerate(create) if a == '--env']


class SetupHarness:
    """setUp and synthetic setup helpers for the setup wrapper tests."""

    def setUp(self):
        parent = test_setting('TEST_TMPDIR') or test_setting('TEST_STATE_ROOT')
        if not parent:
            parent = '/home/node' if Path('/home/node').is_dir() else str(Path.home())
        self.tmp = tempfile.TemporaryDirectory(prefix='hull-setup-wrapper-', dir=parent)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.home = self.base / 'home'
        self.home.mkdir(mode=0o700)
        self.workspace = self.base / 'workspace with spaces'
        self.workspace.mkdir()
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.log = self.base / 'calls.jsonl'
        runtime = self.base / 'runtime'
        runtime.mkdir(mode=0o700)
        self.env = {'PATH': str(self.bin) + ':' + os.environ['PATH'], 'HOME': str(self.home),
                    'SETUP_TEST_LOG': str(self.log), 'XDG_RUNTIME_DIR': str(runtime)}
        fake = self.bin / 'podman'
        fake.write_text(FAKE_PODMAN)
        fake.chmod(0o700)
        install_fake_systemctl(self.bin)
        self.value = self.harness(op='defaults', installation=str(self.base / 'installed'))
        self.value.update(network='unrestricted', auth=PROVIDER_METHOD, endpoint='local',
                          command=str(self.bin / COMMAND))

    def harness(self, **request):
        result = subprocess.run([sys.executable, '-I', '-c', HARNESS, str(ROOT), json.dumps(request)],
                                env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def release(self, name='first'):
        """Install and activate a release of this checkout with the current preferences."""
        return Path(self.harness(op='release', name=name, value=self.value))

    def answers(self, **changes):
        value = self.value | changes
        result = [('Protected native installation directory', value['installation']),
                  ('Network mode', value['network'])]
        if value['network'] == 'mirror':
            result += [('Acknowledge that approved mirror upstreams', 'yes')]
        elif value['network'] == 'audited':
            result += [('Acknowledge that audited mode', 'yes')]
        if value['network'] in ('provider', 'audited', 'unrestricted') and PROFILE.auth:
            result += [('Authentication method', value['auth'])]
        result += [('State mode', 'isolated'), ('Private isolated state directory', str(self.base / 'state'))]
        if PROFILE.approval_bypass_env:
            result += [('Enable ' + PROFILE.display_name + ' permission bypass', 'no')]
        result += [('Use parent-directory worktree scope', 'no'), ('Agent memory limit', ''),
                   ('Agent CPU limit', ''), ('Agent process limit', ''), ('Session lifetime in seconds', ''),
                   ('Trust a host CA bundle', 'no'),
                   ('Managed launch command path', value['command']), ('Podman launch endpoint', value['endpoint'])]
        if value['network'] in ('mirror', 'audited', 'provider'):
            result += [('Private native egress runtime directory', str(self.base / 'egress'))]
        return result
