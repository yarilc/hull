# Design

## Context

See `proposal.md` for motivation and scope. `hull` defines every product declaratively under `products/<name>/` and assembles each product tree from the shared root components (`Containerfile.base`, `launcher/core.sh`, `network/`, `setup/`, `entry/`, `docs/templates/`).

The primary technical constraint for Mistral Vibe CLI (`mistral-vibe`) is Python runtime compatibility: `Containerfile.base` is pinned to `docker.io/library/node:24-bookworm-slim` (Debian 12, shipping Python 3.11), whereas `mistral-vibe` declares `Requires-Python: >=3.12`. Adding `hull-jasper` therefore introduces a product-local standalone CPython runtime alongside the agent CLI pin in `products/hull-jasper/Containerfile.agent`, while keeping `Containerfile.base`, `launcher/core.sh`, and the seven existing products unchanged.

## Goals / Non-Goals

**Goals:**
- Define `hull-jasper` purely through a standard product definition under `products/hull-jasper/` with no product-specific branches in shared runtime code (`launcher/`, `network/`, `setup/`, `entry/`, `docs/templates/`).
- Pin both `mistral-vibe==3.2.10` and standalone CPython `3.14.11+20261215` with deterministic per-architecture verification, binary-only wheel installation, optional `build-ca` secret trust, and full `tools/update-check.py` inventory coverage.
- Run Mistral Vibe inside Hull's Landlock/seccomp/egress-proxy boundary without OS keyring access, without loopback OIDC callback listeners, without shared Unix-socket app servers, and with optional monitoring/update/experiment traffic disabled by supported controls.
- Wire `hull-jasper` into every monorepo registry, test selector area, landing page, documentation check, and test suite for eight products (16 release archives).

**Non-Goals:**
- Upgrading or replacing Debian 12 / Python 3.11 in `Containerfile.base` for other products.
- Supporting browser-callback OIDC (`http://127.0.0.1:8766/callback`) or OS keyring / D-Bus Secret Service credential stores inside containers.
- Adding regional API origins (`api.eu.mistral.ai`, `api.us.mistral.ai`) or cloud-managed org config (`chat.mistral.ai`) to the default protected profiles; operators needing them can define a reviewed custom policy profile.
- Performing real-account or real-API-key Mistral checks in automated tests.

## Static Spike Record

Before writing this plan, pre-collected release metadata (`.scratch/jasper-spike/`) was combined with targeted static verification in an isolated container (`aarch64` Linux, audited HTTPS egress, no credentials, disposable scratch cleaned up afterwards).

### 1. Upstream Input Admission (verified 2027-01-01)

| Input | Version / Release | Published (UTC) | Age at check | Vulnerabilities / License |
| --- | --- | --- | --- | --- |
| `mistral-vibe` (PyPI + GitHub `mistralai/mistral-vibe`) | `3.2.10` (`v3.2.10`) | PyPI `2026-12-30T17:56:41Z`; GitHub `2026-12-30T17:36:17Z` | 43.1 h (`>= 36 h`) | OSV: 0 advisories; Apache-2.0; `Requires-Python: >=3.12` |
| `python-build-standalone` (`astral-sh/python-build-standalone`) | `3.14.11+20261215` (tag `20261215`) | `2026-12-15T21:46:23Z` | 399.3 h (`>= 36 h`) | CPython 3.14 security support ends `2030-10` (`https://devguide.python.org/versions/`, PEP 745) |

Verified `python-build-standalone` `20261215` `install_only` URLs and SHA-256 digests:
- `x86_64`: `https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.14.11%2B20261215-x86_64-unknown-linux-gnu-install_only.tar.gz` — SHA-256 `a4077fcbc4043af06bde0e6739bacc660dcbacb52d39d0f69287031f6113d018`
- `aarch64`: `https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.14.11%2B20261215-aarch64-unknown-linux-gnu-install_only.tar.gz` — SHA-256 `5426f31ae33f3ace9fed4fea4a381ba8d2592792778933de9e44ca20e2a1805c`

### 2. Binary Wheel Resolution and Shared Libraries

