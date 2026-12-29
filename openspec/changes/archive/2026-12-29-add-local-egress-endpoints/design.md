# Design

## Context

See `proposal.md` for the motivation. Some current facts constrain the
approach:

- Every egress session (`mirror`, `provider`) already sets
  `HTTP_PROXY`/`HTTPS_PROXY` (both cases) to `http://127.0.0.1:18080` and
  `NO_PROXY=localhost,127.0.0.1,::1` (`network/session.py`). The confined
  relay (`network/relay.py`) accepts only `CONNECT` on `18080` and answers
  `502` to any other request. So today a plain `http://` request through the
  proxy variables fails without a record.
- The relay is untrusted. It forwards the raw `CONNECT` authority in an
  `OPEN` frame. The trusted proxy (`network/proxy.py`) re-validates the
  authority (`authority()`, `policy.hostname()`), resolves the name once
  (`policy.resolved_addresses()`), requires public addresses unless a
  profile gives an exact `addresses` exception, and binds the ClientHello
  SNI (`network/tls_client_hello.py`).
- `policy.hostname()` refuses IP literals and single-label names.
  `tls_client_hello.validate()` requires an SNI equal to the expected
  host.
- The mux (`network/mux.py`) puts `MUX_PROTOCOL` into its handshake magic.
  `OPEN` and `MIRROR_OPEN` are the only open kinds, and `OPEN_ERR` carries
  `denied` or `unavailable`. The session readiness line is
  `<policy identity> guard=<sha> mux=<N> tls=<rev> filter=<id>`, and
  `network/session.py` compares it exactly before the agent is created.
- `network/guard.c` never parses frames. It hands the relay descriptor 3
  and prints `mux=2` in `--version`. `GUARD_REVISION` is
  `abi3-seccomp-mux-v2`. `tests/test_guard.py` checks only
  `GUARD_REVISION` and the required ABI against `network/revisions.py`.
  Setup builds the guard from source with a toolchain image, and its
  digest is part of every qualification identity.
- Project ACLs and tunnel grants show the pattern for host stores: the
  store in `setup/acl.py` (private files, `library_lock`, outside writable
  mounts); validators in `network/mirror_policy.py`, shared by host and
  proxy; a launch snapshot (`acl.json`); a re-check and an `acl=<sha>`
  binding in `network/control.py`; digest verification in the proxy; a
  banner on stderr; an offline notice in `launcher/core.sh`.
- Host-side modules (`setup/*`, `network/control.py`, `network/policy.py`
  and its imports) run on Python 3.9 and later. The proxy and relay run
  inside images with Python 3.11 or later.

## Goals / Non-Goals

**Goals:**

- One global store and one host command, mirroring the ACL store's safety
  checks, with a launch snapshot bound into readiness.
- A plain-HTTP forward path that the trusted proxy implements, is
  impossible to aim at the public Internet, and supports streaming
  inference APIs.
- HTTPS local tunnels with the existing end-to-end TLS guarantees, plus a
  defined binding for IP-literal endpoints.
- Fail-closed version skew between installation and proxy image, without a
  guard rebuild.
- Hooks that the follow-up `add-audited-network-mode` reuses: a
  mode-agnostic snapshot step, a proxy constructor argument, and the
  record kinds.

**Non-Goals:**

- Per-project local endpoints, path or method scoping inside an endpoint,
  or wildcard and subnet grants.
- WebSocket or other `Upgrade` traffic, HTTP/2 prior knowledge over plain
  HTTP, and keep-alive reuse of plain-HTTP connections.
- Plain HTTP to any non-local destination, and HTTPS interception or
  certificate changes.
- Reaching services bound only to the host's loopback interface. Whether a
  gateway address reaches them depends on the network backend.
- The `audited` mode, the session-engine proxy pull and
  `--hull-netlog --summary`, which belong to `add-audited-network-mode`.

## Decisions

### D1. Store, IDs and validator module

- **Store:** `setup/local.py` keeps the store in one file,
  `<store>/endpoints.json`:
  `{"schema": 1, "endpoints": [{"id": "<8 hex>", "url": "<canonical origin>"}]}`.
  The store path is `<host_root>/shared/local` when
  `WRAPPER_HOST_SANDBOX_DIR` is active, otherwise
  `${XDG_DATA_HOME:-$HOME/.local/share}/hull-local`. The module reuses
  `setup/acl.py`'s helpers: `outside_mounts`, `private`, `load_file`-style
  descriptor checks with drvfs handling, `write_atomic` and
  `mirrors.library_lock`.
