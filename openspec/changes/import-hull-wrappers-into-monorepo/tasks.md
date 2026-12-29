# Tasks

Work in `hull-core` on branch `import-hull-wrappers-into-monorepo`. Read the
six wrappers only, and change none of them. Put session scratch under
`.scratch/import-hull-wrappers-into-monorepo/` in the workspace root. Point
`HULL_TEST_TMPDIR` at a new private `0700` directory there.

## 1. Product definitions

- [ ] 1.1 For each wrapper, record the full commit of its `main` (design D1),
  then create `products/<name>/` from it:
  - `agent/profile.json`, with the five fixed environment arrays of
    `agent/launcher.sh` added as `native.environment` lists (design D3);
  - `agent/policies/default.json`, `agent/help.txt` and
    `agent/readme-notes.md`;
  - the product guides: `docs/claude.md`, `docs/antigravity.md`,
    `docs/codex.md`, `docs/rovo-dev.md`, `docs/providers.md`, and for
    `hull-slate` both `docs/opencode.md` and `docs/providers.md`;
  - the install files `container-entrypoint.sh` and `.version`, with their
    modes.

  `hull-slate`'s README notes also gain a link to `docs/providers.md`.

  Verify that:
  - each profile loads with `network/agent_profile.py`;
  - a scratch script that sources each wrapper's `agent/launcher.sh` in
    `env -i bash` finds the five arrays equal to the profile's lists;
  - `git diff --no-index` of every copied file against the wrapper shows only
    the new profile field and `hull-slate`'s link line.
- [ ] 1.2 Write each product's `Containerfile.agent` as design D2 describes.

  Verify with a scratch diff of each wrapper's `Containerfile` against the
  composed recipe:
  - it lists only the moves and removals that D2 names: the base step text,
    the `# syntax` directive, the OCI labels, `EDITOR`/`VISUAL`,
    `hull-cobalt`'s package line and `/etc/nanorc` `printf`, the npm
    placement and the `ARG` position;
  - every `ARG` default, URL, checksum, install command and version check is
    byte-identical.

  Also grep the tests of `hull-core` and of the six wrappers for
  `org.opencontainers.image`, and record that no test reads the dropped
  labels.
- [ ] 1.3 Write each product's `agent/hooks.sh` as design D3 describes. It
  holds the ShellCheck directive, the hooks with their comments, the private
  helpers and variables, and no `agent_build_args` except `hull-quartz`'s
  `PI_VERSION` hook without `agent_build_inputs`.

  Verify with `python3 -I tools/assemble.py check`, which must list seven
  products. Then, for each product, run a scratch comparison of the generated
  `agent/launcher.sh` with the wrapper's part, both sourced in `env -i bash`:
  - the `AGENT_*` values are equal, except the array order that D3 names;
  - the function sets are equal, except `agent_build_args` in five products.

  Also run `bash -n` on each generated part, and `bash tools/shellcheck.sh .`
  once the files are staged.
- [ ] 1.4 Update `AGENTS.md`, "Project Structure":
  - `products/` holds the reference and the six agent products;
  - agent hooks go in `agent/hooks.sh`;
  - agent-only image steps go in `Containerfile.agent`;
  - during Phase 2, agent changes land in `products/<name>/` first and are
    then copied to the wrapper that still releases.

  Verify with `python3 -I tools/parity.py check block section` and
  `git diff --check`.

## 2. Static product checks and classes

- [ ] 2.1 Add `tests/test_products.py` with the per-product checks of design
  D10:
  - definitions and generated launcher data;
  - composed recipe rules;
  - CLI pin against the policy's `tested.cli`;
  - download and npm CA handling;
  - build context;
  - README budget and local links;
  - help content;
  - `setup/family-paths.json`.

  Move `ProductRecipeTests` there from `tests/test_image_pins.py`. Add
  mutation cases on temporary copies: a floating pin, a `tested.cli`
  mismatch, an unguarded `NODE_EXTRA_CA_CERTS`, a download without its
  checksum or bundle, a fragment write to `/etc/nanorc`, and a README over
  160 lines. Verify with
  `python3 -B tools/parallel_tests.py test_products test_image_pins test_assemble`.
  Each mutation must fail and name the product and the rule.
