# audited-network-mode Specification

## Purpose

Give the operator a fully confined network mode that admits public HTTPS and
records every destination. Tasks that need the public web can then run without
falling back to `unrestricted`.

## Requirements

### Requirement: Audited mode selection
Every profile SHALL accept `<P>_NETWORK=audited`, with or without authentication methods, without a provider policy or policy profile. `audited` SHALL apply only when selected explicitly or supplied by validated managed preferences. It SHALL require a protected installation, a private egress runtime directory and an immutable egress image. When one is missing it SHALL stop with setup guidance before engine queries or state creation.

#### Scenario: Reference shell in audited mode
- **WHEN** `HULL_CORE_NETWORK=audited` is set for a qualified installation prepared for egress
- **THEN** the session reports `network mode=audited`, and the launch uses the restricted guard, the trusted egress proxy and no provider policy or authentication method

#### Scenario: Missing egress preparation
- **WHEN** `audited` is selected and the egress runtime directory or the immutable egress image is not configured
- **THEN** the launch stops with setup guidance before any engine query, state creation or image operation

#### Scenario: Provider inputs refused
- **WHEN** the shared session helper receives a provider policy or policy profile for an `audited` session
- **THEN** it fails before any proxy or container operation

### Requirement: Audited mode confinement
An `audited` session SHALL be confined like a `mirror` session: no network interface but loopback, the protected static guard on its unchanged egress path, the relay on `127.0.0.1:18080` and `127.0.0.1:18081`, the multiplexed transport and the trusted egress proxy with its hardening and budgets. Its proxy variables SHALL be those of the other egress modes. The guard SHALL NOT need a new build for this mode.

#### Scenario: Direct connection attempts
- **WHEN** an `audited` session opens a direct IPv4 or IPv6 socket, sends DNS or UDP, or opens an external Unix endpoint
- **THEN** each attempt fails as in a `mirror` session, whatever the client's proxy settings

#### Scenario: Session proxy variables
- **WHEN** an `audited` session starts
- **THEN** the HTTP and HTTPS proxy variables, in both cases, are `http://127.0.0.1:18080`, the loopback bypass is `localhost,127.0.0.1,::1`, and no other proxy variable is set

#### Scenario: Guard unchanged
- **WHEN** an installation prepared before `audited` existed is updated
- **THEN** its guard source, digest and version output stay those of the existing guard, and `audited` sessions run it on the same path as `mirror` sessions

### Requirement: Public HTTPS tunnels in audited mode
In `audited` mode the trusted proxy SHALL admit a `CONNECT` to a valid ASCII DNS hostname on port 443 that no tunnel grant or local endpoint covers. It SHALL resolve the name itself and connect only when every answer is a public address. Such tunnels SHALL meet the provider tunnel TLS rules: initial and retried ClientHello server-name binding, rejection of ECH and of non-TLS clients, and no client byte upstream before the checks pass. TLS SHALL stay end to end.

#### Scenario: Public host admitted
- **WHEN** a client in an `audited` session that honors the proxy variables requests `https://docs.example.org/` and the name resolves only to public addresses
- **THEN** the tunnel to `docs.example.org:443` opens and the client verifies the server certificate end to end

#### Scenario: Mismatched server name
- **WHEN** a client opens a `CONNECT` to `docs.example.org:443` and sends a ClientHello whose server name is another host
- **THEN** the tunnel is rejected with zero client bytes forwarded upstream

#### Scenario: Name with a special-address answer
- **WHEN** a name resolves to a private, loopback, link-local, metadata or other special address, alone or among public addresses
- **THEN** the proxy refuses the tunnel with `unsafe-address` without connecting to any address

#### Scenario: Encrypted ClientHello
- **WHEN** a client sends a ClientHello with ECH, GREASE ECH or a retired ESNI extension, or sends no TLS at all
- **THEN** the tunnel is rejected with zero client bytes forwarded upstream

### Requirement: Refused destinations in audited mode
In `audited` mode the trusted proxy SHALL refuse and record the following, sending no upstream byte:
- a `CONNECT` to an IP literal that no local endpoint declares, with `invalid-request`;
- a `CONNECT` to a port other than 443 that no local endpoint declares, with `policy-denied`;
- a plain-HTTP request to anything but a declared `http://` local endpoint, with `policy-denied`, or `local-scheme` for an `https://` endpoint.

#### Scenario: Port other than 443
- **WHEN** an `audited` session opens a `CONNECT` to `example.org:8443`
- **THEN** the proxy refuses it with `policy-denied` before any resolution or upstream connection

#### Scenario: IP literal
- **WHEN** an `audited` session opens a `CONNECT` to `93.184.215.14:443`, which no local endpoint declares
- **THEN** the proxy refuses it with `invalid-request`

#### Scenario: Public plain HTTP
- **WHEN** an `audited` session sends `GET http://example.org/` through the proxy
- **THEN** the proxy answers `403`, records a denied `http` record with `policy-denied`, and no byte reaches `example.org`

