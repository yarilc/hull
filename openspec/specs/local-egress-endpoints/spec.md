# local-egress-endpoints Specification

## Purpose

Let restricted egress sessions reach exact HTTP or HTTPS services that the
operator approved on the host or the LAN. The rest of the LAN, the host,
proxy loopback, cloud metadata and the public Internet stay closed to
these exceptions, and the traffic log records every use.

## Requirements

### Requirement: Global host-managed local endpoint store
Local endpoints SHALL live in one private host store shared by every project and wrapper: `<host_root>/shared/local/` when a Podman Machine host data root is active, otherwise `${XDG_DATA_HOME:-$HOME/.local/share}/hull-local/`. The store SHALL lie outside every session-writable mount, and setup and every launcher SHALL refuse a writable state mount that overlaps it. Files SHALL be `0600` in `0700` directories, written atomically, with symlink, link-count and ownership checks.

#### Scenario: Store path per host
- **WHEN** `--hull-local add` runs on native Linux, and then through the macOS or Windows entry
- **THEN** the endpoint is stored under `~/.local/share/hull-local/` on Linux and under `~/.config/hull/shared/local/` on the Podman Machine hosts

#### Scenario: State mount overlapping the store
- **WHEN** setup, a managed launch, or a macOS or Windows launch selects a writable state directory that equals, contains or lies inside the local endpoint store
- **THEN** it is refused before any container is created, and the store is unchanged

#### Scenario: Unsafe store file
- **WHEN** the store file is a symbolic link, has several links, belongs to another user or grants group or other access
- **THEN** every `--hull-local` operation and every launch refuses it with a path-specific error and changes no permission

### Requirement: Local endpoint command
The host SHALL provide `--hull-local` as the first argument with `add <http|https>://<host>:<port>`, `list`, `remove <id>` and `help`. `add` SHALL print the normalized endpoint, its ID and the disclosure before storing it, and SHALL refuse a duplicate. `list` SHALL print every endpoint with its ID, scheme and disclosure. `remove` SHALL accept only an ID. Usage errors SHALL mention `help`. The command SHALL start no session.

#### Scenario: Add and list an endpoint
- **WHEN** the operator runs `--hull-local add http://192.168.1.50:11434` and then `--hull-local list`
- **THEN** both outputs show the normalized origin `http://192.168.1.50:11434`, its 8-character ID and the plain-HTTP disclosure

#### Scenario: Remove an endpoint
- **WHEN** the operator runs `--hull-local remove <id>` with the ID of a stored endpoint
- **THEN** the endpoint is removed and the next launch no longer admits it

#### Scenario: Unknown subcommand
- **WHEN** the operator runs `--hull-local enable`
- **THEN** the command fails with a usage message that mentions `help`

### Requirement: Local endpoint validation
An endpoint SHALL be an `http` or `https` origin with an explicit port from 1 to 65535 and a host that is an ASCII DNS name of at least two labels whose last label is not numeric, or an exact IPv4 or bracketed IPv6 literal without a zone. Userinfo, a wildcard, a CIDR, a path other than an empty one or `/`, a query and a fragment SHALL be refused, with an error that names the rule. Hosts SHALL be normalized to lower case without a trailing dot. The store SHALL hold at most 64 endpoints.

#### Scenario: Accepted forms
- **WHEN** the operator adds `https://Host.Containers.Internal.:8443/`, `http://10.0.2.2:8000` or `https://[fd12:3456::7]:8443`
- **THEN** each is stored in its normalized form `https://host.containers.internal:8443`, `http://10.0.2.2:8000` or `https://[fd12:3456::7]:8443`

#### Scenario: Refused forms
- **WHEN** the operator adds an endpoint without a port, with userinfo, a wildcard, a CIDR, a path, a query, a fragment, the `ftp` scheme, a single-label host such as `nas`, the host `localhost` or a name under `.localhost`, or a numeric form such as `127.1`
- **THEN** the command refuses it with the violated rule and stores nothing

#### Scenario: Same origin with the other scheme
- **WHEN** `http://llm.lan:8000` is stored and the operator adds `https://llm.lan:8000`
- **THEN** the command refuses it, because one host and port carries one scheme

#### Scenario: Store limit
- **WHEN** the store holds 64 endpoints and the operator adds another
- **THEN** the command refuses it and asks to remove one first

### Requirement: Local address class
A local endpoint SHALL reach only addresses in `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10`, `169.254.0.0/16` and `fc00::/7`. The cloud metadata addresses `169.254.169.254`, `169.254.170.2`, `169.254.170.23`, `100.100.100.200`, `fd00:ec2::254` and `fd00:ec2::23` SHALL be excluded. Loopback, unspecified, multicast, reserved, IPv4-mapped, IPv6 link-local and public addresses fall outside the class and SHALL be refused.

