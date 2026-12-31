# Spec Delta

## MODIFIED Requirements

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
