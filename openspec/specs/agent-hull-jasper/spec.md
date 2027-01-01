# agent-hull-jasper Specification

## Purpose
Define what the `hull-jasper` product adds for Mistral Vibe CLI (`vibe`) to the product capabilities: `HULL_JASPER_YOLO` (`--auto-approve`) scoping, separate Mistral authentication profiles and account-profile evidence, fixed Vibe session and provider environment settings, its state paths, and its runtime image: entrypoint, pinned standalone CPython and Mistral Vibe inputs, build inputs, and build CA trust.

## Requirements

### Requirement: Vibe approval bypass scope
`HULL_JASPER_YOLO` SHALL add `--auto-approve` before the user's arguments only for interactive or prompt `vibe` sessions. It SHALL omit `--auto-approve` for `--setup`, `-h`, `--help`, `-v`, `--version`, `--check-upgrade`, `help`, `mcp`, `config`, `logout`, `update`, shell mode, and the qualification probe. Disabled `HULL_JASPER_YOLO` SHALL forward explicit native permission flags unchanged without claiming to enforce native approvals.

#### Scenario: Enabled YOLO on bare and prompt sessions
- **WHEN** `HULL_JASPER_YOLO` is enabled for a bare `hull-jasper` session or `hull-jasper -p "a b" ""`
- **THEN** the wrapper places `--auto-approve` before the unchanged user arguments and preserves argument boundaries

#### Scenario: Non-session flags and subcommands omit bypass
- **WHEN** `HULL_JASPER_YOLO` is enabled and the operator invokes `hull-jasper` with `--setup`, `--version`, `-v`, `--help`, `-h`, `--check-upgrade`, `help`, `mcp`, `config`, `logout`, or `update`
- **THEN** the wrapper omits `--auto-approve` and forwards the user arguments unchanged

#### Scenario: Native permission flags with YOLO disabled
- **WHEN** `HULL_JASPER_YOLO` is disabled and the operator passes `--auto-approve` or `--yolo` directly
- **THEN** the wrapper forwards that argument unchanged without adding a managed flag

#### Scenario: Shell mode and qualification probe omit bypass
- **WHEN** `HULL_JASPER_YOLO` is enabled for `--hull-shell` or `--hull-qualify-probe`
- **THEN** `--auto-approve` is not added

### Requirement: Separate Mistral authentication profiles
Provider mode SHALL require a named protected profile. `mistral-api` SHALL allow only `api.mistral.ai:443`. `mistral-account` SHALL allow only `auth.mistral.ai:443`, `api.mistral.ai:443`, `console.mistral.ai:443`, and `chat.mistral.ai:443`, and declare `login_args` `["--setup"]`. A provider session SHALL forward `MISTRAL_API_KEY` by name only when the selected policy profile is `mistral-api` and the variable is set.

#### Scenario: API and account inventories
- **WHEN** `mistral-api` is selected
- **THEN** only `api.mistral.ai:443` is allowed by the default provider profile
- **AND** `mistral-account` allows exactly `auth.mistral.ai`, `api.mistral.ai`, `console.mistral.ai`, and `chat.mistral.ai` on port `443`

#### Scenario: Account-only hosts are denied in API mode
- **WHEN** a provider session using `mistral-api` attempts a CONNECT tunnel to `auth.mistral.ai:443`, `console.mistral.ai:443`, or `chat.mistral.ai:443`
- **THEN** the proxy denies it with a policy reason and records only the sanitized host, port, and reason
- **AND** no policy is extended automatically

#### Scenario: Excluded and optional hosts are denied
- **WHEN** a provider session using either default profile attempts a CONNECT tunnel to `api.eu.mistral.ai`, `api.us.mistral.ai`, `experiments.mistral.services`, `o4507101628137472.ingest.de.sentry.io`, or `pypi.org`
- **THEN** the proxy denies it with a policy reason and records only the sanitized host, port, and reason
- **AND** no policy is extended automatically

#### Scenario: API key follows the selected profile
- **WHEN** `MISTRAL_API_KEY` is set on the host
- **THEN** a provider session with `mistral-api` receives it by name
- **AND** a provider session with `mistral-account` does not receive it, not even through `HULL_JASPER_ENV_VARS`

