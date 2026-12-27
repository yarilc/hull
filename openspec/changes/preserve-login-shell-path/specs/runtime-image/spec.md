## ADDED Requirements

### Requirement: Login shells keep the session PATH
A login shell in a container started from the runtime image SHALL keep the `PATH` it starts with when every entry of that `PATH` is an absolute path, so that the entries the launcher appends, such as default toolchain and mirror client directories, stay usable. The image's shell profile SHALL set the distribution's default `PATH` only when that `PATH` is empty or holds an empty or relative entry. The image build SHALL check both cases and fail when either does not hold.

#### Scenario: Default toolchain in a login shell
- **WHEN** a default toolchain is installed and a session runs a command through `sh -lc` or `bash -lc`
- **THEN** the login shell's `PATH` equals the session's `PATH`, and the toolchain's commands run by name
- **AND** `node` and `python3` still resolve to the runtime image's versions

#### Scenario: Empty or relative PATH
- **WHEN** a login shell starts with an empty `PATH`, or with a `PATH` that holds `.`, a relative directory or an empty entry
- **THEN** its `PATH` is the distribution's default `PATH`, which holds only absolute entries

#### Scenario: Login shell without PATH
- **WHEN** a login shell starts without `PATH` in its environment
- **THEN** its `PATH` holds only absolute entries, and `python3` runs by name

#### Scenario: Base profile no longer takes the rule
- **WHEN** a base image update changes the profile so that a login shell would replace an absolute `PATH` or keep a relative one
- **THEN** the runtime image build fails before the image is created

#### Scenario: Recipe without the rule is rejected by tests
- **WHEN** the image recipe no longer applies the rule to the profile, or no longer checks it at build time
- **THEN** the credential-free unit suite fails and names the violation
