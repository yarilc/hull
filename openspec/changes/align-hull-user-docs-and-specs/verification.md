# Verification

## Environment and method

- Session: Linux `aarch64` on macOS `virtiofs`, host UID 501 and engine UID 1000.
- `tools/parallel_tests.py` ran with `/usr/local/bin` removed from `PATH`.
- Private `0700` scratch directories were created under `.scratch/align-hull-user-docs-and-specs/`, `.scratch/align-docs/`, and `/hull-scratch/align-docs/`. Runner-mode workarounds used a shared-workspace test tree, native temporary state, and a copy of `tests/run-runtime.sh` with `--user 1000:1000`; repository files were not changed by those workarounds.
- Independent checks ran in parallel with prepared scripts, separate scratch directories, and separate logs. Container checks were serial or limited to two containers. Every reported result below was checked against its log.
- No real credentials, authenticated provider calls, pushes, or remote Git repositories were used.

## Test selector

```text
75 changed paths since HEAD (working tree), tier default
Images:
  localhost/hull-core:latest
  localhost/hull-core-guard-toolchain:development
Prepare:
  podman build --pull=never --tag localhost/hull-core-engine:latest launcher/engine
Unit tests:
  python3 -B tools/parallel_tests.py
Lint:
  bash tools/shellcheck.sh .
  bash tools/powershell.sh .
  compile with Python 3.9 (Rocky 9 image): tests/products/hull-quartz/test_wrapper_agent.py tests/test_alignment.py tests/test_assemble.py tests/test_products.py tests/test_render_docs.py tests/test_update_check.py tests/test_wrapper.py tools/assemble.py tools/render_docs.py
Checks:
  git diff --check
  python3 -I tools/render_docs.py --check
  python3 -I tools/legacy-names.py
  python3 -I tools/assemble.py check
  python3 -I tools/product-tests.py --product hull-amber
  python3 -I tools/product-tests.py --product hull-cobalt
  python3 -I tools/product-tests.py --product hull-core
  python3 -I tools/product-tests.py --product hull-jade
  python3 -I tools/product-tests.py --product hull-opal
  python3 -I tools/product-tests.py --product hull-quartz
  python3 -I tools/product-tests.py --product hull-slate
  python3 -I tools/parity.py check block
  python3 -I -B .github/scripts/package_release.py --report-smoke
  podman run --rm -v "$PWD/toolchain-kit:$PWD/toolchain-kit:ro" -w "$PWD/toolchain-kit" docker.io/rhysd/actionlint:1.7.7 -no-color .github/workflows/ci.yml .github/workflows/release.yml
  openspec validate align-hull-user-docs-and-specs --strict
Runner modes:
  python3 -I tools/product-tests.py --product hull-core --mode setup
  python3 -I tools/product-tests.py --product hull-core --mode setup-runtime
  python3 -I tools/product-tests.py --product hull-core --mode qualification
  python3 -I tools/product-tests.py --product hull-core --mode wrapper
  python3 -I tools/product-tests.py --product hull-core --mode runtime
  python3 -I tools/product-tests.py --product hull-core --mode network-feasibility
  python3 -I tools/product-tests.py --product hull-core --mode network-policy
  python3 -I tools/product-tests.py --product hull-core --mode mux
  python3 -I tools/product-tests.py --product hull-core --mode guard
  python3 -I tools/product-tests.py --product hull-core --mode network
Manual:
  on Apple Silicon with rootless libkrun, verify setup and launch of an assembled product tree using that tree's rendered docs/macos.md checklist
  on a Windows host, from the `hull` checkout, in Windows PowerShell 5.1: .\tools\windows-validate.ps1 -Checkout <assembled or extracted product tree>, never on the monorepo root
Selects everything: tests/fixtures/agent/help/acl.txt (listed in "full")
Selects everything: tests/fixtures/agent/help/local.txt (listed in "full")
Selects everything: tests/fixtures/agent/help/main.txt (listed in "full")
Selects everything: tests/fixtures/agent/help/mirror.txt (listed in "full")
Selects everything: tests/fixtures/shell-agent/help/acl.txt (listed in "full")
Selects everything: tests/fixtures/shell-agent/help/local.txt (listed in "full")
Selects everything: tests/fixtures/shell-agent/help/main.txt (listed in "full")
Selects everything: tests/fixtures/shell-agent/help/mirror.txt (listed in "full")
map sha256 ad168a492b0c59dbeba282222234532eb7fd87e8c9a4d72945666e9cd393bd13
```

Map SHA-256: `ad168a492b0c59dbeba282222234532eb7fd87e8c9a4d72945666e9cd393bd13`.

