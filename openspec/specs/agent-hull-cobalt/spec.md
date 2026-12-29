# agent-hull-cobalt Specification

## Purpose

Define what the `hull-cobalt` product adds for Antigravity to the product capabilities: account sign-in, credentials and logout, API key forwarding, its authentication profiles and measured hosts, the telemetry exception, its session settings and restricted-session TLS setting, the YOLO flag, its state paths, and its runtime image: the official `agy` CLI and its dependencies, managed upgrades, the build inputs and the release download's host CA trust.

## Requirements

### Requirement: Desktop independent account login
The container SHALL support Google's remote authentication flow with a URL and manual code. It SHALL start no D-Bus session, Secret Service or keyring, in any network mode, so that `agy` uses its file token storage. It SHALL avoid dependencies on the host browser, bus and keyring, and SHALL add no port, host-network or Unix-socket exception for sign-in. Advanced setup SHALL be able to start this sign-in through the installed wrapper, and basic setup SHALL name the command that starts it.

#### Scenario: First interactive login
- **WHEN** a user starts the CLI with empty state in a terminal without a host display or desktop services
- **THEN** they receive a URL usable in an external browser and can complete login by entering the code in the terminal

#### Scenario: No bus or keyring in the session
- **WHEN** an account session starts in any mode
- **THEN** no D-Bus or keyring process runs, `DBUS_SESSION_BUS_ADDRESS` is unset, and no keyring passphrase is requested

#### Scenario: Sign-in in provider mode
- **WHEN** a user signs in under the `google-account` profile in provider mode
- **THEN** token exchange reaches only the profile's hosts through the relay, and the browser step stays on the host

#### Scenario: Sign-in started from setup
- **WHEN** the operator selects the `account` method in `--hull-advanced-setup` and accepts the sign-in offer
- **THEN** the installed wrapper starts `agy` interactively with the saved mode and policies, and the operator completes the URL and code flow there
- **AND** the tokens are stored in the selected state as for any other interactive sign-in

#### Scenario: Sign-in after basic setup
- **WHEN** `--hull-setup` completes with the `account` method
- **THEN** it starts no `agy` session and names the command that opens `agy` for sign-in: the managed command, the Mac command or `hull-cobalt.ps1`
- **AND** the first interactive session started with that command offers the URL and code flow unless the selected state already holds a sign-in

#### Scenario: Sign-in from the Windows entry
- **WHEN** a user starts `hull-cobalt.ps1` from a project folder on a Windows drive, with no sign-in in the selected state of the Podman machine
- **THEN** `agy` shows the sign-in URL in the PowerShell window, the user opens it in a Windows browser and enters the code in that window
- **AND** the tokens are stored in the selected state in the machine distribution, separate from any Antigravity or Gemini state on Windows, and a later session from Windows reuses them

### Requirement: Persistent credentials and logout
The container SHALL retain `agy` account tokens and authentication profiles as files in the selected persistent state with access limited to the user. Documentation SHALL state that these files are protected only by Unix permissions, not by a passphrase, and SHALL respect the CLI's native logout behavior. Keyring files from earlier versions SHALL be left in place, unused, with removal guidance.

#### Scenario: Login reused after restart
- **WHEN** login has completed and the container is removed and restarted with the same state area, in the same or another network mode
- **THEN** the CLI reuses the session while valid, refreshing its token when needed, without accessing external host credentials

#### Scenario: Logout
- **WHEN** the user runs `/logout` in the CLI authenticated with an account
- **THEN** the session is removed according to Google behavior and does not become authenticated again on restart through automatic host imports

#### Scenario: Earlier keyring sign-in
- **WHEN** a user who signed in through the removed keyring starts a session
- **THEN** `agy` asks for a new sign-in, and the old keyring files are not read, changed or deleted

