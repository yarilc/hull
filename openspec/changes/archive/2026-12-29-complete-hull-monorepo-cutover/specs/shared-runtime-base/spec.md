# Spec Delta

## MODIFIED Requirements

### Requirement: Base image updates follow explicit maintenance and validation recording
A change of the base digest in `Containerfile.base` SHALL record its outcome in the update's commit message, and its admission table in the next release record under `docs/validation/`. Any local image rebuild or restricted-mode requalification SHALL require explicit maintenance consent (`<PREFIX>_MAINTENANCE=1`).

#### Scenario: Stale image refused until maintenance rebuild

- **WHEN** an operator launches a product whose local image was built from the previous base digest without running a maintenance rebuild
- **THEN** the launcher rejects the stale image based on `build-inputs-hash` and instructs the operator to rebuild under `<PREFIX>_MAINTENANCE=1`

#### Scenario: Validation log records the base digest update

- **WHEN** the base digest update lands in the monorepo
- **THEN** its commit message names the new digest and the checks executed
- **AND** the next release record names the digest in its admission table, with any rebuild or runtime verification deferred to a host with full build and runtime capability