- `pip install --dry-run --only-binary=:all: mistral-vibe==3.2.10` targeting Python 3.14 on glibc 2.36 (`manylinux_2_36`, `manylinux_2_28`, `manylinux2014`) resolved 97 packages (17 platform wheels, 0 source distributions) for **both** `x86_64` and `aarch64`.
- Installed `mistral-vibe==3.2.10` into a disposable CPython `3.14.11+20261215` virtual environment on `aarch64`: `vibe --version` exited 0 offline printing `vibe 3.2.10`.
- Parsed ELF headers (`PT_INTERP`, `DT_NEEDED`, `VERNEED`) of `vibe/_bin/vibe-rs`, `mistralai_vibe_local_harness/_native.abi3.so` (both `x86_64` and `aarch64` wheels), and every `.so` across the installed 97-package environment:
  - Dynamic dependencies are limited to `libc.so.6` (`<= GLIBC_2.28`), `libm.so.6`, `libpthread.so.0`, `libdl.so.2`, `libgcc_s.so.1`, `libstdc++.so.6`, and the platform dynamic loader.
  - All are present in `Containerfile.base` (Debian 12 glibc 2.36); **no extra Debian apt packages are required**.

### 3. Host Inventory (`mistral-vibe==3.2.10`)

Inspected Python source modules in `mistral_vibe-3.2.10` (`vibe/setup/auth/`, `vibe/app_server/`, `vibe/core/config/`, `vibe/core/experiments/`, `vibe/observability/sentry.py`, `vibe/core/telemetry/`) and literal URLs/environment strings in `vibe/_bin/vibe-rs`:

| Host | Port | Role in `mistral-vibe 3.2.10` | Disposition |
| --- | --- | --- | --- |
| `auth.mistral.ai` | 443 | Built-in OIDC issuer (`_DEFAULT_ISSUER`): discovery, RFC 8628 device auth, token exchange/refresh, JWKS, revocation | Allowed in `mistral-account` |
| `api.mistral.ai` | 443 | Default Mistral API audience, `/v1` completions, `/v1/users/me/organizations`, `/v1/users/me/workspaces`, `/model-catalog`, `/v1/billing/*`, connectors | Allowed in `mistral-account` and `mistral-api` |
| `console.mistral.ai` | 443 | OIDC account context (`GET /api/vibe/account-context`) and API key whoami (`GET /api/vibe/whoami`) for plan/entitlement lookup and tenant domain discovery; fail-open on unavailable | Allowed in `mistral-account`; denied in `mistral-api` (minimal API host) |
| `chat.mistral.ai` | 443 | Fail-open cloud-managed org config (`GET /api/v1/code/managed-config`) and browser privacy links | Denied by default |
| `api.eu.mistral.ai`, `api.us.mistral.ai` | 443 | Regional Mistral API origins (`regional_api_origins`) | Denied by default; document for custom policy extension |
| `experiments.mistral.services` | 443 | GrowthBook feature experiments | Denied; disabled via `VIBE_DISABLE_EXTERNAL_MONITORING=1` |
| `o4507101628137472.ingest.de.sentry.io` | 443 | Sentry crash reporting (Python and `vibe-rs`) | Denied; disabled via `VIBE_DISABLE_EXTERNAL_MONITORING=1` |
| `pypi.org` | 443 | `vibe-rs` `PyPIUpdateGateway` version checks | Denied; disabled via `VIBE_ENABLE_UPDATE_CHECKS=false` |
| `admin.mistral.ai`, `docs.mistral.ai`, `mistral.ai` | 443 | Informational browser links only | Denied |

### 4. Runtime Controls, CLI Flags, and Paths