#### Scenario: Account credentials without an API key
- **WHEN** provider mode selects `mistral-account` with no `MISTRAL_API_KEY`
- **THEN** the wrapper does not require an API key to start that account session
- **AND** the same outer destination and IPC restrictions apply
### Requirement: Authenticated account-profile verification and reduction evidence
Real Mistral account compatibility and any host reduction of `mistral-account` SHALL count as accepted only after operator-run checks pass through the restricted wrapper: fresh isolated device-code login (`--setup`), an ordinary request, and token refresh after expiry, with sanitized denial records reviewed. Automated tests SHALL NOT use real credentials.

#### Scenario: Operator verification passes
- **WHEN** fresh isolated login, an ordinary request, and refresh succeed under `mistral-account` with no unexpected Mistral host denial
- **THEN** the validation record stores the CLI version, policy revision, results, and absence of denials, without credentials, URLs, or bodies

#### Scenario: Narrowed profile fails
- **WHEN** an operator check fails or a denial names a removed host
- **THEN** the measured denials are recorded
- **AND** the account profile keeps or restores its required host set under a new revision instead of broadening automatically at runtime

### Requirement: Fixed Vibe session and provider environment
Every `hull-jasper` session SHALL receive `VIBE_TOKEN_STORE=file`, `VIBE_CLI_OIDC_FLOW=device`, `VIBE_EXPERIMENTAL_SHARED_APP_SERVER=0`, and `VIBE_ENABLE_UPDATE_CHECKS=false`, and SHALL have `DBUS_SESSION_BUS_ADDRESS` unset. Provider sessions SHALL also receive `VIBE_DISABLE_EXTERNAL_MONITORING=1` and `VIBE_ENABLE_TELEMETRY=false`. Those six `VIBE_*` variables SHALL be reserved, and `VIBE_` and `MISTRAL_` SHALL be protected.

#### Scenario: Session compatibility variables in every mode
- **WHEN** a `hull-jasper` session starts in `offline`, `mirror`, `audited`, `provider`, or `unrestricted` mode
- **THEN** the container receives `VIBE_TOKEN_STORE=file`, `VIBE_CLI_OIDC_FLOW=device`, `VIBE_EXPERIMENTAL_SHARED_APP_SERVER=0`, and `VIBE_ENABLE_UPDATE_CHECKS=false`, and `DBUS_SESSION_BUS_ADDRESS` is unset

#### Scenario: Optional traffic controls in provider mode only
- **WHEN** a `hull-jasper` session starts in `provider` mode
- **THEN** the container also receives `VIBE_DISABLE_EXTERNAL_MONITORING=1` and `VIBE_ENABLE_TELEMETRY=false`
- **AND** `offline`, `mirror`, `audited`, and `unrestricted` sessions do not receive those provider-only variables

#### Scenario: Reserved settings cannot be overridden
- **WHEN** `HULL_JASPER_ENV_VARS` names `VIBE_TOKEN_STORE` or `VIBE_DISABLE_EXTERNAL_MONITORING`
- **THEN** the wrapper refuses to override the reserved variable

### Requirement: Vibe state paths
The product SHALL apply `persistent-state` with its own names: `HULL_JASPER_STATE_DIR` selects isolated state, `VIBE_HOME` overrides the shared configuration directory, `$HOME/.vibe` is the shared default, `/hull-home/.vibe` is the mount point and isolated configuration directory, `shared_dirs` is empty, and `exec_tmp` is `false`.

#### Scenario: Shared default
- **WHEN** a session starts with `HULL_JASPER_STATE_DIR` and `VIBE_HOME` unset on native Linux
- **THEN** host `$HOME/.vibe` is mounted read/write at `/hull-home/.vibe` below a fresh `noexec` guest scratch `/hull-home`, and `/tmp` remains `noexec`

#### Scenario: Isolated home
- **WHEN** `HULL_JASPER_STATE_DIR` names a dedicated state directory and host `VIBE_HOME` is unset or empty
- **THEN** the container uses `HOME=/hull-home` and `VIBE_HOME=/hull-home/.vibe`, and a simultaneous nonempty host `VIBE_HOME` fails before launch

#### Scenario: Private configuration directory
- **WHEN** the shared configuration directory, the isolated home, or its existing `.vibe` directory grants group or other access outside a verified Windows sandbox data directory
- **THEN** the launch fails with the `hull-jasper:` prefix and names the path, without repairing permissions

