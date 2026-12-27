# Tasks

Scratch for this change goes under `.scratch/update-verified-pins-2026-12-27/`
in the workspace root (below, `<scratch>`), with `scripts/`, `logs/`,
`sources/`, `downloads/` and one private (`0700`) directory per run. Work
that needs native executable storage uses
`/hull-scratch/update-verified-pins-2026-12-27/` (below, `<native>`). Files
that a container mounts stay under `<scratch>`, because the host Podman
service cannot see `<native>`. The check drafts stay in
`.scratch/update-check-2026-12-27/` (below, `<drafts>`).

The Runner changes only the files these tasks name, in `hull-core`,
`hull-jade`, `hull-cobalt` and `rust-toolchain`, and in `hull-quartz` the
files of its change `hull-quartz/openspec/changes/update-verified-pins-2026-12-27/`.
In the planning artifacts of both changes it only checks boxes in `tasks.md`:
it does not edit `proposal.md`, `design.md` or a delta spec. It does not merge into any `main`, archive, update the shared
memory, delete branches or push. "Workflow follow-up" lists those steps with
the role that takes each one, as design D11 states. The Verifier verifies, the
Archiver archives and merges, and only the operator deletes branches and
pushes. The Coordinator edits no repository. After the five merges, a separate
`--planned` follow-up unit on `hull-core` updates the shared memory through the
Runner, the Verifier and the Archiver. It records the five local merge SHAs
and updates `open-items.md` and the memory `README.md`.

The branch is `update-verified-pins-2026-12-27` in the five repositories
(below, `<branch>`). The branch privacy check is
`python3 -I .github/scripts/privacy.py check --ref refs/heads/<branch>`, run
from the repository root. Every commit ends with the co-author trailer. Every
check runs from a prepared script under `<scratch>/scripts/` with the settings
of design D10: one log, a `PATH` without `/usr/local/bin`, `timeout 590` and
its own private `HULL_TEST_TMPDIR`. Scripts that do not depend on each other
may run in parallel through subagents on a cheaper, faster model, each given
only its own script. The Runner reads every log itself. No more than two
containers run at once.

Revision 1 follows the Runner's `blocked` report at 3.5 (design "Revision 1").
Tasks 1.1 to 1.3, group 2 and tasks 3.1 to 3.4 are done on the existing
branches, and their logs, downloads and extractions under `<scratch>` and
`<native>` stand: do not run them again, and check their boxes with the rest
in 8.4. Revision 1 adds 1.4, reopens 3.5, replaces group 6 with the
`hull-quartz` change, and adds a `docs/launcher-contract.md` commit to 8.1.
Resume with 1.4, then 3.5, then groups 4 to 8.

## 1. Preparation

- [ ] 1.1 Check the starting state, then create the branches:
  - `hull-core` is on `main` at `b3d8904`, and `git status --short` lists
    only `openspec/changes/update-verified-pins-2026-12-27/`;
  - `hull-jade` `ee55b4a`, `hull-cobalt` `b6e1ad9`, `hull-quartz` `0c6710d`
    and `rust-toolchain` `b95b033` are clean on `main`.

  If any `main` differs, stop and report it. Otherwise create `<branch>` from
  `main` in the five repositories, and create `<scratch>` and `<native>` with
  their subdirectories, with mode `0700`.

  Verify that `git branch --show-current` prints `<branch>` in the five
  repositories, and that `<drafts>` holds `products.md`, `kits.md` and
  `github-recheck.md`.
- [ ] 1.2 In `hull-core`, commit the four planning artifacts as "Propose
  update-verified-pins-2026-12-27".

  Verify that `git show --stat --format= HEAD` lists only `.openspec.yaml`,
  `proposal.md`, `design.md` and `tasks.md` of the change, and that
  `git status --short` is empty.
