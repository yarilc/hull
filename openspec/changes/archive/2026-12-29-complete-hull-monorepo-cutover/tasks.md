# Tasks

Work in `hull-core` on branch `complete-hull-monorepo-cutover`. Read the six
wrappers and the eleven kits only, and change none of them. Put session
scratch under `.scratch/complete-hull-monorepo-cutover/` in the workspace
root, and point `HULL_TEST_TMPDIR` at a new private `0700` directory there.
Each group maps its new and changed files in `tools/test-areas.json`, so that
`tests/test_areas.py` passes at the end of the group. Commit each group in
focused commits after `python3 -I -B .github/scripts/privacy.py staged`.

## 1. Reference identity and test harness

- [x] 1.1 Add `REFERENCE_PRODUCT = 'hull-core'` to `tools/assemble.py`
  (design D2). Replace every read of the root `agent/profile.json` name in
  `tools/product-tests.py`, `tools/render_docs.py`, `tools/select-tests.py`
  and the assembler loader of `.github/scripts/package_release.py`.
  `read_profile_name()` stays for product trees. Verify that
  `git grep -n "agent/profile.json" -- tools .github` shows no remaining read
  of the checkout root, and that `test_assemble`, `test_products` and
  `test_product_packaging` pass.
- [x] 1.2 Split `tests/sandbox_profile.py` into `REPOSITORY` and `REAL_ROOT`
  (design D5). When the checkout holds no `agent/profile.json`, build the
  reference into a private temporary tree once per process, copy the
  checkout's `tests/` into it without `products/` and caches, and remove it
  at exit. Take fixtures from `REPOSITORY`. Add tests to
  `tests/test_products.py`:
  - a fixture checkout without a root profile resolves `REAL_PROFILE.name` to
    the reference;
  - the private tree is gone after the process ends.

  Verify that the full `python3 -B tools/parallel_tests.py` run gives the
  same results as on `main`.
- [x] 1.3 Extend `tools/product-tests.py` (design D5):
  - `--product hull-core` is accepted, and `--product all` includes it;
  - `--build` builds the product image from its test tree under maintenance;
  - `--prepare DIR` writes the test tree into an empty directory and runs
    nothing.

  Update its tests. Verify that `python3 -I tools/product-tests.py --product
  hull-core` passes, and that `--prepare` into an empty scratch directory
  writes a tree whose `hull-core.sh --hull-version` prints the version.
- [x] 1.4 Make `tests/run-runtime.sh` exit nonzero at a checkout root without
  `agent/profile.json`, naming `python3 -I tools/product-tests.py --product
  hull-core --mode <mode>`. Move the `SessionEngineTests` and
  `CommonRuntimeTests` class checks for files under `tests/products/` from
  `tests/test_alignment.py` to `tests/test_products.py`. Verify both with
  unit tests, and run `bash -n tests/run-runtime.sh`.

## 2. Root product copy removal

- [x] 2.1 Move `hull-core.sh` to `entry/hull.sh` and `hull-core.ps1` to
  `entry/hull.ps1` with `git mv` (design D3), and make their comments
  product-neutral. Make the assembler materialize them as `<name>.sh` and
  `<name>.ps1`. Make `tests/test_launcher.py` and
  `tests/windows/shim_tests.ps1` copy them from `entry/`. Verify:
  - every assembled product's entries are byte-identical to the two files;
  - `test_launcher` and `test_assemble` pass;
  - `bash tools/shellcheck.sh .` and `bash tools/powershell.sh .` pass.
- [x] 2.2 Remove the root copy with `git rm`: `Containerfile`,
  `.containerignore`, `agent/`, `help/` and
  `docs/{linux,macos,windows,mirrors,toolchains,security,setup}.md`. Remove
  `sync-root`, `_root_differences` and their tests. Make
  `tools/assemble.py check` refuse a root product path (design D4). Rewrite
  the root-consistency tests of `tests/test_assemble.py` as tests of that
  refusal and of the unknown `sync-root` command. Verify that
  `python3 -I tools/assemble.py check` passes, and that `test_assemble`
  passes.
