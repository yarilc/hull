## MODIFIED Requirements

### Requirement: Diagnostic spike confidentiality

The portable spike tool SHALL use a disposable home and avoid authentication by default. Authenticated probes SHALL require a separate explicit option, and reports SHALL exclude credential values, authorization headers, and response bodies. The tool and its guide SHALL stay maintainer files of the monorepo `hull`, outside `products/hull-opal/` and every product archive.

#### Scenario: Default diagnostic run

- **WHEN** the operator runs the spike tool without authenticated options
- **THEN** it collects version, help, filesystem, process, socket, and network metadata without starting account login

#### Scenario: Authenticated diagnostic run

- **WHEN** the operator explicitly selects authenticated probes
- **THEN** the tool identifies the boundary before login and keeps credentials and sensitive payloads out of its report

#### Scenario: Spike outside the product archive

- **WHEN** `package_release.py --product hull-opal` packages the product
- **THEN** no archive member holds `tools/spike-rovo-dev.sh`, `tools/spike_rovo_dev.py` or `docs/rovo-dev-spike.md`
- **AND** the README links the spike guide at the source revision