- [ ] 1.3 Record the session in `<scratch>/logs/session.log`: `uname -m`,
  `findmnt -T` of the workspace, `podman version`, `podman images`, and
  `podman image exists` for the pinned ShellCheck image of
  `tools/shellcheck.sh`.

  Verify that the log names the architecture, the engine and which of
  `localhost/docgen:1.1.0`, `localhost/powershell:1.1.0` and the ShellCheck
  image exist. A missing `docgen` or `powershell` image moves the checks that
  use it to "unavailable" (design D10).
- [ ] 1.4 Revision 1: in `hull-core`, commit the revised `proposal.md`,
  `design.md` and `tasks.md` as "Revise update-verified-pins-2026-12-27 plan
  for revision 1". Then run task 1.1 of the `hull-quartz` change, which
  commits its planning artifacts on `<branch>` as "Propose
  update-verified-pins-2026-12-27".

  Verify that `git show --stat --format= HEAD` lists only those three files in
  `hull-core`, and only the five change files in `hull-quartz`. Verify that
  `openspec validate update-verified-pins-2026-12-27 --strict` passes in both
  repositories, and that `git status --short` is empty in the five
  repositories.

## 2. Admission facts and artifacts

These tasks write only under `<scratch>` and `<native>`.

- [ ] 2.1 Re-read the admission facts by hand, as design D2 lists, with one
  script that saves each response under `<scratch>/sources/`.

  Verify in `<scratch>/logs/facts.log` that:
  - the npm times of Codex `0.180.0` and Pi `1.12.0`, the GitHub times of
    Antigravity `1.6.4` and Pi `1.12.0`, the update manifests,
    `channel-rust-stable.toml` and the AL2023 `mirror.list` match design
    Context;
  - no candidate is withdrawn or deprecated.

  Name any source that was refused, with its error. If a fact differs in a
  way that design D2 names, stop and report `blocked`.
- [ ] 2.2 Download the Codex npm tarballs of design D2 into
  `<scratch>/downloads/codex/`, and check each one against the `dist.integrity`
  of its version document.

  Verify in `<scratch>/logs/codex-artifacts.log` that the six tarballs pass,
  and that the `0.180.0` main package's `optionalDependencies` name
  `0.180.0-linux-arm64` and `0.180.0-linux-x64`.
- [ ] 2.3 Download the Antigravity `1.6.4` archives of both architectures and
  the pinned `1.6.1` `arm64` archive into `<scratch>/downloads/agy/`.

  Verify in `<scratch>/logs/agy-artifacts.log` that:
  - the `1.6.4` SHA-512 values equal design Context and both manifests;
  - the `1.6.1` archive matches `AGY_SHA512_ARM64` of `hull-cobalt` `main`;
  - each `1.6.4` archive is byte-identical to its GitHub release asset, or
    the log names the refused request.
- [ ] 2.4 Download the Pi npm tarballs of design D2 for `1.10.0` and `1.12.0`
  into `<scratch>/downloads/pi/`, with each `@earendil-works/*` dependency at
  the version its package declares.

  Verify in `<scratch>/logs/pi-artifacts.log` that every tarball passes its
  `dist.integrity` and that the log lists each package with its version.
- [ ] 2.5 Download the eight Rust `1.101.0` archives and their `.sha256` files
  into `<scratch>/downloads/rust/`.

  Verify in `<scratch>/logs/rust-artifacts.log` that each SHA-256 equals
  design Context, its `.sha256` file and `channel-rust-stable.toml`.
- [ ] 2.6 Fetch `repodata/repomd.xml` of the GUID `1440aede5294…` for
  `x86_64` and `aarch64`.

  Verify in `<scratch>/logs/al2023-repomd.log` the HTTP status and the
  `<revision>` of each, or the refused request with its error. A refusal is
  recorded as unavailable and does not stop the work.

## 3. Stop gate

These tasks write only under `<scratch>` and `<native>`. Containers use the
options of design D3.