- [x] 2.3 Change `tools/render_docs.py` (design D4):
  - one product footer and notice;
  - no adopted-tag line or Propagation guide link;
  - `--check` renders every product's documents in memory;
  - a target without `agent/profile.json` is refused;
  - `--target` and `--help-only` stay for trees and fixtures.

  Re-render the tracked fixture help outputs under `tests/fixtures/*/help/`.
  Rewrite `tests/test_render_docs.py` for these rules. Verify that
  `python3 -I tools/render_docs.py --check` passes and writes nothing, and
  that `test_render_docs` passes.
- [x] 2.4 Fix the fixtures that copied the root entry or profile in:
  - `tests/test_products.py`;
  - `tests/test_product_packaging.py` and `tests/test_release_packaging.py`;
  - `tests/test_alignment.py`.

  Spike 4 lists the failures. Verify that the full
  `python3 -B tools/parallel_tests.py` run has no failure beyond the session
  failures that the `main` run shows.
- [x] 2.5 Write the root `README.md` landing page (design D6), with a test in
  `tests/test_products.py` that it lists every product, display name,
  harness and archive name, and links every kit of `tools/parity.py`
  `KITS`. Verify the test, and that a deleted product row makes it fail
  naming the product.

## 3. Packaging and smoke record schema 2

- [x] 3.1 Change the packager's monorepo rules in
  `.github/scripts/package_release.py` (design D8):
  - `--check-version` checks every definition;
  - `--output-dir` and `--functional-hash` without `--product` are refused
    in a checkout with `products/`, and keep working with `--root` on a
    product tree;
  - `repository_only()` uses a `docs/validation/` prefix rule.

  Add tests for each rule to `tests/test_product_packaging.py` and
  `tests/test_release_packaging.py`. Verify:
  - `--product all` into a scratch directory gives 14 archives;
  - `sha256sum -c SHA256SUMS` passes;
  - `--verify-archives` passes.
- [x] 3.2 Make `--extract-notes X.Y.Z` print "### Pinned runtime components"
  with the base image once and one sub-list per product (design D8). Add
  tests with a fixture changelog holding shared and product-prefixed
  entries. Verify that the notes of a fixture version list every product and
  pass the notes privacy check.
- [x] 3.3 Implement smoke schema 2 (design D9), with tests in
  `tests/test_release_packaging.py` for every scenario of "Payload-hash
  operator smoke record", "Smoke record check before publication" and "Smoke
  readiness report in CI":
  - the canonical writer and `--record-smoke`;
  - `--check-smoke`;
  - `--report-smoke`.

  Verify the tests, and that the canonical bytes of each test record equal
  `json.dumps(..., indent=2, sort_keys=True, ensure_ascii=True)` plus LF.
- [x] 3.4 Replace `release-smoke.json` with the canonical empty schema 2
  record. Verify that `--report-smoke` prints `missing` for each of the 14
  product and architecture pairs and exits 0, and that
  `--check-smoke "v$(cat VERSION)"` passes the tag check and then refuses,
  naming every product.

## 4. Smoke helpers

- [x] 4.1 Write `tools/smoke-candidate.sh` (design D10). Add
  `tests/test_smoke_candidate.py`, which runs it under a pseudo-terminal
  against stub archives and a fake `HOME` from `tests/fixtures/smoke/`. Cover:
  - `stale`, `all` and one-product selection;
  - the dirty-checkout refusal;
  - a failed `version` check;
  - `--package-only` with its `candidates.json`;
  - the golden records.

  Verify the tests, `bash -n`, and `bash tools/shellcheck.sh .`.
- [x] 4.2 Write `tools/smoke-candidate.ps1` (design D10) in ASCII, for
  Windows PowerShell 5.1 and PowerShell 7, with
  `tests/windows/smoke_candidate_tests.ps1`. The tests cover:
  - the checksum refusal;
  - selection;
  - a failed check;
  - byte equality with the same golden records.

  Make `tools/powershell.sh` run them. Verify that `bash tools/powershell.sh .`
  passes, and that a test changing one byte of a golden record fails.
- [x] 4.3 Write the release steps in `docs/release-cycles.md`:
  - "Smoke-test the candidate", with both helpers;
  - the WSL `--package-only` step for Windows;
  - the commit of `release-smoke.json` alone.

  Verify that each command in the section runs with `--help` or with the
  stub fixtures as written.

