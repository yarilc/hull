# Verification: `align-hull-repo-rename`

Branch: `align-hull-repo-rename` (base `main` `4171d54044c74cf20ac6e2eb0380ab2a35fae228`).
Date: 2026-12-30.

## Session environment

- Workspace mount: `<workspace>` (`virtiofs`, macOS Podman host).
- `HULL_TEST_TMPDIR`: private `0700` directories under `.scratch/align-hull-repo-rename/`.
- `PATH` for `unit_a` and `unit_b`: `/usr/local/bin` removed per `session-environment.md`.
- Unix domain sockets (`socket.socket(socket.AF_UNIX)`) are denied with `PermissionError: [Errno 1] Operation not permitted` in this sandbox environment.
- Cached container images checked with `podman image exists`:
  - Present: `localhost/powershell:1.1.0` (`sha256:8776bccbd903...`), `docker.io/rockylinux/rockylinux:9-ubi-init@sha256:583f3198533de8d7550f78a2670519af5c4f821441721fff4309da5283a6fc25` (`Python 3.9.25`).
  - Absent: `docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514`, `docker.io/rhysd/actionlint:1.7.7`, `localhost/hull-core:latest`, `localhost/hull-core-guard-toolchain:development`.
- Shared engine usage: no concurrent suites shared a container engine. Only `lint_static.sh` invoked Podman containers, sequentially (one at a time: Rocky 9 compile check, then `localhost/powershell:1.1.0` via `tools/powershell.sh`). `unit_a`, `unit_b` and `products` did not run containers.

## Selector output (`python3 -I tools/select-tests.py main HEAD`)

```text
38 changed paths since main to HEAD, tier default
Images:
  localhost/hull-core:latest
  localhost/hull-core-guard-toolchain:development
Unit tests:
  python3 -B tools/parallel_tests.py test_alignment test_areas test_image_pins test_kit_packaging test_launcher test_macos_launcher test_network_runtime test_network_tls_fixture test_parity test_powershell_tool test_product_tests test_products test_release_packaging test_render_docs test_runtime test_setup test_setup_runtime test_setup_wrapper test_update_check test_verify_published_release test_wrapper
Lint:
  bash tools/shellcheck.sh .
  bash tools/powershell.sh .
  compile with Python 3.9 (Rocky 9 image): tests/test_parity.py tests/test_products.py tests/test_update_check.py tests/test_verify_published_release.py toolchain-kit/.github/scripts/package_kit.py tools/render_docs.py
Checks:
  git diff --check
  python3 -I tools/parity.py check block
  python3 -I tools/render_docs.py --check
  python3 -I tools/legacy-names.py
  python3 -I tools/assemble.py check
  python3 -I tools/product-tests.py --product hull-core
  python3 -I tools/product-tests.py --product hull-amber
  python3 -I tools/product-tests.py --product hull-cobalt
  python3 -I tools/product-tests.py --product hull-jade
  python3 -I tools/product-tests.py --product hull-opal
  python3 -I tools/product-tests.py --product hull-quartz
  python3 -I tools/product-tests.py --product hull-slate
  podman run --rm -v "$PWD/toolchain-kit:$PWD/toolchain-kit:ro" -w "$PWD/toolchain-kit" docker.io/rhysd/actionlint:1.7.7 -no-color .github/workflows/ci.yml .github/workflows/release.yml
  openspec validate align-hull-repo-rename --strict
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
map sha256 ad168a492b0c59dbeba282222234532eb7fd87e8c9a4d72945666e9cd393bd13
```

## Fix found during verification

- Wrapping the header comment of `tools/shellcheck.sh` broke the `tools/update-inputs.json` regex `^# ShellCheck \((?P<pin>\d+\.\d+\.\d+)\) in a container`, causing `tools/update-check.py inventory` to exit 1 with `hull/tools/shellcheck.sh: stale location for shellcheck (version)`.
- Restored that line verbatim (`# ShellCheck (0.12.0) in a container without network, ...`). Re-running `bash -n tools/shellcheck.sh` and `python3 -I tools/update-check.py inventory` exited `0` with no inventory gaps and no differing copies.
- In `openspec/workspace-history/memory/session-environment.md`, two pre-existing relative links pointed to `../../../docs/validation.md` instead of `../../../docs/validation/archive/hull-core.md`; both were updated so every relative link in `memory/` resolves.

## Results per command

### Focused group checks

