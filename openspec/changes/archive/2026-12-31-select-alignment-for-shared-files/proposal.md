# Proposal

## Why

Commit `2e6ca7af` added five literal reference-product names to `network/README.md`, and nine `tests/test_alignment.py` cases failed in the CI job `Host unit tests`. `14b6a190` fixed the file. The local check missed the failure because `tools/select-tests.py` did not select `test_alignment` for `network/README.md`: its area `network-docs` has no `unit` entry. On `main` at `14b6a190`, 94 of the 137 files that the shared-component checks of `tests/test_alignment.py` read do not select `test_alignment` in the default tier. A change to any of them can pass locally and then fail in CI.

## What Changes

- `tools/select-tests.py` reads `SHARED_DIRECTORIES` and `SHARED_TESTS` from the source of `tests/test_alignment.py`, without importing it, and passes them to `tools/areas.py`. A changed path under one of those directories, or listed in `SHARED_TESTS`, then selects `test_alignment` in every tier. This works like the existing `SHARED_CODE` rule for `--qualification`: no area of the map lists these paths, so the map cannot drift from the scan.
- The selector stops with a message that names `tests/test_alignment.py` and the constant when either constant is missing or is not a literal tuple of strings, so the rule cannot turn off without a sign.
- `tools/test-areas.json` gets one new area for the other files the shared-component checks read: every `products/*/agent/profile.json`, whose `identifiers` drive the scan, and `tests/test_runtime.py`, whose imports of the shared runtime case classes those checks verify. Both select `test_alignment`. `launcher-core` and `toolchain-state` drop their own `test_alignment` entry, because the new rule covers all their paths.
- `tests/test_areas.py`: the guard fails, naming the path, when a tracked file under a `SHARED_DIRECTORIES` directory or a `SHARED_TESTS` path does not select `test_alignment` through the selector. Mutation tests show that the guard names `network/README.md` when the selector's reading is lost. Library, reader and scenario tests cover the rule, the strict reader and the new area. Two scenario expectations for the shared runtime case modules now include `test_alignment`.
- Docstrings in `tools/select-tests.py` and `tools/areas.py` name the new rule, and a comment in `tests/test_alignment.py` says that the selector reads both constants as literals.
- Not changed: the repository-wide `LineEndings` check, which reads every file, and the `LauncherConsistency` inputs that the map already selects. `design.md` explains why.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `test-selection`: four added requirements, and no existing requirement changes:
  - shared files select `test_alignment` in every tier, with the scan's directories and shared tests read from the test module's source;
  - unreadable scan constants stop the selector;
  - the other inputs of the shared-component checks (product profiles and `tests/test_runtime.py`) select `test_alignment`;
  - the guard keeps every tracked shared file on `test_alignment`.

## Impact

- **Code:** `tools/select-tests.py`, `tools/areas.py` and `tools/test-areas.json`. Both Python files stay standard-library only and compatible with Python 3.9. The selector parses `tests/test_alignment.py` with `ast` and never imports or runs it.
- **Tests:** `tests/test_areas.py`, plus a comment in `tests/test_alignment.py`. `tests/test_alignment.py` scans itself and stays free of agent and product identifiers. The new `tests/test_areas.py` cases name no product: they find product profiles by glob.
- **Selections:** default-tier selections for the 94 files, for agent product profiles and for `tests/test_runtime.py` gain `test_alignment` (about 9 seconds with four workers). `--tag` and `--full` already run the whole unit discovery, so their commands do not change. The map digest changes.
- **Not affected:** product trees, shipped code, runner modes, `tools/release-run.sh` and the `--checklist` format. `CHANGELOG.md` gets no entry, because past selector changes to maintainer tooling added none (task 4.1).
