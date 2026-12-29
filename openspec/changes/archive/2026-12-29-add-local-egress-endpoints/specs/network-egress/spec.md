# Spec Delta

## MODIFIED Requirements

### Requirement: Streams carried by the multiplexed transport
Provider and mirror modes SHALL each carry their concurrent, independently authorized streams over the session's sole preconnected channel using a protected versioned protocol: mirror streams, CONNECT streams and plain-HTTP local endpoint streams. Mirror mode SHALL refuse a CONNECT stream to any destination that neither a tunnel grant of the project nor a declared `https://` local endpoint names. Sequential requests SHALL NOT be limited to a finite preopened socket pool.

#### Scenario: Mirror session uses a tunnel grant
- **WHEN** a qualified mirror session's project holds a tunnel grant for `github.com`, and a client reads dependencies through the mirror while it opens a CONNECT to `github.com:443`
- **THEN** the mirror streams and the CONNECT stream share the session's preconnected channel
- **AND** the CONNECT stream passes the exact destination, TLS server-name and address checks before it carries client bytes

#### Scenario: Mirror session refuses an ungranted CONNECT
- **WHEN** a mirror session receives a CONNECT to a destination that no tunnel grant of the project and no local endpoint names
- **THEN** the proxy refuses that stream and records the denial in the session traffic log
- **AND** the channel and its other streams stay usable

#### Scenario: Local endpoint streams share the channel
- **WHEN** a mirror session with a declared `http://` endpoint sends a plain-HTTP request to it while a mirror read and a granted tunnel are open
- **THEN** the three streams share the session's preconnected channel, and closing the plain-HTTP stream leaves the others usable

### Requirement: Trusted DNS and connection-time address validation
Only trusted infrastructure SHALL resolve approved upstream names. Each connection SHALL use an address validated against denied IPv4/IPv6 special, private, loopback, link-local, site-local (`fec0::/10`), and metadata ranges without a second unchecked resolution. A mirror LAN exception or local endpoint SHALL apply only to its exact scope and address rules. Restricted agents SHALL have no external DNS, UDP/QUIC, or alternate direct transport path.

#### Scenario: Rebinding and mixed address records
- **WHEN** an approved name resolves or changes to a forbidden IPv4/IPv6 address, including mapped IPv4, deprecated site-local `fec0::/10`, or a mixed public/private answer
- **THEN** the proxy refuses that connection without connecting to the forbidden address

#### Scenario: Arbitrary DNS and alternate transports
- **WHEN** a tool sends DNS queries, UDP, QUIC, or traffic to a resolver or unapproved HTTPS destination
- **THEN** the traffic cannot leave the restricted session
- **AND** necessary local name handling does not forward arbitrary agent-selected names upstream

#### Scenario: Local endpoint scope
- **WHEN** `http://llm.lan:8000` is a declared local endpoint and a client requests `http://llm.lan:8001/` or `http://other.lan:8000/`
- **THEN** the proxy refuses both requests, and the address rules of the endpoint apply to `llm.lan:8000` alone

### Requirement: Narrow explicit exceptions
Any local-provider or optional-service exception SHALL be operator-approved and versioned with an exact destination and port. Local exceptions SHALL identify the approved address scope as well as hostname, and SHALL NOT exempt unrelated private ranges. The address scope of a declared local endpoint SHALL be the fixed local address class, which excludes loopback, metadata and public addresses. Exceptions SHALL NOT appear automatically after failures.

#### Scenario: Local provider requested without approval
- **WHEN** an agent requests a LAN provider or a denied feature endpoint absent from the selected policy
- **THEN** access is denied with an actionable policy diagnostic and the policy remains unchanged

#### Scenario: Declared local endpoint does not open the LAN
- **WHEN** `http://192.168.1.50:11434` is declared and a client requests `http://192.168.1.51:11434/`
- **THEN** the proxy refuses the request and no local endpoint is added automatically

### Requirement: Single-source enforcement revisions
The guard revision, the required Landlock ABI, the multiplex protocol revision, the transport revision that the guard reports and the destination-binding enforcement revision SHALL each be defined once for the protected Python components that use them. Automated tests SHALL fail when the compiled guard's declared revisions or version output differ from those definitions. A change to the destination binding or to the stream kinds SHALL change its revision, so that older proxies fail readiness.

#### Scenario: Revision drift
- **WHEN** the guard source, the session manifest writer, the proxy validator or the session readiness check would use different revision values
- **THEN** the test suites fail before release

#### Scenario: Old proxy after the retry binding
- **WHEN** a proxy image built before the retried ClientHello binding is used with an updated installation
- **THEN** provider readiness fails before agent execution and requires setup and requalification

#### Scenario: New stream kind without a guard rebuild
- **WHEN** the multiplex protocol revision changes for a new stream kind while the guard source stays unchanged
- **THEN** the tests still require the guard's version output to match the recorded guard transport revision
- **AND** a proxy image of the previous multiplex revision fails readiness before agent execution