- **OIDC device flow & onboarding:** `VIBE_CLI_OIDC_FLOW=device` forces RFC 8628 device authorization (`_oidc_config.py`). `vibe --setup` runs the standalone onboarding/sign-in wizard (`setup/*` RPCs) and exits upon completion without opening a full TUI session, making `login_args: ["--setup"]` suitable for `--hull-setup`.
- **File token store:** `VIBE_TOKEN_STORE=file` forces atomic `0600` JSON storage under `$VIBE_HOME` (`oidc_tokens.json`, `mcp_oauth_tokens.json`) and places lock files beside `oidc_tokens.json` rather than using OS keyring or `XDG_RUNTIME_DIR`. Unsetting `DBUS_SESSION_BUS_ADDRESS` prevents `vibe-rs`'s `zbus-secret-service-keyring-store` or Python `keyring` from probing a host session bus.
- **Shared app server disabled:** `vibe/app_server/_shared_server.py` binds an `AF_UNIX` socket (`<key>.sock`), which Hull's Landlock/seccomp guard denies. `VIBE_EXPERIMENTAL_SHARED_APP_SERVER=0` forces a private stdio app server in every launch, overriding any cached `ui_startup_config.json` value.
- **External monitoring and update checks:** `VIBE_DISABLE_EXTERNAL_MONITORING=1` activates `set_external_monitoring_disabled(True)` in `vibe/app_server/stdio.py`, installs `ExternalMonitoringPolicyLayer` above `AdminConfigLayer` (enforcing `enable_telemetry=False`, `experiments.enable=False`, `enable_otel=False`, and `crash_reports_enabled=False` in `ConfigView`, which also gates `vibe-rs` Sentry), and short-circuits both `vibe/core/experiments/session.py` and `vibe/app_server/_target_preload.py` (`if is_external_monitoring_disabled(): return False`) before `VIBE_EXPERIMENTS__ENABLE` is ever inspected. `VIBE_ENABLE_UPDATE_CHECKS=false` disables `vibe-rs` PyPI checks, and `VIBE_ENABLE_TELEMETRY=false` reinforces `EnvironmentLayer`. Note that `VIBE_EXPERIMENTS__ENABLE` is intentionally omitted because it is redundant under `VIBE_DISABLE_EXTERNAL_MONITORING=1` and contains a double underscore rejected by `network/agent_profile.py`'s `ENV` pattern, keeping `network/agent_profile.py` untouched.
- **CLI approval bypass:** `vibe --auto-approve` (alias `--yolo`) auto-approves all tool executions. Top-level non-session flags (`-h`, `--help`, `-v`, `--version`, `--setup`, `--check-upgrade`) and subcommands (`help`, `mcp`, `config`, `logout`, `update`) must not receive `--auto-approve`.
- **State and execution paths:** `VIBE_HOME` overrides the default `~/.vibe` configuration directory (`vibe/utils/vibe_home.py`). `vibe` also supports `~/.agents` (`vibe/core/paths/_agents_home.py`), matching Hull's existing core opt-in `HULL_JASPER_AGENTS_DIR=1`. All native binaries (`vibe-rs`, `_native.abi3.so`) live read-only under `/opt/vibe-venv/`; nothing executes from `/tmp` or `/hull-home`, so `exec_tmp` remains `false`.

## Decisions

### D1. Product Profile and Environment Layout (`products/hull-jasper/agent/profile.json`)
- **Choice:**
  - `name: "hull-jasper"`, `display_name: "Mistral Vibe"`, `wrapper: "hull-jasper.sh"`, `env_prefix: "HULL_JASPER"`, `label_namespace: "io.hull-jasper"`, `harness: {"name": "Mistral Vibe CLI", "vendor": "Mistral AI"}`.
  - `identifiers: ["hull-jasper", "hull_jasper", "mistral", "vibe"]` (verified via `git grep` to have zero collisions across `network/`, `setup/`, `launcher/`, `.github/`, `docs/templates/`, and shared tests; omits the bare color word `jasper` per `product-naming`).
  - `native`: `home: "/hull-home"`, `command: "vibe"`, `config_dir_env: "VIBE_HOME"`, `approval_bypass_env: "HULL_JASPER_YOLO"`, `config_home: ".vibe"`, `shared_dirs: []`, `exec_tmp: false`, `protected_env: ["VIBE_", "MISTRAL_"]`.
  - `native.environment`:
    - `session`: `["VIBE_TOKEN_STORE=file", "VIBE_CLI_OIDC_FLOW=device", "VIBE_EXPERIMENTAL_SHARED_APP_SERVER=0", "VIBE_ENABLE_UPDATE_CHECKS=false"]`
    - `restricted`: `[]`
    - `provider`: `["VIBE_DISABLE_EXTERNAL_MONITORING=1", "VIBE_ENABLE_TELEMETRY=false"]`
    - `unset`: `["DBUS_SESSION_BUS_ADDRESS"]`
    - `reserved`: `["VIBE_TOKEN_STORE", "VIBE_CLI_OIDC_FLOW", "VIBE_EXPERIMENTAL_SHARED_APP_SERVER", "VIBE_ENABLE_UPDATE_CHECKS", "VIBE_DISABLE_EXTERNAL_MONITORING", "VIBE_ENABLE_TELEMETRY"]`