## Selected checks

| Selected entry | Result | Evidence |
| --- | --- | --- |
| Image `localhost/hull-core:latest` | PASS: built from the assembled recipe through the local HTTPS relay; image `ec19e5c8eaa30731741a5138582d95f141bfa1d32a8520ab0765c73c77ad0c29`, label `build-inputs-hash=82cb4496fefe6da05ea246f23d71eab7f9de4caa58671535c96e1ef913540e3c` | `image-hull-core-proxy/run.log` |
| Image `localhost/hull-core-guard-toolchain:development` | UNAVAILABLE: the current Alpine index and official package URLs provide only `musl`/`musl-dev` 1.2.6-r9; pinned 1.2.6-r7 is absent. No pin or recipe was changed | `image-guard-toolchain-proxy/run.log`, `apkindex-versions/run.log`, `apk-package/run.log`, `apk-package-alternatives/run.log` |
| Prepare `localhost/hull-core-engine:latest` | PASS: image `57a69caa5592c444fd0a6f13b86c12477f6cd19b94bf91c93a03683196089459` | `image-engine-build/run.log` |
| Full unit discovery, `python3 -B tools/parallel_tests.py` | COMPLETED WITH ENVIRONMENT FAILURES: 1578 tests, 283 failures, 21 errors, 162 skipped, 1 unfinished. Failure records were dominated by `test_launcher` (126), then `test_qualification` (9), `test_wrapper` (5), `test_setup` (4), and `test_mirror_validate` (1) | `full-units/run.log`, `unit-log-analysis/run.log` |
| `bash tools/shellcheck.sh .` | PASS; the amd64 image ran under emulation with a platform warning | `final-shellcheck/run.log` |
| `bash tools/powershell.sh .` | PASS: 78 shim cases and 7 smoke-helper cases, exit 0. The initial `Wsl/WSL_E_USER_NOT_FOUND` warning did not fail the run | `final-powershell/run.log` |
| Python 3.9 compile | PASS: `PY39_COMPILE_OK 9` for all nine changed Python files selected | `py39-compile/run.log` |
| `git diff --check` | PASS | `final-diff/run.log` |
| `python3 -I tools/render_docs.py --check` | PASS | `final-render/run.log` |
| `python3 -I tools/legacy-names.py .` | PASS; deliberate citations remained intact | `final-legacy/run.log` |
| `python3 -I tools/assemble.py check` | PASS | `final-assemble/run.log` |
| `python3 -I tools/product-tests.py --product hull-amber` | Host suite had 3 AF_UNIX failures; focused `ProviderTests` in docgen passed 3/3 | `task-3-1-amber/run.log`, `task-3-1-amber-provider/run.log` |
| `python3 -I tools/product-tests.py --product hull-cobalt` | Host suite had 26 failures and 1 error from AF_UNIX/virtiofs; focused restricted and mirror-setup cases in docgen passed 10 + 1 | `task-3-2-cobalt/run.log`, `task-3-2-cobalt-restricted/run.log` |
| `python3 -I tools/product-tests.py --product hull-core` | PASS: 32/32 tests | `task-3-1-core/run.log` |
| `python3 -I tools/product-tests.py --product hull-jade` | Host suite had 12 AF_UNIX failures and 1 virtiofs cache failure; focused `RestrictedTests` in docgen passed 8/8 | `task-3-1-jade/run.log`, `task-3-1-jade-restricted/run.log` |
| `python3 -I tools/product-tests.py --product hull-opal` | Host suite had 2 AF_UNIX failures; focused `ProviderTests` in docgen passed 6/6 | `task-3-3-opal/run.log`, `task-3-3-opal-provider/run.log` |
| `python3 -I tools/product-tests.py --product hull-quartz` | Host suite had 10 failures and 1 error from AF_UNIX/virtiofs; focused restricted and mirror-setup cases in docgen passed 7 + 1 | `task-3-3-quartz/run.log`, `task-3-3-quartz-restricted/run.log` |
| `python3 -I tools/product-tests.py --product hull-slate` | Host suite had 17 AF_UNIX/virtiofs failures; focused `RestrictedTests` in docgen passed 7/7 | `task-3-3-slate/run.log`, `task-3-3-slate-restricted/run.log` |
| `python3 -I tools/parity.py check block` | PASS: family block and Claude import aligned | `final-parity/run.log` |
| `python3 -I -B .github/scripts/package_release.py --report-smoke` | Exit 0. All 14 existing records were reported stale after the intended functional changes; the canonical record was not edited | `final-smoke-report/run.log` |
| actionlint on toolchain-kit workflows | PASS | `final-actionlint/run.log` |
| `openspec validate align-hull-user-docs-and-specs --strict` | PASS | `final-openspec/run.log` |

