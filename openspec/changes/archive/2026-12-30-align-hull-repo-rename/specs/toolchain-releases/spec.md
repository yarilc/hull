## MODIFIED Requirements

### Requirement: Shared kit files as a reference copy
The monorepo `hull` SHALL be the source of the kit CI workflow, the kit release workflow, the kit packager and the privacy checker `.github/scripts/privacy.py`. Each kit SHALL carry byte-identical copies, pinned to an annotated monorepo tag named `kit-ref-N`, and a `tests/test_reference_copy.py` that records the tag, its commit and the SHA-256 of every copied file. The `kit-ref-N` series SHALL be independent of the `hull-ref-N` series.

#### Scenario: Copy drifts from the reference
- **WHEN** a kit's `.github/workflows/release.yml` differs from the file at its pinned `kit-ref-N`
- **THEN** the kit's unit tests fail and name the file

#### Scenario: Shared defect fixed
- **WHEN** a defect is found in a shared kit file
- **THEN** it is fixed in the monorepo, a new `kit-ref-N` tag is created, and each kit adopts the new copy and pin

#### Scenario: Privacy checker drifts from the reference
- **WHEN** a kit's `.github/scripts/privacy.py` differs from the file at its pinned `kit-ref-N`
- **THEN** the kit's unit tests fail and name the file

#### Scenario: Sibling monorepo checkout
- **WHEN** a kit whose reference copy comes from `kit-ref-9` or a later tag runs its unit tests beside a `hull` checkout that holds that tag
- **THEN** `tests/test_reference_copy.py` checks that the tag peels to the recorded commit and compares every copied file with the tag's tree
- **AND** without a sibling `hull` checkout, or without the tag in it, that check is skipped with a reason that names `hull`

### Requirement: Published kit releases are verified
After a kit release is published, the operator SHALL verify its assets with the same versioned verification tool in the monorepo that verifies product releases. For a kit, the tool SHALL check the assets, checksums, attestations and archive formats, and SHALL run nothing from the archives.

#### Scenario: Kit release passes verification
- **WHEN** the operator runs the tool in kit mode for tag `v1.0.0` of a kit repository
- **THEN** it downloads the assets into a new directory, requires exactly `<kit>-v1.0.0.tar.gz`, `<kit>-v1.0.0.zip` and `SHA256SUMS`, verifies the checksums and each archive's attestation for the kit's release workflow, and reports the commit the tag peels to
- **AND** it requires that both archives hold the same safe members with identical bytes and modes under one `<kit>-v1.0.0/` directory

#### Scenario: Kit release asset is wrong or missing
- **WHEN** an asset is missing or extra, a checksum or attestation does not verify, or the two formats differ
- **THEN** the tool exits non-zero naming the kit and the failed check
