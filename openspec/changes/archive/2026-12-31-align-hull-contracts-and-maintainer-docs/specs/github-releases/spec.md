## MODIFIED Requirements

### Requirement: Deterministic release archive packaging
The shared release packager SHALL derive the runtime payload from `setup/common.py --manifest` plus `<name>.ps1`, `launcher/windows/*.ps1`, `LICENSE`, `README.md`, `CHANGELOG.md`, and user-facing `docs/` guides, excluding `tests/`, `openspec/`, `tools/`, and `.github/`, and emit `<name>-vX.Y.Z.tar.gz`, `<name>-vX.Y.Z.zip`, and `SHA256SUMS`.

#### Scenario: Release archives preserve LF line endings and executable bits
- **WHEN** the packager builds release artifacts from a clean checkout at `VERSION` `1.0.0`
- **THEN** `.tar.gz` and `.zip` contain only LF text files, preserve executable permissions on shell scripts, exclude test/planning/CI trees, and match `SHA256SUMS`

#### Scenario: A wrapper README links to a user-facing guide

- **WHEN** the packager builds a product release whose README links to a common or product-specific user guide
- **THEN** both archive formats contain that guide at the documented path and the archived README links to it locally
- **AND** both archive formats carry identical documentation bytes

### Requirement: Payload-hash operator smoke record
The monorepo SHALL keep `release-smoke.json` outside every archive, with `schema` 2 and, for each product and architecture, the operator's last run: the `functional_sha256` of the smoke-tested archive, its version, the full candidate commit, the date, the operator, the host and a result for `setup`, `version` and `session`. The file SHALL be JSON with sorted keys, two-space indentation, ASCII only and a final LF.

#### Scenario: Required checks
- **WHEN** an operator smoke-tests one product's candidate on one architecture
- **THEN** `setup` passes when guided setup from the extracted archive completes, including its sandbox smoke check
- **AND** `version` passes when the managed command prints the product's name and the archive's version
- **AND** `session` passes when the managed command opens a session with `--hull-shell -c true`, in the network mode that setup saved, and that session exits 0

#### Scenario: Deterministic layout
- **WHEN** the Linux, macOS or Windows helper writes the record for the same runs
- **THEN** the three files are byte-identical

#### Scenario: Version 1 record
- **WHEN** `release-smoke.json` does not declare `schema` 2
- **THEN** the smoke check refuses it, naming the schema

### Requirement: Windows smoke helper
`tools/smoke-candidate.ps1` SHALL run on Windows PowerShell 5.1 and PowerShell 7 without Python. It SHALL take a packaged directory with its `candidates.json` and verify `SHA256SUMS`. It SHALL run the required checks of each selected product from its extracted `.zip`, through the product's PowerShell entry and with the operator, and write the record in the layout of the Linux helper. Its setup check SHALL run the entry's `--hull-install`.

#### Scenario: Windows run
- **WHEN** the operator runs the helper for `hull-slate` on Windows
- **THEN** setup runs through `.\hull-slate.ps1 --hull-install`, which installs or refreshes `%LOCALAPPDATA%\Programs\hull-slate\hull-slate.ps1`
- **AND** the `version` and `session` checks run through that managed command, and the `x86_64` entry of `hull-slate` is written

#### Scenario: Checksum mismatch
- **WHEN** an archive does not match `SHA256SUMS`
- **THEN** the helper names the archive and exits nonzero before extracting anything

#### Scenario: Same bytes as the Linux helper
- **WHEN** both helpers record the same fixture runs
- **THEN** they write byte-identical records

#### Scenario: Analyzer and encoding
- **WHEN** `bash tools/powershell.sh .` runs
- **THEN** the helper passes PSScriptAnalyzer at warning level and holds only ASCII

#### Scenario: Earlier installation refreshed
- **WHEN** the managed `hull-slate` command of an earlier candidate is already installed
- **THEN** the setup check's `--hull-install` replaces it before the `version` check, which reports the candidate's version

#### Scenario: Work directory on Windows
- **WHEN** the operator runs the helper on Windows without `-WorkDir`
- **THEN** it extracts each archive and creates each session workspace in a new `%USERPROFILE%\hull-smoke-<id>` directory, never under `AppData`, which the launcher refuses as a workspace
- **AND** with `-WorkDir DIR` the helper creates `DIR` when it is absent and puts the new `hull-smoke-<id>` directory in it
