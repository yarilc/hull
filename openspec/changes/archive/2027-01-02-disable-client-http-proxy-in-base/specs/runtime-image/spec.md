## ADDED Requirements

### Requirement: Podman client disables proxy forwarding by default
The runtime image SHALL write `/etc/containers/containers.conf` with mode `0644` setting `http_proxy = false` under `[containers]` so the remote `podman` client does not forward session proxy variables into nested containers by default. Callers MAY still opt in with `--http-proxy=true`, `-e`, or `--build-arg`. The image build SHALL check that `podman run --help` no longer defaults `--http-proxy` to `true`, and unit tests SHALL reject removal or misconfiguration.

#### Scenario: Default nested run receives no session proxy variables
- **WHEN** an egress session with loopback proxy variables runs `podman run --rm --network=none <image> ...` without proxy flags
- **THEN** the nested container environment holds no proxy variable

#### Scenario: Explicit proxy opt-in remains available
- **WHEN** an egress session runs `podman run --http-proxy=true`, `podman run -e HTTPS_PROXY=...`, `podman build --network=host --build-arg HTTPS_PROXY=...`, or `podman build --network=host --http-proxy=true`
- **THEN** the requested proxy variables reach the nested container or build `RUN` step

#### Scenario: Non-root session user reads client configuration
- **WHEN** a non-root session user inspects `/etc/containers/containers.conf` inside a container started from the runtime image
- **THEN** the file exists with mode `0644` and sets `http_proxy = false` under `[containers]`

#### Scenario: Build fails if client still defaults http_proxy to true
- **WHEN** a base image or package update causes `podman run --help` to report `--http-proxy` with `(default true)` or fail to parse `/etc/containers/containers.conf`
- **THEN** the runtime image build fails before the image is created

#### Scenario: Missing or weakened client configuration is rejected by tests
- **WHEN** the image recipe omits `/etc/containers/containers.conf`, sets `http_proxy = true`, omits mode `0644`, drops the build-time check, or a product fragment overwrites `/etc/containers/containers.conf`
- **THEN** the credential-free unit suite fails and names the violation
