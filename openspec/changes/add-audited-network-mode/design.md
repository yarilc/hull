# Design

## Context

See `proposal.md` (Why) for the motivation. The facts below, observed on `main` at
`294b8210`, shape the approach.

- **Guard.** `network/guard.c` accepts
  `--offline | --mirror | --provider -- /abs/program`. `--mirror` and
  `--provider` set the same `provider = 1` and run the same path: the mount
  layout check, `connect_proxy()` and the same filter. The guard reports
  `mux=2` (`GUARD_MUX`), and the transport is `MUX_PROTOCOL = 3`.
- **Session helper.** `network/session.py` builds the agent command as
  `--<mode> -- relay ...`. It accepts the modes `offline`, `mirror` and
  `provider` for `prepare` and `agent-args`, and `mirror` and `provider` for
  `start`. It passes `--mirror-with-provider` to the relay when the mode is
  `mirror` or when `mirror.json` exists.
- **Trusted path.** `network/control.py snapshot` returns early for modes other
  than `provider` and `mirror`. It sets `policy_identity = 'mirror'` unless the
  mode is `provider`, appends ` mirror=<sha> mode=<mode> ca=<sha>` and then
  ` acl=` and ` local=`, and requires the mirror snapshot in mirror mode.
  `proxy.main()` requires `mode in ('provider', 'mirror')` and that it equals
  `EGRESS_MODE`.
- **Proxy.** `Proxy.tunnel()` checks `self.rules` (provider destinations and
  tunnel grants), then `self.local` (declared endpoints). Anything else is
  refused: `invalid-request` for an IP literal, `policy-denied` for a name.
  `resolve_route()` resolves with `policy.resolved_addresses(host, port,
  exception, local=...)`. There, `exception` is a collection of addresses that
  replaces `public_address()` for that destination, and only the qualification
  fixture uses it. `http_forward()` admits only declared `http://` endpoints.
- **Traffic records.** An admitted tunnel writes one `connect` row with outcome
  `allowed` and status `open`, and later one row with outcome `closed`. A
  rejection after admission adds one `denied` row (a `tls-*` reason or
  `connection-failure`) between the two. A refusal before admission writes one
  `denied` row. `mirror`, `acl` and `http` write one row per request. The log is
  capped at 5 MiB and ends with
  `{"kind":"log","outcome":"truncated","reason":"traffic-log-limit"}`.
- **Engine.** The session engine joins the agent's network namespace, so
  `127.0.0.1:18080` and `:18081` are the relay's listeners. Its container
  options (`setup/engine.py container_options`) include `--http-proxy=false` and
  no proxy variable, so `podman pull` fails in every restricted mode. The engine
  image's `containers.conf` leaves Podman's `http_proxy` default (`true`) for
  nested containers.
- **Mode lists.** These places list the network modes by hand:
  - `launcher/core.sh` (validation, `egress_enabled`, the notices);
  - `network/session.py` and `network/control.py`;
  - `network/qualify.py` and `network/qualification_records.py`;
  - `setup/setup.py` (`NETWORK_MODES` and seven `in ('mirror', 'provider')`
    tests), `setup/common.py` (the schema, line 499 and line 686) and
    `setup/smoke.py`;
  - `launcher/windows/core.ps1` (`$modeList`) and `tests/windows/shim_tests.ps1`;
  - `tools/render_docs.py` (the help line and the mode table).

  `launcher/macos/` forwards `<P>_NETWORK` without listing modes.
- **README template.** `docs/templates/README.md.tmpl` has 91 lines, and
  `tests/test_render_docs.py` caps the rendered README at 160 lines.

## Goals / Non-Goals

**Goals:**
- Add `audited` as a fifth runtime mode that reuses the mirror-mode path end to
  end. Only the proxy's admission rule, the trusted identity, setup and the
  documentation know the mode.
- Give the engine of every egress mode the fixed loopback proxy settings, and
  leave nested containers as they are today.
- Add a read-only traffic summary that counts each tunnel once.
- Qualify `audited` with the same production components, through a
  fixture-only address exception.