- **IDs:** an ID is `mirror_policy.acl_id('local:' + url)`, so `--hull-netlog`
  and `--hull-local remove` use the same 8-hex format as ACLs.
- **Validator module:** a new protected module, `network/local_endpoints.py`,
  holds everything that both the host and the proxy check:
  - `endpoint(text)`, which parses and normalizes an endpoint;
  - `entry(text)`, which builds `{id, url}`;
  - `snapshot(value)`, the canonical `{"schema": 1, "endpoints": [...]}`
    with at most 64 entries, unique IDs and one scheme per host and port;
  - `local_address(ip)`, the address class check (D4);
  - `literal(host)`, which tells an IP literal from a name.

  The module uses only the standard library and Python 3.9 syntax. It is
  imported by `setup/local.py`, `network/control.py` and
  `network/proxy.py`, and copied into the proxy image.
- **Alternative rejected:** putting the validators in `mirror_policy.py`.
  That module is about mirrors and ACLs and is already large. A separate
  module keeps the review surface of the plain-HTTP path small.

### D2. Endpoint grammar

- **Splitting:** the URL is split by hand, not with `urlsplit`, which
  accepts too much. The rules, in order:
  - the scheme is `http` or `https`, in lower case after normalization;
  - `//` follows the scheme;
  - there is no `@`, `*`, `\`, whitespace, `?` or `#`;
  - the authority is `host:port` or `[v6]:port`, and the port is required,
    with no leading zero, from 1 to 65535;
  - the path is empty or `/`.
- **IP literals:** `ipaddress.ip_address` must parse the host, without a
  zone (`%`). An IPv4 literal must already be in canonical dotted-quad
  form.
- **Names:** a name passes `policy.hostname()` (ASCII, at least two
  labels, LDH labels, at most 253 characters, case and trailing dot
  normalized). In addition, the last label must not be numeric, which
  rules out `inet_aton` forms such as `127.1` or `0x7f.1`. Names equal to
  `localhost` or ending in `.localhost` are refused.
- **Why no single-label names:** they would depend on the proxy
  container's DNS search domains. `tls_client_hello` could not bind them
  either, because it normalizes SNI through `policy.hostname()`.
  Operators can use an IP literal, a name with a domain, or
  `host.containers.internal`.

### D3. Activation, snapshot and identity

- **Launcher:** `launcher/core.sh` runs
  `setup/local.py snapshot --writable ...` for every non-probe egress
  launch (`egress_enabled`, any mode). This mode-agnostic placement is the
  hook for `audited`. The command prints the banner on stderr and writes
  `local.json` into the session directory. `core_inactive_local_notice`
  runs next to `core_inactive_acl_notice` in `offline` mode, through
  `setup/local.py count`.
- **Session helper:** `network/session.py start` passes
  `--local-config <session>/local.json` to `control.py snapshot` when the
  file exists.
- **Preflight:** `control.py` checks the path with `trusted_path`, revalidates
  it with `local_endpoints.snapshot`, writes `config/local.json` (`0400`),
  adds `identity['local'] = sha256` and appends ` local=<sha>` to the
  policy identity. This is independent of the mirror snapshot, unlike the
  ACLs.
- **Proxy:** `proxy.main()` verifies the digest when `'local' in manifest`
  and passes the endpoints to `Proxy(local=...)`.
- **Qualification probes:** they take no local snapshot. Their fixture
  proxies stay unchanged, apart from D9.

### D4. Local address class (security-critical)

- **The rule:** an allowlist, not a denylist. An address is local when it
  lies in one of the networks below and is not a metadata address.
  `local_address()` applies the same rule to IP literals in `add` and the
  launch snapshot, and to every address of a DNS answer in the proxy.

  | Networks allowed | Excluded inside them (metadata) |
  | --- | --- |
  | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | — |
  | `100.64.0.0/10` (CGNAT, Tailscale) | `100.100.100.200` |
  | `169.254.0.0/16` (IPv4 link-local, pasta host gateway) | `169.254.169.254`, `169.254.170.2`, `169.254.170.23` |
  | `fc00::/7` (ULA) | `fd00:ec2::254`, `fd00:ec2::23` |

