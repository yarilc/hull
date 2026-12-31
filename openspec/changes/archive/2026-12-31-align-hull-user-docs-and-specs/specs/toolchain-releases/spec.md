# Spec Delta

## MODIFIED Requirements

### Requirement: Shared kit files as a reference copy
The monorepo `hull` SHALL be the source of the kit CI workflow, the kit release workflow, the kit packager and the privacy checker `.github/scripts/privacy.py`. Each kit SHALL carry byte-identical copies, pinned to an annotated monorepo tag named `kit-ref-N`, and a `tests/test_reference_copy.py` that records the tag, its commit and the SHA-256 of every copied file. The `kit-ref-N` series SHALL be independent of product releases.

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

### Requirement: Operators install kits from verified releases
Each kit README SHALL describe, for every platform it supports, installation from the kit's published release: download, checksum and attestation verification, extraction into a subdirectory such as `~/kits/` or `C:\Kits\`, build and registration with the printed commands. Upgrade and rollback SHALL also use releases. `git clone` and `git pull` SHALL appear only in a maintainer section.

#### Scenario: First installation on Linux, WSL2 or macOS
- **WHEN** an operator follows the README's Linux and WSL2 or macOS section for kit version `X.Y.Z`
- **THEN** the steps download `<kit>-vX.Y.Z.tar.gz` and `SHA256SUMS` from the kit's GitHub Release, verify the archive's checksum and its attestation with `gh attestation verify`, extract it under `~/kits/` into `<kit>-vX.Y.Z/`, and run `./build.sh` and the printed registration commands from there

#### Scenario: First installation on Windows
- **WHEN** an operator follows the README's Windows section for kit version `X.Y.Z`
- **THEN** the steps download `<kit>-vX.Y.Z.zip` and `SHA256SUMS`, compare the archive's SHA-256 with its `SHA256SUMS` line in PowerShell, verify its attestation, extract it under `C:\Kits\`, and run `.\build.ps1` and the printed commands from `<kit>-vX.Y.Z\`
- **AND** the section explains how to unblock the extracted scripts when the archive was downloaded with a browser

#### Scenario: Attestation tool unavailable
- **WHEN** the operator cannot install the GitHub CLI
- **THEN** the README states that the checksum alone detects a damaged download but does not prove that the archive came from the kit's release workflow

#### Scenario: Upgrade and rollback
- **WHEN** an operator reads the README's upgrade section
- **THEN** it installs the new release next to the previous one, builds it and registers its printed recipe, and keeps the previous directory until rollback is no longer needed
- **AND** rollback registers the previous version's recipe again

#### Scenario: Operator steps use only archive files
- **WHEN** an operator follows any operator section of the README from an extracted archive
- **THEN** every file and command it uses is in the archive or installed by the wrappers, and an installation is checked with `--hull-toolchain verify`
- **AND** repository-only smoke scripts, host unit tests and other checks that require files outside the archive appear only in the maintainer section, which starts from a clone; an archive-only smoke procedure that uses solely extracted archive files and installed wrapper commands (such as `docgen-toolchain`) may appear in the operator section
