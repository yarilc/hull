## MODIFIED Requirements

### Requirement: Pinned inputs change only to admitted releases
A pinned upstream input SHALL change only to a release that this policy admits at an update check. Pinned upstream inputs are the versions, digests, checksums and lock entries by which the monorepo `hull`, one of its product definitions or a toolchain kit selects third-party software, such as agent CLIs, images, kit components, locked packages and GitHub Actions. Keeping the current pin SHALL be allowed unless a requirement of this policy forces a move.

#### Scenario: Newer releases, none admitted
- **WHEN** a check finds newer releases of an input and admits none of them
- **THEN** the pin stays
- **AND** the record states when the next candidate can become admissible

#### Scenario: Every kind of input
- **WHEN** a maintainer updates a pinned GitHub Action, a package of a lock file or a kit's image digest
- **THEN** the same conditions apply as for an agent CLI

#### Scenario: Agent CLI of a product definition
- **WHEN** a maintainer updates the agent CLI pinned in `products/hull-amber/Containerfile.agent` of the monorepo
- **THEN** the same conditions apply as for every other input of the monorepo and the kits
