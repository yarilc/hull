# Network policy contract

## Remote inference and data confidentiality

Remote inference sends prompts and selected context, which may include workspace data,
to the chosen provider. Hull limits provider connections to the hosts in the selected
profile. The request content and the provider account used within the end-to-end TLS
connection are outside that filter's scope.

Offline and mirror modes cannot reach a hosted model. `audited` admits public
HTTPS on port 443 through the recorded proxy (see below), and `unrestricted` is
the emergency fallback with no guard, proxy or traffic log. Keeping inference
inputs on the machine requires a compatible harness and a locally available
model. The reference shell has no provider profile.

## Dependency mirror

Explicit `mirror`, `audited` and `provider` modes serve operator-approved
read-only dependencies through `http://127.0.0.1:18081/mirror/`. The trusted
service opens verified HTTPS connections to the configured repositories.
Approved upstreams can see the requested paths, allowed read headers and
timing. Provider mode also offers this endpoint and keeps its end-to-end
CONNECT tunnels. Every mirror-enabled session also runs the CONNECT frontend at
`127.0.0.1:18080` and sets the uppercase and lowercase HTTP/HTTPS proxy
variables with the loopback bypass `localhost,127.0.0.1,::1`; in `mirror` mode
its allowlist holds only the project's tunnel grants, so without them every
CONNECT is denied and recorded. `audited` also admits public DNS names on port
443 under the public rule below, while IP literals and other ports are refused.
Offline mode starts without either channel. Metadata rewriting accepts npm
metadata up to 64 MiB and PyPI, Cargo and verified indexes up to 8 MiB,
decoding upstream `gzip` for rewritten metadata and refusing other codings.
npm metadata is parsed strictly member by member (rejecting malformed input
and duplicate names), with at most one large index held at a time so
concurrent rewrites stay inside the egress proxy's 256 MiB budget; failures
return HTTP `502` with `mirror-index-too-large`, `invalid-mirror-index`,
`unsupported-mirror-index-encoding` or `mirror-index-busy` in the traffic log.

A nested container or build step uses `--network=host` to join the session
engine's network namespace and reach the confined listener. The private
profile library and upstream trust inputs stay in the operator's installation.

This contract applies to every product tree: the reference `hull-core` and
the seven agent products (`hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`,
`hull-quartz`, `hull-slate` and `hull-jasper`). Each product's definition under `products/`
carries its profile. The reference profile declares no authentication method,
so the reference offers no provider mode; the provider sections describe the
shared code, which the shared tests exercise with the fixture profile and each
agent product ships.

Status: mandatory implementation/acceptance complete; specifications synchronized
and change archived as `2026-11-07-add-enforced-network-egress` following
the IPC design revision. IP-only tests passed, but an unapproved workspace Unix
socket bypassed that candidate, now replaced by mandatory native confinement.
The ABI-3 guard and multiplexed proxy are integrated; evidence and remaining
authenticated compatibility gaps are recorded separately.
See [the validation record](validation/README.md). A real account request using existing
OAuth credentials, fresh isolated login, saved-credential reuse and automatic
refresh after expiry passed in operator-reported checks. Real-key API access
remains unverified.
API-key support remains implemented with mandatory synthetic coverage; the
separately authorized real-key check is optional and unavailable without a key,
and does not block this change or account use. It is not counted as a passed
real-provider test.

The durable contract is [network-egress](../openspec/specs/network-egress/spec.md).
The [archived change](../openspec/changes/archive/2026-11-07-add-enforced-network-egress/)
retains the design, delta specifications, completed tasks and optional real-key
API check.

## Project egress ACLs

Project ACLs extend the same loopback endpoint with a generic `web` route family,
`http://127.0.0.1:18081/acl/<host>[:<port>]/<path>`. The operator manages them
on the host with `--hull-acl add|list|remove` from the project directory; they
are stored per project outside every session-writable mount and keyed by the
canonical project path, with a linked Git worktree resolved to its main
repository only when the main repository names the worktree back. A rule is an
exact HTTPS host, optional port and normalized, segment-bounded path prefix, or
the `github.com/<owner>/<repo>` preset for raw files and archives. Wildcards, IP
literals, plain HTTP, credentials, query strings, fragments, dot segments and
unsafe encoding are refused. A project holds at most 64 read ACLs, counted
separately from its tunnel grants.