- [ ] 3.1 Run the Codex checks of design D3:
  - the static inventory of both versions and both architectures;
  - in `localhost/docgen:1.1.0`, with the `0.180.0` `linux-arm64` binary
    mounted read-only and `CODEX_HOME` on the container's `tmpfs`:
    `codex --version`, `codex --help`, `codex features list` with the eleven
    protected overrides of `hull-jade` `agent/launcher.sh` lines 45 to 50 and
    with one unknown key, and the `use_legacy_landlock` sandbox command;
  - the `OPENAI_API_KEY` literal;
  - the `0.180.0` release notes, read for breaking changes, endpoints and
    configuration keys.

  Verify in `<scratch>/logs/gate-codex.log` the host diff for each
  architecture, each new host with whether a profile needs it, the four
  profile hosts, the eleven accepted overrides, the refused unknown key, and
  `requires bubblewrap` with no `inner` file.
- [ ] 3.2 Run the Antigravity checks of design D3: the static inventory of
  both `arm64` binaries and of the `1.6.4` `amd64` binary, `go version -m` on
  both `1.6.4` binaries, the five literals, `agy --version` in
  `localhost/docgen:1.1.0`, and the notes of `1.6.2` to `1.6.4`.

  Verify in `<scratch>/logs/gate-agy.log` the host diff, the seven
  `google-account` hosts and `generativelanguage.googleapis.com`, the
  built-in MCP server URLs of `1.6.4`, the Go version, each literal's count,
  and `1.6.4` as the printed version.
- [ ] 3.3 Run the Pi checks of design D3. For the comparison, read the
  `pi` profile hosts from `hull-quartz` `agent/policies/default.json`,
  `native.forwarded_env` from `agent/profile.json`, `pi_provider_names` from
  `agent/launcher.sh`, and the provider table of `docs/providers.md`.
  The checks:
  - the host, provider and key variable inventory of both versions;
  - the GitHub sources at both tags, when GitHub serves them;
  - `engines.node`, and the three control literals;
  - the notes of `1.11.0` and `1.12.0`;
  - `pi --version` from the private prefix.

  Verify in `<scratch>/logs/gate-pi.log`:
  - the host diff against the 35 profile hosts;
  - the provider diff against the 38 providers;
  - the key variable diff against the 37 forwarded variables;
  - `engines.node`, each control literal, any trust-flow finding, and the
    printed version (or the refused install, with its error).
- [ ] 3.4 Run the Rust archive checks of design D3: the extraction paths and
  `rust-lld` in the members of all eight archives. For `aarch64`, the recipe
  layout under `<native>/rust/`, then `rustc --version`, `cargo --version`,
  and an offline musl build and run of a new crate with `CARGO_HOME` under
  `<native>`.

  Verify in `<scratch>/logs/gate-rust.log` that every recipe path exists in
  both architectures' archives, that both versions print `1.101.0`, and that
  the binary prints `Hello, world!`.
- [ ] 3.5 Write `<scratch>/logs/gate.md` with one line per trigger of design
  D3 for Codex, Antigravity, Pi and Rust: fired or not, and the log line that
  shows it.

  Revision 1 reopens this task. First run the revision 1 Pi control check of
  design D3 with `<scratch>/scripts/gate-pi-r1.sh`, which writes
  `<scratch>/logs/gate-pi-r1.log`. It reads only `<scratch>/pi-extract/`
  and downloads nothing. Then rewrite `gate.md` under the revised triggers,
  from the logs of 3.1 to 3.4 and `gate-pi-r1.log`. Keep the first evaluation
  in a section "First evaluation (before revision 1)". The Antigravity Go
  line cites the embedded build-info reading of `gate-agy.log`.

  If any trigger fired, stop here, before any pin edit, and report `blocked`
  to the Coordinator. The report names each finding with its log, and the
  delta spec it calls for. Otherwise verify that `gate.md` shows no fired
  trigger under revision 1, and go on.

## 4. `hull-jade`: Codex `0.180.0`

