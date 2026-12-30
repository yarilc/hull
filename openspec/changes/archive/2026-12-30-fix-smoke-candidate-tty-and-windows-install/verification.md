# Verification: `fix-smoke-candidate-tty-and-windows-install`

Branch: `fix-smoke-candidate-tty-and-windows-install` (base `main` `732bb68902f6cf37ab42358f0378524182370c94`).
Date: 2026-12-30.

## Session environment

- Workspace mount: `<workspace>` (`virtiofs`, macOS Podman host).
- `HULL_TEST_TMPDIR`: private `0700` directories under `.scratch/fix-smoke-candidate-tty-and-windows-install/`.
- `PATH` for `units.sh`: `/usr/local/bin` removed per `session-environment.md`.
- Cached container images: `localhost/powershell:1.1.0` and `docker.io/rockylinux/rockylinux:9-ubi-init@sha256:583f3198533de8d7550f78a2670519af5c4f821441721fff4309da5283a6fc25` (`Python 3.9.25`) present; ShellCheck image/CLI absent.

## Selector output (`python3 -I tools/select-tests.py main HEAD`)

```text
19 changed paths since main to HEAD, tier default
Unit tests:
  python3 -B tools/parallel_tests.py test_alignment test_smoke_candidate test_update_check test_windows_bootstrap test_windows_enter
Lint:
  bash tools/powershell.sh .
  bash tools/shellcheck.sh .
  compile with Python 3.9 (Rocky 9 image): tests/test_smoke_candidate.py
Checks:
  git diff --check
  python3 -I tools/render_docs.py --check
  python3 -I tools/legacy-names.py
  python3 -I tools/assemble.py check
  openspec validate fix-smoke-candidate-tty-and-windows-install --strict
Manual:
  on a Windows host, from the `hull` checkout, in Windows PowerShell 5.1: .\tools\windows-validate.ps1 -Checkout <assembled or extracted product tree>, never on the monorepo root
map sha256 ad168a492b0c59dbeba282222234532eb7fd87e8c9a4d72945666e9cd393bd13
```

## Results per command

### Fixtures and focused checks

| Command / check | Exit | Result |
| --- | --- | --- |
| `(cd tests/fixtures/smoke/archives && sha256sum -c SHA256SUMS)` | 0 | All 4 archives OK (`hull-amber`, `hull-jade`, `.tar.gz` and `.zip`) |
| `package_release.py --verify-archives tests/fixtures/smoke/archives` | 0 | `hull-amber` `ad00a2e0639ed9fb1d43a6d9135b876f1cb0f25ca24867f4b5eaf118525b8f09`, `hull-jade` `07ea12ffa1309b2221ce2cf130fd480be0f6626a63b9942d3a6527acfd01e10d` (10 files each, identical trees/modes) |
| Golden diff audit (`git diff -U0 -- tests/fixtures/smoke/golden/`) | 0 | Only `functional_sha256` lines changed |
| `bash -n tools/smoke-candidate.sh` | 0 | Passed |
| Bash 3.2 syntax grep (`mapfile`, `readarray`, `declare -A`, case ops) | 1 (no matches) | Clean |
| `git grep -n -- '--hull-setup' tools/smoke-candidate.ps1` | 1 (no matches) | Clean |
| `LC_ALL=C grep -nP '[^\x00-\x7F]' tools/smoke-candidate.ps1` | 1 (no matches) | ASCII-only |
| `file tools/smoke-candidate.ps1` + LF check | 0 | `ASCII text`, LF-only (no CR bytes) |
| `python3 -B tools/parallel_tests.py test_smoke_candidate` | 0 | `Ran 10 tests in 7.844s with 4 workers`, `OK` |
| `bash tools/powershell.sh .` (`localhost/powershell:1.1.0`) | 0 | `78 cases, 0 failed` (`shim_tests.ps1`), `6 cases, 0 failed` (`smoke_candidate_tests.ps1`) |

### Mutation checks (tasks 1.2, 2.3, 3.2)

- **Task 1.2** (`test_smoke_candidate` with new stubs and unmodified `tools/smoke-candidate.sh`): exit `1`, `Ran 7 tests in 7.031s with 4 workers`, `FAILED (failures=4)` (`test_all_products_and_golden_record`, `test_one_product_selection_and_golden_record`, `test_stale_selection_runs_only_missing_products`, `test_failed_version_check_is_recorded_and_exits_nonzero`).
- **Task 2.3** (`test_smoke_candidate` with `git show 732bb689:tools/smoke-candidate.sh`): exit `1`, `Ran 10 tests in 7.640s with 4 workers`, `FAILED (failures=7)` (including `--product all` and both macOS cases). Restored new helper afterwards.
- **Task 3.2** (`bash tools/powershell.sh .` with `git show 732bb689:tools/smoke-candidate.ps1`): exit `1`, `6 cases, 5 failed` (all 5 run cases failed with `setup=fail` or failure summary; `checksum mismatch` passed). Restored new helper afterwards.

