# agent-hull-opal Specification

## Purpose

Define what the `hull-opal` product adds for Rovo Dev to the product capabilities: command dispatch, the managed approval preference and its scope, the verified ACLI installation, private state, exact provider destinations, the confidentiality of the maintainer diagnostic spike, its state paths, and its runtime image: the entrypoint, the build inputs and the ACLI download's trust of the optional build CA.

## Requirements

### Requirement: Rovo Dev command dispatch

The wrapper SHALL invoke `acli rovodev` and forward user arguments in their original order and boundaries. It SHALL NOT expose unrelated ACLI application commands as wrapper commands. When the Opal approval preference is enabled, it SHALL add the native `--yolo` option to ordinary `run` sessions.

#### Scenario: Arguments reach Rovo Dev unchanged

- **WHEN** the operator invokes `hull-opal` with Rovo Dev arguments, including arguments containing spaces
- **THEN** the session runs `acli rovodev` followed by exactly those arguments, with the wrapper's YOLO option added only for an ordinary `run` session with the preference enabled

#### Scenario: Account login uses the Rovo Dev command

- **WHEN** the operator invokes `hull-opal auth login`, regardless of the Opal approval preference
- **THEN** the session runs `acli rovodev auth login`

#### Scenario: Start a session with the saved or explicit YOLO preference enabled

- **WHEN** the effective preference is enabled and the operator invokes `hull-opal` without native arguments or uses the explicit `run` subcommand
- **THEN** the native command starts with `acli rovodev run --yolo`
- **AND** arguments following an explicit `run`, including empty arguments, spaces and argument separators, are forwarded in order

#### Scenario: The operator supplies a native permission flag

- **WHEN** the effective Opal approval preference is disabled and the operator passes `--yolo` or `--disable-permission-checks` to `hull-opal run`
- **THEN** the wrapper forwards the supplied option to Rovo Dev

#### Scenario: Shell, qualification, and other native commands

- **WHEN** the effective preference is enabled and the operator requests a Hull shell, a qualification probe, or a native command other than `run`
- **THEN** the wrapper dispatches that request without adding the YOLO option

### Requirement: Managed Rovo Dev approval preference
`HULL_OPAL_YOLO` SHALL control automatic insertion of Rovo Dev's `--yolo` approval flag for an ordinary session. With no saved preference and no override, the wrapper SHALL use native approvals unless the caller passes a native option.

#### Scenario: Preference enabled or disabled
- **WHEN** the operator sets `HULL_OPAL_YOLO` to an enabled or disabled value
- **THEN** the wrapper enables or disables `--yolo` insertion for that invocation, overriding any saved preference

#### Scenario: Direct launch with no override
- **WHEN** the operator invokes the wrapper without managed preferences or a `HULL_OPAL_YOLO` override
- **THEN** the wrapper uses native approvals unless the caller passes a native option

### Requirement: Scope of Rovo Dev YOLO mode
Opal's YOLO preference SHALL use the native Rovo Dev permission flag for file operations and Bash commands.

#### Scenario: Permissions for integrations
- **WHEN** a YOLO session invokes a tool that accesses Atlassian data or a user-configured MCP server
- **THEN** Rovo Dev applies the tool's configured permissions

### Requirement: Verified ACLI release installation

The runtime image SHALL install an official ACLI binary matching the container architecture from a versioned source with a recorded cryptographic checksum. Builds SHALL NOT use floating `latest` inputs or execute a remote installer script. After build-time steps, `/hull-home` SHALL be empty with mode `1777`.

#### Scenario: Supported Linux architecture

- **WHEN** the image is built for Linux AMD64 or ARM64
- **THEN** the build selects the corresponding official binary and verifies its recorded checksum before installation

#### Scenario: Changed or undeclared binary

- **WHEN** a downloaded binary does not match its recorded checksum or the architecture has no pinned input
- **THEN** the build fails without installing the binary

#### Scenario: Clean image home directory

- **WHEN** the runtime image finishes building after running build-time `acli` and package-installation commands as `root`
- **THEN** `/hull-home` in the resulting image exists with mode `1777` and contains no residual files or root-owned subdirectories such as `.config` or `.npm`

#### Scenario: Floating input or remote installer is rejected by the pin checks

- **WHEN** a recipe downloads ACLI from the floating `latest` URL or pipes a download into a shell
- **THEN** the credential-free image pin checks report a violation

### Requirement: Private Rovo Dev state

