## ADDED Requirements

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
