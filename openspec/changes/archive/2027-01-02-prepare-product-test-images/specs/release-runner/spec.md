# Spec Delta

## MODIFIED Requirements

### Requirement: Images built from the tag
Before any entry, the runner SHALL prepare every product's runtime, engine and guard toolchain from the tag through `product-tests.py --build` and record their IDs and logs. Preparation SHALL acquire only absent exact pinned bases, then build with `--pull=never`. A failed reference preparation SHALL run no entry. A failed agent product preparation SHALL skip that product's modes, continue other entries and make the run fail.

#### Scenario: Guard base image missing
- **WHEN** the reference product's pinned guard base is absent and acquiring it fails
- **THEN** the summary names the failed preparation and its log, no entry runs, and the runner exits nonzero

#### Scenario: Images built
- **WHEN** every build succeeds
- **THEN** the summary records the IDs of all three images for every product before the first entry runs

#### Scenario: One product image fails
- **WHEN** the build of `hull-cobalt`'s image fails
- **THEN** the summary names that build and its log, every `hull-cobalt` mode is listed as not run, the other entries run, and the runner exits nonzero

#### Scenario: Product base image missing
- **WHEN** the digest-pinned base of `Containerfile.base` is absent from the host's image store
- **THEN** the first product preparation pulls that exact base by digest before building, and auxiliary preparation acquires only its absent exact pinned bases before `--pull=never` builds

#### Scenario: Agent auxiliary image preparation fails
- **WHEN** preparing the engine or toolchain for `hull-jade` fails
- **THEN** its preparation log identifies the failed role, its modes are listed as not run, other products' entries run and the release run exits nonzero

#### Scenario: Every product reaches its prerequisites
- **WHEN** the full release checklist runs with every preparation successful
- **THEN** every product's runtime, network and qualification preflight finds its resolved runtime, engine and guard toolchain images without manual tagging
