#!/usr/bin/env python3
"""Render user-facing Markdown documentation from the monorepo's templates.

Usage:
  python3 -I tools/render_docs.py [--check]
  python3 -I tools/render_docs.py --target DIR [--templates DIR] [--check] [--help-only]

The templates live in ``docs/templates/`` of the monorepo and are never copied
into product trees. ``--check`` without a target renders every product's
documents in memory and writes nothing. ``--target DIR`` renders an assembled
product tree (a directory with ``agent/profile.json``), and ``--check`` with a
target compares the files on disk. ``--help-only`` renders only ``help/`` for
product trees and the fixture profiles under ``tests/fixtures/``.

The help templates ``docs/templates/help/<topic>.txt.tmpl`` render into the
``<target>/help/<topic>.txt`` files, which every launcher entry prints
unchanged. They carry no generated-file notice and use the static agent text
``<target>/agent/help.txt`` (LF, ASCII).
"""
import argparse
import importlib.util
import os
from pathlib import Path
import re
import sys
import tempfile

REFERENCE = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = 'docs/templates'
NOTES_FILE = 'agent/readme-notes.md'
SETUP_NOTES_FILE = 'agent/setup-notes.md'
SETUP_NOTES_SLOTS = ('intro', 'preparation', 'readiness')
PRODUCT_ONLY_TEMPLATES = ('setup.md.tmpl',)
SETUP_MARKER_RE = re.compile(r'^<!--\s*setup-notes:\s*([a-z0-9-]+)\s*-->$')
HELP_TEMPLATE_DIR = 'docs/templates/help'
HELP_DIR = 'help'
HELP_TEXT_FILE = 'agent/help.txt'
HELP_TEMPLATE_RE = re.compile(r'^[a-z][a-z0-9-]*\.txt\.tmpl$')
TEMPLATE_NAME_RE = re.compile(r'^(?:README|[a-z0-9][a-z0-9-]*)\.md\.tmpl$')
# Matches {{TOKEN}} placeholders while ignoring Podman Go templates such as {{.Id}}.
PLACEHOLDER_RE = re.compile(r'\{\{(?!\.)([^}\r\n]+)\}\}')
UNCLOSED_RE = re.compile(r'\{\{(?!\.)')
MULTI_BLANK_RE = re.compile(r'\n{3,}')
HTTPS_URL_RE = re.compile(r'https://([A-Za-z0-9.-]+)(?::[0-9]+)?/')
COMMON_BUILD_HOSTS = ('docker.io', 'quay.io', 'deb.debian.org', 'cdn.alpinelinux.org', 'registry.npmjs.org')
_AGENT_PROFILE = None


