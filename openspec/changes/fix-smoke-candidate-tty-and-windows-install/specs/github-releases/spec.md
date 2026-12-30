## MODIFIED Requirements

### Requirement: Smoke helpers record operator runs
`tools/smoke-candidate.sh` SHALL smoke-test candidates on Linux and macOS hosts. It SHALL package every product from a clean checkout, or take a packaged directory, and verify `SHA256SUMS` and the archives. It SHALL run the required checks of each selected product from its extracted archive with the operator at the terminal, in a work directory that the host's Podman can reach, and record each run in `release-smoke.json`. It SHALL NOT commit, push or change any other file of the checkout.

#### Scenario: Stale products only
- **WHEN** the operator runs `bash tools/smoke-candidate.sh --product stale`
- **THEN** it selects each product whose entry for the host's architecture lacks a passing run of the candidate's digest

#### Scenario: One product
- **WHEN** the operator runs the helper with `--product hull-amber`
- **THEN** only `hull-amber`'s entry for the host's architecture changes

#### Scenario: Dirty checkout
- **WHEN** the checkout holds a modified or untracked file other than `release-smoke.json` and the helper must package
- **THEN** it names the file and exits nonzero before packaging

#### Scenario: Failed check
- **WHEN** the `version` check of a product fails
- **THEN** the helper records the run with `version` failed, and exits nonzero

#### Scenario: Package only
- **WHEN** the operator runs the helper with `--package-only --output DIR`
- **THEN** it writes the archives, `SHA256SUMS` and `candidates.json`, which names the version, the commit and each product's digest, and runs no check

#### Scenario: Terminal for every product
- **WHEN** the operator runs the helper with `--product all` from a terminal
- **THEN** each product's `./<name>.sh --hull-setup` and its `<name> --hull-shell -c true` session get that terminal as standard input and standard output, for every selected product and not only the first

#### Scenario: Work directory on macOS
- **WHEN** the helper runs on macOS with `TMPDIR` unset or outside `$HOME/` and `/Volumes/`, such as under `/var/folders/`
- **THEN** it creates its work directory under `$HOME/.cache`, and creates `$HOME/.cache` with mode `0700` when it is absent
- **AND** a `TMPDIR` under `$HOME/` or `/Volumes/` holds the work directory as given

#### Scenario: Work directory on Linux and WSL
- **WHEN** the helper runs on Linux or WSL
- **THEN** it creates its work directory under `TMPDIR`, or under `/tmp` when `TMPDIR` is unset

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
