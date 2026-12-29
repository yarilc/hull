# agent-hull-slate Specification

## Purpose

Define what the `hull-slate` product adds for OpenCode to the product capabilities: its HOME and XDG layout, bind paths and optional integrations, the environment allowlist and provider variable sets, the documentation of exposure controls, the YOLO permission, the outer boundary around OpenCode's services and tools, the unified `opencode` provider profile, its session settings and standalone server mode, its state paths, and its runtime image.

## Requirements

### Requirement: Consistent effective HOME and XDG layout
Sessions SHALL mount OpenCode's validated host configuration, data and state directories read/write at `/hull-home/.config/opencode`, `/hull-home/.local/share/opencode` and `/hull-home/.local/state/opencode`, resolved to physical paths; host `XDG_*_HOME` SHALL NOT relocate them. `.cache/opencode` SHALL be the project guest cache and `.local/share/opencode/log` per-session guest scratch. The configuration override and the desktop defaults SHALL follow `persistent-state`.

#### Scenario: Default OpenCode directories
- **WHEN** a native Linux session starts without `HULL_SLATE_STATE_DIR`
- **THEN** the caller's fixed host OpenCode directories mount below `/hull-home` at the OpenCode paths, `/hull-home/.cache/opencode` is the executable project guest cache, and `/hull-home/.local/share/opencode/log` is per-session guest scratch

#### Scenario: Nonstandard HOME, host XDG variables and symlinks
- **WHEN** the host sets `XDG_CONFIG_HOME` and `XDG_DATA_HOME`, or an OpenCode directory resolves through a symlink
- **THEN** the physical fixed host directories below the caller's home are mounted and host XDG values do not relocate them

#### Scenario: Configuration directory override
- **WHEN** `HULL_SLATE_CONFIG_DIR` names a private absolute directory
- **THEN** that directory is mounted at `/hull-home/.config/opencode` and the session names it in `HULL_SLATE_CONFIG_DIR`; a relative value fails before engine queries

#### Scenario: Shared state under verified desktop root
- **WHEN** a managed macOS or Windows session uses shared state and a verified host sandbox root
- **THEN** configuration comes from `<host_root>/hull-slate/config` and OpenCode data and state come from their XDG-relative paths under `<host_root>/shared`, while `.cache/opencode` comes from guest cache inside the machine