### Requirement: Explicit API key forwarding
The wrapper SHALL forward `GEMINI_API_KEY` only if present in the caller's environment, without reading it from host files or printing its value: in provider mode only with the `gemini-api` profile, and in offline or unrestricted mode only when `HULL_COBALT_ENV_VARS` lists it. It SHALL document the native `modelProvider: gemini` selection in dedicated configuration and SHALL NOT change it implicitly.

#### Scenario: API key configured
- **WHEN** `modelProvider` is `gemini`, the caller exports `GEMINI_API_KEY`, and the mode is provider with `gemini-api`, or unrestricted with `HULL_COBALT_ENV_VARS=GEMINI_API_KEY`
- **THEN** the CLI receives the key and uses the native provider without starting account login

#### Scenario: Incomplete native configuration
- **WHEN** `modelProvider: gemini` is selected but the key is missing
- **THEN** native CLI diagnostics remain visible without falling back to host credentials or printing secrets

#### Scenario: Key withheld by mode
- **WHEN** the caller exports `GEMINI_API_KEY` in provider mode with `google-account` (also when `HULL_COBALT_ENV_VARS` lists it), or in offline or unrestricted mode without listing it
- **THEN** the key does not reach the container

### Requirement: Antigravity tools under the outer boundary
The `agy` TUI, its headless mode, tools, language server, subagents and its Bubblewrap terminal sandbox SHALL run under the guard, with or without `HULL_COBALT_YOLO`. Their communication SHALL be limited to own-loopback TCP, pipes and connected socket pairs. A component needing a named Unix socket, a D-Bus bus, a host service or an unapproved endpoint SHALL fail with documented guidance; the guard SHALL NOT be weakened for it.

#### Scenario: Interactive session in a restricted mode
- **WHEN** the `agy` TUI starts in a PTY in offline or provider mode and quits
- **THEN** the interface renders and exits cleanly

#### Scenario: Native terminal sandbox under the guard
- **WHEN** `agy` runs a command through its Bubblewrap terminal sandbox in a restricted mode
- **THEN** the command either runs with both outer enforcement layers still active, or the sandbox fails and the outcome is documented
- **AND** no capability, namespace permission or seccomp relaxation is added

#### Scenario: Component needs an unavailable transport
- **WHEN** an extension, MCP server, remote connector, plugin install or tool requires a named Unix socket, a host service or an unapproved remote host
- **THEN** that component fails while the session and its outer restrictions stay unchanged
- **AND** the README and the validation record name the affected workflows

### Requirement: Separate Google account and Gemini API profiles
Provider mode SHALL require a named protected profile that describes the upstream service rather than the model brand. The base profiles SHALL be:
- `google-account`, allowing only the account hosts that `agy` uses after sign-in, each on port 443;
- `gemini-api`, allowing `generativelanguage.googleapis.com:443`.

Hosts SHALL be measured on the pinned `agy` version. Wildcards such as `*.googleapis.com` or `*.google.com`, and shared cloud storage, SHALL NOT be used.

#### Scenario: API profile
- **WHEN** `gemini-api` is selected
- **THEN** only `generativelanguage.googleapis.com:443` is reachable, and the account hosts, telemetry, update checks and unrelated feature hosts are denied

#### Scenario: Account profile
- **WHEN** `google-account` is selected
- **THEN** only its measured hosts are reachable, and `generativelanguage.googleapis.com`, update hosts and the sandbox Cloud Code variants are denied

#### Scenario: Profile inventory is dated
- **WHEN** a profile is shipped
- **THEN** the policy records the `agy` version, the source documentation date and the measured hosts

#### Scenario: Credential follows the profile
- **WHEN** a provider session uses `google-account` and the host sets `GEMINI_API_KEY`
- **THEN** the key is not passed to the container
- **AND** a `gemini-api` session receives `GEMINI_API_KEY` by name, and offline sessions receive no credential from the wrapper

