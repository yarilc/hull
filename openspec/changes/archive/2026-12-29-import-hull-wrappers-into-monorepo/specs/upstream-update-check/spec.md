# Spec Delta

## ADDED Requirements

### Requirement: Product definitions own the agent CLI pins
Each agent CLI input SHALL have its owner location in `hull-core`, under `products/<name>/`, in the image fragment or in `.version`. Every other pin of the definition SHALL be a copy, such as the policy's `tested.cli`, a download URL or a policy source. While a wrapper repository remains, its locations of that input SHALL stay declared as copies, so that a pin changed in only one repository is reported.

#### Scenario: Pin changed only in a wrapper
- **WHEN** `hull-slate`'s `Containerfile` names another `OPENCODE_VERSION` than `products/hull-slate/Containerfile.agent`
- **THEN** `inventory` reports the wrapper copy with both pins and evaluates the owner's pin in `hull-core`

#### Scenario: Standalone reference checkout
- **WHEN** `inventory` runs on `hull-core` alone
- **THEN** every agent CLI input has its owner and its definition copies in scope, and the scan of `products/` reports no undeclared pin

#### Scenario: Version file of a product
- **WHEN** the scan reads `products/hull-quartz/.version`
- **THEN** the `version-file` pattern applies to it, and the `pi` input's owner location reads it
