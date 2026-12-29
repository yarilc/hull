# Spec Delta

## ADDED Requirements

### Requirement: Family reserved-path table matches the product definitions
The shared code SHALL list every family product's configuration directory, shared directories, `cache_dirs`, `scratch_dirs` and possible `agent_mounts` destinations. A monorepo test SHALL compare the table with every product definition under `products/`, and fail on a difference, on a product that the table does not list, or on a listed product without a definition.

#### Scenario: Product adds a shared directory
- **WHEN** a product definition's profile gains a shared directory that the table does not list
- **THEN** the test fails, naming the product and the path

#### Scenario: Product adds a cache or scratch directory
- **WHEN** a product definition's profile gains a `cache_dirs` or `scratch_dirs` entry that the table does not list
- **THEN** the test fails, naming the product and the path

#### Scenario: Another product's paths are reserved
- **WHEN** a schema 3 recipe declares a state path overlapping one of another product's configuration, shared, cache or mount paths
- **THEN** the recipe check fails naming the product and that path

#### Scenario: Unlisted product
- **WHEN** a product definition is added without a table entry
- **THEN** the test fails, naming the product and the table

#### Scenario: Table entry without a definition
- **WHEN** the table lists a product that `products/` does not define
- **THEN** the test fails, naming the product

#### Scenario: Former wrapper checkouts present
- **WHEN** checkouts of the former wrapper repositories are present beside the monorepo
- **THEN** the test reads none of them

## REMOVED Requirements

### Requirement: Family reserved-path table
**Reason**: The products are definitions in the monorepo, so the table is compared with `products/` instead of sibling checkouts, and no adoption-pending entry is needed.
**Migration**: "Family reserved-path table matches the product definitions".
