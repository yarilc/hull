## MODIFIED Requirements

### Requirement: Shared texts and where they live
`tools/parity.py` in `hull-core` SHALL work on the checkouts beside it. It SHALL cover the item `specs` and three texts, which `sync` writes:
- `table`: the parity table of `docs/network-contract.md` in the seven products of `setup/family-paths.json`;
- `block`: the "Family workspace" block of `AGENTS.md`, between its markers, in those seven, the eleven kits and the workspace root;
- `section`: the body of the "Change workflow and validation environments" section of `AGENTS.md` in those seven.

#### Scenario: Workspace with every checkout
- **WHEN** a maintainer runs `python3 -I tools/parity.py check` in a workspace that holds `hull-core`, the six wrappers and the eleven kits
- **THEN** the tool compares the parity table in seven repositories, the block in eighteen repositories and the root, the section in seven repositories and the specs of the six wrappers
- **AND** it checks the `CLAUDE.md` of those eighteen repositories and of the root

#### Scenario: Eleventh kit
- **WHEN** the block of `bbrelay-toolchain/AGENTS.md` differs from the block of `hull-core`, and a maintainer runs `python3 -I tools/parity.py sync`
- **THEN** the tool writes the block of `hull-core` into `bbrelay-toolchain/AGENTS.md`, as for the other ten kits

#### Scenario: Section under another heading level
- **WHEN** `hull-cobalt` titles the section with `#` while `hull-core` uses `##`
- **THEN** the tool compares only the section bodies, and keeps each repository's heading when it writes

### Requirement: Check reports every difference
`check` SHALL accept the item names `table`, `block`, `section` and `specs`, and check all four when none is given. It SHALL print one line for each copy that differs from its source, naming the repository, the file and, for the parity table, the row and its owner. When it checks `block`, it SHALL also print each `CLAUDE.md` of those repositories and of the root that does not hold exactly `@AGENTS.md`. It SHALL exit 0 when nothing differs and 1 otherwise.

#### Scenario: Kit block edited by hand
- **WHEN** the block of `go-toolchain/AGENTS.md` differs from the block of `hull-core`
- **THEN** `check` prints a line naming `go-toolchain` and `AGENTS.md`, and exits 1

#### Scenario: Only the guidelines are checked
- **WHEN** the parity tables differ between a tag and its adoptions, and a maintainer runs `python3 -I tools/parity.py check block section`
- **THEN** the tool ignores the parity tables and the specs, and exits 0 when the blocks and sections match

#### Scenario: Only the specs are checked
- **WHEN** a maintainer runs `python3 -I tools/parity.py check specs`
- **THEN** the tool compares only the wrappers' specs, and exits 0 when no wrapper departs from its pinned tag

#### Scenario: CLAUDE.md follows the block
- **WHEN** `hull-jade/CLAUDE.md` holds more than `@AGENTS.md`
- **THEN** `python3 -I tools/parity.py check block` prints a line naming `hull-jade/CLAUDE.md` and exits 1
- **AND** `python3 -I tools/parity.py check table section specs` prints no line for it