- [ ] 2.2 Add the real-product cases of the modified `product-assembly`
  requirement "Assembled products stay isolated" to `tests/test_products.py`:
  - the seven trees side by side: another product's name, env prefix or
    label namespace appears only in the family files, in
    `setup/family-paths.json` and in files rendered from the reference
    product's notes;
  - one real definition changed in a temporary copy (`hull-jade`'s
    `display_name`): the other six trees stay byte-identical, with the same
    modes.

  Verify with `python3 -B tools/parallel_tests.py test_products`.
- [ ] 2.3 In the shared `tests/test_alignment.py` (design D10, D14), make
  `FamilyTableAlignment` and `sibling_identifiers` also read
  `products/*/agent/profile.json`, except the checkout's own product, and
  name no product. Verify that:
  - `python3 -B tools/parallel_tests.py test_alignment` passes in `hull-core`;
  - in a scratch clone of `hull-core` with no sibling checkouts, the shared
    scan finds no identifier, and an injected `opencode` line in a scratch
    copy of `network/session.py` is reported;
  - in a scratch tree with a wrapper's layout and no `products/`, the results
    are unchanged.
- [ ] 2.4 Add the six `agent-hull-*` names to the `family` list of
  `tools/spec-classes.json` (design D8). Add the `wrapper-spec-alignment`
  check "Agent capabilities stay in hull-core" to `tests/test_parity.py`, with
  synthetic cases for a product without its capability and a capability
  without its product. Verify with `python3 -B tools/parallel_tests.py test_parity`:
  - the synthetic cases pass;
  - the checks against the real specs fail only because the six main specs
    wait for the closure sync, which is the stop-boundary failure Phase 1
    also recorded.

  Record the expected failure.

## 3. Documents and records

- [ ] 3.1 Move each wrapper's own network content into a `## Network profile`
  section of its product's main guide (design D4). That content is the agent
  sections of its `docs/network-contract.md` and the agent rows that the
  family contract lacks. Point links to the old agent anchors at that section,
  and point `hull-cobalt`'s setup link at the rendered guide's heading.

  Verify that:
  - a review list names each agent statement of every wrapper contract and
    where it now is, or why the family contract already states it; keep the
    list for the record;
  - `python3 -I tools/assemble.py check` passes;
  - a grep finds no product guide that links a `network-contract.md` anchor
    the family contract lacks.
- [ ] 3.2 Compact `products/hull-quartz/agent/readme-notes.md` to a README of
  at most 160 lines. Merge the two provider-count paragraphs, and correct the
  base-URL sentence: `audited` and `unrestricted` modes (design D4). Make
  `test_render_preview_against_sibling_wrappers` in `tests/test_render_docs.py`
  render from `products/` instead of sibling checkouts. Verify with
  `python3 -B tools/parallel_tests.py test_render_docs test_products`:
  every product's README must have at most 160 lines, and the earlier
  `hull-quartz` failure must be gone.
- [ ] 3.3 Move the steps of `hull-quartz`'s `CONTRIBUTING.md` "Updating
  pinned image inputs" into an "Updating the pinned Pi release" section of
  `products/hull-quartz/docs/providers.md` (design D1). Point the fragment's
  comments at it. Verify with `python3 -I tools/assemble.py check`, and check
  that no product file names `CONTRIBUTING.md` or `SECURITY.md`.
- [ ] 3.4 Set up the per-product validation records (design D6):
  - import each wrapper's `docs/validation.md` unchanged as
    `docs/validation/<name>.md`;
  - add `docs/validation/` to `SKIPPED_PREFIXES` in `tools/legacy-names.py`;
  - add the generic `docs/validation/[^/]+\.md` rule to `repository_only` in
    `.github/scripts/package_release.py`;
  - add the validation-record token to `tools/render_docs.py` and the
    templates;
  - point the product guides' `validation.md` links at
    `validation/<name>.md`.

  Add cases for the `github-releases` scenarios "Agent guide links its
  product record" and "Missing record" to `tests/test_product_packaging.py`.
  Add cases to `tests/test_render_docs.py`: an assembled agent product renders
  its record, and the reference and each sibling's `--target` render stay
  byte-identical.

  Verify with
  `python3 -B tools/parallel_tests.py test_render_docs test_product_packaging test_release_packaging test_legacy_names`,
  `python3 -I tools/legacy-names.py .`, `python3 -I tools/render_docs.py --check`
  and `python3 -I tools/assemble.py check`.
