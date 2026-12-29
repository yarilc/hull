# Proposal

## Why

Today an operator whose session needs the public Internet has two options.
`mirror` and `provider` admit only destinations named in advance, which stops
tasks that need web documentation, release downloads or container registries.
`unrestricted` gives up the guard, the proxy and the traffic log altogether.
Operators therefore fall back to `unrestricted` for ordinary work. A fully
confined mode is missing: one that admits public HTTPS but keeps every other
boundary and records every destination, so the operator can review afterwards
what a session reached.

Pulls by the session container engine have a similar gap. The engine shares the
session's network namespace but has no proxy settings, so `podman pull` fails
in every restricted mode, even towards hosts the session already admits.

## What Changes

- **New `audited` network mode (`<P>_NETWORK=audited`).** It is available in
  `hull-core` and in every agent wrapper, and needs no provider policy or
  profile. It is confined like `mirror`: `--network=none`, the unchanged static
  guard, the relay and mux v3, and the trusted egress proxy with its budgets.
- **What `audited` admits.** `CONNECT` reaches any valid ASCII DNS hostname on
  port 443 only. The hostname is resolved by the trusted proxy, and only public
  addresses are accepted. The TLS checks are the same as for provider tunnels:
  ClientHello SNI binding, the HelloRetryRequest gate, and rejection of ECH and
  of non-TLS clients.
- **What `audited` refuses.** IP literals, other ports and plain HTTP to any
  undeclared destination are refused and recorded, with zero upstream bytes.
- **Features carried over from the other egress modes.** Mirrors, read ACLs,
  tunnel grants, declared `--hull-local` endpoints and the traffic log work as
  in `mirror` mode.
- **Precedence.** Tunnel grants and declared local endpoints come before the
  public HTTPS rule. A `CONNECT` to a declared `http://`-only endpoint is refused
  with `local-scheme` and never falls through to the public rule.
- **Credentials.** `audited` applies the profile's restricted settings
  (`AGENT_RESTRICTED_ENV`) and reserves no provider credential, so
  `<P>_ENV_VARS` and account state work as in `unrestricted`.
- **Unrestricted as a fallback.** Setup, help and the network contract present
  `unrestricted` as an emergency fallback, and `audited` as the confined mode
  for public HTTPS. Setup offers `audited` after an explicit acknowledgement of
  what it discloses.
- **Engine proxy variables.** In `mirror`, `provider` and `audited`, the
  session container engine receives fixed loopback proxy variables (the HTTP
  and HTTPS proxy, in both cases, set to `http://127.0.0.1:18080`, and
  `NO_PROXY` set to `localhost,127.0.0.1,::1`). It keeps `--http-proxy=false`
  and receives no caller variable. `podman pull` then goes through the trusted
  proxy under the mode's policy, and each tunnel is recorded. Nested
  containers do not inherit the variables by default. `offline` and
  `unrestricted` engines are unchanged.
- **Traffic summary.** `--hull-netlog --summary` groups every record of the
  selected log by kind, host and port. It reports counts by outcome without
  counting a tunnel's `open` and `closed` records twice, plus bytes in each
  direction, first and last time, reasons and IDs. It works with
  `--session <n>` and `--json`, and is refused with `--follow` and with
  `--denied`.
- **Qualification.** `audited` has its own mode-bound qualification report.
  The gate checks the confinement, the public HTTPS rule (SNI match and
  zero-byte mismatch through a fixture-only address exception), and denial of
  other ports, special addresses, IP literals and undeclared plain HTTP. It
  also checks mirror reads, proxy loss, and the engine's fixed variables.
- **Unchanged.** `network/guard.c`, `network/guard_landlock.h`,
  `network/guard_seccomp.h`, `MUX_PROTOCOL`, `TLS_ENFORCEMENT` and the
  qualification `REVISION` stay as they are. Existing installations still
  requalify, because the qualified code, the proxy image and the engine image
  all change.

## Capabilities

### New Capabilities
- `audited-network-mode`: the `audited` mode. It covers selection, the
  confinement, the public HTTPS rule and its precedence, credentials, setup,
  disclosure, the readiness identity, qualification, and use on every entry.

### Modified Capabilities
- `network-egress`: the accepted runtime modes now include `audited`, and
  `unrestricted` is described as the emergency fallback.
- `local-egress-endpoints`: declared endpoints are active in `audited` mode, and
  the offline notice names it.
- `egress-traffic-log`: new `--hull-netlog --summary` view of all records.
- `session-container-engine`: in egress modes the engine has fixed loopback
  proxy variables, pulls through the trusted proxy, and its nested containers do
  not inherit the variables.
- `container-launcher`: the accepted-values list of the reference launcher
  includes `audited`.
- `container-setup`: advanced setup offers `audited`, with its acknowledgement
  and the authentication question.
- `windows-launcher`: the Windows entry passes `audited` through and lists it.
- `wrapper-help`: the `--hull-netlog` help describes `--summary`.

## Impact

- **Mode handling:**
  - `launcher/core.sh`: mode validation, `egress_enabled`, the engine options
    and the notices;
  - `network/session.py`: the mode choices, `--mirror` for the guard, and the
    qualification fixture;
  - `network/control.py`: the snapshot, the policy identity and the
    qualification input;
  - `network/proxy.py`: the mode, the public HTTPS rule and the fixture hook;
  - `network/qualification_proxy.py`, `network/qualification_probe.py`,
    `network/qualify.py` and `network/qualification_records.py`.
- **Setup:** `setup/setup.py`, `setup/common.py`, `setup/smoke.py`,
  `setup/netlog.py` (`--summary` and the messages) and `setup/engine.py`
  (fixed proxy variables).
- **Engine image:** `launcher/engine/containers.conf` gets
  `http_proxy = false`, so setup rebuilds the engine image.
- **Platform entries:** `launcher/windows/core.ps1` (the mode list). In
  `launcher/macos/`, only tests change, because the entry forwards `<P>_NETWORK`
  unchanged.
- **Documentation:** `docs/templates/` (README, security, mirrors and
  toolchains, plus the `main` and `netlog` help), `tools/render_docs.py` (the
  mode table and the help lines), the rendered `help/*.txt` and fixture copies,
  `docs/network-contract.md`, `network/README.md` and `CHANGELOG.md`.
- **Spec inventory:** `tools/spec-classes.json` gets `audited-network-mode` in
  `product`.
- **Tests:** `tests/test_session.py`, `test_tls_proxy.py`,
  `test_local_forward.py`, `test_engine.py`, `test_netlog.py`,
  `test_qualification.py`, `test_setup.py`, `test_launcher.py`,
  `test_network_runtime.py`, `test_macos_launcher.py`, `test_render_docs.py`
  and `tests/windows/shim_tests.ps1`.
- **Maintenance:** setup reruns and rebuilds the proxy and engine images, and
  every restricted installation requalifies.
- **Sibling wrappers:** they adopt the shared files at the next `hull-ref` tag.
  Their own hooks that branch on the mode (provider URL settings) align on
  adoption.