| Command / check | Exit | Result |
| --- | --- | --- |
| `grep -c hull-core tools/update-inputs.json` | 1 (no matches) | `0` |
| `grep -c '"repo": "hull"' tools/update-inputs.json` | 0 | `63` |
| `python3 -I tools/update-check.py inventory` vs baseline `sed 's#^  hull-core/#  hull/#'` | 0 | Empty diff (after `tools/shellcheck.sh` comment fix also `inventory_exit=0`, zero gaps, zero differing copies) |
| `python3 -I tools/update-check.py inventory --repo hull` | 0 | Passed |
| `python3 -I tools/update-check.py inventory --repo hull-core` | 2 | `update-check: --repo: unknown name hull-core` |
| Negative check (`CORE = 'hull-core'` on `test_unknown_scope_values_fail_before_reading_checkouts`) | 1 | Failed as expected (`AssertionError: 0 != 2` on `arg='--repo', value='hull-core'`); restored `CORE = 'hull'` |
| `python3 -B tools/parallel_tests.py test_update_check` | 0 | `Ran 60 tests in 19.995s with 4 workers`, `OK` |
| `git grep -n hull-core -- toolchain-kit` | 1 (no matches) | Empty |
| `cmp .github/scripts/privacy.py toolchain-kit/.github/scripts/privacy.py` | 0 | Byte-identical |
| `python3 -B tools/parallel_tests.py test_kit_packaging` | 0 | `Ran 31 tests in 12.462s with 4 workers`, `OK` |
| `git diff -U0 -- docs/release-cycles.md docs/validation/v1.3.md` | 0 | Only the 3 planned lines changed |
| `CHANGELOG.md` hunk audit vs `## [1.2.0]` (line 333) | 0 | Hunks at lines `3`, `12`, `118` — all strictly above `## [1.2.0]` |
| `wc -l openspec/workspace-history/memory/status.md` | 0 | `62` lines (within 50–80) |
| Relative links check across `openspec/workspace-history/memory/*.md` | 0 | `broken_links: []` |

### Static checks and lint (subagent `lint_static` + direct reruns)

| Command | Exit | Result |
| --- | --- | --- |
| `bash -n tools/shellcheck.sh tools/powershell.sh` | 0 | Passed (also rerun on `tools/shellcheck.sh` after fix) |
| `python3 -I tools/update-check.py inventory` | 0 | Passed after `tools/shellcheck.sh` fix (initial run in `lint_static.sh` exited 1 due to wrapped `# ShellCheck (0.12.0)` line; re-verified directly with exit `0`, empty `Inventory gaps` and `Copies that differ`) |
| `python3 -I tools/assemble.py check` | 0 | Passed |
| `python3 -I tools/render_docs.py --check` | 0 | Passed |
| `python3 -I tools/legacy-names.py .` | 0 | Passed |
| `git diff --check main` | 0 | Passed |
| `cmp .github/scripts/privacy.py toolchain-kit/.github/scripts/privacy.py` | 0 | Passed |
| `openspec validate align-hull-repo-rename --strict` | 0 | `Change 'align-hull-repo-rename' is valid` |
| `python3 -I tools/parity.py check block` | 1 (expected) | Transitional state: 11 kits + workspace root `AGENTS.md` differ, `block: 12 copies differ`, `claude: aligned` (verbatim below) |
| Python 3.9 compile (Rocky 9 `3.9.25` via `compile()` in memory on `:ro` bind mount) | 0 | All 6 files compiled: `tests/test_parity.py`, `tests/test_products.py`, `tests/test_update_check.py`, `tests/test_verify_published_release.py`, `tools/render_docs.py`, `toolchain-kit/.github/scripts/package_kit.py` (first attempt using `py_compile.compile` failed with `Errno 30 Read-only file system` writing `__pycache__` to `:ro` mount) |
| `bash tools/powershell.sh .` (using cached `localhost/powershell:1.1.0`) | 0 | PSScriptAnalyzer + `shim_tests.ps1` (`78 cases, 0 failed`) + `smoke_candidate_tests.ps1` (`5 cases, 0 failed`) |
| `python3 -I -B .github/scripts/privacy.py check --ref HEAD` | 0 | Passed (rerun after final commit too) |

### Unit tests (parallel Gemini Hydrogen subagents)