ACLs are active in mirror-enabled modes: `mirror`, `audited`, and `provider` on
agent products, where read ACLs never extend the CONNECT destinations. The launcher writes
a per-session snapshot next to the mirror snapshot; `control.py` validates it,
copies it read-only into the proxy configuration and binds its SHA-256 into the
manifest and the readiness identity (`acl=`). The trusted mirror accepts only
bodyless `GET`/`HEAD` within an active route, without a query string, and uses
the mirror's verified HTTPS, trusted resolution, address validation, header
allowlist, credential stripping and response bounds. Redirects are followed only
to another active ACL route without `?`; ACL responses are never cached. The
in-session `hull-fetch` helper rewrites an approved HTTPS URL to its route; its
route list is a convenience for messages, and the proxy enforces every request.
An `offline` launch prints the number of inactive ACLs and opens no channel.

Approved ACL hosts see the paths read and their timing and may return arbitrary
content; a request path can carry data to them. The prefix bounds this residual
channel to the hosts and prefixes the operator chose.

### Tunnel grants

Gateway reads and tunnel grants are separate ACL kinds. `--hull-acl add --tunnel
<host>` stores a tunnel grant: one exact DNS hostname, lower case without a
trailing dot, with no scheme, path, port, wildcard, IP literal or userinfo. It
lives in `<store>/tunnel/<key>.json`, with the project key, library lock and
file checks of the read ACLs; releases before tunnel grants never read that
directory, so they give a project less access, never more. A project holds at
most 64 tunnel grants, counted separately from its read ACLs. Both kinds share
the launch snapshot (`tunnels` next to `acls`, covered by the same `acl=` binding),
activation, IDs, `list`, `remove` and the inactive-ACL notice. `add`, `list` and
the startup banner mark a tunnel grant as full access.

In mirror-enabled sessions the CONNECT allowlist is the selected provider
profile's destinations (none in `mirror` mode), declared local endpoints plus
`(<host>, 443)` for each grant, without an address exception; a grant for a
host the profile already holds keeps the profile entry. A granted tunnel meets
every provider tunnel requirement: exact destination match, initial and retried
ClientHello server-name binding, ECH and non-TLS rejection, trusted resolution
and connection-time address validation. No LAN exception applies, and a direct
socket to a granted host still fails. A tunnel admitted only by a grant records
the grant's ID in its `connect` records; denial records are unchanged.

### Audited public rule and precedence

`audited` mode admits a `CONNECT` to a valid ASCII DNS hostname on port 443
that no provider destination, tunnel grant or local endpoint covers. The
trusted proxy resolves the name itself and connects only when every answer is
a public address; a private, loopback, link-local, metadata or mixed answer is
refused with `unsafe-address` without a connection. IP literals are refused
with `invalid-request`, and any port other than 443 with `policy-denied`
before resolution. Admitted tunnels use the provider TLS enforcement unchanged:
initial and retried ClientHello server-name binding, ECH/GREASE/ESNI and
non-TLS rejection, and no client byte upstream before checks pass. TLS stays
end to end, and records carry an empty ID. Plain HTTP to an undeclared
destination is refused with `policy-denied` and zero upstream bytes.

Precedence is fixed: provider destinations and tunnel grants first, declared
local endpoints second, the public rule third. A declared `https://` local
endpoint keeps its local address class and server-name rule; a `CONNECT` to a
declared `http://`-only endpoint is refused with `local-scheme` and never falls
through to the public rule. A tunnel grant and a local endpoint on the same
host and port follow the grant. The fixture-only address exception exists only
in the qualification fixture entrypoint; production takes no exception.

A tunnel grant is a destination boundary only. The session gets a two-way
channel to everything the host serves; methods, paths and bodies inside the
tunnel are not inspected, client credentials are not removed, and the host and
the services it carries can receive session data, including an account named by
a prompt injection on a multi-tenant host. Encrypted HTTP Host, shared services
and domain fronting with a matching server name stay out of reach, with the same
limits as provider tunnels. `hull-fetch` stays the read ACL helper: for a URL
outside every read ACL whose host has a tunnel grant it fails without a request
and says to use the URL directly. `--hull-netlog --denied` summarizes the denials
of a log and prints `<name> --hull-acl add --tunnel <host>`, with the product
command first, for each CONNECT denied by policy on port 443; it never adds a
grant.

The trusted proxy also writes a session traffic log, `traffic.jsonl`, in its
private log directory: one record per mirror or ACL request, per plain-HTTP
local endpoint exchange (`http` kind) and per CONNECT open and close, with fixed
reason codes. Paths appear only for allowed mirror and ACL reads, taken from the
normalized route; local endpoint records keep an empty path and carry the
endpoint ID, as do tunnels admitted by an endpoint (an `audited` public tunnel
carries an empty ID). Denial records keep the existing content (destination,
port, session and reason), and no header, credential, query string, body or raw
rejected input is recorded. The log stops at 5 MiB with a truncation marker;
`denials.jsonl` remains as the denial-only view. At shutdown the launcher
retains it per project under the egress runtime directory, keeping 10 sessions,
and `--hull-netlog` prints the running or a retained log. `--hull-netlog
--summary` groups all records by kind, host and port, counts each tunnel once
from its opening and closing pair, sums bytes from closing records, reports
open tunnels, first and last time, reasons and IDs, and prints a totals line
(one JSON object per group without totals with `--json`); truncation and
unreadable-row notices go to stderr and it cannot be combined with `--follow`
or `--denied`. `offline` and `unrestricted` sessions produce none; `mirror`,
`audited` and `provider` sessions do.