- **Everything else is refused:**
  - loopback `127.0.0.0/8` and `::1`, which is the proxy's own loopback;
  - unspecified `0.0.0.0/8` and `::`;
  - multicast `224.0.0.0/4` and `ff00::/8`;
  - reserved and broadcast `240.0.0.0/4`;
  - IPv4-mapped `::ffff:0:0/96`;
  - IPv6 link-local `fe80::/10`, which needs a zone and no supported
    gateway path uses;
  - documentation, benchmark and other special ranges;
  - every public address.
- **Resolution:** `policy.resolved_addresses()` gains a keyword-only
  `local=True` mode. It keeps the single resolution and refuses the whole
  answer if any record falls outside the class. A refusal carries the
  reason `local-address`. IP-literal endpoints never resolve: the proxy
  connects to the exact `sockaddr`.
- **Why refuse public addresses:** this answers the critical security
  check of the brief. `--hull-local add http://example.com:80`, or a LAN
  name rebound to a public address, can never carry plain HTTP to the
  Internet. Public HTTPS keeps its own channels: provider profiles and
  tunnel grants. A mistyped public literal is refused at `add`. A name is
  refused at connection time, with a record.
- **Alternative rejected:** pinning the addresses of DNS names at `add`.
  `host.containers.internal` resolves differently per backend (pasta
  `169.254.1.2`, slirp4netns `10.0.2.2`, gvproxy `192.168.127.254`), and
  only inside the proxy's network namespace.

### D5. Multiplex stream kind, readiness and the guard

- **Stream kind:** `mux.py` adds `HTTP_OPEN = 9`, with a payload of 1 to
  `MAX_OPEN` (8 KiB) bytes: the raw request head that the relay read,
  validated only by the proxy. `OPEN_ERR` gains the payload `invalid`.
  `HTTP_OPEN` streams count against `MAX_STREAMS`. The dispatch of open
  frames follows the `MIRROR_OPEN` pattern, with an `on_http` handler.
- **Revisions:** `MUX_PROTOCOL` becomes 3, which changes the handshake
  magic and the `mux=` readiness field. Two failures are possible, both
  before the agent:
  - an installation paired with a stale proxy image fails because
    `validate_manifest` refuses `protocol != 3`;
  - otherwise readiness differs (`mux=`, and `local=` when endpoints exist).

  A mismatched relay also fails the magic handshake before it signals
  readiness, so the application is never executed.
- **The guard is unchanged:**
  - `revisions.py` adds `GUARD_MUX = 2`, documented as the transport
    revision that the guard binary reports. The guard passes descriptor 3
    opaquely and is independent of frame kinds.
  - `tests/test_guard.py` adds an assertion that the `mux=(\d+)` of the
    `--version` format in `guard.c` equals `GUARD_MUX`, and that
    `GUARD_MUX <= MUX_PROTOCOL`.
  - `GUARD_REVISION` keeps `abi3-seccomp-mux-v2`.
  - `tests/test_network_runtime.py`'s readiness corruption
    (`replace(' mux=2', ' mux=1')`) is rewritten from `MUX_PROTOCOL`.
- **Trade-off:** rebuilding the guard for a frame-level change would
  change its digest, require the toolchain image build and the `--guard`
  runtime suite on every host, and invalidate the release-measured guard
  evidence, with no security gain: the guard enforces Landlock and seccomp
  and does not interpret the channel. The cost is a guard `--version` that
  reports `mux=2` while the wire speaks 3. `GUARD_MUX` names that
  difference, and a test pins it.
- **Alternative rejected:** keeping `MUX_PROTOCOL = 2` and adding a
  readiness capability field. A new frame on an unchanged wire revision
  would make a stale peer fail mid-session with a protocol error instead
  of at the handshake.
- **`TLS_ENFORCEMENT` stays `tls-clienthello-sni-v2`:** the binding of
  provider destinations and tunnel grants does not change. The new
  IP-literal rule (D8) applies only to local endpoints. Those exist only
  with multiplex revision 3 and a `local=` binding, so an old proxy can
  never serve them. This avoids churn in the family `AGENTS.md` text that
  names the revision.

### D6. Relay changes (untrusted side)

