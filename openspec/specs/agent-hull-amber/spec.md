# agent-hull-amber Specification

## Purpose

Define what the `hull-amber` product adds for Claude Code to the product capabilities: its approval bypass, its authentication profiles and account-profile evidence, its state paths, and its runtime image: the entrypoint, the build inputs and the CLI install's trust of the optional build CA.

## Requirements

### Requirement: Independent approvals
`HULL_AMBER_YOLO` SHALL control only the `--dangerously-skip-permissions` argument that Claude's approval-bypass hook adds in Claude mode.

#### Scenario: Enabled YOLO adds the flag
- **WHEN** the operator enables `HULL_AMBER_YOLO` for a Claude session
- **THEN** the wrapper adds `--dangerously-skip-permissions`

#### Scenario: Native permissions explicitly supplied
- **WHEN** YOLO is disabled but a native permission flag is passed directly to Claude
- **THEN** the wrapper forwards that argument without claiming to enforce native approvals
- **AND** disabled YOLO overrides neither native CLI arguments nor saved permission settings

### Requirement: Separate Claude authentication profiles
Provider mode SHALL require a named protected profile. `anthropic-api` SHALL allow only `api.anthropic.com:443` as its base destination. `anthropic-account` SHALL separately authorize only the measured account hosts needed inside the container. A provider session SHALL forward `ANTHROPIC_API_KEY` by name only when the selected policy profile is `anthropic-api` and the variable is set.

#### Scenario: API and account inventories
- **WHEN** API authentication is selected
- **THEN** account login and unrelated development/feature hosts are denied
- **AND** the account profile allows exactly `api.anthropic.com` and `platform.claude.com` on 443, with SSO destinations only for its selected login method

#### Scenario: Removed account hosts are denied
- **WHEN** an account-profile session opens a CONNECT tunnel to `claude.ai` or `claude.com`
- **THEN** the proxy denies it with a policy reason and records only the sanitized host, port and reason
- **AND** no policy is extended automatically

#### Scenario: Account credentials without an API key
- **WHEN** provider mode selects the account profile with usable existing account credentials and no ANTHROPIC_API_KEY
- **THEN** the wrapper does not require an API key to start that account session
- **AND** the same outer destination and IPC restrictions apply

#### Scenario: API key follows the selected profile
- **WHEN** `ANTHROPIC_API_KEY` is set on the host
- **THEN** a provider session with `anthropic-api` receives it by name
- **AND** a provider session with `anthropic-account` does not receive it, not even through `HULL_AMBER_ENV_VARS`

### Requirement: Authenticated account-profile reduction evidence
An account-profile host reduction SHALL count as accepted only after operator-run checks pass through the restricted wrapper. These are a fresh isolated login, an ordinary request and a refresh after expiry, with the narrowed profile and no other change. The sanitized denial records SHALL be reviewed. Automated tests SHALL NOT use real credentials.

#### Scenario: Narrowed profile passes
- **WHEN** login, an ordinary request and a refresh succeed under the narrowed profile with no denial of an Anthropic host
- **THEN** the validation record stores the CLI version, policy revision, results and the absence of denials, without credentials, URLs or bodies

#### Scenario: Narrowed profile fails
- **WHEN** any check fails or a denial names a removed host
- **THEN** the measured denials are recorded
- **AND** the account profile is restored to its previous host set under a new revision instead of being broadened automatically at runtime

### Requirement: Runtime image entrypoint
The runtime image SHALL use `claude` as its entrypoint and SHALL set `CLAUDE_CONFIG_DIR=/hull-home/.claude`.

#### Scenario: Image entrypoint
- **WHEN** a container starts from the runtime image
- **THEN** its entrypoint is `claude` and `CLAUDE_CONFIG_DIR` is `/hull-home/.claude`

### Requirement: Claude build inputs
The shared core SHALL hash `network/revisions.py`, which the image copies, into the `build-inputs-hash` label with the other shared inputs. The product definition SHALL declare no `agent_build_args` hook and SHALL add no build argument. The launcher SHALL refuse an image whose label differs from the current inputs as stale, before it creates, builds or pulls anything.

#### Scenario: Revision module change makes the image stale
- **WHEN** only `network/revisions.py` of an installation differs from the inputs the runtime image was built from
- **THEN** the launch exits 1 with the stale-image message that names `--hull-build`
- **AND** no container is created, built or pulled

#### Scenario: Unchanged inputs keep the image current
- **WHEN** the image label equals the hash of `Containerfile`, `.containerignore`, `network/relay.py`, `network/mux.py` and `network/revisions.py`
- **THEN** the launch uses the image without a rebuild

#### Scenario: No build hook in the definition
- **WHEN** `products/hull-amber/agent/hooks.sh` is checked
- **THEN** it defines no `agent_build_args` function

### Requirement: Claude CLI install trusts the optional build CA
The runtime image recipe SHALL export `NODE_EXTRA_CA_CERTS=/run/secrets/build-ca` before the Claude Code `npm install`, in the build step that mounts the optional `build-ca` secret, only when that secret is not empty. No `ENV`, `ARG` or other step SHALL set the variable, and no CA bundle SHALL remain in the image.

#### Scenario: Host CA trusted during the build
- **WHEN** the operator trusts a host CA and the build receives it as the `build-ca` secret
- **THEN** npm verifies the registry during the Claude Code install against the Node.js roots and that bundle

#### Scenario: No host CA
- **WHEN** the build has no `build-ca` secret, or an empty one
- **THEN** the step leaves the variable unset and npm verifies against the Node.js roots only

#### Scenario: Misplaced or persisted trust is rejected
- **WHEN** the recipe drops the guarded export, moves it after the install or into another step, removes its guard, or sets the variable with `ENV`
- **THEN** the product's image pin tests fail and name the rule

### Requirement: Claude state paths
The product SHALL apply the `persistent-state` requirements with its own names: `HULL_AMBER_STATE_DIR` selects isolated state, `CLAUDE_CONFIG_DIR` overrides the shared configuration directory, `$HOME/.claude` is the shared default and `/hull-home/.claude` the mount point and isolated configuration directory, in place of `HULL_CORE_STATE_DIR`, `HULL_CORE_CONFIG_DIR`, `$HOME/.config/hull-core` and `/hull-home/.config/hull-core`.

#### Scenario: Shared default
- **WHEN** a session starts with `HULL_AMBER_STATE_DIR` and `CLAUDE_CONFIG_DIR` unset on native Linux
- **THEN** host `$HOME/.claude` is mounted read/write at `/hull-home/.claude` below a fresh guest scratch `/hull-home`

#### Scenario: Isolated home
- **WHEN** `HULL_AMBER_STATE_DIR` names a dedicated state directory and host `CLAUDE_CONFIG_DIR` is unset or empty
- **THEN** the container uses `HOME=/hull-home` and `CLAUDE_CONFIG_DIR=/hull-home/.claude`, and a simultaneous nonempty host `CLAUDE_CONFIG_DIR` fails before launch

#### Scenario: Private configuration directory
- **WHEN** the shared configuration directory, the isolated home or its existing `.claude` directory grants group or other access outside a verified Windows sandbox data directory
- **THEN** the launch fails with the product prefix and names the path, without repairing permissions
