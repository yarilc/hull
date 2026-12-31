## MODIFIED Requirements

### Requirement: Base image updates preserve verified HTTPS bootstrap and unrelated pins

Updating the shared `node:24-bookworm-slim` digest SHALL preserve verified HTTPS Debian package bootstrapping (using Node.js built-in root certificates plus optional `build-ca` secret, with no plaintext HTTP and no persisted bootstrap residue) and SHALL NOT alter unrelated pinned CLI versions, OpenSpec versions, or helper image digests.

#### Scenario: Static image-pin and transport checks pass after base update

- **WHEN** the monorepo's credential-free image-pin and alignment suites and the host suites of every product test tree (`python3 -I tools/product-tests.py --product all`) run after updating the base digest
- **THEN** they pass without relaxing HTTPS transport, `WORKDIR`, or package-pinning assertions
- **AND** the OpenSpec toolchain and every agent CLI version remain at their prior pinned values
