# Spec Delta

## MODIFIED Requirements

### Requirement: State mounts stay clear of machine and shared data
The entry SHALL refuse a launch with status 1, before any engine query, when any writable state mount overlaps the entry's directory, `%LOCALAPPDATA%\hull`, `machine.json`, `preferences.json`, `shared/mirrors/`, `shared/toolchains/`, `shared/acl/`, `shared/local/`, `shared/.agents`, or another wrapper's subtree under `%USERPROFILE%\.config\hull`. Paths on drive mounts SHALL be compared case-insensitively.

#### Scenario: Wrapper state mount reaches control or sibling paths under %USERPROFILE%\.config\hull
- **WHEN** a writable state mount targets `%USERPROFILE%\.config\hull`, `machine.json`, `preferences.json`, `shared/mirrors/`, `shared/toolchains/`, `shared/acl/`, `shared/local/`, `shared/.agents`, or another wrapper's directory (in any letter case)
- **THEN** the launch is refused before any engine query

### Requirement: Windows management command help
The Windows entry SHALL print the detailed help of `--hull-toolchain`, `--hull-mirror`, `--hull-acl`, `--hull-local`, `--hull-netlog` and `--hull-cache` from its checkout or installed copy when the only argument after the command is `help` or `--help`. It SHALL do so with status 0, without running `wsl.exe`, querying or starting a machine, or creating state.

#### Scenario: Toolchain help with the machine stopped
- **WHEN** the user runs `<name>.ps1 --hull-toolchain help` while the dedicated machine is stopped
- **THEN** the toolchain help is printed, the machine stays stopped and the status is 0

#### Scenario: Cache help with the machine stopped
- **WHEN** the user runs `<name>.ps1 --hull-cache help` or `<name>.ps1 --hull-cache --help` while the dedicated machine is absent or stopped
- **THEN** the cache help is printed, no `wsl.exe` or `podman.exe` command runs, the machine stays untouched, and the status is 0

#### Scenario: Local endpoint help with the machine stopped
- **WHEN** the user runs `<name>.ps1 --hull-local help` while the dedicated machine is absent or stopped
- **THEN** the local endpoint help is printed, no `wsl.exe` or `podman.exe` command runs, and the status is 0

#### Scenario: Help form with extra arguments
- **WHEN** the user runs `<name>.ps1 --hull-mirror help npm`
- **THEN** the entry does not print local help and handles the arguments as an ordinary management command invocation