- **`unit_a`** (`test_alignment test_areas test_image_pins test_kit_packaging test_launcher test_macos_launcher test_network_runtime test_network_tls_fixture test_parity test_powershell_tool`):
  - Command exit: `1` (`Ran 399 tests in 206.017s with 4 workers`, `FAILED (failures=20, skipped=62)`).
  - Passing edited/other modules (verbatim `ok` line counts from log): `test_parity` (`8`), `test_areas` (`40`), `test_kit_packaging` (`31`), `test_powershell_tool` (`12`), `test_alignment` (`32`), `test_image_pins` (`14`), `test_macos_launcher` (`41`), `test_network_tls_fixture` (`5`); 0 failures/errors in all of them.
  - All `20` failures are in `test_launcher.py` (not edited by this change):
    - `16` failures with `PermissionError: [Errno 1] Operation not permitted` on `socket.socket(socket.AF_UNIX)`.
    - `2` failures in `test_process_rlimit_step_wraps_the_entry_program` (`layout='isolated'`, `'shared'`): `offline qualification state must belong to the current fixture`.
    - `2` failures in `test_selinux_launch_labels_only_the_directories_it_creates` (`layout='isolated'`, `'shared'`): `toolchain library has no container label on this SELinux host`.
  - Baseline comparison on `main` `4171d540` (detached worktree, same `PATH`/`HULL_TEST_TMPDIR`): sample of 4 tests (`test_audited_agent_mode_uses_restricted_settings_without_provider_credentials`, `test_process_rlimit_step_wraps_the_entry_program`, `test_traffic_log_is_retained_rotated_and_shown_after_shutdown`, `test_selinux_launch_labels_only_the_directories_it_creates`) exited `1` with `FAILED (failures=6)` and the exact same `AF_UNIX`, `offline qualification state` and `SELinux` errors.
  - `62` skips: `test_network_runtime` (requires real rootless engine), `test_launcher` (`AF_UNIX unavailable`, unprivileged namespaces unavailable, no `/mnt/<drive>` root).

- **`unit_b`** (`test_product_tests test_products test_release_packaging test_render_docs test_runtime test_setup test_setup_runtime test_setup_wrapper test_update_check test_verify_published_release test_wrapper`):
  - Command exit: `1` (`Ran 373 tests in 182.874s with 4 workers`, `FAILED (failures=1, errors=3, skipped=41)`).
  - Passing edited modules (`ok` line counts from log): `test_products` (`32`), `test_update_check` (`60`), `test_verify_published_release` (`11`), `test_render_docs` (`12`); 0 failures/errors in all of them.
  - All `4` failures/errors are in `test_setup.py` (not edited by this change):
    - `ERROR test_legacy_dispatcher_fails_closed_until_atomically_upgraded` (`OSError: [Errno 9] Bad file descriptor`).
    - `ERROR test_unrelated_command_and_interrupted_update_leave_previous_release` (`OSError: [Errno 9] Bad file descriptor`).
    - `ERROR test_socket_validation_rejects_rootful_and_cr_responses` (`PermissionError: [Errno 1] Operation not permitted` on `socket.socket(socket.AF_UNIX)`).
    - `FAIL test_selinux_smoke_labels_only_its_disposable_workspace` (`selinux=True`: `Expected 'label_for_containers' to be called once. Called 0 times.`).
  - Baseline comparison on `main` `4171d540` (detached worktree, same `PATH`/`HULL_TEST_TMPDIR`): all 4 tests exited `1` with `FAILED (failures=1, errors=3)` and identical errors.
  - `41` skips: require real rootless engine / real rootless WSL engine.

### Product host suites (subagent `products`)