## Runner modes

| Mode | Result | Evidence |
| --- | --- | --- |
| `setup` | 144 tests: only the known SELinux disposable-workspace labeling expectation failed | `mode-setup-user1000/run.log` |
| `setup-runtime` | 2 environment failures: guard-build DNS was not propagated, and the nested engine did not apply budgets or preserve the expected container | `mode-setup-runtime-user1000/run.log` |
| `qualification` | 66 tests: contract cases passed; `QualificationRuntime` errored because `localhost/hull-core-guard-toolchain:development` is absent | `mode-qualification-user1000/run.log` |
| `wrapper` | 193 tests: all passed except the same 2 SELinux label cases (`isolated` and `shared`); 1 skip | `mode-wrapper-debug/run.log` |
| Default `runtime` | 39 tests: 11 failures, all in `SessionEngineTests` because `/usr/bin/newuidmap` exits 1; 1 skip. Other runtime cases passed | `mode-runtime-user1000/run.log` |
| `network-feasibility` | PASS: 1 test with the UID 1000 workaround. The expected `DESIGN BLOCKER` evidence was printed and the test passed | `mode-feasibility-user1000-workspace/run.log` |
| `network-policy` | PASS: 18 tests with the UID 1000 workaround | `mode-network-policy-user1000/run.log` |
| `mux` | PASS: 34 tests | `mode-mux/run.log` |
| `guard` | UNAVAILABLE: exit 125 because `localhost/hull-core-guard-toolchain:development` is absent | `mode-guard-user1000/run.log` |
| `network` | 2 tests: `NetworkRuntime` setup errored because the guard-toolchain image is absent; installation checks passed | `mode-network-user1000/run.log` |

## Additional focused evidence

| Check | Result | Evidence |
| --- | --- | --- |
| `python3 -B tools/parallel_tests.py test_assemble` | PASS: 21 tests, including fragments, fences, inline code, and sibling links | `task-1-3/run.log` |
| `python3 -B tools/parallel_tests.py test_products test_release_packaging` | PASS: 81 tests, including monorepo/assembled links, anchors, mutations, and README budgets | `task-1-4/run.log` |
| Task 2.1 rendering and `test_render_docs` | PASS: render check and 16 tests | `task-2-1-render/run.log`, `task-2-1-tests/run.log` |
| Task 2.2 rendering and `test_render_docs test_products` | PASS: render check and 53 tests | `task-2-2-render/run.log`, `task-2-2-tests/run.log` |
| Task 2.3 rendering, wrapper, and alignment | PASS: render check, 20 rendering tests, 7 wrapper tests, and 32 alignment tests. The two combined runs had only the documented virtiofs/xattr failures | `task-2-3-render/run.log`, `task-2-3-render-tests/run.log`, `task-2-3-wrapper/run.log`, `task-2-3-alignment/run.log`, `task-2-3-tests/run.log`, `task-2-3-tests-native/run.log` |
| Task 3.3 `test_products test_render_docs` | PASS: 54 tests | `task-3-3-docs/run.log` |
| `python3 -B tools/parallel_tests.py test_update_check` | PASS: 61 tests, including explicit AMD64 and ARM64 URL tracking | `task-3-2-update-tests/run.log` |
| `python3 -I tools/update-check.py inventory` | PASS: zero gaps and zero differing copies; four Antigravity locations | `task-3-2-inventory/run.log` |
| Rendered README line counts | PASS: amber 135, cobalt 146, core 113, jade 141, opal 146, quartz 158, slate 123; every product is at or below 160 lines | `readme-lines/run.log` |
| `docs/validation/v1.3.md` links and anchors | PASS: 24 local links | `task-4-1/run.log` |
| Shared-memory links and anchors | PASS: 24 local links in 5 documents | `task-4-2-final/run.log` |
| `test_launcher` in docgen | 186 tests: all passed except 2 SELinux label cases (`isolated` and `shared`) reporting a missing container label on the host tmpfs; 1 skip | `launcher-docgen/run.log` |
| `test_launcher` with native TMPDIR | 186 tests: 20 failures and 34 skips, chiefly AF_UNIX and host-storage restrictions; docgen supplied the cleaner comparison | `launcher-native/run.log`, `launcher-docgen/run.log` |
| `test_setup test_setup_wrapper` in docgen | 155 tests: 154 passed; 1 SELinux disposable-workspace labeling expectation failed | `setup-docgen/run.log` |
| `test_macos_launcher` alone | 40 tests: 1 unfinished worker. The fixture omits `network/policy.py`, which `agent_profile.py` imports; other tests passed | `macos-launcher/run.log` |

