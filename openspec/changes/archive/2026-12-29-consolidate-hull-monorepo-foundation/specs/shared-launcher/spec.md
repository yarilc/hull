# Spec Delta

## ADDED Requirements

### Requirement: Fixed agent settings declared in the profile
The profile SHALL accept an optional `native.environment` object with the lists `session`, `restricted` and `provider` of `NAME=VALUE` settings and the lists `unset` and `reserved` of names, each unique and at most 16 entries long. No entry SHALL name a variable that the core sets or a proxy variable, and a value SHALL use only letters, digits and `_./:=,+@%-`. When a profile declares the field, the alignment test SHALL compare the agent part's fixed settings and names with it.

#### Scenario: Declared settings and agent part disagree
- **WHEN** the profile declares `native.environment` and `agent/launcher.sh` declares a different `AGENT_SESSION_ENV`, `AGENT_RESTRICTED_ENV`, `AGENT_PROVIDER_ENV`, `AGENT_UNSET_ENV` or `AGENT_RESERVED_ENV`
- **THEN** the alignment test fails naming the array

#### Scenario: Invalid fixed setting
- **WHEN** `native.environment` names `HOME`, `HTTPS_PROXY` or the configuration variable, repeats an entry, holds more than 16 entries in a list, holds an unknown list, or a value with a space, a quote or a control character
- **THEN** the profile is refused naming `native.environment`, and setup, qualification and restricted startup stop before any session

#### Scenario: Profile without declared settings
- **WHEN** a profile omits `native.environment`
- **THEN** it loads as before, and the alignment test does not compare the agent part's fixed settings and names