## Local endpoints

`--hull-local` manages a global, host-private store of exact HTTP or HTTPS
services on the host or LAN, shared by every project and product. The store is
`${XDG_DATA_HOME:-~/.local/share}/hull-local/endpoints.json` on native Linux
and `<host_root>/shared/local/endpoints.json` through the macOS and Windows
entries; every writable state mount overlapping it is refused. Each entry is a
canonical `http://` or `https://` origin with an explicit port and a DNS name of
at least two non-numeric-last-label labels or a canonical IPv4 or bracketed IPv6
literal. The store holds at most 64 endpoints and one scheme per host and port.

Endpoints are active in `mirror`, `audited` and `provider` modes: each launch
snapshots the store into the session directory, `control.py` revalidates it,
copies it read-only into `config/local.json` and binds its SHA-256 into the
manifest and the readiness identity as `local=<sha256>`. The proxy readiness
line is
`<base policy identity> mirror=<sha256> mode=<mode> ca=<sha256> acl=<sha256> local=<sha256> guard=<sha256> mux=4 tls=tls-clienthello-sni-v2 filter=<id>`:
the mirror, ACL and local fields follow the base policy identity and come
before ` guard=`. The base policy identity is `mirror` or `audited` in those
modes and the policy revision in `provider` mode, so an `audited` line starts
`audited mirror=<sha256> mode=audited ca=<sha256>`. Every non-probe launch in
an egress mode writes the mirror, ACL and local snapshots, so a line from such
a launch holds all three fields. Probes take no local snapshot. An `offline` launch prints an
inactive notice for stored endpoints; `unrestricted` reads none.

The local address class is a fixed allowlist (`10.0.0.0/8`, `172.16.0.0/12`,
`192.168.0.0/16`, `100.64.0.0/10`, `169.254.0.0/16`, `fc00::/7`) with the cloud
metadata addresses excluded. Loopback, unspecified, multicast, reserved,
IPv4-mapped, IPv6 link-local and public addresses are refused. The class is
checked for IP literals at add time and for every address of a trusted DNS
answer at connection time (`local-address`). `host.containers.internal`
reaches the backend host gateway (`169.254.1.2` pasta, `10.0.2.2` slirp4netns,
`192.168.127.254` gvproxy); a service bound only to host loopback stays out of
reach. Provider destinations and tunnel grants keep precedence for their host
and port, and a local endpoint never widens their address rules.

The multiplexed transport carries plain-HTTP local endpoint requests as the
`HTTP_OPEN` stream kind (protocol revision 3, counted in the existing stream
limits). The proxy parses and validates every request head itself: methods
`GET`, `POST`, `PUT`, `DELETE`, `PATCH`, `HEAD` and `OPTIONS` with `HTTP/1.1`,
absolute `http://` targets only, at most 8 KiB and 100 header fields, one
matching `Host`, no obsolete folding or control characters, no `Upgrade`, one
`Content-Length` or exactly `Transfer-Encoding: chunked`, and only the allowed
`Expect: 100-continue` and `TE: trailers`. It rewrites the request to origin
form with the canonical `Host` and `Connection: close`, strips hop-by-hop,
`Proxy-*` and `Connection`-nominated fields, streams request bodies (canonical
chunk re-encoding with dropped trailers bounded to 8 KiB) within the existing
flow-control and memory bounds, answers `100 Continue` itself, accepts interim
`100`/`102`/`103` responses, refuses `101` or an invalid head within 32 KiB as
`502`/`upstream-invalid`, and relays the final response body unchanged until
the upstream closes it so chunked and SSE responses stream. Long generations
should stream, since an idle exchange uses the 300-second tunnel idle timeout.

For a declared `https://` endpoint, CONNECT is admitted after the same address
class check and the tunnel keeps TLS end to end. DNS-named endpoints require
matching initial and retried ClientHello SNI (`tls-identity` /
`tls-retry-identity`). IP-literal endpoints connect to the exact address without
DNS and require a ClientHello without any `server_name` extension for both the
initial and retried hello (`ClientHello(None)`); non-TLS, malformed,
unsupported-version, ECH and GREASE ECH inputs are refused with zero bytes
forwarded. A CONNECT to an `http://`-only endpoint is refused with `local-scheme`,
and a plain-HTTP request to an `https://`-only endpoint also records
`local-scheme`. Self-signed or private CAs are trusted only through
`TRUST_HOST_CA`. The guard is unchanged and reports `GUARD_MUX = 2` in
`--version`; `MUX_PROTOCOL = 4` is the wire revision.

