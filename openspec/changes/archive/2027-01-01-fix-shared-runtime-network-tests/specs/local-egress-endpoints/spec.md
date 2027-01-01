# Spec Delta

## MODIFIED Requirements

### Requirement: Local endpoint traffic records
Every admitted or refused local-endpoint request or tunnel SHALL be recorded. Plain-HTTP requests SHALL use the `http` kind, with the endpoint ID, method, host, port, outcome, status, bytes in each direction, duration and reason, and an empty path. A tunnel admitted by an endpoint SHALL carry its ID in its `connect` records. Records SHALL never hold paths, queries, headers, credentials, bodies or raw rejected input of these requests.

#### Scenario: Inference request record
- **WHEN** a session sends `POST http://192.168.1.50:11434/api/generate?key=secret` to a declared endpoint
- **THEN** the log holds one `http` record with the endpoint ID, `POST`, host `192.168.1.50`, port `11434`, the status and byte counts, and an empty path without `secret`

#### Scenario: Denied plain request
- **WHEN** a plain-HTTP request to an undeclared host is refused
- **THEN** its denial record holds only the kind, host, port, session and reason

#### Scenario: Admitted HTTPS endpoint closes with a transport error
- **WHEN** a tunnel to a declared HTTPS endpoint passes TLS inspection and later encounters a transport failure
- **THEN** the tunnel close record retains the endpoint ID, host, port, byte counts and sanitized reason, with an empty path
- **AND** a genuine pre-admission refusal or TLS rejection remains a denial with its reason