- **Alternatives considered:**
  - Using a custom `container-entrypoint.sh` wrapper (as `hull-cobalt` does) to inject environment variables or flags. Rejected because every required control is a declarative `VIBE_*` environment variable supported by `profile.json`'s `native.environment`, avoiding extra `install.files` and keeping `ENTRYPOINT ["vibe"]` minimal.
  - Enabling `exec_tmp: true`. Rejected because all native libraries and `vibe-rs` reside read-only under `/opt/vibe-venv/`; preserving `noexec` on `/tmp` and `/hull-home` keeps hardening stronger.

### D2. Authentication Profiles (`products/hull-jasper/agent/policies/default.json`)
- **Choice:**
  - `mistral-account` (`account` method, `login_args: ["--setup"]`): `auth.mistral.ai:443`, `api.mistral.ai:443`, `console.mistral.ai:443`, `disable_optional_traffic: true`.
  - `mistral-api` (`api` method, `credential_env: "MISTRAL_API_KEY"`): `api.mistral.ai:443`, `disable_optional_traffic: true`.
  - Policy metadata: `schema_version: 1`, `revision: "mistral-2027-01-01-v1"`, `source_date: "2027-01-01"`, `tested.cli: "3.2.10 (static wheel and vibe-rs endpoint inventory on 2027-01-01)"`, `tested.authentication: "unverified: operator Mistral account device-code sign-in, request, refresh and API key checks not yet run"`.
  - Because `vibe` persists `auth_mechanism.json` with `ignore_shell_api_key=True` after an OIDC login, product docs (`docs/mistral-vibe.md` and `agent/setup-notes.md`) document running `hull-jasper logout` or using isolated `HULL_JASPER_STATE_DIR` when switching from `mistral-account` to `mistral-api` on shared `~/.vibe`.
- **Alternatives considered:**
  - Omitting `console.mistral.ai` from `mistral-account`. Rejected for the initial profile because OIDC sign-in and account controllers query `console.mistral.ai/api/vibe/account-context` for plan, entitlement, and tenant domain discovery; denying it causes 5-second timeouts and `UNAVAILABLE` account status on startup. Any future reduction of `mistral-account` follows the same operator-run verification rule as `agent-hull-amber`.
  - Including `console.mistral.ai` in `mistral-api`. Rejected to preserve Hull's strict minimal API-host convention (`anthropic-api`, `openai-api`, `gemini-api`); `fetch_whoami` is explicitly fail-open on `console.mistral.ai` errors while completions go directly to `api.mistral.ai`.
  - Setting `VIBE_AUTH_MECHANISM=api_key` globally. Rejected because `native.environment.provider` applies to both provider profiles and would disable OIDC for `mistral-account`.

### D3. Approval Bypass Scoping (`products/hull-jasper/agent/hooks.sh`)
- **Choice:** Define only `agent_approval_bypass()` in `products/hull-jasper/agent/hooks.sh`. When `${#args[@]} > 0` and `${args[0]}` matches `-h|--help|-v|--version|--setup|--check-upgrade|help|mcp|config|logout|update`, return without setting `agent_bypass_args`; otherwise set `agent_bypass_args=(--auto-approve)`.
- **Alternatives considered:**
  - Unconditionally prepending `--auto-approve` to every `vibe` invocation. Rejected because basic setup enables `HULL_JASPER_YOLO=1` by default, which would inject `--auto-approve` into `hull-jasper --setup`, `hull-jasper logout`, `hull-jasper mcp`, `hull-jasper config`, and metadata flags.