- [ ] 3.5 Add the Rovo Dev spike as maintainer files at the root (design D7):
  `tools/spike-rovo-dev.sh`, `tools/spike_rovo_dev.py`,
  `docs/rovo-dev-spike.md` and `tests/test_spike_rovo_dev.py`, unchanged
  except paths that must point into `hull-core`. Verify that:
  - `python3 -B tools/parallel_tests.py test_spike_rovo_dev` runs its nine
    cases;
  - `bash -n tools/spike-rovo-dev.sh` and `bash tools/shellcheck.sh .` pass;
  - the `hull-opal` archive of a `--product hull-opal` scratch packaging
    holds no spike file, and its README links the guide at the source
    revision.
- [ ] 3.6 Update the maintainer documents:
  - `AGENTS.md`: `docs/validation/`, the spike files and `tests/products/`;
  - `docs/propagation.md`, "Updating pinned upstream inputs": the order of
    `products/<name>/` first, then the wrapper copy (design D12), and the
    Phase 2 rule of D16;
  - `docs/launcher-test-map.md`: each wrapper network runtime case maps to
    its `tests/products/<name>/` module;
  - a `CHANGELOG.md` `[Unreleased]` entry.

  Verify with `python3 -I tools/parity.py check block section`,
  `python3 -I tools/legacy-names.py .` and `git diff --check`.

## 4. Setup guides

- [ ] 4.1 Write `agent/setup-notes.md` for each agent product from its
  wrapper's hand-written `docs/setup.md` (design D5). Use only the `intro`,
  `preparation` and `readiness` slots.

  Verify with a scratch line comparison of each wrapper guide with its
  rendered guide. Keep a review list for the record: for each
  product-specific line missing from the render, it names the slot or guide
  that now states it, or why the fact no longer applies. Run
  `python3 -I tools/render_docs.py --check` and
  `python3 -I tools/assemble.py check`.
- [ ] 4.2 Remove `SETUP_REFERENCE_TEXT` and the reference branch of
  `_setup_tokens` from `tools/render_docs.py` (design D5). Where a derived
  token loses a reference fact, state it from the profile, such as the smoke
  check of `bash`, and keep the guide's line width. Run
  `python3 -I tools/assemble.py sync-root`. Replace the fixed-text tests in
  `tests/test_render_docs.py` with cases for the scenario "Reference guide
  keeps its sections" as modified.

  Verify with:
  - `python3 -B tools/parallel_tests.py test_render_docs test_assemble`;
  - `python3 -I tools/render_docs.py --check`;
  - `python3 -I tools/assemble.py check`;
  - a reviewed `git diff docs/setup.md` for the record, in which the root
    guide no longer names `hull-amber.ps1` or `ANTHROPIC_API_KEY`.

## 5. Product test trees

- [ ] 5.1 Move the fake-Podman launch helpers of `tests/test_wrapper.py` and
  `tests/test_setup_wrapper.py` into `tests/wrapper_harness.py`. Make the
  generic end-to-end modules read every product fact from the profile, and
  select reference-only cases by profile facts (design D9). Verify that
  `python3 -B tools/parallel_tests.py test_wrapper test_setup_wrapper test_image_pins`
  in `hull-core` runs the same test names with the same results as on
  `main`, compared by a scratch name diff.
- [ ] 5.2 Write `tools/product-tests.py` (design D9). Add `tests/test_product_tests.py`
  with cases for:
  - the tree layout and overlay;
  - the refusal of an unknown product and of the reference product;
  - a runner mode without an image, which prints the build command;
  - the exit status of a failing case;
  - no discovery of `tests/products/` by the default run.

  Verify with `python3 -B tools/parallel_tests.py test_product_tests`, and
  check that `python3 -B tools/parallel_tests.py` lists no module of
  `tests/products/`.