- [ ] 4.1 On `<branch>`, make the edits of design D4. Commit `Containerfile`,
  `agent/policies/default.json`, `docs/network-contract.md`,
  `tests/test_network_runtime.py` and `CHANGELOG.md` as "Pin Codex 0.180.0",
  with the body of design D11.

  Verify that:
  - `git show --stat --format= HEAD` lists only those five files;
  - `git grep -n "0\.179\.0" -- . ':!docs/validation.md' ':!openspec/changes/archive'`
    prints only lines that design D4 keeps or writes: the `tested.cli` text,
    the history clause of `docs/network-contract.md` line 105, and the new and
    the `[1.2.0]` entries of `CHANGELOG.md`;
  - `git diff --check HEAD~1 HEAD` passes.
- [ ] 4.2 Run the `hull-jade` checks of design D10, as scripts:
  - one for the host modules, with `TMPDIR` under `<native>/jade/`;
  - one for `test_wrapper` and `test_setup_wrapper` in
    `localhost/docgen:1.1.0`;
  - one for the checklist output, the in-memory compilation of
    `tests/test_network_runtime.py`, `legacy-names.py`, `git diff --check
    main HEAD` and the packaging dry run into `<scratch>/dist-jade/`.

  Verify in each log that every module and check passes. A failure is
  classified on `main` as design D10 states.
- [ ] 4.3 Add the record of design D11 at the top of `docs/validation.md`,
  with the results of 2.1, 2.2, 3.1, 4.1 and 4.2, and the unavailable checks
  and follow-up of design D10. Commit it alone as "Record the Codex 0.180.0
  update".

  Verify that `git diff --name-only main HEAD` lists only the files of 4.1
  and `docs/validation.md`, that the branch privacy check passes, and that
  `git status --short` is empty.

## 5. `hull-cobalt`: Antigravity `1.6.4`

- [ ] 5.1 On `<branch>`, make the edits of design D5, with the Go version and
  the MCP server URLs of 3.2. Commit `Containerfile`,
  `agent/policies/default.json`, `openspec/specs/agent-authentication/spec.md`,
  `agent/launcher.sh`, `docs/antigravity.md`, `docs/network-contract.md` and
  `CHANGELOG.md` as "Pin Antigravity CLI 1.6.4", with the body of design D11.

  Verify that:
  - `git show --stat --format= HEAD` lists only those seven files;
  - `git diff HEAD~1 HEAD -- openspec/specs` changes only lines 111, 120,
    123, 131 and 134;
  - `openspec validate agent-authentication --type spec --strict` passes;
  - the body of "Measured Google account hosts" is at most 500 characters;
  - `git grep -n "1\.6\.1" -- . ':!docs/validation.md' ':!openspec/changes/archive'`
    prints only lines that design D5 keeps or writes: the `tested.cli` text,
    spec line 120, `docs/network-contract.md` lines 126, 127, 164 and 168,
    and `CHANGELOG.md` entries;
  - `git diff --check HEAD~1 HEAD` passes.
- [ ] 5.2 Run the `hull-cobalt` checks of design D10 in the same three
  scripts as 4.2 (with `TMPDIR` under `<native>/cobalt/` and the dry run into
  `<scratch>/dist-cobalt/`), plus `openspec validate --specs`. Compile
  `agent/launcher.sh` with `bash -n`.

  Verify in each log that every module and check passes, and that
  `openspec validate --specs` reports 24 passed.
- [ ] 5.3 Add the record of design D11 at the top of `docs/validation.md`,
  with the results of 2.1, 2.3, 3.2, 5.1 and 5.2, the five spec lines
  edited in place, and the unavailable checks and follow-up of design D10.
  Commit it alone as "Record the Antigravity CLI 1.6.4 update".

  Verify that `git diff --name-only main HEAD` lists only the files of 5.1
  and `docs/validation.md`, that the branch privacy check passes, and that
  `git status --short` is empty.

## 6. `hull-quartz`: Pi `1.12.0` and the restricted settings

