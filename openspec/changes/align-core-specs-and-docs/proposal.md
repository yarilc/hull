# Proposal

## Why

A review of `hull-core` after `hull-ref-23` found main specs, templates,
rendered help and guides that contradict the code or each other. The
`network-egress` spec says that mirror mode refuses CONNECT streams, while
mirror sessions admit the project's tunnel grants. The toolchain help still
accepts state below `.cache/`, which setup refuses. Several specs and guides
name wrapper counts, entry script names and `hull-ref-*` tags that no longer
exist, and one test skips on every run because it needs two such tags. These
texts reach the wrappers at their next adoption, so they should be right
before the next `hull-ref-*` tag.

## What Changes

- **Specs.** Delta specs correct requirements that contradict the code or
  other requirements:
  - `network-egress`: mirror mode carries its mirror streams and the CONNECT
    streams of the project's tunnel grants over the multiplexed transport,
    and refuses every other CONNECT. The 755-character requirement
    "Bounded multiplexed proxy data transport" is split into two requirements
    of at most 500 characters each, without dropping a rule.
  - `family-alignment`: `tools/parity.py` covers four items (`table`,
    `block`, `section`, `specs`); `sync` writes the three texts, and `check`
    inspects each `CLAUDE.md` when it checks `block`.
  - `toolchain-releases`: `.github/scripts/privacy.py` is the fourth shared
    kit file.
  - `wrapper-help`: the help scenarios name `check <recipe.json>` and
    `--denied`.
  - `shared-launcher`: the entry scripts are `<name>.sh` and `<name>.ps1`.
  - `persistent-state`: no more "socket delegation".
  - `reference-propagation` and `adoption-runner`: scenarios name existing
    tags, or no tag. The requirement that holds the scenario
    "Claude's adoption of hull-ref-36" is removed and added again as
    "Checklist commands by changed component", the name its cross-reference
    already uses (design D3).
- **Purposes.** The `family-alignment` and `mirror-validation` Purposes are
  edited directly in the main specs, because a delta cannot change a Purpose.
- **Templates, renderer and rendered files.** The toolchain help drops
  `.cache/` from the state roots. The README names 11 kits. The macOS and
  Windows guides describe `shared/acl/` as both read ACLs and tunnel grants
  (`tunnel/`). `tools/render_docs.py` loses a usage option that does not
  exist, its everyday table covers tunnel grants and `--denied` (with the
  pipe of the `--hull-netlog` usage escaped, so the table row keeps two
  cells), and its approval bypass bullet fits agents with and without
  approval prompts. A new test in `tests/test_render_docs.py` rejects an
  unescaped `|` inside a code span of a rendered table row.
  The rendered `README.md`, `docs/macos.md`, `docs/windows.md`,
  `help/toolchain.txt` and the two fixture copies of the toolchain help are
  rendered again.
- **Hand-written docs, scripts and tests.** `docs/setup.md`,
  `docs/network-contract.md`, `docs/propagation.md`,
  `docs/launcher-contract.md`, `docs/launcher-test-map.md`, `AGENTS.md`,
  `tools/mirror-validate.sh` and `tools/mirror-validate.ps1` get the
  corrections the design lists. `tests/test_areas.py` uses the real range
  `hull-ref-19`..`hull-ref-20`, and `tests/test_propagate.py` comments stop
  naming tags that do not exist.
- **Records.** `CHANGELOG.md` gets `[Unreleased]` "Fixed" entries for the
  user-facing fixes, and `docs/validation.md` gets this change's record.

No behavior of the launcher, setup, proxy or tools changes. The only code
edits are in `tools/render_docs.py` (its docstring and the strings it
renders for the everyday table and the approval bypass bullet) and in three
test modules: `tests/test_areas.py`, `tests/test_propagate.py` and
`tests/test_render_docs.py`.

### Out of scope

The texts that `tools/parity.py` syncs stay as they are. Their next sync
belongs to the wrapper adoption that follows this change, and
`python3 -I tools/parity.py check` must stay green:

- the seven-row parity table of `docs/network-contract.md`;
- the "Family workspace" block of `AGENTS.md`, between its markers;
- the body of the "Change workflow and validation environments" section of
  `AGENTS.md`.

Creating the `hull-ref-24` tag and the wrapper adoptions are not part of
this change (design D7).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `network-egress`: "Bounded multiplexed proxy data transport" is split; the
  new requirement "Streams carried by the multiplexed transport" states the
  stream types of provider and mirror mode, mirror tunnel grants included.
- `family-alignment`: "Shared texts and where they live" and "Check reports
  every difference" cover the four items and when `CLAUDE.md` is checked.
- `toolchain-releases`: "Shared kit files as a reference copy" names the
  privacy checker.
- `wrapper-help`: "Management command help" scenarios name `check
  <recipe.json>` and `--denied`.
- `shared-launcher`: "Thin wrapper entry script" and "Thin PowerShell entry
  script" use `<name>.sh` and `<name>.ps1`.
- `persistent-state`: "Resolved state paths and isolation scope" drops socket
  delegation.
- `reference-propagation`: "Network contract references", "Checklist of an
  adopted target", "Reference changes of the range" and "Release hosts
  verify a tag after it is created" name existing tags; "Checklist commands
  for each changed component" is replaced by "Checklist commands by changed
  component".
- `adoption-runner`: "Runner runs the checklist of an adopted wrapper" names
  existing tags.

## Impact

- **Files:** `openspec/specs/` (through the deltas, plus two Purposes),
  `docs/templates/`, `tools/render_docs.py`, the rendered docs and help,
  `tests/fixtures/agent/help/toolchain.txt`,
  `tests/fixtures/shell-agent/help/toolchain.txt`, the hand-written docs
  above, `AGENTS.md`, `tools/mirror-validate.sh`, `tools/mirror-validate.ps1`,
  `tests/test_areas.py`, `tests/test_propagate.py`,
  `tests/test_render_docs.py`, `CHANGELOG.md` and `docs/validation.md`.
- **Shared inventory:** the two fixture help files are in `SHARED_TESTS`, so
  this is shared work that the session's next `hull-ref-*` tag covers. They
  are also listed in `"full"` of `tools/test-areas.json`, so
  `tools/select-tests.py` selects every check.
- **Wrappers:** nothing changes in them now. At their next adoption they
  render the new help and guides, and transcribe the product deltas
  (`network-egress`, `wrapper-help`, `shared-launcher`, `persistent-state`)
  as `range` items. `python3 -I tools/parity.py check specs` keeps comparing
  them with their pinned `hull-ref-23`.
