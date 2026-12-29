# Proposal

## Why

Phase 2 (`import-hull-wrappers-into-monorepo`, merged at `b8e149b`) made
`hull-core` assemble, test and package all seven products. Releases, smoke
records, the root product copy, propagation, spec alignment and a heavy
record process still assume seven repositories, so each change and each
release is paid for seven times. Phase 3 completes the cutover. One checkout
releases the whole family, and the per-repository machinery is retired. The
operator can then rename `hull-core` to `hull` on GitHub and archive the six
wrapper repositories.

## What Changes

- **BREAKING** One family release from the monorepo:
  - one `VERSION` and one `CHANGELOG.md`, whose product-specific entries name
    their product;
  - one GitHub Release `Hull vX.Y.Z` holding the 14 archives
    `hull-<name>-vX.Y.Z.{tar.gz,zip}`, one sorted `SHA256SUMS` and their
    attestations.

  `release.yml` checks the tag and the smoke record, then packages
  `--product all` and self-checks every pair. It writes notes with the
  pinned components of each product and publishes. The repository slug comes
  from the workflow context, never from a written name. The six wrapper
  repositories stop releasing.
- `tools/verify-published-release.py` verifies the single family release:
  - every pair that `tools/assemble.py list` names, with attestations against
    the repository's own `release.yml`;
  - the canonical slug resolved from `origin`, so that a rename is handled.

  `--kit` keeps its contract.
- **BREAKING** `release-smoke.json` schema 2 records, for each product and
  architecture, the `functional_sha256` of the archive that was smoke-tested.
  A run stays valid across releases while that digest is unchanged, so a
  release re-smokes only the products whose payload changed:
  - `--check-smoke vX.Y.Z` refuses a product that is missing, stale or not
    passing;
  - `--report-smoke` prints readiness per product and never fails CI;
  - the new helpers `tools/smoke-candidate.sh` (Linux, macOS) and
    `tools/smoke-candidate.ps1` (Windows PowerShell 5.1 and 7) package or
    take candidates, guide the operator through each product's checks and
    update the record deterministically.

  The v1 record is replaced by an empty schema 2 record. Every product is
  then pending for `v1.3.0`.
- The root product copy goes:
  - removed: `hull-core.sh`, `hull-core.ps1`, `Containerfile`,
    `.containerignore`, `agent/`, `help/`, the root rendered guides,
    `tools/assemble.py sync-root` and the root comparison;
  - the entry scripts come from the shared `entry/hull.sh` and
    `entry/hull.ps1`, which assembly materializes as `<name>.sh` and
    `<name>.ps1`;
  - the root `README.md` becomes the monorepo landing page.

  `launcher/`, `network/`, `setup/` and `setup/family-paths.json` stay at the
  root.
- The test harness runs the ordinary root suite against the reference
  product, assembled into private storage. `tools/product-tests.py` covers all
  seven products, `hull-core` included. Host scripts take a product tree:
  - `tools/release-run.sh`, `tools/mirror-validate.{sh,ps1}`,
    `tools/windows-validate.ps1`;
  - `tests/smoke-macos.sh`, `tests/smoke-windows.ps1`.

  `tools/release-run.sh` runs at the `vX.Y.Z` tag.
- Retire the propagation machinery:
  - `tools/propagate.py` and `tests/test_propagate.py`;
  - `tools/adoption-run.sh` and `tests/test_adoption_run.py`;
  - `tests/spec_alignment.py` and `tools/spec-classes.json`.

  `tools/parity.py` keeps only the family workspace block. `tools/update-inputs.json`
  tracks the monorepo and the eleven kits, without wrapper copies, and finds
  the monorepo by the tool's own location. `tools/test-areas.json` and
  `tools/legacy-names.py` drop the retired paths.
- Archive validation records:
  - the move: `docs/validation.md` and `docs/validation/hull-*.md` go to
    `docs/validation/archive/`;
  - the policy, in a new `docs/validation/README.md`: release records
    `docs/validation/vX.Y.md` hold release evidence, real-host runs and
    update-check admission tables, and routine changes keep their
    verification in their own change directory or commit, with no
    record-only commits after CI;
  - `docs/validation/v1.3.md` collects the pending host follow-ups.