**Non-Goals:**
- No guard, Landlock, seccomp or multiplex change, and no revision bump
  (D9).
- No TLS interception and no content inspection. `audited` records
  destinations, not payloads.
- No allowlist of public hosts, no per-host rate limit, and no ports other
  than 443 for public hosts.
- Basic setup is unchanged: it still selects `provider` or `mirror`.
- No change to sibling wrappers in this change. They adopt the shared files at
  the next reference tag.

## Decisions

### D1. `audited` is its own mode, not a provider profile or a mirror flag

`audited` is a value of `<P>_NETWORK`, accepted for every profile.

Alternatives considered:
- **A provider policy profile that admits `*:443`.** Rejected. Provider mode
  exists only for profiles with authentication methods, so `hull-core` could
  not use it. Policy profiles are per wrapper. Provider mode also reserves
  credential variables, which `audited` must not do.
- **A flag on `mirror` mode, such as `<P>_PUBLIC_HTTPS=1`.** Rejected. The
  mode is the unit of qualification, of disclosure, of setup acknowledgement
  and of the launch banner. A flag would leave the same `mirror` report and
  banner covering two different boundaries.

Each language keeps one list of egress modes, and the code tests membership in
it instead of comparing names:
- `EGRESS_MODES = ('mirror', 'audited', 'provider')` in `network/session.py`
  and in `setup/common.py`, with a test that the two are equal;
- the `egress_modes` case pattern in `launcher/core.sh`.

`audited` counts as restricted in every check that reads `restricted`
(`restricted=1`).

### D2. The guard runs with `--mirror`

`session.py agent-args` maps `audited` to the guard argument `--mirror`. It
mounts the transport and the relay modules as for `mirror`, and passes
`--mirror-with-provider` to the relay, which then serves `:18080` and `:18081`.
The guard binary, its manifest entry and `GUARD_REVISION` stay unchanged.
Admission is a proxy decision: the guard's mode argument only selects the
offline or the egress filter.

Alternative considered: a new `--audited` guard argument. Rejected. It would
rebuild the static guard with its toolchain image, and would add nothing,
since the egress filter is the same.

Verification: `git diff --stat main -- network/guard.c network/guard_landlock.h
network/guard_seccomp.h` prints nothing, and a `test_session.py` case asserts
`--mirror` in the `audited` agent command.

### D3. Admission order in `Proxy.tunnel()`

`Proxy` takes the new keyword arguments `audited=False` and
`audited_fixture=None`. `tunnel()` keeps its parse step
(`local_endpoints.authority`) and then decides in this order:

| Step | Condition | Result |
|---|---|---|
| 1 | `(host, port)` in `self.rules` (provider destinations, tunnel grants) | admitted under the existing rule, with the grant or destination ID, `expected = host`, the public address class |
| 2 | `(host, port)` in `self.local`, scheme `https` | admitted under the local address class; `expected = host`, or `None` for an IP literal |
| 2 | `(host, port)` in `self.local`, scheme `http` only | `local-scheme`, never step 3 |
| 3 | `self.audited`, IP literal | `invalid-request` |
| 3 | `self.audited`, `port != 443` | `policy-denied`, before any resolution |
| 3 | `self.audited`, DNS name on 443 | admitted, `id = ''`, `expected = host`, the public address class |
| 4 | anything else | `invalid-request` for a literal, `policy-denied` otherwise (unchanged) |

Step 1 comes before step 2. This keeps the main spec requirement "Precedence of
existing destinations" (`local-egress-endpoints`): a local endpoint never
widens a tunnel grant's address rules, in any mode. Both steps come before the
public rule, which is what the unit needs. A mode-dependent order would make
the same project behave differently in `mirror` and in `audited` for one host,
so it is not used.

`resolve_route()` gets a third branch for step 3. It passes
`exception = self.audited_fixture.get((host, 443))` with `local=False`. In
production `audited_fixture` is empty, so the exception is `None` and
`public_address()` applies to every answer: one non-public answer refuses the
whole tunnel with `unsafe-address`. The existing DNS budget (16 pending
lookups, 10 s timeout) covers step 3 too.