## Portable behavior

| Mode | Agent access | Session container engine (library images) |
| --- | --- | --- |
| unset/empty effective mode | Agent products: ordinary launch stops with setup guidance. Reference product: `offline` | As the selected mode |
| `offline` | Own loopback, pipes and fixed-peer socket pairs only; stored local endpoints are inactive | No external path; library images only |
| `mirror` (explicit) | Loopback/pipes/pairs, read-only mirror and ACL routes, CONNECT to project tunnel grants and declared `https://` local endpoints, plain HTTP only to declared `http://` local endpoints | The session's mirror routes, tunnel grants and local endpoints through the proxy; library images only; pulls use the proxy |
| `audited` (explicit) | Loopback/pipes/pairs, read-only mirror and ACL routes, CONNECT to project tunnel grants, declared local endpoints and any valid public DNS name on port 443 (recorded, contents not inspected); plain HTTP only to declared `http://` local endpoints | The session's mirror routes, tunnel grants, local endpoints and public-443 tunnels through the proxy; library images only; pulls use the proxy |
| `provider` (profiles with authentication methods) | Loopback/pipes/pairs and preconnected exact-destination proxy, including declared local endpoints next to provider destinations and tunnel grants | The session's proxy policy, destinations and local endpoints through the proxy; library images only; pulls use the proxy |
| `unrestricted` (explicit only) | Emergency fallback: ordinary runtime networking with no guard, proxy or traffic log; reads no local endpoint | The session's network; may also pull |

Host Podman delegation was removed in every mode: an exact `<P>_PODMAN=1`
stops the launch with migration guidance. The engine shares the session's
network namespace, so its containers inherit the boundary of the mode.

New users first run a product tree with `--hull-setup`, then use its managed
launcher, which supplies validated saved preferences. Explicit operator modes
remain supported for manual installations and maintenance. An unset or empty
`<P>_NETWORK` selects the profile's default mode: `provider` for a profile
that declares authentication methods, and `offline` for the reference shell
`hull-core`, which refuses `provider` because its profile declares no
authentication method. A default `provider` launch without the settings that
setup saves stops with setup guidance before runtime checks, engine queries
and state creation. A managed launch keeps an explicit empty override, which
selects that same profile default and never the saved mode. No
working-directory configuration is discovered. Offline sessions have no
external network. Standalone qualification takes the same profile default
(`selected_mode` in `network/qualification_records.py`) and keeps its fixed
protected controls; it cannot launch an arbitrary command. Maintenance consent
never selects a mode.

Unknown modes fail before image operations. Restricted setup errors never retry
with unrestricted networking. Operator configuration selects the outer policy;
workspace/application settings, native approvals, YOLO, and shell mode cannot
broaden it. Restricted agents have no direct route, external resolver, UDP/QUIC,
host/LAN/metadata access, lateral session access, or proxy administration access.

## Required kernel and IPC boundary

Restricted agent and session proxy containers drop all capabilities and enable
container-level no-new-privileges before code executes. Caller identity,
keep-id user namespaces, standard OCI seccomp, host security policy and mount
restrictions remain unchanged. Hardening rejection stops preparation without
adding privileges or retrying with unrestricted networking. Explicit
unrestricted launches receive the same agent capability drop, no-new-privileges
and resource budgets, but no egress proxy, guard or network restriction.
Agent memory, CPU and process budgets, the set of budgets actually enforced, the
mechanism enforcing the process budget (cgroup, process rlimit or none) and the
optional lifetime are part of the qualification identity: changing them
requires requalification.

Every session proxy has budgets of 128 processes and 256 MiB memory, enforced
for each controller (`pids`, `memory`) the rootless engine delegates; a budget
whose controller is not delegated is not requested and is announced. Without
`pids`, the process budget falls back to a process rlimit of 128 on engine
kernels from Linux 5.14, like the agent's. On that fallback the first process of
the agent, the proxy and the session engine sets the limit inside the
container, through a fixed `/bin/sh` step or the engine's startup program, and the
engine applies no process rlimit: one applied at creation counts every
container of the user. `podman exec` processes get the engine's default
limits; only trusted host-side checks start them. With the fallback, the
machine as a whole is bounded only by the user's own process limit. Egress-mode
startup verifies configured and effective cgroup v2 limits, or under the
fallback the proxy's step and its effective process rlimit, plus actual proxy
hardening before agent execution: an enforced limit must be exact and an
unenforced one absent. An unknown cgroup layout, an unverifiable controller list
or an ignored delegated limit blocks preparation. Proxy failure or exhaustion
leaves outbound access closed and retains bounded owned cleanup and primary
application/signal status. Per-session budgets do not replace multiplex/TLS
inspection bounds.

