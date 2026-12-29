# Spec Delta

## ADDED Requirements

### Requirement: Build inputs cover the image's relay modules
`build-inputs-hash` SHALL also cover `network/revisions.py`, which the runtime image copies beside the relay, as the last input after the agent's own build inputs, each path counted once. An image built before that module changed SHALL be refused as stale. An agent part that already declares the module as a build input SHALL keep the label that it had before the core covered the module.

#### Scenario: Revision module changed after the build
- **WHEN** `network/revisions.py` changes after the image was built and a launch runs without `--hull-build`
- **THEN** the launch stops before creation as for any stale image and names the rebuild command

#### Scenario: Agent part that already declares the module
- **WHEN** an agent part's `agent_build_args` hook lists `network/revisions.py` in `agent_build_inputs`
- **THEN** the image label equals the hash of the documented inputs followed by that module, the value of the same part before the core covered the module

#### Scenario: Agent part without build inputs
- **WHEN** an agent part defines no `agent_build_args` hook
- **THEN** the image label covers `Containerfile`, `.containerignore`, `network/relay.py`, `network/mux.py`, the profile's `install.files` and then `network/revisions.py`