| Product | Exit | Summary line | Classification |
| --- | --- | --- | --- |
| `hull-core` | 0 | `Ran 32 tests in 24.143s with 4 workers` / `OK` | Passed |
| `hull-amber` | 1 | `Ran 105 tests in 39.632s with 4 workers` / `FAILED (failures=3, skipped=50)` | All 3: `AF_UNIX` `PermissionError` |
| `hull-cobalt` | 1 | `Ran 124 tests in 80.171s with 4 workers` / `FAILED (failures=26, errors=1, skipped=57)` | 26 `AF_UNIX` `PermissionError` + 1 `virtiofs` host share (`test_qualification_probe_receives_no_agent_arguments`) |
| `hull-jade` | 1 | `Ran 112 tests in 52.513s with 4 workers` / `FAILED (failures=13, skipped=52)` | 12 `AF_UNIX` `PermissionError` + 1 `virtiofs` host share (`test_qualification_probe_receives_no_codex_arguments`) |
| `hull-opal` | 1 | `Ran 122 tests in 29.825s with 4 workers` / `FAILED (failures=2, skipped=47)` | All 2: `AF_UNIX` `PermissionError` |
| `hull-quartz` | 1 | `Ran 121 tests in 46.916s with 4 workers` / `FAILED (failures=10, errors=1, skipped=53)` | 10 `AF_UNIX` `PermissionError` + 1 `virtiofs` host share (`test_restricted_shell_and_probe_receive_no_yolo_notice`) |
| `hull-slate` | 1 | `Ran 116 tests in 57.975s with 4 workers` / `FAILED (failures=17, skipped=53)` | 16 `AF_UNIX` `PermissionError` + 1 `virtiofs` host share (`test_restricted_shell_and_probe_get_no_bypass`) |

## Unavailable checks

| Check | Reason |
| --- | --- |
| `bash tools/shellcheck.sh .` | Image `docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514` and CLI `shellcheck` are not present locally in this session. |
| `actionlint-kit` (`docker.io/rhysd/actionlint:1.7.7`) | Image `docker.io/rhysd/actionlint:1.7.7` and CLI `actionlint` are not present locally in this session. |
| `python3 -I tools/product-tests.py --product hull-core --mode {setup,setup-runtime,qualification,wrapper,runtime,network-feasibility,network-policy,mux,guard,network}` (all 10 modes) | Images `localhost/hull-core:latest` and `localhost/hull-core-guard-toolchain:development` are not present locally in this session (per D10). |

## Transitional `parity.py check block` output (expected exit 1)

```text
block: go-toolchain/AGENTS.md differs from hull
block: node-toolchain/AGENTS.md differs from hull
block: python-toolchain/AGENTS.md differs from hull
block: rust-toolchain/AGENTS.md differs from hull
block: jvm-toolchain/AGENTS.md differs from hull
block: openspec-toolchain/AGENTS.md differs from hull
block: powershell-toolchain/AGENTS.md differs from hull
block: al2023-systemd-toolchain/AGENTS.md differs from hull
block: rocky9-systemd-toolchain/AGENTS.md differs from hull
block: docgen-toolchain/AGENTS.md differs from hull
block: bbrelay-toolchain/AGENTS.md differs from hull
block: AGENTS.md differs from hull
block: 12 copies differ
claude: aligned
```

`tools/parity.py sync` was not run in this unit.

## `kit-ref-99` end-to-end check (task 2.2)

Executed in disposable clones under `.scratch/align-hull-repo-rename/e2e/` at commit `7b8a70d1678d0277d9682b61d0c1b62587ca7be5`, with synthetic noreply tagger for `kit-ref-99`:

- `propagate_kit.py --apply e2e/go-toolchain kit-ref-99`:
  - wrote `.github/scripts/package_kit.py`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `tests/test_reference_copy.py`
  - `go-toolchain: adopted kit-ref-99 (7b8a70d1678d)`
- With sibling `e2e/hull` present:
  - `test_github_tree_matches_the_manifest ... ok`
  - `test_sibling_reference_tag ... ok` (not skipped)
  - `Ran 2 tests in 0.098s`, `OK`
- After renaming `e2e/hull` to `e2e/hull-core`:
  - `test_github_tree_matches_the_manifest ... ok`
  - `test_sibling_reference_tag ... skipped 'no sibling hull checkout'`
  - `Ran 2 tests in 0.011s`, `OK (skipped=1)`
- Post-check: `git -C hull tag -l kit-ref-99` empty; `go-toolchain` HEAD unchanged (`bd3be3ed216c3c7bd41ad56ed68af4839c7c51a6`), status clean; `e2e/` removed.

## Baseline integrity and diff audit (task 6.2)

- All 11 kit checkouts, 6 retired wrapper checkouts and `bbrelay`: `HEAD` and `git status --porcelain` match baseline verbatim (`diff` exit `0`).
- Workspace root `AGENTS.md` (`a6ccffcbd7f005120e910c98f894121c47c76b1071260e294d19dc7cd5dacf13`) and `openspec/README.md` (`65eeac6786d7df81bcf4a0d4749fe803bfca0e404e3e6279c8675fced33a06a8`): unchanged.
- Excluded paths under `hull/` (`products/`, `launcher/`, `network/`, `setup/`, `entry/`, `Containerfile.base`, `.github/scripts/privacy.py`, `docs/validation/archive/`, `openspec/changes/archive/`, `openspec/workspace-history/changes/`): untouched.

