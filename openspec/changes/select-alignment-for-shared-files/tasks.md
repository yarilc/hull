# Tasks

Line numbers name the passages on `main` at `14b6a190`. Earlier edits move the lines, so locate each passage by its text. `design.md` gives the reasons for each decision (D1-D5). Scratch files go under `.scratch/select-alignment-for-shared-files/` in the workspace root. Point `HULL_TEST_TMPDIR` at a new private `0700` directory there for every unit run.

## 1. Baseline

- [x] 1.1 Before any edit, on `main` at `14b6a190`, write a scratch script that applies the scan of `tests/test_alignment.py` to `git ls-files`: files under `SHARED_DIRECTORIES` outside `SKIPPED_PARTS`, plus `SHARED_TESTS`. It runs `selector.select_paths([path], 'default')` for each path, and prints the number of scanned paths, the paths without `test_alignment` and their count. Run it, and time `python3 -B tools/parallel_tests.py test_areas`. Verify that the script reports 137 paths and 94 without `test_alignment`, among them `network/README.md`, and keep both results for `verification.md`.

## 2. Selection rule

- [x] 2.1 In `tools/areas.py`, add the constant `ALIGNMENT_MODULE = 'test_alignment'` and the keyword `shared_components=()` to `select()` (line 241). In the per-path loop, beside the `SHARED_CODE` rule (line 279) and after the `ignore` early exit, add `ALIGNMENT_MODULE` to `unit` when the path matches any pattern through `matches()` (D3). Extend the `select()` docstring, or the module docstring next to the import-graph sentence, with one sentence on the two outside rules: `SHARED_CODE` selects `--qualification`, and the shared-component patterns select `test_alignment`. In `tests/test_areas.py` `Library`, next to `test_shared_code_selects_qualification` (line 178), add a case. With `shared_components=('core/',)`, `core/util.py` and the deleted `core/removed.txt` select `test_alignment`. Without the keyword they do not. An ignored path such as `LICENSE` does not, even with `shared_components=('LICENSE',)`. Verify with `python3 -B tools/parallel_tests.py -k Library test_areas`.
- [x] 2.2 In `tools/select-tests.py`, add the constant `ALIGNMENT_FILE = 'tests/test_alignment.py'` and `shared_components(root=ROOT)` next to `shared_code()` (line 68). The function parses the file with `ast.parse`, finds the module-level single-target assignments to `SHARED_DIRECTORIES` and `SHARED_TESTS`, and evaluates each with `ast.literal_eval`. It returns `<directory>/` for each directory, then each `SHARED_TESTS` path. It raises `SystemExit` with `select-tests: tests/test_alignment.py: <reason>` when the file is missing or does not parse, when a constant is missing, or when a constant is not a tuple of non-empty strings, and the reason names the constant (D2). Pass `shared_components=shared_components()` from `select_paths()` (line 111-116). Add one sentence to the module docstring (around line 12-14): a changed path in the shared-component scan of `tests/test_alignment.py` selects `test_alignment`. Keep the file standard-library only and Python 3.9 compatible: no `match`, no `|` unions, no `removeprefix`. In `tests/test_areas.py`, add a test class `ScanReader` that writes a synthetic `tests/test_alignment.py` into a temporary root under `HULL_TEST_TMPDIR`, with neutral names only. It covers these cases:
  - literal constants return the expected patterns in order;
  - `SHARED_TESTS = tuple(sorted(['tests/a.py']))` exits with a message that names `tests/test_alignment.py` and `SHARED_TESTS`;
  - a missing `SHARED_DIRECTORIES` exits naming `SHARED_DIRECTORIES`;
  - a syntax error, and a missing file, exit naming `tests/test_alignment.py`.

  Verify with `python3 -B tools/parallel_tests.py -k ScanReader test_areas`, and that `python3 -I tools/select-tests.py network/README.md` prints `test_alignment` under "Unit tests".
- [x] 2.3 In `tests/test_alignment.py`, above `SHARED_DIRECTORIES` (line 24), add a comment: `tools/select-tests.py` reads `SHARED_DIRECTORIES` and `SHARED_TESTS` as literals, so a change to any listed path selects this module, and both must stay literal tuples of strings. Use no agent or product identifier: the file scans itself. Verify with `python3 -B tools/parallel_tests.py test_alignment` and with `git diff -U0 tests/test_alignment.py`, which must show only comment lines.

## 3. Map and guard

- [x] 3.1 In `tools/test-areas.json`, make three edits (D1):
  - add the area `alignment-inputs` with `paths` `["products/*/agent/profile.json", "tests/test_runtime.py"]` and `unit` `["test_alignment"]`, next to `line-endings` (line 713);
  - remove `test_alignment` from the `unit` lists of `launcher-core` (line 105) and `toolchain-state` (line 255);
  - leave every other area as it is.

  Verify that `python3 -I tools/select-tests.py <path>` still prints `test_alignment` for `launcher/core.sh` and `setup/family-paths.json`, and now prints it for `tests/test_runtime.py` and for each agent product's `agent/profile.json`. Also verify that `tools/areas.py` loads the map (`python3 -I tools/select-tests.py --json HEAD HEAD` exits 0).