### D4. Dual-Pinned `Containerfile.agent` Without Extra Apt Packages
- **Choice:** `products/hull-jasper/Containerfile.agent` follows `Containerfile.base` directly with:
  1. Pinned build arguments: `CPYTHON_VERSION=3.14.11+20261215`, `CPYTHON_URL_AMD64`, `CPYTHON_SHA256_AMD64`, `CPYTHON_URL_ARM64`, `CPYTHON_SHA256_ARM64`, and `MISTRAL_VIBE_VERSION=3.2.10`.
  2. `RUN --mount=type=secret,id=build-ca,required=false` downloading the architecture-matched CPython 3.14 `install_only` tarball with `curl --fail --show-error --silent --location --proto-redir '=https' --cacert /tmp/cpython/ca.pem` (built from `/etc/ssl/certs/ca-certificates.crt` plus guarded `/run/secrets/build-ca` append), verifying `sha256sum --check --strict -`, extracting into `/opt/cpython` (with `umask 0022`), and removing `/tmp/cpython` in the same `RUN` step.
  3. `RUN --mount=type=secret,id=build-ca,required=false` creating `/tmp/pip-ca.pem` from `/etc/ssl/certs/ca-certificates.crt` plus guarded `/run/secrets/build-ca` append, creating `/opt/vibe-venv` via `/opt/cpython/bin/python3 -m venv /opt/vibe-venv`, running `PIP_CERT=/tmp/pip-ca.pem /opt/vibe-venv/bin/pip install --no-cache-dir --only-binary=:all: "mistral-vibe==${MISTRAL_VIBE_VERSION}"`, removing `/tmp/pip-ca.pem`, symlinking `/opt/vibe-venv/bin/vibe` to `/usr/local/bin/vibe`, verifying `/usr/local/bin/vibe --version` matches `${MISTRAL_VIBE_VERSION}`, and resetting `/hull-home` (`rm -rf /hull-home && mkdir -m 1777 /hull-home`) in the same `RUN` step.
  4. Standard `COPY network/relay.py network/mux.py network/revisions.py /opt/hull-egress/` and `RUN chmod 644 ...`, `ENV` defaults (`VIBE_HOME=/hull-home/.vibe`, `VIBE_TOKEN_STORE=file`, `VIBE_CLI_OIDC_FLOW=device`, `VIBE_EXPERIMENTAL_SHARED_APP_SERVER=0`, `VIBE_ENABLE_UPDATE_CHECKS=false`), `WORKDIR /workspace`, `ENTRYPOINT ["vibe"]`.
- **Alternatives considered:**
  - Installing Python 3.12+ via Debian testing/backports or `deadsnakes` apt repositories. Rejected: breaks Debian 12 apt pinning and introduces unpinned external apt repositories.
  - Using `uv` to fetch Python and install `mistral-vibe`. Rejected: introduces a third upstream binary pin (`uv`) and extra build-CA wiring when `curl` + `sha256sum` + `python-build-standalone` + `venv` + `pip --only-binary=:all:` already reuse Hull's verified download patterns with zero extra tools.
  - Installing `python3.14` in `Containerfile.base`. Rejected: violates `product-assembly` ("`Containerfile.base` SHALL hold only the steps every product needs") and would bloat all seven unrelated products.

### D5. Build-CA Static Checks for `pip install` (`pip_ca_problems`)
- **Choice:**
  - Existing `download_problems()` in `tests/test_products.py` validates the CPython `curl` download (`--mount=type=secret,id=build-ca,required=false`, `--proto-redir '=https'`, `--cacert`, guarded append, bundle removal, `sha256sum --check`, per-arch 64-hex SHA-256, `uname -m`).
  - Add `pip_ca_problems(name, fragment)` in `tests/test_products.py` (mirroring `npm_ca_problems()`): refuses `PIP_CERT`, `SSL_CERT_FILE`, or `REQUESTS_CA_BUNDLE` in `ENV`/`ARG`; requires every `RUN` step invoking `pip install` to mount `id=build-ca,required=false`, build a temporary CA bundle from `/etc/ssl/certs/ca-certificates.crt` with the exact guarded `/run/secrets/build-ca` append, pass `PIP_CERT=<bundle>` before `pip install`, include `--only-binary=:all:`, and remove `<bundle>` in the same `RUN` step.
  - Add matching mutation tests in `tests/test_products.py` and product-specific checks in `tests/products/hull-jasper/test_image_pins_agent.py`.

