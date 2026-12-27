# Tasks

Work in `hull-core` only, on the branch `align-core-specs-and-docs`. Keep
session scratch (scripts, logs, `HULL_TEST_TMPDIR`, worktrees) under
`.scratch/align-core-specs-and-docs/` in the workspace root. Never edit the
seven-row parity table of `docs/network-contract.md`, the "Family workspace"
block of `AGENTS.md` or the body of its "Change workflow and validation
environments" section (proposal.md, "Out of scope"). Name no AI model in any
file: write "a cheaper, faster model".

Revision 1, after the first verification at `27fa685`, reopens tasks 3.3,
4.2, 6.1 and 7.3. Task 3.3 adds the escaped pipe of the traffic log row and
its regression test (design D6). Task 4.2 replaces a check that the N01 map
row of D6 is bound to fail. The other edits of these tasks are already on the
branch: keep them, and run their checks again.

## 1. Starting state

- [x] 1.1 Verify the starting state of design "Context": `hull-core` is on `main` at `af15a24` or a descendant that changes none of the files this change edits; `git status --short` shows only `openspec/changes/align-core-specs-and-docs/`; `openspec list --json` shows no other active change. Create the branch `align-core-specs-and-docs` from `main`. Verify that each of these exits 0, and keep the output for the record:
  - `openspec validate align-core-specs-and-docs --strict`;
  - `python3 -I tools/parity.py check` (`table`, `block`, `section`, `specs` and `claude` aligned);
  - `python3 -I tools/render_docs.py --check`;
  - `python3 -I tools/legacy-names.py`;
  - `python3 -I tools/update-check.py inventory`.
- [x] 1.2 Write the link checker of design D8 under `.scratch/align-core-specs-and-docs/`. It checks each relative Markdown link `](target)` outside code fences: the file must exist relative to the source, and an anchor must be a heading slug computed as `github_slug()` and `file_slugs()` of `tests/test_render_docs.py` do (a repeated heading gets `-1`, `-2`). Run it on `AGENTS.md`, `CHANGELOG.md`, `README.md`, `docs/setup.md`, `docs/network-contract.md`, `docs/propagation.md`, `docs/launcher-contract.md`, `docs/launcher-test-map.md`, `docs/macos.md`, `docs/windows.md` and `docs/security.md`. Verify that it reports exactly one broken link, `docs/propagation.md:1195` (`../README.md#macos-with-podman-machine`).
- [x] 1.3 The selector will select everything, runner modes included, because the two fixture help files are in `"full"` (design D8). Check whether the session engine has `localhost/hull-core:latest` and `localhost/hull-core-guard-toolchain:development` (`podman image exists <image>`). If either is missing, report `blocked` and ask the operator, as `working-practices.md` "Runner modes in change sessions" requires, whether to continue in an unrestricted session that builds the images, or to record the runner modes as unavailable in this session. Record the answer for task 7.2.
  - Operator decision (2026-12-27): both images are absent; record all image-dependent runner modes as unavailable in this session and defer them to the next product release's WSL and macOS Podman Machine host runs.

## 2. Specs (`network-egress`, `family-alignment`, `toolchain-releases`, `wrapper-help`, `shared-launcher`, `persistent-state`, `reference-propagation`, `adoption-runner`, `mirror-validation`)

