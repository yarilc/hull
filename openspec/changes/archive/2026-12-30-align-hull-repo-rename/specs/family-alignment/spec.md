## MODIFIED Requirements

### Requirement: The family workspace block is the one shared text
`tools/parity.py` SHALL compare one text: the "Family workspace" block of `AGENTS.md`, between its markers. Its source SHALL be the monorepo checkout that holds the tool, whatever that checkout's directory is named. Its copies SHALL be the `AGENTS.md` of the eleven toolchain kits beside that checkout and of the workspace root. The tool SHALL also check the `CLAUDE.md` of the monorepo, of each kit and of the workspace root.

#### Scenario: Workspace with every checkout
- **WHEN** a maintainer runs `python3 -I tools/parity.py check` in a workspace that holds the monorepo and the eleven kits
- **THEN** the tool compares the block in the eleven kits and the workspace root with the monorepo's block
- **AND** it checks the `CLAUDE.md` of those twelve repositories and of the workspace root

#### Scenario: Checkout under its new name
- **WHEN** the monorepo checkout's directory is `hull`, the repository's name, or another name such as `hull-core` in an older clone
- **THEN** the tool takes that checkout as the source and reports the same result

#### Scenario: Archived wrapper checkouts present
- **WHEN** checkouts of the six former wrapper repositories are still present beside the monorepo
- **THEN** the tool reads none of them

#### Scenario: Copies before the block sync
- **WHEN** the monorepo's block has changed, for example to name the `hull` checkout, and the eleven kits and the workspace root still hold the earlier block
- **THEN** `python3 -I tools/parity.py check block` prints one line for each of the eleven kits and one for the workspace root, prints `claude: aligned`, and exits 1
- **AND** it writes no file
