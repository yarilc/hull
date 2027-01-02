## ADDED Requirements

### Requirement: Session client matches engine proxy default
Both the session engine's `containers.conf` and the runtime image's `/etc/containers/containers.conf` SHALL set `http_proxy = false` under `[containers]` so nested containers started from an egress session receive neither the engine's nor the session's proxy variables by default. `docs/toolchains.md` and `docs/network-contract.md` SHALL document both defaults and the explicit opt-in flags for nested runs and `--network=host` builds.

#### Scenario: Egress session nested container receives no proxy variables by default
- **WHEN** an egress session (`mirror`, `audited`, or `provider`) starts a nested container through `CONTAINER_HOST` without proxy flags
- **THEN** neither the session container's nor the session engine's proxy variables appear in the nested container environment

#### Scenario: Documentation covers both client and engine defaults
- **WHEN** an operator reads the container-tests section of `docs/toolchains.md` or the session container engine section of `docs/network-contract.md`
- **THEN** both state that `http_proxy = false` is set in both the session engine and runtime image `/etc/containers/containers.conf`, and name `--http-proxy=true`, `-e`, and `--build-arg` as explicit opt-ins
