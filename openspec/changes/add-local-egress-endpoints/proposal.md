# Proposal

## Why

Restricted sessions in `mirror` and `provider` mode cannot reach services
that the operator runs on the host or the LAN: local inference servers,
OpenAI-compatible gateways or local registries, often on plain HTTP and
non-standard ports. The only exceptions today are per-profile address
exceptions in the provider policy and port-443 tunnel grants that require
public addresses. Operators need a narrow, explicit, host-managed way to
approve such endpoints. The rest of the LAN, the host, proxy loopback and
cloud metadata must stay blocked, and every request must stay in the
session traffic log.

## What Changes

- Add a global, host-managed store of **local endpoints**. Each endpoint is
  an exact `http://` or `https://` origin with an explicit port, and the
  store is shared by every project and wrapper on the machine:
  `${XDG_DATA_HOME:-$HOME/.local/share}/hull-local/` on native Linux,
  `~/.config/hull/shared/local/` on Podman Machine hosts. Every writable
  state mount is kept clear of it, on Linux, macOS and Windows, as for
  `shared/acl/`.
- Add the host command `--hull-local add <http|https>://<host>:<port>`,
  `list`, `remove <id>` and `help`, as the first argument on the Linux,
  managed, macOS and Windows entries. The command applies strict endpoint
  validation and shows a risk disclosure on `add`, on `list` and in the
  session banner.
- Endpoints are active in every egress-enabled mode (`mirror` and
  `provider`). In `offline` mode a notice says they are inactive, and
  `unrestricted` mode does not use them. Each launch takes a read-only
  snapshot of the store. Its SHA-256 is bound into the protected session
  manifest and the proxy readiness identity (`local=`).
- The trusted proxy gains a **plain-HTTP forward path** for declared
  `http://` endpoints only. It accepts absolute-form requests with the
  methods `GET`, `POST`, `PUT`, `DELETE`, `PATCH`, `HEAD` and `OPTIONS`,
  validates the request head itself, refuses ambiguous framing, rewrites
  the request to origin form with `Connection: close`, and streams request
  bodies and chunked or SSE responses within the existing flow-control and
  memory bounds. Every other plain-HTTP request is denied and recorded. A
  `CONNECT` to an `http://`-only endpoint is denied, and so is a plain-HTTP
  request to an `https://`-only endpoint.
- Declared `https://` endpoints are reachable through `CONNECT`, with TLS
  kept end to end. A DNS-named endpoint keeps the mandatory SNI binding
  and the TLS 1.3 retry gate. An IP-literal endpoint requires a ClientHello
  without SNI and still rejects non-TLS input, malformed input,
  unsupported versions and ECH. Self-signed or private CAs are trusted only
  through the existing `TRUST_HOST_CA` setting.
- Local endpoint addresses must belong to a fixed local address class:
  RFC 1918, CGNAT, IPv4 link-local and IPv6 ULA. Loopback, unspecified,
  multicast, reserved, IPv4-mapped and cloud metadata addresses are always
  excluded. Public addresses are never admitted, so `--hull-local` cannot
  open plain HTTP to the Internet. The class is checked when an IP literal
  is added and again at connection time, after trusted DNS resolution.
- The multiplexed transport gains an `HTTP_OPEN` stream kind, and
  `MUX_PROTOCOL` moves from 2 to 3, so a stale proxy image or relay fails
  at readiness, before the agent starts. The C guard does not parse
  multiplex frames, so it is neither changed nor rebuilt. A new
  `GUARD_MUX` constant records the transport revision that the guard's
  `--version` reports, and a test checks it.
- The traffic log gains the `http` kind, and local-endpoint tunnels carry
  their endpoint ID. Records never contain a path, query, header or body for
  local endpoints. `--hull-netlog --denied` explains denials that only
  `--hull-local` can admit.
- The gate's fixed qualification gains a check that a plain-HTTP forward
  request to an undeclared destination is denied with zero bytes. The
  qualification revision changes, so existing installations requalify.

## Capabilities

### New Capabilities

- `local-egress-endpoints`: operator-declared global local or LAN HTTP and
  HTTPS endpoints. Covers their host store and command, validation, the
  local address class, activation by mode and the launch snapshot, the
  trusted plain-HTTP forward path, HTTPS tunnels with SNI or IP-literal
  binding, the multiplex stream kind and readiness, traffic records and
  disclosure.

### Modified Capabilities

- `network-egress`: the multiplexed transport carries local-endpoint
  streams, and mirror sessions admit declared local endpoints next to
  tunnel grants. Address validation and narrow exceptions recognize the
  local address class of declared endpoints. The single-source revisions
  include the multiplex protocol and the guard's recorded transport
  revision.
- `egress-traffic-log`: records add the `http` kind and the local endpoint
  ID.
- `wrapper-help`: `--hull-local` joins the management commands with
  detailed help.
- `windows-launcher`: `--hull-local` help is served locally, and writable
  state mounts must stay clear of `shared/local/`.
- `macos-launcher`: writable state mounts exclude `shared/local`.

## Impact

- **Host code:** a new `setup/local.py` (the store and the command).
  Changes to `setup/common.py` (`MANIFEST`, shared-root exclusions),
  `setup/launch.py` (`HOST_COMMANDS`), `setup/netlog.py` (denial
  explanations), `launcher/core.sh` (dispatch, snapshot, offline notice),
  `launcher/macos/entry.py`, `launcher/macos/guest.py` and
  `launcher/windows/core.ps1` (help topics).
- **Protected network code:** a new `network/local_endpoints.py`, shared by
  the host and the proxy. Changes to `network/mux.py`, `network/relay.py`,
  `network/proxy.py`, `network/tls_client_hello.py`, `network/control.py`,
  `network/session.py`, `network/revisions.py`,
  `network/qualification_records.py`, `network/qualification_probe.py`,
  `network/qualify.py` and `network/Containerfile` (the new module copied
  into the proxy image). `network/guard.c` is unchanged.
- **Compatibility:** the proxy image must be rebuilt, and installations
  must be set up again and requalified. An installation paired with a
  stale proxy image fails readiness before the agent starts. Host modules
  stay compatible with Python 3.9.
- **Docs and tests:** `docs/templates/` (README, security, mirrors and
  help), `help/local.txt` and its fixture copies, `docs/network-contract.md`,
  `network/README.md`, `CHANGELOG.md`, `tools/spec-classes.json`,
  `tools/test-areas.json`, `tests/test_alignment.py` `SHARED_TESTS` and new
  or extended unit and runtime tests.
- **Follow-up change:** the scope stops at `mirror` and `provider`. The
  planned `add-audited-network-mode` change reuses the snapshot, the proxy
  hooks and the traffic records for its `audited` mode, the session-engine
  proxy pull and `--hull-netlog --summary`.
