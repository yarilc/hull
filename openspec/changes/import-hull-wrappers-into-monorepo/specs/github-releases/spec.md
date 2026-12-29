# Spec Delta

## ADDED Requirements

### Requirement: Validation records are repository-only
The packager SHALL treat `docs/validation.md` and every `docs/validation/<name>.md` as repository-only material, with one rule that names no product. An archived link to one of them SHALL become an HTTPS source link at the build's commit, and no archive SHALL hold them.

#### Scenario: Agent guide links its product record
- **WHEN** `--product hull-opal` packages a guide that links `validation/hull-opal.md`
- **THEN** the archived link names `docs/validation/hull-opal.md` at the source revision, and the archive holds no file under `docs/validation/`

#### Scenario: Missing record
- **WHEN** an archived link names a `docs/validation/<name>.md` that the source revision lacks
- **THEN** packaging exits unsuccessfully and names the referring document and the destination

### Requirement: Continuous integration covers every product
In a checkout with `tools/assemble.py` and `tools/product-tests.py`, the shared CI workflow SHALL also, for every listed product:
- check the assembly;
- run ShellCheck at warning level on each generated `agent/launcher.sh`;
- run each agent product's test-tree host suites;
- package `--product all` and verify its `SHA256SUMS` and archives, expecting two archives for each listed product.

In other checkouts these steps SHALL be skipped. The workflow SHALL name no product.

#### Scenario: Reference CI with seven products
- **WHEN** CI runs in `hull-core` with seven product definitions
- **THEN** it assembles and checks all seven, runs ShellCheck on their seven generated launcher parts, runs the six agent test trees, and verifies 14 archives and a `SHA256SUMS` of 14 sorted lines

#### Scenario: Wrapper checkout
- **WHEN** CI runs in a wrapper checkout that has no `tools/product-tests.py`
- **THEN** the product steps are skipped and the other steps run unchanged

#### Scenario: Workflow stays agent-neutral
- **WHEN** the shared identifier scan reads `.github/workflows/ci.yml`
- **THEN** it finds no product name and no agent identifier, because the workflow reads the product list from `tools/assemble.py list`
