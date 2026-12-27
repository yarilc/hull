## MODIFIED Requirements

### Requirement: Bounded multiplexed proxy data transport
The multiplexed proxy transport SHALL bound stream, frame, queue and flow-control resources. Invalid protocol/state or channel failure SHALL fail closed without policy changes or descriptor transfer. Absence of incoming frames SHALL NOT expire an established channel; incomplete frames and individual operations SHALL retain finite deadlines. Stream-local failures and recoverable control congestion SHALL preserve unrelated streams on a healthy channel.

#### Scenario: Repeated and concurrent tunnels
- **WHEN** clients open concurrent tunnels or more sequential tunnels than the active concurrency limit
- **THEN** each logical connection independently passes authority, DNS and address checks
- **AND** TLS, streaming, supported WebSockets and backpressure operate within bounded resources

#### Scenario: Malformed transport and channel death
- **WHEN** clients send invalid versions, lengths, stream IDs, state transitions or credits, or the channel dies
- **THEN** affected operations fail closed with bounded sanitized diagnostics and no unfiltered reconnection
- **AND** the protocol exposes neither administration nor host descriptor transfer

#### Scenario: Resume after an idle prompt
- **WHEN** a healthy provider session has no open tunnels and receives no transport frames for longer than 300 seconds
- **THEN** the local proxy listener and original preconnected channel remain available
- **AND** a subsequent approved TLS request succeeds through that same channel without restarting the session
- **AND** inactivity alone imposes no session expiration or periodic traffic requirement

#### Scenario: An idle tunnel expires independently
- **WHEN** an individual tunnel exceeds its idle operation deadline and its peer acknowledges closure normally
- **THEN** that tunnel releases its resources without closing the shared channel or other tunnels
- **AND** a new approved request can use the existing channel

#### Scenario: A partial frame stalls
- **WHEN** a peer starts a frame but does not complete its header and declared payload within the finite frame completion deadline
- **THEN** the channel closes and pending operations terminate
- **AND** incremental partial progress does not extend that deadline indefinitely

#### Scenario: Idle channel loses its peer or is cancelled
- **WHEN** an established channel waiting for a new frame receives EOF, a transport error or session cancellation
- **THEN** its receiver terminates and owned channel resources are released
- **AND** outbound access remains closed without a replacement connection or a broader network mode

#### Scenario: One stream fails while another carries traffic
- **WHEN** a tunnel is cancelled, fails an individual operation, or exceeds its close-acknowledgement deadline while the shared transport remains healthy
- **THEN** its application-facing operations terminate within finite lifecycle bounds
- **AND** another authorized tunnel continues exchanging data and the original relay listener remains usable
- **AND** a subsequent authorized tunnel succeeds on the same channel when stream capacity is available

#### Scenario: Concurrent CONNECT and dependency requests
- **WHEN** a provider session uses both stream types through the same channel
- **THEN** each request passes the policy for its stream type
- **AND** mirror concurrency cannot consume the reserved provider capacity and failed mirror streams release resources without disrupting healthy CONNECT streams

#### Scenario: Stale transport revision
- **WHEN** installed egress components disagree on the supported transport revision or startup identity
- **THEN** restricted egress startup fails before the application executes

## ADDED Requirements

### Requirement: Streams carried by the multiplexed transport
Provider mode SHALL carry concurrent independently authorized CONNECT and mirror streams over its sole preconnected channel using a protected versioned protocol. Mirror mode SHALL carry its mirror streams, and the CONNECT streams that the project's tunnel grants admit, over its own sole preconnected channel with the same protocol, and SHALL refuse a CONNECT stream to any destination that no grant names. Sequential requests SHALL NOT be limited to a finite preopened socket pool.

#### Scenario: Mirror session uses a tunnel grant
- **WHEN** a qualified mirror session's project holds a tunnel grant for `github.com`, and a client reads dependencies through the mirror while it opens a CONNECT to `github.com:443`
- **THEN** the mirror streams and the CONNECT stream share the session's preconnected channel
- **AND** the CONNECT stream passes the exact destination, TLS server-name and address checks before it carries client bytes

#### Scenario: Mirror session refuses an ungranted CONNECT
- **WHEN** a mirror session receives a CONNECT to a destination that no tunnel grant of the project names
- **THEN** the proxy refuses that stream and records the denial in the session traffic log
- **AND** the channel and its other streams stay usable
