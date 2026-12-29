# Spec Delta

## ADDED Requirements

### Requirement: Profile-driven delta validation of every product
`tools/mirror-validate.sh` and `tools/mirror-validate.ps1` SHALL take a product tree, assembled or extracted from a release archive, read its `agent/profile.json` and run the dependency mirror delta matrix against it. When `native.command` is not `bash`, session commands SHALL pass `--hull-shell` before `-c`. Given the monorepo checkout, they SHALL refuse it and name the command that assembles a product.

#### Scenario: Reference product tree
- **WHEN** the operator runs either validator against an assembled or extracted `hull-core` tree
- **THEN** the validator derives the product name, environment prefix, and direct shell invocation without `--hull-shell`

#### Scenario: Agent product tree
- **WHEN** the operator runs either validator against an assembled or extracted `hull-amber` or `hull-jade` tree
- **THEN** the validator uses that product's name, environment prefix, and `--hull-shell` before `-c`, and enables the `provider` and `/mirror/` coexistence checks when the product declares authentication methods

#### Scenario: Monorepo checkout given
- **WHEN** the operator gives the monorepo checkout as the target
- **THEN** the validator exits nonzero before any session and names `python3 -I tools/assemble.py build <name> --output <dir>`

#### Scenario: Product assembled on request
- **WHEN** the operator runs `bash tools/mirror-validate.sh --product hull-amber` from the monorepo
- **THEN** the validator assembles `hull-amber` into a private directory and validates that tree

## MODIFIED Requirements

### Requirement: Static build-context preflight
Before launching sessions, both validators SHALL inspect the target product tree and fail a dedicated preflight case if `Containerfile` or `.containerignore` omits `network/revisions.py`, or if `network/.containerignore` omits any `mirror*.py` module copied by `network/Containerfile`. Preflight SHALL NOT require bundled `setup/mirror-catalog/` files.

#### Scenario: Missing revisions entry in a wrapper checkout
- **WHEN** a product tree's `Containerfile` or `.containerignore` lacks `network/revisions.py`, as in a tree edited by hand
- **THEN** the build-context preflight case reports `RESULT FAIL` naming the missing entry

#### Scenario: Checkout without bundled mirror catalog passes preflight
- **WHEN** a validator runs against a product tree whose `setup/mirror-catalog/` directory has been removed and whose `Containerfile`, `.containerignore`, and `network/.containerignore` are aligned
- **THEN** the build-context preflight case reports `RESULT PASS`

## REMOVED Requirements

### Requirement: Profile-driven delta validation across all wrappers
**Reason**: The wrapper checkouts are retired, and the monorepo root holds no product to validate.
**Migration**: "Profile-driven delta validation of every product".
