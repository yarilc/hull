# product-naming Specification

## Purpose

Define the names, prefixes and namespaces under which the hull launcher family presents itself to operators, hosts and sessions, and limit third-party brand names to what working with each harness requires.

## Requirements

### Requirement: Family and product names

The family SHALL be named hull (Hardened Unprivileged Landlock Launcher). Its products SHALL be:

- `hull-core`, the reference shell and source of the shared components
- `hull-amber`, the Claude Code wrapper
- `hull-jade`, the Codex wrapper
- `hull-cobalt`, the Antigravity wrapper
- `hull-jasper`, the Mistral Vibe CLI wrapper
- `hull-opal`, the Atlassian Rovo Dev CLI wrapper
- `hull-slate`, the OpenCode wrapper
- `hull-quartz`, the Pi wrapper

#### Scenario: Product list

- **WHEN** an operator lists the family's products
- **THEN** they are `hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-jasper`, `hull-opal`, `hull-quartz` and `hull-slate`
- **AND** each is defined under `products/<name>/` in the monorepo `hull`
### Requirement: One name per product
Each product SHALL use its name for its definition directory `products/<name>/`, its release archives, its entry scripts (`<name>.sh` and `<name>.ps1`), its managed command and its installation directories on Linux, macOS and Windows.

#### Scenario: Managed command after setup

- **WHEN** an operator completes setup of the Claude Code wrapper on Linux
- **THEN** the managed command is `~/.local/bin/hull-amber` and the protected installation lives under `~/.local/lib/hull-amber`

#### Scenario: Windows installation

- **WHEN** an operator runs `.\hull-slate.ps1 --hull-install`
- **THEN** the managed command is installed under `%LOCALAPPDATA%\Programs\hull-slate`

### Requirement: Product identifier prefixes

Each product SHALL derive these identifiers from its name:

- environment prefix `HULL_<SUFFIX>`, where the suffix is `CORE`, `AMBER`, `JADE`, `COBALT`, `JASPER`, `OPAL`, `SLATE` or `QUARTZ`
- label namespace `io.<name>`
- images `localhost/<name>`, `localhost/<name>-egress`, `localhost/<name>-guard-toolchain` and `localhost/<name>-engine`
- installation state name `<name>-egress`

#### Scenario: Wrapper settings

- **WHEN** an operator selects the network mode of the Codex wrapper
- **THEN** the variable is `HULL_JADE_NETWORK`, and `CODEX_CONTAINER_NETWORK` has no effect

#### Scenario: Agent image

- **WHEN** hull-amber builds its agent image
- **THEN** the image is `localhost/hull-amber`, not `localhost/claude-code`

#### Scenario: Opal identifiers

- **WHEN** an operator inspects the Rovo Dev wrapper profile
- **THEN** it uses `HULL_OPAL`, `io.hull-opal`, the `localhost/hull-opal` image namespace and the `hull-opal-egress` state name

#### Scenario: Jasper identifiers

- **WHEN** an operator inspects the Mistral Vibe wrapper profile
- **THEN** it uses `HULL_JASPER`, `io.hull-jasper`, the `localhost/hull-jasper` image namespace and the `hull-jasper-egress` state name
### Requirement: Wrapper-owned variables

Variables that a wrapper defines for itself SHALL use its environment prefix. This includes the approval-bypass variable `HULL_<SUFFIX>_YOLO` and any configuration-directory override that the harness does not define.

#### Scenario: Approval bypass owned by the wrapper

- **WHEN** an operator enables Claude Code's permission bypass through the wrapper
- **THEN** the variable is `HULL_AMBER_YOLO`, and `CLAUDE_YOLO` has no effect

### Requirement: Identifier scan coverage

Each product profile's `identifiers` SHALL list its name and the underscore form of its name (for example `hull-amber` and `hull_amber`). They SHALL NOT list a bare color word.

#### Scenario: Product name in a shared file

- **WHEN** a shared file names `hull-amber` or `HULL_AMBER`
- **THEN** the shared identifier scan of every repository reports it

### Requirement: Wrapper options