### Requirement: Measured Google account hosts
For `agy` 1.6.4, `google-account` SHALL allow exactly these hosts on port 443:
- `oauth2.googleapis.com`;
- `cloudcode-pa.googleapis.com`;
- `daily-cloudcode-pa.googleapis.com`, the CLI's default Cloud Code endpoint;
- `www.googleapis.com`;
- `aicode.googleapis.com`;
- `www.gstatic.com`;
- `play.googleapis.com`.

Static inventories of 1.6.4 and 1.6.1 and operator-run authenticated sessions measured them. The auto-updater and the sandbox Cloud Code variants SHALL stay denied in every profile.

#### Scenario: Account eligibility check reaches its hosts
- **WHEN** a signed-in `agy` 1.6.4 session under `google-account` runs its eligibility check (`loadCodeAssist` and user information)
- **THEN** the proxy admits the connections to the measured account hosts, and the TLS destination binding applies as for the other allowed hosts

#### Scenario: Unmeasured endpoint variants stay denied
- **WHEN** a `google-account` session connects to `autopush-cloudcode-pa.sandbox.googleapis.com`, `preprod-daily-cloudcode-pa.sandbox.googleapis.com` or the auto-updater
- **THEN** the proxy denies it, and the sanitized diagnostics name the host as `policy-denied`

### Requirement: Profile-scoped telemetry exception
A telemetry host MAY be allowed only in a base profile whose operator-run authenticated session measured it together with that profile's required hosts. It SHALL be disclosed as telemetry, and other profiles SHALL keep denying it. On `agy` 1.6.4 the exception applies only to `play.googleapis.com` under `google-account`.

#### Scenario: Telemetry follows the profile
- **WHEN** `agy` 1.6.4 sends telemetry to `play.googleapis.com`
- **THEN** it is admitted under `google-account` and denied under `gemini-api`
- **AND** provider help, README and `docs/antigravity.md` state that account-mode telemetry reaches Google

### Requirement: Antigravity session settings from the product definition
The product definition SHALL make the core run `/usr/local/bin/hull-cobalt-entrypoint` as the restricted application, while unrestricted `agy` sessions use the image entrypoint. Every session SHALL receive `AGY_CLI_DISABLE_AUTO_UPDATE=true` and SHALL have `DBUS_SESSION_BUS_ADDRESS` removed. The profile SHALL declare executable temporary storage.

#### Scenario: Restricted application
- **WHEN** an offline, mirror or provider `agy` session starts with `HULL_COBALT_YOLO` disabled and the user arguments `-p "a b"`
- **THEN** the guard runs `/usr/local/bin/hull-cobalt-entrypoint -p "a b"` with `a b` as one argument

#### Scenario: Fixed settings
- **WHEN** an Antigravity session starts
- **THEN** it has `AGY_CLI_DISABLE_AUTO_UPDATE=true` and no `DBUS_SESSION_BUS_ADDRESS`

### Requirement: Restricted sessions disable Go GREASE ECH
Every restricted Antigravity session (`offline`, `mirror`, `audited` and `provider`, including `--hull-shell`) SHALL set `GODEBUG=tlsechgrease=0` after toolchain and forwarded variables so `agy` connects without TLS GREASE ECH while the trusted proxy keeps rejecting ECH unchanged. Unrestricted sessions SHALL NOT set `GODEBUG`.

#### Scenario: Provider session disables GREASE ECH
- **WHEN** a provider session starts under `google-account` or `gemini-api` (including `--hull-shell`)
- **THEN** the container receives `GODEBUG=tlsechgrease=0`
- **AND** the trusted proxy still rejects TLS ClientHellos carrying ECH or GREASE ECH extensions

#### Scenario: Mirror, audited and offline sessions disable GREASE ECH
- **WHEN** a `mirror`, `audited` or `offline` session starts
- **THEN** the container receives `GODEBUG=tlsechgrease=0` so tunnel-granted or public HTTPS connections from `agy` do not send GREASE ECH