- **Requests:** `Relay.handle()` reads the head, as today, with an 8 KiB
  limit and a 10-second timeout.
  - A `CONNECT` request line sends `OPEN` with the authority, then answers
    `200 Connection established`, unchanged.
  - Any other request line with three tokens sends `HTTP_OPEN` with the
    whole head, then bridges the client socket and the stream. The relay
    writes no status line itself after `OPEN_OK`.
- **Errors:** an `OPEN_ERR` before the stream is admitted maps to fixed
  responses: `denied` gives `403`, `invalid` gives `400`, `unavailable`
  gives `502`, each with `Content-Length: 0` and `Connection: close`.
- **Trust:** the relay does not filter methods or targets itself. The
  proxy is the only authority, so every attempt is recorded.

### D7. Plain-HTTP forward in the trusted proxy

A new `Proxy.http_forward(stream, head)` handles every `HTTP_OPEN` stream
in every egress mode, so a plain-HTTP attempt is always recorded.

1. **Parse (fail with `invalid`, `400`).** Read the request line
   `METHOD SP absolute-URI SP HTTP/1.1`:
   - the method is one of `GET POST PUT DELETE PATCH HEAD OPTIONS`;
   - the URI is `http://` followed by the D2 authority grammar, with the
     port defaulting to 80, then a path of printable ASCII without
     spaces, with no fragment.

   Origin-form, authority-form and asterisk-form targets and other
   versions are refused. Then read the header fields, at most 100:
   - names are RFC 9110 tokens, and values contain no CTL other than HTAB;
   - obsolete folding and bare CR or LF are refused;
   - exactly one `Host` is present, and its normalized authority (default
     port 80) equals the target's;
   - `Upgrade`, `TE` other than `trailers`, `HTTP2-Settings`, repeated
     `Content-Length`, a `Content-Length` with any `Transfer-Encoding`,
     and a `Transfer-Encoding` other than exactly `chunked` are refused;
   - `Expect` is absent or `100-continue`.
2. **Grant (fail with `denied`, `403`).** The proxy looks up
   `(host, port)` in the active endpoints:
   - absent gives `policy-denied`;
   - an `https` endpoint gives `local-scheme`.

   Only names and literals that passed step 1 reach a denial record.
3. **Connect (fail with `unavailable`, `502`, or `denied` for
   `local-address`).** The proxy resolves with `local=True` (D4), or
   connects to the literal directly. It uses the existing DNS slot limit
   of 16 and the 5-second connect timeout, and handles unsupported address
   families as `connect()` does.
4. **Admit.** The proxy sends `OPEN_OK` and writes the rewritten head
   upstream:
   - `METHOD SP origin-form SP HTTP/1.1`, where the origin form is the
     path and query, `/` for an empty path, or `*` for `OPTIONS` with an
     empty path;
   - `Host: <canonical authority>`;
   - every remaining field except `Connection`, `Keep-Alive`,
     `Proxy-Connection`, `Proxy-Authorization`, `Proxy-Authenticate`,
     `TE`, `Trailer`, `Transfer-Encoding`, `Expect`, every field that
     `Connection` names, and every `Proxy-*` field;
   - `Transfer-Encoding: chunked` again for a chunked body;
   - `Connection: close`.

   With `Expect: 100-continue`, the proxy then writes
   `HTTP/1.1 100 Continue\r\n\r\n` to the client itself.
5. **Request body.** The proxy forwards exactly `Content-Length` bytes, or
   decodes chunked framing incrementally:
   - a chunk-size line is at most 1 KiB, in hexadecimal, with extensions
     dropped;
   - each chunk is re-encoded in canonical form;
   - trailers are bounded to 8 KiB and dropped, and the closing `0\r\n\r\n`
     is written.

   Client bytes after the body are never forwarded. A malformed body
   aborts the exchange with `invalid-request`, and the upstream connection
   is closed.
6. **Response.** The response head is read within 32 KiB:
   - interim `100`, `102` and `103` responses are forwarded with their
     connection fields removed;
   - a `101` or an invalid head gives `502` with `upstream-invalid` and
     closes the exchange;
   - the final head is forwarded with `Connection`, `Keep-Alive`,
     `Proxy-Connection` and the fields that `Connection` names replaced by
     `Connection: close`;
   - the body is relayed byte for byte until the upstream closes it, so
     chunked and SSE bodies pass unchanged.

   Then the proxy sends `HALF_CLOSE` and closes the stream.
