# Tasks

Work in `hull` on the unit branch. Leave these unchanged:

- `products/`, `launcher/`, `network/`, `setup/` and `entry/`;
- `VERSION`, `CHANGELOG.md` and `release-smoke.json`;
- every other repository.

Put session scratch under
`.scratch/fix-smoke-candidate-tty-and-windows-install/` in the workspace
root. Point `HULL_TEST_TMPDIR` at a new private `0700` directory there.
Commit each group in focused commits, after
`python3 -I -B .github/scripts/privacy.py staged`.

## 1. Stricter stub products and fixtures

- [ ] 1.1 Regenerate `tests/fixtures/smoke/archives/` with the recipe of
  design D4:
  - the `.sh` entry refuses `--hull-setup` without
    `[[ -t 0 && -t 1 ]]`, printing
    `<name>: --hull-setup requires an interactive terminal.` and exiting 1;
  - the managed command refuses `--hull-shell` without `[[ -t 0 ]]`;
  - the `.ps1` entry installs `Programs\<name>\<name>.ps1` only on
    `--hull-install`, and exits 2 on `--hull-setup`;
  - rebuild with `write_archives(..., {}, 1700000123)`;
  - rewrite `SHA256SUMS`;
  - put the new functional digests into `candidates.json` and into the
    three golden records.

  Keep the regeneration script under scratch, not in the repository.
  Verify:
  - `(cd tests/fixtures/smoke/archives && sha256sum -c SHA256SUMS)` passes;
  - `python3 -I -B .github/scripts/package_release.py --verify-archives
    tests/fixtures/smoke/archives` passes and prints the digests of
    `candidates.json`;
  - `git diff` of the golden records changes only `functional_sha256`
    lines;
  - the archives still list the same 10 members with the same modes.
- [ ] 1.2 Before changing the helpers, run
  `python3 -B tools/parallel_tests.py test_smoke_candidate`. Expect the
  setup and session checks to fail with the new stubs, which proves that
  the stubs catch the defect. Record the failing cases for
  `verification.md`, and do not commit a failing state on its own: commit
  group 1 together with group 2.

## 2. Linux and macOS helper

- [ ] 2.1 In `tools/smoke-candidate.sh`, read the selection into
  `selected_names=()` with `while IFS= read -r name; do ... done <<<
  "$selected"`, before the product loop (D1).
  - Keep the empty-selection exit, with its message, before the loop.
  - Iterate with `for name in "${selected_names[@]}"; do ... done`.

  Verify:
  - `bash -n tools/smoke-candidate.sh` passes;
  - `grep -nE 'mapfile|readarray|declare -A|\$\{[A-Za-z_]+(,,|\^\^)\}'
    tools/smoke-candidate.sh` prints nothing;
  - `bash tools/shellcheck.sh .` passes, or is recorded as unavailable
    with its reason.
- [ ] 2.2 Choose the work directory's parent with `uname -s`, once, before
  `mktemp` (D2):
  - on `Darwin`, `$HOME/.cache` (created with mode `0700` when absent),
    unless `TMPDIR` is under `$HOME/` or `/Volumes/`, which is kept
    without its trailing slash;
  - otherwise the unchanged `${TMPDIR:-/tmp}`.

  Verify with `bash -n` and ShellCheck, and with the tests of 2.3.
- [ ] 2.3 Update `tests/test_smoke_candidate.py` (D5):
  - the `uname` stub answers `-s` from `SMOKE_UNAME_S` (default `Linux`)
    and `-m` with `x86_64`;
  - a `--product all` test asserts `setup=pass` and `session=pass` for
    both products;
  - the macOS test with `TMPDIR=/var/folders/zz/hull-smoke-test/T/` and
    `--keep` asserts the `$HOME/.cache/hull-smoke-candidate.` path, the
    `0700` mode and the golden record;
  - a macOS case with `TMPDIR` under the fake `$HOME` keeps that parent;
  - a Linux case with `TMPDIR` outside `$HOME` keeps that parent.

  Verify:
  - `python3 -B tools/parallel_tests.py test_smoke_candidate` passes;
  - the mutation check fails: temporarily replace
    `tools/smoke-candidate.sh` with `git show
    732bb689:tools/smoke-candidate.sh`, rerun the module, and expect the
    `--product all` and macOS tests to fail. Record that result, then
    restore the new helper.

  Commit groups 1 and 2.

## 3. Windows helper

- [ ] 3.1 In `tools/smoke-candidate.ps1`, change the setup call's
  `'--hull-setup'` to `'--hull-install'` (D3). Keep the file ASCII with LF
  line endings. Verify:
  - `git grep -n -- '--hull-setup' tools/smoke-candidate.ps1` prints
    nothing;
  - `LC_ALL=C grep -nP '[^\x00-\x7F]' tools/smoke-candidate.ps1` prints
    nothing;
  - `file tools/smoke-candidate.ps1` reports no CRLF.
