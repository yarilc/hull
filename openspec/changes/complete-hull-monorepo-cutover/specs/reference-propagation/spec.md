# Spec Delta

## REMOVED Requirements

### Requirement: Documented propagation procedure
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Verified adoption preconditions
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Exact propagation within the adopted scope
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Current-state references only
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Verification checklist after adoption
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Reference runs the adoption suites before tagging
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: The reference repository is agent-neutral
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: Shared files stay free of agent identifiers under `product-naming` "Identifier scan coverage"; tags follow `product-naming` "Release tags after the monorepo cutover".

### Requirement: Shared mechanics tests use a fixed fixture profile
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `shared-test-harness` "Shared mechanics tests use the fixture profiles".

### Requirement: Shared suite validates the real profile
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `shared-test-harness` "Product profile checks".

### Requirement: Parity table names the reference
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `docs/network-contract.md` holds no parity table.

### Requirement: Shared tests do not read wrapper variable names
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `shared-test-harness` "Shared tests do not read product variable names".

### Requirement: Shared tests run the real image with its own profile
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `shared-test-harness` "Shared tests run the product image with its own profile".

### Requirement: Reference runs provider sessions through the fixture agent's launcher
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `shared-test-harness` "Provider sessions run through the fixture agent's launcher".

### Requirement: Reference covers the shared provider lifecycle
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `shared-test-harness` "Shared provider lifecycle cases".

### Requirement: Runtime test installations hold every qualified file
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `shared-test-harness` "Runtime test installations hold every qualified file".

### Requirement: Network contract references
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `docs/network-contract.md` is one family contract in the monorepo, and packaging checks its links (`github-releases`).

### Requirement: Unreadable parity table is refused
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `docs/network-contract.md` holds no parity table.

### Requirement: Checklist of an adopted target
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Review warnings for listed shared files
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Reference changes of the range
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Adoption validation perimeter
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Release hosts verify a tag after it is created
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `release-cycles` "Host runs follow the release tag" and `release-runner`.

### Requirement: Report separates the follow-up after closure
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `change-validation` "Follow-up after closure".

### Requirement: Templated user documentation rendering
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `product-assembly` "Templates render without unresolved placeholders" and "Setup guide rendered for every product"; titles and notices follow `product-naming` "Product titles and non-affiliation notice".

### Requirement: Legacy-name check
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `product-naming` "Legacy-name check".

### Requirement: Checklist commands by changed component
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: The selector prints the checks of every product (`test-selection`).

### Requirement: Checklist runs the target's own unit modules for changed shared files
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: The selector prints the checks of every product (`test-selection`).

### Requirement: Adopted manifest names the reference
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Propagation rollback and mode-only diff preservation
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Propagate shared GitHub workflows and release packager
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: Toolchain kits keep receiving their shared files through `kit-ref-N` tags (`toolchain-releases` "Shared kit files as a reference copy").

### Requirement: Each shared change is tagged when it merges
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: Changes reach `main` in the continuous cycle, and releases are tagged `vX.Y.Z` (`release-cycles`).

### Requirement: Adoptions are maintenance updates
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Applied run writes the requirement manifest
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Plan lists the requirement work
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: A new tag leaves the wrappers no older requirement work
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: `tools/assemble.py` copies the shared files into every product tree (`product-assembly`), and `tools/propagate.py` is removed.

### Requirement: Shared session engine runtime cases
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `shared-test-harness` "Shared session engine runtime cases".

### Requirement: Plan names the engine case migration
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: every product test tree imports the shared session engine cases (`shared-test-harness`).

### Requirement: Runtime case map
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: every product test tree imports the shared runtime cases (`shared-test-harness`).

### Requirement: Shared common runtime cases
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: `shared-test-harness` "Shared common runtime cases".

### Requirement: Plan names the common runtime case migration
**Reason**: The monorepo assembles every product from `products/` and the shared directories, so nothing is propagated to wrapper repositories and no `hull-ref-N` tag is adopted.
**Migration**: None: every product test tree imports the shared common runtime cases (`shared-test-harness`).
