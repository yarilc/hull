# Rovo Dev in hull-opal

## Command dispatch and state

`hull-opal` runs the official ACLI binary with the protected `rovodev` prefix.
Every application argument follows that prefix unchanged, including arguments
containing spaces. `hull-opal auth login` runs `acli rovodev auth login`; the
wrapper does not expose other ACLI application commands. `--hull-shell` starts
Bash instead and never calls the command hook.
Without an ACLI login, application commands such as `hull-opal --version` stop
at ACLI's login request, and `hull-opal --hull-version` prints the wrapper version.

When the approval preference is enabled, a bare session or an explicit `run`
becomes `acli rovodev run --yolo`. An explicit leading `run` is consumed so the
native flag precedes the remaining arguments. Other native commands such as
`auth login` and `config`, top-level help, shell mode and the qualification
probe never receive the wrapper-injected flag. An operator can still pass
`--yolo` or its alias `--disable-permission-checks` explicitly.

The spike recorded three native state paths: `.rovodev` (declared as the
native configuration home, overridden by `HULL_OPAL_CONFIG_DIR`),
`.config/acli`, which contains ACLI configuration and `global_auth_config.yaml`,
and `.local/share/acli`, which holds the downloaded Rovo Dev plugin runtime
(native binaries and Python shared libraries). None is copied into the image.
`.rovodev` and `.config/acli` hold the account and stay caller-owned private
host directories. The plugin runtime is a re-downloadable cache: the shared
launcher keeps `.local/share/acli` in the native Linux guest cache, isolated per
project and state scope, and mounts it read/write without `noexec` so its
binaries can execute. It stays warm across sessions of the same project and is
downloaded again in a new project, after `--hull-cache prune` or after the
Podman Machine is recreated. With `HULL_OPAL_READONLY_STATE=1` it is a fresh
per-session scratch directory instead. `/tmp` and the ephemeral guest-scratch
`/hull-home` stay `noexec`. `HULL_OPAL_STATE_DIR` selects an isolated private
home and conflicts with `HULL_OPAL_CONFIG_DIR`. Unsafe ownership or permissions
stop the launch without automatic repair.

Earlier versions of `hull-opal` mounted the host `~/.local/share/acli`. That
directory is no longer mounted: Rovo Dev downloads its plugin runtime again into
the guest cache on the first run, and the account in `.rovodev` and
`.config/acli` is unchanged. The old host directory stays on disk until you
remove it.

ACLI installs and updates the plugin runtime itself. When the cache is empty, or
when the cached version was last checked more than about an hour ago, ACLI asks
`api.atlassian.com` for the current plugin version and, if nothing is cached or
a newer version exists, downloads the package from `acli.atlassian.com`. Both
requests carry no credentials, but ACLI sends them only after a local login, and
provider mode admits both hosts. The package is about 198 MB and unpacks to about
720 MB, about 0.9 GB at peak; ACLI writes it next to the runtime in the guest
cache, not in `/tmp`. Each project and state scope downloads its own copy. The
download repeats after Atlassian publishes a new plugin version, after an image
update changes the ACLI version (the cache path includes it), after
`--hull-cache prune`, after the Podman Machine is recreated, and in every
`HULL_OPAL_READONLY_STATE=1` session.

When the version check or the download fails and a runtime is cached, ACLI
starts the cached version. A failed download leaves the update pending, so each
later launch retries it, which adds about 7 seconds while the package host stays
unreachable. With an empty cache the launch stops, and ACLI prints
`error while fetching plugin details` even when only the package download
failed. The protected egress diagnostics that the wrapper prints after the error
name the denied host, for example `"reason": "policy-denied", "host":
"acli.atlassian.com"`. A protected policy without that host fails validation
before the application starts (see the upgrade note below); a denial for another
host means the package moved and needs an explicit policy decision.

## Approval preference

The managed preference is `HULL_OPAL_YOLO`. Basic setup saves it as enabled;
advanced setup offers the choice and can save either value. An existing saved
`false` stays in effect until setup is rerun, while a caller-provided
`HULL_OPAL_YOLO` always wins over the saved value. `1`, `true` and `yes` enable
automatic insertion; `0`, `false`, `no` and an explicitly empty value disable it
for that invocation. Values are matched case-insensitively and an unsupported
value stops the launch before any engine query. `hull-opal run --yolo` requests
the native flag directly even when the managed preference is off.

