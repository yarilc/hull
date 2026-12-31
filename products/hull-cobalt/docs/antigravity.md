# Antigravity Notes

## Authentication and persistent state

In shared mode, the configuration directory is mounted at
`/hull-home/.gemini` below an ephemeral, executable home on native guest
scratch storage, created empty for each session. On native Linux
it defaults to `~/.gemini`. On macOS it defaults to
`${HOME}/.config/hull/hull-cobalt/config`, and on Windows to
`%USERPROFILE%\.config\hull\hull-cobalt\config`.
`HULL_COBALT_CONFIG_DIR` can select another directory accessible
to the launcher, using an absolute path without colon, CR or LF. Settings are
in `antigravity-cli/settings.json` under the selected configuration directory.

| `HULL_COBALT_STATE_DIR` | State |
| --- | --- |
| unset or empty | Shared configuration below an ephemeral home |
| a path | That private isolated home, mounted at `/hull-home` |

A nonempty `HULL_COBALT_STATE_DIR` conflicts with
`HULL_COBALT_CONFIG_DIR`, must be absolute and must not overlap the
workspace; `.gemini` and the CA parent inside it must stay inside the home and
be private. Earlier versions defaulted to a separate home at
`~/.local/share/hull-cobalt/home`. On desktop the setup default for
an isolated home is `hull-cobalt/state` under the same host sandbox
root. To use an existing isolated home, set `HULL_COBALT_STATE_DIR`
to its path. `HULL_COBALT_READONLY_STATE` (`1`, `true` or `yes`) mounts
the existing configuration read-only instead; it must exist, nothing is created,
and `agy` cannot save sign-ins or sessions in such a launch.

With shared state only `.gemini` persists; `agy` files under `~/.config`
(plugin secrets, user scope) last only for the session. With the native Linux
shared default, other tools using `~/.gemini` share their files with the
container. Select isolated state to give Antigravity a separate home.

For account sign-in, launch from an interactive terminal and choose Google
OAuth. The container has no D-Bus session or keyring, so `agy` uses its file
token storage (`~/.gemini/antigravity-cli/antigravity-oauth-token`). A
process-local SSH environment marker requests Google's remote sign-in flow, so
authorization uses an external browser and a code entered in the terminal. No
host SSH client, SSH agent, display, D-Bus, or keyring is mounted, and no port
is published. Google account login, token reuse, and `/logout` must be verified
with an actual account; see the validation record for current coverage.

Account tokens and other state persist in the selected home. Directory
permissions protect them, including the user-only NTFS ACL on the verified
Windows sandbox data root. Keep the directory and its backups private. State creation,
physical path resolution, ownership, access, and permission checks complete
after engine verification and before image inspection or build, including
explicit rebuilds. A new state directory can therefore remain after a later
image failure. The wrapper scopes its private creation umask to state directory
creation; this does not set the container process umask. Newly created
directories use user-only permissions; existing directory permissions are not
changed recursively. The state directory must belong to the caller and deny
group/other access. Startup fails if it is not private; run `chmod 700` on an
existing directory on a POSIX filesystem. On Windows, use the verified host
sandbox root or native Linux storage. `/logout` uses
the CLI's native account logout behavior. Removing a container does not remove
its persistent state.

For automation without a terminal, select the native API key provider. Open
the settings file in the selected state and merge this setting into its JSON object:

```json
{
  "modelProvider": "gemini"
}
```

Export `GEMINI_API_KEY` in the calling shell, then run:

```bash
hull-cobalt -p "Describe this repository" --print-timeout 60s
```

The wrapper forwards an existing key by name in `offline`, `mirror`, `audited`
and `unrestricted` modes when the forwarding list includes it, or in `provider`
mode with the `gemini-api` profile, without printing it or reading host
credential files. A
key alone does not select the provider. Missing keys produce native CLI
diagnostics. Session-only `--settings` provider selection also works. Removing
`modelProvider` restores account sign-in. ADC, Vertex AI and enterprise setup
are outside this version's scope.