All four restricted modes (`offline`, `mirror`, `audited` and `provider`) require a
protected static native bootstrap before any application, interpreter, relay or
shell initialization. Native Linux and WSL2
x86_64 and Linux aarch64 on Apple Silicon Podman Machine require a matching
guard, usable Landlock ABI >= 3, rootless same-host Unix Netavark/Podman
>= 4.9, standard OCI seccomp and the complete local qualification gate. Exact
kernel/server pins and upper version bounds do not determine admission. The
previous WSL 6.6.87.2 / server 4.9.3 results remain measured evidence. SELinux and
AppArmor may stay enabled without guaranteed compatibility; policy failures stop
startup without weakening them. An ABI query or mock pass alone is insufficient.

The bootstrap sets no_new_privs, installs ABI-3 MAKE_SOCK/REFER filesystem rules,
and stacks the filter for the verified native x86_64 or aarch64 ABI on the
standard OCI profile.
SELinux, noexec tmpfs and ordinary rootless privileges remain unchanged. Deny new
socket families except IPv4/IPv6 (contained by private network=none), including
Unix, VSOCK and Netlink. Permit only connected AF_UNIX stream/seqpacket pairs;
deny retargetable datagram/raw pairs, compat/x32 syscall ABIs, io_uring operations
and pidfd_getfd. A failed rule/filter installation stops before agent code.
Never replace/weaken the OCI profile or retry unrestricted automatically.
The bootstrap also rejects every nested mount below the private `/tmp`, `/run`
and `/var/tmp` roots, except the engine's `/run/.containerenv` file, the
verified `/run/hull-egress` of an egress mode (`mirror`, `audited` or `provider`),
and `/run/secrets` only as a
read-only tmpfs. The launcher, proxy and qualification gate mount that empty read-only tmpfs at
`/run/secrets` so engine default mounts there (RHEL `mounts.conf` subscription
secrets) are skipped; a writable `/run/secrets` still stops startup.

A session in an egress mode (`mirror`, `audited` or `provider`) retains exactly one
bootstrap-verified preconnected data channel to its protected session proxy;
`offline` retains none. A versioned bounded
multiplex protocol supports repeated/concurrent independently authorized tunnels.
The relay is confined. The relay worker is non-dumpable and a child of the
guard, not of the application, so the application can neither list its
descriptors nor open its memory. No
unfiltered supervisor remains, and neither proxy nor protocol sends host
descriptors or exposes administration. The guard stays as
the container's confined init: it runs the application as a child in the
terminal's foreground process group, forwards the signals sent to it, reaps
orphans, exits with the application's status, and holds neither the data FD
nor standard input and output. The guard is non-dumpable, so the application
cannot list its descriptors or open its memory. Channel death fails
closed and requires a new session; no finite one-shot socket pool or reconnect
exception is permitted. Close the data FD before executing the application branch.
An established channel does not expire merely because no frames arrive: an idle
prompt needs no heartbeat or reconnect. After the first frame byte, header and
payload completion share an absolute 10-second deadline. Stream idle operations
remain bounded at 300 seconds and tunnel lifetimes at 12 hours; ordinary tunnel
expiry and missing close acknowledgement preserve a healthy session channel.
The caller waits at most ten seconds for acknowledgement after CLOSE transmission;
compact closing records occupy the existing 64-stream budget until remote CLOSE.
Exhaustion refuses new local opens while existing healthy tunnels continue. Late
frames retain state/credit checks; discarded DATA receives no new credit. A
64-entry control queue, one sender and at most 64 shared stream-close tasks bound
closure work. Temporary queue saturation applies bounded backpressure outside
stream locks; queue admission, writer-lock acquisition and drain share an
absolute 30-second control-write budget. Sustained write failure closes the
channel; recoverable congestion alone does not. EOF, incomplete
frames, protocol errors and actual proxy loss continue to fail closed.

External pathname/abstract Unix services stay inaccessible regardless of mount,
alias, socket type or creation time. **New named Unix services and unconnected Unix sockets are denied everywhere,
including private tmpfs.** Existing connected pairs may have inert private names,
but cannot become listeners, retarget or publish on host binds. Preserve own-loopback services, pipes and
fixed-peer connected stream/seqpacket pairs. Verify attempts to retarget those
pairs, descriptor transfer and inheritance against controlled external peers.
Host agents, named caches/daemons and external supervisors are incompatible with
restricted mode; a private runtime directory does not restore named IPC.

