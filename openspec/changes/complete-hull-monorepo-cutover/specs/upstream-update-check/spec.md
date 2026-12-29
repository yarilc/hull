# Spec Delta

## ADDED Requirements

### Requirement: Copies that differ from their owner are reported
When a copy holds another pin than its owner, `inventory` and `check` SHALL report the copy with both pins. `check` SHALL evaluate the owner's pin. Such a copy SHALL NOT fail the coverage.

#### Scenario: Kit before an adoption
- **WHEN** the monorepo has moved the `actions/checkout` pin of `toolchain-kit/.github/workflows/ci.yml`, and a kit has not yet adopted the `kit-ref-N` tag that carries it
- **THEN** `inventory` lists the kit's copy with its older pin, the owner's pin and the exit status of the coverage alone

### Requirement: Agent CLI pins live in the product definitions
Each agent CLI input SHALL have its owner location in the monorepo, under `products/<name>/`, in the image fragment or in `.version`. Every other pin of the definition SHALL be a copy, such as the policy's `tested.cli`, a download URL or a policy source. No location SHALL name a former wrapper repository.

#### Scenario: Monorepo checkout alone
- **WHEN** `inventory` runs on the monorepo alone
- **THEN** every agent CLI input has its owner and its definition copies in scope, and the scan of `products/` reports no undeclared pin

#### Scenario: Version file of a product
- **WHEN** the scan reads `products/hull-quartz/.version`
- **THEN** the `version-file` pattern applies to it, and the `pi` input's owner location reads it

#### Scenario: Wrapper locations removed
- **WHEN** `test_update_check` reads `tools/update-inputs.json`
- **THEN** no repository or location names one of the six former wrapper repositories

## MODIFIED Requirements

### Requirement: One inventory of pinned inputs
`tools/update-inputs.json` in the monorepo SHALL declare every pinned upstream input of the family: the monorepo and the eleven toolchain kits. An entry SHALL name its group, `products` or `kits`, and its source. It SHALL also name its release line or stability channel, and the locations that hold its pin. One location SHALL be the owner. The others SHALL be copies that hold the same pin. Each location SHALL give a repository, a path and a pattern that reads the pin.

#### Scenario: Runtime base of the seven products
- **WHEN** `Containerfile.base` pins the `node:24-bookworm-slim` digest that every product's image starts from
- **THEN** the inventory holds one input whose owner is `Containerfile.base` in the monorepo, with no wrapper location

#### Scenario: One release pinned in several forms
- **WHEN** `network/guard-build.Containerfile` pins the Alpine 3.25.1 index digest, and the shared `tests/engine_runtime_cases.py` pins its `amd64` and `arm64` children
- **THEN** the inventory holds one input with these three locations, each pattern naming the form it reads

#### Scenario: Shared file in the kits
- **WHEN** the kit workflows pin `actions/checkout` through their copy of `toolchain-kit/.github/workflows/ci.yml`
- **THEN** the owner location is that file in the monorepo, and the kit copies are copies of it

#### Scenario: Release pinned by a kit recipe
- **WHEN** `bbrelay-toolchain/recipes/bbrelay.json` pins bbrelay `0.1.0` in its `version` and its archive URL, and the kit's `README.md` names that release and archive
- **THEN** the inventory holds one input `bbrelay`, whose owner is the recipe's `version`, and whose copies are the URL and the two README lines

### Requirement: Current pins are read offline
`python3 -I tools/update-check.py inventory` SHALL read each declared location: in the monorepo checkout that holds the tool, whatever its directory is named, and in the kit checkouts beside it. It SHALL then print each input with its owner's pin. It SHALL need no network. It SHALL exit 2, and print the location, when the inventory cannot be read, or when a checkout that the scope needs is missing.

#### Scenario: Workspace with every checkout
- **WHEN** a maintainer runs `inventory` in a workspace that holds the monorepo and the eleven kit checkouts
- **THEN** the tool prints every input with its group, its owner's pin and its locations, without any network access

#### Scenario: Scoped run with kits absent
- **WHEN** a maintainer runs `inventory --group products` in a workspace without the kit checkouts
- **THEN** the tool reads the monorepo only and does not refuse the run

#### Scenario: Checkout under its new name
- **WHEN** the monorepo checkout's directory is named `hull` instead of `hull-core`
- **THEN** the tool reads the monorepo's locations from that checkout and reports the same inventory

### Requirement: The inventory covers the repositories
`inventory` and `check` SHALL scan the tracked files of the checkouts in their scope for pin-shaped text: image digests, Actions pinned by commit, version build arguments, recipe versions and sources, and lock entries. They SHALL report each pin that no declared location reads, and each location whose pattern matches nothing, and exit 1. The inventory SHALL list the paths that the scan skips, each with its reason.

#### Scenario: New pin without an entry
- **WHEN** a change adds an image digest to a monorepo test, and the inventory has no location for it
- **THEN** `inventory` names the repository, the file and the line of the digest, and exits 1

#### Scenario: Stale location
- **WHEN** a `Containerfile` no longer holds the build argument that a location's pattern reads
- **THEN** `inventory` names the location and exits 1

#### Scenario: Gap found by a check
- **WHEN** `check` runs while a kit recipe holds an image digest that no location reads
- **THEN** the draft lists the digest under the inventory gaps, the other inputs keep their rows, and the command exits 1

#### Scenario: Records are skipped
- **WHEN** a record under `docs/validation/` quotes old digests
- **THEN** the scan skips it, because the inventory lists `docs/validation/` with its reason

### Requirement: Family update checks start from the tool
A family update check, and a check of one repository's inputs, SHALL start from the draft of `check` over the inputs it covers. The agent SHALL complete the review columns and decide each candidate. The record SHALL keep the tool's check time and the SHA-256 of the inventory. An input that the tool left unavailable SHALL be rechecked later, or checked by hand, and the record SHALL say which.

#### Scenario: Product release check
- **WHEN** the user asks for a product release and the family update check runs
- **THEN** the admission tables in the monorepo's `docs/validation/vX.Y.md` start from the tool's draft, name the inventory digest, and show the agent's decisions

#### Scenario: Input checked by hand
- **WHEN** the tool reports a vendor manifest as unavailable and the agent reads the manifest by hand later
- **THEN** the record says so for that input, with the time of the manual query

## REMOVED Requirements

### Requirement: Copies that differ are reported
**Reason**: Its scenario describes a wrapper adopting a reference tag, which no longer happens.
**Migration**: "Copies that differ from their owner are reported".

### Requirement: Product definitions own the agent CLI pins
**Reason**: No wrapper repository holds agent CLI copies any more.
**Migration**: "Agent CLI pins live in the product definitions".