## 5. Release workflow, CI and published release verification

- [x] 5.1 Rewrite `.github/workflows/release.yml` for the family release
  (design D7). Add tests to `tests/test_release_packaging.py` that check:
  - the workflow names no product and no repository;
  - it runs `--check-smoke`, `--product all`, `--verify-archives` and attests
    `dist/*`;
  - its release title is `Hull $tag`;
  - every action stays SHA-pinned.

  Verify the tests, and run the workflow lint that the selector prints.
- [x] 5.2 Update `.github/workflows/ci.yml` (design D7 and "Continuous
  integration covers every product of the monorepo"). Remove the
  root-product packaging, the `--product <root>` comparison and the
  `render_docs.py` presence guard. Keep `--report-smoke`, and run the seven
  product test trees. Verify:
  - the workflow tests;
  - the same commands as the packaging dry-run, run locally;
  - a count of 14 archives and 14 sorted `SHA256SUMS` lines.
- [x] 5.3 Add the family mode of `tools/verify-published-release.py`
  (design D11): the slug from `--repo` or `origin`, resolved through
  `gh api`, two archives per product, attestations per archive and the
  self-check of every pair. Kit mode is kept. Add tests to
  `tests/test_verify_published_release.py` with a fake `gh`. Verify the
  tests, including a renamed-repository case that resolves the new slug,
  and a missing-pair case that names the product.

## 6. Retirement of the propagation machinery

- [x] 6.1 Remove these files with `git rm` (design D14):
  - `tools/propagate.py` and `tests/test_propagate.py`;
  - `tools/adoption-run.sh` and `tests/test_adoption_run.py`;
  - `tests/spec_alignment.py` and `tools/spec-classes.json`.

  Verify that `git grep -n -E "propagate\.py|adoption-run|spec_alignment|spec-classes"`
  finds no match outside `openspec/changes/`, `openspec/workspace-history/`
  and `docs/validation/`.
- [x] 6.2 Reduce `tools/parity.py` to `block` (design D14):
  - the source is its own checkout;
  - the kits are found beside it or under `--workspace`;
  - the workspace root's files are checked;
  - other items exit 2.

  Slim `tests/test_parity.py`, and move its agent-capability check to
  `tests/test_products.py`. Verify:
  - the tests pass;
  - `python3 -I tools/parity.py check block` exits 0 in the workspace;
  - `check table` exits 2;
  - a test copy of the checkout under a directory named `hull` gives the
    same result.
- [x] 6.3 Clean `tests/test_alignment.py` (design D14): remove the sibling
  copying, the sibling family-table comparison, `ADOPTION_PENDING` and
  `SpecAlignmentCheckout`. Take the scan identifiers from every
  `products/*/agent/profile.json`. Make `tests/test_products.py` cover every
  scenario of "Family reserved-path table matches the product definitions".
  Verify both modules.
- [x] 6.4 Clean `tools/legacy-names.py`:
  - remove `docs/validation.md` from `SKIPPED_FILES`;
  - remove `PARITY_HEADER` and its table logic;
  - remove the two `reference-propagation` citations;
  - narrow the `product-naming` `sandbox-ref` citation to the text
    "`sandbox-ref-N` tags SHALL remain as history", which matches the
    current spec line and the synced one.

  Update `tests/test_legacy_names.py`. Verify that `python3 -I
  tools/legacy-names.py .` passes, both on the branch and on a scratch copy
  in which the change's specs are synced.
- [x] 6.5 Update `tools/update-inputs.json` and `tools/update-check.py`
  (design D15):
  - `products` is `["hull-core"]`, resolved to the tool's own checkout;
  - no wrapper location remains;
  - `docs/validation/` is skipped.

  Update `tests/test_update_check.py`, including a checkout named `hull`.
  Verify the tests, and that `python3 -I tools/update-check.py inventory`
  in the workspace reports zero inventory gaps and zero differing copies.
- [x] 6.6 Update `tools/test-areas.json` and `tools/select-tests.py`
  (design D16):
  - remove the retired areas and root paths;
  - add the areas for `entry/`, the smoke helpers and `release-smoke.json`;
  - turn the modes into product-tree commands;
  - the full checklist gets one image per agent product and `<product>-<mode>`
    entries;
  - `guidelines` runs `parity.py check block`;
  - images come from `products/hull-core/agent/profile.json`.

  Verify `tests/test_areas.py`, and that `python3 -I tools/select-tests.py
  --full --checklist` prints the names that "Checklist output for runners"
  requires.

## 7. Host scripts on product trees

- [x] 7.1 Rewrite `tools/release-run.sh` (design D13):
  - it takes `vX.Y.Z` and refuses a `hull-ref-N` tag;
  - it prepares and builds every product, the guard toolchain and the
    engine;
  - a failed product build skips only that product's modes;
  - logs are named `hull-<tag>-<host>-<time>`.

  Update `tests/test_release_run.py` for every scenario of `release-runner`.
  Verify the tests, `bash -n` and ShellCheck.
- [x] 7.2 Make the validators take a product tree, refuse the monorepo root,
  and name the assembly command:
  - `tools/mirror-validate.sh`, with `--product NAME`;
  - `tools/mirror-validate.ps1` and `tools/windows-validate.ps1`.

  Update `tests/test_mirror_validate.py`. Make `tests/smoke-macos.sh` and
  `tests/smoke-windows.ps1` document a product tree as their checkout.
  Verify the tests, ShellCheck and `bash tools/powershell.sh .`.

## 8. Validation records and documents

- [x] 8.1 Move the records with `git mv` (design D17):
  - `docs/validation.md` to `docs/validation/archive/hull-core.md`;
  - `docs/validation/hull-*.md` to `docs/validation/archive/`.

  Write `docs/validation/README.md` with the record policy and index. Write
  `docs/validation/v1.3.md`, with "Pending host runs" built from the memory's
  "Host runs of next product release" and from the pending entries since
  `v1.2.0`, each citing its archived section. Verify:
  - `git diff -M --stat` shows pure renames;
  - `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes;
  - `python3 -I tools/legacy-names.py .` passes.
- [x] 8.2 Point `VALIDATION_RECORD` and every link to the old records at the
  index or the archived files (design D17):
  - the product guides;
  - `docs/network-contract.md` and `network/README.md`;
  - the skip messages of `tests/engine_runtime_cases.py`;
  - `tools/windows-validate.ps1`;
  - the comments of `Containerfile.base`, the agent fragments and
    `tests/systemd-sample.*.Containerfile`.

  Verify:
  - `git grep -n "docs/validation.md"` matches only `privacy.py`, its kit
    copy, the kit packaging test and history;
  - `--product all` packaging gives 14 verified archives with no
    `docs/validation` member;
  - `test_image_pins`, `test_render_docs` and `test_products` pass.
- [x] 8.3 Slim `docs/propagation.md` and complete `docs/release-cycles.md`
  (design D18). Verify:
  - `docs/propagation.md` keeps "Publication privacy", "Toolchain kits" and
    "Updating pinned upstream inputs";
  - `tests/test_parity.py` still finds the eleven kits there;
  - every relative link and anchor of the two documents resolves, checked
    with the packager's link functions by a script under scratch.
- [x] 8.4 Rewrite `AGENTS.md` outside the family workspace block (design
  D18). Verify that the block's bytes, compared by SHA-256 with `main`, are
  unchanged, that `python3 -I tools/parity.py check block` exits 0, and that
  `CLAUDE.md` still holds only `@AGENTS.md`.
- [x] 8.5 Remove the parity checklist, the table and the sibling-wrapper
  sentences from `docs/network-contract.md`. Update
  `docs/launcher-contract.md` and `docs/launcher-test-map.md` (design D18).
  Verify:
  - packaging still passes;
  - `git grep -n -E "hull-ref|adoption|propagat"` matches no current-state
    line of these three documents;
  - every network runtime case under `tests/products/` appears in the map.
- [x] 8.6 Merge the unified changelog (design D12). Read each wrapper's
  `CHANGELOG.md` `[Unreleased]` section, read-only. Add the agent-specific
  entries with their product prefix, and the **BREAKING** distribution
  entry. Keep the review list for `verification.md`. Verify that
  `--check-version` passes, and that `--extract-notes` on a scratch copy
  whose `[Unreleased]` is renamed `[1.3.0]` lists the merged entries and
  every product's pins.

## 9. Shared memory

- [x] 9.1 Update `openspec/workspace-history/memory/` (design D20):
  - compact `status.md` to 50 to 80 lines;
  - update `open-items.md`, `working-practices.md` and the dates of
    `README.md`.

  Verify:
  - the line count;
  - the privacy line rules on the four files;
  - no remaining instruction to adopt, propagate or record in
    `docs/validation.md`;
  - every pointer names an existing file.

## 10. Integration verification and record

- [x] 10.1 Run what `python3 -I tools/select-tests.py` prints for the changed
  files. Run independent checks in parallel subagents on a cheaper, faster
  model, each with a prepared script, its own scratch directory and log.
  Compile the host-side modules with Python 3.9. Also run:
  - `python3 -I tools/product-tests.py --product all`;
  - `--product all` packaging with `sha256sum -c` and `--verify-archives`;
  - `--report-smoke`;
  - `python3 -I tools/assemble.py check` and `python3 -I tools/render_docs.py --check`;
  - `python3 -I tools/legacy-names.py .`;
  - `bash tools/shellcheck.sh .` and `bash tools/powershell.sh .`;
  - `python3 -I tools/parity.py check block`;
  - `python3 -I tools/update-check.py inventory`;
  - `git diff --check main`;
  - `openspec validate complete-hull-monorepo-cutover --strict`;
  - `openspec validate --specs`.

  Verify each report against its log. Accept only two kinds of failure: the
  session-environment failures that `main` shows in the same session, and
  the 12 earlier `--strict` spec failures. Record image builds and runner
  modes as unavailable when the session lacks an engine.
- [x] 10.2 Check `git diff --stat main...HEAD`:
  - no file outside `hull-core` changed;
  - `.github/scripts/privacy.py` still equals
    `toolchain-kit/.github/scripts/privacy.py`;
  - `setup/family-paths.json` is unchanged;
  - `git grep -n -E "hull-core|/hull\b" .github/workflows/release.yml
    tools/verify-published-release.py` finds no repository name;
  - no artifact or document names an AI model.
- [x] 10.3 Write `verification.md` in this change directory (design D21). It
  holds:
  - the `select-tests.py` output and `map sha256`;
  - one result per command;
  - the unavailable checks with their reasons;
  - the checks that shared an engine;
  - the changelog review list;
  - the 14 archive identities and functional digests;
  - the follow-up.

  Commit it. Verify that `python3 -I -B .github/scripts/privacy.py check
  --ref HEAD` passes and that `git status` is clean.
- [x] 10.4 Remove the session's scratch subdirectories under
  `.scratch/complete-hull-monorepo-cutover/`, keeping the unit brief, and
  verify that they no longer exist. Stop here: the session does not sync
  specs, archive, merge, tag, push or rename.

## 11. Remediation of the verification findings

- [x] 11.1 Update the manual steps in `tools/test-areas.json`:
  - `macos`: verify setup and launch of an assembled product tree on Apple
    Silicon with rootless `libkrun`, using that tree's rendered
    `docs/macos.md` checklist. No step copies the Darwin dispatch, which
    `entry/hull.sh` already holds;
  - `windows`: on Windows PowerShell 5.1, run
    `.\tools\windows-validate.ps1 -Checkout <assembled or extracted product tree>`,
    never on the monorepo root.

  Verify that `tests/test_areas.py` passes, and that
  `python3 -I tools/select-tests.py --full --checklist` prints both new
  steps.
- [x] 11.2 Fix two anchors in `docs/validation/v1.3.md`:
  - `#import-hull-wrappers-into-monorepo-2026-12-29` becomes
    `#change-import-hull-wrappers-into-monorepo-2026-12-29`;
  - `#consolidate-hull-monorepo-foundation-2026-12-29` becomes
    `#change-consolidate-hull-monorepo-foundation-2026-12-29`.

  Verify that every local link and anchor of `docs/validation/v1.3.md`
  resolves, using the packager's `local_links()` and `markdown_headings()`
  from a script under scratch.
- [x] 11.3 Replace the `../<kit>` links of the root `README.md` with the
  public repository URLs that `docs/templates/toolchains.md.tmpl` links for
  each kit. Make the landing-page check in `tests/test_products.py` take each
  kit's expected URL from that template, and fail naming the kit when its
  link is missing. Verify:
  - `test_products` passes;
  - deleting one kit link makes the check fail, naming the kit;
  - `python3 -I -B .github/scripts/privacy.py staged` passes.
- [x] 11.4 Rewrite the shared `[Unreleased]` entries of `CHANGELOG.md`:
  - `HULL_CORE_ENGINE` becomes `<P>_ENGINE`, and `HULL_CORE_TOOLCHAINS=0`
    becomes `<P>_TOOLCHAINS=0`, where `<P>` is the product's variable
    prefix;
  - "The `hull-core` image reads stale once" states accurately which
    product images read stale once;
  - the merged Guides entries lose every bullet about a wrapper-repository
    file that no product archive ships.

  Released sections stay as they are. Verify that `--check-version` passes,
  and that `--extract-notes` on a scratch copy whose `[Unreleased]` is
  renamed to a fixture version prints the rewritten entries, with no
  `HULL_CORE_` name in an entry without a product prefix.
- [x] 11.5 Cover the revised `shared-launcher` and `network-egress`
  requirements:
  - add a test to `tests/test_products.py` that every assembled product's
    `launcher/windows/` and `launcher/macos/` files are byte-identical to the
    monorepo's, and that its `<name>.sh` and `<name>.ps1` are byte-identical
    to `entry/hull.sh` and `entry/hull.ps1`;
  - reword the N12 row of the acceptance map in `docs/network-contract.md`,
    so that it names the contract and versioned evidence without parity.

  Verify:
  - the new test passes;
  - changing one byte of an assembled shim makes it fail, naming the product
    and the path;
  - `git grep -n -i -E "parity|sibling" docs/network-contract.md` finds no
    line about per-repository parity or sibling wrappers.
- [x] 11.6 Polish, then verify the remediation again:
  - pass `copy_function=shutil.copy` to the `shutil.copytree` calls of
    `tools/product-tests.py` and `tests/sandbox_profile.py`, so that copying
    from `virtiofs` to native storage does not fail with `EACCES` on
    `security.selinux`;
  - add two blank lines before `def main` in
    `.github/scripts/package_release.py` (PEP 8 E302).

  Then run:
  - what `python3 -I tools/select-tests.py` prints for the files of 11.1
    to 11.6;
  - `git diff --check main`;
  - `python3 -I tools/assemble.py check` and
    `python3 -I tools/render_docs.py --check`;
  - `python3 -I tools/legacy-names.py .`;
  - `openspec validate complete-hull-monorepo-cutover --strict`.

  Record the reruns in `verification.md`, commit after
  `python3 -I -B .github/scripts/privacy.py staged`, and remove the
  session's scratch. Verify that
  `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes and
  that `git status` is clean.

## 12. Second remediation of the verification findings

- [x] 12.1 Copy test trees without metadata. Task 11.6's
  `copy_function=shutil.copy` was not enough:
  - `shutil.copytree` still calls `copystat` on every directory it creates,
    and on symlinks with `symlinks=True`;
  - `prepare_tree` in `tools/product-tests.py` still called `shutil.copy2`
    for single files;
  - both copy extended attributes, which fails with `EACCES` on
    `security.selinux` when the source is on `virtiofs` and the target on
    native `/hull-scratch`.

  Add one metadata-free tree copy helper, and use it in place of
  `shutil.copytree` and `shutil.copy2` in `prepare_tree` in
  `tools/product-tests.py` and in `tests/sandbox_profile.py` (the tests copy
  and the fixture copies). The helper:
  - walks the source and creates directories with `os.makedirs`;
  - copies files with `shutil.copy`, which keeps the mode bits;
  - recreates symlinks with `os.symlink` where the call used
    `symlinks=True`;
  - applies the same ignore patterns, and never calls `copystat`,
    `copy2` or an extended-attribute function.

  Verify from the `virtiofs` checkout into new private `0700` directories
  under `/hull-scratch/`:
  - `python3 -I tools/product-tests.py --product hull-core --prepare <dir>`
    and `--product hull-amber --prepare <dir>` exit 0, and each prepared
    tree's `<name>.sh --hull-version` prints `<name> <version>`;
  - `HULL_TEST_TMPDIR=<dir> python3 -B -c 'import sandbox_profile'`, run
    from `tests/`, exits 0 and leaves no private reference tree after it
    exits;
  - `test_product_tests` and `test_products` pass;
  - `git grep -n -E "copytree|copy2|copystat" -- tools/product-tests.py
    tests/sandbox_profile.py` finds no call.
- [x] 12.2 Make the `[Unreleased]` section of `CHANGELOG.md` accurate:
  - in "Build input hash covers the relay modules", remove the sentences
    "An agent part that already declares the module keeps its label." and
    "Wrapper image labels do not change when a wrapper adopts this change.";
  - in the merged product `Guides` and guide-correction entries of
    `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz` and
    `hull-slate`, keep a bullet only when the content it describes is
    present in that product's assembled archive file. Remove, or redirect to
    the file that holds the content, every claim that attributes
    wrapper-repository content to the shared `docs/network-contract.md` or to
    the rendered `docs/setup.md`: `hull-ref-23`, `HULL_<PRODUCT>_ENGINE=0`,
    "six wrappers", `HULL_JADE_PODMAN=1` and the like.

  Released sections stay as they are. Verify:
  - for each kept product bullet, a search of the file it names in
    `python3 -I tools/assemble.py build <name> --output <dir>` finds the
    content it describes;
  - `--check-version` passes;
  - `--extract-notes 1.3.0`, on a scratch copy whose `[Unreleased]` is
    renamed `[1.3.0]` and whose `VERSION` is `1.3.0`, prints no `hull-ref-`,
    `adopts`, `six wrappers` or misattributed `docs/network-contract.md`
    claim;
  - `git diff --check main`;
  - `openspec validate complete-hull-monorepo-cutover --strict`.

  Record both reruns in `verification.md`, commit after
  `python3 -I -B .github/scripts/privacy.py staged`, and remove the
  session's scratch. Verify that
  `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes and
  that `git status` is clean.

## Follow-up after closure

- Image builds of the seven products and their runner modes, where 10.1
  recorded them as unavailable. They are covered by the `v1.3.0` host runs.
- `bash tools/release-run.sh v1.3.0` on WSL and on the macOS Podman Machine,
  pending in `docs/validation/v1.3.md`.
- Windows PowerShell 5.1 checks on a Windows host:
  - `tools/smoke-candidate.ps1`;
  - `tools/windows-validate.ps1`;
  - the shim tests and an extracted product's entry.
- Smoke runs of the seven `v1.3.0` candidates on `x86_64` (Windows and WSL)
  and `aarch64` (macOS Podman Machine), with the helpers.
- Operator GitHub cutover:
  - push `main` and confirm `verify`;
  - rename `hull-core` to `hull`;
  - update `origin` in every clone, and move branch protection if needed;
  - archive the six wrapper repositories.
- Post-rename block sync (design D19): edit the block, run
  `python3 -I tools/parity.py sync`, commit in each kit, and adopt a
  `kit-ref-N` that names the new sibling directory. Then rename the inventory
  id to `hull` if wanted.
- Operator checks with real accounts for each agent product of the family
  release.

## Workflow follow-up

- Run `openspec-verify-change` on the branch, and revise the plan through
  `openspec-update-change` if needed.
- Sync the deltas into `openspec/specs/` and archive the change. Archive
  retires `reference-propagation`, `wrapper-spec-alignment`,
  `reference-release-adoption` and `adoption-runner`, and creates
  `shared-test-harness`. Then confirm that `openspec validate --specs`
  passes 49 of 49, and that `python3 -I tools/legacy-names.py .` passes.
- After the sync, rewrite the `## Purpose` sections of `family-alignment`,
  `mirror-validation` and `test-selection`, which a delta cannot change.
  They still describe the parity table and the spec comparison with the
  wrappers, the six sibling wrappers, and wrapper adoptions. Then run
  `openspec validate --specs`.
- Merge `complete-hull-monorepo-cutover` into `main` with `--no-ff`, and run
  `privacy.py check` on `main`.
- Record the merge and the operator cutover steps in the shared memory
  through a `hull-core` commit.
- Push only when the user asks.
