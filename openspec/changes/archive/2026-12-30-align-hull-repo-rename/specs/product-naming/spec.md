## ADDED Requirements

### Requirement: Monorepo repository name
The family's monorepo repository, its GitHub slug `<owner>/hull`, its `origin` and its workspace checkout SHALL be named `hull`. `hull-core` SHALL name only the reference product. Current-state specs, guides, tool comments and inventory ids SHALL use `hull` or "the monorepo" for the repository. No alias, fallback or redirect in the family's tools SHALL keep `hull-core` as a repository name.

#### Scenario: Published release slug
- **WHEN** the operator verifies the published family release
- **THEN** `python3 -I tools/verify-published-release.py --repo <owner>/hull vX.Y.Z` names the repository
- **AND** the archives keep the product names, such as `hull-core-vX.Y.Z.tar.gz`

#### Scenario: Reference product keeps its name
- **WHEN** `python3 -I tools/assemble.py list` runs in the `hull` checkout
- **THEN** it prints `hull-core` among the seven products
- **AND** `products/hull-core/`, `setup/family-paths.json` and the `HULL_CORE` prefix keep the product name

#### Scenario: Inventory names the repository
- **WHEN** `test_update_check` reads `tools/update-inputs.json`
- **THEN** the products repository is `hull`, and no location names a repository `hull-core`

## MODIFIED Requirements

### Requirement: Family and product names

The family SHALL be named hull (Hardened Unprivileged Landlock Launcher). Its products SHALL be:

- `hull-core`, the reference shell and source of the shared components
- `hull-amber`, the Claude Code wrapper
- `hull-jade`, the Codex wrapper
- `hull-cobalt`, the Antigravity wrapper
- `hull-opal`, the Atlassian Rovo Dev CLI wrapper
- `hull-slate`, the OpenCode wrapper
- `hull-quartz`, the Pi wrapper

#### Scenario: Product list

- **WHEN** an operator lists the family's products
- **THEN** they are `hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz` and `hull-slate`
- **AND** each is defined under `products/<name>/` in the monorepo `hull`

### Requirement: Checkouts are found by location and name
The monorepo's tools SHALL find their own checkout from their own location, whatever its directory is named, and the toolchain kit checkouts beside it by the kit names. A kit's tools SHALL find the monorepo as the sibling directory that the kit's reference copy names.

#### Scenario: Monorepo checkout renamed
- **WHEN** the monorepo checkout's directory is `hull`, or another name such as `hull-core` in an older clone
- **THEN** `tools/assemble.py`, `tools/product-tests.py`, `tools/parity.py` and `tools/update-check.py` work the same under either name

#### Scenario: Kit looks for the monorepo
- **WHEN** a kit's tools need the monorepo checkout
- **THEN** they use the sibling directory that the kit's reference copy names: `hull` from the first `kit-ref-N` tag made after the repository rename, `kit-ref-9`, and `hull-core` while the kit still pins an earlier tag
