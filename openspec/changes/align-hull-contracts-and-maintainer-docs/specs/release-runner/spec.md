## MODIFIED Requirements

### Requirement: Images built from the tag
Before any entry, the runner SHALL build from the checkout: every product's runtime image, from its assembled tree with `--hull-build` under maintenance; the guard toolchain image from `network/guard-build.Containerfile`; and the engine image from the checklist's preparation command. It SHALL record each image's ID. The guard and engine builds SHALL NOT pull; a product build SHALL pull only an absent exact base. A failed product build SHALL skip only that product's modes.

#### Scenario: Guard base image missing
- **WHEN** the pinned base image of `network/guard-build.Containerfile` is absent and the guard toolchain build fails
- **THEN** the summary names the failed build and its log, no entry runs, and the runner exits nonzero

#### Scenario: Images built
- **WHEN** every build succeeds
- **THEN** the summary records the ID of each image before the first entry runs

#### Scenario: One product image fails
- **WHEN** the build of `hull-cobalt`'s image fails
- **THEN** the summary names that build and its log, every `hull-cobalt` mode is listed as not run, the other entries run, and the runner exits nonzero

#### Scenario: Product base image missing
- **WHEN** the digest-pinned base of `Containerfile.base` is absent from the host's image store
- **THEN** the first product build pulls that exact base by digest before it builds, and the guard toolchain and engine builds still run with `--pull=never`

### Requirement: One archive per run
Each run SHALL write a new log directory and one archive in the home directory. Their names SHALL start with `hull-`, then name the tag, the host and the start time, and SHALL name no product. The run SHALL record the image list before the builds and after the entries, and the image tags around each `--setup-runtime` mode with their difference.

#### Scenario: Second run of the same release
- **WHEN** the operator runs the runner twice for `v1.3.0` on one host
- **THEN** the second run writes a new directory and archive, and the first archive is unchanged
