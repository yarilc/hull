# Tasks

## 1. Fixed agent settings in the profile

- [x] 1.1 Add the optional `native.environment` object to `network/agent_profile.py` (design D5). It holds the lists `session`, `restricted` and `provider` of `NAME=VALUE` settings and the lists `unset` and `reserved` of names. Apply these rules:
  - each list holds at most 16 unique entries;
  - names follow the environment-name pattern;
  - the core's own names, the configuration variable and proxy names are refused;
  - values match the restricted value set;
  - unknown lists are refused.

  Keep the module Python 3.9-compatible. Add fixture-profile cases to `tests/test_agent_profile.py` for each refusal in the spec scenario "Invalid fixed setting", and for an absent field. Verify with `python3 -B tools/parallel_tests.py test_agent_profile`, run on the session's Python and on Python 3.9.
- [x] 1.2 In `tests/test_alignment.py`, compare `AGENT_SESSION_ENV`, `AGENT_RESTRICTED_ENV`, `AGENT_PROVIDER_ENV`, `AGENT_UNSET_ENV` and `AGENT_RESERVED_ENV` with `native.environment` only when the profile declares it. Add `native.environment.session = ["HISTFILE=/hull-home/.config/hull-core/bash_history"]` to the root `agent/profile.json`. Document the field in `docs/launcher-contract.md` (agent part tables). Verify with `python3 -B tools/parallel_tests.py test_alignment test_agent_profile`. Also verify that a deliberate mismatch in a temporary copy fails naming the array.

## 2. Build inputs hash covers the relay modules

- [x] 2.1 In `launcher/core.sh` `core_build_inputs_hash`, append `network/revisions.py` after `agent_build_inputs`, keeping the deduplication on first occurrence (design D6). Update the `build_inputs_hash` helper in `tests/test_launcher.py`, and add a case proving that declaring the module in `agent_build_inputs` gives the same label as not declaring it. Update `docs/launcher-contract.md` (Build, M12) and the `CHANGELOG.md` Unreleased entry: the hull-core image reads stale once, a maintenance rebuild fixes it, and wrapper labels do not change. Verify with `bash -n launcher/core.sh`, `bash tools/shellcheck.sh .` and `python3 -B tools/parallel_tests.py test_launcher`.
- [x] 2.2 For each of the six sibling wrappers, read the agent part without changing the wrapper, and compute the label with the old and the new core in a scratch copy under `.scratch/consolidate-hull-monorepo-foundation/`. Verify that the six labels are unchanged, and keep the output for the record.

## 3. Setup guide rendered from a template

- [x] 3.1 Extend `tools/render_docs.py` (design D7):
  - add the `setup_guide` keyword and the product-only template set;
  - load `agent/setup-notes.md` with the slots `intro`, `preparation` and `readiness`, refusing text before the first marker, an unknown slot, a repeated slot and carriage returns;
  - add the profile-derived setup tokens;
  - render the guide in the CLI only for the reference target.

  Leave `tools/propagate.py` unchanged. Verify with `python3 -B tools/parallel_tests.py test_render_docs test_propagate`, including new cases for each slot refusal and for the skip in a wrapper target.
- [x] 3.2 Write `docs/templates/setup.md.tmpl` from the current `docs/setup.md`, keeping every heading and anchor, and write the root `agent/setup-notes.md` with the reference-only text. Run `python3 -I tools/render_docs.py`, and review `git diff docs/setup.md`: it must show only the generated first line. Verify with `python3 -I tools/render_docs.py --check`, and verify that the guide's links resolve with `python3 -B tools/parallel_tests.py test_render_docs`.
- [x] 3.3 Add `test_setup_guide_preview_against_sibling_wrappers` to `tests/test_render_docs.py`. It renders the guide in memory for each sibling profile and checks that no placeholder is left, that the headings equal the reference's and that no other product's identifiers appear. It skips with a reason when no sibling checkout is present. Verify with `python3 -B tools/parallel_tests.py -k setup_guide test_render_docs`, and verify that `python3 -I tools/render_docs.py --check --target ../<wrapper>` reports no `docs/setup.md` for any wrapper. Record the existing hull-quartz README preview failure (165 lines against 160) as pre-existing and unchanged.
- [x] 3.4 Add `agent/setup-notes.md` to the `rendered-docs` area of `tools/test-areas.json`. Verify with `python3 -B tools/parallel_tests.py test_areas`.

## 4. Functional digest and the multi-pair self-check

- [x] 4.1 Add the functional digest to `.github/scripts/package_release.py` (design D11) and the `--functional-hash` action, which without `--product` prints `<name> <digest>` for the checkout. Add cases to `tests/test_release_packaging.py` on synthetic fixture checkouts:
  - metadata and Markdown changes keep the digest;
  - a core, launcher part, Windows entry and mode change each change it;
  - the checkout digest equals the extracted archive's.

  Verify with `python3 -B tools/parallel_tests.py test_release_packaging`, run on the session's Python and on Python 3.9.