#### Scenario: Restricted setting wins over toolchain and forwarded variables
- **WHEN** a restricted session starts with a toolchain setting `GODEBUG` or with `HULL_COBALT_ENV_VARS` listing `GODEBUG`
- **THEN** the session keeps `GODEBUG=tlsechgrease=0`
- **AND** `HULL_COBALT_ENV_VARS` skips `GODEBUG` with a notice naming the variable

#### Scenario: Unrestricted session leaves GODEBUG unset
- **WHEN** an `unrestricted` session starts
- **THEN** the launcher does not set `GODEBUG`
- **AND** listing `GODEBUG` in `HULL_COBALT_ENV_VARS` forwards the caller's value by name

### Requirement: Antigravity YOLO flag
`HULL_COBALT_YOLO` SHALL add `--dangerously-skip-permissions` before an `agy` session's unchanged user arguments when enabled, in every network mode.

#### Scenario: Enabled YOLO
- **WHEN** `HULL_COBALT_YOLO` is enabled for an `agy` session with user arguments
- **THEN** the wrapper adds `--dangerously-skip-permissions` before the unchanged user arguments, retaining their order and boundaries

#### Scenario: Native permission arguments
- **WHEN** the caller supplies a native permission flag with wrapper-added YOLO disabled
- **THEN** `agy` receives that flag unchanged and persistent settings retain their existing behavior

#### Scenario: YOLO in a restricted session
- **WHEN** an offline, mirror or provider `agy` session starts with `HULL_COBALT_YOLO=1` and the user arguments `-p "a b"`
- **THEN** the guard runs `/usr/local/bin/hull-cobalt-entrypoint --dangerously-skip-permissions -p "a b"` with `a b` as one argument

### Requirement: Official CLI and compatible Linux runtime
The image SHALL distribute the official Google `agy` CLI for Linux amd64 and arm64 on a base compatible with Google requirements. Each architecture SHALL be installed from a recorded immutable release artifact URL. The artifact SHALL be verified against its recorded SHA-512 before installation. The image SHALL record the installed version.

#### Scenario: Build for a supported architecture
- **WHEN** the image is built for amd64 or arm64
- **THEN** the binary comes from that architecture's recorded artifact, matches its recorded SHA-512, matches the architecture, and `agy --version` reports the recorded version as a non-root user

#### Scenario: Checksum mismatch
- **WHEN** the downloaded artifact does not match its recorded SHA-512
- **THEN** the build fails without installing the binary

#### Scenario: Unsupported architecture
- **WHEN** an architecture without a recorded artifact is requested
- **THEN** the build fails with an explicit diagnosis without installing an incompatible binary

### Requirement: Complete documented toolset
The image SHALL include the Google CLI's installation and runtime dependencies (`gzip`, `libc6`, `libgcc-s1`, `libstdc++6`, `openssl`) and SHALL NOT include a D-Bus daemon, GNOME keyring or libsecret tools. `docs/antigravity.md` SHALL distinguish these dependencies from the project tools that the image also installs.

#### Scenario: Dependency inventory
- **WHEN** image verification runs under a non-root identity
- **THEN** the declared Google dependencies are available, required dynamic libraries are resolvable, `dbus-daemon` and `gnome-keyring-daemon` are absent, and `docs/antigravity.md` distinguishes Google requirements from additional project tools

### Requirement: Antigravity build inputs
The shared core SHALL hash `network/revisions.py`, which the image copies, into the `build-inputs-hash` label with the other shared inputs. The product definition SHALL declare no `agent_build_args` hook and SHALL add no build argument. The launcher SHALL refuse an image whose label differs from the current inputs as stale, before it creates, builds or pulls anything.

#### Scenario: Revision module change makes the image stale
- **WHEN** only `network/revisions.py` of an installation differs from the inputs the runtime image was built from
- **THEN** the launch exits 1 with the stale-image message that names `--hull-build`
- **AND** no container is created, built or pulled

