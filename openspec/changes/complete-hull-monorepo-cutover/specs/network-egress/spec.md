# Spec Delta

## ADDED Requirements

### Requirement: Agent-neutral shared components across the products
The shared network sandbox, setup and launcher components, the shared tests and the compiled guard SHALL contain no agent-specific identifiers: neither those of the product under test nor those that any `products/*/agent/profile.json` of the monorepo declares. In-container paths, the guard binary name and the multiplex protocol marker SHALL be agent-neutral. Host-visible images, labels, variables and installation paths SHALL stay per-product, as declared by the profile.

#### Scenario: Shared components contain an agent identifier
- **WHEN** a shared file contains an identifier that the profile of the product under test declares, outside the documented allow-list
- **THEN** the alignment test fails

#### Scenario: Shared components contain another product's identifier
- **WHEN** a shared file contains an identifier that a product definition under `products/` declares
- **THEN** the alignment test fails naming the file and line
- **AND** the check reads only the monorepo checkout, needs no sibling checkout and is never skipped

#### Scenario: Two products on the same host
- **WHEN** two products using different profiles run restricted sessions or qualification concurrently
- **THEN** each creates, inspects and cleans up only resources carrying its own profile's labels and image names

#### Scenario: Unchanged operator interface
- **WHEN** an existing user runs a product with the same environment variables, images and saved setup preferences after requalification
- **THEN** modes, profiles, hosts, defaults, hardening and diagnostics behave as before the change

### Requirement: Evidence and shared egress contract documentation
Documentation SHALL map N01–N14 to implementation and acceptance, publish the portable mode/profile contract and date/version endpoint inventories. `docs/network-contract.md` SHALL document the shared egress contract and its evidence, without a per-repository parity table or wrapper parity checklist. Validation SHALL distinguish synthetic enforcement, real-rootless bypass checks, and authenticated provider compatibility. Untested checks SHALL remain unavailable.

#### Scenario: Provider profile readiness
- **WHEN** a profile is declared verified for a CLI/authentication version
- **THEN** evidence covers login, token refresh, streaming, long-lived requests, supported WebSockets, proxy/CA behavior, shell and native permission modes
- **AND** credential-free bypass tests separately cover DNS/UDP/IPv6, direct IP/ports, deceptive hosts, redirects, host/LAN/metadata, administration, concurrency, leftover delegation opt-in rejection, containment of the session container engine and its nested containers, failure closure, and cleanup
- **AND** IPC evidence covers existing and late-created host sockets, persistent socket placement, aliases, explicit datagram sends, abstract endpoints, inherited descriptors, compat/x32 and asynchronous syscall bypasses, pair retargeting, descendant enforcement, denied private named listeners, permitted pairs/loopback, ordinary files and alternate host transports

#### Scenario: Real API key unavailable during acceptance
- **WHEN** API-key support has mandatory synthetic client/policy/proxy coverage but no real API key is available
- **THEN** the real-key compatibility check is optional, recorded as unavailable and excluded from mandatory change completion
- **AND** API-key support remains implemented, account use does not depend on that key, and no real-provider verification is claimed without actual evidence
- **AND** mandatory enforcement tests and separate account acceptance are not waived

#### Scenario: Target environment and historical component passes
- **WHEN** a user reviews the measured WSL ABI-3 environment or passes collected before the revised guard exists
- **THEN** documentation identifies WSL as the required initial target, separates measured enforcement from remaining validation gaps, and labels historical passes as component evidence
- **AND** ABI-3 prerequisites, additive filter/protocol identity, named Unix IPC limitations and actual acceptance results are stated separately

#### Scenario: User reviews limits
- **WHEN** a user reads the network documentation
- **THEN** it explains that allowed services can receive session data, remote provider tools are outside local filtering, and runtime filtering does not constrain host-side image pulls or builds
- **AND** no product is claimed implemented or verified without its own recorded evidence

#### Scenario: Contract without per-repository parity
- **WHEN** a maintainer reads `docs/network-contract.md`
- **THEN** it holds the shared egress contract, the acceptance maps and the limits, with no per-repository parity table, wrapper parity checklist or sibling-wrapper instruction
- **AND** product-specific network profiles are documented in each product's guides under `products/<name>/docs/`

## REMOVED Requirements

### Requirement: Agent-neutral shared sandbox components
**Reason**: Its scan takes the identifiers of sibling wrapper checkouts and is skipped without them; the monorepo holds every product definition.
**Migration**: "Agent-neutral shared components across the products".

### Requirement: Evidence and common contract documentation
**Reason**: It publishes a sibling-wrapper parity status, which the monorepo no longer keeps.
**Migration**: "Evidence and shared egress contract documentation".
