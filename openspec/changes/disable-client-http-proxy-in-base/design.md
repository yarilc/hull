# Design

## Context

See `proposal.md` for motivation. Inside every Hull egress session (`mirror`, `audited`, and `provider`), two separate processes read `containers.conf`:

1. **Session engine server** (`launcher/engine/Containerfile` + `launcher/engine/containers.conf`): already sets `[containers]\nhttp_proxy = false` so the engine does not forward its own six loopback proxy variables into nested containers. Because the `session-engine` qualification probe in `network/qualify.py` executes `podman run` *inside* the engine container, it only exercised the engine's `containers.conf` and passed.
2. **Remote `podman` client in the runtime image** (`Containerfile.base`, Debian Bookworm `podman` 4.3.1): connects to `CONTAINER_HOST=tcp://127.0.0.1:2375`. Because `Containerfile.base` writes no `/etc/containers/containers.conf`, the client inherits `/usr/share/containers/containers.conf` (commented default `#http_proxy = true`), which causes remote `podman run` and `podman create` to forward the *session container's* six loopback proxy variables (`HTTP_PROXY`, `HTTPS_PROXY`, `http_proxy`, `https_proxy`, `NO_PROXY`, `no_proxy`) in the container creation request sent to the engine.

### Measured behavior of Debian `podman` 4.3.1

A read-only probe in a Hull egress session (where all six loopback proxy variables are set in the session environment) against the session engine verified:

| Operation | Without client `containers.conf` (current) | With `[containers]\nhttp_proxy = false` (`0644`) |
| --- | --- | --- |
| `podman run --rm --network=none` (default) | All 6 session proxy vars forwarded | Zero proxy vars |
| `podman run --rm --network=host` (default) | (same client default) | Zero proxy vars |
| `podman create --network=none` (default) | (same client default) | Zero proxy vars |
| `podman run --rm --network=none --http-proxy=true` | All 6 session proxy vars | All 6 session proxy vars |
| `podman run --rm --network=none -e HTTPS_PROXY=http://127.0.0.1:18080` | `HTTPS_PROXY` only | `HTTPS_PROXY` only |
| `podman build --network=host` (default) | Zero proxy vars in `RUN` | Zero proxy vars in `RUN` |
| `podman build --network=host --build-arg HTTPS_PROXY=http://127.0.0.1:18080` | `HTTPS_PROXY` in `RUN` | `HTTPS_PROXY` in `RUN` |
| `podman build --network=host --http-proxy=true` | All 6 session proxy vars in `RUN` | All 6 session proxy vars in `RUN` |
| Local `env -u CONTAINER_HOST -u DOCKER_HOST podman run --help` | `--http-proxy ... (default true)` | `--http-proxy ...` (no `(default true)`); invalid TOML exits `1` |

Note that in remote mode (`CONTAINER_HOST` set), Debian `podman` 4.3.1 hides `--http-proxy` from `podman run --help` output even though the CLI still honors `--http-proxy=true` and `--http-proxy=false`. Unsetting `CONTAINER_HOST`, `DOCKER_HOST`, and `CONTAINERS_CONF` with `HOME=/tmp` makes `podman run --help` parse `/etc/containers/containers.conf` offline without touching storage, network, or `/root`.

## Goals / Non-Goals

**Goals:**
- Disable default client-side proxy variable forwarding across all eight product runtime images in the single shared base layer of `Containerfile.base`.
- Ensure `/etc/containers/containers.conf` is readable by the non-root session user (`0644`).
- Fail fast at image build time if `/etc/containers/containers.conf` has wrong permissions, invalid TOML, or fails to flip `podman`'s default `--http-proxy` away from `true`.
- Guard against regressions with credential-free static recipe tests, mutation tests across all eight assembled products, and runtime opt-in/default checks in `tests/engine_runtime_cases.py`.
- Keep user-facing docs and `CHANGELOG.md` accurate, including the one-time stale runtime image notice.

**Non-Goals:**
- Changing `launcher/engine/containers.conf`, `launcher/core.sh`, or the `session-engine` qualification probe.
- Adding a new file to the build context or modifying `.containerignore`.
- Blocking explicit opt-in (`--http-proxy=true`, `-e`, `--build-arg`) or modifying how `podman pull` uses the engine's proxy environment.
- Changing any pinned base image digest or package version.

