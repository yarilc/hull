<!-- Generated from docs/templates/mirrors.md.tmpl via tools/render_docs.py. Edit the template or agent/readme-notes.md, then rerun tools/render_docs.py. -->
# Dependency Mirrors & Host CA Trust

## Dependency Mirror (`mirror`, `audited` & `provider` Modes)

In `mirror`, `audited` and `provider` modes (alongside provider access in `provider` mode on agent wrappers), `hull-core` exposes a read-only dependency mirror at `http://127.0.0.1:18081/mirror/`. The trusted egress service performs verified HTTPS reads (`GET`/`HEAD` only, stripping client credentials) to operator-approved upstream origins while keeping client checksum and signature checks intact. `offline` mode starts without this endpoint.

Every mirror-enabled session also runs the CONNECT frontend of the trusted egress proxy at `http://127.0.0.1:18080` and sets the uppercase and lowercase `HTTP_PROXY`/`HTTPS_PROXY` variables to it, with the loopback bypass `NO_PROXY=localhost,127.0.0.1,::1` that keeps the mirror routes and `hull-fetch` local. In `mirror` mode the frontend admits only the project's [tunnel grants](#tunnel-grants); in `audited` mode it also admits any valid DNS name on port 443 whose every resolved address is public, with the same TLS server-name binding and denial of IP literals and other ports. Every other CONNECT is denied with `policy-denied` and recorded in the [session traffic log](#session-traffic-log). A client that honors the proxy variables therefore gets a CONNECT denial instead of a name resolution failure.

### Managing mirror profiles

