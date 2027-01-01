# Spec Delta

## MODIFIED Requirements

### Requirement: Bounded stream closing state
Provider transport SHALL bound state retained for closing tunnels and validate legal late frames without delivering them to another tunnel. Missing close acknowledgement SHALL NOT alone close the shared channel. Exhausted closing-state capacity SHALL prevent further local admission without discarding validation state or disrupting established healthy tunnels.

#### Scenario: Acknowledgement arrives after local close expiry
- **WHEN** a locally closed tunnel receives a delayed acknowledgement after its caller has stopped waiting
- **THEN** the remaining closing state is released exactly once
- **AND** the channel remains usable and the released capacity can admit another authorized tunnel

#### Scenario: Data and response frames cross a local close
- **WHEN** valid in-flight data, an outstanding open response, credit or half-close arrives for a retained closing tunnel
- **THEN** the transport validates the frame against that tunnel's state and remaining credit
- **AND** discarded data is neither delivered to another tunnel nor granted fresh receive credit
- **AND** an invalid transition or credit violation still fails closed

#### Scenario: Repeated missing acknowledgements exhaust capacity
- **WHEN** unacknowledged closing tunnels reach the finite retention limit
- **THEN** further local tunnel admission fails within a finite bound without closing healthy established tunnels
- **AND** retained state, payload buffers, worker tasks and control work remain bounded independently of the number of attempted connections
- **AND** acknowledgement or channel teardown releases the corresponding retained state

#### Scenario: Retired or unknown identifiers receive frames
- **WHEN** a frame references a fully retired or never-issued tunnel identifier
- **THEN** only explicitly permitted idempotent terminal frames for known retired identifiers are tolerated
- **AND** identifiers are never reused and arbitrary late data is not silently accepted

#### Scenario: Graceful completion with outstanding response bytes
- **WHEN** an admitted stream ends successfully after sending response data and a half-close while the peer has yet to consume all data
- **THEN** every sent byte reaches the peer in order before normal stream retirement, within the existing flow-control and lifecycle bounds
- **AND** a cancelled or stalled stream releases its resources without disrupting healthy streams or admitting invalid late frames