## Residual `hull-core` references

`git grep -n hull-core` over current-state files (excluding `docs/validation/archive/`, `openspec/changes/archive/`, `openspec/workspace-history/changes/`, `openspec/changes/align-hull-repo-rename/`) returned 311 lines, all product references, historical citations, archive record links, D9 items, or `openspec/specs/` lines pending archiver sync:

- `toolchain-kit/`: `0` matches.
- `tools/update-inputs.json`: `0` matches.
- `AGENTS.md` (5): reference product name (`hull-core`), product list, provider mode, `assemble.py build hull-core`, `product-tests.py --product hull-core`.
- `CHANGELOG.md` (4): product reference in `[Unreleased]` (`in hull-core and every agent wrapper`) and released sections below `## [1.2.0]` (lines 395, 421, 423).
- `docs/propagation.md` (4): pre-`kit-ref-9` note (line 92), auxiliary images of `hull-core` (line 143), build commands (lines 414–415).
- `docs/release-cycles.md` (2): product tree `mirror-validate.ps1 -Checkout D:\path\to\hull-core` (lines 330–331).
- `docs/validation/v1.3.md` (16): archive links to `archive/hull-core.md` and `hull-core` product image/entry description (line 68).
- `openspec/workspace-history/README.md` (2): historical 2026-12-06–2026-12-11 move to `hull-core` and `2026-12-05-rename-to-hull` (lines 16, 20).
- `openspec/workspace-history/memory/status.md` (3): product list (line 11), links to `archive/hull-core.md` (lines 18, 56).
- `openspec/workspace-history/memory/open-items.md` (11): links/mentions of `archive/hull-core.md` (lines 9, 27, 75, 92, 106, 107, 128, 159) and D9 candidate entry naming `yarilc/hull-core` / `products/hull-core/` (lines 143–145).
- `openspec/workspace-history/memory/session-environment.md` (6): links to `archive/hull-core.md` (lines 79, 88), historical entries (`hull-core` `tests/run-runtime.sh`, `localhost/hull-core:latest`, `drop-unguarded-vsock-control` in `hull-core`, `hull-core` guard fixture on `aarch64` at lines 99, 104, 201, 206).
- `README.md`, `docs/launcher-contract.md`, `docs/launcher-test-map.md`, `docs/network-contract.md`, `docs/validation/README.md`, `products/*`, `setup/family-paths.json`, `tools/{assemble.py,select-tests.py,test-areas.json}`, `tests/*`: product definitions, product names/prefixes/paths, historical test citations (`test_legacy_names.py`, `hull-jade/test_image_pins_agent.py`), and renamed-checkout fixtures (`test_update_check.py`, `test_parity.py`).
- `openspec/specs/`: untouched on this branch; the 10 delta specs and the 3 post-sync edits in design D8 are applied by the archiver during sync/archive.

## Follow-up after closure

- Operator: push `hull` `main`, confirm `verify`, then create and push annotated tag `kit-ref-9` on that `main`.
- Unit B: propagate `kit-ref-9` into the eleven kits, run `python3 -I tools/parity.py sync`, commit the block in each kit, update kit sibling lookups / `HULL_REFERENCE_DIR` guidance, and update `../AGENTS.md` and `../openspec/README.md` (`parity.py check block` then returns exit `0`).
- Unavailable checks above (`shellcheck.sh`, `actionlint-kit`, and the 10 `hull-core` runner modes) plus environment-blocked `AF_UNIX`/`SELinux`/`virtiofs` unit and product tests move to the `v1.3.0` host runs in `docs/validation/v1.3.md`.
- Candidate change (D9): update `<owner>/hull-core` URLs in `products/hull-core/agent/policies/default.json` `sources` and `project-egress-acl` spec examples.
- Archiver (not runner): run `openspec archive align-hull-repo-rename`, apply the 3 post-sync edits from design D8 (`product-assembly` `## Purpose`, `shared-runtime-base` `## Purpose`, and `family-alignment` scenario title), verify `openspec validate --specs` (49/49), `openspec validate --specs --strict` (same 12 earlier failures), and `tools/legacy-names.py .`, then merge `--no-ff` into `main` and record the merge in shared memory.
