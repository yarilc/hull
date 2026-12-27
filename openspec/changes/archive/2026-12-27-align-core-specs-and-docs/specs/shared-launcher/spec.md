## MODIFIED Requirements

### Requirement: Thin wrapper entry script
Each wrapper's `<name>.sh` SHALL only set the shell options, keep the invoked path, locate its directory with GNU `readlink -f` or, when readlink is missing, with the invoked path's directory, and source the core with the wrapper's `agent/launcher.sh` and its arguments. A missing readlink SHALL be reported by the core in the same order as other host-tool prerequisites, so help and setup guidance still work without it.

#### Scenario: Comparing two wrappers
- **WHEN** the entry scripts of two wrappers are compared after replacing the wrapper name
- **THEN** they are identical

#### Scenario: Help without readlink
- **WHEN** `--hull-help` runs on a host without readlink, Podman or timeout
- **THEN** the help is printed and the exit status is 0

### Requirement: Thin PowerShell entry script
Each wrapper SHALL provide `<name>.ps1` next to its Bash entry. It SHALL only set strict error handling and run the shared shim with its own directory, its arguments and whether it received pipeline input. The PowerShell entries of all wrappers SHALL be identical. Because propagation copies only shared directories, the adoption steps SHALL name the entry and the repository's `.gitattributes`.

#### Scenario: Comparing two wrappers
- **WHEN** the PowerShell entries of two wrappers are compared
- **THEN** they are byte-identical and contain no agent identifier

#### Scenario: Adopting the Windows entry
- **WHEN** a wrapper adopts the reference tag that introduces the shim
- **THEN** the propagation guide tells the operator to copy `<name>.ps1` and `.gitattributes` from the reference