Options that the launcher handles itself SHALL use the `--hull-` prefix, for example `--hull-setup`, `--hull-advanced-setup`, `--hull-help`, `--hull-build`, `--hull-shell`, `--hull-git-worktree`, `--hull-toolchain`, `--hull-mirror`, `--hull-qualify` and `--hull-install`. The launcher SHALL give `--container-*` arguments no special meaning.

#### Scenario: Setup option

- **WHEN** an operator runs `hull-core --hull-setup`
- **THEN** guided setup runs

#### Scenario: Old option name

- **WHEN** an operator runs `hull-amber --container-setup`
- **THEN** no setup runs, and the argument is handled like any other argument for the session

### Requirement: Shared host names

Host names shared across the family SHALL use `hull`:

- the dedicated Podman Machine `hull`;
- host data in `~/.config/hull` (`%USERPROFILE%\.config\hull`), Windows machine state in `%LOCALAPPDATA%\hull`, and `hull-toolchain-state`;
- shared stores `hull-toolchains`, `hull-mirrors`, `hull-acl`, `hull-local`, and `.hull-mirrors.json`;
- guest roots `~/.cache/hull/{projects,mirror}` and `~/.local/state/hull/scratch`;
- the macOS marker `.hull-macos-share-<token>`.

#### Scenario: Machine on macOS

- **WHEN** setup prepares the desktop machine on Apple Silicon
- **THEN** it creates or reuses the Podman Machine `hull` and persists wrapper data under `~/.config/hull/`

#### Scenario: Mirror selection file

- **WHEN** a workspace contains `.hull-mirrors.json`
- **THEN** mirror, audited and provider sessions read their profile selection from it, and `.sandbox-mirrors.json` is ignored

### Requirement: Session paths

Every wrapper's session home SHALL be `/hull-home`. The in-container egress paths SHALL be `/opt/hull-egress`, `/run/hull-egress` and `/tmp/hull-runtime`. The guard SHALL be `hull-egress-guard`, and the private engine's files SHALL use `hull-engine`.

#### Scenario: Session home

- **WHEN** a hull-amber session starts
- **THEN** `HOME` is `/hull-home` and Claude Code's configuration is at `/hull-home/.claude`

### Requirement: Shared variables

Shared variables SHALL use the `HULL_` prefix, for example `HULL_TEST_TMPDIR`. No shared variable SHALL start with a product prefix such as `HULL_CORE_` or `HULL_AMBER_`. Toolchains SHALL NOT set variables with the `HULL_` prefix.

#### Scenario: Toolchain sets a family variable

- **WHEN** a toolchain recipe sets `HULL_AMBER_NETWORK` or `HULL_TEST_TMPDIR`
- **THEN** the variable is left out of the session and the launcher reports it

### Requirement: Third-party names limited to interoperation

A product SHALL use a third-party harness or vendor name only where working with that harness requires it, or to describe what the product runs:

- the harness command;
- the harness's own variables, configuration directories and protected variables;
- provider hosts and policy profiles;
- descriptive text such as "runs Claude Code".

Product names, images, labels, paths and wrapper-owned variables SHALL use the hull name.

#### Scenario: Harness configuration stays native

- **WHEN** hull-amber mounts the operator's Claude Code configuration
- **THEN** the configuration directory stays `.claude` and `CLAUDE_CONFIG_DIR` keeps its Claude Code meaning

### Requirement: Product titles and non-affiliation notice

Each product's README and guides SHALL use the product name as their title. Each wrapper's README SHALL state that the product is independent and not affiliated with or endorsed by the harness vendor.

#### Scenario: README title

- **WHEN** an operator opens the hull-slate README
- **THEN** the title names hull-slate, the text describes it as a launcher for OpenCode, and a notice states that it is not affiliated with or endorsed by Anomaly Innovations, Inc., the company behind OpenCode, or its affiliates

### Requirement: No compatibility with the old names

The family SHALL NOT keep aliases, fallbacks or migrations for the old names. Launchers, setup and tools SHALL neither read nor modify old installations, state, Podman Machines or variables.

#### Scenario: Old installation left alone

- **WHEN** an operator who used `claude-container` runs `hull-amber --hull-setup` for the first time
- **THEN** setup prepares a new installation, machine and state under the hull names and leaves the old ones unchanged

