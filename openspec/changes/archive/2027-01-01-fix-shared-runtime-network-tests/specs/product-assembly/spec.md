# Spec Delta

## MODIFIED Requirements

### Requirement: Every product is tested in its product test tree
`tools/product-tests.py` SHALL assemble each selected product, the reference included, into a private test tree. It SHALL add the generic end-to-end modules and the product's own cases from `tests/products/<name>/`, and run them there, so that every module reads the tree as its checkout. `--product all` SHALL select every product. A runner mode SHALL use the product's own image, and SHALL stop naming the build command when the image is missing.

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
- **THEN** the tool stops before running tests and prints the product's `--hull-build` command

#### Scenario: Prepared tree for a host script
- **WHEN** `python3 -I tools/product-tests.py --product hull-amber --prepare <dir>` runs with an empty `<dir>`
- **THEN** the tool writes `hull-amber`'s test tree there and runs nothing

#### Scenario: Runner staging on a host with restricted mount paths or SELinux
- **WHEN** a product runner mode is requested from a temporary or container-inaccessible checkout
- **THEN** the runner uses a private disposable native test tree at a container-accessible path outside reserved IPC hierarchies
- **AND** explicit test temporary storage is honored for assembly, disposable runner resources are removed, and operator paths and security policies are preserved
