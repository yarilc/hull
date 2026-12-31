# Verification

## Environment and method

- Session: Linux `aarch64`, native storage under the workspace mount. The change edits documents, four `## Purpose` paragraphs of main specs and shared memory. No code, test, template or product definition changed, so the selector printed no image, lint or runner-mode entry and no container check was needed.
- Private `0700` scratch directories lived under `.scratch/align-hull-contracts-and-maintainer-docs/`, with `HULL_TEST_TMPDIR` set to a private directory there for the unit run. They were removed after the results below were recorded (task 10.2).
- The three independent check groups (unit modules, lint and repository checks, OpenSpec validations) ran in parallel as subagents on a faster model. Each ran one prepared script with its own scratch directory and log. Every reported result below was compared with its log before it was recorded. No check shared a container engine, because none uses one.
- No real credentials, authenticated provider calls, pushes or remote Git repositories were used.
- `python3 -I -B .github/scripts/privacy.py staged` ran with every file of the change staged and before each commit. `privacy.py check --ref HEAD` runs on the final commit, which holds this file, so its result is in the runner's report and not here.

## Test selector

```text
24 changed paths since HEAD (working tree), tier default
Unit tests:
  python3 -B tools/parallel_tests.py test_parity test_spike_rovo_dev
Checks:
  git diff --check
  python3 -I tools/parity.py check block
  python3 -I tools/render_docs.py --check
  python3 -I tools/legacy-names.py
  python3 -I tools/assemble.py check
  openspec validate align-hull-contracts-and-maintainer-docs --strict
  openspec validate github-releases --strict --type spec
  openspec validate release-runner --strict --type spec
  openspec validate unit-test-runner --strict --type spec
  openspec validate upstream-update-check --strict --type spec
map sha256 ad168a492b0c59dbeba282222234532eb7fd87e8c9a4d72945666e9cd393bd13
```

The selector ran before this file existed. This file maps to no further check.

## Results of the printed commands

| Command | Result |
| --- | --- |
| `python3 -B tools/parallel_tests.py test_parity test_spike_rovo_dev` | Passed: 17 tests in 4 workers, `OK`, exit 0. These are the modules the map assigns to `AGENTS.md` and `docs/rovo-dev-spike.md`. |
| `git diff --check` | Passed, exit 0. `git diff --cached --check` with the change staged also exited 0. |
| `python3 -I tools/parity.py check block` | Passed, exit 0: `block: aligned`, `claude: aligned`. |
| `python3 -I tools/render_docs.py --check` | Passed, exit 0. |
| `python3 -I tools/legacy-names.py` | Passed, exit 0. `python3 -I tools/legacy-names.py .` also exited 0. |
| `python3 -I tools/assemble.py check` | Passed, exit 0. |
| `openspec validate align-hull-contracts-and-maintainer-docs --strict` | Passed: the change is valid, with no warning. |
| `openspec validate github-releases --strict --type spec` | Passed: the specification is valid. |
| `openspec validate release-runner --strict --type spec` | Passed: the specification is valid. |
| `openspec validate unit-test-runner --strict --type spec` | Passed: the specification is valid. |
| `openspec validate upstream-update-check --strict --type spec` | Passed: the specification is valid. |
| `python3 -I -B .github/scripts/privacy.py staged` | Passed, exit 0, with the whole change staged. |

No printed command was unavailable. The selector printed no runner mode, so the change records no mode as unavailable.

## Scratch scripts of task 1.1

Both scripts are read-only and ran from the workspace scratch directory against the `hull` checkout.

- **Links** (`check_links.py`): checks the relative links and `#fragment` anchors of the seven edited documents, and every link to them from `AGENTS.md`, `docs/`, `docs/validation/`, `products/*/docs/` and `docs/templates/`.
  - Before the edits: one problem, `network/README.md:272` linking `../docs/setup.md`, which exists only in an assembled product tree.
  - After the edits: `LINKS problems=0`. The seven documents hold 1, 3, 0, 6, 10, 0 and 0 local links (`docs/launcher-contract.md`, `docs/network-contract.md`, `network/README.md`, `docs/propagation.md`, `docs/release-cycles.md`, `docs/rovo-dev-spike.md`, `AGENTS.md`), and 11 inbound links resolve.
- **Test citations** (`check_tests.py`): every backticked `test_*` name or glob in `docs/launcher-contract.md` must match a `def test_*` under `tests/`.
  - Before the edits: 16 places and 13 names matched no test.
  - After the edits: 1739 test functions, 43 citations, `UNMATCHED places=0 names=0`. A citation names a case that covers the same behavior, or was removed with no rename note.

## Checks beyond the selector

- **Root refusals (task 4.2).** `python3 -I network/agent_profile.py image toolchain development` exits 1 with `invalid agent profile: missing or unreadable agent/profile.json`. `bash tests/run-runtime.sh --guard` exits 2 with `has no agent/profile.json; run: python3 -I tools/product-tests.py --product hull-core --mode guard`. Both match what `network/README.md` now says.
- **Scenario headers (task 8.2).** A script compared every MODIFIED requirement of the seven deltas with its main spec: 15 requirements, every scenario header of the main spec kept, no problem. The deltas still match the edited documents: the smoke `session` runs in the mode setup saved (`docs/release-cycles.md`), the guard and engine builds never pull while a product build pulls only an absent exact base, and the entry is the shared `entry/hull.sh` with its Darwin dispatch (`docs/launcher-contract.md`).
- **Shared memory (task 9.1).** `grep -c "project-egress-acl" openspec/workspace-history/memory/open-items.md` prints 0. The `Updated:` line of `open-items.md` and its index line in `README.md` read `2026-12-31`, the apply date. Relative links of the memory directory: 24 checked, 0 problems after one repair. `status.md` still linked the active `align-hull-user-docs-and-specs` change, which the coordinator archived: the link now names `openspec/changes/archive/2026-12-31-align-hull-user-docs-and-specs/` and the entry says its deltas are synced, which a comparison of its 25 requirements with the main specs confirmed.
- **Code facts** behind the edits were read in the code, not copied from the old text: `launcher/core.sh` (`core_session_environment`, hook refusals, probe exclusions, engine budgets, default mode, `--hull-version`, `--hull-local`), `entry/hull.sh`, `launcher/windows/core.ps1`, `launcher/macos/entry.py`, `network/agent_profile.py`, `network/session.py:723-724`, `network/revisions.py:9`, `network/mirror.py:22-24` and `:517-521`, `network/control.py` and `network/proxy.py` (readiness fields), `setup/netlog.py:276`, `tests/test_guard.py:153-167`, `tools/smoke-candidate.sh:336`, `.github/scripts/package_release.py:189-242`, `tools/propagate_kit.py` and `tools/verify-published-release.py` (usage docstrings).

## Observations outside the change

- The header comment of `tools/release-run.sh` still says the builds run "without pulling base images". The documents now say a product build pulls an absent exact base. Fixing the comment is a code edit outside this change.
- `docs/launcher-test-map.md` is not in scope and was not edited.