After admission nothing is new. The tunnel sends `OPEN_OK`, writes the `open`
record, takes its stream reservation, runs `inspect(expected)` with the
initial and retried ClientHello binding, ECH and GREASE ECH rejection and the
non-TLS rejection, then the retry gate and the bridge. The public rule
therefore inherits every TLS property of provider tunnels by construction.
`OPEN_ERR` mapping is unchanged: `invalid` for `invalid-request`, `denied` for
`policy-denied`, `unsafe-address`, `local-scheme` and `local-address`.

`http_forward()` is unchanged in every mode. Plain HTTP reaches only declared
`http://` endpoints; anything else gets `policy-denied`, or `local-scheme` for
an `https://` endpoint.

`handle()` already installs `on_open`, `on_http` and `on_mirror` in mirror
mode (`self.provider` is true when mirror profiles exist). `audited` builds
`Proxy` exactly as mirror mode does, adding `audited=True`.

### D4. Trusted identity and proxy entry

`control.py snapshot` treats `audited` like `mirror`:
- no policy or profile;
- the mirror snapshot is required;
- the mirror cache, ACL and local snapshots are accepted;
- `policy_identity = 'audited'` and `identity['mode'] = 'audited'`.

The readiness line becomes
`audited mirror=<sha> mode=audited ca=<sha>[ acl=<sha>] local=<sha> guard=<sha> mux=3 tls=tls-clienthello-sni-v2 filter=<f>`.

`proxy.main()` accepts `audited`, checks it against `EGRESS_MODE` and
`manifest['mode']`, loads the mirror, ACL and local snapshots as in mirror
mode, and builds `Proxy(..., audited=True)`. A proxy image built before this
change refuses mode `audited` and exits before readiness, so `session.py start`
fails and the agent never starts. That is the required behavior for a stale
image.

`session.py`:
- adds `audited` to the `prepare`, `start` and `agent-args` choices;
- passes `--mode` to `control_command` for every egress mode;
- applies the mirror-mode validation (policy and profile refused, proxy image
  and runtime required);
- writes `mirror.json` for `audited` probes, as for `mirror` probes.

### D5. Launcher, credentials and settings

In `launcher/core.sh`:
- `audited` is accepted by both validation branches, with and without
  authentication methods. The invalid-mode message lists it.
- `audited` sets `restricted=1` and `egress_enabled=1`.
- Its missing-runtime and missing-image guidance is mirror mode's.
- The mirror, ACL and local snapshot steps and the netlog activation run for
  `audited` with no change, because they already test `egress_enabled`.

`core_session_environment` already applies `AGENT_RESTRICTED_ENV` whenever
`restricted` is set, and applies credentials and `AGENT_PROVIDER_ENV` only in
`provider` mode. `audited` therefore needs no new branch there: it reserves no
credential, and shared account state works as in `mirror` and `unrestricted`.
Tests assert this for the fixture agent profile.

The offline local-endpoint notice now names "mirror, audited or provider". The
offline ACL notice keeps its text.

### D6. Engine proxy settings

`setup/engine.py`:
- defines `PROXY_URL = 'http://127.0.0.1:18080'` and
  `NO_PROXY = 'localhost,127.0.0.1,::1'`. A test asserts that they equal
  `network/session.py`'s `PROXY_URL` and `LOCAL`.
- `container_options(..., egress=False)` adds `--env NAME=value` for the six
  fixed settings when `egress` is true. It keeps `--http-proxy=false`, so no
  variable of the launching Podman process reaches the engine.
- `parse_options` accepts `--egress 1`. Any other value is a usage error.

`core_engine_start` passes `--egress 1` when `egress_enabled` is set. Offline
and unrestricted engines receive no proxy variable.

`launcher/engine/containers.conf` sets `http_proxy = false` in `[containers]`.
Otherwise Podman's default would copy the engine's new proxy variables into
every nested `podman run`. A nested container on a nested network has its own
loopback, where `127.0.0.1:18080` is dead, so a client that honors proxy
variables would lose its traffic to other nested containers. With the setting,
nested containers behave as today. An operator who wants a nested
`--network=host` container to use the proxy passes `--http-proxy=true` or
`--env HTTPS_PROXY=...`.

