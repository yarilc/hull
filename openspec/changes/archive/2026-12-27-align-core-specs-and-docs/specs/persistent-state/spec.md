## MODIFIED Requirements

### Requirement: Resolved state paths and isolation scope
The wrapper SHALL resolve selected state sources to physical absolute paths. `HULL_CORE_STATE_DIR` and the configuration override SHALL be absolute and free of colon, CR and LF, checked before any engine operation. In isolated mode, every configuration child and the CA mount parent SHALL resolve within that home and be private; escaping configuration symlinks SHALL fail. Documentation SHALL distinguish application-state isolation from access granted independently by workspace mounts.

#### Scenario: Top-level state alias
- **WHEN** the selected state path is a symlink to an accessible private directory
- **THEN** its resolved physical path is used as the bind source

#### Scenario: Isolated configuration escapes home
- **WHEN** `.config/hull-core` or a profile shared directory resolves outside the selected isolated home through a symlink
- **THEN** startup fails with a path-specific isolation error

#### Scenario: Unusable state path
- **WHEN** `HULL_CORE_STATE_DIR` is relative or contains a colon
- **THEN** startup fails before any engine query

#### Scenario: Shared isolated child
- **WHEN** an existing profile shared directory inside the isolated home is readable by group or others
- **THEN** startup fails naming the directory