### Integration checks (parallel Gemini Hydrogen subagents)

- **`units.sh`** (`test_alignment test_smoke_candidate test_update_check test_windows_bootstrap test_windows_enter test_release_packaging test_product_packaging`): exit `0`, `Ran 176 tests in 131.570s with 4 workers`, `OK` (0 failures, 0 errors, 0 skips).
- **`static_and_containers.sh`**: `static_overall_exit=0`
  - `bash -n tools/smoke-candidate.sh`: exit `0`
  - `python3 -I tools/assemble.py check`: exit `0`
  - `python3 -I tools/render_docs.py --check`: exit `0`
  - `python3 -I tools/legacy-names.py .`: exit `0`
  - `python3 -I -B .github/scripts/package_release.py --check-version`: exit `0`
  - `python3 -I -B .github/scripts/package_release.py --check-tag v1.3.0`: exit `0`
  - `git diff --check main`: exit `0`
  - `openspec validate fix-smoke-candidate-tty-and-windows-install --strict`: exit `0`
  - Python 3.9 compile (Rocky 9 `3.9.25`, in-memory `compile()` on `tests/test_smoke_candidate.py`): exit `0`
  - `bash tools/powershell.sh .`: exit `0` (`78 cases, 0 failed`, `6 cases, 0 failed`)

## Unavailable checks

| Check | Reason |
| --- | --- |
| `bash tools/shellcheck.sh .` | Image `docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514` and CLI `shellcheck` are not present locally in this session. |
| Manual Windows PowerShell 5.1 (`tools/windows-validate.ps1`) | Requires a Windows host (listed in follow-up). |

## Functional digest comparison (task 5.2 vs design D7)

All 7 digests from `python3 -I -B .github/scripts/package_release.py --product all --functional-hash` match design D7 verbatim:

| Product | Functional digest | Match |
| --- | --- | --- |
| `hull-amber` | `17ae65241a2d02474985d8f9514eb10b6900dca3f44e02faae30e93b6d4cdd47` | Exact |
| `hull-cobalt` | `e3826f8864208b5294d7eafb9b7ecbd682afb68c033fa6ead14d7f31624cb1b5` | Exact |
| `hull-core` | `bb28fb32fc572027fa70f70460f66b65eb9992c58c1226833a5f9fd82ac3c134` | Exact |
| `hull-jade` | `59e27617105eb507f0ce453463fe7cfcd08efe1a389ef0bb0a0a9b80a5342e5e` | Exact |
| `hull-opal` | `1a2775e72bae0eae98c3a1546cde3fa1d3e0003cb6f34f9da1cde14fe37111c1` | Exact |
| `hull-quartz` | `2f4665f6a78199aecc1f64ce470026442ecf2acfce10fbeaa0394bb10c880492` | Exact |
| `hull-slate` | `9a7d328b67c2e1e60568617d5f6289465c4225d91d82b82e25df043875c72cf4` | Exact |

## Diff audit

`git diff --stat main...HEAD` touches only the 19 allowed files:
- `tools/smoke-candidate.sh`, `tools/smoke-candidate.ps1`
- `tests/test_smoke_candidate.py`, `tests/windows/smoke_candidate_tests.ps1`
- `tests/fixtures/smoke/{archives/*,golden/*}`
- `docs/release-cycles.md`
- `openspec/changes/fix-smoke-candidate-tty-and-windows-install/*`

Excluded paths (`products/`, `launcher/`, `network/`, `setup/`, `entry/`, `VERSION`, `CHANGELOG.md`, `release-smoke.json`) are untouched.

## Follow-up after closure

- Windows PowerShell 5.1 and 7: run `tests/windows/smoke_candidate_tests.ps1`, `tools/smoke-candidate.ps1` for `v1.3.0` candidates, and `tools/windows-validate.ps1`.
- Apple Silicon Mac (`/bin/bash` 3.2, default `TMPDIR`): run `bash tools/smoke-candidate.sh --product all` for `v1.3.0` candidates and confirm interactive setup + `$HOME/.cache` work dir.
- WSL: run `bash tools/smoke-candidate.sh --product all` for `x86_64` candidates.
- ShellCheck: rerun `bash tools/shellcheck.sh .` where the pinned ShellCheck image is available.
- Record operator runs in `release-smoke.json` and `docs/validation/v1.3.md`.
