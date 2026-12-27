## MODIFIED Requirements

### Requirement: Shared kit files as a reference copy
`hull-core` SHALL be the source of the kit CI workflow, the kit release workflow, the kit packager and the privacy checker `.github/scripts/privacy.py`. Each kit SHALL carry byte-identical copies, pinned to an annotated `hull-core` tag named `kit-ref-N`, and a `tests/test_reference_copy.py` that records the tag, its commit and the SHA-256 of every copied file. The `kit-ref-N` series SHALL be independent of the `hull-ref-N` series.

#### Scenario: Copy drifts from the reference
- **WHEN** a kit's `.github/workflows/release.yml` differs from the file at its pinned `kit-ref-N`
- **THEN** the kit's unit tests fail and name the file

#### Scenario: Shared defect fixed
- **WHEN** a defect is found in a shared kit file
- **THEN** it is fixed in `hull-core`, a new `kit-ref-N` tag is created, and each kit adopts the new copy and pin

#### Scenario: Privacy checker drifts from the reference
- **WHEN** a kit's `.github/scripts/privacy.py` differs from the file at its pinned `kit-ref-N`
- **THEN** the kit's unit tests fail and name the file