## Environment limitations and pre-existing issues

- The combined task 2.3 command failed 6 guest-cache cases with workspace `TMPDIR`, then 3 xattr copy errors with native `TMPDIR`. Separate runs passed all 20 rendering tests and all 7 wrapper tests. Both combined logs are retained above.
- Full host discovery is not green in this session. Its failures are dominated by launcher storage and AF_UNIX restrictions. Docgen passed all but 2 of 186 launcher tests; those 2 are SELinux label cases. Native TMPDIR had 20 failures and 34 skips in the same 186 tests.
- `product-tests.py --product all` ran 732 tests. Only `hull-core` was fully green (32/32). The other suites encountered the same AF_UNIX/storage limitations; their focused docgen reruns listed above passed.
- The macOS launcher worker failure is pre-existing on `main`: `tests/test_macos_launcher.py` copies `network/agent_profile.py` but not `network/policy.py`, while `network/agent_profile.py` imports `policy`. `git show main:tests/test_macos_launcher.py` and `git show main:network/agent_profile.py` confirm both sides. This branch did not introduce or modify that fixture.
- Direct DNS resolution inside build containers failed. Python HTTPS CONNECT through the local relay returned 200 for Debian and Alpine indexes, and the runtime/engine/proxy builds then succeeded. The guard toolchain remains unavailable because its pinned `musl-dev` 1.2.6-r7 is absent from the current index and official package URLs, not because of this branch.
- `setup-runtime` additionally failed guard-build DNS propagation and nested-engine budget/container inspection. Default `runtime` failed all 11 `SessionEngineTests` cases with `/usr/bin/newuidmap` exit status 1. `qualification`, `guard`, and `network` could not start their runtime classes because the guard-toolchain image is absent.
- Manual Apple Silicon libkrun and Windows PowerShell 5.1 host checks were not available in this Linux session. They remain follow-up after closure, not failures of this change.

## Final checks and privacy

- `python3 -I -B .github/scripts/privacy.py staged`: PASS, exit 0 (`privacy-staged/run.log`).
- `openspec validate align-hull-user-docs-and-specs --strict`: PASS, exit 0 (`record-openspec/run.log`).
- `git diff --check`: PASS, exit 0 (`record-diff/run.log`).

## Cleanup and commits

- The stray workspace-root `release-smoke.json` was removed only after it compared byte-identical with the tracked canonical file. `hull/release-smoke.json` remains unchanged, and the empty `hull/.scratch/import-hull-wrappers-into-monorepo/tmp/` directory was removed with `rmdir`.
- Scratch directories are removed before the done report.

## Round 1 re-verification (2026-12-31)

The verifier of `3c20a76b` found no critical issue, no test regression against `main` and all 26 requirements implemented. It reported three documentation and memory warnings (W1–W3) and three polish items (S1, S3, S6). The fixes are in commit `fa94c02`.

### Fixes

| Item | Fix |
| --- | --- |
| W1 | `docs/validation/v1.3.md` again names the Windows PowerShell 5.1 `tests/build_ps1_tests.ps1` of the applicable aligned toolchain kit checkouts (not in `hull`), as `openspec/workspace-history/memory/open-items.md` does, instead of narrowing it to `rust-toolchain`. |
| W2 | The "Runner modes" entry of `openspec/workspace-history/memory/session-environment.md` has the actionable `--user 1000:1000` workaround again, adapted to the monorepo: prepare the test tree with `tools/product-tests.py --product <name> --prepare <dir>`, then run a scratch copy of that tree's `tests/run-runtime.sh` with `project_root` set to the tree and the engine user. |
| W3 | `docs/templates/setup.md.tmpl` keeps the Git CRLF renormalization step (`git rm -r -q --cached . && git reset --hard`) for source checkouts beside the reassemble and re-extract guidance, and its coverage row reads "CRLF manifest input refused before a release exists, with the LF re-checkout command". Both match `setup/setup.py:684-686` and `tests/test_setup.py:1219`. `tests/test_render_docs.py` now asserts the command, the `git add --renormalize .` warning, the reassemble and re-extract guidance and the coverage row instead of asserting the command is absent. |
| S1 | The empty `hull/.scratch/import-hull-wrappers-into-monorepo/` and `hull/.scratch/` directories were removed with `rmdir`; no `.scratch/` remains in `hull`. |
| S3 | The `openspec-toolchain` spec entry of `open-items.md` lists lines 37, 38 and 41; line 37 is the requirement heading that names `hull-core`. |
| S6 | `products/hull-opal/agent/setup-notes.md` says setup prints the next authentication action for `provider`, `audited` and `unrestricted` modes, as `setup/setup.py` does. |