#### Scenario: Host gateway names
- **WHEN** a declared `host.containers.internal` endpoint resolves in the proxy to `169.254.1.2` (pasta), `10.0.2.2` (slirp4netns) or `192.168.127.254` (gvproxy)
- **THEN** the proxy connects to that address

#### Scenario: Forbidden literal at add time
- **WHEN** the operator adds `http://127.0.0.1:11434`, `http://[::1]:11434`, `http://0.0.0.0:80`, `http://169.254.169.254:80`, `http://224.0.0.1:80`, `http://[::ffff:10.0.0.1]:80` or `http://8.8.8.8:80`
- **THEN** the command refuses it and names the forbidden address kind

#### Scenario: Public or forbidden resolution at connection time
- **WHEN** a declared `http://llm.lan:8000` endpoint resolves to a public address, to `127.0.0.1`, to `169.254.169.254`, or to a mixed answer with one such address
- **THEN** the proxy refuses the request without connecting to any address and records `local-address`

### Requirement: Local endpoint activation by network mode
Declared endpoints SHALL be active in every egress-enabled mode that the trusted proxy serves: `mirror`, `audited` and `provider`. In `offline` mode, a launch with stored endpoints SHALL print one notice naming their count and the modes that enable them. An `unrestricted` launch SHALL read no local endpoint. Changes to the store SHALL reach only later launches.

#### Scenario: Mirror and provider sessions
- **WHEN** a `mirror` or a `provider` session starts with one declared `http://` endpoint
- **THEN** a client inside the session reaches that endpoint through the session proxy

#### Scenario: Audited session
- **WHEN** an `audited` session starts with one declared `http://` endpoint and one declared `https://` endpoint
- **THEN** a client inside the session reaches both endpoints through the session proxy, under the local endpoint rules

#### Scenario: Offline session
- **WHEN** an `offline` session starts while 2 endpoints are stored
- **THEN** the launcher prints that 2 local endpoints are inactive in offline mode and that `mirror`, `audited` or `provider` mode enables them

#### Scenario: Endpoint added during a session
- **WHEN** the operator adds an endpoint while a session runs
- **THEN** the running session does not admit it, and the next launch does

### Requirement: Local endpoint launch snapshot
Each egress launch SHALL take a validated snapshot of the store into its private session directory. The protected preflight SHALL validate it again, copy it read-only into the proxy configuration and bind its SHA-256 into the session manifest and the policy identity as `local=<sha256>`. The proxy SHALL verify the digest before readiness. A store that cannot be read safely SHALL stop the launch before the agent starts.

#### Scenario: Snapshot bound into readiness
- **WHEN** an egress session starts
- **THEN** the proxy readiness line carries `local=` with the SHA-256 of the session's canonical local snapshot

#### Scenario: Altered snapshot
- **WHEN** the proxy's local snapshot differs from the digest in the protected manifest
- **THEN** the proxy fails before readiness and the agent never starts

#### Scenario: Unreadable store at launch
- **WHEN** the store holds an invalid or unsafe file at an egress launch
- **THEN** the launch stops before the agent starts and names the file

### Requirement: Local endpoint risk disclosure
`add`, `list` and the session banner SHALL state that a local endpoint is a two-way channel to everything that the service on that host and port serves, from every project and wrapper on the machine. For `http://`, they SHALL state that the traffic is unencrypted and not inspected beyond its request head. For `https://`, they SHALL state that a private or self-signed certificate must be trusted through `TRUST_HOST_CA`, without skipping certificate checks.

#### Scenario: Banner of a session with endpoints
- **WHEN** a mirror session starts with one `http://` and one `https://` endpoint
- **THEN** the banner lists both endpoints with their disclosures

#### Scenario: Session without endpoints
- **WHEN** an egress session starts with an empty store
- **THEN** the banner states that no local endpoints are declared and names `--hull-local add`

### Requirement: Plain HTTP only to declared endpoints
The session proxy SHALL forward a plain-HTTP request only when the normalized host and port of its absolute-form target equal those of an active `http://` endpoint. Any other plain-HTTP request, for a public or an undeclared destination, a declared `https://`-only endpoint, origin-form or another method, SHALL be refused before any upstream connection. The refusal SHALL be recorded as a denial with a fixed reason code.

#### Scenario: Plain HTTP to the Internet
- **WHEN** a client in a mirror session sends `GET http://example.com/ HTTP/1.1` to the session proxy
- **THEN** the proxy opens no upstream connection, the client receives `403`, and the log holds a denied `http` record for `example.com` port 80

#### Scenario: Plain HTTP to a declared endpoint
- **WHEN** a client sends `POST http://192.168.1.50:11434/api/generate HTTP/1.1` with a body, and `http://192.168.1.50:11434` is declared
- **THEN** the proxy forwards the request and returns the endpoint's response