- [ ] 6.1 In `hull-quartz`, apply its change `update-verified-pins-2026-12-27`
  with `openspec-apply-change`, from its task 1.2 to its task 5.1 (1.4 ran its
  task 1.1). Its tasks name its edits, its checks and its record, and use
  `<scratch>` and `<native>/quartz/`.

  Verify that:
  - every box of `hull-quartz/openspec/changes/update-verified-pins-2026-12-27/tasks.md`
    is checked;
  - `git log --format=%s main..HEAD` lists "Propose
    update-verified-pins-2026-12-27", "Pin Pi 1.12.0", "Drop the obsolete
    PI_TELEMETRY setting" and "Record update-verified-pins-2026-12-27";
  - `openspec validate update-verified-pins-2026-12-27 --strict` passes in
    `hull-quartz`;
  - the branch privacy check passes, and `git status --short` is empty.

## 7. `rust-toolchain`: Rust `1.101.0`

- [ ] 7.1 On `<branch>`, make the edits of design D7, taking every checksum
  from `<scratch>/logs/rust-artifacts.log`. Commit both recipes,
  `tests/test_build_sh.py`, `tests/build_ps1_tests.ps1`, `README.md`,
  `openspec/specs/rust-toolchain/spec.md` and `CHANGELOG.md` as "Pin Rust
  1.101.0", with the body of design D11.

  Verify that:
  - `git show --stat --format= HEAD` lists only those seven files;
  - `git grep -n "1\.100\.1" -- . ':!docs/validation.md' ':!openspec/changes/archive'`
    prints only `CHANGELOG.md` lines: the new entry and the `[1.1.0]` and
    `[1.0.0]` sections;
  - `git grep -c "v1\.1\.0" -- README.md` and `cat VERSION` are unchanged
    from `main`;
  - `git diff --check HEAD~1 HEAD` passes.
- [ ] 7.2 Run the `rust-toolchain` checks of design D10, as scripts:
  - the unit tests with an absolute `HULL_REFERENCE_DIR`;
  - `tests/build_ps1_tests.ps1` in `localhost/powershell:1.1.0`
    (`--network=none --pull=never --user 1000:1000`, read-only checkout,
    `/work` `tmpfs`), then `bash ../hull-core/tools/powershell.sh .`;
  - `bash -n build.sh`, and ShellCheck when 1.3 found its image;
  - both `./build.sh --arch <arch> --recipe-dir <scratch>/rust-recipes-<arch>`
    runs with `cmp` against the recipes;
  - the `package_kit.py` checks and dry run into `<scratch>/dist-rust/`;
  - `openspec validate --all --strict`, `legacy-names.py .` and
    `git diff --check main HEAD`.

  Verify in each log that every test passes, with 0 skips in the unit run
  (`SandboxCrossValidationTests` included). Also verify that the dry run
  names `rust-toolchain-v1.1.0` and `sha256sum -c` reports both archives
  `OK`, and that `openspec validate --all --strict` reports no error and no
  warning.
- [ ] 7.3 Add the record of design D11 at the top of `docs/validation.md`,
  with the results of 2.1, 2.5, 3.4, 7.1 and 7.2, the nine spec lines edited
  in place, the `README.md` trade-off of design Risks, and the unavailable
  checks and follow-up of design D10. Commit it alone as "Record the Rust
  1.101.0 update".

  Verify that `git diff --name-only main HEAD` lists only the files of 7.1
  and `docs/validation.md`, that the branch privacy check passes, and that
  `git status --short` is empty.

## 8. `hull-core`: mirror-validate and the family record