### Requirement: Legacy-name check
The monorepo `hull` SHALL provide a check (`tools/legacy-names.py`) that scans `hull` or any toolchain kit checkout and fails when a current-state file names an old product, prefix, option, path or tag. History stays out of the check: commits, active and archived OpenSpec changes, workspace history, `docs/validation/` records and released changelog sections. Cited old names SHALL pass only on lines listed as deliberate citations.

#### Scenario: Old name reintroduced

- **WHEN** a change adds `SANDBOX_CONTAINER_NETWORK` or `sandbox-ref-` to a current-state file
- **THEN** the monorepo's legacy-name check fails and names the file and line

#### Scenario: Kit checkout scanned from the monorepo

- **WHEN** a maintainer runs `python3 -I tools/legacy-names.py ../go-toolchain`
- **THEN** the check scans the kit's tracked current-state files without requiring a copy of the tool inside the kit

#### Scenario: Naming spec cites the old names

- **WHEN** the check scans the monorepo's `product-naming` spec, whose scenarios name old variables, images, options and tags to say that they have no effect or remain as history
- **THEN** the check passes on those cited lines
- **AND** the same old name added to another line of the spec makes the check fail on that line

#### Scenario: Workspace history keeps the old names

- **WHEN** the check scans the monorepo, whose `openspec/workspace-history/` holds the archived `rename-to-hull` change that names the old products on purpose
- **THEN** the check passes on every file under `openspec/workspace-history/`
- **AND** the same old name added to a current-state file still makes the check fail

### Requirement: Checkouts are found by location and name
The monorepo's tools SHALL find their own checkout from their own location, whatever its directory is named, and the toolchain kit checkouts beside it by the kit names. A kit's tools SHALL find the monorepo as the sibling directory that the kit's reference copy names.

#### Scenario: Monorepo checkout renamed
- **WHEN** the monorepo checkout's directory is `hull`, or another name such as `hull-core` in an older clone
- **THEN** `tools/assemble.py`, `tools/product-tests.py`, `tools/parity.py` and `tools/update-check.py` work the same under either name

#### Scenario: Kit looks for the monorepo
- **WHEN** a kit's tools need the monorepo checkout
- **THEN** they use the sibling directory that the kit's reference copy names: `hull` from the first `kit-ref-N` tag made after the repository rename, `kit-ref-9`, and `hull-core` while the kit still pins an earlier tag

### Requirement: Release tags after the monorepo cutover
The family releases SHALL be annotated tags named `vX.Y.Z` in the monorepo. No `hull-ref-N` tag SHALL be created after the cutover. The existing `hull-ref-N` and `sandbox-ref-N` tags SHALL remain as history, and the toolchain kits SHALL keep pinning `kit-ref-N` tags.

#### Scenario: First release after the cutover
- **WHEN** the family publishes its first release from the monorepo
- **THEN** its tag is `v1.3.0`, and no new `hull-ref-N` tag exists

#### Scenario: Kit shared files change
- **WHEN** the monorepo changes a file under `toolchain-kit/`
- **THEN** the kits receive it through a new `kit-ref-N` tag

### Requirement: Monorepo repository name
The family's monorepo repository, its GitHub slug `<owner>/hull`, its `origin` and its workspace checkout SHALL be named `hull`. `hull-core` SHALL name only the reference product. Current-state specs, guides, tool comments and inventory ids SHALL use `hull` or "the monorepo" for the repository. No alias, fallback or redirect in the family's tools SHALL keep `hull-core` as a repository name.

#### Scenario: Published release slug
- **WHEN** the operator verifies the published family release
- **THEN** `python3 -I tools/verify-published-release.py --repo <owner>/hull vX.Y.Z` names the repository
- **AND** the archives keep the product names, such as `hull-core-vX.Y.Z.tar.gz`

#### Scenario: Reference product keeps its name
- **WHEN** `python3 -I tools/assemble.py list` runs in the `hull` checkout
- **THEN** it prints `hull-core` among the eight products
- **AND** `products/hull-core/`, `setup/family-paths.json` and the `HULL_CORE` prefix keep the product name

#### Scenario: Inventory names the repository
- **WHEN** `test_update_check` reads `tools/update-inputs.json`
- **THEN** the products repository is `hull`, and no location names a repository `hull-core`
