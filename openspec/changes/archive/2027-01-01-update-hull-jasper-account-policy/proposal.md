# Proposal

## Why

Operator verification on 2027-01-01 showed that Mistral Vibe account sign-in and ordinary requests worked on macOS and Windows, with one denied startup connection to `chat.mistral.ai:443` on each platform. The account policy needs to admit the managed configuration endpoint under a reviewed revision while preserving the API key profile's exact destination boundary.

## What Changes

- Add `chat.mistral.ai:443` to `mistral-account` under policy revision `mistral-2027-01-01-v2`.
- Retain the single destination `api.mistral.ai:443` for `mistral-api`, the shared exclusions, and the existing authentication and environment controls.
- Record the operator's measured results and distinguish them from pending post-revision account, refresh, and API key verification.
- Align product guidance, rendered help and documentation, tests, changelog, and shared workspace memory with the revised policy.

## Capabilities

### New Capabilities

### Modified Capabilities

- `agent-hull-jasper`: amend Separate Mistral authentication profiles with the exact account inventory and profile-specific exclusions.

## Impact

- Jasper product profile, default protected policy, and Mistral Vibe product guide.
- Credential-free product tests, generated documentation, and maintainer changelog.
- Shared agent memory for the eight-product monorepo and the remaining operator follow-ups.
- Protected installation refresh and qualification for the new policy and profile identity.
