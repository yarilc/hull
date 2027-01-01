# Proposal

## Why

Hull currently packages seven products (`hull-core` plus six AI coding agent wrappers) inside one shared rootless Podman, Landlock/seccomp, and egress-proxy architecture, but has no product for Mistral AI's Mistral Vibe CLI (`vibe`). Adding `hull-jasper` brings Mistral Vibe into the monorepo with the same isolation, pinned-input discipline, deterministic assembly, and guided setup as the existing six agent wrappers.

## What Changes

- Add the `hull-jasper` product definition under `products/hull-jasper/` for Mistral Vibe CLI (`vibe`), using prefix `HULL_JASPER`, label namespace `io.hull-jasper`, native configuration directory `~/.vibe` (`VIBE_HOME`), and approval-bypass variable `HULL_JASPER_YOLO`.
- Add `products/hull-jasper/Containerfile.agent` installing two pinned upstream inputs on top of the unchanged shared `Containerfile.base`:
  - Standalone CPython 3.14 (`python-build-standalone` `3.14.11+20261215`, per-architecture HTTPS URLs and SHA-256 verification with optional `build-ca` secret), because `Containerfile.base` provides Debian 12 with Python 3.11 while `mistral-vibe` requires Python `>=3.12`.
  - `mistral-vibe==3.2.10` installed from PyPI binary wheels (`pip install --no-cache-dir --only-binary=:all:`) into a dedicated virtual environment (`/opt/vibe-venv`, symlinked to `/usr/local/bin/vibe`) with temporary `PIP_CERT` handling of the optional `build-ca` secret and no extra Debian apt packages beyond `Containerfile.base`.
- Define separate protected provider profiles in `products/hull-jasper/agent/policies/default.json`:
  - `mistral-account` (`account` method, `login_args: ["--setup"]`, RFC 8628 device flow): `auth.mistral.ai`, `api.mistral.ai`, and `console.mistral.ai` on port `443`.
  - `mistral-api` (`api` method, `credential_env: "MISTRAL_API_KEY"`): `api.mistral.ai` on port `443` only, with `MISTRAL_API_KEY` forwarded by name only in `provider` mode with `mistral-api`.
- Configure fixed session and provider environment variables in `products/hull-jasper/agent/profile.json` (`VIBE_TOKEN_STORE=file`, `VIBE_CLI_OIDC_FLOW=device`, `VIBE_EXPERIMENTAL_SHARED_APP_SERVER=0`, `VIBE_ENABLE_UPDATE_CHECKS=false` for every session; `VIBE_DISABLE_EXTERNAL_MONITORING=1`, `VIBE_ENABLE_TELEMETRY=false` in `provider` mode; `DBUS_SESSION_BUS_ADDRESS` unset; `VIBE_` and `MISTRAL_` protected) and add `products/hull-jasper/agent/hooks.sh` to apply `--auto-approve` only to interactive and prompt sessions when `HULL_JASPER_YOLO` is enabled.
- Add product documentation (`products/hull-jasper/docs/mistral-vibe.md`, `agent/help.txt`, `agent/readme-notes.md`, `agent/setup-notes.md`) and product-specific tests under `tests/products/hull-jasper/`.
- Wire `hull-jasper` across the monorepo as the eighth product (16 release archives): `setup/family-paths.json`, `tools/update-inputs.json` (tracking both `mistral-vibe` and `cpython-3.14`), `tools/test-areas.json`, `tools/render_docs.py` (reporting `pypi.org` and `files.pythonhosted.org` for `pip install` fragments), `README.md`, `AGENTS.md`, `docs/network-contract.md`, `docs/release-cycles.md`, `docs/launcher-test-map.md`, and shared test suites (`tests/test_products.py`, `tests/test_areas.py`, `tests/test_render_docs.py`, `tests/test_update_check.py`, `tests/test_release_run.py`).
- Extend static product checks in `tests/test_products.py` so `cli_pin_problems()` handles auxiliary runtime dependency `ARG *_VERSION=` pins (`CPYTHON_VERSION`) alongside the CLI version pin without weakening non-floating enforcement, add `pip_ca_problems()` mirroring `npm_ca_problems()` for `pip install` build-CA trust, and update `agent_capability_problems()` / `AgentCapabilities` so a non-reference product's `agent-<name>` capability is accepted from either `openspec/specs/` or an active (non-`archive`) change under `openspec/changes/*/specs/` pending sync/archive while still rejecting orphan main capabilities.

## Capabilities

### New Capabilities
- `agent-hull-jasper`: Mistral Vibe CLI product rules covering `HULL_JASPER_YOLO` (`--auto-approve` scoping), separate `mistral-account` and `mistral-api` provider profiles, operator account-profile verification and reduction evidence, fixed session and provider environment controls, Vibe state paths, and runtime image inputs and build-CA trust.

### Modified Capabilities
- `product-naming`: Add `hull-jasper` and prefix suffix `JASPER` to the Hull family product inventory (now eight products).
- `shared-runtime-base`: Include `hull-jasper` among the Hull products sharing the digest-pinned `Containerfile.base` runtime base.
- `product-assembly`: Update the product definition inventory, isolation, fragment, and landing-page requirements from seven products to eight (`hull-core` plus seven agent products).
- `github-releases`: Update monorepo packaging and CI scenarios from seven products (14 archives) to eight products (16 archives).
- `release-cycles`: Update the family release requirement from seven Hull products to eight Hull products.
- `upstream-update-check`: Cover `products/hull-jasper/Containerfile.agent` owning `mistral-vibe` alongside its tracked auxiliary `cpython-3.14` runtime pin in `tools/update-inputs.json`.

## Impact

- New product definition tree: `products/hull-jasper/` (`Containerfile.agent`, `agent/profile.json`, `agent/policies/default.json`, `agent/hooks.sh`, `agent/help.txt`, `agent/readme-notes.md`, `agent/setup-notes.md`, `docs/mistral-vibe.md`).
- New product test suite: `tests/products/hull-jasper/` (`test_image_pins_agent.py`, `test_wrapper_agent.py`, `test_setup_wrapper_agent.py`, `test_runtime_agent.py`, `test_setup_runtime_agent.py`, `test_network_runtime_agent.py`).
- Shared monorepo wiring and tests: `setup/family-paths.json`, `tools/update-inputs.json`, `tools/test-areas.json`, `tools/render_docs.py`, `README.md`, `AGENTS.md`, `docs/{network-contract,release-cycles,launcher-test-map}.md`, and `tests/test_{products,areas,render_docs,update_check,release_run}.py`.
- Shared `Containerfile.base`, `launcher/core.sh`, `network/guard.c`, and all seven existing products' assembled outputs remain functionally unchanged.
