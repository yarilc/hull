# Spec Delta

## MODIFIED Requirements

### Requirement: Separate Mistral authentication profiles
Provider mode SHALL require a named protected profile. `mistral-api` SHALL allow only `api.mistral.ai:443`. `mistral-account` SHALL allow only `auth.mistral.ai:443`, `api.mistral.ai:443`, `console.mistral.ai:443`, and `chat.mistral.ai:443`, and declare `login_args` `["--setup"]`. A provider session SHALL forward `MISTRAL_API_KEY` by name only when the selected policy profile is `mistral-api` and the variable is set.

#### Scenario: API and account inventories
- **WHEN** `mistral-api` is selected
- **THEN** only `api.mistral.ai:443` is allowed by the default provider profile
- **AND** `mistral-account` allows exactly `auth.mistral.ai`, `api.mistral.ai`, `console.mistral.ai`, and `chat.mistral.ai` on port `443`

#### Scenario: Account-only hosts are denied in API mode
- **WHEN** a provider session using `mistral-api` attempts a CONNECT tunnel to `auth.mistral.ai:443`, `console.mistral.ai:443`, or `chat.mistral.ai:443`
- **THEN** the proxy denies it with a policy reason and records only the sanitized host, port, and reason
- **AND** no policy is extended automatically

#### Scenario: Excluded and optional hosts are denied
- **WHEN** a provider session using either default profile attempts a CONNECT tunnel to `api.eu.mistral.ai`, `api.us.mistral.ai`, `experiments.mistral.services`, `o4507101628137472.ingest.de.sentry.io`, or `pypi.org`
- **THEN** the proxy denies it with a policy reason and records only the sanitized host, port, and reason
- **AND** no policy is extended automatically

#### Scenario: API key follows the selected profile
- **WHEN** `MISTRAL_API_KEY` is set on the host
- **THEN** a provider session with `mistral-api` receives it by name
- **AND** a provider session with `mistral-account` does not receive it, not even through `HULL_JASPER_ENV_VARS`

#### Scenario: Account credentials without an API key
- **WHEN** provider mode selects `mistral-account` with no `MISTRAL_API_KEY`
- **THEN** the wrapper does not require an API key to start that account session
- **AND** the same outer destination and IPC restrictions apply
