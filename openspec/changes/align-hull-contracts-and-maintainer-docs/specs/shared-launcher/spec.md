## MODIFIED Requirements

### Requirement: Thin wrapper entry script
Each product's `<name>.sh` SHALL be the shared `entry/hull.sh`. It SHALL only set shell options, keep the invoked path, hand a Darwin host to `launcher/macos/entry.py`, locate its directory with GNU `readlink -f` or, without readlink, from the invoked path, and source the core with the product's `agent/launcher.sh` and its arguments. A missing readlink SHALL be reported by the core in the same order as other host-tool prerequisites, so help and setup guidance still work without it.

#### Scenario: Comparing two wrappers
- **WHEN** the Bash entries of two assembled products are compared
- **THEN** they are byte-identical to `entry/hull.sh`

#### Scenario: Help without readlink
- **WHEN** `--hull-help` runs on a host without readlink, Podman or timeout
- **THEN** the help is printed and the exit status is 0

#### Scenario: Darwin host
- **WHEN** `<name>.sh` runs on a host whose `uname -s` is `Darwin`
- **THEN** it runs `launcher/macos/entry.py` with host Python 3 and its arguments, and never sources the core
- **AND** without host Python 3 it prints that Python 3 is required for the macOS launcher and exits 1

#### Scenario: Invoked by bare name without readlink
- **WHEN** `bash <name>.sh` runs from the product directory on a host without readlink
- **THEN** it sources the core from `./launcher/core.sh` with `./agent/launcher.sh`

### Requirement: Launcher files pass ShellCheck
`launcher/core.sh`, `launcher/windows/bootstrap.sh`, the launcher fixtures and every `agent/launcher.sh` SHALL each pass ShellCheck alone, at warning level. Each SHALL declare its shell with a `shell=bash` directive. A suppressed finding SHALL concern only data and state the core shares with the agent part, or an indirectly assigned variable, and SHALL carry a comment naming the reason. `tools/shellcheck.sh` SHALL run a pinned ShellCheck version.

#### Scenario: Shared files checked alone
- **WHEN** `bash tools/shellcheck.sh .` runs on the monorepo at warning level
- **THEN** it reports no finding for `launcher/core.sh`, `launcher/windows/bootstrap.sh`, `tests/fixtures/agent/launcher.sh`, `tests/fixtures/shell-agent/launcher.sh` or the `agent/launcher.sh` of any product, which it assembles in a private temporary directory

#### Scenario: New finding in the core
- **WHEN** a change to `launcher/core.sh` introduces a ShellCheck warning
- **THEN** the monorepo check fails naming the file and line

#### Scenario: Lint-only edits keep behavior
- **WHEN** the directives and quoting are added
- **THEN** the shared launcher tests pass unchanged

### Requirement: Scripts keep LF line endings in every repository
The monorepo SHALL carry one root `.gitattributes` that checks out text files with LF line endings regardless of the user's `core.autocrlf` setting, for the shared code and every product definition. A shared test SHALL fail when a tracked text file contains a carriage return.

#### Scenario: Clone with Git for Windows defaults
- **WHEN** the monorepo is cloned on Windows with `core.autocrlf=true`
- **THEN** the checked-out `.sh`, `.py` and `.ps1` files contain no carriage return

#### Scenario: Carriage return committed
- **WHEN** a tracked text file contains a carriage return
- **THEN** the shared test fails naming the file

### Requirement: Analyzer pin follows the powershell toolchain kit
The pinned PSScriptAnalyzer version SHALL be one value. It SHALL be the same in the repository check, its fallback image, the monorepo's CI workflow and the shared kit CI workflow `toolchain-kit/.github/workflows/ci.yml`. It SHALL equal the analyzer version that the `powershell` toolchain kit ships. A host unit test SHALL enforce both rules. It SHALL compare with the kit only when the sibling kit checkout is present, so CI needs no sibling checkout.

#### Scenario: Pins agree with the kit
- **WHEN** the repository check, its fallback, both shared CI workflows and the `powershell` toolchain kit name the same PSScriptAnalyzer version
- **THEN** the host unit test passes
- **AND** the repository check run in a session with that kit's image registered imports the pinned analyzer and checks the files

#### Scenario: Kit ships a different analyzer
- **WHEN** the sibling `powershell-toolchain` checkout ships a PSScriptAnalyzer version other than the shared pin
- **THEN** the host unit test fails and names both versions and the kit file it read

#### Scenario: Pins disagree inside a repository
- **WHEN** the repository check, its fallback or a shared CI workflow names a different PSScriptAnalyzer version or package hash than the others
- **THEN** the host unit test fails and names the file that differs, whether or not the kit checkout is present

#### Scenario: Kit checkout absent
- **WHEN** the host unit test runs without a sibling `powershell-toolchain` checkout, as in CI
- **THEN** the comparison with the kit is skipped with a reason that names the missing checkout
- **AND** the consistency check inside the repository still runs