- Slim the process documents. `docs/propagation.md` keeps publication
  privacy, toolchain kits and the update admission policy, and the release
  procedure moves to `docs/release-cycles.md`. `AGENTS.md` is rewritten
  outside the family workspace block, whose text stays byte-identical. Also
  updated:
  - `docs/network-contract.md`, without the parity table and wrapper
    checklist;
  - `docs/launcher-contract.md` and `docs/launcher-test-map.md`.
- Compact the shared memory:
  - `status.md` down to a current-state summary;
  - `open-items.md` and `working-practices.md` updated to the monorepo.

## Capabilities

### New Capabilities

- `shared-test-harness`: how the shared and generic tests take the product
  under test, the fixture profiles, the shared runtime cases and the provider
  lifecycle. The still-valid test rules of `reference-propagation` move here,
  with monorepo wording.

### Modified Capabilities

- `reference-propagation`, `wrapper-spec-alignment`,
  `reference-release-adoption` and `adoption-runner`: retired. Every
  requirement is removed and the change sets `retire_capabilities: true`.
- `family-alignment`: only the family workspace block and `CLAUDE.md`
  remain, across the monorepo, the kits and the workspace root.
- `release-cycles`: one family candidate and release, the unified changelog,
  release records under `docs/validation/`, and host runs at the release tag.
- `change-validation`: a change keeps its verification in its own
  directory; the guidelines section exists once.
- `family-product-release`: one release, one tag, one verified family
  release.
- `github-releases`:
  - the family version, release workflow and hygiene;
  - payload-hash smoke records and their helpers;
  - packaging every product from its definition;
  - repository-only `docs/validation/`;
  - monorepo CI.
- `release-runner`: the runner takes `vX.Y.Z` and runs every product.
- `product-assembly`:
  - shared entry scripts;
  - no root product copy, and the landing page;
  - every product in its test tree;
  - the validation records index.
- `family-workspace`: the block is carried by the monorepo and the kits; the
  history rule no longer names propagation.
- `upstream-update-check` and `upstream-update-admission`: monorepo plus kits,
  rename-safe discovery, records in release records.
- `test-selection`: product checks for all seven products, the block-only
  guideline check, product runner modes in the checklist.
- `product-naming`: names without wrapper repositories, release tags after
  the cutover, the legacy check without parity tables.
- `shared-launcher`: shared entry scripts, the Windows shim and the macOS
  launcher, which assembly copies into every product, and the shared tests.
- `network-egress`: the shared-component identifier scan takes every product
  definition's identifiers without sibling checkouts, and the network
  contract keeps no per-repository parity table.
- `shared-runtime-base`: base digest updates recorded in release records.
- `toolchain-state`: the family table matches the product definitions.
- `mirror-validation`: the validators take a product tree.

## Impact

- Repository: only `hull-core`. The six wrappers and eleven kits stay
  unchanged. The family workspace block keeps its text until a post-rename
  sync.
- Code:
  - `.github/workflows/{ci,release}.yml`;
  - `.github/scripts/package_release.py` (not `privacy.py`, which stays
    byte-identical to the kit copy);
  - `tools/` assembly, rendering, tests, runner, validators, update check,
    parity, test map and legacy names;
  - `tests/` and the new smoke helpers.
- Documents: `README.md`, `AGENTS.md`, the `docs/` process guides and
  contracts, `docs/validation/`, `CHANGELOG.md`, `release-smoke.json` and the
  shared memory.
- Images: every product's functional digest and build inputs change, so
  local images need a maintenance rebuild and every product needs a new smoke
  run before `v1.3.0`.
- Operators and follow-up:
  - renaming the GitHub repository and updating `origin`;
  - archiving the wrapper repositories;
  - the post-rename block sync and kit adoption;
  - smoke and host runs for `v1.3.0`;
  - the Windows PowerShell 5.1 checks.