### Test selector (working tree before the commit)

```text
6 changed paths since HEAD (working tree), tier default
Unit tests:
  python3 -B tools/parallel_tests.py test_assemble test_products test_render_docs test_update_check
Lint:
  compile with Python 3.9 (Rocky 9 image): tests/test_render_docs.py
Checks:
  git diff --check
  python3 -I tools/render_docs.py --check
  python3 -I tools/assemble.py check
  python3 -I tools/legacy-names.py
  python3 -I tools/product-tests.py --product hull-opal
map sha256 ad168a492b0c59dbeba282222234532eb7fd87e8c9a4d72945666e9cd393bd13
```

Map SHA-256: `ad168a492b0c59dbeba282222234532eb7fd87e8c9a4d72945666e9cd393bd13`, unchanged. The selection holds no runner mode and no manual step, so none ran.

### Method

Independent checks ran in parallel as prepared scripts on a faster model, each with its own scratch directory and log under `.scratch/align-r1/`, with `/usr/local/bin` removed from `PATH` and a private `0700` `HULL_TEST_TMPDIR` for unit runs. Every report was checked against its log. One report showed `&&` as an HTML entity; the log and the rendered files hold the literal characters. At most one container ran at a time. The scratch directory was removed after this record.

### Results

| Check | Result | Evidence |
| --- | --- | --- |
| `python3 -B tools/parallel_tests.py test_render_docs test_products test_assemble test_alignment test_release_packaging` | PASS: 154 tests (20, 34, 21, 32 and 47 per module), 0 failures, 0 skips, including the changed `test_setup_storage_upgrade_and_verification_templates` | `units-a/run.log` |
| `python3 -B tools/parallel_tests.py test_update_check` | PASS: 61 tests | `units-b/run.log` |
| Python 3.9 compile of `tests/test_render_docs.py` (Rocky Linux 9, Python 3.9.25) | PASS: `PY39_COMPILE_OK 1` | `py39/run.log` |
| `git diff --check` | PASS | `static/run.log` |
| `python3 -I tools/render_docs.py --check` | PASS | `static/run.log` |
| `python3 -I tools/assemble.py check` | PASS | `static/run.log` |
| `python3 -I tools/legacy-names.py .` | PASS | `static/run.log` |
| `python3 -I tools/parity.py check block` | PASS: `block: aligned`, `claude: aligned` | `static/run.log` |
| `python3 -I tools/update-check.py inventory` | PASS: zero gaps and zero differing copies | `static/run.log` |
| `openspec validate align-hull-user-docs-and-specs --strict` | PASS | `static/run.log` |
| `python3 -I tools/product-tests.py --product hull-opal` | Host suite: 122 tests, 2 failures, 47 skips. Both failures are `ProviderTests` (`test_account_profile_is_exact_and_carries_no_credentials`, `test_audited_runs_acli_rovodev_behind_mirror_relay`) that stop at `socket.socket(AF_UNIX)` with `PermissionError: [Errno 1]` in this session, the same two cases as in the first record. The focused `ProviderTests` rerun in `localhost/docgen:1.1.0` with a native `0700` tmpfs passed 6/6, including both. A first rerun attempt stopped with exit 125 because its script mounted session-native `/hull-scratch`, which the engine cannot resolve; that was a script defect, not a test result | `opal/run.log`, `opal-docgen/run.log` |
| Rendered README line counts | PASS: amber 135, cobalt 146, core 113, jade 141, opal 146, quartz 158, slate 123; every product is at or below 160 lines | `readmes/run.log` |
| Rendered `docs/setup.md` of all seven products | PASS: each holds the renormalization command once and the "LF re-checkout command" coverage row once; the `hull-opal` guide lists `provider`, `audited` and `unrestricted` in its readiness note | `readmes/run.log` |
| Local links and anchors of `docs/validation/v1.3.md` and the five shared-memory documents | PASS: 24 and 24 local links, 0 bad | `links/run.log` |
| `python3 -I -B .github/scripts/privacy.py staged` | PASS, exit 0 (fix commit and this record) | session output |
| `python3 -I .github/scripts/privacy.py check --ref HEAD` | PASS, exit 0 on the fix commit `fa94c02` | session output |
