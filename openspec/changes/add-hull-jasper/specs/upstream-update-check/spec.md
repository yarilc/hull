# Spec Delta

## MODIFIED Requirements

### Requirement: Agent CLI pins live in the product definitions
Each agent CLI input SHALL have its owner location in the monorepo, under `products/<name>/`, in the image fragment or in `.version`. Every other pin of the definition SHALL be a copy, such as the policy's `tested.cli`, a download URL or a policy source. No location SHALL name a former wrapper repository.

#### Scenario: Monorepo checkout alone
- **WHEN** `inventory` runs on the monorepo alone
- **THEN** every agent CLI input has its owner and its definition copies in scope, and the scan of `products/` reports no undeclared pin

#### Scenario: Product fragment with auxiliary runtime pin
- **WHEN** `products/hull-jasper/Containerfile.agent` pins both `MISTRAL_VIBE_VERSION` and `CPYTHON_VERSION`
- **THEN** `mistral-vibe` owns `MISTRAL_VIBE_VERSION` with `products/hull-jasper/agent/policies/default.json` as its copy, `cpython-3.14` owns `CPYTHON_VERSION`, and `inventory --repo hull` reports no gap or differing copy

#### Scenario: Version file of a product
- **WHEN** the scan reads `products/hull-quartz/.version`
- **THEN** the `version-file` pattern applies to it, and the `pi` input's owner location reads it

#### Scenario: Wrapper locations removed
- **WHEN** `test_update_check` reads `tools/update-inputs.json`
- **THEN** no repository or location names one of the six former wrapper repositories