- [x] 4.2 Let `--verify-archives` accept several pairs of one version (design D12), print one result line and one `Functional digest: <name> <hex>` line per product, and otherwise keep the one-pair output unchanged. Add cases for two good pairs, a missing `.zip`, mixed versions and a repeated product. Verify with `python3 -B tools/parallel_tests.py test_release_packaging test_verify_published_release`.

## 5. Product assembler

- [x] 5.1 Write `tools/assemble.py` with the subcommands `list`, `build`, `check` and `sync-root`, using only the standard library and Python 3.9 or later. It builds the in-memory tree and checks the layout and destinations (design D1, D8). Add synthetic products under `tests/fixtures/products/` (design D13), with no pin-shaped text. Add `tests/test_assemble.py` cases for:
  - each layout refusal;
  - each unsafe destination;
  - two identical builds;
  - the offline `--hull-version` and `--hull-help` of a built tree.

  Verify with `python3 -B tools/parallel_tests.py test_assemble`, run on the session's Python and on Python 3.9.
- [x] 5.2 Add the recipe composition and the fragment rules (design D2), the `.containerignore` generation (D3) and the launcher part generation with the hook file contract (D4). Cover them in `tests/test_assemble.py`:
  - the composed text and fragment refusals;
  - filters with and without install files;
  - alignment of each generated part with its profile;
  - `bash -n`;
  - each hook refusal;
  - byte-identical regeneration.

  Run `bash tools/shellcheck.sh` on the fixture parts written to a scratch directory under `.scratch/consolidate-hull-monorepo-foundation/`. Verify with `python3 -B tools/parallel_tests.py test_assemble test_alignment`.
- [x] 5.3 Add the isolation checks of the spec "Assembled products stay isolated" to `tests/test_assemble.py`, on a temporary copy of the checkout with the fixture products under `products/`. Verify with `python3 -B tools/parallel_tests.py -k isolat test_assemble`.
- [x] 5.4 Add the `product-assembly` area and the `assemble` check to `tools/test-areas.json` (design D14), and add `product-assembly` to the `family` list of `tools/spec-classes.json`. Verify with `python3 -B tools/parallel_tests.py test_areas test_parity test_alignment`, and verify that `python3 -I tools/select-tests.py` maps the new paths without selecting everything for them.

## 6. The hull-core definition and the generated root

- [x] 6.1 Create `products/hull-core/` (design D1): copies of the root profile, policy, help text and readme notes, the setup notes from 3.2, and `Containerfile.agent`. Write `Containerfile.base` (design D2). Run `python3 -I tools/assemble.py sync-root`, then review `git diff` of the root `Containerfile`, `.containerignore` and `agent/launcher.sh`: only the generated notices, the `ENV` split and the generated data layout may change. Verify with `python3 -I tools/assemble.py check`, `bash tools/shellcheck.sh .` and `python3 -B tools/parallel_tests.py test_alignment test_launcher test_wrapper`.
- [x] 6.2 Extend `tests/test_image_pins.py`: `Containerfile.base` holds the only `FROM`, and fragments obey their rules. In `tools/update-inputs.json`, make `Containerfile.base` the node-base owner and the root `Containerfile` a non-owner location. Add `Containerfile.base` to the `runtime-image` area. In `docs/propagation.md`, "Updating pinned upstream inputs", state that a node-base pin update edits `Containerfile.base` and then runs `sync-root`. Verify with `python3 -B tools/parallel_tests.py test_image_pins test_update_check test_areas`.
- [x] 6.3 Add `test_assemble.py` cases for the spec "Root product stays consistent with its definition", on a temporary copy of the checkout: a consistent checkout, an edited root file named with `sync-root`, and `sync-root` rewriting only differing files. Update `AGENTS.md`:
  - `products/`, `Containerfile.base` and the generated root files;
  - edit `products/hull-core/`, then run `sync-root`;
  - the new tool and checks.

  Verify with `python3 -B tools/parallel_tests.py test_assemble test_parity`, plus `python3 -I tools/parity.py check block section`.

## 7. Packaging products

- [x] 7.1 Add `--product <name|all>` to `.github/scripts/package_release.py` (design D10): the private staging, link resolution against the checkout, one sorted `SHA256SUMS` and the option refusals. Without `products/` or `tools/assemble.py`, it exits nonzero with a clear message. Add `tests/test_product_packaging.py`:
  - `--product hull-core` and the default mode write byte-identical archives and `SHA256SUMS`;
  - `--product all` packages the root and fixture products of a temporary checkout, and each archive holds only its own product;
  - the functional digests of checkout, tree and archive are equal;
  - the self-check passes on the combined output.

  Verify with `python3 -B tools/parallel_tests.py test_product_packaging test_release_packaging`.
