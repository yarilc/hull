# Spec Delta

## ADDED Requirements

### Requirement: Checkouts are found by location and name
The monorepo's tools SHALL find their own checkout from their own location, whatever its directory is named, and the toolchain kit checkouts beside it by the kit names. A kit's tools SHALL find the monorepo as the sibling directory that the kit's reference copy names.

#### Scenario: Monorepo checkout renamed
- **WHEN** the monorepo checkout's directory is named `hull`
- **THEN** `tools/assemble.py`, `tools/product-tests.py`, `tools/parity.py` and `tools/update-check.py` work as they do under `hull-core`

#### Scenario: Kit looks for the monorepo
- **WHEN** a kit's tools need the monorepo checkout
- **THEN** they use the sibling directory that the kit's reference copy names, `hull-core` until a `kit-ref-N` tag made after the rename changes it

### Requirement: Release tags after the monorepo cutover
The family releases SHALL be annotated tags named `vX.Y.Z` in the monorepo. No `hull-ref-N` tag SHALL be created after the cutover. The existing `hull-ref-N` and `sandbox-ref-N` tags SHALL remain as history, and the toolchain kits SHALL keep pinning `kit-ref-N` tags.

#### Scenario: First release after the cutover
- **WHEN** the family publishes its first release from the monorepo
- **THEN** its tag is `v1.3.0`, and no new `hull-ref-N` tag exists

#### Scenario: Kit shared files change
- **WHEN** the monorepo changes a file under `toolchain-kit/`
- **THEN** the kits receive it through a new `kit-ref-N` tag

## MODIFIED Requirements

### Requirement: One name per product
Each product SHALL use its name for its definition directory `products/<name>/`, its release archives, its entry scripts (`<name>.sh` and `<name>.ps1`), its managed command and its installation directories on Linux, macOS and Windows.

#### Scenario: Managed command after setup

- **WHEN** an operator completes setup of the Claude Code wrapper on Linux
- **THEN** the managed command is `~/.local/bin/hull-amber` and the protected installation lives under `~/.local/lib/hull-amber`

#### Scenario: Windows installation

- **WHEN** an operator runs `.\hull-slate.ps1 --hull-install`
- **THEN** the managed command is installed under `%LOCALAPPDATA%\Programs\hull-slate`

### Requirement: Legacy-name check
Each repository SHALL have a check that fails when one of its current-state files names an old product, prefix, option, path or tag. History stays out of the check: commits, archived and active OpenSpec changes, the workspace history, the validation records under `docs/validation/` and released changelog entries. An old name cited on purpose SHALL pass only on the lines that the check lists as citations of that name.

#### Scenario: Old name reintroduced

- **WHEN** a change adds `SANDBOX_CONTAINER_NETWORK` or `sandbox-ref-` to a current-state file
- **THEN** the repository's legacy-name check fails and names the file and line

#### Scenario: Naming spec cites the old names

- **WHEN** the check scans the monorepo's `product-naming` spec, whose scenarios name old variables, images, options and tags to say that they have no effect or remain as history
- **THEN** the check passes on those cited lines
- **AND** the same old name added to another line of the spec makes the check fail on that line

#### Scenario: Workspace history keeps the old names

- **WHEN** the check scans the monorepo, whose `openspec/workspace-history/` holds the archived `rename-to-hull` change that names the old products on purpose
- **THEN** the check passes on every file under `openspec/workspace-history/`
- **AND** the same old name added to a current-state file still makes the check fail

## REMOVED Requirements

### Requirement: Sibling checkout names
**Reason**: The propagation tool and the wrappers' reference-copy tests are removed, and the monorepo may be checked out under its new name.
**Migration**: "Checkouts are found by location and name".

### Requirement: Release tags
**Reason**: No wrapper adopts reference tags or keeps a parity table after the cutover.
**Migration**: "Release tags after the monorepo cutover".
