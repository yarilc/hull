# Spec Delta

## MODIFIED Requirements

### Requirement: Trusted session traffic records
In mirror-enabled modes the trusted proxy SHALL append one JSON record per mirror, ACL or plain-HTTP local endpoint request and per CONNECT tunnel to a session traffic log on host storage that the session cannot write. A record SHALL give time, kind (`mirror`, `acl`, `http`, `connect`), profile, ACL or endpoint ID, method, host, port, sanitized path, outcome, status, bytes in each direction, duration and reason code. A CONNECT admitted by a tunnel grant or a local endpoint SHALL carry its ID.

#### Scenario: Allowed and denied reads are recorded
- **WHEN** a session reads an approved ACL path and then requests a path outside every ACL
- **THEN** the log holds an allowed record with status and bytes and a denied record with its reason code

#### Scenario: Tunnel record names its grant
- **WHEN** a mirror session opens and closes a tunnel to a host through its tunnel grant
- **THEN** the log holds `connect` records with that grant's ACL ID, the host, port 443, the outcome, bytes in each direction and duration, and no path

#### Scenario: Denied CONNECT in a mirror session
- **WHEN** a mirror session of a project without tunnel grants runs a client that honors the proxy variables against `https://example.com/`
- **THEN** the log holds a denied `connect` record with host `example.com`, port 443 and `policy-denied`

#### Scenario: Session cannot alter the log
- **WHEN** a session process tries to write or truncate the traffic log
- **THEN** no path to the log is writable from the session

#### Scenario: Local endpoint records
- **WHEN** a session sends a plain-HTTP request to a declared `http://` endpoint and opens a tunnel to a declared `https://` endpoint
- **THEN** the log holds an `http` record and `connect` records, each with its endpoint's ID and no path

#### Scenario: Transport failure after TLS admission
- **WHEN** a CONNECT tunnel passes TLS inspection and an upstream transport error occurs while relaying its bytes or shutting it down
- **THEN** the trusted log records the tunnel close with its ID, byte counters and sanitized failure reason
- **AND** policy refusals and TLS inspection rejections remain explicit sanitized denied records
