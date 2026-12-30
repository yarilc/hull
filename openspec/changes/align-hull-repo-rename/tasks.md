# Tasks

Work in `hull` on the unit branch. Change no other repository. That covers
the eleven kit checkouts, the six retired wrapper checkouts, `bbrelay`, and
the workspace root's `AGENTS.md` and `openspec/README.md`. Create no real
tag.

Inside `hull`, leave these paths unchanged:

- `products/`, `launcher/`, `network/`, `setup/` and `entry/`;
- `Containerfile.base` and `.github/scripts/privacy.py`;
- the released sections of `CHANGELOG.md`;
- `docs/validation/archive/`, `openspec/changes/archive/` and
  `openspec/workspace-history/changes/`.

Follow the classification rule of design D1: `hull` for the repository and
its checkout, `hull-core` for the reference product.

Put session scratch under `.scratch/align-hull-repo-rename/` in the
workspace root. Point `HULL_TEST_TMPDIR` at a new private `0700`
directory there.

Each group lands its own tests and documentation. Commit each group in
focused commits, after `python3 -I -B .github/scripts/privacy.py staged`.

## 1. Baseline and update-check inventory

- [ ] 1.1 Record the baseline in `.scratch/align-hull-repo-rename/baseline/`:
  - `git -C <dir> rev-parse HEAD` and `git -C <dir> status --porcelain` for
    each of the eleven kits, the six retired wrapper checkouts and
    `bbrelay`;
  - the SHA-256 of the workspace root's `AGENTS.md` and
    `openspec/README.md`;
  - the output of `python3 -I tools/update-check.py inventory`;
  - the output of `python3 -I tools/parity.py check block`.

  Verify that each file exists and that the inventory run exited 0.
- [ ] 1.2 In `tools/update-inputs.json`, set `repositories.products` to
  `["hull"]`, and replace every `"repo": "hull-core"` with `"repo": "hull"`
  (design D2). Add no alias. In `docs/propagation.md`, change the inventory
  sentence to "`tools/update-inputs.json` in the monorepo ... for the
  monorepo and the eleven kits" (D6). Verify:
  - `grep -c hull-core tools/update-inputs.json` prints `0`, and
    `grep -c '"repo": "hull"' tools/update-inputs.json` prints `63`;
  - `python3 -I tools/update-check.py inventory` exits 0, and its output
    equals the baseline output after
    `sed 's#^  hull-core/#  hull/#'`;
  - `inventory --repo hull` exits 0;
  - `inventory --repo hull-core` exits 2 and prints
    `--repo: unknown name hull-core`.
- [ ] 1.3 Update `tests/test_update_check.py` (D2):
  - set `CORE = 'hull'`;
  - make the renamed-checkout test move the fixture checkout `hull` to
    `hull-core` and expect the same inventory;
  - make `test_repository_lists_match_the_family` expect `['hull']`, and
    the agent CLI owner test expect `('hull', path)` and `{'hull'}`;
  - add `--repo hull-core` to the unknown-scope test, with exit 2 naming
    `hull-core` before any checkout is read;
  - keep the fixture path `docs/validation/archive/hull-core.md`.

  Verify that `python3 -B tools/parallel_tests.py test_update_check` passes.
  Also verify that the new subtest fails when `CORE` is set back to
  `'hull-core'`, then restore `CORE = 'hull'`.

## 2. Kit reference template

- [ ] 2.1 Edit `toolchain-kit/test_reference_copy.py.in` (D3):
  - `SIBLING = ROOT.parent / "hull"`;
  - the docstring names the `hull` monorepo and its
    `tools/propagate_kit.py`;
  - both skip messages say "sibling hull checkout".

  Make the header comments of `toolchain-kit/.github/workflows/ci.yml`,
  `toolchain-kit/.github/workflows/release.yml` and
  `toolchain-kit/.github/scripts/package_kit.py` name the hull monorepo's
  `toolchain-kit/`. In the kit reference section of `docs/propagation.md`,
  state that the copy is compared with the tag in a sibling `hull` checkout,
  and that kits pinned before `kit-ref-9` look for `hull-core`. Verify:
  - `git grep -n hull-core -- toolchain-kit` prints nothing;
  - `cmp .github/scripts/privacy.py toolchain-kit/.github/scripts/privacy.py`
    passes;
  - `python3 -B tools/parallel_tests.py test_kit_packaging` passes;
  - `actionlint-kit` passes, or is recorded as unavailable with its reason.

  Commit the group.