Rovo Dev's `--yolo` skips confirmations for local file operations and Bash
commands. It does not disable permissions for tools that access Atlassian data
or user-configured MCP servers; those keep their configured permissions. Hull's
network policy and container isolation are unchanged: the flag adds no
capability, mount or destination, and shell and qualification launches keep the
same outer restrictions. The operator's `acli rovodev run --help` identifies
`--disable-permission-checks` as an alias of `--yolo`; see
[Atlassian's Rovo Dev CLI guide](https://support.atlassian.com/rovo/docs/use-tools-in-rovo-dev-cli/#YOLO-mode).
Version evidence and credential-free verification are recorded in
[docs/validation/README.md](../../../docs/validation/README.md).

## Global skills

Repository `.agents/skills` remain available through the normal workspace
mount. Global skills are never mounted by default. Setting
`HULL_OPAL_AGENTS_DIR` to exactly `1` makes the shared launcher mount the
physical `~/.agents` on native Linux, or `~/.config/hull/shared/.agents` on
macOS and Windows Podman Machine hosts, read-only at `/hull-home/.agents` with
`nosuid,nodev`; a missing or inaccessible directory stops the launch before any
engine query. Any other value leaves it unmounted, and the mount is never made
writable.

## Provider mode and exact destinations

Provider mode admits exactly five HTTPS destinations from the shipped
`rovodev-account` profile: `as.atlassian.com:443`, `api.atlassian.com:443`,
`api.statsig.com:443`, `mcp.atlassian.com:443` and `acli.atlassian.com:443`.
The original credential-free
spike observed only `as.atlassian.com:443`; that one-host result stays as a
historical observation in [docs/validation/README.md](../../../docs/validation/README.md). The next two
destinations came from the earlier requested policy decision: the workspace copy
of Atlassian's cloud allowlisting guidance lists both names in broader product
contexts, while that document did not establish their runtime use by the pinned
Rovo Dev CLI; later operator evidence is distinguished below. The saved broad wildcard-domain document is
supporting evidence, not the policy. Atlassian documents `mcp.atlassian.com` as
the hostname of its HTTPS MCP endpoint. The wrapper admits that exact authority
for transport; MCP server selection and authorization remain part of the user's
Rovo Dev configuration and Atlassian account flow. [Atlassian MCP endpoints](https://support.atlassian.com/atlassian-ai-gateway/docs/how-to-upgrade-from-atlassian-mcp-v1-to-atlassian-mcp-v2/) · [Rovo Dev MCP configuration](https://support.atlassian.com/rovo/docs/connect-to-an-mcp-server-in-rovo-dev-cli/)

`acli.atlassian.com` serves the Rovo Dev plugin package. A plugin download spike
on 2026-12-18, recorded in [docs/validation/README.md](../../../docs/validation/README.md), observed the
version check on `api.atlassian.com` naming a package URL on
`acli.atlassian.com`, an anonymous download with no redirect, and no further
host. It used a synthetic login and did not establish plugin traffic after a
real login; later operator evidence is distinguished below. The package URL comes from
Atlassian's response, so the host can change in a later plugin release.

A CONNECT allowlist grants HTTPS access at hostname and port granularity. TLS
requests to any application route served under an approved authority can pass,
including Statsig feature or event endpoints, MCP URL paths and any object
published under `acli.atlassian.com`, such as other ACLI or plugin versions, if
the client requests them; routes under an approved authority are governed by
that server.
Exact hostnames and the shared TLS checks apply to every destination. Optional traffic
is disabled by policy; no unverified CLI flags are claimed. A customer-specific
or otherwise dynamic destination has no unrestricted fallback: stop the launch
and make an explicit policy decision first. Authenticated destinations are not
represented by the synthetic tests; current operator-verification status is
stated below.

A protected policy carried forward from an earlier release fails validation
before the application starts: account validation requires all five hosts, so
the former four-host policy (revision `rovodev-2026-12-09-v3`) and the older
three-host policy are rejected even though earlier wrappers accepted them.
Upgrade the protected `HULL_OPAL_NETWORK_POLICY` and the agent profile together
so the `rovodev-account` base profile contains exactly those five host and port
pairs; a manually managed policy must include every account host, with exactly
those pairs in the base profile. The new policy identity
invalidates the previous qualification evidence, so rerun the credential-free
qualification path after the update. Authenticated MCP use is not part of
synthetic tests; the 2026-12-23 wrapper log records MCP-host connections, not a
new assembled-product verification.

Synthetic tests use a fake CLI and synthetic values only: they contain no
authenticated evidence, no account tokens and no Rovo Dev request transcripts.
Operator real-account checks of the pre-monorepo wrapper passed on 2026-12-23 in
provider mode on macOS and Windows; real-account verification of the assembled
`hull` product remains pending in the
[v1.3 validation record](../../../docs/validation/v1.3.md).

## Image and updates

The image installs a versioned AMD64 or ARM64 ACLI artifact from
`acli.atlassian.com` and verifies its recorded SHA-256 before installation. The
floating `latest` URL is used only by the diagnostic spike, never by the image.
An update repeats the spike, refreshes the policy's tested version and host
evidence, and records new checksums. Follow the update-admission procedure in
`hull` `docs/propagation.md`; record the outcome in the applicable release record
under `docs/validation/`, or state change verification in the change's
`verification.md` or maintenance verification in the commit message as directed
by [docs/validation/README.md](../../../docs/validation/README.md).

## Network profile

A managed launch selects `provider` by default; without a protected
installation or saved provider settings it stops with `setup required:`
guidance. The guard replaces the image entrypoint and runs
`/usr/local/bin/acli`. Restricted sessions have no direct route, external
resolver, UDP/QUIC, host/LAN/metadata access or proxy administration access;
every container in every mode drops all capabilities, enables
no-new-privileges and has verified memory, CPU and process budgets. Every
session gets a private engine unless `HULL_OPAL_ENGINE=0`; a restricted launch
that starts one requires qualification with the engine checks and shares the
session's egress boundary.

### Provider profile

| Profile | Destinations | Credential | Status |
| --- | --- | --- | --- |
| `rovodev-account` | `as.atlassian.com:443`, `api.atlassian.com:443`, `api.statsig.com:443`, `mcp.atlassian.com:443`, `acli.atlassian.com:443` | Account data under private `.config/acli` and `.rovodev` | Policy revision `rovodev-2026-12-18-v4`, pinned to ACLI `1.3.43-stable`; pre-monorepo wrapper real-account checks passed 2026-12-23; assembled-product real-account verification pending |

Provider mode admits only the exact verified Rovo Dev and account destinations
above. Customer-specific or dynamic destinations have no unrestricted fallback
and require an explicit policy decision. Optional traffic is denied by policy
rather than relying on unverified CLI flags. Project ACLs are active in
`mirror`, `audited` and `provider` modes. Read ACLs never widen CONNECT
destinations; tunnel grants and the `audited` public rule follow the shared
precedence contract. The trusted egress service records mirror, ACL and CONNECT
events in a private session traffic log capped at 5 MiB with fixed reason codes
and no headers, credentials, cookies, query strings or bodies, retaining the 10
most recent sessions per project for `--hull-netlog`.

### Intentional differences and port status

The product definition carries the Rovo Dev profile values and hooks: protected
`rovodev` prefix on `acli`, `HULL_OPAL_YOLO` adding `--yolo` only to bare or
`run` sessions, no unverified optional-traffic environment overrides,
`AGENT_CACHE_DIRS=(.local/share/acli:exec)`, the pinned `node:24-bookworm-slim`
base with versioned AMD64/ARM64 `acli` `1.3.43-stable` tarballs verified by
SHA-256 over verified HTTPS with the optional `build-ca` secret in a temporary
bundle, no OpenSpec CLI, and copies of `network/relay.py`, `network/mux.py` and
`network/revisions.py`.

Current shared-suite, wrapper-integration, restricted-runtime and guided-setup
evidence is recorded in the [v1.3 validation record](../../../docs/validation/v1.3.md).
The pre-monorepo wrapper's real-account checks passed on 2026-12-23 in provider
mode on macOS and Windows; see
[Real-account checks](../../../docs/validation/archive/hull-opal.md#real-account-checks-2026-12-23).
Real-account checks of the assembled product remain operator follow-up;
synthetic suites do not claim them.