### Requirement: Physical bind paths and integration boundaries
Host-writable mounts SHALL be limited to the workspace, the state that `persistent-state` selects (OpenCode's configuration, data and state directories in shared mode, or the isolated home) and the toolchain state of `toolchain-state`. The opted-in `.agents` and `/etc/opencode` mounts SHALL be read-only. Host home, `.claude`, SSH/AWS/Docker directories, global Git configuration and Podman configuration SHALL NOT be implicitly mounted.

#### Scenario: Optional integrations
- **WHEN** integration directories are opted in and exist
- **THEN** they are mounted read-only at their intended destinations
- **AND** host home, `.claude`, SSH/AWS/Docker directories, global Git configuration and Podman configuration are not implicitly mounted

### Requirement: Explicit environment allowlist without credential arguments
Besides the shared base allowlist and the names in `HULL_SLATE_ENV_VARS` (`container-launcher`), the wrapper SHALL forward by name only the OpenCode native variables allowed for the mode and the variable set that `HULL_SLATE_PROVIDER` selects. No credential value SHALL appear in wrapper-generated Podman arguments. `docs/opencode.md` SHALL state that container processes and engine inspection can still observe forwarded credentials.

#### Scenario: Credential forwarding
- **WHEN** a key of the selected provider, `OPENCODE_SERVER_PASSWORD`, a key of another provider and an unlisted variable are set
- **THEN** the selected key and the password reach the session by name and are absent from wrapper-generated Podman arguments
- **AND** the other provider's key and the unlisted value are not forwarded
- **AND** `docs/opencode.md` states that container processes and engine inspection can still observe forwarded credentials

### Requirement: Optional integrations require exact opt-in
The product definition SHALL mount `/etc/opencode` read-only only for exact `HULL_SLATE_SYSTEM_CONFIG=1`; any other value, including empty, `true` or `yes`, SHALL leave the directory unmounted. An opt-in whose directory does not exist SHALL stop with status 1 and name the variable and the path.

#### Scenario: System config opt-in
- **WHEN** `HULL_SLATE_SYSTEM_CONFIG=1` is set and `/etc/opencode` exists
- **THEN** `/etc/opencode` is mounted read-only
- **AND** a write attempt inside the session fails

#### Scenario: Non-exact system config opt-in value
- **WHEN** `HULL_SLATE_SYSTEM_CONFIG` is set to a value other than `1`
- **THEN** `/etc/opencode` is not mounted and startup continues

#### Scenario: Missing system config directory
- **WHEN** `HULL_SLATE_SYSTEM_CONFIG=1` is set and `/etc/opencode` does not exist
- **THEN** the wrapper exits with status 1 naming `HULL_SLATE_SYSTEM_CONFIG` and the path, without engine query, state creation or image operation

### Requirement: Provider credentials follow the selected provider
`HULL_SLATE_PROVIDER` SHALL optionally select one provider whose variable set a `provider`, `audited` or `unrestricted` session forwards by name. Accepted values SHALL be the 31 fixed-host providers of `docs/providers.md` that have a POSIX credential variable, `amazon-bedrock`, `azure`, and `none` (the default when unset). Unselected provider variables, `GH_TOKEN`, and `GITHUB_TOKEN` SHALL NOT be forwarded unless listed in `HULL_SLATE_ENV_VARS`. Offline and mirror modes SHALL forward none.

#### Scenario: Profile variable sets
- **WHEN** a supported `HULL_SLATE_PROVIDER` value is selected in `provider`, `audited` or `unrestricted` mode
- **THEN** the nonempty variables of that provider's documented set (as listed in `docs/providers.md`) are forwarded by name, with `OPENAI_BASE_URL` forwarded only in `audited` and `unrestricted` modes and `none` forwarding no variable

#### Scenario: Selected provider
- **WHEN** `HULL_SLATE_PROVIDER=anthropic` is set in `provider`, `audited` or `unrestricted` mode and `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, and `GH_TOKEN` are set on the host
- **THEN** only `ANTHROPIC_API_KEY` among them reaches the session, by name

#### Scenario: Profile with several variables
- **WHEN** `HULL_SLATE_PROVIDER=amazon-bedrock` is set in `unrestricted` mode and some of its variables are set on the host
- **THEN** each nonempty variable of that profile reaches the session by name and unset ones are omitted

#### Scenario: No provider selected
- **WHEN** `HULL_SLATE_PROVIDER` is unset or `none`
- **THEN** no provider variable, `GH_TOKEN`, or `GITHUB_TOKEN` reaches the session, and no notice is printed
- **AND** credentials stored by `opencode auth login` in the mounted OpenCode data directory remain usable

#### Scenario: Unsupported provider value
- **WHEN** `HULL_SLATE_PROVIDER` is empty, differs in case, or names an unsupported provider
- **THEN** the wrapper exits with status 1 naming the variable and listing the accepted values, before any engine query or state creation

#### Scenario: Base-URL overrides by mode
- **WHEN** `offline` or `mirror` mode runs with `HULL_SLATE_PROVIDER=openai` and `OPENAI_API_KEY` set on the host, or `provider` mode runs with `HULL_SLATE_PROVIDER=openai` and both `OPENAI_API_KEY` and `OPENAI_BASE_URL` set on the host
- **THEN** `offline` and `mirror` modes forward no provider variable, and `provider` mode forwards `OPENAI_API_KEY` by name while omitting `OPENAI_BASE_URL`

#### Scenario: Audited provider and base-URL forwarding
- **WHEN** `audited` mode runs with `HULL_SLATE_PROVIDER=openai`, `OPENAI_API_KEY` and `OPENAI_BASE_URL` set on the host, or with `HULL_SLATE_PROVIDER=anthropic` and `ANTHROPIC_API_KEY` set on the host
- **THEN** the selected provider's nonempty variables and, for `openai`, `OPENAI_BASE_URL` reach the session by name, and another provider's variables do not

#### Scenario: Provider without a POSIX credential variable
- **WHEN** `HULL_SLATE_PROVIDER=302ai` is set
- **THEN** the wrapper exits with status 1 naming the variable and listing the accepted values, before any engine query or state creation
- **AND** `docs/providers.md` names `opencode auth login` as the 302.AI credential method

### Requirement: Exposure controls are documented
Wrapper help SHALL name `HULL_SLATE_PROVIDER`, `HULL_SLATE_ENV_VARS`, `HULL_SLATE_AGENTS_DIR`, `HULL_SLATE_SYSTEM_CONFIG`, the accepted `HULL_SLATE_PROVIDER` values and `docs/providers.md`. `docs/opencode.md` SHALL document the four variables, state that `~/.claude` is never mounted, and state which variables the Windows entry forwards. `docs/providers.md` SHALL list the 32 supported providers with their enabled hosts.

#### Scenario: Operator reads wrapper help
- **WHEN** the operator runs `--hull-help`
- **THEN** the output names the four variables, the accepted `HULL_SLATE_PROVIDER` values, and `docs/providers.md`

#### Scenario: Operator reads the provider catalog
- **WHEN** the operator opens `docs/providers.md`
- **THEN** it lists every provider included in the `opencode` profile with its enabled HTTPS:443 host and credential variable, and documents why excluded providers (dynamic-host cloud, browser-callback OAuth, local servers) are outside the base profile

#### Scenario: Operator reads about variables from Windows
- **WHEN** the operator reads `docs/opencode.md` or `docs/providers.md` about the Windows entry
- **THEN** it states that the entry forwards every `OPENCODE_*` variable and the API-key variables of the fixed-host providers, that the Amazon Bedrock and Azure variables, `OPENAI_BASE_URL` and any other variable need `HULL_SLATE_ENV_VARS` there, and that path values must be distribution paths

### Requirement: OpenCode YOLO flag
When `HULL_SLATE_YOLO` is enabled, an OpenCode session SHALL receive `OPENCODE_CONFIG_CONTENT={"permissions":[{"action":"*","resource":"*","effect":"allow"}]}`. A nonempty host `OPENCODE_CONFIG_CONTENT` SHALL conflict and stop with status 1 explaining that the two cannot be combined.

#### Scenario: Bypass scope
- **WHEN** YOLO is enabled and the OpenCode configuration contains `ask` or `deny` rules for user tools (such as `read` or `shell`)
- **THEN** OpenCode auto-approves those permission requests across every subcommand, including configured `deny` rules, leaving only OpenCode's built-in trailing rules untouched

#### Scenario: YOLO enabled
- **WHEN** `HULL_SLATE_YOLO=TRUE` is set
- **THEN** `opencode debug agents --standalone` reports `{"action":"*","resource":"*","effect":"allow"}` after user-configured permission rules on the `build` agent
- **AND** the mounts and forwarded names equal those of the same launch without YOLO

#### Scenario: Conflicting permission input
- **WHEN** YOLO is enabled for an OpenCode session and a nonempty `OPENCODE_CONFIG_CONTENT` is set on the host
- **THEN** the wrapper exits with status 1 explaining that the two cannot be combined, before any engine query

### Requirement: OpenCode local services and tools under the outer boundary
OpenTUI, the local OpenCode server, LSP servers, formatters, plugins, and local MCP servers SHALL run under the guard in offline, mirror, audited, and provider modes, limited to own-loopback TCP, pipes, and connected socket pairs. A component needing a named Unix socket, host service, or unapproved endpoint SHALL fail with documented guidance. OpenCode permissions and YOLO SHALL NOT broaden or weaken the guard.

#### Scenario: Interactive session in a restricted mode
- **WHEN** OpenTUI starts in a PTY in offline, mirror, audited, or provider mode, connects to its local server, and quits
- **THEN** the interface renders and exits cleanly, with the server reached over loopback without the relay

#### Scenario: Component needs an unavailable transport
- **WHEN** an LSP server, plugin, or local MCP server requires a named Unix socket, a host service, or an unapproved remote host
- **THEN** that component fails while the session and its outer restrictions stay unchanged
- **AND** `docs/opencode.md` and the validation record name the component and the failure

#### Scenario: Permission bypass enabled
- **WHEN** `HULL_SLATE_YOLO` or `OPENCODE_CONFIG_CONTENT` allows every tool
- **THEN** the outer guard, network, and proxy restrictions remain unchanged

### Requirement: Unified OpenCode provider profile
Provider mode SHALL provide a single base protected profile named `opencode` covering the 32 fixed-host HTTPS:443 inference providers compatible with `hull-slate` (measured against the pinned OpenCode release). Wildcards SHALL NOT be used. The complete list of supported providers and enabled hosts SHALL be documented in `docs/providers.md`.

#### Scenario: Approved hosts only
- **WHEN** the `opencode` provider profile is selected
- **THEN** only the 32 approved fixed HTTPS:443 provider hosts recorded in `agent/policies/default.json` are reachable
- **AND** unrelated feature hosts (such as `models.opencode.ai`), unapproved domains, and private or loopback addresses remain denied

#### Scenario: Profile host inventory
- **WHEN** `agent/policies/default.json` is validated
- **THEN** its `opencode` profile lists the exact measured HTTPS:443 host inventory, records the pinned OpenCode version and source date, and matches `agent/profile.json` and `docs/providers.md`

#### Scenario: Credentials in provider mode
- **WHEN** a provider session runs with the `opencode` profile
- **THEN** the variable set that `HULL_SLATE_PROVIDER` selects and the names in `HULL_SLATE_ENV_VARS` reach the container by name, without their values in engine arguments
- **AND** credentials stored by `opencode auth login` in the mounted OpenCode data directory remain usable
- **AND** offline sessions receive no provider credential from the wrapper

### Requirement: Generic OpenCode image
The image SHALL provide `opencode` and SHALL NOT contain a user name, UID, GID or home derived from the caller.

#### Scenario: OpenCode image inventory
- **WHEN** image verification runs in a session as the mapped non-root user with the operator toolchain library disabled
- **THEN** `opencode` is available and the image metadata defines no user-specific build argument

#### Scenario: Interactive interface on glibc
- **WHEN** OpenTUI starts in a PTY on the generic image with the executable `/tmp`
- **THEN** the interface renders and quits cleanly

### Requirement: Nano keeps no history in the image
The product image SHALL keep the shared base step of `Containerfile.base`, which appends `unset historylog` to `/etc/nanorc` after its package installation, and its `Containerfile.agent` SHALL NOT write `/etc/nanorc`, so that nano in a session keeps no search or replace history in the session home or an isolated state directory.

#### Scenario: Composed recipe
- **WHEN** the product's image pin tests check its composed `Containerfile`
- **THEN** the base step that runs `apt-get install` appends `unset historylog` to `/etc/nanorc` after that command, and no fragment step writes `/etc/nanorc`

#### Scenario: Built image
- **WHEN** a session started from the runtime image reads `/etc/nanorc` as the mapped non-root user
- **THEN** the last `set historylog` or `unset historylog` directive in that file is `unset historylog`, and `nano --version` exits with status 0

### Requirement: OpenCode build inputs
The shared core SHALL hash `network/revisions.py`, which the image copies, into the `build-inputs-hash` label with the other shared inputs. The product definition SHALL declare no `agent_build_args` hook and SHALL add no build argument. The launcher SHALL refuse an image whose label differs from the current inputs as stale, before it creates, builds or pulls anything.

#### Scenario: Revision module change makes the image stale
- **WHEN** only `network/revisions.py` of an installation differs from the inputs the runtime image was built from
- **THEN** the launch exits 1 with the stale-image message that names `--hull-build`
- **AND** no container is created, built or pulled

#### Scenario: Unchanged inputs keep the image current
- **WHEN** the image label equals the hash of `Containerfile`, `.containerignore`, `network/relay.py`, `network/mux.py` and `network/revisions.py`
- **THEN** the launch uses the image without a rebuild

#### Scenario: No build hook in the definition
- **WHEN** `products/hull-slate/agent/hooks.sh` is checked
- **THEN** it defines no `agent_build_args` function

### Requirement: OpenCode XDG bases from the product definition
Every session SHALL receive `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME` and `XDG_STATE_HOME` at `/hull-home/.config`, `/hull-home/.local/share`, `/hull-home/.cache` and `/hull-home/.local/state`. These names SHALL be reserved for `HULL_SLATE_ENV_VARS`.

#### Scenario: Fixed XDG bases
- **WHEN** a session starts with `XDG_CONFIG_HOME=/srv/config` on the host, or with `XDG_DATA_HOME` listed in `HULL_SLATE_ENV_VARS`
- **THEN** the session has the four XDG bases below `/hull-home`
- **AND** the forwarding list skips `XDG_DATA_HOME` with a notice

### Requirement: OpenCode restricted settings from the product definition
Offline, mirror, audited and provider sessions SHALL receive `OPENCODE_DISABLE_AUTOUPDATE=1` and `OPENCODE_DISABLE_MODELS_FETCH=1`. Removed OpenCode v1 switches (`OPENCODE_DISABLE_DEFAULT_PLUGINS`, `OPENCODE_DISABLE_LSP_DOWNLOAD`, and `OPENCODE_DISABLE_SHARE`) SHALL NOT be set by the launcher.

#### Scenario: Restricted settings
- **WHEN** an offline, mirror, audited or provider OpenCode session starts
- **THEN** it has `OPENCODE_DISABLE_AUTOUPDATE=1` and `OPENCODE_DISABLE_MODELS_FETCH=1`

### Requirement: OpenCode native variables from the product definition
Every session SHALL forward, by name when set, `OPENCODE_CONFIG`, `OPENCODE_CONFIG_DIR`, `OPENCODE_CONFIG_CONTENT`, `OPENCODE_CLI_CONFIG_CONTENT`, and `OPENCODE_SERVER_PASSWORD`. Unrestricted sessions SHALL also forward `OPENCODE_DISABLE_AUTOUPDATE`, `OPENCODE_DISABLE_MODELS_FETCH`, and `OPENCODE_DISABLE_FREE_MODELS`. Removed v1 names (`OPENCODE_PERMISSION`, `OPENCODE_SERVER_USERNAME`) SHALL be omitted. No value SHALL appear in engine arguments.

#### Scenario: Native variables by name
- **WHEN** an unrestricted session starts with `OPENCODE_CONFIG_CONTENT`, `OPENCODE_CLI_CONFIG_CONTENT`, `OPENCODE_DISABLE_MODELS_FETCH`, and `OPENCODE_DISABLE_FREE_MODELS` set on the host
- **THEN** each reaches the session by name and its value is absent from engine arguments
- **AND** in offline, mirror, audited, or provider mode `OPENCODE_DISABLE_MODELS_FETCH` has the protected value `1`

### Requirement: OpenCode variables forwarded from the Windows entry
`native.forwarded_env` in `agent/profile.json` SHALL name the `OPENCODE_` prefix and every variable of the fixed-host providers' `HULL_SLATE_PROVIDER` sets that the prefix does not cover, except `OPENAI_BASE_URL`, and no other variable. The Amazon Bedrock and Azure variables, `OPENAI_BASE_URL` and every other variable SHALL reach the distribution from the Windows entry only through `HULL_SLATE_ENV_VARS`.

#### Scenario: Forwarding list matches the provider sets
- **WHEN** `agent/profile.json` is checked against the provider variable sets of the product's hooks
- **THEN** `native.forwarded_env` holds `OPENCODE_` and exactly the other fixed-host provider variables, `GOOGLE_API_KEY` included
- **AND** it names no variable that no provider set holds, such as `AI_302_API_KEY`

#### Scenario: Google key from PowerShell
- **WHEN** `$env:HULL_SLATE_PROVIDER = 'google'` and `$env:GOOGLE_API_KEY` are set in PowerShell and a provider session starts through the Windows entry
- **THEN** the launcher in the distribution receives `GOOGLE_API_KEY`, and the session receives it by name as on Linux

### Requirement: OpenCode standalone server mode from the product definition
`agent_command_args` SHALL prepend `--standalone` for server-backed OpenCode launches so containers never spawn detached daemons or write shared `service.json` files. It SHALL omit `--standalone` when `--standalone` or `--server` is already supplied, or on subcommands that reject or disallow it.

#### Scenario: Server-backed launch receives standalone
- **WHEN** an OpenCode session launches the default TUI or a server-backed subcommand (such as `run`, `models`, `auth`, `session`, `debug agents`, `debug config`, `mcp list`, or `plugin list`) without `--standalone` or `--server`
- **THEN** the launcher prepends `--standalone` before the forwarded caller arguments in every network mode

#### Scenario: Explicit server or standalone flag preserved
- **WHEN** the caller passes `--standalone`, `--server <url>`, or `--server=<url>`
- **THEN** the launcher does not inject a second `--standalone`

#### Scenario: Local-only subcommand omits standalone
- **WHEN** the caller invokes `service`, `upgrade`, `update`, `uninstall`, `acp`, `pair`, `serve`, `machine`, bare `debug`/`mcp`/`plugin`, `debug paths`, `debug heap-dump`, `mcp add`, `plugin add`, or `plugin remove`
- **THEN** the launcher omits `--standalone` so OpenCode does not reject it

### Requirement: Runtime image entrypoint
The runtime image SHALL use `opencode` as its entrypoint.

#### Scenario: Image entrypoint
- **WHEN** a container starts from the runtime image
- **THEN** its entrypoint is `opencode`

### Requirement: OpenCode state paths
The product SHALL apply the `persistent-state` requirements with its own names: `HULL_SLATE_STATE_DIR` selects isolated state, `HULL_SLATE_CONFIG_DIR` overrides the shared configuration directory, `$HOME/.config/opencode` is the shared default and `/hull-home/.config/opencode` the mount point and isolated configuration directory, in place of `HULL_CORE_STATE_DIR`, `HULL_CORE_CONFIG_DIR`, `$HOME/.config/hull-core` and `/hull-home/.config/hull-core`.

#### Scenario: Shared default
- **WHEN** a session starts with `HULL_SLATE_STATE_DIR` and `HULL_SLATE_CONFIG_DIR` unset on native Linux
- **THEN** host `$HOME/.config/opencode` is mounted read/write at `/hull-home/.config/opencode` below a fresh guest scratch `/hull-home`

#### Scenario: Isolated home
- **WHEN** `HULL_SLATE_STATE_DIR` names a dedicated state directory and host `HULL_SLATE_CONFIG_DIR` is unset or empty
- **THEN** the container uses `HOME=/hull-home` and `HULL_SLATE_CONFIG_DIR=/hull-home/.config/opencode`, and a simultaneous nonempty host `HULL_SLATE_CONFIG_DIR` fails before launch

#### Scenario: Private configuration directory
- **WHEN** the shared configuration directory, the isolated home or its existing `.config/opencode` directory grants group or other access outside a verified Windows sandbox data directory
- **THEN** the launch fails with the product prefix and names the path, without repairing permissions