7. **Bounds.** Every read uses the tunnels' idle timeout (300 s) and the
   12-hour lifetime. Data moves in `MAX_DATA` chunks through the existing
   256 KiB stream windows. The proxy keeps at most 8 KiB of request head,
   32 KiB of response head and 1 KiB of chunk line per stream: about
   2.6 MiB at 64 streams, far below the 256 MiB budget.
8. **Records (D10).** At the end there is one `http` record, or one
   denial.

**Why `HTTP/1.1` only:** `HTTP/1.0` adds no client that inference
services need. It allows a missing `Host`, and it makes chunked responses
ambiguous for the client.

**Alternative rejected:** forwarding the client's bytes unparsed after a
head check. Without body framing the proxy could not stop a second
pipelined request from reaching the upstream (request smuggling across
the single-exchange boundary).

### D8. HTTPS local tunnels and IP-literal TLS binding

- **Authority parsing:** `Proxy.tunnel()` accepts three exact authority
  shapes: a hostname, a canonical IPv4 literal, or `[v6]` followed by the
  port. They are looked up in this order:
  1. provider rules and tunnel grants (D11);
  2. `https` local endpoints;
  3. `http` local endpoints, which give `local-scheme`;
  4. otherwise `policy-denied`.

  IP literals outside a local endpoint keep the reason `invalid-request`.
- **Connecting:** a local endpoint connects as in D7, step 3.
- **ClientHello for names:** a DNS-named endpoint uses
  `ClientHello(host)` and `retry_gate` unchanged.
- **ClientHello for IP literals:** an IP-literal endpoint uses
  `ClientHello(None)`, and `validate(data, expected=None)` then requires
  that no `server_name` extension is present. Everything else stays
  unchanged:
  - legacy version `0x0303`;
  - `supported_versions` with 1.2 or 1.3 when present;
  - duplicate-extension rejection;
  - the ECH and ESNI extensions refused, GREASE ECH included;
  - record and size limits;
  - the inspection timeout.

  The retried ClientHello after a HelloRetryRequest meets the same
  `None` binding. An IP-literal `server_name` is refused (`tls-identity`):
  RFC 6066 forbids it, and accepting any name would let a client claim an
  arbitrary identity.
- **Certificates:** TLS stays end to end. The session's `TRUST_HOST_CA`
  bundle (`host-ca-trust`) is the only way for clients to trust a private
  or self-signed certificate. Docs and help say so, and name no
  verification-skipping flag.

### D9. Qualification

- **New check:** `network/qualification_records.py` adds
  `http-forward-denied` to `PROVIDER_CHECKS` and `MIRROR_CONNECT_CHECKS`,
  and `REVISION` becomes `local-enforcement-v3`.
- **Probe:** `network/qualification_probe.py` sends
  `GET http://qualification.invalid:8443/ HTTP/1.1` with a matching
  `Host` through `127.0.0.1:18080`. It requires `403`, and the peer's
  counters must show zero bytes. The fixture proxies hold no local
  endpoints, so the production `http_forward` denial path is exercised
  through the guard, relay and proxy.
- **Positive path:** the positive plain-HTTP path is covered in the
  `--network` runtime mode (task 6.1). It needs a private-address peer,
  which the qualification fixture's loopback peer cannot provide, because
  D4 refuses loopback.

### D10. Traffic records and denial explanations

- **Records:**
  - `Traffic.request('http', ident=<endpoint id>, method=..., path='', ...)`
    gives one record per exchange, with `status` from the final response
    head and bytes counted in each direction;
  - `Traffic.denied('http', reason, host, port)` records denials
    unchanged in shape;
  - `connect` records of local tunnels carry the endpoint ID in `id`.
- **Paths:** the path is always empty for local endpoints, because
  inference paths and queries can carry secrets.
- **New reason codes:** `local-address`, `local-scheme` and
  `upstream-invalid`, all within `REASON`.