### D6. Dual `ARG *_VERSION=` Handling in `cli_pin_problems()` and `tools/update-inputs.json`
- **Choice:**
  - Keep `ARG CPYTHON_VERSION=3.14.11+20261215` and `ARG MISTRAL_VIBE_VERSION=3.2.10` in `products/hull-jasper/Containerfile.agent`. This ensures `.github/scripts/package_release.py` (`ARG_VERSION_RE`) automatically includes both pins in release notes, and `tools/update-inputs.json`'s `build-arg-version` scanner (`^ARG (?!KIT_)[A-Z0-9_]*VERSION=(?P<pin>\S+)`) automatically enforces inventory coverage on both.
  - Update `cli_pin_problems()` in `tests/test_products.py` to distinguish auxiliary runtime dependency version ARGs (`RUNTIME_DEPENDENCY_VERSION_ARGS = frozenset(('CPYTHON_VERSION',))`): every `ARG *_VERSION=` (including runtime dependency ARGs) must still be non-floating (no `FLOAT_VALUES`, no `$`), while CLI version ARGs (all `arg_pins` outside `RUNTIME_DEPENDENCY_VERSION_ARGS`) must still match `policy['tested']['cli']` exactly, and at least one CLI pin (non-runtime ARG or `.version`) must exist. Add unit tests verifying both a floating `CPYTHON_VERSION` and a drifted `MISTRAL_VIBE_VERSION` are caught.
  - Add two `products`-group entries in `tools/update-inputs.json`:
    1. `mistral-vibe` (`table: "Agent CLIs"`): sources `{"kind": "pypi", "package": "mistral-vibe"}`, `{"kind": "github-releases", "repo": "mistralai/mistral-vibe", "tag": "^v(?P<version>\\d+\\.\\d+\\.\\d+)$"}`, and `{"kind": "osv"}`; owner `products/hull-jasper/Containerfile.agent` (`^ARG MISTRAL_VIBE_VERSION=(?P<pin>\S+)$`), copy `products/hull-jasper/agent/policies/default.json` (`^\s*"cli": "(?P<pin>[^ "]+)`). Note: `tools/update-check.py` already supports `pypi` with `package` for non-lock inputs.
    2. `cpython-3.14` (`table: "Base and reference images"`): source `github-releases` on `astral-sh/python-build-standalone` (`tag: "^(?P<version>\\d{8})$"`, `per_page: 10`), `scheme: "date"`, `pin_id: "\\+(?P<id>\\d{8})$"`, `support: {"end": "2030-10-01", "page": "https://devguide.python.org/versions/", "read": "2027-01-01"}`, owner `products/hull-jasper/Containerfile.agent` (`^ARG CPYTHON_VERSION=(?P<pin>\S+)$`). Because `update-check.py` compares raw copy strings against the owner pin and the GitHub release URLs encode `+` as `%2B`, URL-to-`CPYTHON_VERSION` synchronization is enforced directly by `tests/products/hull-jasper/test_image_pins_agent.py` (which verifies both `CPYTHON_URL_AMD64` and `CPYTHON_URL_ARM64` match the exact tag date and URL-encoded `CPYTHON_VERSION`, with distinct valid SHA-256 digests).
  - Add `'mistral-vibe': 'products/hull-jasper/Containerfile.agent'` to `test_agent_cli_pins_are_owned_by_hull_core_product_definitions` in `tests/test_update_check.py`. Leave `WRAPPERS` in `tests/test_update_check.py` unchanged: it lists only the six retired standalone wrapper repositories, whereas `hull-jasper` originates in the monorepo.
- **Alternatives considered:**
  - Renaming `CPYTHON_VERSION` to `CPYTHON_RELEASE` to bypass `cli_pin_problems()`. Rejected because it would also bypass `.github/scripts/package_release.py`'s release-notes listing and `tools/update-inputs.json`'s `build-arg-version` coverage scan.

