# Spec Delta

## ADDED Requirements

### Requirement: Family history is versioned in the monorepo
An artifact with historical or shared value for the family that is not a spec or change of the monorepo SHALL be kept in the monorepo under `openspec/workspace-history/`, never only in the unversioned workspace root. Tools that list the monorepo's OpenSpec changes SHALL NOT count that directory, and release archives SHALL NOT include it.

#### Scenario: Root archive moved
- **WHEN** the archived changes of the workspace root's `openspec/` move into the monorepo
- **THEN** each one appears unchanged under `openspec/workspace-history/changes/<date>-<name>/`, with a README at `openspec/workspace-history/README.md` that describes the directory
- **AND** the root `openspec/` keeps only `config.yaml` and a README that points to the monorepo's `openspec/workspace-history/`

#### Scenario: Change listing
- **WHEN** `openspec list` runs in the monorepo
- **THEN** it lists no entry of `openspec/workspace-history/`

#### Scenario: Release payload
- **WHEN** the family release archives are packaged
- **THEN** no path under `openspec/workspace-history/` is in any of them

## MODIFIED Requirements

### Requirement: Every repository carries the family workspace block
The `AGENTS.md` of the monorepo and of each toolchain kit SHALL contain the family workspace block between `<!-- family-workspace:start -->` and `<!-- family-workspace:end -->`, with the same text in every repository. Each of these repositories SHALL have a `CLAUDE.md` that holds only `@AGENTS.md`.

#### Scenario: Agent in a toolchain kit
- **WHEN** an agent starts in a toolchain kit checkout
- **THEN** it reads the block in the kit's `AGENTS.md`, and a Claude session loads it through `CLAUDE.md`

#### Scenario: Same block everywhere
- **WHEN** the block's text changes in the monorepo
- **THEN** `python3 -I tools/parity.py sync` writes it into every kit and the workspace root, and the block bodies have one SHA-256

## REMOVED Requirements

### Requirement: Family history is versioned in hull-core
**Reason**: Its adoption scenario names `tools/propagate.py`, which is removed.
**Migration**: "Family history is versioned in the monorepo".
