# Spec Delta

## MODIFIED Requirements

### Requirement: Smoke tests refuse an older Hull
A smoke test of a kit whose recipes use `/hull-cache` or `/hull-scratch` SHALL check, before it uses the toolchain, that the session sets `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, and SHALL otherwise fail with a message that names both variables and points to the README prerequisites. It SHALL then verify that the toolchain's variables carry the recipe's `/hull-cache` and `/hull-scratch` values.

#### Scenario: Session of an older Hull
- **WHEN** an operator runs a smoke test of a kit whose recipes use `/hull-cache` or `/hull-scratch` in a session without `HULL_CACHE_DIR`
- **THEN** the test exits nonzero before running the toolchain, with a message naming both variables and the README prerequisites

#### Scenario: Session of a current Hull
- **WHEN** an operator runs a smoke test of a kit whose recipes use `/hull-cache` or `/hull-scratch` in a session that provides both directories
- **THEN** the test verifies the cache and scratch variables of the toolchain and continues with its offline checks

#### Scenario: Kit without cache or scratch recipe variables
- **WHEN** a kit's recipes declare no `/hull-cache` or `/hull-scratch` paths
- **THEN** its smoke tests are not required to check `HULL_CACHE_DIR` or `HULL_SCRATCH_DIR`
