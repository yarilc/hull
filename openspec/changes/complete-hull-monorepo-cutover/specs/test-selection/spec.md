# Spec Delta

## MODIFIED Requirements

### Requirement: Selector prints the checks of a change
`tools/select-tests.py` SHALL read the files changed since a base, by default `HEAD` with the working tree and untracked files, and print each selected command once, grouped as images to prepare, unit tests, lint, checks, runner modes and manual steps. The unit tests SHALL be the changed test modules, the modules that import a changed file, and the map's modules for the changed paths. The output SHALL end with the map's digest.

#### Scenario: Tools-only change
- **WHEN** only `tools/render_docs.py` changed
- **THEN** the selector prints the render unit tests and the render check, and no runner mode and no launcher test

#### Scenario: Launcher core change
- **WHEN** `launcher/core.sh` changed
- **THEN** the selector prints `test_launcher` and `test_wrapper`, ShellCheck, and the `--wrapper`, default runtime, `--network` and `--qualification` modes

#### Scenario: Spec or documentation change
- **WHEN** only a main spec under `openspec/specs/`, a file under `docs/` other than the validation records, `README.md` or `AGENTS.md` changed
- **THEN** the selector prints the legacy-name check `python3 -I tools/legacy-names.py` with the diff check, as CI runs it on every push

### Requirement: Selector tiers
By default the selector SHALL print runner modes with the map's `-k` selections. With `--tag` it SHALL print every selected mode in full and the whole unit discovery, as required before a release tag. With `--full` it SHALL print every unit module, mode, lint and check of the map.

#### Scenario: Engine change before a tag
- **WHEN** only `launcher/engine/start.sh` changed and the selector runs with `--tag`
- **THEN** it prints the default runtime mode and `--network` in full, with no `-k` selection

### Requirement: Checklist output for runners
With `--checklist`, `tools/select-tests.py` SHALL print the selection as tab-separated `kind`, `name` and `command` lines, in the grouped output's order and without the digest line. The kinds SHALL be `image`, `prepare`, `unit`, `lint`, `check`, `workspace`, `mode` and `manual`. Names SHALL be unique among the builds and among the other entries. A mode's name SHALL be the mode without `--`, or `runtime` for the default mode, prefixed with `<product>-` for an agent product.

#### Scenario: Full tier for the release runner
- **WHEN** a maintainer runs `python3 -I tools/select-tests.py --full --checklist` in a clean checkout
- **THEN** every line has three tab-separated fields, the builds are named `runtime`, `toolchain`, `engine` and the name of each agent product, and the unit entry is named `unit`
- **AND** the reference's mode entries are named `setup` to `network` with `runtime` for the default mode, each agent product's modes are named `<product>-<mode>`, and the manual steps have the kind `manual`

#### Scenario: Description that is not a command
- **WHEN** the selection includes the Python 3.9 compile of changed files
- **THEN** it is printed with the kind `manual` and the name `py39`, so that a runner lists it and does not run it

### Requirement: Workspace checks
`tools/test-areas.json` SHALL list in `workspace_checks` each check that needs the toolchain kit checkouts beside the monorepo, and the map's validation SHALL refuse a name that is not one of its checks. The grouped output SHALL print a workspace check under the checks like any other. `--checklist` SHALL print it with the kind `workspace` instead of `check`, so that a host runner lists it without running it.

#### Scenario: Guideline check in a session
- **WHEN** a change edits `AGENTS.md` and the maintainer runs `python3 -I tools/select-tests.py` in the workspace
- **THEN** the checks include `python3 -I tools/parity.py check block`

#### Scenario: Guideline check in the full checklist
- **WHEN** a maintainer runs `python3 -I tools/select-tests.py --full --checklist`
- **THEN** the line for `guidelines` has the kind `workspace`, and every other check has the kind `check`

#### Scenario: Unknown workspace check
- **WHEN** `workspace_checks` names a check that the map's `checks` does not define
- **THEN** the selector refuses the map, naming the unknown check

### Requirement: Product areas select their product check
`tools/test-areas.json` SHALL map each product's `products/<name>/` and `tests/products/<name>/` to the check that runs that product's test tree. It SHALL map the generic end-to-end modules, `tools/product-tests.py` and the shared test helpers that the trees copy to the checks of every product. Files under `docs/validation/` SHALL select no test.

#### Scenario: One product changes
- **WHEN** a change touches only `products/hull-jade/agent/hooks.sh`
- **THEN** the selector prints the `hull-jade` product check with the assembly, render and static product checks, and no other product's check

#### Scenario: Generic module changes
- **WHEN** a change touches `tests/test_setup_wrapper.py`
- **THEN** the selector prints the check of every product, the reference included

#### Scenario: New product file not mapped
- **WHEN** a change adds a file under `tests/products/` or `products/` that no area pattern covers
- **THEN** `tests/test_areas.py` fails and names the file