- [ ] 8.1 On `<branch>`, make the edits of design D8. Commit
  `tools/mirror-validate.sh` and `tools/mirror-validate.ps1` as "Move the
  mirror-validate AL2023 repository to 1440aede5294", with the body of design
  D11.

  Then make the `docs/launcher-contract.md` edit of design D8 (revision 1),
  and commit it alone as "Drop PI_TELEMETRY from the launcher contract",
  with the body of design D11.

  Verify that:
  - `git show --stat --format= HEAD~1` lists only the two tools, with three
    GUID lines and two revision lines changed;
  - `git show --stat --format= HEAD` lists only `docs/launcher-contract.md`,
    with two lines changed;
  - `git grep -n "ef51fd8bd6ba\|20261120" -- tools` prints nothing;
  - `git grep -n "PI_TELEMETRY" -- docs ':!docs/validation.md'` prints only
    `docs/launcher-contract.md` line 222;
  - `bash -n tools/mirror-validate.sh` passes.
- [ ] 8.2 Run `python3 -I tools/select-tests.py main HEAD` and save its output
  and `map sha256` in `<scratch>/logs/select.log`. Run every item it prints,
  as scripts with the settings of design D10. If it prints items beyond
  design D10, run them too and note why in the record.

  Verify in each log that `test_mirror_validate` and `test_update_check`
  pass, that `bash tools/powershell.sh .` reports no finding, and that
  `render_docs.py --check`, `legacy-names.py`, `git diff --check main HEAD`
  and `parity.py check` pass. Record ShellCheck as design D10 states.
- [ ] 8.3 With the five branches checked out, run from `hull-core`:
  - `python3 -I tools/update-check.py inventory`;
  - `python3 -I tools/parity.py check`;
  - `openspec validate update-verified-pins-2026-12-27 --strict`.

  Verify in `<scratch>/logs/family.log` that the inventory exits 0 with no
  gap and no copy that differs, that parity reports every item aligned, and
  that the change is valid.
- [ ] 8.4 Add the record of design D9 at the top of `docs/validation.md`.
  Take every row from `<drafts>` and every result from the logs of groups 2
  to 8, with the first and the revision 1 evaluations of the stop gate. Name
  the three maintenance records and the `hull-quartz` change record with their
  branch and commits, and the results of 8.1 to 8.3. Check the boxes of groups 1 to 8.4 in
  `tasks.md`. Commit `docs/validation.md` and `tasks.md` as "Record the
  2026-12-27 family update check".

  Verify that:
  - the record holds 42 inputs, each with a decision of design D9 and no
    draft reading;
  - every unavailable check is named, with its reason;
  - `python3 -I tools/render_docs.py --check` and `git diff --check main
    HEAD` still pass;
  - `git status --short` is empty.
- [ ] 8.5 Check the contents of `<scratch>` and `<native>`: every result that
  a record cites must be in that record. Then remove any `git worktree` of
  this change, and both directories. Leave `<drafts>` in place.

  Verify that neither directory exists, and that `git worktree list` shows
  only the main checkout in the five repositories.
- [ ] 8.6 Check the boxes of 8.5 and 8.6 in `tasks.md`, and commit it alone
  as "Check off update-verified-pins-2026-12-27 tasks". Then run the branch
  privacy check in the five repositories.

  Verify that:
  - all five checks pass;
  - `git status --short` is empty in the five repositories;
  - `hull-amber`, `hull-opal`, `hull-slate` and the other ten kits are still
    clean on `main` at their starting commits.

  Then stop and report `done` to the Coordinator.

## Workflow follow-up

These steps follow the Runner's `done` report. Each one belongs to a `bbrelay`
role or to the operator, as design D11 states. None of them is a Runner task.

- **Coordinator.** It edits no repository. It checks each report, then
  assigns the Verifier and, after a `pass`, the Archiver. After the five
  merges it queues the shared memory unit below. Once the family record is
  verified and archived, it removes `<drafts>`, which lies outside every
  repository.
- **Verifier.** It verifies the Runner's commits with `openspec-verify-change`
  against both changes: this one and
  `hull-quartz/openspec/changes/update-verified-pins-2026-12-27/`. It runs the
  checks of design D10, the "Verify" steps of groups 1 to 8, and those of the
  `hull-quartz` tasks.
  It changes nothing in any repository: its scratch stays in its own
  `.scratch/<topic>/` directory, and every working tree stays clean at the
  commits that the Runner's report names. It reports `pass`, or `fail` with
  each problem and whether it lies in the plan or in the implementation.