- [x] 3.2 In `tests/test_areas.py`, extend `guard_problems()` (line 250) with a `shared_components` input (D4). Expand the directory patterns over `files`, add every `SHARED_TESTS` path, and report `shared file without test_alignment: <path>` for each path whose `select([path])['unit']` lacks `test_alignment`. Store `cls.components = selector.shared_components()` in `Guard.setUpClass` and pass it from `Guard.problems()`. In `test_map_is_complete` (line 303), assert that `network/` and `tests/test_mux.py` are in `self.components`. In `test_mutations_are_named` (line 307), patch `selector.shared_components` to return `()`, next to the `SHARED_CODE` mutation. Assert that the problems include `shared file without test_alignment: network/README.md` and `shared file without test_alignment: tests/test_mux.py`. Update the `guard_problems()` docstring if it lists the checks. Verify with `python3 -B tools/parallel_tests.py -k Guard test_areas`, and confirm once, by disabling the new loop in `guard_problems()` and then restoring it, that the mutation case fails without it.
- [x] 3.3 In `tests/test_areas.py` `Scenarios` (line 342), add these cases:
  - `network/README.md` selects `test_alignment` in the default and `tag` tiers;
  - `tests/test_mux.py` selects `test_mux` and `test_alignment`;
  - `setup/new_notes.md`, an untracked path, selects `test_alignment`;
  - every tracked `products/*/agent/profile.json`, found by glob over `repository_files()` so that no product name is written, selects `test_alignment`, and so does `tests/test_runtime.py`.

  Change the expected unit lists of `test_shared_engine_cases_change` (line 424) to `['test_alignment', 'test_runtime', 'test_update_check']`, and of `test_shared_common_runtime_cases_change` (line 431) to `['test_alignment', 'test_runtime']`. Verify with `python3 -B tools/parallel_tests.py test_areas`. Compare the module's run time with the baseline of 1.1. If the guard adds more than a few seconds, cache the reader per root as D2 allows.
- [x] 3.4 Run the scratch script of 1.1 again on the edited tree. Verify that it reports 137 paths and 0 without `test_alignment`, against 94 at the baseline.

## 4. Documentation decisions

- [x] 4.1 Confirm that no document outside the docstrings of tasks 2.1 and 2.2 needs a change, and record each finding in `verification.md`:
  - `CHANGELOG.md` gets no entry: `[Unreleased]` is empty, and past selector and map changes added none (`grep -n -i "select-tests\|test-areas" CHANGELOG.md` finds nothing).
  - The `tests/test_areas.py` row of `docs/launcher-test-map.md` (around line 973) still describes the module.
  - The "Testing Guidelines" of `AGENTS.md` and `docs/release-cycles.md` describe how to run the selector, not its rules.

  Verify with `git diff --stat`, which lists only `tools/areas.py`, `tools/select-tests.py`, `tools/test-areas.json`, `tests/test_areas.py`, `tests/test_alignment.py` and the change directory.

## 5. Integration verification and record

- [x] 5.1 Run `python3 -I tools/select-tests.py` and every check it prints that the session supports. Expected: at least these:
  - `python3 -B tools/parallel_tests.py` with `test_alignment` and `test_areas`;
  - the Python 3.9 compile (`py39`) of `tools/areas.py`, `tools/select-tests.py`, `tests/test_areas.py` and `tests/test_alignment.py`;
  - `git diff --check`;
  - `openspec validate select-alignment-for-shared-files --strict`.

  Run the Python 3.9 compile in `localhost/al2023-systemd:1.1.0`, the Python 3.9 image of the session library. Mount the checkout read-only, use `--network=none --pull=never`, and call `compile()` on each file so nothing is written. Record the check as unavailable, with the reason, if the image is absent. Run at most two containers at a time. Run independent checks in parallel on a cheaper, faster model where the agent can start subagents. Give each subagent a prepared script with its own scratch directory and log, and check every report against its log. With the change's files staged, before the runner commits them, run `python3 -I -B .github/scripts/privacy.py staged`. Verify that every printed command passed or is recorded as unavailable with its reason.
- [x] 5.2 Write `openspec/changes/select-alignment-for-shared-files/verification.md`. It holds the selector output with its `map sha256`, one result per command, the baseline of 1.1, the `test_areas` run time of 3.3, the count of 3.4, the findings of 4.1 and any unavailable check with its reason. Name no AI model, and say "a cheaper, faster model" where it matters. Then remove `.scratch/select-alignment-for-shared-files/`. Verify that the record names every printed command, that `openspec validate select-alignment-for-shared-files --strict` still passes, and that the scratch directory is gone.

## Follow-up after closure

- No check on another host is expected: the selector and the guard are host tools that need only Git and Python 3.9 or later, and CI runs `test_areas` and `test_alignment` on every push.
- Sync the delta spec into `openspec/specs/test-selection/spec.md` and archive the change when the user asks.