- [ ] 5.3 Make `tests/run-runtime.sh`, `tests/image-smoke.sh` and
  `tests/network_tls_fixture.py` profile-driven (design D9):
  - `run-runtime.sh` reads the image and prefix from the profile and uses
    the `test_runtime*.py`, `test_network_runtime*.py` and
    `test_setup_runtime*.py` patterns;
  - `image-smoke.sh` sources the optional product smoke file;
  - `network_tls_fixture.py` holds one table of API shapes.

  Verify with `bash -n`, `bash tools/shellcheck.sh .`, a unit case for each
  API shape, and the reference's `bash tests/run-runtime.sh --wrapper` if the
  session supports it. Otherwise record it as unavailable with its reason.
- [ ] 5.4 Port each wrapper's own cases into `tests/products/<name>/` as
  `*_agent.py` modules: `test_wrapper_agent.py`,
  `test_setup_wrapper_agent.py`, `test_image_pins_agent.py`,
  `test_runtime_agent.py`, `test_network_runtime_agent.py`,
  `test_setup_runtime_agent.py`, plus `hull-opal`'s `test_policy_agent.py`
  and the optional `image-smoke-agent.sh`. Keep the case names and
  assertions, and change only the helper imports.

  Verify that `python3 -I tools/product-tests.py --product <name>` passes for
  each of the six. Then run a scratch comparison of each wrapper's test names
  with the names its tree runs (generic and agent). It lists every wrapper
  case either run or not ported, with its reason; keep the list for the
  record.

## 6. Pin inventory and test map

- [ ] 6.1 Add the `hull-core` product locations to `tools/update-inputs.json`
  as owners, turn the wrapper locations into copies, and change the
  `version-file` glob to `*.version` (design D12). Update the inventory
  expectations of `tests/test_update_check.py`. Verify that:
  - `python3 -I tools/update-check.py inventory` on the workspace reports no
    gap and no differing copy;
  - the same holds on a scratch clone of `hull-core` alone;
  - `python3 -B tools/parallel_tests.py test_update_check` passes.
- [ ] 6.2 Map every new file in `tools/test-areas.json` (design D13):
  - the six `agent-<name>` areas and the `product-<name>` checks;
  - the generic test-tree area;
  - the spike area;
  - `docs/validation/` under `ignore`;
  - the agent runner modes as manual steps.

  Verify with `python3 -B tools/parallel_tests.py test_areas`. Then check
  that `python3 -I tools/select-tests.py products/hull-jade/agent/hooks.sh`
  prints the `product-hull-jade` check and no other product check, and that
  `python3 -I tools/select-tests.py tests/test_setup_wrapper.py` prints every
  product check.

## 7. CI and lint

- [ ] 7.1 Extend `.github/workflows/ci.yml` as design D11 describes, naming no
  product:
  - ShellCheck on the generated launcher parts;
  - `tools/product-tests.py --product all`;
  - the archive count check.

  Each step is guarded by `tools/product-tests.py`. Verify that:
  - `python3 -B tools/parallel_tests.py test_alignment` passes;
  - a scratch script that runs the new step bodies in `hull-core` passes and
    reports 14 archives and a `SHA256SUMS` of 14 sorted lines;
  - the same script in a scratch tree with a wrapper's layout skips them.
- [ ] 7.2 Make `tools/shellcheck.sh` also check the generated parts of every
  product when the checkout has `tools/assemble.py` (design D11). Verify that
  `bash tools/shellcheck.sh .` passes in `hull-core`. Check also that, in a
  scratch clone, a hook with a ShellCheck warning makes it fail and name the
  generated file.

## 8. Images and runner modes

- [ ] 8.1 If the session can build images, run these for each agent product:
  - `HULL_<PREFIX>_NETWORK=unrestricted HULL_<PREFIX>_MAINTENANCE=1 ./<name>.sh --hull-build`
    from its assembled tree;
  - `tests/image-smoke.sh`;
  - `python3 -I tools/product-tests.py --product <name> --mode <mode>` for
    each runner mode that the session supports.

  Also compare `podman image inspect --format '{{.RootFS.Layers}}'` of two
  products up to the base step.

  Run independent builds and modes in parallel subagents on a cheaper,
  faster model, each with a prepared script, its own scratch directory and
  log. Check each report against its log. A build or mode that the session
  cannot run, or that fails because of the session's environment, is recorded
  as unavailable with its exact reason and moves to the follow-up. Verify
  with the recorded results.

## 9. Integration verification and record