- [x] 2.1 Edit the two Purposes directly in the main specs (design D2): replace the Purpose of `openspec/specs/family-alignment/spec.md` with the text in D2, and change "the five sibling agent wrappers" to "the six sibling agent wrappers" in the Purpose of `openspec/specs/mirror-validation/spec.md`. Change nothing else in `openspec/specs/`: the deltas reach it at archive. Verify that `openspec validate family-alignment --strict --type spec`, `openspec validate mirror-validation --strict --type spec` and `openspec validate align-core-specs-and-docs --strict` exit 0 with no warning, and that `git diff --stat openspec/specs` lists only those two files.
- [x] 2.2 Write a scratch list under `.scratch/align-core-specs-and-docs/` that maps each requirement and scenario added or changed by the eight delta specs to the code, test or record that shows it, using design D1 to D4: for example `Proxy.__init__` in `network/proxy.py` and `run()` in `network/relay.py` for "Streams carried by the multiplexed transport", `check()` in `tools/parity.py` for "CLAUDE.md follows the block", `go-toolchain/tests/test_reference_copy.py` for "Privacy checker drifts from the reference", `help/toolchain.txt` and `help/netlog.txt` for "Management command help", and `test_claude_adoption_of_sandbox_ref_36` for "Launcher, engine, setup and qualification changed together". Verify that every entry has a line, and run `python3 -I tools/propagate.py ../hull-amber hull-ref-22 hull-ref-23 --checklist` to confirm that it prints tab-separated lines and leaves `hull-amber` unchanged (`git -C ../hull-amber status --short` empty).

## 3. Templates, renderer and rendered files

- [x] 3.1 In `docs/templates/help/toolchain.txt.tmpl`, list the Schema 3 state roots as `.config/`, `.local/share/` or `.local/state/` only (design D6), and run `python3 -I tools/render_docs.py`. Regenerate `tests/fixtures/agent/help/toolchain.txt` and `tests/fixtures/shell-agent/help/toolchain.txt` with a scratch script that calls `render_help()` exactly as `test_fixture_help_files_match_the_renderer` does (design "Open Questions": `--help-only` cannot read the fixture layout). Verify:
  - `python3 -I tools/render_docs.py --check` exits 0;
  - `grep -n '\.cache/' help/toolchain.txt tests/fixtures/agent/help/toolchain.txt tests/fixtures/shell-agent/help/toolchain.txt` prints nothing;
  - `git diff --stat` lists, besides the template, only `help/toolchain.txt` and the two fixture copies for this task;
  - `python3 -B tools/parallel_tests.py test_render_docs` passes.