Landlock additionally denies socket inode creation/placement on shared file
state. Verify private /tmp, /run and /var/tmp roots and reject overlapping binds;
explicit REFER grants retain baseline ordinary rename/link/Git/worktree behavior.
Keep HOME/configuration unchanged and use a private 0700 XDG_RUNTIME_DIR for
ordinary runtime files. Preserve validated terminal/pipe/file stdio and close all
other inherited handles before preparation. Explicitly use private PID/IPC
namespaces; expose no host process, namespace, ring or device handles.

The release matrix records kernel/architecture, ABI, bootstrap/filter/protocol
identities, engine/backend, standard OCI policy, filesystem and actual positive/
negative results. Test Unix bypasses, alternate-family denial with positive
controls, async/compat syscalls, actual tool execution and session lifecycle.
Historical IP-only passes and mocked guard passes remain component evidence.
Startup requires current protected installation qualification plus mandatory
per-session checks. Qualification uses controlled positive/negative IP/IPC,
alternate-transport and provider TLS evidence in the actual production path;
an unavailable required control is blocking. Reports bind the actual host/boot,
engine/backend/security artifacts, code, immutable images, selected policy/profile,
CA trust, hardening and the engine host's IPv6 state. On kernels booted without
IPv6, kernel rejection of `AF_INET6` replaces the IPv6 positive control; any
contradictory evidence blocks. Changed inputs invalidate reuse; unobservable active LSM
policy identity causes a fresh gate each launch. Local qualification does not
claim exhaustive platform acceptance. Authenticated
account login/reuse/refresh has scoped manual evidence; optional real-key API
readiness remains unverified. Actual tool execution has a separate synthetic
Messages-API check.

These semantics are the common contract. Each product tree assembles the
shared files with its own profile and policies and records its bootstrap
integration, compatibility and enforcement evidence before a release. Kernel
and API references are recorded in the change's design; this document does not
claim that the current environment passed them.

Provider policies are versioned protected inputs outside writable mounts. They
select exact normalized hostnames and ports, normally HTTPS CONNECT on 443.
Connection-time IPv4/IPv6 validation denies private/special destinations and DNS
rebinding. Explicit local exceptions require an exact destination, address scope,
and port. Denials never add exceptions. TLS verification remains enabled without
decryption. Shell/commands that ignore proxy variables remain isolated.

API and account authentication use separate profiles. SSO, cloud/gateway/local
providers, optional features, Git, registries, browsing, and MCP destinations
require explicit reviewed additions. Record policy revision, source date, CLI
version, authentication method, and actual compatibility evidence. Disable
unnecessary optional traffic using version-supported controls.

Image pulls, proxy acquisition, and build RUN steps are separate host maintenance
activities. Exact operator maintenance authorization is required for acquisition
or builds; selecting unrestricted runtime mode does not authorize maintenance.
The runtime filter does not constrain those host activities. Do not forward
maintenance authority into the agent.

Each session owns distinct recoverable resources. Setup failure and shutdown
remove only owned resources within one 20-second budget and preserve the primary
exit/signal status. Proxy failure leaves outbound connections closed. Protected
bounded logs contain sanitized destination/port/reason, never secrets or payloads.

## Session container engine

Every session gets a private container engine unless the operator starts it with
`<P>_ENGINE=0` (`session-container-engine`). It does not open a path around the
boundary:

- **Network:** the engine owns the session's network namespace, created with the
  session's own network options (`--network=none` in offline, mirror, audited and
  provider mode), and the session joins it. Nested containers, with their own
  namespace or with `--network=host`, have no route, DNS or connection that the
  session lacks. In `mirror`, `audited` and `provider` the engine receives
  exactly the six fixed loopback settings (`HTTP_PROXY`, `HTTPS_PROXY`,
  `http_proxy`, `https_proxy` set to `http://127.0.0.1:18080`; `NO_PROXY` and
  `no_proxy` set to `localhost,127.0.0.1,::1`) and keeps `--http-proxy=false`,
  so `podman pull` uses the trusted proxy under the active mode's policy and
  each registry or redirect tunnel is recorded. Offline and unrestricted engines
  receive no proxy variable. Nested containers inherit neither the engine's nor
  the session's proxy variables by default (`http_proxy = false` in both the
  session engine's and the runtime image's `/etc/containers/containers.conf`);
  pass `--http-proxy=true` or `-e` to nested `podman run` to opt in explicitly.
  A `--network=host` build `RUN` step joins the engine's network namespace and
  can reach `127.0.0.1:18080` and the mirror at `127.0.0.1:18081`; pass
  `--build-arg HTTPS_PROXY=http://127.0.0.1:18080` (or `--http-proxy=true`)
  explicitly, since neither engine nor session proxy variables are forwarded
  into `RUN` steps by default, and private registry CAs use `TRUST_HOST_CA`. A `RUN` step
  without host networking cannot reach the loopback relay. Offline pulls still
  fail; library and session-storage images remain available.
