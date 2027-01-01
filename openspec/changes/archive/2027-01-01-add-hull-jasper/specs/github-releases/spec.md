# Spec Delta

## MODIFIED Requirements

### Requirement: Packaging every product from its definition
In the monorepo, the packager SHALL accept `--product <name|all>` with `--output-dir` and assemble each selected product into private staging. It SHALL apply the payload, link, import, privacy and determinism rules to each product. It SHALL write both archives of each product and one `SHA256SUMS` listing all of them, sorted. Without `--product`, it SHALL work only on a product tree given with `--root`.

#### Scenario: Every product packaged at once
- **WHEN** `--product all` runs in the monorepo with eight product definitions
- **THEN** the output directory holds 16 archives and one `SHA256SUMS` with their 16 lines sorted by file name
- **AND** each archive holds only its own product's files under `<name>-vX.Y.Z/`

#### Scenario: Monorepo without a product option
- **WHEN** `--output-dir` or `--functional-hash` runs without `--product` in a checkout that holds product definitions
- **THEN** the packager names `--product`, exits nonzero and writes nothing

#### Scenario: Product mode errors
- **WHEN** `--product` names an unknown product, or is combined with an option other than `--root`, `--output-dir`, `--tag`, `--source-repository`, `--source-revision` and `--functional-hash`
- **THEN** the packager exits nonzero before writing anything and names the cause

### Requirement: Continuous integration covers every product of the monorepo
The monorepo's CI SHALL, for every product that `tools/assemble.py list` prints, check the assembly, run ShellCheck at warning level on its generated `agent/launcher.sh` and run its test-tree host suites. It SHALL package `--product all` and verify its `SHA256SUMS` and archives, expecting two archives per product. The workflow SHALL name no product.

#### Scenario: CI with seven products
- **WHEN** CI runs with seven product definitions
- **THEN** it assembles and checks all seven, runs ShellCheck on their seven generated launcher parts, runs the seven test trees, and verifies 14 archives and a `SHA256SUMS` of 14 sorted lines

#### Scenario: CI with eight products
- **WHEN** CI runs with eight product definitions
- **THEN** it assembles and checks all eight, runs ShellCheck on their eight generated launcher parts, runs the eight test trees, and verifies 16 archives and a `SHA256SUMS` of 16 sorted lines

#### Scenario: Workflow stays agent-neutral
- **WHEN** the shared identifier scan reads `.github/workflows/ci.yml`
- **THEN** it finds no product name and no agent identifier, because the workflow reads the product list from `tools/assemble.py list`