#### Scenario: Optional global skills mount
- **WHEN** `HULL_JASPER_AGENTS_DIR=1` is set and host `$HOME/.agents` exists
- **THEN** `$HOME/.agents` is mounted read-only at `/hull-home/.agents`, and without `HULL_JASPER_AGENTS_DIR=1` it is not mounted

### Requirement: Runtime image entrypoint
The runtime image SHALL use `vibe` as its entrypoint, expose `/usr/local/bin/vibe`, and set `VIBE_HOME=/hull-home/.vibe`.

#### Scenario: Image entrypoint
- **WHEN** a container starts from the runtime image
- **THEN** its entrypoint is `vibe`, `/usr/local/bin/vibe` runs Mistral Vibe, and `VIBE_HOME` is `/hull-home/.vibe`

### Requirement: Pinned standalone CPython and Mistral Vibe inputs
`products/hull-jasper/Containerfile.agent` SHALL pin standalone CPython (`ARG CPYTHON_VERSION=3.14.11+20261215`) with per-architecture HTTPS URLs and distinct 64-hex SHA-256 checksums verified by `sha256sum --check`, and SHALL pin `ARG MISTRAL_VIBE_VERSION=3.2.10` matching `policy['tested']['cli']`, installed via `pip install --no-cache-dir --only-binary=:all:` without extra Debian apt packages or bundled OpenSpec.

#### Scenario: Architecture-verified standalone CPython and binary wheels
- **WHEN** `products/hull-jasper/Containerfile.agent` is checked by static image-pin tests
- **THEN** `CPYTHON_VERSION`, `CPYTHON_URL_AMD64`, `CPYTHON_URL_ARM64`, `CPYTHON_SHA256_AMD64`, `CPYTHON_SHA256_ARM64`, and `MISTRAL_VIBE_VERSION` are pinned non-floating values synchronized with URLs and policy `tested.cli`
- **AND** `pip install` requires `--only-binary=:all:`, `vibe --version` is verified at build time, `/hull-home` is reset empty (`1777`), and no `apt-get` or OpenSpec package appears in the fragment

#### Scenario: Floating or drifted pin is rejected
- **WHEN** `CPYTHON_VERSION` or `MISTRAL_VIBE_VERSION` is floating, `MISTRAL_VIBE_VERSION` diverges from `policy['tested']['cli']`, or a CPython checksum or `--only-binary=:all:` is removed
- **THEN** the static product and agent image-pin tests fail naming the rule

### Requirement: Vibe build inputs
The shared core SHALL hash `network/revisions.py`, which the image copies, into the `build-inputs-hash` label with the other shared inputs. The product definition SHALL declare no `agent_build_args` hook and SHALL add no build argument. The launcher SHALL refuse an image whose label differs from the current inputs as stale before creating, building, or pulling anything.

#### Scenario: Revision module change makes the image stale
- **WHEN** only `network/revisions.py` of an installation differs from the inputs the runtime image was built from
- **THEN** the launch exits 1 with the stale-image message naming `--hull-build` and creates, builds, or pulls nothing

#### Scenario: No build hook in the definition
- **WHEN** `products/hull-jasper/agent/hooks.sh` is checked
- **THEN** it defines no `agent_build_args` function

### Requirement: Vibe runtime image build CA trust
Both the CPython `curl` download step and the Mistral Vibe `pip install` step SHALL mount the optional `build-ca` secret (`required=false`), build a temporary CA bundle from `/etc/ssl/certs/ca-certificates.crt` with a guarded append of `/run/secrets/build-ca`, pass it via `--cacert` (with `--proto-redir '=https'`) or `PIP_CERT`, and remove the temporary bundle in the same `RUN` step. No `ENV`, `ARG`, `COPY`, or `ADD` SHALL persist CA trust.

#### Scenario: Host CA trusted during both build fetches
- **WHEN** the operator trusts a host CA and passes it as the `build-ca` secret
- **THEN** both `curl` (CPython download) and `pip install` (Mistral Vibe wheels) verify TLS against the image roots plus that bundle, and no temporary bundle remains in the image

#### Scenario: Missing or persisted build CA handling is rejected
- **WHEN** the recipe drops the optional `build-ca` mount, removes the guarded append, omits `--cacert` or `PIP_CERT`, keeps a temporary bundle after its `RUN` step, or sets `PIP_CERT` in `ENV` or `ARG`
- **THEN** `tests/test_products.py` and `tests/products/hull-jasper/test_image_pins_agent.py` fail naming the rule