- **Guard:** nested containers do not run under the in-process guard. Their reach
  is bounded by construction: the session's network namespace, and engine mounts
  limited to the workspace, the library's read-only image store and the CA
  bundle when trusted. No Podman socket, state, configuration or credential is
  mounted, and `/run/secrets` is masked.
- **Cgroup delegation:** an eligible engine (private cgroup namespace, cgroup v2
  root mounted read-write with `nsdelegate` and owned by its user namespace's
  root) gets its own cgroup subtree, delegated to the engine user by its startup
  step, so nested containers can run systemd and take explicit limits
  (`support-nested-systemd-containers`). The step is the only root process of
  the engine and holds `CHOWN` only to delegate; afterwards `CHOWN` stays only in
  the bounding set. The session budgets stay on the engine's cgroup: the kernel's
  `nsdelegate` rule forbids writes to the limit files of a cgroup namespace root
  from inside it, whoever owns them.
- **Qualification:** restricted qualification adds the `session-engine` check. A
  probe engine configured like a session's must show its documented hardening
  (PID 1 as the engine user with `cap_setuid,cap_setgid,cap_sys_chroot` and the
  bounding set with `cap_chown` as well, no root process, no-new-privileges, the
  derived seccomp profile, the keep-id mapping, the TUN device and no FUSE
  device) and a read-only store; a nested container started with `--network=host` must see its
  own procfs and host name, no secrets, no route and no TCP path out. In egress
  modes its environment holds exactly the six fixed proxy settings with no caller
  proxy variable, and a nested container holds no proxy variable. Every limit
  file of the engine's cgroup root must refuse a write, both from the engine user
  without capabilities and from a nested root that mounts the engine's cgroup
  namespace read-write; on a delegated engine that nested container must run in a
  cgroup of its own. The engine's delegation state (`delegated`, or `ineligible:
  <reason>`, which is no failure) is recorded in the report. The report binds the
  engine image ID and the seccomp profile digest, and a launch that starts an
  engine runs `qualify.py check --engine` (`qualify.py bootstrap --engine` in a
  managed launch whose installation setup validated), which refuses an
  installation without them.

| Check | Tests |
| --- | --- |
| No path out of an offline session | `tests/test_network_runtime.py::test_offline_session_engine_has_no_external_path`; the `session-engine` probe (`tests/test_qualification.py::test_engine_case_checks_hardening_views_and_reach`, `run-runtime.sh --qualification`) |
| Private views, no secrets, read-only store | `tests/test_runtime.py::SessionEngineTests`; the `session-engine` probe |
| Hardening exceptions | `tests/test_engine.py::EngineOptionsTests`; the `session-engine` probe |
| Cgroup delegation and unwritable budgets | `tests/test_engine.py::EngineCgroupTests` and the startup program tests; the `session-engine` probe (`tests/test_qualification.py::test_engine_case_checks_hardening_views_and_reach`); `tests/test_runtime.py::SessionEngineTests` |
| Qualification binding | `tests/test_qualification.py::test_engine_identity_requires_the_engine_checks`, `test_engine_launch_requires_a_qualified_engine` |

## Reference shell examples

Run these examples from an assembled reference product tree (for example
`python3 -I tools/assemble.py build hull-core --output <dir>` and
`cd <dir>/hull-core`). The offline interfaces require the prepared protected
guard and a matching local qualification report. Use the protected installed
command path in place of `./hull-core.sh` when the tree is session-writable:

```bash
# Qualify a prepared restricted installation without credentials.
./hull-core.sh --hull-qualify

# Default offline shell from a protected installation; the image must exist.
./hull-core.sh
./hull-core.sh -c 'git status'

# Explicit broad-network compatibility.
HULL_CORE_NETWORK=unrestricted ./hull-core.sh