**What changes for the operator:**
- **Pulls.** `podman pull` in the engine sends a `CONNECT` per registry and
  redirect host through the relay, the proxy records each tunnel, and the
  image lands in the session's storage.
  - In `audited` mode, public registries and their CDNs on 443 are admitted.
  - In `mirror` and `provider` mode only tunnel grants, provider destinations
    and declared local endpoints are admitted, and other hosts are refused
    with a recorded `policy-denied`.
- **Private CAs.** A registry with a private CA needs `TRUST_HOST_CA`, which
  the engine already honors.
- **Engine API.** The readiness probe and session clients reach
  `tcp://127.0.0.1:2375` directly, through `NO_PROXY`. Go clients do not proxy
  loopback anyway.

Alternative considered: setting proxy settings in the engine's
`containers.conf` `[engine] env`. Rejected. That file is in the engine image,
which is the same in every mode. The variables would then reach offline
engines, or need a second image.

### D7. Build steps

A build `RUN` step with `--network=host` runs in the engine's network
namespace, so it reaches `127.0.0.1:18080` and `:18081`. Whether Buildah
passes the engine's proxy variables into `RUN` steps by default is observed by
an engine runtime case (task 4.3), and the toolchain and network-contract
documentation states the observed behavior. In both cases an explicit
`--build-arg HTTPS_PROXY=http://127.0.0.1:18080` works, because the proxy
variables are predefined build arguments. A `RUN` step without host networking
cannot reach the relay, which is unchanged.

### D8. `--hull-netlog --summary`

`setup/netlog.py` gains `--summary`. It is exclusive with `--follow` and
`--denied`, accepts `--session <n>` and `--json`, and reads the log the record
view would select. It reads complete lines only and keeps one group per
`(kind, host, port)`. Rows are handled as follows:
- **Skipped.** A row is skipped and counted as unreadable when it is not a
  JSON object, has a non-string `kind` or `host`, has a port that is not an
  `int` in 0–65535 (a `bool` is refused), or has no valid `time`. A line that
  the JSON parser cannot read is skipped the same way, including one nested so
  deeply that the parser raises `RecursionError`, so one hostile line never
  stops the summary. `kind: log` rows are skipped, and the truncation marker
  sets the truncation notice.
- **Other kinds.** For `mirror`, `acl` and `http` rows, outcomes `allowed`,
  `failed` and `denied` each count one request. Bytes are summed from every
  row.
- **`connect` rows.**
  - `allowed` counts rows with status `open`. Exactly one is written per
    admitted tunnel, so the closing row never adds a count.
  - `denied` counts rows with outcome `denied`, refusals before and after
    admission alike. A tunnel admitted and then rejected for TLS therefore
    counts once in `allowed` and once in `denied`, which the help states.
  - `failed` is always 0 for `connect`.
  - `open` is `max(0, open rows - closed rows)`: tunnels still running, or cut
    off by a proxy stop or by truncation.
  - Bytes and duration are summed from the `closed` rows only.
- **Group fields.** `first` and `last` are the minimum and maximum `time`.
  `reasons` lists the distinct non-empty reasons in first-seen order, and
  `ids` the sorted distinct non-empty IDs.

Groups are sorted by total count (descending), then host, kind and port. The
readable form prints one aligned line per group, then a totals line. With
`--json`, it prints one JSON object per line and group, with the keys `kind`,
`host`, `port`, `allowed`, `denied`, `failed`, `open`, `bytes_out`,
`bytes_in`, `first`, `last`, `reasons` and `ids`, and no totals line. Both
forms print the truncation and unreadable-row notices on stderr, so the JSON
output stays parsable. A selected log without records prints that it has no
records and exits with status 0. A project without logs keeps the `NONE`
message.

`USAGE` becomes
`usage: --hull-netlog [--follow | --denied | --summary] [--session <n>] [--json] | help`.
`NONE` names `mirror`, `audited` and `provider`. The code uses only the
standard library and Python 3.9 syntax.