Profiles are stored privately in `${XDG_DATA_HOME:-~/.local/share}/hull-mirrors` on native Linux, or on the host in `${HOME}/.config/hull/shared/mirrors/` (`~/.config/hull/shared/mirrors/` on macOS, `%USERPROFILE%\.config\hull\shared\mirrors\` on Windows) when running through the macOS or Windows Podman Machine entry so installed profiles survive machine recreation across all wrappers. Manage them on the host with `--hull-mirror`:

```bash
hull-core --hull-mirror add ~/mirrors/npm.json   # validate and install a profile file
hull-core --hull-mirror list                     # list installed profiles
hull-core --hull-mirror verify [npm]             # probe upstreams live (Python 3.9+)
hull-core --hull-mirror remove npm               # remove a profile
```

- **File paths only:** `add` takes a profile JSON file path outside writable workspaces, worktree parents, and state directories (Windows drive paths `C:\...` are translated on Windows). Reviewed companion profiles for `npm`, `pypi`, `maven-central`, `crates-io`, `go`, `rocky9`, and `al2023` live in the standalone toolchain repositories (see [docs/toolchains.md](toolchains.md#standalone-toolchain-repositories)).
- **Live checks:** `verify` probes each configured upstream index (and Go `sumdb` `latest` tree head when declared) using the mirror's outbound address and TLS policy, reporting failures clearly on Python 3.9+.
- **Upgrading Hull:** shared mirror storage (`hull-mirrors`) is not guaranteed backward-compatible across Hull upgrades. Before upgrading Hull, list and remove installed mirror profiles (`hull-core --hull-mirror list`, then `hull-core --hull-mirror remove <name>`). After upgrading, reload each profile with `hull-core --hull-mirror add <profile.json>`.

### Selecting profiles per session

At launch, the launcher snapshots the active profiles (changes during a running session do not affect it):
1. Installed profiles with `"default": true`.
2. Installed profiles requested by a workspace `.hull-mirrors.json` file (`{"profiles": ["npm", "pypi"]}`); uninstalled names warn and are skipped, while malformed files fail startup.
3. Installed profiles named in `registries` of eligible default toolchains (uninstalled ones are silently skipped).

### Supported ecosystems & client settings

| Ecosystem | Automatic session configuration | Notes |
| --- | --- | --- |
| RPM / DNF | Local `baseurl` routes (Rocky Linux 9, split-CDN AL2023) | Retains `gpgcheck=1` and metadata signature verification; reach from nested containers via `--network=host` |
| Maven | `MAVEN_ARGS` / `/opt/hull-egress/client/maven-settings.xml` | Mirrors plugins, artifacts, and checksums |
| PyPI | `PIP_INDEX_URL` | Supports split `artifact_bases` and preserves hashes |
| npm | `npm_config_registry` | Preserves integrity; disables automatic audit `POST` requests |
| Cargo | `cargo --config /opt/hull-egress/client/cargo.toml` | Sparse index with local crate downloads |
| Go | `GOPROXY` (and `GOSUMDB`) | Enforces segment-bounded `module_prefixes` and optional separate `sumdb` origin (`https://sum.golang.org/`) |

**Index limits:** rewriting accepts npm metadata up to 64 MiB and PyPI, Cargo and verified indexes up to 8 MiB. Upstreams may answer rewritten metadata with `gzip`, which the mirror decodes incrementally; other encodings are refused. Larger, malformed, unsupported or busy indexes return HTTP `502` and the traffic log records `mirror-index-too-large`, `invalid-mirror-index`, `unsupported-mirror-index-encoding` or `mirror-index-busy`.

For the full profile JSON schema (including LAN `addresses` scopes, split `artifact_bases`, and Go `sumdb`), see [docs/setup.md](setup.md#dependency-mirror-profiles) and [docs/network-contract.md](network-contract.md).

### Trusted cross-session mirror cache

In `mirror`, `audited` and `provider` modes, the trusted egress proxy caches complete, verified HTTP `200` immutable dependency artifacts across sessions, projects, and wrappers in `${XDG_CACHE_HOME:-~/.cache}/hull/mirror/` on native Linux guest storage (host shares such as `virtiofs`, `drvfs`, and `9p` are refused, and recreating a Podman Machine clears the cache cleanly):

- **Proxy-only isolation:** `${XDG_CACHE_HOME:-~/.cache}/hull/mirror/` is private (`0700`) and bind-mounted exclusively into the egress proxy container at `/cache` (`nosuid,nodev,noexec`); neither the agent container nor any session container engine can access it.
- **Bounds & concurrency:** single-file atomic entries with O(1) per-proxy memory, bounded by default to `2 GiB` total capacity, `128 MiB` per object, `4096` entries, and `7 days` maximum TTL, with non-blocking cross-process LRU eviction and dead-partial reclamation.
- **Keying & cacheability:** entries are keyed by schema version, profile name, canonical policy revision hash, active CA bundle SHA-256, upstream URL, and `Accept` header, so entries fetched under one policy or CA bundle are never served under another. Upstream `Cache-Control` `max-age`/`s-maxage` values clamp the TTL (while `no-store`, `private`, `no-cache`, `must-revalidate`, zero, or malformed values skip caching); `Vary` is permitted only for `Accept-Encoding` and `Accept`. Mutable repository indexes (`repodata/*`, `maven-metadata.xml`, PyPI simple, npm packuments, Cargo `config.json`, Go `@v/list`/`@latest`/`sumdb/*`), Maven `-SNAPSHOT` paths, `Range`/conditional requests, and `/acl/...` web routes are never cached; immutable Go `@v/<version>.{info,mod,zip}` files and release RPM, Maven, PyPI, npm, and Cargo artifacts are eligible.
- **Read-only state & qualification:** under `HULL_CORE_READONLY_STATE=1`, the launcher never creates `~/.cache/hull/mirror/`; an existing valid cache is mounted read-only (`/cache:ro`) to serve warm hits without mutating disk, and an absent cache falls back to disposable per-session `/logs/cache`. Restricted qualification probes always use disposable `/logs/cache` and never read or write `~/.cache/hull/mirror/`.
- **Inspection & manual pruning:** run `hull-core --hull-cache list` to see live, expired, and partial mirror cache usage alongside project caches, scratch, and retained traffic logs; run `hull-core --hull-cache prune --mirror` (optionally with `--older-than <days>` or `--dry-run`) to reclaim cached objects under `.gc.lock` without disrupting active proxy writes.

## Project Egress ACLs (`mirror`, `audited` & `provider` Modes)

Project ACLs come in two kinds:

- **Read ACLs** grant a session read-only access to exact web locations, such as the raw files of one GitHub repository, without opening the network. Each names an exact HTTPS host, an optional port and a path prefix; sessions read through it with bodyless `GET`/`HEAD` requests only.
- **Tunnel grants** open CONNECT tunnels to one exact host on port 443 through the trusted proxy, for ordinary clients such as `git clone https://...` or an API client. Every method, path and body passes end to end inside TLS: a tunnel grant is full access to that host. See [Tunnel grants](#tunnel-grants).

## Local Endpoints (Mirror, Audited & Provider Modes)

Local endpoints let restricted `mirror`, `audited` and `provider` sessions reach exact HTTP or HTTPS services on the host or the LAN, such as a local inference server, gateway or registry, often over plain HTTP and a non-standard port. They are managed globally on the host, apply to every project and wrapper on the machine, and are disclosed on every use:

```bash
hull-core --hull-local add http://192.168.1.50:11434     # one exact http or https origin with explicit port
hull-core --hull-local add https://llm.lan:8443         # HTTPS tunnel with TLS kept end to end
hull-core --hull-local list                             # stored endpoints with their 8-character IDs and schemes
hull-core --hull-local remove <id>                      # remove one endpoint
```

- **Store:** private `endpoints.json` files (mode `0600` in `0700` directories) in `${XDG_DATA_HOME:-~/.local/share}/hull-local/` on native Linux, or in `${HOME}/.config/hull/shared/local/` (`%USERPROFILE%\.config\hull\shared\local\` on Windows) through the Podman Machine entries. The store is never mounted writable into a session, is shared by every wrapper and project, and holds at most 64 endpoints. Setup and every launcher refuse a writable state mount overlapping it.
- **Validation:** an endpoint is an `http` or `https` origin with an explicit port from 1 to 65535 and a host that is an ASCII DNS name of at least two labels whose last label is not numeric (so `host.containers.internal` works, while `localhost`, `.localhost`, `127.1` and `0x7f.1` are refused), a canonical IPv4 literal, or a bracketed IPv6 literal without a zone. Userinfo, wildcards, CIDR prefixes, paths other than `/`, queries and fragments are refused. One host and port carries one scheme.
- **Modes:** endpoints are active in `mirror`, `audited` and `provider` sessions only. Each launch takes a read-only snapshot bound into the protected manifest and the `local=` readiness identity, so changes reach only later launches. An `offline` launch prints how many endpoints are inactive and how to enable them; an `unrestricted` launch reads no local endpoint.
- **Local address class:** endpoints reach only `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10`, `169.254.0.0/16` and `fc00::/7`, and the cloud metadata addresses `169.254.169.254`, `169.254.170.2`, `169.254.170.23`, `100.100.100.200`, `fd00:ec2::254` and `fd00:ec2::23` are always excluded. Loopback, unspecified, multicast, reserved, IPv4-mapped, IPv6 link-local and public addresses are refused. The class is checked when a literal is added and again after the proxy's trusted DNS resolution; an answer containing any forbidden or mixed address is refused as `local-address`.
- **Host gateways:** `host.containers.internal` resolves inside the proxy to the host gateway: `169.254.1.2` with pasta, `10.0.2.2` with slirp4netns and `192.168.127.254` with gvproxy. Bind a service to an address the network backend reaches; a service bound only to the host's `127.0.0.1` is not reachable. IP literals give the strongest pinning.
- **Plain HTTP:** only a declared `http://` endpoint receives plain HTTP. Requests arrive as absolute-form `GET`, `POST`, `PUT`, `DELETE`, `PATCH`, `HEAD` or `OPTIONS` with `HTTP/1.1`; the trusted proxy validates the head (8 KiB, 100 header fields, one matching `Host`, no obsolete folding, no `Upgrade`, no conflicting framing), rewrites it to origin form with `Connection: close`, streams request bodies and chunked or SSE responses, and never buffers whole messages. Every other plain-HTTP request is denied and recorded; public destinations are never admitted. Long generations should stream responses (SSE or chunked): an idle exchange is closed after 300 seconds and the session lifetime bounds a stream to 12 hours.
- **HTTPS:** a declared `https://` endpoint is reached through `CONNECT` with TLS kept end to end, without decryption or certificate changes. A DNS-named endpoint keeps the mandatory initial and retried ClientHello SNI binding of the provider tunnel path; an IP-literal endpoint uses the exact address without DNS and requires a ClientHello without any `server_name` extension, still rejecting non-TLS, malformed, unsupported-version and ECH input with zero bytes forwarded.
- **Trust:** a private or self-signed certificate is trusted only through `HULL_CORE_TRUST_HOST_CA` (or the setup CA option); certificate verification is never skipped and there is no skip-verify flag.
- **Precedence:** a provider destination or tunnel grant on the same host and port keeps its own rules; a local endpoint never widens its address rules.
- **Disclosure:** a local endpoint is a two-way channel to everything the service on that host and port serves, from every project and wrapper on this machine. Plain `http://` traffic is unencrypted and is not inspected beyond its request head. `add`, `list` and the session banner repeat this disclosure.
- **Records:** every admitted or refused local endpoint exchange is recorded. Plain HTTP uses the `http` kind with the endpoint ID and an empty path; tunnels carry the endpoint ID in their `connect` records. Paths, queries, headers, credentials and bodies are never logged for local endpoints. `--hull-netlog --denied` explains that plain HTTP needs `--hull-local add`, without printing a complete command.

### Managing project ACLs

Run `--hull-acl` on the host, as the first argument, from the project directory:

```bash
hull-core --hull-acl add github.com/<owner>/<repo>           # GitHub preset: raw files and archives
hull-core --hull-acl add https://docs.example.org/v2/        # one HTTPS host and path prefix
hull-core --hull-acl add --tunnel github.com                 # tunnel grant: full access to one host on port 443
hull-core --hull-acl list                                    # ACLs of this project with their kinds, plus orphaned files
hull-core --hull-acl remove <id>                             # remove one ACL of either kind by the ID list prints
```

- **Storage:** private files per project in `${XDG_DATA_HOME:-~/.local/share}/hull-acl` on native Linux, or in `${HOME}/.config/hull/shared/acl/` through the macOS and Windows entries. Files are keyed by the SHA-256 of the canonical project path and are never read from the workspace, so a session cannot widen the ACLs of a later launch. A linked Git worktree uses the ACLs of its main repository. The store must belong to you, deny group/other access and contain no symbolic links; unsafe paths are reported and never repaired.
- **Rules:** `https://<host>[:<port>]/<prefix>` with an exact DNS host and a normalized prefix that ends at a path segment (`/v2` and `/v2/` both grant `/v2/...`, never `/v2-beta/`). Wildcards, IP literals, plain HTTP, credentials, query strings, fragments, `.`/`..` segments and unsafe percent-encoding are refused. A project can hold up to 64 read ACLs and up to 64 tunnel grants.
- **GitHub preset:** `github.com/<owner>/<repo>` grants exactly `https://raw.githubusercontent.com/<owner>/<repo>/`, `https://github.com/<owner>/<repo>/archive/` and `https://codeload.github.com/<owner>/<repo>/`. No other GitHub page, API, release asset or write operation is granted. `add` prints the routes before storing the rule.
- **Activation:** ACLs of both kinds are active in `mirror` and `audited` modes and, on agent wrappers, next to provider access in `provider` mode. Each launch snapshots them and lists them after the mirror profiles, tunnel grants marked as full access; a change applies to the next launch. An `offline` launch prints how many ACLs of both kinds are inactive and opens no channel.
- **Moved projects:** ACLs stay with the old path; `list` reports such files as orphaned and never moves them.
- **Upgrading Hull:** shared project ACL storage (`hull-acl`) is not guaranteed backward-compatible across Hull upgrades. Before upgrading Hull, list and remove each project's ACLs from its project directory (`hull-core --hull-acl list`, then `hull-core --hull-acl remove <id>`). After upgrading, reload them with `hull-core --hull-acl add <rule>`.

### Reading through an ACL in a session

```bash
hull-fetch https://raw.githubusercontent.com/<owner>/<repo>/main/README.md
hull-fetch https://github.com/<owner>/<repo>/archive/refs/heads/main.tar.gz --output main.tar.gz
```

`hull-fetch <https-url> [curl options]` rewrites an approved URL to the local route `http://127.0.0.1:18081/acl/<host>/<path>` and reads it with `curl`. The trusted egress service checks every request again, uses the same verified HTTPS, trusted DNS, address validation, header filtering and credential stripping as the dependency mirror, follows redirects only to another active ACL route without a query string, and caches nothing. A URL outside every read ACL fails with guidance to run `--hull-acl add` on the host; when its host has a tunnel grant, it fails instead with guidance to use the URL directly. Tools that open HTTPS themselves, such as plain `curl https://...` or an agent's web-fetch tool, get a CONNECT denial unless a tunnel grant names the host.

**Disclosure:** an approved host sees the paths a session reads and their timing, and can return any content. A request path can itself carry data to that host, so grant only hosts and prefixes you would let the session talk to.

### Tunnel grants

```bash
hull-core --hull-acl add --tunnel github.com
```

A tunnel grant names one exact DNS hostname, normalized to lower case without a trailing dot: no scheme, path, port, wildcard, IP literal or credentials. It opens port 443 only. In the session, clients that honor the proxy variables reach `https://<host>/` directly, with every method, path and body, for example `git clone https://github.com/<owner>/<repo>`.

The tunnel uses the provider CONNECT enforcement unchanged: exact destination match, TLS ClientHello server-name binding (including a retried ClientHello), rejection of ECH and non-TLS clients, trusted DNS and connection-time address validation. A granted host that resolves to a private, loopback, link-local or metadata address is refused; no LAN exception applies. A grant takes precedence over a local endpoint on the same host and port and over the `audited` public rule, and its records carry the grant ID. A direct socket to the host, without the proxy, still fails. Tunnel grants are stored in `tunnel/` of the ACL store, which Hull releases before tunnel grants ignore, so they have less access there and never more.

**Disclosure:** a tunnel grant gives the session a two-way channel to everything the host serves. Methods, paths and bodies inside the tunnel are not inspected, client credentials are not removed, and the host and the services it carries can receive session data, including an account named by a prompt injection on a multi-tenant host. `add`, `list` and the launch banner mark tunnel grants as full access, and the traffic log records every tunnel with its bytes.

### Finding the hosts a task needs

Exact hosts only: a service spread over several hosts, such as GitHub (`github.com`, `codeload.github.com` and others), needs one grant per host. Find them one launch at a time:

1. Run the task in a `mirror` or `audited` session; the CONNECT frontend denies and records each host the task tries outside its rules.
2. On the host, run `hull-core --hull-netlog --denied` from the project directory. It groups the denials and prints `--hull-acl add --tunnel <host>` for each CONNECT denied by policy on port 443.
3. Add the grants you accept with `--hull-acl add --tunnel <host>`.
4. Start the next session, which takes the new grants.

`--denied` shows only what reached the proxy: a tool that fails without a record does not use the proxy variables, and Git over SSH or a port other than 443 cannot be granted.

## Session Traffic Log

In `mirror`, `audited` and `provider` modes the trusted egress service records every mirror, ACL, provider or audited public request and tunnel, and every local endpoint exchange, of the session in a log the session cannot write. Each record holds the time, kind (`mirror`, `acl`, `http` or `connect`), profile, ACL or local endpoint ID, method, host, port, outcome, status, bytes in each direction, duration and a fixed reason code. A tunnel admitted by a tunnel grant or local endpoint carries that ID; an `audited` public tunnel carries an empty ID; local endpoint `http` records keep an empty path. Paths appear only for allowed mirror and ACL reads, after normalization; headers, credentials, cookies, query strings, bodies and rejected input never do. A session log stops at 5 MiB with a truncation marker. At shutdown the launcher keeps the log of each project privately in the egress runtime directory (`netlog/`), the 10 most recent sessions per project.

```bash
hull-core --hull-netlog                  # the running session of this project, else the latest retained log
hull-core --hull-netlog --follow         # stream new records until the session ends or Ctrl-C
hull-core --hull-netlog --session 2      # the second most recent retained log
hull-core --hull-netlog --json           # raw JSON records
hull-core --hull-netlog --denied         # denied destinations, grouped, with the tunnel grants that would admit them
hull-core --hull-netlog --summary        # all destinations, counts, bytes and times, one tunnel per pair
```

`--denied` summarizes the denied records of the selected log (with `--session <n>` and `--json` as above; `--follow` is refused), grouped by kind, host and port with count, first and last time and reason codes. A CONNECT denied by policy for a valid host on port 443 shows `--hull-acl add --tunnel <host>`, or `granted` when the project's current tunnel grants already hold it. Every other group states why a tunnel grant cannot admit it: a port other than 443 (naming `--hull-local add` for a local or LAN service), an invalid or IP-literal authority, a private address, a TLS rejection, an unavailable upstream, a plain-HTTP denial (naming `--hull-local add`), a local-address or local-scheme denial, or a mirror or read ACL route. The command changes no ACL.

`--summary` groups every complete record of the selected log by kind, host and port, with allowed, denied and failed counts, open tunnels, bytes in each direction, first and last time, reason codes and IDs. A tunnel's opening and closing `connect` records count as one admitted tunnel and its bytes come from the closing record; the summary is exclusive with `--follow` and `--denied`. `--json` prints one object per group without a totals line; truncation and unreadable-row notices stay on stderr. Neither summary changes a store.

`offline` and `unrestricted` sessions have no trusted proxy and produce no traffic log; `mirror`, `audited` and `provider` sessions do.

## Trusting a Host CA

Host CA trust is **disabled by default**. On corporate networks that inspect TLS with a custom CA, enable it in `--hull-setup` or for one launch:

```bash
HULL_CORE_TRUST_HOST_CA=1 hull-core
HULL_CORE_TRUST_HOST_CA=1 HULL_CORE_CA_BUNDLE=/path/to/ca.pem hull-core
```

- `HULL_CORE_TRUST_HOST_CA` accepts `1`, `true`, or `yes` to enable; `0`, `false`, `no`, or empty to disable (other values stop launch).
- When `HULL_CORE_CA_BUNDLE` is unset, the wrapper selects the first existing system bundle among `/etc/ssl/certs/ca-certificates.crt` (Debian/Ubuntu) and `/etc/pki/tls/certs/ca-bundle.crt` (Fedora/RHEL) and stops if missing.
- **How it is mounted:** a private `0400` copy of the bundle is staged inside the session directory, removed on shutdown, and mounted read-only at `/hull-home/ca/bundle.pem` with `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE`, and `NODE_EXTRA_CA_CERTS` pointing to it. The image's base certificates stay intact and the host bundle file is never modified or relabeled.
- **Image builds & toolchains:** with host CA trust enabled, `--hull-build`, setup guard-toolchain builds, and `--hull-toolchain add` verify HTTPS downloads against the bundle (builds receive it only as a non-persisted `build-ca` secret, never baked into images).
- **Windows & macOS:** opt into host CA import when `--hull-setup` (or Windows `--hull-install`) prepares the dedicated `hull` Podman Machine — setup configures `--import-native-ca` (Podman 6.0+) before starting the machine and selects the imported guest bundle automatically (see [docs/windows.md](windows.md#trusting-a-host-ca-on-windows) and [docs/macos.md](macos.md)).
