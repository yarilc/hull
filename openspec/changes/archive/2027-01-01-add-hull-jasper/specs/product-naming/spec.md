# Spec Delta

## MODIFIED Requirements

### Requirement: Family and product names

The family SHALL be named hull (Hardened Unprivileged Landlock Launcher). Its products SHALL be:

- `hull-core`, the reference shell and source of the shared components
- `hull-amber`, the Claude Code wrapper
- `hull-jade`, the Codex wrapper
- `hull-cobalt`, the Antigravity wrapper
- `hull-jasper`, the Mistral Vibe CLI wrapper
- `hull-opal`, the Atlassian Rovo Dev CLI wrapper
- `hull-slate`, the OpenCode wrapper
- `hull-quartz`, the Pi wrapper

#### Scenario: Product list

- **WHEN** an operator lists the family's products
- **THEN** they are `hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-jasper`, `hull-opal`, `hull-quartz` and `hull-slate`
- **AND** each is defined under `products/<name>/` in the monorepo `hull`

### Requirement: Product identifier prefixes

Each product SHALL derive these identifiers from its name:

- environment prefix `HULL_<SUFFIX>`, where the suffix is `CORE`, `AMBER`, `JADE`, `COBALT`, `JASPER`, `OPAL`, `SLATE` or `QUARTZ`
- label namespace `io.<name>`
- images `localhost/<name>`, `localhost/<name>-egress`, `localhost/<name>-guard-toolchain` and `localhost/<name>-engine`
- installation state name `<name>-egress`

#### Scenario: Wrapper settings

- **WHEN** an operator selects the network mode of the Codex wrapper
- **THEN** the variable is `HULL_JADE_NETWORK`, and `CODEX_CONTAINER_NETWORK` has no effect

#### Scenario: Agent image

- **WHEN** hull-amber builds its agent image
- **THEN** the image is `localhost/hull-amber`, not `localhost/claude-code`

#### Scenario: Opal identifiers

- **WHEN** an operator inspects the Rovo Dev wrapper profile
- **THEN** it uses `HULL_OPAL`, `io.hull-opal`, the `localhost/hull-opal` image namespace and the `hull-opal-egress` state name

#### Scenario: Jasper identifiers

- **WHEN** an operator inspects the Mistral Vibe wrapper profile
- **THEN** it uses `HULL_JASPER`, `io.hull-jasper`, the `localhost/hull-jasper` image namespace and the `hull-jasper-egress` state name

### Requirement: Monorepo repository name
The family's monorepo repository, its GitHub slug `<owner>/hull`, its `origin` and its workspace checkout SHALL be named `hull`. `hull-core` SHALL name only the reference product. Current-state specs, guides, tool comments and inventory ids SHALL use `hull` or "the monorepo" for the repository. No alias, fallback or redirect in the family's tools SHALL keep `hull-core` as a repository name.

#### Scenario: Published release slug
- **WHEN** the operator verifies the published family release
- **THEN** `python3 -I tools/verify-published-release.py --repo <owner>/hull vX.Y.Z` names the repository
- **AND** the archives keep the product names, such as `hull-core-vX.Y.Z.tar.gz`

#### Scenario: Reference product keeps its name
- **WHEN** `python3 -I tools/assemble.py list` runs in the `hull` checkout
- **THEN** it prints `hull-core` among the eight products
- **AND** `products/hull-core/`, `setup/family-paths.json` and the `HULL_CORE` prefix keep the product name

#### Scenario: Inventory names the repository
- **WHEN** `test_update_check` reads `tools/update-inputs.json`
- **THEN** the products repository is `hull`, and no location names a repository `hull-core`