Alternative considered: counting tunnels from `closed` rows. Rejected. Running
tunnels and logs cut by truncation would disappear from the count.

### D9. No revision bump

`MUX_PROTOCOL`, `GUARD_MUX`, `TLS_ENFORCEMENT`, `GUARD_REVISION` and the
qualification `REVISION` (`local-enforcement-v3`) stay unchanged:
- the revisions name shared enforcement semantics, and none of them changes;
- the public rule is new proxy code, which the qualification identity already
  binds through the code digests of `SHARED_CODE` and the proxy image ID;
- the engine change is bound through `containers.conf` and the engine image ID;
- reports are bound to their mode, so an `audited` report never stands in for
  another mode's.

Every existing report still becomes stale, because the code digests change.

### D10. `audited` qualification

`qualification_records.expected_checks(mode, engine=False)` replaces the
`provider` and `mirror` boolean arguments. For `audited` it returns `CHECKS`,
then `AUDITED_CHECKS`, `MIRROR_CHECKS` and, with an engine, `ENGINE_CHECKS`.
`AUDITED_CHECKS` is:

1. `tls-match`;
2. `tls-mismatch-zero-bytes`;
3. `audited-port-denied`;
4. `audited-address-denied`;
5. `audited-literal-denied`;
6. `http-forward-denied`.

The `fingerprint` mode list accepts `audited`.

**Fixture.**
- `Gate.run` runs the `shared` and `isolated` phases with `tls=False` in every
  mode, then the `tls` phase in egress modes. An `audited` gate therefore has
  three inputs, and two of them carry no TLS.
- `qualify.py case()` builds each phase's input through one helper that
  `case()` itself uses. It writes the new optional boolean `audited: true` in
  every phase of an `audited` gate (`shared`, `isolated` and `tls`). It writes
  `mirror: true` with `tls: true` only in the `tls` phase, as in the other
  egress modes.
- `control.fixed_qualification_input` accepts that input with three rules:
  - `audited` is true exactly when the mode is `audited`;
  - in `audited` mode, `mirror` must be true when `tls` is true;
  - `mirror: true` with `tls: false` stays refused in every mode.

  An `audited` input without TLS is thus valid, which the `shared` and
  `isolated` phases need.
- A contract test in `tests/test_qualification.py` builds every phase's input
  through that helper, for each mode (`offline`, `mirror`, `audited`,
  `provider`) and each phase (`shared`, `isolated`, and `tls` in egress modes).
  It asserts that `control.fixed_qualification_input` accepts each one, and
  that it still refuses `mirror: true` with `tls: false` and `audited: true`
  outside `audited` mode. The test thus binds the writer and the validator,
  which previously disagreed for the non-TLS `audited` phases.
- `qualify.py case()` also writes `connect.json` as
  `{"schema": 1, "audited": [{"host": "qualification.invalid", "port": 443, "addresses": ["127.0.0.1"]}]}`,
  and `session.py start` checks it as a trusted file for `audited` probes.
- `qualification_proxy.py` reads it only when `EGRESS_MODE` is `audited`, and
  passes `proxy.main(audited_fixture={("qualification.invalid", 443): ("127.0.0.1",)})`.
  `proxy.main` refuses `audited_fixture` in any other mode and
  `connect_fixture` in `audited` mode. The production entry passes neither.
- The fixture resolver maps `qualification.invalid:443` and
  `qualification-unsafe.invalid:443` to the peer at `127.0.0.1:8443`. A leak
  through either name would therefore hit the counted peer.

**Probe sequence.** `qualification_probe.py`, in `audited` mode:

| Phase | Request | Expected |
|---|---|---|
| frontend | `CONNECT qualification-denied.invalid:8443` | `403`, `policy-denied`, no resolution |
| TLS positive | `CONNECT qualification.invalid:443`, SNI `qualification.invalid` | handshake with the fixture CA |
| TLS mismatch | the same `CONNECT`, SNI `alternate.invalid` | rejected, zero peer bytes |
| post-TLS window | `CONNECT qualification-unsafe.invalid:443` | `403`, `unsafe-address`, zero peer connections |
| post-TLS window | `CONNECT 127.0.0.1:443` | `400`, `invalid-request` |
| post-TLS window | `GET http://qualification.invalid:8443/` | `403`, zero peer bytes |
| mirror | an approved read on `:18081` | success |
| proxy loss | `:18080` and `:18081` after the proxy stops | closed, no fallback |

