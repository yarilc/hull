# Proposal

## Why

`product-tests.py --build` prepares only a runtime image, while runtime and network suites also consume a product-specific session engine and guard toolchain. The missing prerequisites produce late failures or skipped coverage, and the release runner currently prepares auxiliary images only for the reference product.

## What Changes

- Make one explicit `--product <name|all> --build` operation prepare each selected product's runtime, engine and guard toolchain with its resolved image overrides, pinned bases and normal layer caching.
- Check the complete prerequisite set for each runner mode across all selected products before assembly or execution. Report every missing image with a shell-safe, single preparation command per affected product.
- Forward engine and guard toolchain overrides into the test runner container, including runtime, network and qualification cases.
- Have the release runner use the same product preparation operation for every product and record all image identities. Admit pulls of absent exact pinned auxiliary bases during this explicit preparation, matching setup's build policy.
- Cover preparation failures, mode prerequisites, override forwarding, release orchestration and cache-preserving arguments with host unit tests, then update contributor documentation and the unreleased changelog.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `product-assembly` — complete explicit test-image preparation and mode-specific preflight in assembled product test workflows.
- `release-runner` — prepare and record all three images for every product using the shared preparation entry point.

## Impact

Primary code is `tools/product-tests.py`, `tests/run-runtime.sh` and `tools/release-run.sh`. Supporting changes cover `tools/test-areas.json`, `tools/select-tests.py` only if required for coherent prerequisite output, and their host tests. Existing setup build/CA logic is reused from an assembled product context where practical. Documentation changes affect `docs/templates/setup.md.tmpl`, `docs/validation/README.md`, `docs/launcher-test-map.md` and `CHANGELOG.md`. Image pins and product definitions remain inputs to the existing assembly process.
