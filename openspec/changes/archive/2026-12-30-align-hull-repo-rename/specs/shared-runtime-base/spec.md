## RENAMED Requirements

- FROM: `### Requirement: Hull repositories share one digest-pinned runtime base`
- TO: `### Requirement: Hull products share one digest-pinned runtime base`

## MODIFIED Requirements

### Requirement: Hull products share one digest-pinned runtime base

`Containerfile.base` in the monorepo `hull` SHALL pin its `FROM` line to a registry digest of `docker.io/library/node:24-bookworm-slim`. The image of every product (`hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz` and `hull-slate`) SHALL start from that line through assembly. Floating tags without a `@sha256:` digest SHALL NOT be used.

#### Scenario: Family-wide base digest alignment

- **WHEN** an operator inspects `Containerfile.base` and the `Containerfile` of every assembled product tree
- **THEN** every product `Containerfile` declares the same `FROM docker.io/library/node:24-bookworm-slim@sha256:<digest>` line as `Containerfile.base`
- **AND** after a base update no assembled product tree retains the previous digest in its `Containerfile`

#### Scenario: Unpinned base image rejected

- **WHEN** `Containerfile.base` references `docker.io/library/node:24-bookworm-slim` without a `@sha256:` digest
- **THEN** the monorepo's image-pin unit tests fail
