# Tasks

Work in `hull-core` only, on the branch `preserve-login-shell-path`. Edit no
wrapper repository, no `docs/network-contract.md` and nothing under
`openspec/workspace-history/memory/`, and create no tag (proposal.md, "Out of
scope"). Keep session scratch (scripts, logs, `HULL_TEST_TMPDIR`, worktrees,
scratch recipes) under `.scratch/preserve-login-shell-path/` in the workspace
root. On this host's `virtiofs` workspace, native executable scratch goes
under `/hull-scratch/preserve-login-shell-path/`. Name no AI model in any
file: write "a cheaper, faster model". Write every file in English.

Roles: the runner does every task below and commits on the branch. It never
merges, archives, tags or pushes. The verifier checks the result without
editing any repository. The archiver and the coordinator take the steps under
"Workflow follow-up".

The image build commands below use the build CA secret
`--secret id=build-ca,src=/hull-home/ca/bundle.pem` when that file exists,
and the `build-inputs-hash` label of design D8, computed from the checkout as
`core_build_inputs_hash` computes it:

```sh
for f in Containerfile .containerignore network/relay.py network/mux.py; do
    printf '%s %s\n' "$f" "$(sha256sum -- "$f" | cut -d' ' -f1)"
done | sha256sum | cut -d' ' -f1
```

On `main` `2d5520f` this prints
`f584715399388308749fd4f4a22513f086d3a741b538322b177f66647356d5e5`. The
runtime runs use a scratch copy of `tests/run-runtime.sh` under the scratch
directory that runs its runner with `--user 1000:1000` and `project_root` set
to the checkout (shared memory, `session-environment.md`, "Runner modes"). At
most two containers run at once.

## 1. Starting state and engine

- [x] 1.1 Verify the starting state of design "Context":
  - `hull-core` is on `main` at `2d5520f`, or a descendant that changes none
    of `Containerfile`, `tests/test_image_pins.py`,
    `tests/common_runtime_cases.py`, `CHANGELOG.md` and
    `openspec/specs/runtime-image/spec.md`;
  - `git status --short` lists only `openspec/changes/preserve-login-shell-path/`;
  - `openspec list --json` shows no other active change;
  - `openspec validate preserve-login-shell-path --strict` exits 0 with no
    warning.

  Create the branch `preserve-login-shell-path` from `main`, and commit the
  planning artifacts on it as "Plan preserve-login-shell-path". Create the
  scratch directory, mode `0700`, with a `logs/` subdirectory. Verify that
  `git status --short` is empty.
- [x] 1.2 Check the engine (design D8):
  - `podman image exists localhost/hull-core:latest`;
  - `podman pull docker.io/library/node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202`.

  If the pull fails, report `blocked` before any edit. Ask the operator, as
  `working-practices.md` "Runner modes in change sessions" requires, whether
  to continue in an unrestricted session that builds the images, or to record
  every image-dependent check as unavailable in this session: tasks 2.2, 3.4,
  3.5 and the runner modes of 4.2. Record the answer below this task. Verify
  that the pull's result, and the operator's answer when one was needed, are
  in the scratch log.

  Result: `podman pull` of the pinned base exited 0 in the unrestricted
  session (`logs/task-1.2-engine-unrestricted.log`). The earlier restricted
  session's pull failed, and the operator approved Option A: an unrestricted
  session that builds the images and runs the image-dependent checks.

## 2. Shared runtime case

- [x] 2.1 In `tests/common_runtime_cases.py`, add to
  `test_toolchain_library_sources_environment_and_read_only_mount` the second
  `self.shell(...)` script of design D5. Put it after the assertions on the
  first script's `toolchains-ok`, and before `self.toolchain('remove', 'imgtool')`.
  Assert its success and its `login-shells-ok` marker. Change nothing else.
  Verify that:
  - `python3 -B tools/parallel_tests.py test_runtime test_alignment` passes
    on the host (the runtime cases skip without `HULL_RUNTIME_TESTS=1`, and
    the literal scan finds no agent identifier);
  - `git diff -- tests/common_runtime_cases.py` shows only the new script and
    its two assertions.

  Commit as "Check login shells in the shared toolchain case".
- [x] 2.2 Red run, when 1.2 allows images. With the `Containerfile` still
  unedited, build `localhost/hull-core:latest` from the checkout:
  `podman build --pull=never --format docker`, the CA secret, and the label
  computed now (the value above). Through the scratch runner copy, run
  `-k test_toolchain_library_sources_environment_and_read_only_mount`. Keep
  one log. Verify in the log that:
  - the launcher does not stop on a stale image;
  - the case fails at the login-shell script's assertion, with
    `toolchains-ok` in the first script's output and no `login-shells-ok`.

  Without images, record this run as unavailable, with 1.2's reason.