The wrapper SHALL declare Rovo Dev's persistent state as `.rovodev` and `.config/acli`, and its downloaded plugin runtime `.local/share/acli` as an executable profile guest cache directory (`native.cache_dirs`, `exec: true`).

#### Scenario: Rovo Dev state paths

- **WHEN** a session starts in shared state mode
- **THEN** the wrapper mounts host `.rovodev` at `/hull-home/.rovodev` and host `.config/acli` at `/hull-home/.config/acli` inside the session

#### Scenario: Plugin runtime on the executable guest cache

- **WHEN** a session starts in shared or isolated state mode
- **THEN** `/hull-home/.local/share/acli` is backed by the project's native guest cache for that state scope, and the host `~/.local/share/acli` is neither mounted nor created
- **AND** downloaded plugin binaries execute there and stay available to later sessions of the same project

### Requirement: Exact Rovo Dev provider destinations

Provider sessions SHALL admit only verified Rovo Dev and account destinations recorded in the protected policy. The shipped `rovodev-account` profile SHALL admit exactly `as.atlassian.com:443`, `api.atlassian.com:443`, `api.statsig.com:443`, `mcp.atlassian.com:443`, and `acli.atlassian.com:443`. A required destination that cannot be represented safely SHALL stop the launch with actionable guidance. The wrapper SHALL NOT fall back to unrestricted networking.

#### Scenario: Verified provider destination

- **WHEN** the selected policy contains an exact hostname and port observed or documented for the selected Rovo Dev account flow
- **THEN** provider networking permits that destination subject to the shared TLS and proxy controls

#### Scenario: Shipped profile allows the account, API and Statsig HTTPS destinations

- **WHEN** a provider session using the shipped `rovodev-account` profile requests an HTTPS connection to `as.atlassian.com:443`, `api.atlassian.com:443`, or `api.statsig.com:443`
- **THEN** the proxy permits the connection subject to the shared TLS and proxy controls
- **AND** the proxy denies requests to host and port pairs outside the shipped profile

#### Scenario: Shipped profile allows the Atlassian MCP HTTPS destination

- **WHEN** a provider session using the shipped `rovodev-account` profile requests an HTTPS connection to `mcp.atlassian.com:443`
- **THEN** the proxy permits the connection subject to the shared TLS and proxy controls
- **AND** the proxy denies requests to `mcp.atlassian.com` on any other port under that profile

#### Scenario: Shipped profile allows the Rovo Dev plugin download destination

- **WHEN** a provider session using the shipped `rovodev-account` profile requests an HTTPS connection to `acli.atlassian.com:443`
- **THEN** the proxy permits the connection subject to the shared TLS and proxy controls
- **AND** the proxy denies requests to `acli.atlassian.com` on any other port under that profile

#### Scenario: Plugin runtime download with an empty guest cache

- **WHEN** a provider session using the shipped `rovodev-account` profile starts with an empty plugin runtime guest cache, or after Atlassian publishes a newer plugin version
- **THEN** the plugin details request to `api.atlassian.com:443` and the plugin package download from `acli.atlassian.com:443` pass the proxy
- **AND** the plugin runtime is installed in the project's executable guest cache without unrestricted networking

#### Scenario: Outdated protected account policy

- **WHEN** a launch with the updated wrapper selects a protected `rovodev-account` policy from an earlier release that omits `acli.atlassian.com:443`, such as the four-host revision `rovodev-2026-12-09-v3`
- **THEN** the wrapper reports a policy validation error before starting the application

#### Scenario: Unrepresentable dynamic destination

- **WHEN** the CLI requires a customer-specific or wildcard destination absent from the protected exact-host policy
- **THEN** the provider launch stops before application execution and reports that the destination requires an explicit supported policy decision

### Requirement: Diagnostic spike confidentiality

The portable spike tool SHALL use a disposable home and avoid authentication by default. Authenticated probes SHALL require a separate explicit option, and reports SHALL exclude credential values, authorization headers, and response bodies. The tool and its guide SHALL stay maintainer files of the monorepo `hull`, outside `products/hull-opal/` and every product archive.

#### Scenario: Default diagnostic run

- **WHEN** the operator runs the spike tool without authenticated options
- **THEN** it collects version, help, filesystem, process, socket, and network metadata without starting account login

#### Scenario: Authenticated diagnostic run

- **WHEN** the operator explicitly selects authenticated probes
- **THEN** the tool identifies the boundary before login and keeps credentials and sensitive payloads out of its report

#### Scenario: Spike outside the product archive

