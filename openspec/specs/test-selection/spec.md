# test-selection Specification

## Purpose
Select the checks a change or a release tag needs from one map of the monorepo's source areas, and keep that map complete so every product and shared component runs the tests that exercise it and no hand-written list goes stale. The selector resolves Python imports, selects product test trees and runner modes for the reference and agent products, and prints the checklist used by release runners.

## Requirements

### Requirement: One map of source areas
`tools/test-areas.json` SHALL map path patterns of the monorepo to the unit test modules, runner modes and their `-k` selections, images to prepare, lint, checks and manual steps that exercise them. It SHALL also list ignored paths and paths whose change selects everything. Python imports between repository files SHALL NOT need entries: the selector resolves them.

#### Scenario: File executed by the launcher
- **WHEN** a file is run by `launcher/core.sh` rather than imported, such as `setup/toolchains.py`
- **THEN** the map names the launcher tests for it

#### Scenario: Imported module
- **WHEN** `network/mirror_policy.py` changes and `tests/test_mirror_profiles.py` imports it, directly or through another repository module
- **THEN** the selector selects `test_mirror_profiles` without a map entry for that import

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

### Requirement: Uncovered paths select everything
A changed file that matches no area and is not ignored, or that matches a path listed as selecting everything, SHALL select every unit module, mode, lint and check of the map. The selector SHALL name each such file and why it selected everything.

#### Scenario: New top-level file
- **WHEN** a change adds a file that no area covers
- **THEN** the selector prints the full selection and names the file as unmapped

#### Scenario: Fixture profile changed
- **WHEN** a file under `tests/fixtures/` changes
- **THEN** the selector prints the full selection and names the file as selecting everything

### Requirement: Guard keeps the map complete
`tests/test_areas.py` SHALL fail, naming the item, when a tracked file matches no area and is not ignored, a runner mode of `tests/run-runtime.sh` is never selected, a `SHARED_CODE` path does not select `--qualification`, a Python entry point that `launcher/core.sh` runs does not select `test_launcher`, or an area names a missing test module or an unknown mode.

#### Scenario: New file without an area
- **WHEN** a change adds `network/new_helper.py` and no area pattern matches it
- **THEN** the guard fails naming `network/new_helper.py`

#### Scenario: Qualified file without the qualification mode
- **WHEN** a path is added to `SHARED_CODE` and its area does not select `--qualification`
- **THEN** the guard fails naming the path

### Requirement: Map and selector run on the hosts that run tests
The map SHALL be JSON and the selector SHALL need only Git and the Python standard library, from Python 3.9 on.

#### Scenario: Rocky 9 host Python
- **WHEN** the selector runs under Python 3.9 in a Git checkout
- **THEN** it prints the same selection as under Python 3.12

### Requirement: Test area map covers release and CI files
`tools/test-areas.json` SHALL map `.github/`, `VERSION`, `CHANGELOG.md`, and the release packaging test module so `tests/test_areas.py` passes with full coverage of all tracked files.

#### Scenario: Tracked CI and release files are mapped in test-areas.json
- **WHEN** `tests/test_areas.py` runs after adding `.github/`, `VERSION`, `CHANGELOG.md`, and `tests/test_release_packaging.py`
- **THEN** every tracked file matches a defined area or ignore rule and `tests/test_areas.py` exits 0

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

### Requirement: Shared files select the alignment tests
`tools/select-tests.py` SHALL select `test_alignment` in every tier for a changed path under a directory of `SHARED_DIRECTORIES` or listed in `SHARED_TESTS` of `tests/test_alignment.py`. It SHALL read both constants from that file's source, without importing or running it, so that no area of the map needs to list these paths.

#### Scenario: Shared documentation file
- **WHEN** only `network/README.md` changed
- **THEN** the selector prints `test_alignment` among the unit tests in the default tier

#### Scenario: New shared file
- **WHEN** a change adds a file under `setup/` that only the `setup/` directory area covers
- **THEN** the selector prints `test_alignment` among the unit tests

#### Scenario: Shared test module
- **WHEN** only `tests/test_mux.py` changed
- **THEN** the selector prints `test_mux` and `test_alignment` among the unit tests

### Requirement: Unreadable scan constants stop the selector
`tools/select-tests.py` SHALL stop, naming `tests/test_alignment.py` and the constant, when `SHARED_DIRECTORIES` or `SHARED_TESTS` is missing from that file or is not a literal tuple of strings.

#### Scenario: Scan constant that is not a literal
- **WHEN** `SHARED_TESTS` in `tests/test_alignment.py` is built by an expression instead of a literal tuple of strings
- **THEN** the selector exits with an error that names `tests/test_alignment.py` and `SHARED_TESTS`, and prints no selection

### Requirement: Other inputs of the shared-component checks select the alignment tests
`tools/test-areas.json` SHALL select `test_alignment` for every product's `agent/profile.json`, whose identifiers drive the shared-component scan, and for `tests/test_runtime.py`, whose imports of the shared runtime case classes those checks verify.

#### Scenario: Agent product profile
- **WHEN** only an agent product's `agent/profile.json` changed
- **THEN** the selector prints `test_alignment` among the unit tests

#### Scenario: Runtime test module
- **WHEN** only `tests/test_runtime.py` changed
- **THEN** the selector prints `test_alignment` among the unit tests

### Requirement: Guard keeps shared files on the alignment tests
`tests/test_areas.py` SHALL fail, naming the path, when a tracked file under a directory of `SHARED_DIRECTORIES` or a path of `SHARED_TESTS` does not select `test_alignment` through the selector's own reading of `tests/test_alignment.py`.

#### Scenario: Selector that does not read the scan
- **WHEN** the selector's reading of `tests/test_alignment.py` returns no directory and no shared test
- **THEN** the guard fails naming `network/README.md` and `tests/test_mux.py`