def _assembler():
    path = REFERENCE / 'tools/assemble.py'
    spec = importlib.util.spec_from_file_location('_render_docs_assemble', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _agent_profile():
    global _AGENT_PROFILE
    if _AGENT_PROFILE is not None:
        return _AGENT_PROFILE
    # Load under a private module name so importing tools/render_docs.py in a
    # test process never caches REAL_ROOT's agent_profile ahead of sandbox_profile.py.
    if 'agent_profile' in sys.modules:
        _AGENT_PROFILE = sys.modules['agent_profile']
        return _AGENT_PROFILE
    path = REFERENCE / 'network/agent_profile.py'
    spec = importlib.util.spec_from_file_location('_render_docs_agent_profile', path)
    module = importlib.util.module_from_spec(spec)
    before = list(sys.path)
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = before
    _AGENT_PROFILE = module
    return module


class RenderError(Exception):
    pass


def output_path(template_name):
    if not TEMPLATE_NAME_RE.fullmatch(template_name):
        raise RenderError(f'unsupported template name: {template_name}')
    stem = template_name[:-len('.tmpl')]
    return 'README.md' if stem == 'README.md' else 'docs/' + stem


def load_templates_from_dir(root):
    directory = Path(root) / TEMPLATE_DIR
    if not directory.is_dir():
        raise RenderError(f'missing template directory: {directory}')
    templates = {}
    for path in sorted(directory.iterdir()):
        if not path.is_file() or not path.name.endswith('.md.tmpl'):
            continue
        raw = path.read_bytes()
        if b'\r' in raw:
            raise RenderError(f'{TEMPLATE_DIR}/{path.name}: carriage return byte found; use LF line endings')
        templates[path.name] = raw.decode('utf-8')
    if not templates:
        raise RenderError(f'no *.md.tmpl files found in {directory}')
    return templates


def load_help_templates(root):
    directory = Path(root) / HELP_TEMPLATE_DIR
    if not directory.is_dir():
        raise RenderError(f'missing help template directory: {directory}')
    templates = {}
    for path in sorted(directory.iterdir()):
        if not path.is_file() or not path.name.endswith('.txt.tmpl'):
            continue
        if not HELP_TEMPLATE_RE.fullmatch(path.name):
            raise RenderError(f'unsupported help template name: {path.name}')
        raw = path.read_bytes()
        if b'\r' in raw:
            raise RenderError(f'{HELP_TEMPLATE_DIR}/{path.name}: carriage return byte found; use LF line endings')
        if not raw.isascii():
            raise RenderError(f'{HELP_TEMPLATE_DIR}/{path.name}: non-ASCII byte found; help text is ASCII')
        templates[path.name] = raw.decode('ascii')
    if not templates:
        raise RenderError(f'no *.txt.tmpl files found in {directory}')
    return templates


def help_output_path(template_name):
    return f'{HELP_DIR}/{template_name[:-len(".txt.tmpl")]}.txt'


def _help_network(profile):
    prefix = profile.env_prefix
    disclosure = (
        '  Audited mode admits public HTTPS on port 443 and can send data to any public\n'
        '  service there; the proxy records only destination, port, timing, outcome and\n'
        '  byte counts, never inspects tunnel contents, and --hull-netlog --summary\n'
        '  reviews the traffic afterwards.\n'
    )
    if profile.auth:
        return (f'  {prefix}_NETWORK offline, mirror, audited, provider (default when unset or empty), or\n'
                '                           unrestricted (emergency fallback; no guard, proxy or log)\n'
                + disclosure)
    return (f'  {prefix}_NETWORK offline (default when unset or empty), mirror, audited or\n'
            '                           unrestricted (emergency fallback; no guard, proxy or log);\n'
            '                           provider is unavailable: the profile declares no\n'
            '                           authentication method\n' + disclosure)


def _help_provider(profile):
    prefix = profile.env_prefix
    if not profile.auth:
        return (f'  {prefix}_NETWORK_RUNTIME_DIR private native directory at its host path\n'
                f'  {prefix}_EGRESS_IMAGE    immutable proxy image ID or registry digest\n\n')
    lines = [
        f'  {prefix}_NETWORK_PROFILE protected provider policy profile name',
        f'  {prefix}_NETWORK_POLICY  absolute operator policy JSON path',
        f'  {prefix}_NETWORK_RUNTIME_DIR private native directory at its host path',
        f'  {prefix}_EGRESS_IMAGE    immutable proxy image ID or registry digest',
        '',
        'Provider mode connects the harness to approved hosts for remote inference.',
        'Offline and mirror modes cannot reach a hosted model. Allowed hosts:',
    ]
    for item in sorted(profile.auth.values(), key=lambda value: value['policy_profile']):
        lines.append(f'  {item["policy_profile"]}: ' + ', '.join(item['hosts']))
    return '\n'.join(lines) + '\n'


def _help_tokens(profile, agent_help):
    tokens = _tokens(profile, 'help')
    agent_text = agent_help.rstrip('\n')
    tokens.update({
        'DEFAULT_MODE': profile.default_mode,
        'HELP_NETWORK': _help_network(profile),
        'HELP_PROVIDER': _help_provider(profile),
        'HELP_AGENT': agent_text + '\n' if agent_text else '',
    })
    return tokens


def render_help(help_templates, profile, *, agent_help='', **_ignored):
    """Render {template_name: text} -> {relative_output_path: rendered_text} for the help files."""
    check_agent_help(agent_help)
    tokens = _help_tokens(profile, agent_help)
    return {help_output_path(name): render_template(name, text, tokens)
            for name, text in sorted(help_templates.items())}


def check_agent_help(text):
    if '\r' in text:
        raise RenderError(f'{HELP_TEXT_FILE}: carriage return found; use LF line endings')
    if not text.isascii():
        raise RenderError(f'{HELP_TEXT_FILE}: non-ASCII character found; help text is ASCII')


def _harness_name(profile):
    return profile.harness['name'] if profile.harness else profile.display_name


def _harness_description(profile):
    """The tagline under the title: what the product launches."""
    if profile.harness:
        return f'Hardened Unprivileged Landlock Launcher for {profile.harness["name"]}.'
    return 'Hardened Unprivileged Landlock Launcher: the reference shell and source of the shared hull components.'


def _affiliation_notice(profile):
    """The non-affiliation notice of a wrapper that runs a third-party harness; empty for the reference."""
    if not profile.harness:
        return ''
    return (f'> `{profile.name}` is an independent project and is not affiliated with or endorsed by '
            f'{profile.harness["vendor"]} or its affiliates. {profile.harness["name"]} is named only to identify '
            'the software this launcher runs.')


def _hero_summary(profile):
    if profile.command == 'bash':
        return (
            f'`{profile.name}` opens a Bash shell inside a read-only, rootless Podman container '
            'with offline-by-default networking (Landlock + seccomp), local qualification, resource '
            'budgets, a shared host toolchain library, optional dependency mirroring, and a private '
            'container engine for container-based tests.'
        )
    return (
        f'`{profile.name}` runs `{profile.command}` ({_harness_name(profile)}) inside a read-only, '
        'rootless Podman container with restricted networking (Landlock + seccomp), local '
        'qualification, resource budgets, a shared host toolchain library, optional dependency '
        'mirroring, and a private container engine for container-based tests.'
    )


def _everyday_usage_table(profile):
    name = profile.name
    ps1 = name + '.ps1'
    is_shell = profile.command == 'bash'
    shell_cmd = f"`{name} -c 'git status'`" if is_shell else f"`{name} --hull-shell -c 'git status'`"
    rows = [
        '| Task | Command |',
        '| --- | --- |',
        f'| Start an interactive session in the current project | `{name}` |',
        f'| Run a command in the container shell | {shell_cmd} |',
        f'| Work inside a Git worktree (mounts parent directory) | `{name} --hull-git-worktree` |',
        f'| Add or list host toolchains | `{name} --hull-toolchain add <recipe.json>` / `list` |',
        f'| Add or list dependency mirror profiles | `{name} --hull-mirror add <profile.json>` / `list` |',
        f'| Grant this project read-only web access, a tunnel grant or a local endpoint | `{name} --hull-acl add <rule>` / `add --tunnel <host>` / `list` / `remove <id>`; `{name} --hull-local add <http\\|https>://<host>:<port>` / `list` / `remove <id>` |',
        f'| Show the session traffic log | `{name} --hull-netlog [--follow \\| --denied \\| --summary] [--session <n>] [--json]` |',
        f'| Inspect or prune guest cache and scratch | `{name} --hull-cache list` / `prune <targets...>` |',
        f'| Run basic setup or refresh after an update | `{name} --hull-setup` (Windows: `.\\{ps1} --hull-install`) |',
        f'| Choose networking, paths and other setup options | `{name} --hull-advanced-setup` |',
        f'| Show the installed product version | `{name} --hull-version` |',
        f'| Show all options and environment variables | `{name} --hull-help` |',
        f'| Show the subcommands of a management command | `{name} --hull-toolchain help` (also `--hull-mirror`, `--hull-acl`, `--hull-local`, `--hull-netlog`, `--hull-cache`) |',
    ]
    return '\n'.join(rows)


def _auth_how(profile, item):
    parts = []
    if 'login_args' in item:
        args = item['login_args']
        if args:
            parts.append(f"`{profile.name} {' '.join(args)}`")
        else:
            parts.append('interactive sign-in inside the session')
    if 'credential_env' in item:
        var = item['credential_env']
        parts.append(f'export `{var}` (Windows: `$env:{var}`)')
    return '; '.join(parts) if parts else item['description']


def _network_and_auth_section(profile):
    prefix = profile.env_prefix
    if not profile.auth:
        lines = [
            f'| `{prefix}_NETWORK` | Behavior |',
            '| --- | --- |',
            '| `offline` *(default)* | No external network (`--network=none` + Landlock/seccomp guard); loopback only |',
            '| `mirror` | Restricted read-only access to operator-approved dependency mirrors ([docs/mirrors.md](docs/mirrors.md)) |',
            '| `audited` | Confined public HTTPS on port 443 only, recorded but not inspected; mirrors and local endpoints also apply ([docs/network-contract.md](docs/network-contract.md)) |',
            '| `unrestricted` | Emergency fallback: explicit ordinary runtime networking with no guard, proxy or traffic log (same capability drop and resource budgets) |',
            '',
            'Sessions are **offline by default** and never fall back to `unrestricted` automatically. '
            '`audited` can send data to any public HTTPS service on port 443; the proxy records only '
            'destination, port, timing, outcome and byte counts, never inspects tunnel contents, and '
            '`--hull-netlog --summary` reviews the traffic afterwards. `provider` mode is not offered '
            'because this reference shell declares no authentication method. Each agent wrapper lists '
            'its own approved provider hosts.',
        ]
        return '\n'.join(lines)

    lines = [
        f'| `{prefix}_NETWORK` | Behavior |',
        '| --- | --- |',
        '| `provider` *(setup default)* | Restricted CONNECT proxy to the selected auth profile hosts + optional `/mirror/` |',
        '| `offline` | No external network (`--network=none` + Landlock/seccomp guard); loopback only |',
        '| `mirror` | Restricted read-only access to operator-approved dependency mirrors without provider access |',
        '| `audited` | Confined public HTTPS on port 443 only, recorded but not inspected; approves any public HTTPS destination, plus mirrors and local endpoints |',
        '| `unrestricted` | Emergency fallback: explicit ordinary runtime networking with no guard, proxy or traffic log (same capability drop and resource budgets) |',
        '',
        'Restricted modes never fall back to `unrestricted` automatically. `audited` can send data to '
        'any public HTTPS service on port 443; the proxy records only destination, port, timing, outcome '
        'and byte counts, never inspects tunnel contents, and `--hull-netlog --summary` reviews the '
        'traffic afterwards.',
        '',
        '### Authentication & allowed provider hosts',
        '',
        '| Method | How to authenticate | Allowed hosts |',
        '| --- | --- | --- |',
    ]
    for method, item in profile.auth.items():
        hosts = ', '.join(f'`{host}`' for host in item['hosts'])
        lines.append(f'| `{method}` | {_auth_how(profile, item)} | {hosts} |')
    lines += [
        '',
        'Remote inference sends prompts and selected context to the configured provider. '
        'Offline and mirror modes cannot reach a hosted model; audited reaches only public HTTPS '
        'through the recorded proxy. '
        'See the [network contract](docs/network-contract.md#remote-inference-and-data-confidentiality).',
    ]
    return '\n'.join(lines)


def _restricted_modes(profile):
    return ('`offline`, `mirror`, `audited`, or `provider`' if profile.auth
            else '`offline`, `mirror`, or `audited`')


def _direct_launch_section(profile):
    prefix = profile.env_prefix
    wrapper = profile.wrapper
    if not profile.auth:
        intro = (
            f'With `{prefix}_NETWORK` unset or empty, `{wrapper}` selects `offline` mode, which '
            'requires a protected installation; invoking it directly from an assembled product tree or '
            'extracted release archive stops with setup guidance before querying Podman or creating state.'
        )
    else:
        intro = (
            f'With `{prefix}_NETWORK` unset or empty, a direct invocation of `{wrapper}` exits with '
            'setup guidance before querying Podman or creating state; use the managed command '
            f'`{profile.name}` created by `--hull-setup` for everyday launches.'
        )
    modes = _restricted_modes(profile)
    return '\n'.join([
        intro,
        '',
        'Operators who want an explicit direct launch from an assembled product tree or extracted release '
        'archive can select `unrestricted` '
        'networking as the emergency fallback, with no guard, proxy or traffic log (image builds still '
        'require separate maintenance consent with '
        f'`{prefix}_MAINTENANCE=1`; mode selection alone does not establish restricted readiness):',
        '',
        '```bash',
        f'{prefix}_NETWORK=unrestricted {prefix}_MAINTENANCE=1 ./{wrapper} --hull-build',
        f'{prefix}_NETWORK=unrestricted ./{wrapper}',
        '```',
        '',
        f'Direct {modes} launches require a protected installation '
        'outside writable workspaces and a current local qualification report (`--hull-qualify`).',
    ])


def _worktree_shell_example(profile):
    name = profile.name
    if profile.command == 'bash':
        second = f"{name} --hull-git-worktree -c 'git status'"
    else:
        second = f'{name} --hull-git-worktree --hull-shell'
    return '\n'.join([
        '```bash',
        'cd /path/to/root/main',
        f'{name} --hull-git-worktree',
        second,
        '```',
    ])


def _state_and_approval_details(profile):
    lines = [
        f'- **Shared state (default):** `~/{profile.config_home}` (override with `{profile.config_dir_env}`) '
        f'is mounted read/write at `{profile.home}/{profile.config_home}`. '
        + (
            'Additional shared directories: '
            + ', '.join(f'`~/{item}` (`{profile.home}/{item}`)' for item in profile.shared_dirs)
            + (' — required to be caller-owned and private (`0700`).' if profile.private_shared_dirs else '.')
            if profile.shared_dirs
            else 'No additional host shared directories are mounted.'
        ),
        f'- **Ephemeral home, guest scratch & tmpfs:** in shared and read-only state modes, the rest of `{profile.home}` '
        'is backed by a fresh per-session native Linux guest scratch directory (removed on exit and crash-reconciled); '
        '`/tmp` (128 MiB), `/run` (32 MiB), and `/var/tmp` (64 MiB) remain bounded RAM-backed `tmpfs` mounts. '
        + (
            '`/tmp` and the ephemeral home allow execution for native runtime components, while `/var/tmp` and `/run` remain `noexec`.'
            if profile.exec_tmp
            else '`/tmp`, `/var/tmp`, `/run`, and the ephemeral home all use `nosuid,nodev,noexec`.'
        ),
    ]
    if profile.cache_dirs:
        lines.append(
            '- **Profile guest cache directories:** '
            + ', '.join(
                f'`{profile.home}/{item["path"]}` (`{"exec" if item["exec"] else "noexec"}`)'
                for item in profile.cache_dirs
            )
            + ' — isolated per project and state scope on native Linux guest storage (substituted with scratch under '
            f'`{profile.env("READONLY_STATE")}=1`).'
        )
    if profile.scratch_dirs:
        lines.append(
            '- **Profile guest scratch directories:** '
            + ', '.join(f'`{profile.home}/{item}` (`noexec`)' for item in profile.scratch_dirs)
            + ' — ephemeral per-session native Linux guest scratch removed on exit.'
        )
    if profile.approval_bypass_env:
        lines.append(
            f'- **Application approval bypass:** `{profile.approval_bypass_env}` reaches only '
            f'`{profile.command}` and can relax at most the application\'s own approval prompts where it has them; '
            'it never relaxes capabilities, mounts, budgets or network restrictions.'
        )
    else:
        lines.append(
            '- **No application approval bypass:** the shell profile has no approval-bypass variable.'
        )
    return '\n'.join(lines)


def _windows_forwarded_env(profile):
    details = []
    if profile.credential_envs:
        names = ', '.join(f'`{name}`' for name in profile.credential_envs)
        details.append(f'declared credential variables ({names})')
    if profile.forwarded_env_names:
        names = ', '.join(f'`{name}`' for name in profile.forwarded_env_names)
        details.append(f'exact application variables ({names})')
    if profile.forwarded_env_prefixes:
        prefixes = ', '.join(f'`{name}`' for name in profile.forwarded_env_prefixes)
        details.append(f'application variable prefixes ({prefixes})')
    if profile.approval_bypass_env:
        details.append(f'the approval-bypass variable `{profile.approval_bypass_env}`')
    if not details:
        return 'This profile declares no credential, additional application forwarding, or approval-bypass variables.'
    return 'The entry also forwards ' + '; '.join(details) + ' when set in PowerShell.'


def _contracts_footer(validation_record):
    links = [
        '[Setup reference](docs/setup.md)',
        '[Network contract](docs/network-contract.md)',
        f'[Validation record]({validation_record})',
    ]
    return '**Contracts & maintainers:** ' + ' · '.join(links)


def _validation_tokens(profile, template_name):
    """Token values for the validation record index link and label of a product."""
    label = 'docs/validation/README.md'
    path = label if template_name in ('README.md.tmpl', 'help') else 'validation/README.md'
    return {'VALIDATION_RECORD': path, 'VALIDATION_RECORD_LABEL': label}


def _build_https_hosts(profile):
    """Return common and product-artifact HTTPS hosts used during preparation."""
    hosts = list(COMMON_BUILD_HOSTS)
    fragment = REFERENCE / 'products' / profile.name / 'Containerfile.agent'
    if fragment.is_file():
        source = fragment.read_text(encoding='utf-8')
        for line in source.splitlines():
            if line.lstrip().startswith('#'):
                continue
            for match in HTTPS_URL_RE.finditer(line):
                host = match[1].lower()
                if host not in hosts:
                    hosts.append(host)
        if re.search(r'(?m)^(?!\s*#).*\bpip\s+install\b', source):
            for host in ('pypi.org', 'files.pythonhosted.org'):
                if host not in hosts:
                    hosts.append(host)
    return ', '.join(f'`{host}`' for host in hosts)


def _tokens(profile, template_name, *, notes='', **_ignored):
    ps1 = profile.name + '.ps1'
    is_shell = profile.command == 'bash'
    notes_file = SETUP_NOTES_FILE if template_name in PRODUCT_ONLY_TEMPLATES else NOTES_FILE
    notice = (f'<!-- Generated from docs/templates/{template_name} via tools/render_docs.py. '
              f'Edit the template or {notes_file}, then rerun tools/render_docs.py. -->')
    validation = _validation_tokens(profile, template_name)
    return {
        'GENERATED_NOTICE': notice,
        'NAME': profile.name,
        'TITLE': profile.name,
        'HARNESS_DESCRIPTION': _harness_description(profile),
        'AFFILIATION_NOTICE': _affiliation_notice(profile),
        'DISPLAY_NAME': profile.display_name,
        'WRAPPER_SH': profile.wrapper,
        'WRAPPER_PS1': ps1,
        'ENV_PREFIX': profile.env_prefix,
        'AGENT_IMAGE': profile.images['agent'],
        'PROXY_IMAGE': profile.images['proxy'],
        'TOOLCHAIN_IMAGE': profile.images['toolchain'],
        'ENGINE_IMAGE': profile.images['engine'],
        'STATE_NAME': profile.state_name,
        'NATIVE_HOME': profile.home,
        'NATIVE_COMMAND': profile.command,
        'CONFIG_DIR_ENV': profile.config_dir_env,
        'CONFIG_HOME': profile.config_home,
        'SESSION_NOUN': 'shell' if is_shell else profile.display_name,
        'SHELL_CMD_EXAMPLE': f"{profile.name} -c 'git status'" if is_shell else f"{profile.name} --hull-shell -c 'git status'",
        'SHELL_PS1_EXAMPLE': f".\\{ps1} -c 'git status'" if is_shell else f".\\{ps1} --hull-shell -c 'git status'",
        'HERO_SUMMARY': _hero_summary(profile),
        'EVERYDAY_USAGE_TABLE': _everyday_usage_table(profile),
        'NETWORK_AND_AUTH_SECTION': _network_and_auth_section(profile),
        'AGENT_NOTES': notes.strip(),
        'DIRECT_LAUNCH_SECTION': _direct_launch_section(profile),
        'RESTRICTED_MODES': _restricted_modes(profile),
        'BUILD_HTTPS_HOSTS': _build_https_hosts(profile),
        'WORKTREE_SHELL_EXAMPLE': _worktree_shell_example(profile),
        'STATE_AND_APPROVAL_DETAILS': _state_and_approval_details(profile),
        'WINDOWS_FORWARDED_ENV': _windows_forwarded_env(profile),
        'CONTRACTS_FOOTER': _contracts_footer(validation['VALIDATION_RECORD']),
        'VALIDATION_RECORD': validation['VALIDATION_RECORD'],
        'VALIDATION_RECORD_LABEL': validation['VALIDATION_RECORD_LABEL'],
    }


def render_template(template_name, text, tokens):
    if '\r' in text:
        raise RenderError(f'{template_name}: carriage return found in template')

    def replace(match):
        key = match.group(1)
        if key not in tokens:
            raise RenderError(f'{template_name}: unknown placeholder {{{{{key}}}}}')
        return tokens[key]

    rendered = PLACEHOLDER_RE.sub(replace, text)
    # Check only template-originated stray '{{' (skipping substituted content? Verify overall has no unclosed/unresolved).
    # Verify any remaining '{{' in the rendered output is a Podman Go template ({{.Field}}).
    leftover = PLACEHOLDER_RE.search(rendered)
    if leftover:
        raise RenderError(f'{template_name}: unresolved placeholder {leftover.group(0)}')
    unclosed = UNCLOSED_RE.search(rendered)
    if unclosed:
        raise RenderError(f'{template_name}: malformed placeholder near {rendered[unclosed.start():unclosed.start() + 24]!r}')
    rendered = MULTI_BLANK_RE.sub('\n\n', rendered).rstrip('\n') + '\n'
    return rendered


def parse_setup_notes(text):
    """Parse agent/setup-notes.md slots, refusing text outside a slot, unknown or repeated slots."""
    if '\r' in text:
        raise RenderError(f'{SETUP_NOTES_FILE}: carriage return found; use LF line endings')
    slots = {slot: [] for slot in SETUP_NOTES_SLOTS}
    current = None
    seen = set()
    for line in text.splitlines():
        marker = SETUP_MARKER_RE.fullmatch(line.strip())
        if marker:
            slot = marker.group(1)
            if slot not in SETUP_NOTES_SLOTS:
                raise RenderError(f'{SETUP_NOTES_FILE}: unknown setup-notes slot {slot!r}')
            if slot in seen:
                raise RenderError(f'{SETUP_NOTES_FILE}: repeated setup-notes slot {slot!r}')
            seen.add(slot)
            current = slot
            continue
        if 'setup-notes:' in line:
            raise RenderError(f'{SETUP_NOTES_FILE}: invalid setup-notes marker: {line.strip()!r}')
        if current is None:
            if line.strip():
                raise RenderError(f'{SETUP_NOTES_FILE}: text before the first setup-notes slot')
        else:
            slots[current].append(line)
    return {slot: '\n'.join(lines).strip('\n') for slot, lines in slots.items()}


SETUP_TAIL = """For the destinations allowed by each profile, see the README. Scripts that drive
the setup prompts should omit the former provider acknowledgement answer.
Both setup commands reuse the first mirror acknowledgement in the protected
installation. Approved dependency upstreams can observe request paths and timing."""


def _method_list(profile):
    return ', '.join(f'`{name}`' for name in profile.auth)


def _setup_auth_methods(profile):
    methods = _method_list(profile)
    default = next(iter(profile.auth))
    if len(profile.auth) == 1:
        selection = (
            f'Basic setup selects the only declared authentication method `{default}` automatically\n'
            'and does not prompt for a method. On rerun it keeps that method when compatible.\n'
            f'`--hull-advanced-setup` confirms `{default}` as the default when no compatible saved\n'
            'method exists.\n')
    elif profile.prompt_for_provider:
        selection = (
            f'Basic setup prompts for one of the declared authentication methods ({methods}).\n'
            'A fresh install requires an explicit choice. On rerun, Enter keeps a compatible method\n'
            'from the active release or restored desktop preferences. `--hull-advanced-setup` offers\n'
            f'the same methods with `{default}` as the fresh-install default.\n')
    else:
        selection = (
            f'Basic setup selects the default authentication method `{default}` automatically\n'
            'on a fresh install and keeps a compatible saved method on rerun; it does not prompt\n'
            f'for a method. `--hull-advanced-setup` offers the declared methods ({methods}) with\n'
            f'`{default}` as the fresh-install default.\n')
    return (selection +
            'The selected method determines the protected provider policy and credential\n'
            'instructions. Setup saves the method when it activates the release and never asks\n'
            'for an API key.')


def _setup_tokens(profile, slots):
    """Tokens for docs/templates/setup.md.tmpl, computed from the product profile."""
    tokens = {f'SETUP_NOTES_{slot.upper()}': slots.get(slot, '') for slot in SETUP_NOTES_SLOTS}
    tokens['SETUP_SESSION_ARGS'] = (" -c 'git status'" if profile.command == 'bash'
                                    else " --hull-shell -c 'git status'")
    methods = _method_list(profile)
    network_env = profile.env('NETWORK')
    bypass = profile.approval_bypass_env
    if profile.command == 'bash':
        tokens['SETUP_SMOKE_CHECK'] = 'It checks the `bash` shell;'
    else:
        tokens['SETUP_SMOKE_CHECK'] = f'It checks the `{profile.command}` executable;'
    tokens['SETUP_APPROVAL_BYPASS'] = (
        f'Basic setup enables `{bypass}` for this profile.' if bypass
        else 'Approval bypass is not applicable: this profile declares no bypass variable.')
    if profile.auth:
        tokens['SETUP_BASIC_DEFAULTS'] = (
            'Basic setup selects `provider` with the authentication methods this profile\n'
            f'declares ({methods}). The setup plan names the provider profile used for remote inference.\n'
            + SETUP_TAIL)
        tokens['SETUP_AUTH_METHODS'] = _setup_auth_methods(profile)
        tokens['SETUP_ADVANCED_DEFAULTS'] = (
            'Run `--hull-advanced-setup` to choose networking, authentication, state,\n'
            'workspace scope, installation paths, Podman endpoint, permission bypass where\n'
            'supported, CA settings, session lifetime and maintenance. Fresh advanced setup\n'
            f'proposes `provider` with the declared authentication methods ({methods}).\n'
            'Advanced setup offers the saved settings on rerun.')
        tokens['SETUP_DEFAULT_MODE_LAUNCH'] = (
            'A managed launch uses the saved mode unless an explicit environment override\n'
            f'takes precedence. A direct invocation with `{network_env}` unset\n'
            'or empty, or a managed invocation with an explicit empty override, selects\n'
            '`provider`. Provider launches need a protected installation and a declared\n'
            'authentication method; offline and mirror modes cannot reach the hosted model.')
        tokens['SETUP_PROVIDER_SUPPORT'] = (
            "Setup and qualification accept provider mode for this profile's declared\n"
            f'authentication methods ({methods}) before any image, proxy or container operation.')
        tokens['SETUP_SHARED_STATE_RULES'] = (
            'The configuration directory, or the isolated state directory, must belong to\n'
            'the caller, permit read/write/traverse access and deny all group/other\n'
            "permissions. Whether shared directories (the profile's `native.shared_dirs`;\n"
            f'this profile declares {", ".join(chr(96) + path + chr(96) for path in profile.shared_dirs) or "none"}) '
            'must also be private depends on the optional\n'
            "profile field `native.private_shared_dirs`:\n\n"
            '- `false`: shared directories are created privately when missing and must be\n'
            '  accessible. Existing modes are kept.\n'
            '- `true`: the wrapper refuses non-private shared directories. Setup then checks\n'
            '  them the same way as the configuration directory, before any image work.\n\n'
            f"This profile's `native.private_shared_dirs` is `{'true' if profile.private_shared_dirs else 'false'}`.")
        tokens['SETUP_WINDOWS_AUTH'] = (
            'In this wrapper, the pending authentication steps are for PowerShell too:\n\n'
            f'- a login that the user postpones is `{profile.name}.ps1` followed by the login\n'
            f'  arguments the method declares, for example `{profile.name}.ps1` with those\n'
            f'  arguments, or `{profile.name}.ps1` alone for an interactive sign-in;\n'
            "- for an API key method, setup prints instructions to set `$env:<KEY> = '...'` in\n"
            f'  PowerShell before `{profile.name}.ps1`; it never prompts for or stores the key.\n'
            '  The entry forwards each declared credential variable by name.')
        tokens['SETUP_READINESS_TABLE'] = (
            '| Result | Meaning |\n| --- | --- |\n'
            '| `Sandbox: ready`, authentication pending | Installation and smoke passed; login or '
            'credential configuration still needs user action. Setup returns zero. |\n'
            '| `Sandbox: ready`, authentication verified | The selected login exited successfully; '
            'no model request was tested. |\n'
            '| setup incomplete | A prerequisite/preparation/smoke step failed. Setup returns nonzero '
            'and leaves the last activated release selected. |')
        tokens['SETUP_AUTH_ASSISTANCE'] = (
            f'This profile declares the authentication methods {methods}. Setup adds login assistance\n'
            'and a separate authentication status here. Setup never prompts for or stores API keys;\n'
            'it only prints instructions for supplying declared credential variables at launch.\n'
            'Setup performs no model request.')
    else:
        tokens['SETUP_BASIC_DEFAULTS'] = (
            'Basic setup selects `mirror` for this profile, which declares no authentication\n'
            'methods and cannot enter provider mode. Provider mode is unavailable, so the setup\n'
            'plan names no provider profile.\n' + SETUP_TAIL)
        tokens['SETUP_AUTH_METHODS'] = (
            'Authentication methods are not applicable: this profile declares none, so\n'
            'setup does not ask for a method and never asks for an API key.')
        tokens['SETUP_ADVANCED_DEFAULTS'] = (
            'Run `--hull-advanced-setup` to choose networking, authentication, state,\n'
            'workspace scope, installation paths, Podman endpoint, permission bypass where\n'
            'supported, CA settings, session lifetime and maintenance. Fresh advanced setup\n'
            'proposes `offline` because this profile declares no authentication methods.\n'
            'Advanced setup offers the saved settings on rerun.')
        tokens['SETUP_DEFAULT_MODE_LAUNCH'] = (
            'A managed launch uses the saved mode unless an explicit environment override\n'
            f'takes precedence. A direct invocation with `{network_env}` unset\n'
            'or empty, or a managed invocation with an explicit empty override, selects\n'
            '`offline`. Offline launches need a protected installation and have no external\n'
            'network access.')
        tokens['SETUP_PROVIDER_SUPPORT'] = (
            'Setup and qualification refuse provider mode for this profile before any\n'
            'image, proxy or container operation because it declares no authentication methods.')
        declared = ', '.join(f'`{path}`' for path in profile.shared_dirs) or 'none'
        tokens['SETUP_SHARED_STATE_RULES'] = (
            'The configuration directory, or the isolated state directory, must belong to\n'
            'the caller, permit read/write/traverse access and deny all group/other\n'
            "permissions. Whether shared directories (the profile's `native.shared_dirs`;\n"
            f'this profile declares {declared}) must also be private depends on the optional\n'
            "profile field `native.private_shared_dirs`:\n\n"
            '- `false`: shared directories are created privately when missing and must be\n'
            '  accessible. Existing modes are kept.\n'
            '- `true`: the wrapper refuses non-private shared directories. Setup then checks\n'
            '  them the same way as the configuration directory, before any image work.\n\n'
            f"This profile's `native.private_shared_dirs` is `{'true' if profile.private_shared_dirs else 'false'}`.")
        tokens['SETUP_WINDOWS_AUTH'] = (
            'Authentication steps are not applicable for PowerShell: this profile declares\n'
            'no authentication methods and needs no login or API key.')
        tokens['SETUP_READINESS_TABLE'] = (
            '| Result | Meaning |\n| --- | --- |\n'
            '| `Sandbox: ready`, authentication not applicable | Installation and smoke passed. '
            'This profile declares no authentication methods. |\n'
            '| setup incomplete | A prerequisite/preparation/smoke step failed. Setup returns nonzero '
            'and leaves the last activated release selected. |')
        tokens['SETUP_AUTH_ASSISTANCE'] = (
            'Login assistance is not applicable: this profile declares no authentication\n'
            'methods and never asks for a login or a key.')
    return tokens


def render_all(templates, profile, *, notes='', setup_guide=True, setup_notes='', **_ignored):
    """Render {template_name: text} -> {relative_output_path: rendered_text}."""
    if '\r' in notes:
        raise RenderError(f'{NOTES_FILE}: carriage return found; use LF line endings')
    slots = parse_setup_notes(setup_notes) if setup_guide else {}
    outputs = {}
    for template_name in sorted(templates):
        if template_name in PRODUCT_ONLY_TEMPLATES and not setup_guide:
            continue
        target_rel = output_path(template_name)
        tokens = _tokens(profile, template_name, notes=notes)
        if template_name == 'setup.md.tmpl':
            tokens.update(_setup_tokens(profile, slots))
        outputs[target_rel] = render_template(template_name, templates[template_name], tokens)
    return outputs


def load_target_inputs(target, with_notes=True, allow_fixture=False):
    target = Path(target).resolve()
    ap = _agent_profile()
    profile_path = target / ap.PROFILE
    if not profile_path.is_file() and allow_fixture and (target / 'profile.json').is_file():
        profile_path = target / 'profile.json'
    if not profile_path.is_file():
        raise RenderError(f'{target}: no agent/profile.json; assemble a product first: '
                          'python3 -I tools/assemble.py build <name> --output <dir>')
    try:
        profile = ap.load(profile_path)
    except ap.ProfileError as error:
        raise RenderError(f'{target}: {error}') from None
    notes_path = target / NOTES_FILE
    notes = ''
    if with_notes and notes_path.is_file():
        raw = notes_path.read_bytes()
        if b'\r' in raw:
            raise RenderError(f'{notes_path}: carriage return byte found; use LF line endings')
        notes = raw.decode('utf-8')
    return target, profile, notes


def load_setup_notes(target):
    path = Path(target) / SETUP_NOTES_FILE
    if not path.is_file():
        return ''
    raw = path.read_bytes()
    if b'\r' in raw:
        raise RenderError(f'{path}: carriage return byte found; use LF line endings')
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        raise RenderError(f'{path}: invalid UTF-8') from None


def load_agent_help(target, allow_fixture=False):
    path = Path(target) / HELP_TEXT_FILE
    if not path.is_file() and allow_fixture and (Path(target) / 'help.txt').is_file():
        path = Path(target) / 'help.txt'
    if not path.is_file():
        raise RenderError(f'{path}: missing; add the static agent help text (an empty file when there is none)')
    raw = path.read_bytes()
    if b'\r' in raw:
        raise RenderError(f'{path}: carriage return byte found; use LF line endings')
    if not raw.isascii():
        raise RenderError(f'{path}: non-ASCII byte found; help text is ASCII')
    return raw.decode('ascii')


def write_atomic(path, data, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name + '.')
    try:
        with os.fdopen(handle, 'wb') as output:
            output.write(data)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def _render_product(root, name, templates, help_templates, help_only=False):
    product = Path(root) / 'products' / name
    _, profile, notes = load_target_inputs(product, with_notes=not help_only)
    rendered = {}
    if not help_only:
        setup_notes = load_setup_notes(product)
        rendered = render_all(templates, profile, notes=notes, setup_guide=True, setup_notes=setup_notes)
    rendered.update(render_help(help_templates, profile, agent_help=load_agent_help(product)))
    return rendered


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--target', default=None, help='product tree to render docs for')
    parser.add_argument('--templates', default=str(REFERENCE), help='checkout holding docs/templates/')
    parser.add_argument('--help-only', action='store_true',
                        help='render only help/*.txt (for fixture profiles, which have no documentation)')
    parser.add_argument('--check', action='store_true', help='fail if rendered docs differ from files on disk')
    args = parser.parse_args(argv)
    try:
        templates_root = Path(args.templates).resolve()
        help_templates = load_help_templates(templates_root)
        templates = {} if args.help_only else load_templates_from_dir(templates_root)
        if args.check and args.target is None:
            names = _assembler().list_products(REFERENCE)
            if not names:
                raise RenderError(f'{REFERENCE}: no product definitions found')
            for name in names:
                try:
                    _render_product(REFERENCE, name, templates, help_templates, help_only=args.help_only)
                except RenderError as error:
                    raise RenderError(f'{name}: {error}') from None
            return 0
        target = Path(args.target or REFERENCE).resolve()
        target, profile, notes = load_target_inputs(target, with_notes=not args.help_only,
                                                    allow_fixture=args.help_only)
        if args.help_only:
            rendered = {}
        else:
            setup_notes = load_setup_notes(target)
            rendered = render_all(templates, profile, notes=notes, setup_guide=True, setup_notes=setup_notes)
        rendered.update(render_help(help_templates, profile, agent_help=load_agent_help(target, allow_fixture=args.help_only)))
        if args.check:
            stale = []
            for rel, expected in rendered.items():
                path = target / rel
                if not path.is_file() or path.read_bytes() != expected.encode('utf-8'):
                    stale.append(rel)
            if stale:
                print('render_docs: out-of-date rendered docs: ' + ', '.join(stale), file=sys.stderr)
                return 1
            return 0
        for rel, content in rendered.items():
            write_atomic(target / rel, content.encode('utf-8'), 0o644)
        print('Rendered ' + ', '.join(sorted(rendered)) + f' in {target}')
        return 0
    except RenderError as error:
        print('render_docs: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
