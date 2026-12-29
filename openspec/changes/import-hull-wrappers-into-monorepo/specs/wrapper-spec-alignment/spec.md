# Spec Delta

## ADDED Requirements

### Requirement: Agent capabilities stay in hull-core
`tools/spec-classes.json` SHALL class each `agent-<name>` capability as `family`. A reference unit test SHALL fail when a product other than the reference has no `agent-<name>` capability, or when an `agent-<name>` capability names no product of `products/`. A wrapper SHALL need no departure for these capabilities.

#### Scenario: Agent product without its capability
- **WHEN** `products/` holds an agent product and `openspec/specs/` lacks its `agent-<name>` capability
- **THEN** the reference unit test fails and names the product

#### Scenario: Capability without a product
- **WHEN** `openspec/specs/agent-example/spec.md` exists and `products/example/` does not
- **THEN** the reference unit test fails and names the capability

#### Scenario: Next wrapper adoption
- **WHEN** a wrapper adopts a reference tag whose manifest lists the agent capabilities as family capabilities
- **THEN** the wrapper's specs check passes without a new exception, because the wrapper holds no spec of those capabilities