- **WHEN** `package_release.py --product hull-opal` packages the product
- **THEN** no archive member holds `tools/spike-rovo-dev.sh`, `tools/spike_rovo_dev.py` or `docs/rovo-dev-spike.md`
- **AND** the README links the spike guide at the source revision

### Requirement: ACLI runtime image entrypoint

The runtime image SHALL use `acli` as its entrypoint (invoked by the wrapper with the protected `rovodev` prefix; `--hull-shell` overrides the entrypoint to Bash) and SHALL set `HULL_OPAL_CONFIG_DIR=/hull-home/.rovodev`.

#### Scenario: Image entrypoint

- **WHEN** a container is started from the runtime image
- **THEN** the entrypoint is `acli` and the image sets `HULL_OPAL_CONFIG_DIR=/hull-home/.rovodev`

### Requirement: Rovo Dev build inputs
The shared core SHALL hash `network/revisions.py`, which the image copies, into the `build-inputs-hash` label with the other shared inputs. The product definition SHALL declare no `agent_build_args` hook and SHALL add no build argument. The launcher SHALL refuse an image whose label differs from the current inputs as stale, before it creates, builds or pulls anything.

#### Scenario: Revision module change makes the image stale
- **WHEN** only `network/revisions.py` of an installation differs from the inputs the runtime image was built from
- **THEN** the launch exits 1 with the stale-image message that names `--hull-build`
- **AND** no container is created, built or pulled

#### Scenario: Unchanged inputs keep the image current
- **WHEN** the image label equals the hash of `Containerfile`, `.containerignore`, `network/relay.py`, `network/mux.py` and `network/revisions.py`
- **THEN** the launch uses the image without a rebuild

#### Scenario: No build hook in the definition
- **WHEN** `products/hull-opal/agent/hooks.sh` is checked
- **THEN** it defines no `agent_build_args` function

### Requirement: ACLI download trusts the optional build CA

The runtime image recipe SHALL mount the optional `build-ca` secret on the ACLI download step. The download SHALL verify against Debian's roots, plus that secret only when it is not empty, through a temporary bundle removed in the same step, and SHALL follow only HTTPS redirects. The SHA-256 check SHALL stay, and no host CA file SHALL remain in the image.

#### Scenario: Host CA trusted during the build

- **WHEN** the operator trusts a host CA and the build receives it as the `build-ca` secret
- **THEN** curl verifies the ACLI download against Debian's roots and that bundle
- **AND** the build still checks the recorded SHA-256 before it installs the binary

#### Scenario: No host CA

- **WHEN** the build has no `build-ca` secret, or an empty one
- **THEN** curl verifies the ACLI download against Debian's roots only

#### Scenario: Weakened or persisted trust is rejected

- **WHEN** the recipe drops the secret mount, requires the secret, drops or unguards the append, drops the bundle from curl, allows redirects to other schemes, disables certificate verification, keeps the bundle, or copies CA material into the image
- **THEN** the product's image pin tests fail and name the rule

### Requirement: Rovo Dev state paths
The product SHALL apply the `persistent-state` requirements with its own names: `HULL_OPAL_STATE_DIR` selects isolated state, `HULL_OPAL_CONFIG_DIR` overrides the shared configuration directory, `$HOME/.rovodev` is the shared default and `/hull-home/.rovodev` the mount point and isolated configuration directory, in place of `HULL_CORE_STATE_DIR`, `HULL_CORE_CONFIG_DIR`, `$HOME/.config/hull-core` and `/hull-home/.config/hull-core`.

#### Scenario: Shared default
- **WHEN** a session starts with `HULL_OPAL_STATE_DIR` and `HULL_OPAL_CONFIG_DIR` unset on native Linux
- **THEN** host `$HOME/.rovodev` is mounted read/write at `/hull-home/.rovodev` below a fresh guest scratch `/hull-home`

#### Scenario: Isolated home
- **WHEN** `HULL_OPAL_STATE_DIR` names a dedicated state directory and host `HULL_OPAL_CONFIG_DIR` is unset or empty
- **THEN** the container uses `HOME=/hull-home` and `HULL_OPAL_CONFIG_DIR=/hull-home/.rovodev`, and a simultaneous nonempty host `HULL_OPAL_CONFIG_DIR` fails before launch

#### Scenario: Private configuration directory
- **WHEN** the shared configuration directory, the isolated home or its existing `.rovodev` directory grants group or other access outside a verified Windows sandbox data directory
- **THEN** the launch fails with the product prefix and names the path, without repairing permissions