### Requirement: Precedence in audited mode
In `audited` mode a tunnel grant SHALL keep precedence over a local endpoint on the same host and port, as in the other egress modes, and both SHALL take precedence over the public HTTPS rule. A declared `https://` endpoint SHALL keep its local address class and server-name rule. A `CONNECT` to a declared `http://`-only endpoint SHALL be refused with `local-scheme` and never be admitted by the public HTTPS rule.

#### Scenario: Declared HTTPS endpoint on port 443
- **WHEN** `https://llm.lan:443` is declared, `llm.lan` resolves to `192.168.1.40`, and an `audited` session opens a `CONNECT` to `llm.lan:443`
- **THEN** the tunnel opens under the local address class, and its `connect` records carry the endpoint's ID

#### Scenario: Declared IP-literal endpoint on port 443
- **WHEN** `https://192.168.1.50:443` is declared and a client opens a `CONNECT` to `192.168.1.50:443` with a ClientHello without a server name
- **THEN** the tunnel opens, and a ClientHello that carries a server name is rejected with zero bytes

#### Scenario: Plain-HTTP endpoint on port 443
- **WHEN** only `http://llm.lan:443` is declared and an `audited` session opens a `CONNECT` to `llm.lan:443`
- **THEN** the proxy refuses it with `local-scheme`, even when `llm.lan` also has a public address

#### Scenario: Tunnel grant in an audited session
- **WHEN** a project holds a tunnel grant for `github.com` and an `audited` session opens a `CONNECT` to `github.com:443`
- **THEN** the tunnel opens under the tunnel grant's rules, and its `connect` records carry the grant's ACL ID

### Requirement: Audited mode follows mirror mode elsewhere
`audited` SHALL be a mirror-enabled and egress-enabled mode. Unless this capability states otherwise, every rule that another capability states for mirror mode, for mirror-enabled or egress-enabled modes, or for mirror and provider modes together SHALL apply to `audited` as to `mirror`. This covers the mirror and its cache, read ACLs, tunnel grants, local endpoints, launch snapshots and banners, the traffic log, staged release files, the runtime image identity, launch qualification and cleanup.

#### Scenario: Mirror read in an audited session
- **WHEN** an `audited` session with an approved mirror profile reads an approved dependency path from the loopback mirror
- **THEN** the read succeeds through the trusted mirror, and writes and other routes are refused as in a `mirror` session

#### Scenario: Launch snapshots and banners
- **WHEN** an `audited` session starts in a project with read ACLs and declared local endpoints
- **THEN** the launcher takes the mirror, ACL and local endpoint snapshots and prints their banners as for a `mirror` session

#### Scenario: Retained traffic log
- **WHEN** an `audited` session ends
- **THEN** its traffic log is retained with the project's other logs and `--hull-netlog` shows it

### Requirement: Audited traffic records
In `audited` mode every tunnel admitted by the public HTTPS rule SHALL write the `connect` records of an admitted tunnel, with an empty ID, the host, port 443, outcome, bytes in each direction and duration. A tunnel admitted by a tunnel grant or a local endpoint SHALL carry that ID. Every refusal SHALL write a denied record with its reason. The existing redaction rules SHALL apply.

#### Scenario: Public tunnel records
- **WHEN** an `audited` session opens and closes a tunnel to `docs.example.org:443` under the public HTTPS rule
- **THEN** the log holds an opening and a closing `connect` record for `docs.example.org:443` with an empty ID, and the closing record holds the bytes in each direction and the duration

#### Scenario: Refusal records
- **WHEN** an `audited` session is refused a `CONNECT` to `example.org:8443` and a plain-HTTP request to `example.org:80`
- **THEN** the log holds a denied `connect` record and a denied `http` record, each with host, port, session and `policy-denied` only

### Requirement: Audited readiness identity
The protected manifest of an `audited` session SHALL name mode `audited`. Its policy identity SHALL start with `audited`, followed by the mirror, mode, CA, ACL and local endpoint bindings of the other egress modes. The proxy SHALL refuse an `audited` manifest whose mode or identity differs from its environment. A proxy image without `audited` support SHALL fail before readiness, so the agent never starts.

#### Scenario: Readiness line
- **WHEN** an `audited` session starts
- **THEN** the proxy readiness line starts with `audited mirror=`, then has `mode=audited`, `ca=`, the ACL binding when the project has ACLs, `local=`, and the guard, multiplex, TLS and filter fields of the other egress modes

#### Scenario: Proxy image without audited support
- **WHEN** an updated installation starts an `audited` session with a proxy image built before `audited` existed
- **THEN** the proxy exits before readiness, the launch reports it, and the agent never starts