- **Archiver.** After a `pass`:
  1. In `hull-quartz`, on `<branch>`, it syncs `container-session` with
     `openspec-sync-specs` into `openspec/specs/container-session/spec.md`,
     and checks that `openspec validate container-session --type spec --strict`
     passes. It archives the change with `openspec-archive-change`, and
     commits the result on `<branch>` as "Archive
     update-verified-pins-2026-12-27".
  2. In `hull-core`, on `<branch>`, it archives
     `update-verified-pins-2026-12-27` with `openspec-archive-change`. The
     change declares `skip_specs: true`, so no main spec sync applies. It
     commits the archive on `<branch>` with the same subject.
  3. It merges `<branch>` into the local `main` of `hull-jade`, `hull-cobalt`,
     `hull-quartz`, `rust-toolchain` and `hull-core`, with `git merge --no-ff`
     and "Merge update-verified-pins-2026-12-27".
  4. It checks that
     `python3 -I .github/scripts/privacy.py check --ref refs/heads/main`
     passes in each of the five repositories, and that every working tree is
     clean.

  It deletes no branch: `<branch>` stays in all five repositories.
- **Shared memory follow-up unit.** After the five merges, the Coordinator
  queues a separate `--planned` unit on `hull-core`. The `bbrelay` group
  carries it through the Runner, the Verifier and the Archiver. It updates
  `hull-core/openspec/workspace-history/memory/`:
  - `status.md`: the five local merges with their merge SHAs, awaiting the
    push;
  - `open-items.md`, "Update checks and watches": close the "First real
    family update check" item with a pointer to "Family update check
    (2026-12-27)", and add the pending rechecks and held candidates of design
    D9;
  - `open-items.md`, host runs: the three image rebuilds with setup or
    requalification, and the `hull-cobalt` account session item, which now
    names `agy` `1.6.4`;
  - the `Updated:` lines and the index of the memory `README.md`.
- **Operator.** Deleting the merged branches with `git branch -d`, and pushing
  `main`, remain explicit operator actions. No `bbrelay` role performs them.

## Follow-up after closure

- On each host, rebuild `hull-jade`, `hull-cobalt` and `hull-quartz` with
  `HULL_<P>_MAINTENANCE=1` and `--hull-build`, check the CLI version in the
  image, then rerun `--hull-setup`, or `--hull-qualify` for a manually prepared
  installation, because the runtime image identity changes.
- The runner modes of the three wrappers, through `tools/adoption-run.sh`
  on WSL or the macOS Podman Machine after the next product release. They
  include `test_codex_native_sandbox_fails_closed_under_the_guard` on Codex
  `0.180.0`, the `GODEBUG` cases on `agy` `1.6.4` and the `hull-quartz`
  `--network` mode.
- Operator checks with real accounts, separately authorized: a Codex
  provider session, an `agy` `1.6.4` `google-account` session without
  `GODEBUG` passed by hand, and a Pi provider session. No real-key
  `gemini-api` check is listed.
- At the next `rust-toolchain` release: `tests/smoke-rust.sh` on `x86_64` and
  `aarch64` in a Hull session with `rust-1.101.0.json` registered, ShellCheck
  with the pinned image, and `tests/build_ps1_tests.ps1` on Windows
  PowerShell 5.1.
- `tools/mirror-validate.sh` against an installed wrapper on a host, and
  `tools/mirror-validate.ps1` on Windows, for the live AL2023 repository and
  the nested DNF install with the new GUID.
- After the user pushes, check hosted CI in the five repositories. It runs
  ShellCheck on the changed scripts.
- At the next update check, recheck the pending and unavailable inputs that
  "Family update check (2026-12-27)" lists.