### Requirement: Trusted plain-HTTP request validation
The trusted proxy, never the confined relay, SHALL parse the request head within 8 KiB and 100 header fields. It SHALL accept only `GET`, `POST`, `PUT`, `DELETE`, `PATCH`, `HEAD` and `OPTIONS` with `HTTP/1.1`. It SHALL refuse control characters, obsolete line folding, invalid field names, `Upgrade`, and a missing, duplicate or mismatched `Host`. It SHALL rewrite the target to origin form, set `Host` to the endpoint authority and remove hop-by-hop and `Proxy-*` fields.

#### Scenario: Smuggling-shaped head
- **WHEN** a request to a declared endpoint has two `Host` fields, a `Host` that differs from its target, a field line starting with a space or a `CONNECT`-style authority target
- **THEN** the proxy refuses it with `400`, forwards no byte and records `invalid-request`

#### Scenario: Proxy credentials removed
- **WHEN** a request to a declared endpoint carries `Proxy-Authorization`, `Proxy-Connection` and a field named in `Connection`
- **THEN** the upstream request contains none of them and the log contains none of their values

### Requirement: Plain-HTTP framing and single exchange
A request SHALL use at most one framing: one `Content-Length`, or `Transfer-Encoding: chunked` alone. Conflicting, repeated or unknown framing SHALL be refused. The proxy SHALL send `Connection: close` upstream and to the client, forward exactly one request body, and end the stream after one response. `Expect: 100-continue` SHALL be answered by the proxy. Other `Expect` values and a `101` response SHALL be refused.

#### Scenario: Conflicting framing
- **WHEN** a request carries both `Content-Length` and `Transfer-Encoding`, two different `Content-Length` values, or `Transfer-Encoding: gzip, chunked`
- **THEN** the proxy refuses it with `400` before any upstream connection

#### Scenario: Bytes after the request
- **WHEN** a client sends a second request on the same connection after the first request's body
- **THEN** the second request never reaches the upstream and the connection closes after the first response

#### Scenario: Large upload with Expect
- **WHEN** a client sends `Expect: 100-continue` with a 50 MiB body
- **THEN** the client receives `100 Continue` from the proxy, and the upstream receives the whole body without the `Expect` field

### Requirement: Streamed plain-HTTP bodies within bounds
The proxy SHALL stream request bodies and chunked, SSE or close-delimited responses without buffering whole messages, within the multiplex stream window, the proxy memory budget and the idle and lifetime timeouts of tunnels. The response head SHALL be parsed within 32 KiB. `Connection: close` SHALL replace its connection fields, and the body SHALL pass unchanged.

#### Scenario: Server-sent events
- **WHEN** a declared endpoint answers with `Content-Type: text/event-stream` and sends events for 10 minutes
- **THEN** the client receives each event as the endpoint sends it, and the proxy memory stays within its budget

#### Scenario: Oversized response head
- **WHEN** a declared endpoint sends a response head larger than 32 KiB
- **THEN** the client receives `502` and the log records `upstream-invalid`

### Requirement: HTTPS local endpoint tunnels
A `CONNECT` whose authority equals an active `https://` endpoint SHALL be admitted after the local address class check, keeping TLS end to end without decryption or certificate changes. A DNS-named endpoint SHALL satisfy the mandatory initial and retried ClientHello server-name binding. A `CONNECT` to an `http://`-only endpoint SHALL be refused. Clients SHALL trust private CAs only through `TRUST_HOST_CA`.

#### Scenario: Self-signed local service
- **WHEN** a session with `TRUST_HOST_CA` that trusts the service's CA opens `https://llm.lan:8443/v1/models`, and `https://llm.lan:8443` is declared
- **THEN** the TLS handshake verifies the certificate end to end and the response reaches the client

#### Scenario: CONNECT to a plain-HTTP endpoint
- **WHEN** a client sends `CONNECT 192.168.1.50:11434` and only `http://192.168.1.50:11434` is declared
- **THEN** the proxy refuses the tunnel and records `local-scheme`

### Requirement: TLS binding for IP-literal local endpoints
For an `https://` endpoint with an IP literal, the proxy SHALL connect to that exact address without DNS. It SHALL forward client bytes only after a valid initial TLS 1.2 or 1.3 ClientHello with no `server_name` extension. After a HelloRetryRequest the retried ClientHello SHALL meet the same rule. Non-TLS or malformed input, unsupported versions, ECH including GREASE, and any server name SHALL be refused with zero bytes forwarded.

#### Scenario: Client without SNI
- **WHEN** a client opens `https://192.168.1.60:8443/` through the proxy and sends a ClientHello without SNI, as RFC 6066 requires for IP literals
- **THEN** the tunnel carries the handshake to `192.168.1.60:8443`