### Requirement: Audited credentials and agent settings
An `audited` session SHALL apply the profile's restricted session settings and SHALL NOT apply its provider-only settings. It SHALL reserve no credential variable of an authentication method: `<P>_ENV_VARS` can forward an agent credential by name, and shared account state works as in `unrestricted` mode. Proxy variables and the restricted settings SHALL stay reserved.

#### Scenario: Credential forwarded by name
- **WHEN** an agent wrapper launches `audited` with `<P>_ENV_VARS` naming the credential variable of one of its authentication methods
- **THEN** the session receives that variable, and no other method's credential is removed or required

#### Scenario: Reserved names stay reserved
- **WHEN** `<P>_ENV_VARS` names `HTTPS_PROXY` or a variable of the profile's restricted settings in an `audited` launch
- **THEN** the launcher skips it with its notice, and the session keeps the values it sets itself

#### Scenario: Restricted settings applied
- **WHEN** a profile declares restricted session settings and provider-only settings
- **THEN** an `audited` session receives the restricted settings and none of the provider-only settings

### Requirement: Audited mode disclosure and the emergency fallback
These SHALL state that an `audited` session can send data to any public HTTPS service on port 443: help, setup, the README mode table and the network contract. They SHALL state that the proxy records only destination, port, timing, outcome and byte counts, that it never inspects tunnel contents, and that `--hull-netlog --summary` reviews the traffic afterwards. They SHALL present `unrestricted` as an emergency fallback with no guard, proxy or traffic log.

#### Scenario: Operator reads the help
- **WHEN** the operator runs `--hull-help`
- **THEN** the network variable lists `audited`, and the help names `unrestricted` as the emergency fallback

#### Scenario: Operator reads the network contract
- **WHEN** the operator reads the mode table of the network contract
- **THEN** the `audited` row states the public HTTPS rule, the refused destinations, the mirror and local endpoints, and that tunnel contents are not inspected

### Requirement: Audited mode in setup
Advanced setup SHALL offer `audited` when restricted modes can be prepared. On first selection it SHALL show the disclosure and record acceptance only after an explicit yes, in the protected acknowledgement record shared with `mirror`. A decline SHALL return to network selection. For a profile with authentication methods it SHALL ask for the method as for `unrestricted`, without a provider policy. It SHALL prepare, verify and save what `mirror` needs.

#### Scenario: First selection
- **WHEN** advanced setup selects `audited` for the first time
- **THEN** setup prints the disclosure and asks for explicit acceptance, and records `audited` in the acknowledgement record after a yes

#### Scenario: Declined acknowledgement
- **WHEN** the operator declines the `audited` acknowledgement
- **THEN** advanced setup returns to network selection and records nothing

#### Scenario: Profile with authentication methods
- **WHEN** advanced setup selects `audited` for a profile with authentication methods
- **THEN** it asks for the authentication method and requests no API key and no provider policy profile

#### Scenario: Saved audited preference
- **WHEN** setup saved `audited` and the operator runs the managed launcher
- **THEN** the session starts in `audited` mode with the saved egress runtime directory and immutable egress image, and setup's smoke check passed the audited deny path before the save

### Requirement: Audited mode qualification
Qualification SHALL accept `audited` with a mode-bound report that no `mirror` or `provider` report replaces. Through the production guard, relay and proxy the gate SHALL require: the restricted IP and IPC denials; a fixture tunnel on port 443 with matching server name and zero-byte mismatch; denial of another port, a special-address answer, an IP literal and undeclared plain HTTP with zero peer bytes; a mirror read; fail-closed proxy loss; and the engine checks.

#### Scenario: Mode-bound report
- **WHEN** an installation holds a current `mirror` report and launches `audited`
- **THEN** the `mirror` report does not apply, and the gate runs for `audited`

#### Scenario: Fixture-only address exception
- **WHEN** the gate exercises the public HTTPS rule with its controlled peer
- **THEN** only the fixture proxy entrypoint admits that peer's loopback address for the fixture name on port 443, the production proxy entrypoint takes no such exception, and the special-address denial runs through the same rule without it

#### Scenario: Leak in the denial window
- **WHEN** a denied port, special-address, IP-literal or plain-HTTP probe of the `audited` gate reaches the fixture peer with any connection or byte
- **THEN** qualification fails without a report

### Requirement: Audited mode on every entry
The Linux, managed, macOS and Windows entries SHALL pass `<P>_NETWORK=audited` to the launcher unchanged. The Windows entry help SHALL list `audited` among the accepted modes. A saved `audited` preference SHALL launch through the managed launcher, the macOS command and the Windows entry like a saved `mirror` preference.

#### Scenario: Windows entry
- **WHEN** setup in the machine prepared `audited` and the operator launches the Windows entry from a project directory
- **THEN** the session starts with `network mode=audited` through the machine's launch service

#### Scenario: macOS entry
- **WHEN** the operator sets `<P>_NETWORK=audited` and runs the managed macOS command
- **THEN** the guest launcher receives `audited` unchanged