#### Scenario: Unchanged inputs keep the image current
- **WHEN** the image label equals the hash of `Containerfile`, `.containerignore`, `network/relay.py`, `network/mux.py`, `container-entrypoint.sh` and `network/revisions.py`
- **THEN** the launch uses the image without a rebuild

#### Scenario: No build hook in the definition
- **WHEN** `products/hull-cobalt/agent/hooks.sh` is checked
- **THEN** it defines no `agent_build_args` function

### Requirement: Image managed upgrades
The image SHALL disable automatic `agy` updates during sessions. Updates SHALL happen only by changing the recorded inputs and rebuilding the image explicitly. A rebuild after an input change SHALL download the changed artifacts again and verify their checksums; an explicit rebuild without input changes MAY reuse cached layers.

#### Scenario: Session on a read only root filesystem
- **WHEN** an ordinary session starts
- **THEN** `agy` uses the image binary without attempting to replace it and writes state or caches only to the designated paths

#### Scenario: Refresh requested
- **WHEN** `--hull-build` is requested after the recorded version or checksum changed
- **THEN** the build downloads the recorded artifacts again, verifies their checksums and labels the image with the new build-inputs hash
- **AND** the installed version equals the recorded version rather than the latest published release

### Requirement: Release artifact download honors the opt-in host CA
The recipe's download of the recorded agy release artifact SHALL verify TLS against the image's CA certificates plus the operator's selected CA bundle only when host CA trust is enabled, supplied as the same optional `build-ca` build secret. The artifact SHALL still be verified against its recorded SHA-512. Neither bundle SHALL remain in the image.

#### Scenario: TLS-intercepting network with host CA trust
- **WHEN** the runtime image is built with host CA trust enabled and a bundle that includes the network's interception CA
- **THEN** the artifact download verifies against that bundle, the SHA-512 check passes and the build completes

#### Scenario: Host CA trust disabled
- **WHEN** the runtime image is built without host CA trust
- **THEN** the download verifies only against the image's CA certificates

#### Scenario: Tampered artifact
- **WHEN** the downloaded artifact does not match the recorded SHA-512
- **THEN** the build fails, whatever CA bundle was used

### Requirement: Runtime image entrypoint
The runtime image SHALL use `/usr/local/bin/hull-cobalt-entrypoint` as its entrypoint.

#### Scenario: Image entrypoint
- **WHEN** a container starts from the runtime image
- **THEN** its entrypoint is `/usr/local/bin/hull-cobalt-entrypoint`

### Requirement: Antigravity state paths
The product SHALL apply the `persistent-state` requirements with its own names: `HULL_COBALT_STATE_DIR` selects isolated state, `HULL_COBALT_CONFIG_DIR` overrides the shared configuration directory, `$HOME/.gemini` is the shared default and `/hull-home/.gemini` the mount point and isolated configuration directory, in place of `HULL_CORE_STATE_DIR`, `HULL_CORE_CONFIG_DIR`, `$HOME/.config/hull-core` and `/hull-home/.config/hull-core`.

#### Scenario: Shared default
- **WHEN** a session starts with `HULL_COBALT_STATE_DIR` and `HULL_COBALT_CONFIG_DIR` unset on native Linux
- **THEN** host `$HOME/.gemini` is mounted read/write at `/hull-home/.gemini` below a fresh guest scratch `/hull-home`

#### Scenario: Isolated home
- **WHEN** `HULL_COBALT_STATE_DIR` names a dedicated state directory and host `HULL_COBALT_CONFIG_DIR` is unset or empty
- **THEN** the container uses `HOME=/hull-home` and `HULL_COBALT_CONFIG_DIR=/hull-home/.gemini`, and a simultaneous nonempty host `HULL_COBALT_CONFIG_DIR` fails before launch

#### Scenario: Private configuration directory
- **WHEN** the shared configuration directory, the isolated home or its existing `.gemini` directory grants group or other access outside a verified Windows sandbox data directory
- **THEN** the launch fails with the product prefix and names the path, without repairing permissions