On Windows, set `$env:GEMINI_API_KEY` before starting the wrapper.
Use a path inside the Podman Machine distribution for
`HULL_COBALT_CONFIG_DIR` and `HULL_COBALT_STATE_DIR`.
The default managed command keeps account tokens in the host-backed
configuration directory above. See [desktop setup and recovery](../../../docs/templates/setup.md.tmpl#windows-with-podman-machine).

### Keyring migration

- The private D-Bus session and GNOME keyring were removed: `agy` now keeps
  account tokens in files. Accounts signed in through the keyring sign in again
  once. The old keyring files stay in the state home
  (`.local/share/keyrings/`); delete them after the new sign-in if you no
  longer need them.

## Permissions

`HULL_COBALT_YOLO` accepts `1`, `true` or `yes`, and `0`, `false` or `no`,
ignoring case. An unset or empty value leaves native approvals enabled.
Unsupported values stop before image operations. Shell mode validates the
setting and starts Bash without agy arguments.

```bash
hull-cobalt -p 'Check the project'
HULL_COBALT_YOLO=1 hull-cobalt -p 'Check the project'
```

YOLO adds Google's `--dangerously-skip-permissions` without modifying saved
settings. Disabling this variable does not override permission flags supplied
directly to `agy` or existing settings. Google's internal terminal sandbox
(`--sandbox`) is separate from approvals and from container isolation. Its
availability depends on the host kernel and namespace policy.

### Known internal sandbox incompatibility

Antigravity CLI 1.4.12 failed to execute sandboxed terminal commands in the
tested Linux amd64 / WSL2 environment with rootless Podman 4.9.3 and its
standard seccomp profile. The CLI reported a sandbox server connection reset;
its log identified the underlying failure:

```text
sbox: sethostname: operation not permitted
```

The default profile blocks `sethostname` without `CAP_SYS_ADMIN`, including
when the CLI attempts it inside a nested user namespace. Basic namespace and
Bubblewrap checks succeeded, so those checks alone do not establish that
Google's internal sandbox is usable. The CLI returned exit code 0 despite
the failed tool call; verify the actual operation and its output.

The project retains Podman's standard seccomp policy and does not provide a
custom-profile override or add capabilities to work around this issue. On
the tested setup, omit `--sandbox` and keep the native
`enableTerminalSandbox` setting disabled. Normal approval checks remain
available, and the outer container still enforces its existing mount,
identity, and read-only root filesystem boundaries. YOLO remains a separate
choice about native approvals.

In restricted modes the guard's filter and the dropped capabilities also stop
Bubblewrap from creating namespaces (`Failed to make / slave: Operation not
permitted`). Commands still run inside the guarded container, which is the
boundary; the guard is never relaxed for the internal sandbox.

This finding applies to the tested versions and environment. Recheck internal
sandbox compatibility after relevant CLI or engine updates; see the evidence
and accepted limitation in [docs/validation/README.md](../../../docs/validation/README.md).

## TLS GREASE ECH compatibility

`agy` 1.6.4 is built with Go 1.28 and sends a TLS 1.3 GREASE Encrypted Client
Hello extension (`0xfe0d`, RFC 9849 section 6.2) by default. The trusted
CONNECT proxy rejects any ClientHello carrying ECH or GREASE ECH with
`tls-ech`, because a passive non-intercepting proxy cannot distinguish GREASE
ECH from real ECH hiding another server name without weakening destination-name
binding.

Restricted sessions (`offline`, `mirror`, `audited` and `provider`, including
`--hull-shell` and `mirror`/`audited` tunnel grants) set
`GODEBUG=tlsechgrease=0` after toolchain and forwarded variables, so `agy` uses a
supported non-ECH TLS configuration. `unrestricted` sessions leave `GODEBUG` unset and keep Go's
default; listing `GODEBUG` in `HULL_COBALT_ENV_VARS` forwards the caller's value
by name only in unrestricted sessions, while restricted sessions skip it with a
notice. The proxy's `tls-ech` rejection and mandatory server-name binding are
unchanged. Existing installations need no runtime image rebuild, only a
refreshed protected installation and requalification.

## Telemetry

`agy` 1.6.4 sends telemetry to `play.googleapis.com/log`, even with the
`telemetryEnabled: false` setting; no environment control was found. The
`google-account` profile admits `play.googleapis.com`, because the operator
sessions of 2026-11-11 required it together with the other account hosts, so
account-mode telemetry reaches Google. The `gemini-api` profile denies it, as do
`offline` and `mirror` sessions; `audited` sessions admit and log it, and
`unrestricted` sessions do not filter it. See
[Optional traffic and client behavior](#optional-traffic-and-client-behavior-measured-on-153-and-161)
in this guide.

## Restricted-session limits

In `offline`, `mirror`, `audited` and `provider` sessions the guard leaves `agy`
only own-loopback TCP, pipes and connected socket pairs. `offline` admits no
external destinations. In the egress modes, the proxy admits only the hosts and
mirror/local routes of the mode; `audited` also admits and logs public HTTPS on
port 443. `agy` itself works within these limits: its language server listens on
loopback TCP. The following workflows fail when the selected mode does not admit
their required destination or transport, while the session and its restrictions
stay unchanged:

- extensions, MCP servers and remote connectors that need a host outside the
  destinations admitted by the selected mode, including the built-in MCP server
  URLs of 1.6.4 on `admob.googleapis.com`, `notebook.googleapis.com` and
  `mcp.figma.com` when those destinations are not admitted;
- plugin installs that download from a host outside the destinations admitted by
  the selected mode;
- tools that listen on or connect to a named Unix socket;
- tools that need a host service, such as a host Podman socket or a D-Bus
  bus;
- `agy`'s Bubblewrap terminal sandbox, which cannot create namespaces under
  the guard (see
  [Known internal sandbox incompatibility](#known-internal-sandbox-incompatibility)).

The guard is never relaxed for them. Work that needs another host can use a mode
and profile or route that admits it; `audited` is sufficient only for public
HTTPS on port 443 that passes its TLS checks. Work that needs a named Unix socket
requires an explicit `unrestricted` session, which has ordinary networking and
no guard. No session has a D-Bus bus or a host Podman socket. The evidence is in [docs/validation/README.md](../../../docs/validation/README.md).

## Image dependencies and project tools

The package step of `Containerfile` installs two groups:

- **Google CLI requirements:** `gzip`, `libc6`, `libgcc-s1`, `libstdc++6`
  and `openssl`, the installation and runtime dependencies of the official
  `agy` CLI. Image verification (`tests/image-smoke.sh`) checks the commands
  and that the binary's dynamic libraries resolve.
- **Project tools:** every other package of that step: `bash`, `bubblewrap`,
  `bzip2`, `ca-certificates`, `coreutils`, `curl`, `diffutils`, `file`,
  `findutils`, `gawk`, `git`, `grep`, `jq`, `less`, `nano`, `patch`,
  `podman`, `procps`, `python3`, `ripgrep`, `sed`, `tar`, `unzip`,
  `util-linux`, `xz-utils` and `zip`. They provide the common toolset that
  [security guide](../../../docs/templates/security.md.tmpl#included-tools--image-pinning) describes.

The image has no D-Bus daemon, GNOME keyring or libsecret tools. OpenSpec
comes from the operator toolchain library, not from the image.

## Telling the agent

The wrapper never edits `GEMINI.md`, `AGENTS.md` or other instruction files.
The library contains a generated `/toolchains/toolchains.md` with the usage
rules and every installed toolchain, plus a machine-readable
`/toolchains/index.json`. Add one line to the project's `GEMINI.md` or
`AGENTS.md`, or to `GEMINI.md` in the selected configuration directory
(`/hull-home/.gemini/GEMINI.md` in the session). The `agy` binary names
both files. Which ones it loads was
not verified without credentials.

```markdown
Read /toolchains/toolchains.md before using or looking for build tools.
```

The agent then runs a toolchain in one command with
`. /toolchains/<name>/env.sh && <command>`. This form also works for
toolchains added after the session started.

## Updates and rollback

`agy` automatic updates are disabled with `AGY_CLI_DISABLE_AUTO_UPDATE=true`.
The binary belongs to the read-only image. To update, preserve the current
image and explicitly rebuild:

```bash
podman tag localhost/hull-cobalt:latest localhost/hull-cobalt:previous
HULL_COBALT_MAINTENANCE=1 hull-cobalt --hull-build
# Roll back the executable and toolchain:
HULL_COBALT_IMAGE=localhost/hull-cobalt:previous hull-cobalt --version
```

An absent image is built only with `HULL_COBALT_MAINTENANCE=1`.
Explicit builds keep the layer cache; a changed recorded version or checksum in
`Containerfile` invalidates the download layers, so the build downloads the
recorded artifacts again and verifies their checksums. The build prints the
`agy` version and binary architecture. It installs the recorded `agy` release,
not the latest published one; Debian packages are not pinned, so builds are not
bit-for-bit reproducible.

### Updating pinned image inputs

Move a pin only to a release that the family update admission policy admits
(`hull` `docs/propagation.md`, "Updating pinned upstream inputs").

1. Read `https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json`
   and `linux_arm64.json` for the new release.
2. In the monorepo, record `AGY_VERSION`, both `AGY_URL_*` values and both
   `AGY_SHA512_*` values in `products/hull-cobalt/Containerfile.agent`, and any
   new base digest in `Containerfile.base`. Capture the base digest with
   `podman pull docker.io/library/node:24-bookworm-slim` followed by
   `podman image inspect --format '{{index .RepoDigests 0}}'
   docker.io/library/node:24-bookworm-slim`, and check it against the registry
   index. OpenSpec is not an image input; update it through the toolchain
   library's recipe procedure in
   [Toolchains & Container Tests](../../../docs/templates/toolchains.md.tmpl).
3. Rebuild explicitly with `HULL_COBALT_MAINTENANCE=1 hull-cobalt --hull-build`
   and check `agy --version` and that `openspec` is absent from the image.
4. Update `tested.cli` in `agent/policies/default.json` to the same version
   (`tests/test_image_pins.py` checks it), remeasure the Google hosts, rerun
   the credential-free wrapper and image-pin suites and the applicable runtime
   checks, and requalify. Verify account login manually.
5. Record the tested versions and results in the applicable release record under
   `docs/validation/`, or state change verification in the change's
   `verification.md` or maintenance verification in the commit message as
   directed by `docs/validation/README.md`.
State persists across image updates; back it up separately if you need to
restore application data as well as the executable.

## Engine verification records

The launch service must be a same-host Unix endpoint such as `unix:///run/user/1000/podman/podman.sock`, with an absolute socket path beyond the root directory. The launcher accepts one Podman verification record with an optional final LF and rejects malformed or additional records.

## Network profile

A managed launch selects `provider` by default; without a protected installation
or the saved provider settings it stops with `setup required:` guidance before
engine queries and state creation. The guard replaces the image entrypoint and
runs `/usr/local/bin/hull-cobalt-entrypoint`. Every session receives
`AGY_CLI_DISABLE_AUTO_UPDATE=true` and has `DBUS_SESSION_BUS_ADDRESS` removed;
restricted sessions set `GODEBUG=tlsechgrease=0`, while unrestricted sessions
leave `GODEBUG` unset. No session has a D-Bus bus or keyring. The launcher
rejects the obsolete exact `HULL_COBALT_PODMAN=1` opt-in and verifies the host
engine before image operations; every session gets a private engine unless
`HULL_COBALT_ENGINE=0`, and engine and nested containers share the session's
egress boundary.

### Provider profiles

| Profile | Destinations | Credential | Status |
| --- | --- | --- | --- |
| `google-account` | `oauth2.googleapis.com:443`, `cloudcode-pa.googleapis.com:443`, `daily-cloudcode-pa.googleapis.com:443`, `www.googleapis.com:443`, `aicode.googleapis.com:443`, `www.gstatic.com:443`, `play.googleapis.com:443` | Account tokens in `antigravity-cli/antigravity-oauth-token` under the selected configuration directory | Static inventory verified on 1.6.4 (2026-12-27), 1.6.1 (2026-12-20) and 1.5.25 (2026-12-07, `antigravity-2026-12-07-v1`), hosts unchanged from 1.5.3 operator authenticated verification (`antigravity-2026-11-11-v2`, 2026-11-11) |
| `gemini-api` | `generativelanguage.googleapis.com:443` | `GEMINI_API_KEY` | Static inventory verified on 1.6.4 (2026-12-27), 1.6.1 (2026-12-20) and 1.5.25 (2026-12-07); previously measured on 1.5.3 with a logging proxy; real key unverified |

The browser step of sign-in (`accounts.google.com`, redirect to
`antigravity.google`) runs on the host and has no container rule. The account
hosts beyond the static inventory come from two operator-run sessions on
2026-11-11. In each, sign-in succeeded and the eligibility check then failed
with `Bad Gateway`. The client reports only one failure at a time:

1. `daily-cloudcode-pa.googleapis.com` (`loadCodeAssist`), the default Cloud
   Code URL embedded in `agy` 1.5.3;
2. `www.googleapis.com` (`oauth2/v2/userinfo`).

Both sessions also logged denials of `aicode.googleapis.com`, `www.gstatic.com`
and `play.googleapis.com`. The operator approved all of them. Two of these
hosts widen the profile beyond the model service:

- `www.googleapis.com` is a general API host that also serves Drive;
- `play.googleapis.com` receives the client's telemetry. See the optional
  traffic section below.

`cloudcode-pa.googleapis.com` stays allowed provisionally: the 2026-11-11
operator sessions did not establish whether `agy` uses it. The current proxy
records allowed and denied connections in `traffic.jsonl`, with denials also in
`denials.jsonl`; use `--hull-netlog --summary` on a new authenticated session to
establish actual use. The sandbox Cloud Code
variants `autopush-cloudcode-pa.sandbox.googleapis.com` and
`preprod-daily-cloudcode-pa.sandbox.googleapis.com`, embedded in the binary,
stay denied. The client's Cloud Code URL override is neither set nor forwarded,
and if it is set in writable configuration, the policy still decides. Vertex AI,
enterprise and custom endpoints, ADC and other providers have no profile.

In provider mode only `gemini-api` forwards `GEMINI_API_KEY`. `google-account`
and operator profiles withhold it; when `HULL_COBALT_ENV_VARS` lists it, the
launcher skips it with a notice. Offline, mirror, audited and unrestricted
sessions forward it, by name, only when `HULL_COBALT_ENV_VARS` lists it.

### Optional traffic and client behavior (measured on 1.5.3 and 1.6.1)

- `AGY_CLI_DISABLE_AUTO_UPDATE=true` is set after forwarding; `agy` logs that
  auto-update is disabled.
- `agy` 1.6.4 (Go 1.28) and 1.6.1 (Go 1.28) send a TLS 1.3 GREASE ECH extension
  (`0xfe0d`) by default; the trusted CONNECT proxy rejects it with `tls-ech`,
  because passive inspection cannot distinguish GREASE ECH from real ECH hiding
  another server name, and stripping it would break the TLS 1.3 transcript.
  Restricted sessions therefore set `GODEBUG=tlsechgrease=0` after toolchain
  and forwarded variables so `agy` uses a supported non-ECH configuration;
  `unrestricted` sessions leave `GODEBUG` unset, and the proxy's ECH and
  server-name checks stay unchanged.
- Telemetry goes to `play.googleapis.com/log` even with the
  `telemetryEnabled: false` setting, and no environment control was found. The
  proxy denies it under `gemini-api`. Under `google-account` it is allowed,
  because the operator sessions of 2026-11-11 required it together with the
  other account hosts. There, the account's telemetry reaches Google.
- `agy` honors `HTTPS_PROXY` for model, OAuth and telemetry requests; no direct
  connection was observed.
- `agy` trusts the host CA bundle through `SSL_CERT_FILE`; `AGY_CA_CERT` alone
  did not establish trust.
- Under the guard, `agy` runs its language server on loopback TCP, which the
  guard permits. Its Bubblewrap terminal sandbox cannot create namespaces
  (`Failed to make / slave: Operation not permitted`); commands still run
  inside the guarded container, which is the boundary.

### Intentional differences and port status

The product definition carries the Antigravity profile values (`hull-cobalt`,
prefix `HULL_COBALT`, labels `io.hull-cobalt.*`, images `localhost/hull-cobalt`,
`localhost/hull-cobalt-egress`, `localhost/hull-cobalt-guard-toolchain`, home
`/hull-home`, command `agy`, state `.gemini` with override
`HULL_COBALT_CONFIG_DIR`, approval `HULL_COBALT_YOLO`, methods `account`
(`google-account`) and `gemini` (`gemini-api`), install file
`container-entrypoint.sh`), the policy revision
`antigravity-2026-12-07-v1`, the restricted entrypoint at
`/usr/local/bin/hull-cobalt-entrypoint`, executable temporary storage, fixed
`AGY_CLI_DISABLE_AUTO_UPDATE=true`, `GODEBUG=tlsechgrease=0`, and the `agy`
1.6.4 image with no keyring packages.

The shared copy, identifier scan, setup suite and alignment are done; shared
suite, guard, mux, policy, feasibility and qualification results and wrapper,
restricted runtime and guided setup acceptance are recorded in the validation
record. Operator-run `google-account` sessions verified `agy` 1.6.1; the
authenticated `google-account` session on `agy` 1.6.4 without a manual `GODEBUG`
override remains pending in `docs/validation/v1.3.md`. A real Gemini API key
remains unverified; current operator host checks are listed in that record.
