# Design

## Context

The current `run_build()` in `tools/product-tests.py` runs only the wrapper's build operation. `main()` checks only the runtime before creating work directories. `run-runtime.sh` resolves the runtime from the profile but forwards neither the product engine override nor the guard toolchain outside guard modes.

`setup/setup.py::build_image()` already acquires absent exact pinned bases, validates native architecture, stages an opted-in CA secret with SELinux handling and builds the engine and toolchain with a product label. The engine context is `launcher/engine/`, whose recipe copies its entry points and configuration. The toolchain context is `network/`, whose recipe fetches packages using an optional `build-ca` secret. `network/build-guard.sh` compiles a binary using an existing toolchain image.

The release runner consumes `select-tests.py --full --checklist`. That checklist lists all product runtimes but only the reference toolchain and engine preparation. Its existing guard/engine builds use `--pull=never` without prior acquisition. See the proposal for motivation and the delta specs for the changed contracts.

## Goals / Non-Goals

The implementation provides a single explicit preparation operation, consistent image resolution and complete mode preflight. Existing disposable fixture builds and setup acceptance builds remain part of the suites they exercise. The no-implicit-build guarantee applies to preparing runner prerequisites before launching those suites. Full fixture prerequisites such as proxy bases, sample library images and systemd samples retain their existing handling.

## Decisions

### D1. Resolve the three images from each product profile

Keep resolution in `product-tests.py` and derive defaults from `images.agent`, `images.engine` and `images.toolchain`, appending `latest`, `latest` and `development`. Nonempty `<P>_IMAGE`, `<P>_ENGINE_IMAGE` and `HULL_GUARD_TOOLCHAIN` override those defaults. Empty values select defaults consistently with shell expansion. Resolve once per product and reuse those names for preparation, preflight and diagnostics.

Use a small explicit mapping for all `RUNNER_MODES`. Preflight applies to the complete mode even with `-k`, so preparation remains predictable for filtered runs.

| Mode | Required prepared roles | Evidence in current tests |
| --- | --- | --- |
| runtime | agent, engine, toolchain | `test_runtime.py` imports `SessionEngineTests` for every assembled tree. `engine_runtime_cases.py` checks the engine and compiles the egress guard at its `egress_installation()` path. Product runtime cases add image checks. |
| wrapper | agent | Runner image hosts synthetic launcher and wrapper tests. |
| setup | agent | `test_setup.py` uses synthetic setup/PTY fixtures. |
| setup-runtime | agent | Shared and product setup acceptance prepares release-owned auxiliary images itself. Slate and Quartz optionally reuse a prepared engine through their shim. Absence of that reusable engine currently falls back to setup preparation. |
| qualification | agent, engine, toolchain | `QualificationRuntime.setUpClass()` compiles a guard. Its `setUp()` includes the engine qualification when the engine image is present. Require it for the complete mode so a missing engine cannot silently reduce gate coverage. |
| network-feasibility | agent | `test_network_feasibility.py` starts topology processes from the runtime. |
| network | agent, engine, toolchain | Shared and product network cases compile the guard, use engine images and build disposable proxy/provider fixtures. |
| network-policy | agent | Policy cases use synthetic local fixtures hosted by the runner. |
| mux | agent | Multiplexer component tests run in the runtime image. |
| guard | agent, toolchain | `test_guard.py` runs with the selected toolchain and guard opt-in. |
| guard-idle | agent, toolchain | The guard suite's idle-resume selection retains its opt-in flags. |

Qualification's required engine is a deliberate coverage tightening of its existing optional branch. Setup-runtime auxiliary reuse remains optional because it tests setup's own preparation. The monorepo's shared `test_runtime.py` remains in every test tree, including Jasper, whose own runtime module adds its agent-specific checks without importing shared classes again.

### D2. Prepare runtime and auxiliary images through existing build behavior

For each selected product, assemble its test tree and run `./<wrapper> --hull-build` with `<P>_NETWORK=unrestricted` and `<P>_MAINTENANCE=1`. Preserve product image, trust and CA overrides and wrapper build arguments/hash labels.

Use the assembled product's `setup/setup.py::build_image()` for each auxiliary build in a fresh Python subprocess, loading that tree's setup module by its absolute path. Its profile and sibling imports then belong to that product. This avoids module cache contamination between products. A short subprocess invocation can pass the recipe, resolved tag, CA choice and root explicitly without adding a user-facing setup command. It must invoke only the image helper, with no wizard or installation operations.