- [x] 7.2 In `.github/workflows/ci.yml`, add the steps guarded by `if [ -f tools/assemble.py ]` (design D14): `assemble.py check`, a `--product hull-core` dry run compared with the default `SHA256SUMS`, and a `--product all` dry run followed by `--verify-archives`. Verify with `python3 -B tools/parallel_tests.py test_release_packaging test_alignment`, and by running the same commands locally against `.scratch/consolidate-hull-monorepo-foundation/dist/`.

## 8. Runtime image

- [x] 8.1 Build the composed hull-core image in an unrestricted session with maintenance consent, and compare the image's package set with the previous image's. Then build a second composed recipe that shares `Containerfile.base` (the hull-core fragment plus one extra `RUN` step, in a scratch directory). Compare `podman image inspect --format '{{.RootFS.Layers}}'` up to the base step, to answer the open question in design D2. If the session cannot build images, ask the user for an unrestricted session as the working practices describe, or record the check as unavailable with its reason. Verify with `python3 -B tools/parallel_tests.py test_image_pins` and the recorded layer lists.

## 9. Integration verification and record

- [x] 9.1 Run what `python3 -I tools/select-tests.py` prints for the changed files. It selects every check and runner mode, because `network/agent_profile.py` is in `full`. Ask the user for an unrestricted session for the runner modes whose images the session lacks, as soon as the output is known. Run independent checks in parallel subagents on a cheaper, faster model, each with its own prepared script, scratch directory and log under `.scratch/consolidate-hull-monorepo-foundation/`. Run the host-side modules on Python 3.9 as well. Also run:
  - `git diff --check main`;
  - `python3 -I tools/legacy-names.py .`;
  - `bash tools/shellcheck.sh .`;
  - `bash tools/powershell.sh .`;
  - `python3 -I tools/assemble.py check`;
  - `python3 -I tools/render_docs.py --check`;
  - `openspec validate consolidate-hull-monorepo-foundation --strict`;
  - `openspec validate --all --strict`.

  Verify each report against its log, and confirm that no failure is caused by the change. Two failures predate the change and must stay unchanged:
  - the hull-quartz README preview failure;
  - `openspec validate --all --strict` on 12 main specs whose requirements exceed 500 characters (`container-isolation`, `container-launcher`, `container-setup`, `dependency-mirror`, `host-ca-trust`, `macos-launcher`, `network-egress`, `persistent-state`, `session-container-engine`, `toolchain-library`, `windows-installation`, `windows-launcher`). The change itself must pass, and its requirements must add no long text.