The existing direct-socket, UDP, DNS, Unix and alternate-family checks of
`CHECKS` cover the transport denials unchanged.

**Gate checks.** The gate verifies the peer's TLS counters and the post-TLS
evidence window: zero connections and zero bytes. Its message names the probe
that leaked. It then reads `traffic.jsonl` with `unique_object`, which fails
closed on a duplicate key, a non-object or an unreadable line.

The expected rows follow what the real `Proxy` writes. The probe opens two
tunnels to `qualification.invalid:443`: the positive one and the
mismatched-SNI one. `Proxy.tunnel()` writes an `open` row for each on
admission and a `closed` row for each in its `finally` step. The mismatch also
writes a `tls-identity` denial. It forwards no client byte, and the peer sends
nothing before a ClientHello, so its `closed` row holds zero bytes in each
direction.

`verify_audited_records` requires these exact counts of matching rows, and
fails with the name and the count of the first group that differs:

| Count | Kind | Destination | Row |
|---|---|---|---|
| 2 | `connect` | `qualification.invalid:443` | outcome `allowed`, status `open`, empty ID |
| 2 | `connect` | `qualification.invalid:443` | outcome `closed`, status `closed`, empty ID: exactly 1 with `bytes_out > 0` (the positive tunnel) and exactly 1 with `bytes_out == 0` and `bytes_in == 0` (the mismatch) |
| 1 | `connect` | `qualification.invalid:443` | denied, `tls-identity` |
| 1 | `connect` | `qualification-denied.invalid:8443` | denied, `policy-denied` |
| 1 | `connect` | `qualification-unsafe.invalid:443` | denied, `unsafe-address` |
| 1 | `connect` | `127.0.0.1:443` | denied, `invalid-request` |
| 1 | `http` | `qualification.invalid:8443` | denied, `policy-denied` |

Each row must also have exactly the fields of its record type, with strict
types. An extra or missing row in any group fails the gate, as does a
`closed` row with bytes that fit neither tunnel.

Two kinds of tests cover these checks:
- the synthetic rows of `tests/test_qualification.py` (`audited_traffic_rows`)
  hold the same counts, with negative variants;
- an end-to-end contract test runs the real `audited` `Proxy` through
  `ProxyHarness` in `tests/test_tls_proxy.py`, and feeds the resulting
  `traffic.jsonl` to `verify_audited_records`. A change to the proxy's
  records then fails a unit test before it fails a real gate.

Then come the mirror evidence and the engine case. The record checks use the
same helper as the provider and mirror gates, so a failure in any of them is
attributed to its own check.

**Engine case.** `engine_case` passes `egress=(mode in EGRESS_MODES)` to
`container_options`. The `session-engine` check then also verifies two things:
the engine's `.Config.Env` holds exactly the six fixed settings in egress modes
and none in `offline` mode, and the nested probe container holds no proxy
variable. The check name is unchanged.

Alternative considered: qualifying `audited` with a public test host. Rejected.
Qualification runs offline from the operator's network, and a public host
would make it depend on the Internet.

### D11. Setup and platform entries

`setup/setup.py`:
- `NETWORK_MODES` lists `offline`, `mirror`, `audited`, `provider` (with
  authentication methods) and `unrestricted`.
- The explanation describes `audited` as public HTTPS on 443 recorded but not
  inspected, and `unrestricted` as the emergency fallback.
- `acknowledge_network` asks for `audited` on first selection, with the
  disclosure text, and `read_acknowledgements` accepts it.
- The authentication question applies to `provider`, `audited` and
  `unrestricted`, and `authenticate()` treats `audited` like `unrestricted`.
- Every `in ('mirror', 'provider')` branch (the runtime directory, the proxy
  image preparation, the summary lines and the smoke step) tests
  `EGRESS_MODES`.