- [ ] 2.2 After that commit, run the end-to-end check of D3 under
  `.scratch/align-hull-repo-rename/e2e/`:
  1. `git clone --no-local` the `hull` branch head into `e2e/hull` and run
     `git -C e2e/hull tag -a kit-ref-99 -m 'scratch check' HEAD`.
  2. `git clone --no-local ../go-toolchain e2e/go-toolchain`.
  3. Run `python3 -I e2e/hull/tools/propagate_kit.py --apply
     e2e/go-toolchain kit-ref-99`.
  4. In `e2e/go-toolchain`, run
     `python3 -B -m unittest discover -s tests -p test_reference_copy.py -v`.
     Both tests pass, and `test_sibling_reference_tag` is not skipped.
  5. Rename `e2e/hull` to `e2e/hull-core` and rerun. The manifest test
     passes, and `test_sibling_reference_tag` is skipped with
     "no sibling hull checkout".

  Verify that `git -C hull tag -l kit-ref-99` prints nothing. Verify that
  `go-toolchain`'s HEAD and status equal the baseline. Remove
  `e2e/` and record the outputs for `verification.md`.

## 3. Family workspace block and its fixtures

- [ ] 3.1 Replace the block body in `AGENTS.md` with the text of D4:
  - keep the markers and the bullets that D4 leaves unchanged;
  - change both `hull-core/docs/propagation.md` references to
    `hull/docs/propagation.md`;
  - make the first sentence of "Project Structure & Module Organization"
    "This repository, `hull`, is the Hull monorepo.".

  In "Family alignment" of `docs/propagation.md`, note that after a block
  edit `check block` reports every copy until `sync` runs. Verify:
  - `git grep -n hull-core -- AGENTS.md` shows only product references:
    the product list, provider mode, `assemble.py build` and
    `product-tests.py --product`;
  - `python3 -I tools/parity.py check block` exits 1, prints exactly one
    `block:` line for each of the eleven kits and one for the workspace
    root's `AGENTS.md`, then `block: 12 copies differ` and
    `claude: aligned`;
  - the kits and the workspace root files still match the baseline. Do
    not run `sync`.
- [ ] 3.2 Update the fixtures (D5):
  - `tests/test_parity.py`: name the fixture checkout `hull`, and make the
    other-name test copy it to `hull-core` and expect `block: aligned`;
  - `tests/test_products.py`: make
    `test_family_table_ignores_former_wrapper_checkouts` copy the checkout
    to `workspace / 'hull'`, and keep the reference product name
    assertion.

  Verify that `python3 -B tools/parallel_tests.py test_parity test_products`
  passes.

## 4. Current docs, tool comments and records

- [ ] 4.1 Make these edits (D6):
  - `docs/release-cycles.md`: `--repo <owner>/hull vX.Y.Z`, and
    `reference="$HOME/hull-releases/hull"`. Keep the product tree examples.
  - `docs/validation/v1.3.md`: "assembled from `hull`" at line 31.

  Verify with `git diff -U0` that each file changed only those lines, and
  that `git grep -n hull-core -- docs/release-cycles.md
  docs/validation/v1.3.md` shows only product references and archive links.
- [ ] 4.2 In `CHANGELOG.md` (D6):
  - make the header name the `hull` monorepo;
  - change "Six agent products in `hull-core`" to "in the monorepo";
  - add one entry, with no product prefix, at the top of `[Unreleased]`
    `### Changed`. It states that the family release is published from
    the GitHub repository `hull`, and that product names, archives,
    commands and paths keep their names.

  Verify that every changed line lies above `## [1.2.0]`, and that the
  `privacy.py staged` check passes.
- [ ] 4.3 Edit these comments (D6):
  - `tools/test-areas.json` line 88: "from the `hull` checkout";
  - `tools/shellcheck.sh` and `tools/powershell.sh`: "lives in the `hull`
    monorepo and is never copied", without the retired wrapper wording;
  - the `tools/render_docs.py` docstring: "from the monorepo's
    templates".

  Verify:
  - `bash -n` on both scripts;
  - `python3 -B tools/parallel_tests.py test_areas test_render_docs
    test_powershell_tool` passes;
  - `python3 -I tools/render_docs.py --check` passes;
  - `bash tools/shellcheck.sh .` and `bash tools/powershell.sh .` pass, or
    are recorded as unavailable with the reason.
- [ ] 4.4 Change the origin URLs in `tests/test_verify_published_release.py`
  to `git@github.com:someone/hull.git` and
  `https://github.com/other/hull.git`. Verify that
  `python3 -B tools/parallel_tests.py test_verify_published_release`
  passes.

## 5. Shared memory and workspace history

- [ ] 5.1 Update `openspec/workspace-history/README.md` (D7):
  - name `hull` where the text means the repository;
  - replace the retired `tools/propagate.py` mention;
  - keep the historical sentence about 2026-12-06 to 2026-12-11.

  Verify that every remaining `hull-core` in the file is historical.
