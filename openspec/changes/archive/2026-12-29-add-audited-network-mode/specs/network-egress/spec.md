## MODIFIED Requirements

### Requirement: Runtime modes with a profile default
The wrapper SHALL accept `HULL_CORE_NETWORK=offline|mirror|audited|provider|unrestricted`, `provider` only with authentication methods. An unset or empty mode SHALL select `provider` with authentication methods and `offline` otherwise. `mirror` and `audited` SHALL need explicit selection or a validated saved choice. Other values SHALL fail before image operations. Only explicit `unrestricted`, the emergency fallback, SHALL remove the boundary; session-writable configuration SHALL NOT broaden it.

#### Scenario: Default and invalid selection
- **WHEN** an ordinary invocation leaves the effective mode unset or empty
- **THEN** a profile without authentication methods starts an offline session subject to every offline prerequisite
- **AND** a profile with authentication methods selects provider mode subject to its provider prerequisites, while provider for a profile without authentication methods or an unknown nonempty mode fails with an invalid-mode diagnostic without image operations or session startup

#### Scenario: Policy cannot escalate itself
- **WHEN** workspace settings, application state, or commands request a broader policy or remove proxy variables
- **THEN** the running session retains its operator-selected outer boundary

#### Scenario: Offline operation
- **WHEN** offline mode applies as the profile default, by explicit operator choice or from a validated managed launcher
- **THEN** the wrapper applies all existing restricted platform, protected-installation, guard and qualification requirements
- **AND** the resulting session cannot reach external services

#### Scenario: Audited operation
- **WHEN** an operator explicitly chooses audited mode, or the validated managed launcher supplies that saved choice, for a profile with or without authentication methods
- **THEN** the wrapper applies every restricted platform, protected-installation, guard, egress and qualification requirement of mirror mode
- **AND** the session reaches public HTTPS only through the trusted proxy under the rules of the `audited-network-mode` capability

#### Scenario: Explicit unrestricted operation
- **WHEN** an operator explicitly chooses unrestricted mode, or the validated managed launcher supplies that saved choice
- **THEN** the mode retains its existing authority, prerequisite and separate maintenance requirements
- **AND** failed restricted preparation never falls back to unrestricted networking

#### Scenario: Qualification is not an ordinary session
- **WHEN** the standalone fixed qualification operation is invoked with no effective network mode
- **THEN** its existing offline qualification default and protected-fixture checks remain available
- **AND** neither that operation nor its internal probe admits an arbitrary application command or bypasses enforcement

#### Scenario: Toolchains or workspace request mirror profiles in offline mode
- **WHEN** the effective mode is offline and a workspace or toolchain names mirror profiles
- **THEN** the session starts without the mirror, relay egress descriptor or external access