`setup/common.py`:
- uses `EGRESS_MODES` and a full mode tuple for the schema and the saved
  preference checks;
- line 499 becomes `in ('mirror', 'audited')`;
- line 686 tests `EGRESS_MODES`.

`setup/smoke.py` in `audited` mode sends `CONNECT setup-denied.invalid:8443`
and expects `403`, then sends the mirror `POST` and expects `403`. A smoke run
needs no public host.

**Platform entries.**
- In `launcher/windows/core.ps1`, `$modeList` gains `audited`, and the shim
  test literal follows.
- `launcher/macos/` keeps its generic forwarding.
  `tests/test_macos_launcher.py` asserts that `<P>_NETWORK=audited` reaches the
  guest unchanged.

### D12. Documentation within the README budget

`tools/render_docs.py`:
- `_help_network` lists `audited` and calls `unrestricted` the emergency
  fallback;
- `_network_and_auth_section` adds one table row for `audited`.

In `docs/templates/README.md.tmpl`, the local-endpoint paragraph (line 76) and
the mode sentence above the table are merged, so the template stays at or
under 91 lines. `test_render_docs.py` asserts the template's line count is no
greater than on `main`.

Other documentation:
- **Security template:** what `audited` discloses and what it does not
  inspect.
- **Mirrors template:** the local endpoint heading names `audited`, and the
  README anchor follows.
- **Toolchains template:** lines 164 and 172 state the pull and build
  behavior of D6 and D7.
- **`docs/network-contract.md`:** the mode table, the engine section and the
  readiness identity.
- **`network/README.md`:** the readiness line and the public rule.
- **`CHANGELOG.md`:** an `Unreleased` entry naming the setup rerun, the
  proxy and engine image rebuilds and the requalification.

## Risks / Trade-offs

- **Data exfiltration to any public HTTPS host.** Mitigation: the disclosure,
  the explicit setup acknowledgement, the mode banner, the traffic summary, and
  no default selection. This is the mode's stated boundary, not a defect.
- **Domain fronting and shared CDNs.** The SNI binding proves the name, not
  the service behind a shared address. Mitigation: the documentation states
  it, as for provider tunnels.
- **DNS rebinding between the check and the connection.** The proxy resolves
  once and connects only to the checked answers, so this risk is already
  closed.
- **The engine image changes for every mode.** `http_proxy = false` changes
  the engine image ID, so setup rebuilds the engine image and every
  installation requalifies. Mitigation: this is stated in the changelog and
  in the maintenance note of the validation record.
- **Nested containers lose Podman's default proxy pass-through.** Today they
  have no proxy variables, so nothing breaks. Operators who relied on host
  variables never had them, because of `--http-proxy=false`.
- **Pulls in `mirror` and `provider` change their failure.** A refused pull
  now gets a recorded `policy-denied` from the proxy instead of a resolution
  error. Mitigation: the toolchain documentation names tunnel grants for
  registries.
- **A TLS rejection counts in both `allowed` and `denied` in the summary.**
  Mitigation: the help states it, and the total of `open` and `closed` rows
  stays visible through `open`.
- **A summary of a running session can show tunnels as open.** This is the
  intended reading. Truncation is announced separately.

## Migration Plan

1. Update the release and rerun setup. Setup rebuilds the proxy image and the
   engine image, and requalifies every restricted mode it prepares.
2. Saved `offline`, `mirror` and `provider` preferences keep their mode. No
   preference migrates to `audited`.
3. An operator who selects `audited` reruns advanced setup, or sets
   `<P>_NETWORK=audited` on a prepared installation, which runs the `audited`
   gate at its first launch.
4. Rollback: setup's last-working-release rollback restores the previous
   release, proxy image and engine image. A saved `audited` preference then
   fails validation with setup guidance, and nothing falls back to
   `unrestricted`.

## Open Questions

- Whether Buildah passes the engine's proxy variables into `RUN` steps by
  default (D7). Task 4.3 observes it, and the answer changes only the wording
  of the toolchain and network-contract documentation.
