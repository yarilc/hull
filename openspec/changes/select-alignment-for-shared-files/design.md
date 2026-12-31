# Design

## Context

See `proposal.md` for the motivation. This section describes the selector's current rules and what `tests/test_alignment.py` reads, on `main` at `14b6a190`.

`areas.select()` in `tools/areas.py` picks unit modules in four ways:

- the map's areas;
- a changed test module selects itself;
- a test helper selects the modules that name it;
- the import closure of every changed `.py` file.

It also applies one rule that comes from outside the map: a path in `SHARED_CODE` selects `--qualification`. `tools/select-tests.py` gets `SHARED_CODE` by parsing `network/qualification_records.py` with `ast` and passes it to `select()`. `tests/test_areas.py` (`guard_problems`) goes through `selector.select_paths()` to prove that every `SHARED_CODE` path selects the mode. A mutation test patches `selector.shared_code` to return `()` and expects the guard to name `launcher/macos/guest.py`.

`tests/test_alignment.py` reads files by path, not by import, so the import closure never reaches what it inspects. Its inputs fall into three groups:

| Check group | What it reads | Selects `test_alignment` today |
|---|---|---|
| `SharedComponentAlignment`: identifier scan, neutral-name collisions, profile readers | `shared_files()`: every file under `SHARED_DIRECTORIES` (`.github`, `network`, `setup`, `launcher`) outside `SKIPPED_PARTS`, plus `SHARED_TESTS`. That is 137 paths (70 tracked files in the directories and 67 listed tests). | 43 of 137. The 94 others include `network/README.md`, `network/*.py`, `setup/*.py`, `launcher/engine/`, `launcher/macos/` and most `SHARED_TESTS` modules. |
| `SharedComponentAlignment`: identifier sources | `products/*/agent/profile.json` (`identifiers`), the fixture profiles | `hull-core` yes (`product-assembly`, `reference-profile`). The six agent products no. Fixtures yes (`full`). |
| `SharedComponentAlignment`: shared case imports | `tests/test_runtime.py` of the assembled reference tree, a copy of the monorepo file | No. Its areas are `pinned-test-modules` and `product-test-trees`. |
| `LauncherConsistency` | the assembled reference tree: `entry/`, `launcher/core.sh`, `products/hull-core/`, `Containerfile.base`, `tools/assemble.py`, the help sources, `network/agent_profile.py` | Yes, through `entry`, `launcher-core`, `reference-profile`, `product-assembly`, `help` and `full`. The one exception is `tools/render_docs.py` (`rendered-docs`). |
| `LineEndings` | every tracked and new unignored file | Only `.gitattributes` (`line-endings`). |

How the scan's own constants interact with selection:

- **`UNSCANNED`** (`setup/family-paths.json`): only the identifier violations skip it. `neutral_collisions()` still reads it, so it stays in the rule. It is under `setup/` anyway.
- **`SKIPPED_PARTS`** (`__pycache__`, `bin`): `.gitignore` ignores `__pycache__/`. `network/bin/` exists only in installations that `setup/setup.py` creates, never in the monorepo. So no tracked or selectable changed path has such a part, and the selector does not need to read `SKIPPED_PARTS` (D2).
- **`FIXTURE_FILES`**: the fixture files in `SHARED_TESTS` are under the map's `full` list, which already selects everything, `test_alignment` included. The new rule adds `test_alignment` again, with no conflict.
- **Test modules in `SHARED_TESTS`**: they are classified `test` and select themselves. `select()` applies the area loop and the path rules to every kind of path, so the new rule adds `test_alignment` to them as well.

A host run of `python3 -B tools/parallel_tests.py test_alignment` took about 9 seconds with four workers (32 tests).

## Goals / Non-Goals

**Goals:**

- Every path that the `SharedComponentAlignment` checks read selects `test_alignment` in the default tier, with no hand-written copy of the scan's path list.
- The selector stays fast and deterministic: it reads `tests/test_alignment.py` with `ast` and never imports it. Importing it would assemble the reference product through `tests/sandbox_profile.py`.
- `tools/areas.py` and `tools/select-tests.py` stay standard-library only and compatible with Python 3.9.
- The guard proves that the selector applies its reading, the same way it proves the `SHARED_CODE` rule.

**Non-Goals:**

- `LineEndings` (D5).
- `tools/render_docs.py` and the other `LauncherConsistency` inputs (D5).
- The leniency of the existing `shared_code()` reader, which returns `()` when it finds nothing. This change does not touch it.
- Splitting `tests/test_alignment.py`, or changing what it checks.

## Decisions

### D1. Derive the scan in the selector, and declare only the fixed extra inputs in the map

Options considered:

| Option | For | Against |
|---|---|---|
| **A. Derive** (chosen for the scan): the selector parses `SHARED_DIRECTORIES` and `SHARED_TESTS` and passes them to `areas.select()`, as it does with `SHARED_CODE`. | No duplicated list. A new file in a shared directory or a new `SHARED_TESTS` entry selects `test_alignment` with no map edit. This follows the `select-tests-by-area` precedent (its D1/D3): "`--qualification` for a `SHARED_CODE` path comes from a rule, not from an area, so the map cannot drift". | `tools/areas.py` names one more module (`test_alignment`), as it names `--qualification`. The selector depends on two constant names in a test module. |
| **B. Declare**: one area with `.github/`, `network/`, `setup/`, `launcher/` and the 67 `SHARED_TESTS` paths, selecting `test_alignment`, with a guard that compares it to the scan. | The map would still list everything that runs, and `areas.py` would stay generic. | It copies about 70 paths that already live in `SHARED_TESTS`, and every edit to `SHARED_TESTS` needs a matching map edit. The guard would still have to parse `tests/test_alignment.py`, so B keeps the coupling of A and adds the copy. |
| **C. Combine**: derive the scan (A), and declare in the map the few inputs that are read through code paths rather than constants. | Each kind of input uses the mechanism that fits it. | Two places to look, but each owns a different kind of input. |

Decision: **C**. Option A covers the 137-path scan. The map gets one new area, `alignment-inputs`, with `products/*/agent/profile.json` (the identifier sources of the scan) and `tests/test_runtime.py` (read by `runtime_case_problems()`), selecting `test_alignment`. No constant names these two inputs: `product_identifiers()` builds its glob from `agent_profile.PROFILE`, and `runtime_case_problems()` hard-codes the test module. Declaring them is the plain way to cover them, and scenario tests keep them covered (D4).

In the same edit, `launcher-core` (`launcher/core.sh`) and `toolchain-state` (`setup/family-paths.json`) drop `test_alignment` from their `unit` lists, because the derived rule covers every path they list. Every other area that names `test_alignment` keeps it, because it also covers paths outside the scan: `entry`, `reference-profile`, `windows` (`*.ps1`, `tests/windows/`), `github-releases` (`VERSION`, `CHANGELOG.md`), `help`, `line-endings` and `product-assembly`.

### D2. A strict reader in `tools/select-tests.py`

`shared_components(root=ROOT)` sits next to `shared_code()`. It parses `tests/test_alignment.py` with `ast.parse` and finds the module-level single-target assignments to `SHARED_DIRECTORIES` and `SHARED_TESTS`. It evaluates each with `ast.literal_eval`. It returns one tuple of patterns in the map's syntax: `<directory>/` for each directory, then each `SHARED_TESTS` path unchanged. With patterns, `areas.matches()` applies the rule to deleted paths as well, as it does for directory areas. `SKIPPED_PARTS` is not read, for the reason given in Context. If a file with such a part were ever tracked, the rule would select `test_alignment` for it anyway, which is safe.

The reader is strict. It raises `SystemExit` with a message of the form `select-tests: tests/test_alignment.py: SHARED_TESTS must be a literal tuple of strings` in these cases:

- the file is missing or cannot be parsed;
- a constant is missing;
- a constant is not a literal tuple of non-empty strings.

The selector's `git()` helper reports failures the same way. The strictness differs from `shared_code()` on purpose. A silent `()` would remove the rule. The guard would then check an empty set and pass, and only an anchor assertion would catch it. Failing loudly makes a refactor of the constants an explicit edit of the reader. A comment above `SHARED_DIRECTORIES` in `tests/test_alignment.py` says that `tools/select-tests.py` reads both constants as literals. The comment must stay free of identifiers, because the file scans itself.

The selector calls the reader on every `select_paths()` call, like `shared_code()`, and the parse costs milliseconds. If the guard's run time grows noticeably, the reader may cache its result per root. The guard's mutation test does not depend on that cache, because `mock.patch.object` replaces the module attribute that `select_paths()` looks up at each call.

Alternative considered: importing `tests/test_alignment.py`. Rejected: the import assembles the reference product into a temporary tree, needs `tools/assemble.py` and the products, and is slow. The selector must stay fast and side-effect free.

### D3. `areas.select(..., shared_components=())` adds `test_alignment`

`select()` gets a keyword `shared_components=()`, a tuple of map-style patterns, next to `shared_code=()`. It sits beside the `SHARED_CODE` rule in the per-path loop, after the `ignore` early exit: a changed path that matches any pattern adds `test_alignment` to `unit`. A module constant (`ALIGNMENT_MODULE = 'test_alignment'`) names the module once. `select_paths()` in the selector passes `shared_components=shared_components()`. The default `()` keeps every synthetic-map case of `tests/test_areas.py` unchanged.