# Operator-controlled preparation; runtime mode does not filter build traffic.
HULL_CORE_NETWORK=unrestricted HULL_CORE_MAINTENANCE=1 \
./hull-core.sh --hull-build
```

Provider examples, profiles and endpoint inventories belong to each agent
product's definition under `products/<name>/`.

Changing profiles or adding endpoints requires an operator policy revision and
revalidation. An agent-writable launcher cannot protect its own future launches;
install launcher/helpers/policies outside every writable workspace/state tree.

## Limits

Destination filtering permits data to be sent to allowed services. The
proxy binds an approved CONNECT hostname/address to exactly matching normalized
SNI in the initial TLS 1.2/1.3 ClientHello before forwarding client bytes, and
binds the retried ClientHello after a TLS 1.3 HelloRetryRequest the same way.
ECH/GREASE, missing/malformed/mismatched names and inspection limits/timeouts
fail closed. TLS 1.2 renegotiation is an accepted limitation: its ClientHello
is encrypted under the established session and the proxy never decrypts TLS.
This is not exclusive provider application access: encrypted HTTP Host/authority,
content, domain fronting with matching SNI, and shared services remain opaque. Network activity performed remotely by provider-hosted tools is outside
the local boundary. Rootless/backend support must be based on controlled positive
and negative tests, not an `--internal` flag or a failed Internet request alone.

### Credential-injecting interception (not implemented)

A stronger design would let the proxy hold the provider credentials and inject
them into requests, so the agent never sees them and requests carrying other
credentials could be refused. It requires terminating provider TLS in the proxy
with a local CA trusted by the agent, re-signing upstream certificates, moving
credential custody and refresh into the proxy, and parsing HTTP in a much larger
trusted proxy. It conflicts with this contract's no-decryption guarantee and the
client's end-to-end certificate validation. It is a separately evaluated option
only: it is not implemented and requires an explicit operator decision and its
own change. Provider tunnels continue to forward TLS end to end.


## N01–N14 implementation and acceptance map

| Source task | Implementation (recorded in the archived product records) | Acceptance / remaining scope |
| --- | --- | --- |
| N01 | Operator modes, protected profiles and separate maintenance authority | Product and policy tests in every product tree |
| N02 | Private network/PID/IPC plus ABI-3 Landlock and additive seccomp | Real guard IP/IPC/alternate-family tests and product gate |
| N03 | Outside session-owned versioned multiplex proxy, exact CONNECT authority policy | Codec/parser/address/TLS/streaming/WebSocket tests |
| N04 | Protected installation, static guard digest, policy snapshot/session manifest | Path/alias/ancestor/ELF/digest/mount/readiness rejection tests |
| N05 | Non-forwarding agent resolver, trusted per-OPEN resolution, numeric connect | DNS/rebinding/mixed/special IPv4/IPv6 and UDP/QUIC bypass tests |
| N06 | Consistent proxy/bypass variables, confined loopback relay, TLS unchanged | Synthetic real CLI/SSE tool and transport checks; real account request/refresh passed; long-lived/WebSocket transport covered by controlled fixtures |
| N07 | Leftover exact delegation opt-in refused before any engine query; session engine containment | Real mode/state/shell/YOLO grid; engine containment checks (qualification and runtime) |
| N08 | Unique ownership, recovery, one bounded shutdown budget | Concurrent/failed/interrupted setup, proxy death, stalled cleanup and statuses |
| N09 | Explicit host maintenance gate, immutable/prepared artifacts | Build/context/preflight tests; unrelated destinations remain denied |
| N10 | Protected bounded normalized destination/reason diagnostics | Secret/control-character/framing fuzz and real denial-log checks |
| N11 | Credential-free guard/proxy/product and legacy positive controls | Mandatory account task 6.5 completed with scoped manual evidence; real-key check 6.4 is optional/unavailable |
| N12 | README/help/AGENTS, OpenSpec deltas, the network contract and versioned evidence | Strict validation; main-spec sync/archive is a separate workflow |
| N13 | Dated installed-version API/account endpoint inventories | Account login/reuse/refresh passed; real-key API optional/unavailable |
| N14 | Version-supported optional-traffic controls and existing single-file CA trust | Native/YOLO/shell, actual synthetic Bash tool and CA checks; real login/reuse/refresh passed |

## N15–N17 destination-binding acceptance map

| Item | Implementation | Required acceptance |
| --- | --- | --- |
| N15 | Provider help/setup/security guidance distinguishes CONNECT/address, initial TLS SNI and encrypted application routing | Review visible guarantees and ECH/GREASE compatibility guidance |
| N16 | Trusted proxy ClientHello parser/gate, bounded buffers/deadline, redacted denials and mandatory `tls-clienthello-sni-v2` identity (retried ClientHello binding added by N22) | Unit/proxy tests plus controlled production acceptance; old readiness fails before agent sentinel |
| N17 | Controlled two-name shared-address TLS fixture with verified certificates and upstream byte counters | Matching success, alternate-name positive control, mismatched zero-byte rejection, fragmentation/limits/concurrency/failure checks and API/account inventory coverage |

Current measured status belongs to `docs/validation/README.md`. Parser and upstream-stub
checks do not establish production guard acceptance. Historical real login and
refresh results do not certify the revised proxy; real authenticated rechecks
need separate authorization. N01 applies in every product tree.