- [x] 3.2 In `docs/templates/README.md.tmpl`, write "the 11 standalone toolchain kits". In `docs/templates/macos.md.tmpl` and `docs/templates/windows.md.tmpl`, describe `shared/acl/` (`shared\acl\`) as the project egress ACLs shared across wrappers: read-only web access rules and, in `tunnel/` (`tunnel\`), tunnel grants (design D6). Run `python3 -I tools/render_docs.py`. Verify that `render_docs.py --check` exits 0, that the rendered `README.md`, `docs/macos.md` and `docs/windows.md` carry the new text, and that `python3 -B tools/parallel_tests.py test_render_docs` passes, `test_rendered_relative_links_and_anchors_resolve` and `test_render_preview_against_sibling_wrappers` included.
- [x] 3.3 In `tools/render_docs.py` (design D6): make the docstring usage line list exactly the options of `main()`; describe `--hull-acl` in `_everyday_usage_table()` as read-only web access and tunnel grants (`add --tunnel <host>`), and show `--hull-netlog [--follow \| --denied] [--session <n>] [--json]`, with the pipe escaped so that the row keeps two cells (`\\|` in the f-string); reword the approval bypass bullet of `_state_and_approval_details()` so that it holds for an application with or without approval prompts. Leave `agent/profile.json` and the profile schema unchanged. In `tests/test_render_docs.py`, add a helper that returns the Markdown table rows (lines that start with `|`, outside code fences) with a code span, of any backtick run length, that holds a `|` not preceded by `\`. A new test asserts that the helper finds nothing in any Markdown output of `render_all()` for this checkout (`load_target_inputs(ROOT)` with `is_reference=True`, as `main()` renders it) and for both fixture profiles, and `test_render_preview_against_sibling_wrappers` asserts the same for each sibling. Write the test before the escape. Run `python3 -I tools/render_docs.py`. Verify:
  - the new test fails on the unescaped traffic log row and names it, and passes once the row is escaped;
  - `grep -nF -- '--follow \| --denied' README.md` prints the traffic log row, and `grep -nF -- '--follow | --denied' README.md` prints nothing;
  - the docstring usage line names exactly the options that `python3 -I tools/render_docs.py --help` lists besides `-h`: `--target`, `--templates`, `--tag`, `--help-only` and `--check`;
  - `render_docs.py --check` exits 0, and the README table shows both new rows, each with two cells;
  - `git diff --stat docs/security.md` is empty, since the reference declares no bypass variable;
  - a scratch script that renders `docs/security.md` for `../hull-quartz` and `../hull-amber` with `render_all()` shows the new bullet with `HULL_QUARTZ_YOLO` and `HULL_AMBER_YOLO`;
  - `python3 -B tools/parallel_tests.py test_render_docs test_propagate` passes.
- [x] 3.4 Add `[Unreleased]` "Fixed" entries to `CHANGELOG.md` for the user-facing fixes of 3.1 to 3.3: the toolchain help state roots, the README kit count, the ACL store description in the macOS and Windows guides, and the README table rows. Verify that `python3 -I tools/legacy-names.py` and `git diff --check` exit 0.

## 4. Hand-written docs and scripts

- [x] 4.1 Edit `docs/setup.md` as design D6 lists: the 1024-task rlimit example, the mirror library locations, and the stale Windows and Apple Silicon statements about guest storage and a machine that must already run. Compare each edited sentence with the source D6 names. Verify that `grep -n '512 tasks' docs/setup.md` prints nothing, and that the link checker of 1.2 reports nothing for `docs/setup.md`.
- [x] 4.2 Edit `docs/network-contract.md` outside the parity table (design D6): six agent wrappers, `--network=none` in offline, mirror and provider mode, no `install.runtime_build`, and N01 adopted by the six wrappers in the map row and in the closing paragraph. Verify:
  - `python3 -I tools/parity.py check table` exits 0 and prints `table: aligned`;
  - the parity table is unchanged against `main`: `diff <(git show main:docs/network-contract.md | sed -n '/^| Wrapper | Contract adoption |/,/^$/p') <(sed -n '/^| Wrapper | Contract adoption |/,/^$/p' docs/network-contract.md)` prints nothing and exits 0, and the range holds 10 lines (header, separator, the seven rows and the closing blank line);
  - the N01 row of the "N01–N14 implementation and acceptance map" is the only table row the branch changes in the file: `git diff main -- docs/network-contract.md | grep -cE '^[-+]\| N01 \|'` prints `2`, and `git diff main -- docs/network-contract.md | grep -E '^[-+]\|' | grep -vc '^[-+]| N01 |'` prints `0`;
  - `grep -n 'runtime_build\|rollout pending\|rollout remains pending\|five agent wrappers' docs/network-contract.md` prints nothing.
- [x] 4.3 Edit `docs/propagation.md` as design D5 and D6 list: the Apple Silicon checklist link, the `check specs` note, the past tense of the `hull-ref-23` inventory paragraph, `<name>.ps1`, the `hull-opal` paths, the `render_docs.py --check --target <wrapper> --tag <tag>` sentence, and the change names that replace `hull-ref-36`, `hull-ref-37`, `hull-ref-48`, `hull-ref-53` and `hull-ref-54`. Verify that the link checker reports nothing for `docs/propagation.md`, that `grep -nE 'hull-ref-(2[4-9]|[3-9][0-9])|container\.ps1|stays red' docs/propagation.md` prints nothing, and that `python3 -I tools/legacy-names.py` exits 0.
- [x] 4.4 Edit `docs/launcher-contract.md` and `docs/launcher-test-map.md` as design D5 and D6 list: the `cache` help topic and `--hull-cache`, the Windows `native.forwarded_env` forwarding and the never-forwarded `PODMAN_*`, `shared/acl/` and `shared/.agents/` in the host storage list and its exclusions, the `storage-classes` note at U7 and the temporary-storage rows, `<name>.sh`, and the historical tag mentions. Verify that `grep -nE 'hull-ref-|container\.sh' docs/launcher-contract.md docs/launcher-test-map.md` prints nothing, and that the link checker reports nothing for either file.
- [x] 4.5 Edit `AGENTS.md` outside the "Family workspace" block and outside "Change workflow and validation environments" (design D6): Rovo Dev in both wrapper lists, the nano history reason, the network contract line, the reserved state paths and the state roots without `.cache/`. Verify that `python3 -I tools/parity.py check block section` reports `block`, `section` and `claude` aligned, and that ``grep -nF 'or `.cache/`' AGENTS.md`` prints nothing.
- [x] 4.6 In the headers of `tools/mirror-validate.sh` and `tools/mirror-validate.ps1`, name the dependency mirror by `add-read-only-dependency-mirror` instead of `hull-ref-37`, and write "the six sibling agent wrappers" (design D5). Verify that `bash -n tools/mirror-validate.sh` exits 0, that `LC_ALL=C grep -nP '[^\x00-\x7F]' tools/mirror-validate.ps1` prints nothing, and that `python3 -B tools/parallel_tests.py test_mirror_validate` passes.
- [x] 4.7 Add an `[Unreleased]` "Fixed" entry to `CHANGELOG.md` for the setup guide corrections of 4.1. Then verify with one command that only synthetic tags remain outside history and the main specs: `git grep -nE 'hull-ref-(2[4-9]|[3-9][0-9])' -- . ':!openspec/changes' ':!openspec/workspace-history' ':!docs/validation.md' ':!openspec/specs'` prints only `tests/test_parity.py` (`hull-ref-404`, a tag that must not exist) and `tests/test_render_docs.py` (`hull-ref-50`, a footer value). The main specs keep their old scenario tags until the archive syncs the deltas.

## 5. Tests

- [x] 5.1 In `tests/test_areas.py`, make `test_reference_range_and_json` use `hull-ref-19` and `hull-ref-20` in the tag lookup, the skip message and both selector runs, and make its comment say that the range changes `network/guard-build.Containerfile` and `tests/test_network_runtime.py`, which `test_guard` imports (design D6). Keep every assertion. Verify that `python3 -m unittest tests.test_areas -k test_reference_range_and_json -v` reports `ok`, not `skipped`, and that `python3 -B tools/parallel_tests.py test_areas` passes.
- [x] 5.2 In `tests/test_propagate.py`, update the two comments that cite "Checklist commands for each changed component" to "Checklist commands by changed component", and reword the comment of `test_claude_adoption_of_sandbox_ref_36` so that it names Claude's adoption of `support-nested-systemd-containers` instead of `hull-ref-35..hull-ref-36` (design D3). Keep the test's name and code. Verify that its changed files match the scenario "Launcher, engine, setup and qualification changed together" of the `reference-propagation` delta, and that `python3 -B tools/parallel_tests.py test_propagate` passes.

## 6. Commits

- [x] 6.1 Commit on `align-core-specs-and-docs`: the planning artifacts, then the edits of groups 2 to 5 in focused commits. For revision 1, commit the revised planning artifacts, then the edits of 3.3 (`tools/render_docs.py`, `tests/test_render_docs.py` and the rendered `README.md`) in their own commit. Do not merge: the archiver merges. Verify that `git status --short` is empty and that `git diff --name-only main` lists only the files in proposal.md, "Impact", and the change directory.

## 7. Integration checks and record

- [x] 7.1 Run `python3 -I tools/select-tests.py main` and keep its full output with its `map sha256`. Verify that it names the two fixture help files under "Selects everything" (design D8). Run every unit, lint and check entry it prints, plus the checks below. Give each independent group a prepared script with its own scratch directory, `HULL_TEST_TMPDIR`, `timeout 590` and log under `.scratch/align-core-specs-and-docs/`, on a cheaper, faster model where subagents are available; run `test_launcher` alone and at most two containers at once; check every report against its log. The checks:
  - `python3 -B tools/parallel_tests.py`, the whole discovery, split into groups that fit the 10-minute limit (it includes `test_render_docs`, `test_areas`, `test_alignment`, `test_parity`, `test_propagate`, `test_mirror_validate` and `test_launcher`);
  - `bash tools/shellcheck.sh .`, `bash tools/powershell.sh .` and the Python 3.9 compile of the listed files in the Rocky 9 image;
  - `git diff --check main`, `python3 -I tools/render_docs.py --check`, `python3 -I tools/legacy-names.py`, `python3 -I tools/parity.py check block section`, `python3 -I -B .github/scripts/package_release.py --report-smoke` and the kit `actionlint` entry;
  - each `openspec validate` entry, and `openspec validate align-core-specs-and-docs --strict`, with exit 0 and no warning;
  - `python3 -I tools/parity.py check`, with `table`, `block`, `section`, `specs` and `claude` aligned;
  - `python3 -I tools/update-check.py inventory`, exit 0 with no gap and no differing copy;
  - the link checker of 1.2, with zero broken links;
  - `python3 -I .github/scripts/privacy.py check --ref align-core-specs-and-docs`.

  For each failure, run the same test on `main` in a disposable worktree under `.scratch/align-core-specs-and-docs/`. Fix a failure that `main` does not have; record one that `main` has as a baseline failure.
- [x] 7.2 Run the runner modes the selector printed, as the operator decided in 1.3, in full and at most two containers at once; record each mode that the session cannot run as unavailable, with its reason. Verify that every mode has a result or a reason.
- [x] 7.3 Add the section "Change `align-core-specs-and-docs` (<date>)" at the top of `docs/validation.md`. It holds the selector output with its `map sha256`, a results table for 7.1 and 7.2, the baseline comparison, the unavailable checks with their reasons, the note that this is shared work waiting for the session's `hull-ref-*` tag (design D7), and the follow-up after closure below as pending. Commit it on the branch. Verify that `git diff --check main`, `python3 -I tools/legacy-names.py` and `python3 -I .github/scripts/privacy.py check --ref align-core-specs-and-docs` exit 0, and that `git status --short` is empty.
  - For revision 1, after 6.1: run `python3 -I tools/select-tests.py 27fa685` and every unit, lint and check entry it prints (at the time of revision 1 these are `test_propagate` and `test_render_docs`, the Python 3.9 compile of `tests/test_render_docs.py` and `tools/render_docs.py`, `git diff --check`, `render_docs.py --check`, `legacy-names.py` and `openspec validate align-core-specs-and-docs --strict`), plus the checks of 4.2. Keep its output with its `map sha256`. Then run `python3 -I tools/select-tests.py main` again and replace the selector output of the section with it.
  - Update the section in place: its opening sentence names `tests/test_render_docs.py` among the code edits, and a "Revision 1" part holds the two findings, the revision's selector output and the results of its checks. Commit it, and verify again as above.

## Follow-up after closure

- The runner modes that task 7.2 records as unavailable, on WSL and on the macOS Podman Machine, with the next product release's host runs.
- `tools/windows-validate.ps1` on Windows PowerShell 5.1, for the edited `tools/mirror-validate.ps1`.
- The Apple Silicon checklist of `docs/macos.md`, which the selector's manual entry names.

## Workflow follow-up

- Archive the change after verification. This syncs `network-egress`, `family-alignment`, `toolchain-releases`, `wrapper-help`, `shared-launcher`, `persistent-state`, `reference-propagation` and `adoption-runner` into `openspec/specs/`, and then merges the branch into `main` with `--no-ff`.
- The session's next `hull-ref-*` tag covers this shared work (design D7). Its creator runs the pre-tag modes of `python3 -I tools/select-tests.py --tag hull-ref-23` and adds the tag to the record of 7.3.
- The wrapper sync after the tag: each wrapper renders the new help and guides and transcribes the product deltas, and `python3 -I tools/parity.py sync` carries the texts that this change left alone.
- Push only when the user asks.