Build the engine with recipe `<tree>/launcher/engine/Containerfile` and context `<tree>/launcher/engine`. Build the toolchain with recipe `<tree>/network/guard-build.Containerfile` and context `<tree>/network`. Reuse the helper's exact-base acquisition, native validation, `--pull=never`, `--label io.hull.product=<name>`, `--tag`, `--file` and recipe-parent context behavior. The engine recipe performs no package fetch and needs no CA secret. The toolchain receives a private staged `--secret id=build-ca,src=<path>` only when product host trust is enabled. Resolve custom `<P>_CA_BUNDLE`, otherwise the existing default CA selection, with invalid trust or unreadable opted-in bundles producing an actionable failure. Reuse setup's private staging and SELinux labeling without changing operator files.

Keep normal layer caching across all selected products. Do not pass `--no-cache` or prune between builds. Product labels allow separate product image identities while sharing filesystem layers. If several products select the same toolchain override tag, successive successful preparations may replace its product label while keeping the same shared recipe layers usable. Avoid deduplication keyed only by tag when CA choices or build inputs differ.

A failed role ends preparation for that product with a role-specific diagnostic. Continue other selected products and return a nonzero aggregate result. Verify each successfully prepared tag exists, including auxiliary helper validation, before recording success. Cleanup temporary CA material and assembled disposable state on every exit path.

### D3. Check all selected products before assembly

Validate the mode, resolve required images for every product, and collect every missing role using existing bounded `podman image exists` behavior. Do this before `work_directory()` and `prepare_tree()`. Failure performs no prerequisite build, pull or tag, starts no runner and creates no test tree. Successful preflight proceeds through the existing assembly and runner entry points.

Print product, role and image for each absence, followed by one preparation command per affected product. Construct the command with shell-safe quoting, including non-default `<P>_IMAGE`, `<P>_ENGINE_IMAGE` and `HULL_GUARD_TOOLCHAIN` environment assignments, then `python3 -I tools/product-tests.py --product <name> --build`. Preserve nonempty explicit overrides through the environment and avoid interpolating an unquoted image value. Tests must cover spaces and shell metacharacters by parsing the displayed command into arguments. Explain that the command runs from the monorepo root.

### D4. Forward image overrides into the runner

Add the nonempty product engine image override to the runner environment array. Forward the resolved toolchain for runtime, qualification and network as well as guard modes. For guard and guard-idle, preserve inspection to an immutable ID and all existing flags and selection arguments. Keep one effective `HULL_GUARD_TOOLCHAIN` assignment in the final container command. The forwarding must reach both shared engine/network modules and product overlays through `os.environ`.

### D5. Use product preparation in the release runner

Replace release-specific wrapper, guard and engine build execution with one `python3 -I tools/product-tests.py --product <name> --build` per profile-derived product. Keep the existing checklist image and prepare entry names as descriptors, mode names and entry execution order. Fulfill those build descriptors through product preparation, avoiding a second execution of the old reference engine command or guard build. Keep the full set of builds even with `--only`.

Move `HULL_TEST_TMPDIR` export before preparation to keep all temporary trees within the run's private storage. Eliminate release-only `--prepare` and wrapper dispatch if they become unused. Write one preparation log per product, then inspect and record its three resolved image IDs using the same profile/override resolution as product-tests. Reference preparation failure stops entries. Agent preparation failure skips only that product's modes, continues other entries and makes the aggregate fail. All successful product image IDs are recorded before entries begin.

This intentionally updates the release-runner spec's former auxiliary no-pull rule. Explicit release preparation now uses setup's absent-exact-base acquisition followed by `--pull=never`, as the runtime already does. Update script help, comments and host stubs that assert the old commands or log inventory.

Keep `select-tests.py`'s established checklist format and names. Update `test-areas.json` prerequisite hints to include the runtime toolchain, and ensure modes that consume engine images select the existing engine preparation descriptor where needed. A prerequisite-only map adjustment must preserve the selector's default, tag and full-tier mode coverage. Extend `test_areas` to catch drift between the product mode requirements and preparation hints. Avoid a new checklist kind or duplicated per-product command dispatch.

## Risks / Trade-offs

- Qualification now requires its engine image for complete coverage. Cover missing-engine diagnostics explicitly and document the requirement.
- Auxiliary preparation can fetch pinned bases and the toolchain recipe can fetch packages. Keep acquisition confined to explicit `--build` and cover both warm-store and failed-acquisition paths.
- Remote engines and SELinux constrain CA staging paths. Reuse the established setup helper and preserve host absolute paths and selected-file-only secrets.
- A test fixture can still build disposable images after a successful preflight. Document the preparation boundary and record unavailable external fixture bases through existing validation rules.
- Release stubs currently accept modes regardless of image availability. Make their image store stateful so a missing agent engine/toolchain is a regression the release tests detect.

## Migration Plan

Land product preparation and forwarding together with release delegation and its tests. Update the four requested documents and changelog in the same unit. Existing `--build` invocations gain auxiliary preparation. Existing host and `--prepare` workflows retain their entry points. Rollback reverts the unit's source changes together, leaving locally prepared image tags available for normal image management.
