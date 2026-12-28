"""Manage operator-declared global local or LAN HTTP and HTTPS endpoints.

Endpoints live in one private host store shared by every project and wrapper:
``<host_root>/shared/local/endpoints.json`` when a Podman Machine host data
root is active, otherwise ``${XDG_DATA_HOME:-$HOME/.local/share}/hull-local/``.
The store lies outside every session-writable mount; setup and every launcher
refuse a writable state mount that overlaps it. Standard library only, Python 3.9.
"""

import argparse
import json
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (PROFILE, SetupError, host_sandbox_dir, host_verified_drvfs,  # noqa: E402
                    launcher_paths, private, same_or_inside, trusted, writable_mounts)
from mirrors import library_lock  # noqa: E402
from toolchains import saved_worktree_scope, write_atomic  # noqa: E402
import local_endpoints  # noqa: E402
from policy import PolicyError, canonical  # noqa: E402

STORE = 'hull-local'
FILENAME = 'endpoints.json'
SCHEMA = 1
MAX_FILE = local_endpoints.MAX_SNAPSHOT
USAGE = 'usage: --hull-local add <http|https>://<host>:<port> | list | remove <id> | help'
ID = local_endpoints.mirror_policy.ACL_ID
GENERAL_DISCLOSURE = (
    'A local endpoint is a two-way channel to everything the service on that host and port serves, '
    'from every project and wrapper on this machine.'
)
HTTP_DISCLOSURE = 'Plain http:// traffic is unencrypted and is not inspected beyond its request head.'
HTTPS_DISCLOSURE = (
    'A private or self-signed HTTPS certificate must be trusted through TRUST_HOST_CA; '
    'certificate verification is never skipped.'
)
SCHEME_DISCLOSURE = {'http': HTTP_DISCLOSURE, 'https': HTTPS_DISCLOSURE}


def store_path(env):
    host_root = host_sandbox_dir(env)
    if host_root is not None:
        return host_root / 'shared' / 'local'
    data = Path(env.get('XDG_DATA_HOME', ''))
    if not data.is_absolute():
        data = Path(env['HOME']) / '.local/share'
    return data / STORE


def store_file(store):
    return Path(store) / FILENAME


def outside_mounts(path, mounts, *, env=None):
    physical, links = launcher_paths(path)
    for candidate in (Path(os.path.abspath(path)), physical, *links):
        if any(same_or_inside(candidate, mount) or same_or_inside(mount, candidate) for mount in mounts):
            raise SetupError(f'Local endpoint store {candidate} overlaps a writable workspace or state mount.')
    for link in links:
        trusted(link, env=env)
    return physical


def open_store(env, mounts, *, create=False):
    store = store_path(env)
    if store.is_symlink():
        raise SetupError(f'Local endpoint store {store} must not be a symbolic link; '
                         'existing paths were not changed.')
    outside_mounts(store, mounts, env=env)
    return private(store, create=create, env=env)


def empty():
    return {'schema': SCHEMA, 'endpoints': []}


def load(store, env=None):
    """Read and validate the store file; a missing file is an empty store."""
    path = store_file(store)
    if path.is_symlink():
        raise SetupError(f'Local endpoint file {path} must not be a symbolic link.')
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return empty()
    with os.fdopen(descriptor, 'rb') as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise SetupError(f'Local endpoint file {path} must be a regular file with a single link.')
        if not host_verified_drvfs(path, env=env):
            if info.st_uid != os.getuid():
                raise SetupError(f'Local endpoint file {path} belongs to UID {info.st_uid}, not the calling user; '
                                 'existing permissions were not changed.')
            if info.st_mode & 0o077:
                raise SetupError(f'Local endpoint file {path} grants group/other access '
                                 f'(mode {info.st_mode & 0o777:o}); run chmod 600 {path}. '
                                 'Existing permissions were not changed.')
        data = handle.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise SetupError(f'Local endpoint file {path} exceeds its size limit.')
    try:
        return local_endpoints.snapshot(local_endpoints.decode(data, MAX_FILE))
    except PolicyError as error:
        raise SetupError(f'Local endpoint file {path} is invalid: {error}') from None


def write(store, value, env=None):
    """Atomically write a validated snapshot with mode 0600 under the store lock."""
    path = store_file(store)
    if path.is_symlink():
        raise SetupError(f'Local endpoint file {path} must not be a symbolic link.')
    snapshot = local_endpoints.snapshot(value)
    if not snapshot['endpoints']:
        path.unlink(missing_ok=True)
        return
    if os.path.lexists(path):
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode):
            raise SetupError(f'Local endpoint file {path} must be a regular file with a single link.')
    write_atomic(path, json.dumps(snapshot, indent=2) + '\n', mode=0o600)


def scheme_of(url):
    return url.split('://', 1)[0]


def authority_of(url):
    return url.split('://', 1)[1]


def disclosure_lines(schemes):
    lines = [GENERAL_DISCLOSURE]
    for scheme in ('http', 'https'):
        if scheme in schemes:
            lines.append(SCHEME_DISCLOSURE[scheme])
    return lines