### D7. Build HTTPS Hosts in `tools/render_docs.py`
- **Choice:** Extend `_build_https_hosts(profile)` in `tools/render_docs.py` so that when a product's `Containerfile.agent` invokes `pip install` (outside comments), `pypi.org` and `files.pythonhosted.org` are added to its `BUILD_HTTPS_HOSTS` list alongside any literal `https://<host>/` URLs (such as `github.com` from `CPYTHON_URL_*`). Update `test_build_hosts_and_restricted_modes_match_product` in `tests/test_render_docs.py` to assert `hull-jasper` lists `github.com`, `pypi.org`, and `files.pythonhosted.org` while non-Python products do not list `pypi.org` or `files.pythonhosted.org`.
- **Alternatives considered:**
  - Adding `pypi.org` and `files.pythonhosted.org` to `COMMON_BUILD_HOSTS`. Rejected because it would misleadingly list PyPI hosts in the setup guides of the seven non-Python products and cause unnecessary doc churn.

### D8. Monorepo 8-Product / 16-Archive Wiring
- Update `setup/family-paths.json` with `"hull-jasper": {"config": ".vibe", "shared_dirs": [], "cache_dirs": [], "scratch_dirs": [], "agent_mounts": []}`.
- Update `tools/test-areas.json`: add `"product-hull-jasper"` check, add it to `entry`, `product-test-trees`, and `product-test-helpers`, and add the `agent-hull-jasper` area covering `products/hull-jasper/` and `tests/products/hull-jasper/` with `unit: ["test_products", "test_assemble", "test_render_docs", "test_update_check"]` and `checks: ["assemble", "render", "product-hull-jasper"]`.
- Update `README.md` (eight products / sixteen archives + `hull-jasper` row linking `products/hull-jasper/docs/mistral-vibe.md`), `AGENTS.md`, `docs/network-contract.md`, `docs/release-cycles.md`, and `docs/launcher-test-map.md`.
- Update `tests/test_products.py` (`REFERENCE_PRODUCTS`, `landing_page_problems` wording for eight products / seven AI coding agents, `test_eight_product_definitions_and_launcher_data`, `test_eight_real_trees_stay_isolated`), `tests/test_areas.py` (product count `8` and `hull-jasper` in `test_existing_path_argument_selects_that_path`), and `tests/test_release_run.py` (`AGENT_PRODUCTS`).
- Update `agent_capability_problems()` and `AgentCapabilities` in `tests/test_products.py` so pre-archive implementation and verification work cleanly for new agent products:
  - Keep strict orphan checking on main specs: every `openspec/specs/agent-*/spec.md` must still match a product under `products/`.
  - Accept each non-reference product's `agent-<name>` capability from either `openspec/specs/agent-<name>/spec.md` or an active (non-`archive`) change under `openspec/changes/*/specs/agent-<name>/spec.md` (passing an optional `pending_capability_names=()` parameter to `agent_capability_problems()` populated by a helper scanning `openspec/changes/` excluding `archive`).
  - Cover all four cases with unit tests in `AgentCapabilities`: (a) a product whose capability exists only in an active change passes, (b) a product whose capability exists only under `openspec/changes/archive/` fails, (c) a capability in an active change whose product does not yet exist does not trigger an orphan-capability failure, and (d) an orphan main capability in `openspec/specs/` still fails.