## 3. Runtime image edit

- [x] 3.1 In `tests/test_image_pins.py`, add the constants,
  `DEBIAN_PROFILE`, `login_path_violations()` and the tests of design D4:
  - `test_shipped_recipe_keeps_login_shell_path`;
  - `test_login_path_recipes_are_rejected`, with the seven mutations of D4,
    each with a named message;
  - a test of `DEBIAN_PROFILE`'s sha256
    (`75656c9c0f960573c7530d29286d273f6cef68d9b17cfeb0d74c712860d56b74`);
  - `test_login_path_edit_behaves_under_sh_and_bash`.

  Take `DEBIAN_PROFILE` from Debian bookworm's `/etc/profile` byte for byte,
  for example with `cat /etc/profile` in a session container, and check its
  sha256. Leave the existing tests unchanged. Before the `Containerfile`
  edit, run `python3 -B tools/parallel_tests.py test_image_pins` and keep the
  log. Verify that the new recipe tests fail, naming the missing edit, and
  that the sha256 test and every existing test pass.
- [x] 3.2 Edit the package step of `Containerfile` as design D3 gives it:
  - insert the edit and the check right after
    `    && echo 'unset historylog' >> /etc/nanorc \`, before
    `    && apt-get clean \`;
  - add one sentence on the edit to the comment above the step.

  Keep the `FROM` digest, the HTTPS bootstrap, the optional `build-ca`
  secret, the `nanorc` line and the cleanup unchanged. Verify that:
  - `python3 -B tools/parallel_tests.py test_image_pins` passes;
  - the `-v` output shows `test_login_path_edit_behaves_under_sh_and_bash`
    as `ok`, not `skipped`;
  - `git diff -- Containerfile` shows only the new lines and the comment
    sentence.
- [x] 3.3 Write a scratch check under
  `.scratch/preserve-login-shell-path/profile-check/`, a new private `0700`
  directory, with its own log. It takes the two `sed` expressions from the
  edited `Containerfile` and applies them to a copy of `/etc/profile`, with
  `/etc/profile.d` pointed at a scratch directory that holds one marker
  script. It then sources the copy under `/bin/sh` and `/bin/bash` and
  prints:
  - the `PATH` for an absolute probe, for `/usr/bin:/bin:.`, for an empty
    entry, for an empty `PATH` and for an unset `PATH`;
  - whether the marker ran.

  It also repeats design Spike 4: it joins the step's lines, runs `sh -n` and
  `bash -n` on them, and runs a copy of the step against copies of the
  profile, sourcing them instead of `-l`. Verify in the log that the results
  match design Spike 3, that the copy of the step exits 0 on Debian's profile,
  and that it exits 1 with its message on the four changed profiles of
  Spike 4.
- [x] 3.4 Image builds, when 1.2 allows images:
  - check the pinned base's own file:
    `podman run --rm --network=none --entrypoint sha256sum <pinned base> /etc/profile`
    must print the sha256 of 3.1. If it differs, stop and tell the
    coordinator: the base's profile differs from the planning spike;
  - build `localhost/hull-core:latest` from the edited checkout as in 2.2,
    with the label computed again. Verify that the build passes the check
    of D3, and that
    `podman run --rm --network=none --entrypoint cat localhost/hull-core:latest /etc/profile`
    shows the `case` guard around Debian's block;
  - negative build: write a scratch copy of the `Containerfile` whose package
    step first changes Debian's `if` anchor to
    `if [ "$(id -u)" = 0 ]; then` with `sed -i`, before the edit. Build it from
    the checkout's context with `--file <scratch copy>` and a throwaway tag.
    Verify that the build fails with the check's message, and that
    `podman image exists <throwaway tag>` fails.

  Keep one log per build. Without images, record the three builds as
  unavailable, with 1.2's reason.
- [x] 3.5 Green run, when 1.2 allows images: run the case of 2.2 again
  through the scratch runner copy against the image of 3.4. Verify in the log
  that it passes with both `toolchains-ok` and `login-shells-ok`. Without
  images, record it as unavailable.
- [x] 3.6 Add the `[Unreleased]` "Fixed" entry of design D7 to
  `CHANGELOG.md`. Verify that `python3 -I tools/legacy-names.py` and
  `git diff --check` exit 0. Commit the `Containerfile`, the
  `tests/test_image_pins.py` change and the changelog entry as "Keep the
  session PATH in login shells".

## 4. Integration checks and record

- [x] 4.1 Run `python3 -I tools/select-tests.py main` and keep its full output
  with its `map sha256`. Run every unit, lint and check entry it prints, plus
  `openspec validate preserve-login-shell-path --strict` and
  `python3 -I .github/scripts/privacy.py check --ref HEAD`.
  - Give each independent group a prepared script under the scratch
    directory, with:
    - its own log and its own `HULL_TEST_TMPDIR` under
      `.scratch/preserve-login-shell-path/<suite>` (short names, for the
      `AF_UNIX` path limit);
    - a `PATH` without `/usr/local/bin`;
    - `timeout 590`.
  - Run them in parallel through subagents on a cheaper, faster model where
    the harness has them, `test_launcher` alone. Check each report against its
    log, and take every figure from the log.
  - Apply the traps of `session-environment.md`:
    - `TMPDIR` under `/hull-scratch/preserve-login-shell-path/<suite>` for
      `test_launcher` and `test_wrapper`, and under
      `.scratch/preserve-login-shell-path/<suite>` for `test_render_docs`;
    - `test_wrapper` `ProviderTests` in `localhost/docgen:1.1.0` when
      `AF_UNIX` is denied;
    - the Python 3.9 compile in `localhost/al2023-systemd:1.1.0`;
    - PowerShell lint in `localhost/powershell:1.1.0`, if selected;
    - at most two containers at once.

  For each failure, run the same test on `main` in a disposable worktree
  under the scratch directory. Fix a failure that `main` does not have, in a
  commit of its own. Record one that `main` has as a baseline failure.
  Verify that every entry passes, is a recorded baseline failure, or is
  recorded as unavailable with its reason.
- [x] 4.2 Run the runner modes that the selector printed (`bash tests/run-runtime.sh`
  and `--wrapper`) through the scratch runner copy, against the image of
  3.4, as far as two containers allow. Reuse the green run of 3.5 for its
  case. Record every mode, or part of a mode, that the session cannot run as
  unavailable, with its reason. Verify that every mode has a result or a
  reason.
- [x] 4.3 Add the section "Change `preserve-login-shell-path` (<date>)" at
  the top of `docs/validation.md`, with the content of design D7:
  - the selector output and its `map sha256`;
  - a results table for 1.2, 2.2, 3.1 to 3.5, 4.1 and 4.2;
  - the pinned base's `/etc/profile` sha256;
  - the baseline comparison and the unavailable checks with their reasons;
  - the note that this is shared work waiting for the next `hull-ref-*` tag;
  - the follow-up after closure below, as pending.

  Commit it as "Record preserve-login-shell-path". Verify that
  `git diff --check main`, `python3 -I tools/legacy-names.py` and
  `python3 -I .github/scripts/privacy.py check --ref HEAD` exit 0,
  that `openspec validate preserve-login-shell-path --strict` exits 0, and
  that `git status --short` is empty.

## Follow-up after closure

- The runner modes and builds that tasks 2.2, 3.4, 3.5 and 4.2 record as
  unavailable, and the full default and `--wrapper` modes, on WSL and on the
  macOS Podman Machine, with the next product release's host runs.
- Each wrapper's adoption of the reference tag that carries this change
  (`hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz`,
  `hull-slate`): apply design D3 and D4 to its own `Containerfile` and
  `tests/test_image_pins.py` in the same adoption, and transcribe the
  `runtime-image` requirement. Its runtime run must pass the shared case.
- After the `hull-jade` adoption, a session check that `bbrelay --version`
  runs through Codex's default `/bin/sh -lc` tool command, and that
  `hull-fetch` resolves the same way in a mirror session.
- Operators rebuild their runtime images through setup or `--hull-build`
  under maintenance.

## Workflow follow-up

- The verifier checks the branch against these artifacts without editing any
  repository.
- The archiver runs `openspec-sync-specs` and `openspec-archive-change` on the
  branch `preserve-login-shell-path`, which adds "Login shells keep the session
  PATH" to `openspec/specs/runtime-image/spec.md`, commits, and merges the
  branch into `main` with `git merge --no-ff`. It deletes no branch.
- The next `hull-ref-*` tag (`hull-ref-24` unless another tag comes first),
  its pre-tag modes, the `docs/network-contract.md` update and the shared
  memory sync are separate units.
- The coordinator removes `.scratch/preserve-login-shell-path/` after closure.
- Push only when the user asks.