def add(text, mounts, env):
    entry = local_endpoints.entry(text)
    url, scheme = entry['url'], scheme_of(entry['url'])
    print(f"Local endpoint {entry['id']} {url} admits {scheme} traffic to exactly that host and port:")
    for line in disclosure_lines((scheme,)):
        print('  ' + line)
    store = open_store(env, mounts, create=True)
    with library_lock(store, env=env):
        current = load(store, env=env)
        endpoints = current['endpoints']
        if any(item['url'] == url for item in endpoints):
            raise SetupError(f'Local endpoint {url} is already stored with ID {entry["id"]}.')
        other = next((item for item in endpoints if authority_of(item['url']) == authority_of(url)), None)
        if other is not None:
            raise SetupError(f'One host and port carries one scheme; {authority_of(url)} is already stored as '
                             f'{other["url"]}.')
        if len(endpoints) >= local_endpoints.MAX_ENDPOINTS:
            raise SetupError(f'The local endpoint store holds at most {local_endpoints.MAX_ENDPOINTS} endpoints; '
                             'remove one first.')
        write(store, {'schema': SCHEMA, 'endpoints': [*endpoints, entry]}, env=env)
    print(f"Added local endpoint {entry['id']} in {store}")
    print('It applies to the next mirror or provider launch; clients use it through the session proxy.')


def list_endpoints(mounts, env):
    store = open_store(env, mounts)
    print(f'Local endpoint store: {store}')
    if not store.is_dir():
        snapshot = empty()
    else:
        with library_lock(store, env=env):
            snapshot = load(store, env=env)
    entries = snapshot['endpoints']
    if not entries:
        print('No local endpoints are declared.')
        return
    for entry in entries:
        print(f"{entry['id']}\t{scheme_of(entry['url'])}\t{entry['url']}")
    schemes = {scheme_of(entry['url']) for entry in entries}
    for line in disclosure_lines(schemes):
        print(line)


def remove(identifier, mounts, env):
    if not ID.fullmatch(identifier):
        raise SetupError(USAGE)
    store = open_store(env, mounts)
    if not store.is_dir():
        raise SetupError(f'No local endpoint {identifier} is stored.')
    with library_lock(store, env=env):
        current = load(store, env=env)
        remaining = [entry for entry in current['endpoints'] if entry['id'] != identifier]
        if len(remaining) == len(current['endpoints']):
            raise SetupError(f'No local endpoint {identifier} is stored.')
        write(store, {'schema': SCHEMA, 'endpoints': remaining}, env=env)
    print(f'Removed local endpoint {identifier}')


def banner(snapshot):
    prefix = PROFILE.message_prefix
    entries = snapshot['endpoints']
    if not entries:
        print(prefix + 'local endpoints: none (declare one on the host with --hull-local add '
              '<http|https>://<host>:<port>)', file=sys.stderr)
        return
    print(prefix + f'local endpoints ({len(entries)}):', file=sys.stderr)
    print(prefix + '  ' + GENERAL_DISCLOSURE, file=sys.stderr)
    for entry in entries:
        scheme = scheme_of(entry['url'])
        print(prefix + f"  {entry['id']} {entry['url']}", file=sys.stderr)
        print(prefix + '  ' + SCHEME_DISCLOSURE.get(scheme, HTTPS_DISCLOSURE), file=sys.stderr)


def launch_command(operation, argv, env):
    parser = argparse.ArgumentParser(prog='local endpoint ' + operation, add_help=False)
    parser.add_argument('--writable', action='append', type=Path, default=[])
    args = parser.parse_args(argv)
    store = open_store(env, args.writable)
    if not store.is_dir():
        snapshot = empty()
    else:
        with library_lock(store, env=env):
            snapshot = load(store, env=env)
    if operation == 'count':
        print(len(snapshot['endpoints']))
        return 0
    banner(snapshot)
    sys.stdout.write(canonical(snapshot).decode('ascii'))
    return 0


def main(argv, env=None):
    env = os.environ if env is None else env
    if not argv:
        raise SetupError(USAGE)
    operation, *args = argv
    if operation in ('snapshot', 'count'):
        return launch_command(operation, args, env)
    mounts = writable_mounts(env, worktree=saved_worktree_scope())
    if operation == 'add' and len(args) == 1 and not args[0].startswith('-'):
        add(args[0], mounts, env)
    elif operation == 'list' and not args:
        list_endpoints(mounts, env)
    elif operation == 'remove' and len(args) == 1:
        remove(args[0], mounts, env)
    else:
        raise SetupError(USAGE)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (SetupError, PolicyError) as error:
        print(PROFILE.message_prefix + str(error), file=sys.stderr)
        sys.exit(1)
    except OSError as error:
        print(PROFILE.message_prefix + 'local endpoint store could not be accessed: ' + str(error.strerror),
              file=sys.stderr)
        sys.exit(1)