#### Scenario: Unexpected server name or plaintext
- **WHEN** a client of that tunnel sends a ClientHello with any `server_name`, an ECH extension or plaintext HTTP
- **THEN** the proxy closes the tunnel without forwarding a byte and records a `tls-` reason

### Requirement: Local endpoint stream kind and readiness
Plain-HTTP requests SHALL travel the multiplexed channel as their own stream kind, counted in the existing stream limits, with the request head as its bounded open payload. The multiplex protocol revision SHALL change with this stream kind. A proxy or relay of another revision SHALL fail the channel handshake or readiness before the agent starts.

#### Scenario: Stale proxy image
- **WHEN** an updated installation starts a session with a proxy image built before local endpoints
- **THEN** session preparation fails on the readiness identity before agent execution and names setup

#### Scenario: Stream kind before open
- **WHEN** the relay sends data for a plain-HTTP stream that the proxy has not admitted
- **THEN** the proxy treats it as a protocol error and closes the channel

### Requirement: Precedence of existing destinations
A provider profile destination or a tunnel grant SHALL keep its own rules when its host and port equal those of a local endpoint. A local endpoint SHALL never widen the address rules of a provider destination or a tunnel grant.

#### Scenario: Tunnel grant on the same host and port
- **WHEN** a project holds a tunnel grant for `llm.example.org` and `https://llm.example.org:443` is also declared as a local endpoint
- **THEN** CONNECT to `llm.example.org:443` follows the tunnel grant, and a private address answer is refused

### Requirement: Local endpoint traffic records
Every admitted or refused local-endpoint request or tunnel SHALL be recorded. Plain-HTTP requests SHALL use the `http` kind, with the endpoint ID, method, host, port, outcome, status, bytes in each direction, duration and reason, and an empty path. A tunnel admitted by an endpoint SHALL carry its ID in its `connect` records. Records SHALL never hold paths, queries, headers, credentials, bodies or raw rejected input of these requests.

#### Scenario: Inference request record
- **WHEN** a session sends `POST http://192.168.1.50:11434/api/generate?key=secret` to a declared endpoint
- **THEN** the log holds one `http` record with the endpoint ID, `POST`, host `192.168.1.50`, port `11434`, the status and byte counts, and an empty path without `secret`

#### Scenario: Denied plain request
- **WHEN** a plain-HTTP request to an undeclared host is refused
- **THEN** its denial record holds only the kind, host, port, session and reason

#### Scenario: Admitted HTTPS endpoint closes with a transport error
- **WHEN** a tunnel to a declared HTTPS endpoint passes TLS inspection and later encounters a transport failure
- **THEN** the tunnel close record retains the endpoint ID, host, port, byte counts and sanitized reason, with an empty path
- **AND** a genuine pre-admission refusal or TLS rejection remains a denial with its reason
### Requirement: Denied summary for local endpoints
`--hull-netlog --denied` SHALL state, for a denied `http` group and for a policy-denied `connect` group on a port other than 443, that only a declared local endpoint can admit it, and SHALL name `--hull-local add` without printing a complete command. A `local-address` group SHALL state that local endpoints admit only local addresses, and a `local-scheme` group that the endpoint is declared with the other scheme.

#### Scenario: Plain-HTTP denials
- **WHEN** the selected log holds denied `http` records for `example.com:80`
- **THEN** the group states that plain HTTP reaches only declared local endpoints, names `--hull-local add`, and prints no grant command

### Requirement: Local endpoint command on every entry
`--hull-local` SHALL be the first argument on the Linux, managed, macOS and Windows entries, and SHALL reach the host store unchanged. The managed launcher SHALL pass it through without prepending saved session options. `--hull-local help` and `--hull-local --help` SHALL print the rendered help from the checkout or installed copy, without Python, Podman, a machine or WSL.

#### Scenario: Forwarding from macOS and Windows
- **WHEN** the operator runs `--hull-local add http://192.168.1.50:11434` through the macOS entry or the Windows entry
- **THEN** the arguments reach the guest's `--hull-local` unchanged

#### Scenario: Not the first argument
- **WHEN** the operator runs `-c true --hull-local list`
- **THEN** the launcher refuses it, stating that `--hull-local` must be the first argument

### Requirement: Qualification of the plain-HTTP forward path
The fixed qualification gate SHALL send a plain-HTTP absolute-form request for its isolated fixture destination through the production guard, relay and proxy in provider and mirror phases. It SHALL require a denial with zero bytes reaching the peer. The qualification revision SHALL change, so reports from before local endpoints are stale.

#### Scenario: Gate after the update
- **WHEN** an installation qualified before local endpoints launches a restricted session after the update
- **THEN** its report is stale and the gate runs again, including the plain-HTTP denial check