The rule applies in every tier. `--tag` and `--full` already run the whole discovery, so their commands do not change. Their `--json` `selection.unit` lists `test_alignment` for those paths as well.

### D4. Guard and tests

- **Guard:** `guard_problems()` gets a `shared_components` input. It builds the expected set the way `shared_files()` does, over the guard's tracked file list: every file that matches a directory pattern, plus every `SHARED_TESTS` path. Each path must have `test_alignment` in `select([path])['unit']`, where `select` is the default `selector.select_paths(..., 'default', amap, files)`. A path that fails is reported as `shared file without test_alignment: <path>`. `Guard.setUpClass` stores `selector.shared_components()`, and `test_map_is_complete` asserts two anchors, `network/` and `tests/test_mux.py`, as it asserts `launcher/macos/guest.py` for `SHARED_CODE`.
- **Negative mutation:** with `mock.patch.object(selector, 'shared_components', return_value=())`, the guard names `network/README.md` (the case that reached CI) and `tests/test_mux.py`. The expected set comes from `setUpClass`, before the patch, so only the selection loses the rule. This proves that a covered shared file without `test_alignment` fails the guard and names the file.
- **Library:** `areas.select(..., shared_components=('core/',))` adds `test_alignment` for `core/util.py` and for the deleted `core/removed.txt`. Without the keyword it adds nothing, and an ignored path adds nothing.
- **Reader:** a synthetic `tests/test_alignment.py` in a temporary root covers these cases:
  - literal constants give the expected patterns;
  - `SHARED_TESTS = tuple(sorted(...))` exits naming the file and `SHARED_TESTS`;
  - a missing `SHARED_DIRECTORIES` exits naming that constant;
  - a syntax error exits naming the file.
- **Scenarios** on the real map:
  - `network/README.md` selects `test_alignment` in the default and `--tag` tiers;
  - `tests/test_mux.py` selects `test_mux` and `test_alignment`;
  - a new untracked file under `setup/` selects `test_alignment`;
  - every tracked `products/*/agent/profile.json`, found by glob so that no product name is written, selects `test_alignment`, and so does `tests/test_runtime.py`.
- **Existing scenario tests** that assert an exact unit list for a `SHARED_TESTS` path now include `test_alignment`. `test_shared_engine_cases_change` expects `['test_alignment', 'test_runtime', 'test_update_check']`, and `test_shared_common_runtime_cases_change` expects `['test_alignment', 'test_runtime']`. No main spec scenario names those lists. `test_tools_only_change` (`tools/render_docs.py`) is unaffected.

### D5. What stays out, and why

- **`LineEndings`:** it reads every tracked and new file. Covering it path by path would put `test_alignment` on every change. That contradicts the default tier's purpose and the `Tools-only change` scenario, whose test asserts `['test_render_docs']`. The residual risk is small. `.gitattributes` (`* text=auto eol=lf`) turns CRLF into LF when a file is staged. A scratch Git repository confirmed this: a staged `a\r\nb\r\n` was stored as `a\nb\n`. A lone CR survived staging, and `git diff --cached --check` did not report it. CI's host unit tests and the `--tag`/`--full` whole discovery still run `LineEndings`, and `.gitattributes` still selects it.
- **`tools/render_docs.py`:** `LauncherConsistency` reads help files that it renders, but `test_render_docs` and the render check verify its output. Adding `test_alignment` would change the exact unit list that the `Tools-only change` scenario test asserts. The other `LauncherConsistency` inputs already select `test_alignment`.

## Risks / Trade-offs

- [Someone adds a scan source to `shared_files()` beyond the two constants] → The selector would miss it. Mitigation: the comment next to the constants, and review. This is an accepted limit of parsing without importing.
- [The reader reads the working tree's `tests/test_alignment.py`, also for a `BASE HEAD` range] → `shared_code()` does the same. If the range changes the constants, it also changes `tests/test_alignment.py`, which then selects itself.
- [Strict reader: the selector stops while `tests/test_alignment.py` is half edited] → The message names the file and the constant. This is intended: no selection is better than a silently partial one.
- [Default-tier time] → About 9 seconds with four workers, added only to selections that did not include `test_alignment`. Most affected paths already select heavier suites, such as `test_launcher` or `test_session`.
- [Guard run time] → About 137 more `select_paths()` calls, each of which parses two small files. The record compares the `test_areas` run time with `main`. D2 allows a per-root cache if the difference matters.
- [`tools/areas.py` names a test module] → It already names `--qualification` for `SHARED_CODE`. The name lives in one constant.

## Migration Plan

No migration. The map digest changes, and `verification.md` records the new value. To roll back, revert the change's commits.