### D9. Product Test Tree (`tests/products/hull-jasper/`)
Six product test files matching the existing six agent products:
- `test_image_pins_agent.py`: verifies base digest, `CPYTHON_VERSION` + per-arch URLs (`%2B`-encoded version and tag date match) + distinct 64-hex SHA-256 digests + `sha256sum --check`, `MISTRAL_VIBE_VERSION` matching `policy['tested']['cli']`, `--only-binary=:all:`, no OpenSpec bundled, `curl` download CA trust, and `pip` `PIP_CERT` CA trust (including negative mutation cases).
- `test_wrapper_agent.py`: mirrors `hull-jade` and `hull-opal` fake-Podman checks — `--hull-help` provider hosts and `HULL_JASPER_YOLO` / `MISTRAL_API_KEY`, `--auto-approve` scoping (bare & prompt sessions vs `--setup`, `-h`/`--help`, `-v`/`--version`, `--check-upgrade`, `help`, `mcp`, `config`, `logout`, `update`, shell mode, qualification probe), `VIBE_*` session/provider/unset/reserved environment injection, `MISTRAL_API_KEY` profile isolation (`mistral-api` vs `mistral-account` vs `audited`/`unrestricted`), `VIBE_HOME` / `HULL_JASPER_STATE_DIR` conflict checks, `HULL_JASPER_AGENTS_DIR=1` opt-in, and stale `network/revisions.py` rejection.
- `test_setup_wrapper_agent.py`: mirrors `hull-amber` / `hull-jade` per-agent setup checks — provider-default basic PTY questionnaire for `mistral-account` with `HULL_JASPER_YOLO` and `login_args: ["--setup"]` instructions, portable preference recovery for `mistral-api`, and managed-wrapper mode admission with empty-override provider default.
- `test_runtime_agent.py`: opt-in (`HULL_RUNTIME_TESTS=1`) checks for `hull-jasper`-specific runtime assertions only (build-context exclusion, `vibe --version` matching the pinned `MISTRAL_VIBE_VERSION`, `VIBE_HOME=/hull-home/.vibe`, `noexec` `/tmp`, and `VIBE_*` environment defaults). Do **not** re-import `CommonRuntimeTests` or `SessionEngineTests` here: `tests/run-runtime.sh` discovers `test_runtime*.py`, and the assembled product test tree already includes `tests/test_runtime.py`, which runs both shared classes once.
- `test_setup_runtime_agent.py`: opt-in (`HULL_RUNTIME_TESTS=1`) `--mode setup-runtime` checks mirroring `hull-jade` (fresh provider setup, managed `vibe --version` matching pinned `MISTRAL_VIBE_VERSION`, managed `mistral-api` bootstrap, offline rerun, and failed-smoke rollback).
- `test_network_runtime_agent.py`: opt-in (`HULL_RUNTIME_TESTS=1`) `--mode network` checks verifying test-installation completeness (`records.SHARED_CODE`), `mistral-account` and `mistral-api` policy enforcement, fixed `VIBE_*` provider controls, and denied excluded/optional hosts (`chat.mistral.ai`, `api.eu.mistral.ai`, `api.us.mistral.ai`, `experiments.mistral.services`, `o4507101628137472.ingest.de.sentry.io`, `pypi.org`) without real credentials.

### D10. Post-Closure Verification Boundary
- Real-account `mistral-account` device-code login, inference request, and token refresh, real-key `mistral-api` inference, multi-architecture `x86_64`/`aarch64` container image builds and runtime/network runner modes, Windows PowerShell 5.1 validation, and Apple Silicon macOS validation are recorded under `Follow-up after closure` in `tasks.md` rather than as in-change blocking tasks, matching Hull's change-validation contract.

## Risks / Trade-offs

- [Unverified real-account OIDC flow may require or not require `console.mistral.ai` or a regional API host] -> `mistral-account` includes `auth.mistral.ai`, `api.mistral.ai`, and `console.mistral.ai` based on full static source inspection; post-closure operator verification checks real login, request, and refresh and reviews sanitized proxy denials. Any narrowing or expansion requires an explicit reviewed policy revision (never automatic runtime broadening).
- [Switching between `mistral-account` and `mistral-api` on shared `~/.vibe` leaves `auth_mechanism.json` ignoring shell `MISTRAL_API_KEY`] -> Document `hull-jasper logout` and isolated `HULL_JASPER_STATE_DIR` clearly in `products/hull-jasper/docs/mistral-vibe.md` and `agent/setup-notes.md`.
- [Future `mistral-vibe` release could drop a prebuilt `manylinux` wheel for CPython 3.14 on `x86_64` or `aarch64`] -> `--only-binary=:all:` fails fast at build time rather than silently compiling untrusted source distributions; `tools/update-check.py` tracks both `mistral-vibe` and `cpython-3.14` so updates are verified before admission.
- [Standalone CPython + 97-package Vibe venv increases `localhost/hull-jasper` image size relative to Node/Go agent images] -> Isolated to `products/hull-jasper/Containerfile.agent` (`--no-cache-dir`, `install_only` tarball); `Containerfile.base` and all seven existing products incur zero size increase.