- [ ] 9.1 Run what `python3 -I tools/select-tests.py` prints for the changed
  files. It selects everything, because `tests/run-runtime.sh` is in `full`.
  Run independent checks in parallel subagents on a cheaper, faster model,
  each with a prepared script, its own scratch directory and log. Run the
  host-side modules on Python 3.9 as well. Also run:
  - `python3 -I tools/product-tests.py --product all`;
  - `python3 -I -B .github/scripts/package_release.py --product all --output-dir <scratch>`,
    then `sha256sum -c SHA256SUMS` and `--verify-archives` (14 archives);
  - `git diff --check main`;
  - `python3 -I tools/legacy-names.py .`;
  - `bash tools/shellcheck.sh .`;
  - `bash tools/powershell.sh .`;
  - `python3 -I tools/assemble.py check`;
  - `python3 -I tools/render_docs.py --check`;
  - `openspec validate import-hull-wrappers-into-monorepo --strict`;
  - `openspec validate --all --strict`.

  Verify each report against its log. Confirm that no failure is caused by
  the change. Only these failures are accepted:
  - the 12 main specs of `openspec validate --all --strict` with requirements
    over 500 characters, which stay unchanged;
  - the `test_parity` pending-sync failure of 2.4;
  - the session-environment failures that Phase 1 recorded.
- [ ] 9.2 Check that `git diff --stat main...HEAD` touches:
  - no sibling wrapper or kit checkout;
  - no file under `openspec/specs/`;
  - none of `release.yml`, `release-smoke.json`, `tools/propagate.py`,
    `tools/parity.py`, `tools/adoption-run.sh` or `tests/spec_alignment.py`;
  - no `product`-class requirement.

  Check that no artifact names an AI model.
- [ ] 9.3 At the top of `docs/validation.md`, below the title, add a dated
  record headed `## Change: import-hull-wrappers-into-monorepo (<date>)`. It
  states:
  - the six import commits;
  - the `select-tests.py` output and `map sha256`;
  - the unit results on the session's Python and on Python 3.9;
  - the review lists of 3.1, 4.1 and 5.4, and the setup diff review of 4.2;
  - the label grep of 1.2;
  - the archive identities and functional digests;
  - the image builds and runner modes of 8.1, each passed, failed or
    unavailable with its reason;
  - the checks that shared an engine;
  - a "Follow-up after closure (pending)" list.

  Commit the work in focused commits and the record as
  `Record import-hull-wrappers-into-monorepo`, each after
  `python3 -I -B .github/scripts/privacy.py staged`. Verify that
  `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes and that
  `git status` is clean.
- [ ] 9.4 Remove the session's own scratch subdirectories under
  `.scratch/import-hull-wrappers-into-monorepo/`, keeping the unit brief.
  Verify that they no longer exist. Stop here: the session does not sync
  specs, archive, merge, tag, propagate, update the shared memory, delete the
  branch or push.

## Follow-up after closure

- Builds of the six agent images and their runner modes, where 8.1 recorded
  them as unavailable.
- The runner modes on WSL and on the macOS Podman Machine for every product,
  at the next product release's host runs.
- The Windows entry and shim of an assembled agent product on Windows
  PowerShell 5.1.
- Operator checks with real accounts for each agent product built from
  `hull-core`, before Phase 3 releases it.
- Adoption of the next reference tag by the six wrappers, with the changed
  shared `test_alignment.py`, `package_release.py` and `ci.yml`. Their
  checklists must pass with no new spec exception.
- The base-layer sharing measurement, if 8.1 recorded it as unavailable.

## Workflow follow-up

- Run `openspec-verify-change` on the branch, and revise the plan through
  `openspec-update-change` if needed.
- Sync the deltas into `openspec/specs/`, then archive the change:
  - the six `agent-hull-*` capabilities;
  - `product-assembly`, `github-releases`, `upstream-update-check`,
    `test-selection` and `wrapper-spec-alignment`.

  After the sync, the 2.4 failure is gone.
- Merge `import-hull-wrappers-into-monorepo` into `main` with `--no-ff`, and
  run `privacy.py check` on `main`.
- In the shared memory, record through a `hull-core` commit:
  - the merge;
  - the Phase 2 rule that agent changes land in `products/` first;
  - the pending host follow-ups.
- Start Phase 3 from design D16.
- Push only when the user asks.
