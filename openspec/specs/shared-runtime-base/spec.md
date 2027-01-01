# shared-runtime-base Specification

## Purpose

Defines the family-wide contract for the shared digest-pinned `docker.io/library/node:24-bookworm-slim` runtime base image in `Containerfile.base` of the monorepo `hull`, from which every Hull product image starts, ensuring lockstep updates, multi-architecture manifest coverage, and maintenance-gated rebuilds.

## Requirements

### Requirement: Hull products share one digest-pinned runtime base

`Containerfile.base` in the monorepo `hull` SHALL pin its `FROM` line to a registry digest of `docker.io/library/node:24-bookworm-slim`. The image of every product (`hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-jasper`, `hull-opal`, `hull-quartz` and `hull-slate`) SHALL start from that line through assembly. Floating tags without a `@sha256:` digest SHALL NOT be used.

#### Scenario: Family-wide base digest alignment

- **WHEN** an operator inspects `Containerfile.base` and the `Containerfile` of every assembled product tree
- **THEN** every product `Containerfile` declares the same `FROM docker.io/library/node:24-bookworm-slim@sha256:<digest>` line as `Containerfile.base`
- **AND** after a base update no assembled product tree retains the previous digest in its `Containerfile`

#### Scenario: Unpinned base image rejected

- **WHEN** `Containerfile.base` references `docker.io/library/node:24-bookworm-slim` without a `@sha256:` digest
- **THEN** the monorepo's image-pin unit tests fail
### Requirement: Pinned base digest resolves to a multi-architecture manifest index

The pinned `docker.io/library/node:24-bookworm-slim` digest SHALL reference an OCI image index or Docker manifest list that provides both `linux/amd64` and `linux/arm64` platform manifests, so builds succeed on both x86_64 and Apple Silicon / ARM64 hosts.

#### Scenario: Both supported architectures are present in the manifest index

- **WHEN** the pinned digest is resolved against `registry-1.docker.io`
- **THEN** the manifest index contains valid platform manifests for both `linux/amd64` and `linux/arm64`
- **AND** the image for each platform contains the Node.js 24 release that the base update records

### Requirement: Base image updates preserve verified HTTPS bootstrap and unrelated pins

Updating the shared `node:24-bookworm-slim` digest SHALL preserve verified HTTPS Debian package bootstrapping (using Node.js built-in root certificates plus optional `build-ca` secret, with no plaintext HTTP and no persisted bootstrap residue) and SHALL NOT alter unrelated pinned CLI versions, OpenSpec versions, or helper image digests.

#### Scenario: Static image-pin and transport checks pass after base update

- **WHEN** the monorepo's credential-free image-pin and alignment suites and the host suites of every product test tree (`python3 -I tools/product-tests.py --product all`) run after updating the base digest
- **THEN** they pass without relaxing HTTPS transport, `WORKDIR`, or package-pinning assertions
- **AND** the OpenSpec toolchain and every agent CLI version remain at their prior pinned values

### Requirement: Base image updates follow explicit maintenance and validation recording
A change of the base digest in `Containerfile.base` SHALL record its outcome in the update's commit message, and its admission table in the next release record under `docs/validation/`. Any local image rebuild or restricted-mode requalification SHALL require explicit maintenance consent (`<PREFIX>_MAINTENANCE=1`).

#### Scenario: Stale image refused until maintenance rebuild

- **WHEN** an operator launches a product whose local image was built from the previous base digest without running a maintenance rebuild
- **THEN** the launcher rejects the stale image based on `build-inputs-hash` and instructs the operator to rebuild under `<PREFIX>_MAINTENANCE=1`

#### Scenario: Validation log records the base digest update

- **WHEN** the base digest update lands in the monorepo
- **THEN** its commit message names the new digest and the checks executed
- **AND** the next release record names the digest in its admission table, with any rebuild or runtime verification deferred to a host with full build and runtime capability
