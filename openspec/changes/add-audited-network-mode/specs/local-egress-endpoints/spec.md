## MODIFIED Requirements

### Requirement: Local endpoint activation by network mode
Declared endpoints SHALL be active in every egress-enabled mode that the trusted proxy serves: `mirror`, `audited` and `provider`. In `offline` mode, a launch with stored endpoints SHALL print one notice naming their count and the modes that enable them. An `unrestricted` launch SHALL read no local endpoint. Changes to the store SHALL reach only later launches.

#### Scenario: Mirror and provider sessions
- **WHEN** a `mirror` or a `provider` session starts with one declared `http://` endpoint
- **THEN** a client inside the session reaches that endpoint through the session proxy

#### Scenario: Audited session
- **WHEN** an `audited` session starts with one declared `http://` endpoint and one declared `https://` endpoint
- **THEN** a client inside the session reaches both endpoints through the session proxy, under the local endpoint rules

#### Scenario: Offline session
- **WHEN** an `offline` session starts while 2 endpoints are stored
- **THEN** the launcher prints that 2 local endpoints are inactive in offline mode and that `mirror`, `audited` or `provider` mode enables them

#### Scenario: Endpoint added during a session
- **WHEN** the operator adds an endpoint while a session runs
- **THEN** the running session does not admit it, and the next launch does