## Decisions

### D1: Write `/etc/containers/containers.conf` inline inside the existing `Containerfile.base` `RUN` step

Write the two-line TOML file directly in the existing base `RUN` step right after the `/etc/profile` login-shell check loop (before `apt-get clean`):

```dockerfile
    && mkdir -p /etc/containers \
    && printf '[containers]\nhttp_proxy = false\n' > /etc/containers/containers.conf \
    && chmod 0644 /etc/containers/containers.conf \
    && { \
        [ "$(stat -c %a /etc/containers/containers.conf)" = 644 ] \
            && podman_help=$(env -u CONTAINER_HOST -u DOCKER_HOST -u CONTAINERS_CONF HOME=/tmp podman run --help) \
            && printf '%s\n' "$podman_help" | grep -Eq '^[[:space:]]+--http-proxy([[:space:]]|$)' \
            && ! printf '%s\n' "$podman_help" | grep -Eq '^[[:space:]]+--http-proxy([[:space:]]|$).*\(default true\)' \
            || { echo 'podman client still defaults --http-proxy to true; review /etc/containers/containers.conf' >&2; exit 1; }; \
    } \
```

**Rationale:**
- **Zero build-context overhead:** avoids adding a new tracked file, `.containerignore` entry, or `setup/common.py` manifest entry across all eight products.
- **Exact shared base layer:** all eight products already share `Containerfile.base` verbatim through `tools/assemble.py`; keeping the edit inside the single `RUN` step adds zero layers and preserves identical base-layer caching across products.
- **Non-root readability (`0644`):** explicitly running `chmod 0644` (and verifying `stat -c %a` = `644`) guarantees non-root session users under `--userns=keep-id` can read `/etc/containers/containers.conf` regardless of build `umask`.
- **Safe shell grouping:** wrapping the verification in `{ ...; }` isolates the `|| { ...; exit 1; }` error handler from earlier commands in the `&&` chain so an `apt-get` or `/etc/profile` failure never reports a misleading `podman` diagnostic.
- **No false coupling to remote mode:** unsetting `CONTAINER_HOST`, `DOCKER_HOST`, and `CONTAINERS_CONF` with `HOME=/tmp` tests the installed `/etc/containers/containers.conf` deterministically inside `podman build` without needing a running engine or `/root` access.

**Alternatives considered:**
- *`COPY` a new `containers.conf` file into the build context:* rejected because it requires `.containerignore`, `tools/assemble.py`, and manifest updates for a two-line file that belongs with the other base system tweaks (`/etc/nanorc`, `/etc/profile`) in `Containerfile.base`.
- *Export `CONTAINERS_CONF` from `launcher/core.sh`:* rejected because `CONTAINERS_CONF` is a user/engine override path, would require mounting or embedding a file per launch, and would still leave the runtime image misconfigured when run directly or under `--hull-shell`.
- *Check only statically in unit tests with no build-time check:* rejected because a future Debian base upgrade could change how `podman` parses `/etc/containers/containers.conf` or re-enable `http_proxy = true` via a vendor drop-in in `/usr/share/containers/containers.conf.d/`; the inline check mirrors the existing `/etc/profile` build-time check.

### D2: Static recipe and mutation checks in `tests/test_image_pins.py` and `tests/test_products.py`

Add `client_http_proxy_violations(recipe)` in `tests/test_image_pins.py` (following the same pattern as `login_path_violations(recipe)`):
- Locates the package `RUN` step (`apt-get ... install`).
- Requires writing `[containers]\nhttp_proxy = false\n` to `/etc/containers/containers.conf` inside that step (rejecting omission or `http_proxy = true`).
- Requires setting mode `0644` on `/etc/containers/containers.conf`.
- Requires the build-time verification block after the file write (checking `stat -c %a /etc/containers/containers.conf`, `podman run --help`, `--http-proxy`, `(default true)`, and failing with `exit 1`).