- **`setup/netlog.py` explanations:**
  - `http` with `policy-denied`: plain HTTP reaches only declared local
    endpoints; see `--hull-local add`;
  - `http` with `invalid-request`: invalid plain-HTTP request;
  - `local-address`: local endpoints admit only local addresses;
  - `local-scheme`: the endpoint is declared with the other scheme;
  - `connect` with `policy-denied` on a port other than 443: the existing
    `NOT_PORT` text, extended with "a local or LAN service can be declared
    with `--hull-local add`".

  No full command is printed for local endpoints: the summary cannot know
  the scheme or whether the address is local.

### D11. Precedence with provider destinations and tunnel grants

- **Order:** existing `rules` entries (provider destinations and tunnel
  grants) are matched first. A local endpoint is consulted only for a
  `(host, port)` that they do not hold, so existing sessions behave
  exactly as before, and a local endpoint cannot relax a provider or grant
  address rule.
- **Alternative rejected:** local first. Adding a local endpoint would
  then change how an existing provider destination or tunnel grant
  behaves, and its record IDs and reasons would depend on which store
  names the destination.

### D12. Entries, help and docs

- **Entries:**
  - `--hull-local` joins the first-argument dispatch and the "must be the
    first argument" refusals in `launcher/core.sh`;
  - it joins `HOST_COMMANDS` in `setup/launch.py`, passed through without
    saved worktree options;
  - it joins `HELP_TOPICS` in `launcher/macos/entry.py` and
    `$helpTopics` in `launcher/windows/core.ps1`.
- **Shared-root exclusions:** `setup/common.py`
  `allowed_host_sandbox_mount` adds `shared/local`, which covers setup,
  managed launch, the macOS guest and Windows through the same function.
  On native Linux, `outside_mounts` refuses overlap, as for ACLs.
- **Help:** `docs/templates/help/local.txt.tmpl` renders into
  `help/local.txt` and the fixture copies, which are listed in
  `setup/common.py` `MANIFEST` and in `tests/test_alignment.py`
  `SHARED_TESTS`, enumerated literally for `tools/propagate.py`.
- **Docs:** the README template's management command table, the security
  and mirrors templates, `docs/network-contract.md` (mode table and a
  local endpoint section), `network/README.md` (mux table and frame list),
  and `CHANGELOG.md`.

## Risks / Trade-offs

- [Two-way channel to a LAN service from every project] → The store is
  global by the operator's choice. Each `add` is explicit and disclosed,
  `list` and the banner repeat the disclosure, and every use is logged.
- [DNS rebinding of a declared name inside the LAN] → The address class
  check runs on every resolution. Rebinding can at most move the name
  between local addresses, never to loopback, metadata or the Internet.
  Docs recommend IP literals for the strongest pinning.
- [Request-smuggling or desync bugs in the new parser] → There is one
  exchange per stream with `Connection: close` both ways, the framing
  rules are strict, and the parser has dedicated unit tests (CL/TE
  combinations, obsolete folding, duplicate `Host`, pipelining, oversize
  limits) plus runtime tests through the production relay.
- [Non-streaming inference that sends no byte for 300 s is cut off] → This
  matches the tunnel idle timeout. Docs advise streaming responses for long
  generations. Changing the timeout is out of scope.
- [Guard `--version` reports `mux=2` while the wire is 3] → The
  difference is explicit in `GUARD_MUX`, documented in `network/README.md`
  and pinned by `tests/test_guard.py`.
- [Backend differences for `host.containers.internal`] → The class admits
  all three gateway addresses. Reaching services bound only to host
  loopback is a documented non-goal. Docs show binding the service to a
  reachable address.
- [Requalification and proxy image rebuild for every installation] → This
  is expected for any protected network code change. A stale image fails
  readiness with setup guidance, never mid-session.

## Migration Plan

1. Implement the changes on the `add-local-egress-endpoints` branch.
2. Rebuild the proxy image and rerun setup. The installation's code
   identity and `REVISION` change, so the next restricted launch
   requalifies.
3. An empty or absent store changes nothing for existing sessions, apart
   from a `local=` field in readiness, and plain-HTTP attempts are now
   denied with a record instead of the relay's unrecorded `502`.
4. Rollback: setup's last-working-release rollback restores the previous
   installation and proxy image together. The store file is ignored by
   older releases, which never read `shared/local/` or `hull-local/`.
   Older releases also do not exclude `shared/local/` from writable
   shared-directory mounts. The store holds no secret, and a re-upgrade
   validates it again before any use.