- [x] 9.2 Check that `git diff --stat main...HEAD` touches no file under `openspec/specs/`, no sibling wrapper or kit checkout, and none of `release.yml`, `release-smoke.json`, `tools/propagate.py`, `tools/parity.py`, `tools/adoption-run.sh` or `tests/spec_alignment.py`. Also check that no artifact names an AI model.
- [x] 9.3 At the top of `docs/validation.md`, below the title, add a dated record headed `## Change: consolidate-hull-monorepo-foundation (<date>)` with actual evidence:
  - the starting state and the session;
  - the `select-tests.py` output and `map sha256`;
  - the unit results on the session's Python and on Python 3.9;
  - the six unchanged wrapper labels from 2.2;
  - the archive identity of 7.1;
  - the layer comparison of 8.1, or its unavailability with the reason;
  - the runner mode results, each as passed, failed or unavailable with its reason;
  - the checks that shared an engine;
  - the maintenance note: one hull-core image rebuild and requalification;
  - a "Follow-up after closure (pending)" list.

  Commit the implementation in focused commits and the record as `Record consolidate-hull-monorepo-foundation`, each after `python3 -I -B .github/scripts/privacy.py staged`. Verify that `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes and that `git status` is clean.
- [x] 9.4 Remove the runner's own scratch subdirectories under `.scratch/consolidate-hull-monorepo-foundation/`, keeping the unit brief. Verify that they no longer exist. Stop here: the runner does not sync specs, archive, merge, tag, propagate, update the shared memory, delete the branch or push.

## 10. Verification fixes

- [x] 10.1 Extend `_check_hooks` in `tools/assemble.py` as design D4 describes. In one `env -i bash --noprofile --norc` process, compare `declare -F`, and `declare -p` of every variable whose name is not all lower-case, before and after sourcing the hook file, leaving out only the listed Bash dynamic variables. This refuses new upper-case names, and reassigned, exported, unset or otherwise modified baseline variables. Add refusal cases to `test_hook_file_refusals` in `tests/test_assemble.py` for `PATH=/nonexistent`, `IFS=:`, `export LC_ALL=POSIX` and `OPTIND=5`, keep the existing cases (`AGENT_BAD=1`, `BAD_UPPER=1`), and add `declare -x UPPERX=1` and `unset PATH`. Each case must fail naming the product, `agent/hooks.sh` and the variable, and write nothing. Verify with `python3 -B tools/parallel_tests.py test_assemble`, run on the session's Python and on Python 3.9, and with `python3 -I tools/assemble.py check`.
- [x] 10.2 In `_validate_definition` in `tools/assemble.py`, refuse an `install.files` path that equals or lies under `launcher/`, `network/`, `setup/`, `agent/`, `docs/` or `help/`, or that equals `VERSION`, `LICENSE`, `CHANGELOG.md`, `<name>.sh`, `<name>.ps1`, `Containerfile`, `.containerignore` or `README.md` (design D1). Make the in-memory tree refuse a second entry for a path it already holds, naming both sources (design D8). Add layout-refusal cases to `tests/test_assemble.py` for `launcher/core.sh`, `<name>.ps1`, `launcher/windows/core.ps1` and `help/main.txt`, each failing with the product and the path and writing nothing. Verify with `python3 -B tools/parallel_tests.py test_assemble test_product_packaging`, and verify that both fixture products and `hull-core` still assemble.
- [x] 10.3 Fix `AGENTS.md`: `agent/readme-notes.md` and `agent/setup-notes.md` are edited only under `products/hull-core/agent/`, and their root copies are generated outputs that `python3 -I tools/assemble.py sync-root` overwrites. Templates stay edited in `docs/templates/`. Verify with `python3 -I tools/parity.py check block section`, and verify on a scratch clone that an edit to `products/hull-core/agent/setup-notes.md` followed by `sync-root` reaches the root copy and `docs/setup.md`.
- [x] 10.4 Apply the verifier's polish suggestions:
  - remove the unused `SourceLinks.tree` from `.github/scripts/package_release.py`, with its `tree=` argument;
  - in `tests/test_image_pins.py`, read `Containerfile.agent` fragments with `read_bytes().decode('utf-8')`, so that universal newlines do not mask a carriage return, and add a case that a fragment with `\r\n` fails;
  - in `test_assembled_products_stay_isolated`, also change the other product's `agent/profile.json` (for example its display name), and check that the first product's tree stays byte-identical.

  Verify with `python3 -B tools/parallel_tests.py test_release_packaging test_product_packaging test_image_pins test_assemble`.
- [x] 10.5 Run what `python3 -I tools/select-tests.py` prints for the files that 10.1 to 10.4 change. Run independent checks in parallel subagents on a cheaper, faster model, each with its own prepared script, scratch directory and log under `.scratch/consolidate-hull-monorepo-foundation/`. Also run:
  - `bash tools/shellcheck.sh` on the generated `agent/launcher.sh` of `fixture-agent`, `fixture-shell` and `hull-core`, and on the fixture `container-entrypoint.sh`, written to a scratch directory (the task 5.2 run that the record lacks);
  - `git diff --check main`;
  - `python3 -I tools/assemble.py check`;
  - `python3 -I tools/render_docs.py --check`;
  - `openspec validate consolidate-hull-monorepo-foundation --strict`.

  Verify each report against its log. Add both results to the change's record in `docs/validation.md` (verifier suggestion 9) under a "Verification fixes" heading: the task 5.2 ShellCheck run, and the remediation reruns with the selector output and `map sha256`. Commit the fixes in focused commits and the record update, each after `python3 -I -B .github/scripts/privacy.py staged`. Verify that `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes and that `git status` is clean. Remove the runner's scratch subdirectories, keeping the unit brief. Stop here, as in 9.4.

## Follow-up after closure

- The runner modes on WSL and on the macOS Podman Machine, at the next product release's host runs, with the rebuilt hull-core image.
- The Windows entry and shim of an assembled hull-core tree on Windows PowerShell 5.1.
- Operator rebuild of the hull-core image and requalification after setup on an existing installation.
- Adoption of the next reference tag by the six wrappers, each with its checklist. Their image labels must stay unchanged, and their setup guides must stay hand-written.
- The layer sharing measurement of design D2 on the release hosts, if the session recorded it as unavailable.

## Workflow follow-up

- Run `openspec-verify-change` on the branch, and revise the plan through `openspec-update-change` if needed.
- Sync the deltas into `openspec/specs/` (the new `product-assembly` spec, plus `github-releases`, `shared-launcher` and `container-launcher`), then archive the change.
- Merge `consolidate-hull-monorepo-foundation` into `main` with `--no-ff`, and run `privacy.py check` on `main`.
- Start Phase 2, which moves the six wrappers in as product definitions, from design D15.
- Record the merge and the pending host follow-ups in the shared memory through a `hull-core` commit.
- Push only when the user asks.