In `tests/test_image_pins.py`:
- Add `test_shipped_recipe_disables_podman_client_http_proxy` and `test_client_http_proxy_recipes_are_rejected` with mutations covering removal of the config write, `http_proxy = true`, missing/non-`0644` `chmod`, removed build check, dropped `(default true)` guard, and `exit 1` replaced by `true`.

In `tests/test_products.py`:
- Call `client_http_proxy_violations(recipe)` in `recipe_problems()` and `ProductRecipeTests.test_base_holds_the_only_from_and_fragments_obey_their_rules` so every assembled product `Containerfile` is checked.
- Add `containers_conf_problems(name, fragment)` (mirroring `nanorc_problems`) and a mutation test in `ProductMutationTests` rejecting any product `Containerfile.agent` fragment that references `/etc/containers/containers.conf`.

### D3: Runtime coverage in `tests/engine_runtime_cases.py`

Keep `test_egress_session_engine_proxy_environment_readiness_nested_and_build` as the shared real-image regression test across all products and extend its in-session script with two lightweight opt-in checks (using the already-loaded Alpine sample image):
- Confirm `podman run --rm --network=none --http-proxy=true` forwards `HTTPS_PROXY=http://127.0.0.1:18080` (`NESTED_OPTIN_PROXY`).
- Confirm the default `podman build --pull=never --network=host` produces an empty `BUILD_PROXY_ENV=` line, and a second `podman build --no-cache --pull=never --network=host --build-arg HTTPS_PROXY=http://127.0.0.1:18080` receives `HTTPS_PROXY=http://127.0.0.1:18080` in `RUN` (`BUILD_OPTIN_PROXY_ENV=HTTPS_PROXY=http://127.0.0.1:18080;`).

### D4: Documentation and changelog updates

- Update `docs/templates/toolchains.md.tmpl` (section "Container Tests & Session Container Engine", "Network & isolation" bullet) and `docs/network-contract.md` (section "Session container engine", "Network" bullet) to state that `http_proxy = false` is configured in both the session engine's and the runtime image's `/etc/containers/containers.conf`, and that callers opt in explicitly via `--http-proxy=true` or `-e` for nested `podman run`, and via `--build-arg HTTPS_PROXY=http://127.0.0.1:18080` or `--http-proxy=true` for `--network=host` builds.
- Add a shared `[Unreleased]` -> `### Fixed` entry in `CHANGELOG.md` (no product prefix, since `Containerfile.base` is shared across all eight products) noting the fix and that all product runtime images read stale once (`build-inputs-hash`) and require rebuild and restricted-mode requalification via `--hull-setup` or `tools/product-tests.py --build`.

## Risks / Trade-offs

- **One-time runtime image invalidation across all eight products** → Expected and safe: changing `Containerfile.base` changes `build-inputs-hash`, so launchers refuse stale images with rebuild guidance. Documented clearly in `CHANGELOG.md` `[Unreleased]`.
- **Future Debian `podman` upgrade changing `podman run --help` formatting** → The inline build-time check explicitly asserts that a line matching `^[[:space:]]+--http-proxy([[:space:]]|$)` exists and lacks `(default true)`, so a formatting change fails cleanly at build time with a clear message rather than silently passing.
- **Sessions relying on implicit proxy forwarding into nested `podman run`** → Intentional fix to match the existing `session-container-engine` spec ("Nested containers SHALL NOT inherit them by default"). Workloads that genuinely need the proxy inside a nested container can pass `--http-proxy=true` or `-e HTTPS_PROXY=http://127.0.0.1:18080` (with `--network=host` to reach the loopback relay).

## Migration Plan

1. Implement the edits in `Containerfile.base`, tests, docs, and `CHANGELOG.md`.
2. Run host unit tests, docs rendering check, assembly check, and product static checks (`python3 -I tools/select-tests.py`).
3. On a host with full container build/runtime support (or during release/product testing), rebuild product runtime images under maintenance (`--hull-setup` or `python3 -I tools/product-tests.py --product <name> --build`) and rerun `--mode runtime` to confirm `test_egress_session_engine_proxy_environment_readiness_nested_and_build` passes end to end.
4. Rollback is a single revert of the `Containerfile.base`, test, and doc edits (followed by rebuilding runtime images).
