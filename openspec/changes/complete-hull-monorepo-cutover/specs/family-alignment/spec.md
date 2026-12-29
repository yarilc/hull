# Spec Delta

## ADDED Requirements

### Requirement: The family workspace block is the one shared text
`tools/parity.py` SHALL compare one text: the "Family workspace" block of `AGENTS.md`, between its markers. Its source SHALL be the monorepo checkout that holds the tool, whatever that checkout's directory is named. Its copies SHALL be the `AGENTS.md` of the eleven toolchain kits beside that checkout and of the workspace root. The tool SHALL also check the `CLAUDE.md` of the monorepo, of each kit and of the workspace root.

#### Scenario: Workspace with every checkout
- **WHEN** a maintainer runs `python3 -I tools/parity.py check` in a workspace that holds the monorepo and the eleven kits
- **THEN** the tool compares the block in the eleven kits and the workspace root with the monorepo's block
- **AND** it checks the `CLAUDE.md` of those twelve repositories and of the workspace root

#### Scenario: Checkout under its new name
- **WHEN** the monorepo checkout's directory is named `hull` instead of `hull-core`
- **THEN** the tool takes that checkout as the source and reports the same result

#### Scenario: Archived wrapper checkouts present
- **WHEN** checkouts of the six former wrapper repositories are still present beside the monorepo
- **THEN** the tool reads none of them

### Requirement: Block check reports every difference
`check` SHALL accept the item name `block`, or no item. It SHALL print one line for each copy of the block that differs from the source, naming the repository and the file, and one line for each `CLAUDE.md` that does not hold exactly `@AGENTS.md`. It SHALL exit 0 when nothing differs and 1 otherwise. It SHALL refuse any other item name with exit 2.

#### Scenario: Kit block edited by hand
- **WHEN** the block of `go-toolchain/AGENTS.md` differs from the block of the monorepo
- **THEN** `check` prints a line naming `go-toolchain` and `AGENTS.md`, and exits 1

#### Scenario: CLAUDE.md follows the block
- **WHEN** `go-toolchain/CLAUDE.md` holds more than `@AGENTS.md`
- **THEN** `python3 -I tools/parity.py check block` prints a line naming `go-toolchain/CLAUDE.md` and exits 1

#### Scenario: Retired item
- **WHEN** a maintainer runs `python3 -I tools/parity.py check table`, `section` or `specs`
- **THEN** the tool names the item as unknown, exits 2 and writes nothing

### Requirement: Block sync writes the working tree only
`sync` SHALL write the source block into each copy that differs and print the repository and file it wrote. It SHALL change nothing else in the file and SHALL NOT write a `CLAUDE.md`. It SHALL NOT stage, commit, switch branches or push. After a successful `sync`, `check` SHALL report no difference.

#### Scenario: Nothing to write
- **WHEN** every copy already matches the source
- **THEN** `sync` writes no file and says so

#### Scenario: Block written into a kit
- **WHEN** `sync` writes the block into `rust-toolchain/AGENTS.md`
- **THEN** that file shows uncommitted changes only inside the block, and the maintainer commits them in the kit

### Requirement: Unreadable block inputs are refused
The tool SHALL exit 2 and write no file when a kit checkout or the workspace root's `AGENTS.md` is missing, or when an `AGENTS.md` lacks the block markers or repeats them.

#### Scenario: Missing kit checkout
- **WHEN** `rust-toolchain` is absent beside the monorepo and a maintainer runs `sync`
- **THEN** the tool names the missing checkout, exits 2 and leaves every other file unchanged

#### Scenario: Repeated markers
- **WHEN** a kit's `AGENTS.md` holds the start marker twice
- **THEN** the tool names the kit and the file, and exits 2 without writing

## MODIFIED Requirements

### Requirement: Guideline changes select the guideline check
`tools/test-areas.json` SHALL map `AGENTS.md` and `CLAUDE.md` to the check `python3 -I tools/parity.py check block`, and `tools/parity.py` to its unit test module. It SHALL map no path to another item of the tool.

#### Scenario: AGENTS.md edited in hull-core
- **WHEN** a change edits the monorepo's `AGENTS.md` and the maintainer runs `python3 -I tools/select-tests.py`
- **THEN** the printed checks include `python3 -I tools/parity.py check block`

## REMOVED Requirements

### Requirement: Shared texts and where they live
**Reason**: The parity table and the "Change workflow and validation environments" section have one copy each in the monorepo, and no wrapper holds specs to compare.
**Migration**: "The family workspace block is the one shared text".

### Requirement: Each text has one source
**Reason**: Only the block remains, and its source is the monorepo.
**Migration**: "The family workspace block is the one shared text".

### Requirement: Check reports every difference
**Reason**: Only the block remains.
**Migration**: "Block check reports every difference".

### Requirement: Sync writes the working tree only
**Reason**: Only the block remains.
**Migration**: "Block sync writes the working tree only".

### Requirement: Unreadable inputs are refused
**Reason**: The parity table and the section are no longer compared.
**Migration**: "Unreadable block inputs are refused".

### Requirement: Specs are compared at each wrapper's pinned tag
**Reason**: The wrapper repositories stop releasing and hold no specs to compare.
**Migration**: None: every product's requirements live in the monorepo's specs.

### Requirement: Spec departures are reported and never written
**Reason**: The wrapper repositories stop releasing and hold no specs to compare.
**Migration**: None: every product's requirements live in the monorepo's specs.

### Requirement: Unreadable spec inputs are refused
**Reason**: The wrapper repositories stop releasing and hold no specs to compare.
**Migration**: None: every product's requirements live in the monorepo's specs.