- [ ] 5.2 Update the memory files (D7), with `Updated: 2026-12-30` and
  matching index lines in `memory/README.md`:
  - `status.md`: `hull` is the monorepo, and cutover steps 1 to 3 are done
    on `4171d540`. Next before `v1.3.0` come this change, then the
    operator push of `hull` `main` with annotated `kit-ref-9`, then
    Unit B. The parity exit 1 is expected until Unit B.
  - `open-items.md`: steps 1 to 3 are done, and step 4 is rewritten as the
    Unit A, `kit-ref-9`, Unit B order. The inventory id is done. Step 5
    uses `--repo <owner>/hull`. Add the D9 URL candidate.
  - `working-practices.md`: the family changelog is in `hull`.
  - `session-environment.md`: the `HULL_REFERENCE_DIR` trap and the unit
    suite entries name `hull`. Historical entries keep `hull-core`.
  - `memory/README.md`: commits go to `hull`, and the memory is published
    with `hull`.

  Verify:
  - `wc -l status.md` is between 50 and 80;
  - every relative link in the five files resolves;
  - `privacy.py staged` passes;
  - each remaining `hull-core` in `memory/` is a product or historical
    reference. List those occurrences for `verification.md`.

## 6. Integration verification and record

- [ ] 6.1 Run `python3 -I tools/select-tests.py`, and keep its output and
  `map sha256`. Run everything it prints. Independent checks run in
  parallel subagents on a cheaper, faster model, each with a prepared
  script, its own scratch directory and log. Also run:
  - `python3 -I tools/update-check.py inventory`;
  - `python3 -I tools/assemble.py check`;
  - `python3 -I tools/render_docs.py --check`;
  - `python3 -I tools/legacy-names.py .`;
  - `git diff --check main`;
  - `cmp .github/scripts/privacy.py toolchain-kit/.github/scripts/privacy.py`;
  - `python3 -I tools/parity.py check block`, expecting the transitional
    exit 1 of task 3.1: the eleven kits and the workspace root only, then
    `claude: aligned`;
  - `openspec validate align-hull-repo-rename --strict`, expecting 0
    errors and 0 warnings.

  Check each report against its log. Accept only failures caused by the
  session environment that `main` also shows in this session. Record
  runner modes and image checks as unavailable when the session engine
  lacks their images (D10).
- [ ] 6.2 Audit the diff:
  - `git diff --stat main...HEAD` touches only the files of groups 1 to 5
    and this change directory, and none of the paths excluded above;
  - the `CHANGELOG.md` hunks lie above `## [1.2.0]`;
  - every sibling checkout and both workspace root files equal the
    baseline;
  - `git grep -n hull-core` over the current-state files, excluding the
    history paths above, leaves only product references, the D9 entries
    and historical entries. Record that residual list.
- [ ] 6.3 Write `verification.md` in this change directory. It holds:
  - the `select-tests.py` output and `map sha256`;
  - one result per command;
  - the unavailable checks with their reasons;
  - the checks that shared an engine;
  - the transitional `parity.py` output;
  - the `kit-ref-99` end-to-end result;
  - the residual `hull-core` list;
  - the follow-up.

  Commit it. Verify that
  `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes, and
  that `git status` is clean.
- [ ] 6.4 Remove the session's scratch subdirectories under
  `.scratch/align-hull-repo-rename/`, and verify that they are gone. Stop
  here: this session does not sync specs, archive, merge, tag or push.

## Follow-up after closure

- The operator pushes `hull` `main`, confirms `verify`, then creates and
  pushes the annotated tag `kit-ref-9` on that `main`.
- Unit B:
  - propagates `kit-ref-9` into the eleven kits with
    `tools/propagate_kit.py`;
  - runs `python3 -I tools/parity.py sync` into the kits and the
    workspace root, and commits the block in each kit;
  - updates the kits' own sibling lookups and `HULL_REFERENCE_DIR`
    guidance;
  - updates `../AGENTS.md` and `../openspec/README.md`.

  `python3 -I tools/parity.py check block` then exits 0.
- Runner modes and image checks that task 6.1 recorded as unavailable are
  covered by the `v1.3.0` host runs in `docs/validation/v1.3.md`.
- Candidate change: the `<owner>/hull-core` URLs in
  `products/hull-core/agent/policies/default.json` `sources` and in the
  `project-egress-acl` examples (D9).
- The `v1.3.0` release verifies with `python3 -I
  tools/verify-published-release.py --repo <owner>/hull v1.3.0`.

## Workflow follow-up

- Run `openspec-verify-change` on the unit branch. Revise the plan through
  `openspec-update-change` if needed.
- The archiver, not the runner, runs the OpenSpec sync and archive
  (`openspec archive align-hull-repo-rename`). It then applies the
  post-sync edits of design D8 in `openspec/specs/`:
  - the `## Purpose` of `product-assembly`;
  - the `## Purpose` of `shared-runtime-base`;
  - the `family-alignment` scenario title "AGENTS.md edited in hull-core",
    which becomes "AGENTS.md edited in the monorepo".

  Then it confirms:
  - `openspec validate --specs` passes 49 of 49;
  - `openspec validate --specs --strict` shows only the same 12 earlier
    failures;
  - `python3 -I tools/legacy-names.py .` passes.
- The archiver merges the unit branch into `main` with `--no-ff`, then
  runs `python3 -I -B .github/scripts/privacy.py check --ref main`.
- Record the merge in the shared memory through a `hull` commit.
- Push only when the user asks.
