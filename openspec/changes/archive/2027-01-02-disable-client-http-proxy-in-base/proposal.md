# Proposal

## Why

Real-image runtime testing (`--mode runtime`) on `hull-jasper` failed `test_egress_session_engine_proxy_environment_readiness_nested_and_build` (`48/49` passed) because nested containers started from an egress session received the session's six loopback proxy variables (`HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY`, and their lowercase counterparts). Although the session engine server sets `http_proxy = false` in `launcher/engine/containers.conf`, `Containerfile.base` installs Debian `podman` without writing `/etc/containers/containers.conf`, so the remote `podman` client inside every product runtime image inherits Debian's default (`http_proxy = true` in `/usr/share/containers/containers.conf`) and forwards the session's proxy environment into every nested `podman run` container.

## What Changes

- Write `/etc/containers/containers.conf` with `[containers]\nhttp_proxy = false\n` and mode `0644` inside the existing base `RUN` step of `Containerfile.base`, keeping the shared base layer identical across all eight products without adding a build-context file or `.containerignore` entry.
- Add an inline build-time check in `Containerfile.base` verifying `/etc/containers/containers.conf` permissions (`0644`) and that `podman run --help` (with `CONTAINER_HOST`, `DOCKER_HOST`, and `CONTAINERS_CONF` unset) succeeds and no longer reports `--http-proxy` as `(default true)`.
- Add static recipe and mutation checks in `tests/test_image_pins.py` and `tests/test_products.py` rejecting missing `/etc/containers/containers.conf`, `http_proxy = true`, non-`0644` permissions, missing build-time verification, or product fragments overwriting `/etc/containers/containers.conf`.
- Extend `tests/engine_runtime_cases.py` (`test_egress_session_engine_proxy_environment_readiness_nested_and_build`) to verify explicit proxy opt-in (`podman run --http-proxy=true` and `podman build --network=host --build-arg HTTPS_PROXY=...`) alongside the default no-proxy check for nested runs and builds.
- Update `docs/templates/toolchains.md.tmpl`, `docs/network-contract.md`, and `CHANGELOG.md` (`[Unreleased]`) to document both the engine and runtime-image `containers.conf` defaults, the explicit opt-in flags, and the one-time stale runtime image rebuild/requalification triggered by changing `Containerfile.base`.

## Capabilities

### New Capabilities

<!-- None: this change extends existing runtime-image and session-container-engine capabilities. -->

### Modified Capabilities

- `runtime-image`: require `/etc/containers/containers.conf` (mode `0644`, `[containers] http_proxy = false`), its build-time verification, and static recipe checks rejecting removal or weakening.
- `session-container-engine`: require both the engine image and the runtime image `containers.conf` to disable default proxy forwarding so egress-session nested containers inherit neither engine nor session proxy variables by default, with explicit opt-in documented.

## Impact

- Shared runtime base recipe: `Containerfile.base` (assembled verbatim into all eight products: `hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-jasper`, `hull-opal`, `hull-quartz`, and `hull-slate`). Changing `Containerfile.base` changes `build-inputs-hash`, so all existing product runtime images read stale once and require rebuild and restricted-mode requalification via `--hull-setup` or `tools/product-tests.py --build`.
- Tests: `tests/test_image_pins.py`, `tests/test_products.py`, and `tests/engine_runtime_cases.py`.
- Documentation and changelog: `docs/templates/toolchains.md.tmpl`, `docs/network-contract.md`, and `CHANGELOG.md`.
- No changes to `launcher/engine/containers.conf`, `launcher/core.sh`, `.containerignore`, `setup/`, or `network/`.
