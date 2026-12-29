# Spec Delta

## ADDED Requirements

### Requirement: Shared PowerShell entry script
Each product's `<name>.ps1`, next to its Bash entry, SHALL be the shared `entry/hull.ps1`. It SHALL only set strict error handling and run the shared shim with its own directory, its arguments and whether it received pipeline input. It SHALL hold no agent identifier and only ASCII.

#### Scenario: Comparing two products
- **WHEN** the PowerShell entries of two assembled products are compared
- **THEN** they are byte-identical to `entry/hull.ps1` and contain no agent identifier

#### Scenario: Shim tests use the shared entry
- **WHEN** `bash tools/powershell.sh .` runs the shim tests
- **THEN** their fixture checkouts copy `entry/hull.ps1` under the fixture's name

### Requirement: Shared Windows shim and bootstrap in every product
The shared launcher SHALL include the Windows shim `launcher/windows/core.ps1`, the installer scripts under `launcher/windows/` and the bootstrap `launcher/windows/bootstrap.sh`, which assembly copies byte for byte into every product tree, beside its `<name>.ps1` from `entry/hull.ps1`. None SHALL contain agent identifiers: the shim and the installer SHALL read the product name, file name and variable prefix from `agent/profile.json`. Setup SHALL install the bootstrap in every release.

#### Scenario: Assembled products carry the shared shim
- **WHEN** two products are assembled
- **THEN** their `launcher/windows/` files are byte-identical to the monorepo's `launcher/windows/`, and their `<name>.ps1` to `entry/hull.ps1`

#### Scenario: Shim named by a product definition
- **WHEN** a product definition's install files name a path under `launcher/windows/`
- **THEN** assembly refuses the definition, naming the path, because the shim comes only from the shared directory

#### Scenario: Agent-neutral shim
- **WHEN** the alignment test scans the shim and the bootstrap
- **THEN** neither contains any product's name, prefix or other profile identifiers

#### Scenario: Agent-neutral installer
- **WHEN** the alignment test scans the installer scripts
- **THEN** none contains any product's name, prefix or other profile identifiers, and each is ASCII

### Requirement: Agent-neutral macOS launcher in every product
The shared launcher SHALL include the macOS entry path and guest bootstrap under `launcher/macos/`, which assembly copies byte for byte into every product tree. Each product's `<name>.sh`, from `entry/hull.sh`, SHALL dispatch a macOS host to `launcher/macos/entry.py`. Product identity and forwarding rules SHALL come from the agent profile and shared contracts. Setup SHALL package every guest-side file required by the bootstrap in the protected release.

#### Scenario: Comparing two products' macOS launchers
- **WHEN** the macOS launchers of two assembled products are compared
- **THEN** their `launcher/macos/` files are byte-identical to the monorepo's and contain no agent identifiers
- **AND** their Bash entries are `entry/hull.sh`, which dispatches a Darwin host to `launcher/macos/entry.py`

#### Scenario: macOS launcher change selects the Apple Silicon check
- **WHEN** a change touches `launcher/macos/`
- **THEN** `python3 -I tools/select-tests.py` prints `test_macos_launcher` and the manual macOS step, which verifies setup and launch of an assembled product tree on Apple Silicon

#### Scenario: Subsequent launch from another project
- **WHEN** a managed macOS session launches from a different project after setup
- **THEN** the guest bootstrap and Linux launcher are loaded from the protected release

## MODIFIED Requirements

### Requirement: One shared launcher core
Every product SHALL run through the shared Bash core `launcher/core.sh`, which assembly copies unchanged into every product tree and which contains no agent identifiers. It SHALL require only Podman, GNU coreutils, and (for restricted modes, setup, qualification, and toolchains) Python 3. Project cache keying (including linked Git worktrees without `git`), guest scratch setup, mount depth sorting, and crash reconciliation SHALL stay pure Bash/coreutils.

#### Scenario: Core edited in a wrapper
- **WHEN** a product definition's install files name `launcher/core.sh`
- **THEN** assembly refuses the definition, naming the path, because the core comes only from the shared directory

#### Scenario: Unrestricted session without host Python
- **WHEN** an unrestricted session with the toolchain library disabled starts on a host without Python
- **THEN** the core launches it, and only the optional diagnostics filter is skipped

#### Scenario: Unrestricted session computes project cache and scratch without host Python
- **WHEN** an unrestricted session with `<P>_TOOLCHAINS=0` launches in a linked Git worktree on a host without Python 3
- **THEN** `launcher/core.sh` resolves the verified main repository path, computes the SHA-256 project cache key, reconciles orphaned scratch directories, and mounts `/hull-cache` and `/hull-scratch` using only Bash and GNU coreutils

### Requirement: Thin wrapper entry script
Each product's `<name>.sh` SHALL be the shared `entry/hull.sh`. It SHALL only set the shell options, keep the invoked path, locate its directory with GNU `readlink -f` or, when readlink is missing, with the invoked path's directory, and source the core with the product's `agent/launcher.sh` and its arguments. A missing readlink SHALL be reported by the core in the same order as other host-tool prerequisites, so help and setup guidance still work without it.

#### Scenario: Comparing two wrappers
- **WHEN** the Bash entries of two assembled products are compared
- **THEN** they are byte-identical to `entry/hull.sh`

#### Scenario: Help without readlink
- **WHEN** `--hull-help` runs on a host without readlink, Podman or timeout
- **THEN** the help is printed and the exit status is 0

### Requirement: Shared launcher tests
The core SHALL be tested by `tests/test_launcher.py` with the shared fake engine `tests/fake_podman.py`, which every product test tree holds unchanged. The tests SHALL run the core through the shared entry script with a fixture agent part that defines every hook and one that defines none. A product's own launcher tests SHALL cover only its hooks, its agent data and its real image.

#### Scenario: Lifecycle defect fixed once
- **WHEN** a lifecycle defect is fixed in the core together with a shared test
- **THEN** every product's assembled tree and test tree receive both, with no change to any product definition

#### Scenario: Unknown fake engine command
- **WHEN** the core issues an engine command the shared fake does not implement
- **THEN** the fake fails the test instead of succeeding silently

### Requirement: Shared variables stay outside product prefixes
Shared files SHALL name the variables they define with the `HULL_` prefix. No shared variable SHALL start with the environment prefix of any product that the monorepo defines under `products/`.

#### Scenario: Shared variable inside a product prefix
- **WHEN** a shared file names a variable that starts with `HULL_CORE_` or with another product's prefix, such as `HULL_AMBER_`
- **THEN** the shared identifier scan reports the file and line

## REMOVED Requirements

### Requirement: Thin PowerShell entry script
**Reason**: Its adoption scenario names the propagation guide, and the entry now comes from `entry/hull.ps1` through assembly.
**Migration**: "Shared PowerShell entry script".

### Requirement: Shared Windows shim and bootstrap
**Reason**: Its files are copied from the reference tag and checked by the wrapper's reference-copy test; assembly now copies them into every product.
**Migration**: "Shared Windows shim and bootstrap in every product".

### Requirement: Agent-neutral macOS launcher
**Reason**: Its scenario adopts the launcher from a reference tag through an adoption checklist; assembly now copies it into every product.
**Migration**: "Agent-neutral macOS launcher in every product".
