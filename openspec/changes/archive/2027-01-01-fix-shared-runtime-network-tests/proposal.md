# Proposal

## Why

The operator's 2027-01-01 Jasper runtime and network runs on an enforcing SELinux Podman Machine exposed failures in shared runtime fixtures and network transport behavior. All Jasper-specific cases passed, but the shared suites reported four runtime failures and thirteen network failures plus one error.

## What Changes

- Prepare private, container-accessible test trees and workspaces at safe guest mount paths on native and SELinux hosts while honoring explicit test temporary storage.
- Make fault injection shims compatible with the qualification environment and ensure subprocess resources are released on failing assertions.
- Run the shared guarded shell argument and engine lifecycle cases through the correct entry points, qualification gate and stdin synchronization.
- Preserve completed multiplexed response bytes through graceful stream completion, and distinguish transport failures after TLS admission from policy and TLS rejections in trusted traffic records.
- Add host regression coverage and retain real-image runtime and network coverage across all products.

## Capabilities

### New Capabilities

### Modified Capabilities

- `product-assembly`: clarify runtime test tree staging on unsafe or container-inaccessible host paths.
- `network-egress`: require graceful stream completion to deliver admitted response bytes while retaining bounded close-state validation.
- `egress-traffic-log`: clarify the close record for a transport failure after a tunnel has passed TLS admission.
- `local-egress-endpoints`: clarify complete response delivery and endpoint identity for admitted HTTPS tunnel closure.

## Impact

Shared test runner, runtime fixtures, mux and proxy, host regression suites, launcher test map and unreleased changelog. Runtime and proxy images must be refreshed and qualification rerun for changed protected code. The operator's two original log files are read-only evidence.