- [ ] 3.2 Update `tests/windows/smoke_candidate_tests.ps1` (D5):
  - every run product's `Programs\<name>\<name>.ps1` exists after the run;
  - add the "earlier installation refreshed" case, which pre-creates a
    managed `hull-amber.ps1` printing `hull-amber 1.2.0` and expects
    `version=pass` and the golden bytes.

  Verify that `bash tools/powershell.sh .` passes, with PSScriptAnalyzer,
  `tests/windows/shim_tests.ps1` and `tests/windows/smoke_candidate_tests.ps1`
  in `localhost/powershell:1.1.0`. If the image or engine is missing,
  record the check as unavailable with its reason. Also run the mutation
  check: temporarily replace `tools/smoke-candidate.ps1` with `git show
  732bb689:tools/smoke-candidate.ps1`, and expect the cases to fail with
  `setup=fail`. Record that result, then restore the new helper. Commit the
  group.

## 4. Release guide

- [ ] 4.1 Update `docs/release-cycles.md` step 3 (D6):
  - the Windows helper runs each product's `.\<name>.ps1 --hull-install`,
    which installs or refreshes the managed command, then runs the checks
    through it;
  - on macOS, the Linux and macOS helper's work directory is under
    `$HOME/.cache`, unless `TMPDIR` is under `$HOME/` or `/Volumes/`.

  Verify that `python3 -I tools/render_docs.py --check` and
  `python3 -I tools/legacy-names.py .` pass, and commit the group.

## 5. Integration verification and record

- [ ] 5.1 Run `python3 -I tools/select-tests.py`, and keep its output and
  `map sha256`. Run everything it prints. Independent checks run in
  parallel subagents on a cheaper, faster model, each with a prepared
  script, its own scratch directory and log. Also run:
  - `bash -n tools/smoke-candidate.sh`;
  - `bash tools/powershell.sh .`;
  - `python3 -B tools/parallel_tests.py test_smoke_candidate
    test_release_packaging test_product_packaging`;
  - `python3 -I tools/assemble.py check`;
  - `python3 -I tools/render_docs.py --check`;
  - `python3 -I tools/legacy-names.py .`;
  - `python3 -I -B .github/scripts/package_release.py --check-version`,
    and `--check-tag v1.3.0`;
  - `git diff --check main`;
  - `openspec validate fix-smoke-candidate-tty-and-windows-install
    --strict`, expecting 0 errors and 0 warnings.

  Check each report against its log. Accept only failures caused by the
  session environment that `main` also shows in this session.
- [ ] 5.2 Confirm that `python3 -I -B .github/scripts/package_release.py
  --product all --functional-hash` prints the seven digests of design D7.
  Confirm that `git diff --stat main...HEAD` touches only:
  - `tools/smoke-candidate.sh` and `tools/smoke-candidate.ps1`;
  - `tests/test_smoke_candidate.py` and
    `tests/windows/smoke_candidate_tests.ps1`;
  - `tests/fixtures/smoke/`;
  - `docs/release-cycles.md`;
  - this change directory.
- [ ] 5.3 Write `verification.md` in this change directory. It holds:
  - the `select-tests.py` output and `map sha256`;
  - one result per command;
  - the unavailable checks with their reasons;
  - the mutation check results of 1.2, 2.3 and 3.2;
  - the digest comparison;
  - the follow-up.

  Commit it. Verify that
  `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes, and
  that `git status` is clean.
- [ ] 5.4 Remove the session's scratch subdirectories, and verify that they
  are gone. Stop here: this session does not sync specs, archive, merge,
  tag or push.

## Follow-up after closure

- On Windows PowerShell 5.1 and PowerShell 7, run
  `tests/windows/smoke_candidate_tests.ps1`, and run
  `tools/smoke-candidate.ps1` for the `v1.3.0` candidates. Also run the
  manual `tools/windows-validate.ps1` step that `select-tests.py` prints.
- On the Apple Silicon Mac, with the stock `/bin/bash` 3.2 and the default
  `TMPDIR`, run `bash tools/smoke-candidate.sh --product all` for the
  `v1.3.0` candidates. Confirm the interactive setup of every product, and
  the work directory under `$HOME/.cache`.
- On WSL, run the same helper for the `x86_64` candidates.
- Record the operator runs in `release-smoke.json` and their results in
  `docs/validation/v1.3.md`, as `docs/release-cycles.md` describes.

## Workflow follow-up

- Run `openspec-verify-change` on the unit branch. Revise the plan through
  `openspec-update-change` if needed.
- The archiver, not the runner, syncs and archives the change
  (`openspec archive fix-smoke-candidate-tty-and-windows-install`), then
  confirms:
  - `openspec validate --specs` passes 49 of 49;
  - `openspec validate --specs --strict` shows only the same 12 earlier
    failures.

  No `## Purpose` rewrite is needed.
- The archiver merges the unit branch into `main` with `--no-ff`, then
  runs `python3 -I -B .github/scripts/privacy.py check --ref main`.
- Push only when the user asks.
