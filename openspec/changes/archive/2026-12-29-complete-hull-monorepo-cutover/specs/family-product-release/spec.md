# Spec Delta

## ADDED Requirements

### Requirement: Release evidence identifies the tested revision
The release record SHALL identify the release tag, the exact candidate commit and the local readiness results of every product. It SHALL distinguish local verification from the checks required on the published release.

#### Scenario: Candidate archives match product metadata
- **WHEN** the candidate is recorded as locally ready
- **THEN** its tag matches `VERSION` and its notes can be extracted
- **AND** the archives of every product contain the version and user guides from that exact commit, with resolving documentation links and passing checksums
- **AND** the extracted-archive self-check passes for every pair

#### Scenario: Operator smoke evidence for the candidate
- **WHEN** the candidate is ready for tagging
- **THEN** the release record cites, for every product, the `release-smoke.json` runs for `x86_64` and `aarch64`, with their functional digest, commit, host and operator
- **AND** each recorded digest equals that product's digest at the candidate

#### Scenario: Publication checks are still pending
- **WHEN** candidate verification succeeds locally while a published commit or its successful GitHub `verify` result is unavailable
- **THEN** the release record marks publication verification as pending

### Requirement: The release tag identifies the verified published candidate
An annotated `vX.Y.Z` tag SHALL identify the approved candidate commit of the monorepo. Before the tag is pushed, the commit SHALL be reachable from published `main` and have a successful `verify` job on `main` for that exact SHA, including the packaging and checksum step for every product.

#### Scenario: Candidate reaches the publication gate
- **WHEN** the candidate is ready for tagging
- **THEN** the release record identifies its final SHA, the published `main` tip used to verify reachability, and the successful CI run for that SHA

#### Scenario: Integration changes the candidate revision
- **WHEN** integrating the release results in a different candidate SHA
- **THEN** the release record identifies the new SHA and records its metadata and archive verification
- **AND** publication eligibility depends on the successful `verify` job for that new SHA on `main`

#### Scenario: Publication is blocked or resumed
- **WHEN** the candidate is unreachable from published `main`, CI evidence is missing or unsuccessful, or the intended tag resolves to a different commit
- **THEN** the operator records the blocker and leaves the existing refs intact
- **AND** a later attempt can resume from an existing matching annotated tag once the same SHA and publication checks are confirmed

### Requirement: Published family release assets are verified against their source
The family release SHALL provide, in one GitHub Release, both archives of every product, one `SHA256SUMS`, notes from the tagged revision and build provenance from the monorepo's release workflow. The operator SHALL verify the published assets with `tools/verify-published-release.py`. The release record SHALL name the release URL and the workflow run, and report the tool's results.

#### Scenario: Published family release is verified
- **WHEN** the tag-triggered release workflow succeeds
- **THEN** the published tag peels to the recorded candidate SHA, and the notes match that revision's changelog entry and pinned components
- **AND** the downloaded archives pass `SHA256SUMS`, hold the approved version and include the user guides with working archive-local links
- **AND** every asset has a verifiable attestation from the monorepo's release workflow
- **AND** every downloaded pair passes the extracted-archive self-check

#### Scenario: Verification tool run on the family release
- **WHEN** the operator runs the verification tool for a tag
- **THEN** it downloads the release assets into a new directory and requires exactly two archives for each product that `tools/assemble.py list` prints, and one `SHA256SUMS`
- **AND** it verifies the checksums and each archive's attestation, reports the commit the tag peels to, and runs the self-check on the downloaded archives
- **AND** it runs no file from an archive before the checksum and attestation checks of that archive pass, and exits nonzero naming every check that failed

#### Scenario: Repository renamed on GitHub
- **WHEN** the checkout's `origin` still names the repository's former name after a rename
- **THEN** the tool resolves the current name from GitHub and verifies the attestations against that repository's release workflow

## MODIFIED Requirements

### Requirement: Product release metadata agrees with the family decision
The family candidate SHALL hold the approved release version in `VERSION`, and every assembled product SHALL report it with `--hull-version`. `CHANGELOG.md` SHALL contain a release entry for that version, describing the changes since the previous public release with the products each entry concerns, or the capabilities available at a product's first public release.

#### Scenario: Coordinated release candidates

- **WHEN** every Hull product is prepared for the coordinated release version `X.Y.Z`
- **THEN** each product reports `X.Y.Z`, and the release notes are available under the matching changelog entry
- **AND** a product released for the first time describes the capabilities available at that release

#### Scenario: Upgrade across a breaking change

- **WHEN** an operator reads the notes for a release that removes or moves a bundled tool, a mount, a setting or the place products are published, as when bundled OpenSpec moved to the standalone toolchain kit
- **THEN** the notes describe what changed for the CLI and the host configuration
- **AND** the notes explain the migration steps for the operator's host platform

## REMOVED Requirements

### Requirement: Coordinated release evidence identifies the tested revisions
**Reason**: The family releases from one candidate commit, without an adopted reference or per-product candidates.
**Migration**: "Release evidence identifies the tested revision".

### Requirement: Product tags identify verified published candidates
**Reason**: One `vX.Y.Z` tag in the monorepo replaces the product tags and the Core reference tag.
**Migration**: "The release tag identifies the verified published candidate".

### Requirement: Published release assets are verified against their source
**Reason**: One GitHub Release holds every product's assets.
**Migration**: "Published family release assets are verified against their source".
