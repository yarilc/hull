# Spec Delta

## ADDED Requirements

### Requirement: Product areas select their product check
`tools/test-areas.json` SHALL map each agent product's `products/<name>/` and `tests/products/<name>/` to the check that runs that product's test tree. It SHALL map the generic end-to-end modules, `tools/product-tests.py` and the shared test helpers that the trees copy to the checks of every agent product. A product's records in `docs/validation/` SHALL select no test.

#### Scenario: One product changes
- **WHEN** a change touches only `products/hull-jade/agent/hooks.sh`
- **THEN** the selector prints the `hull-jade` product check with the assembly, render and static product checks, and no other product's check

#### Scenario: Generic module changes
- **WHEN** a change touches `tests/test_setup_wrapper.py`
- **THEN** the selector prints the reference's own checks and the check of every agent product

#### Scenario: New product file not mapped
- **WHEN** a change adds a file under `tests/products/` or `products/` that no area pattern covers
- **THEN** `tests/test_areas.py` fails and names the file
