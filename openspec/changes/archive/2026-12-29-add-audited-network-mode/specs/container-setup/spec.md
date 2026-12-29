## MODIFIED Requirements

### Requirement: Workflow questionnaire with explicit defaults
Basic setup SHALL select `provider` when the profile supports it, else `mirror`. Omitted choices SHALL take the advanced defaults, with compatible saved settings and a fresh Podman Machine's host `preferences.json`, subject to its network, resource, CA trust and YOLO overrides. With a host sandbox data directory, shared configuration and isolated state SHALL default to `<host_root>/<wrapper>/config` and `<host_root>/<wrapper>/state`. Advanced setup SHALL offer its choices and saved answers.

#### Scenario: First basic setup
- **WHEN** a profile is installed for the first time through basic setup
- **THEN** setup asks for an explicit method when profile-controlled provider selection applies, selects the first declared method for other `provider` profiles, or uses no authentication for `mirror`
- **AND** it uses shared state (`<host_root>/<wrapper>/config` when a host sandbox data directory is active, or `~/.config/<wrapper>` on native Linux), the current workspace and the default installation, command and runtime paths

#### Scenario: Basic rerun over advanced preferences
- **WHEN** basic setup reruns over an installation with a saved mode different from the basic selection
- **THEN** basic setup chooses the mode according to profile support
- **AND** it retains applicable defaults for the other omitted settings, including a supported saved provider method when provider selection does not apply. If the provider question applies, setup offers a compatible saved method as its default

#### Scenario: First setup choices
- **WHEN** advanced setup runs with a reachable or startable same-host service
- **THEN** it offers `offline`, `mirror`, `audited` and `unrestricted`, and includes `provider` when authentication methods exist
- **AND** its explanation presents `audited` as the confined mode for public HTTPS and `unrestricted` as the emergency fallback
- **AND** it retains the existing fresh network defaults of `provider` with the first declared method or `offline` without provider support, and offers saved choices on rerun
- **AND** it explains and collects the existing network, authentication, state, scope, paths, CA trust and authority choices where applicable

#### Scenario: Provider selected
- **WHEN** advanced setup selects provider mode for a profile with declared methods
- **THEN** it offers the applicable authentication methods and uses the selected method's protected policy profile without requiring an API key in setup

#### Scenario: Previously saved network mode
- **WHEN** advanced setup reruns with saved preferences and a reachable or startable service
- **THEN** its network question proposes the saved mode, including explicit offline and `audited`
