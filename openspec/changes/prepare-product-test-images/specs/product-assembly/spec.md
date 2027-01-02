# Spec Delta

## MODIFIED Requirements

### Requirement: Every product is tested in its product test tree
`tools/product-tests.py` SHALL assemble each selected product, including the reference, into a private test tree with generic tests and its own `tests/products/<name>/` cases. Modules SHALL read that tree as their checkout. `--product all` SHALL select every product. A runner mode SHALL use that product's resolved images and stop before assembly when a required image is missing, printing its `product-tests.py --build` command.

#### Scenario: Host suites of one product
- **WHEN** `python3 -I tools/product-tests.py --product hull-jade` runs
- **THEN** the generic `test_wrapper`, `test_setup_wrapper` and `test_image_pins` modules and `hull-jade`'s own `*_agent.py` cases run against the assembled `hull-jade` tree, and the tool exits nonzero if any of them fails

#### Scenario: Reference product
- **WHEN** `python3 -I tools/product-tests.py --product hull-core` runs
- **THEN** the generic modules run against the assembled `hull-core` tree

#### Scenario: Product cases outside the default run
- **WHEN** `python3 -B tools/parallel_tests.py` runs in the monorepo
- **THEN** it runs no module of `tests/products/`, which runs only in its product's test tree

#### Scenario: Unknown product
- **WHEN** `--product` names no product of `products/`
- **THEN** the tool exits nonzero before assembling anything, naming the product

#### Scenario: Runner mode without the product image
- **WHEN** a runner mode is requested for a product whose image is not built
- **THEN** the tool stops before assembly and prints `python3 -I tools/product-tests.py --product <name> --build`, preserving non-default image overrides

#### Scenario: Prepared tree for a host script
- **WHEN** `python3 -I tools/product-tests.py --product hull-amber --prepare <dir>` runs with an empty `<dir>`
- **THEN** the tool writes `hull-amber`'s test tree there and runs nothing

#### Scenario: Runner staging on a host with restricted mount paths or SELinux
- **WHEN** a product runner mode is requested from a temporary or container-inaccessible checkout
- **THEN** the runner uses a private disposable native test tree at a container-accessible path outside reserved IPC hierarchies
- **AND** explicit test temporary storage is honored for assembly, disposable runner resources are removed, and operator paths and security policies are preserved

## ADDED Requirements

### Requirement: Explicit preparation of all product test images
`--product <name|all> --build` SHALL build the runtime, session engine and guard toolchain for every selected product. It SHALL honor nonempty product image overrides and `HULL_GUARD_TOOLCHAIN`, use the pinned recipes, preserve layer-cache reuse and return nonzero on any failed preparation. Runtime builds SHALL use the product wrapper under maintenance.

#### Scenario: One preparation command
- **WHEN** `python3 -I tools/product-tests.py --product hull-jade --build` succeeds
- **THEN** `localhost/hull-jade:latest`, `localhost/hull-jade-engine:latest` and `localhost/hull-jade-guard-toolchain:development` are available

#### Scenario: Overrides and all products
- **WHEN** `--product all --build` runs with non-default image overrides
- **THEN** every selected product is prepared at its resolved names, shared layers remain cacheable, and a shared toolchain override is usable by every selected product

#### Scenario: Build failure
- **WHEN** any runtime or auxiliary image preparation fails
- **THEN** the command identifies the failed product and image role and exits nonzero, while attempting preparation of the remaining products

### Requirement: Pinned bases and opted-in build CA
Explicit test-image preparation SHALL acquire only absent exact pinned bases, validate native images and build with `--pull=never`. Opted-in host CA trust SHALL use a private staged `build-ca` secret for package-fetching recipes, with cleanup on success and failure. With trust disabled, preparation SHALL pass no host CA secret.

#### Scenario: Cold image store
- **WHEN** an exact pinned auxiliary base is absent during `--build`
- **THEN** preparation acquires that exact base before building and propagates an acquisition failure

#### Scenario: CA selection
- **WHEN** a product enables host CA trust and selects a readable custom bundle
- **THEN** runtime and guard toolchain package fetches use that bundle as a build secret and the operator's bundle is preserved

### Requirement: Mode prerequisites checked before assembly
A runner mode SHALL check every required image for every selected product before assembly or execution, without preparing images. All modes require the runtime. `runtime`, `network` and `qualification` also require engine and toolchain. `guard` and `guard-idle` also require toolchain. Other modes require only runtime. Missing-image output SHALL name every missing image and give one shell-safe preparation command per affected product with its image overrides.

#### Scenario: Missing auxiliary images
- **WHEN** the runtime exists but engine and toolchain are absent for `--mode runtime`
- **THEN** both missing names and the single product preparation command are printed, no tree is assembled and no test runs

#### Scenario: Mode requiring only runtime
- **WHEN** `--mode wrapper` runs with a runtime image present and auxiliary images absent
- **THEN** the prerequisite check permits the runner

#### Scenario: All products checked
- **WHEN** multiple products lack different prerequisites in `--product all --mode network`
- **THEN** the diagnostic includes every missing prerequisite for every product before any product tree is assembled

### Requirement: Test runner receives image overrides
`tests/run-runtime.sh` SHALL pass a nonempty product engine image override into the runner container. It SHALL pass the resolved guard toolchain selection in every mode that consumes it, including `runtime`, `qualification` and `network`. Guard modes SHALL retain immutable toolchain identity resolution and their existing opt-in flags.

#### Scenario: Runtime and network overrides
- **WHEN** engine and toolchain overrides select prepared images for runtime or network tests
- **THEN** the runner container receives both overrides and its shared and product-specific cases use those images

#### Scenario: Guard idle mode
- **WHEN** `guard-idle` runs with a toolchain override
- **THEN** the runner receives the inspected toolchain identity, `HULL_GUARD_TESTS=1` and `HULL_IDLE_TESTS=1`
