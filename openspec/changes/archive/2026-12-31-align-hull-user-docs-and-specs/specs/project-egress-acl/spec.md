# Spec Delta

## MODIFIED Requirements

### Requirement: Host-managed project ACL storage
Project ACLs SHALL be stored on the host in `${XDG_DATA_HOME:-~/.local/share}/hull-acl` on native Linux (next to `hull-mirrors`) and in `<host_root>/shared/acl` when a Podman Machine host data root is active, one private file per project, outside every session-writable mount. The project key SHALL be the canonical absolute project path; a Git worktree SHALL resolve to its main repository. Storage SHALL use the same ownership, mode and symlink checks as the mirror library.

#### Scenario: ACL file is unreachable from the session
- **WHEN** a session runs in a project with ACLs
- **THEN** the ACL store is not mounted writable in the session and the session cannot change the ACLs for later launches

#### Scenario: Worktrees share the main repository's ACLs
- **WHEN** the operator launches with `--hull-git-worktree` from a worktree of a repository with ACLs
- **THEN** the session uses the ACLs of the main repository

#### Scenario: Unsafe store is refused
- **WHEN** the ACL store or a project file has the wrong owner, group/other access, or is a symlink
- **THEN** the command or launch fails with an actionable message and does not repair permissions recursively

### Requirement: ACL rule validation
An ACL rule SHALL name an `https` origin with an exact DNS hostname, optional port and a normalized path prefix ending at a segment boundary. Wildcards, IP literals, userinfo, query strings, fragments, `.`/`..` segments, unsafe encoding and non-HTTPS schemes SHALL be rejected. A project SHALL hold at most 64 read ACLs, counted separately from its tunnel grants.

#### Scenario: Rejected rule shapes
- **WHEN** the operator adds `*.github.com`, `http://example.org/`, `https://10.0.0.1/` or `https://user@example.org/a?b`
- **THEN** the command fails naming the violated rule and stores nothing

#### Scenario: Prefix is matched on segment boundaries
- **WHEN** an ACL grants `https://raw.githubusercontent.com/yarilc/hull/`
- **THEN** a request under `/yarilc/hull-evil/` is denied

#### Scenario: Read ACL limit is independent of tunnel grants
- **WHEN** a project holds 64 read ACLs
- **THEN** adding a 65th read ACL fails naming the 64-read-ACL limit and stores nothing
- **AND** adding a tunnel grant for that project still succeeds while the project holds fewer than 64 tunnel grants

### Requirement: GitHub repository preset
A rule of the form `github.com/<owner>/<repo>` SHALL expand to read routes for that repository's raw files (`raw.githubusercontent.com/<owner>/<repo>/`) and archives (`github.com/<owner>/<repo>/archive/`, `codeload.github.com/<owner>/<repo>/`). No other GitHub path, host or API SHALL be granted by the preset.

#### Scenario: Preset expansion
- **WHEN** the operator adds `github.com/yarilc/hull`
- **THEN** exactly the three repository-scoped routes are stored and listed

#### Scenario: Archive redirect stays inside the preset
- **WHEN** a request for `github.com/yarilc/hull/archive/refs/heads/main.tar.gz` redirects to `codeload.github.com/yarilc/hull/...`
- **THEN** the redirect is followed and the archive is returned

### Requirement: ACL startup announcement
Mirror-enabled launches SHALL print the active project ACLs after the active mirror profiles, giving each read ACL with its route count and each tunnel grant with its destination marked as full access, or state that the project has no ACLs.

#### Scenario: Banner lists ACLs
- **WHEN** a mirror session starts in a project with the GitHub preset ACL
- **THEN** startup prints `github.com/yarilc/hull` with its 3 routes under the project ACL heading

#### Scenario: Banner marks tunnel grants
- **WHEN** a mirror session starts in a project with a tunnel grant for `github.com`
- **THEN** startup prints `github.com:443` under the project ACL heading, marked as a full-access tunnel

### Requirement: Read-only enforcement of ACL routes
The trusted mirror SHALL serve active ACL routes at the loopback endpoint under `/acl/<host>/<path>`. It SHALL accept only bodyless `GET`/`HEAD` within an active route, with no query string. It SHALL use the existing verified HTTPS, trusted resolution, address validation, header filtering and credential stripping. Redirects SHALL be followed only to another active ACL route.

#### Scenario: Approved read
- **WHEN** the session requests `http://127.0.0.1:18081/acl/raw.githubusercontent.com/yarilc/hull/main/README.md`
- **THEN** the mirror fetches it over verified HTTPS and returns it without forwarding client credentials

#### Scenario: Write method or unapproved path
- **WHEN** the session sends `POST` to an ACL route, or `GET` for a path outside every active route
- **THEN** the mirror rejects it and the upstream receives no request

#### Scenario: Direct HTTPS stays denied
- **WHEN** a session process opens an HTTPS connection to an ACL host without the gateway
- **THEN** the connection is denied as for any other unapproved destination

### Requirement: In-session fetch helper
Mirror-enabled sessions SHALL provide `hull-fetch <https-url> [curl options]` on `PATH`, which rewrites an HTTPS URL to its local ACL route and performs the read. A URL outside every active read ACL SHALL fail with a message naming `--hull-acl add` on the host, or, when its host has an active tunnel grant, with guidance to use the URL directly.

#### Scenario: Helper reads an approved URL
- **WHEN** the session runs `hull-fetch https://raw.githubusercontent.com/yarilc/hull/main/README.md`
- **THEN** the file is printed through the gateway route

#### Scenario: Helper refuses an unapproved URL
- **WHEN** the session runs `hull-fetch https://example.com/`
- **THEN** it exits non-zero with guidance to add an ACL on the host and makes no request

#### Scenario: Helper and a tunnel-granted host
- **WHEN** the session runs `hull-fetch https://github.com/yarilc/hull` with a tunnel grant for `github.com` and no read ACL covering the URL
- **THEN** it exits non-zero without a request and states that the host is reachable directly through the tunnel grant

### Requirement: Tunnel grant validation
A tunnel grant SHALL name one exact DNS hostname, normalized to lower case without a trailing dot, and SHALL grant CONNECT to that host on port 443 only. Schemes, paths, ports, wildcards, IP literals, userinfo and invalid hostnames SHALL be rejected. A project SHALL hold at most 64 tunnel grants, counted separately from its read ACLs, and a grant the project already holds SHALL be refused.

#### Scenario: Rejected tunnel shapes
- **WHEN** the operator runs `--hull-acl add --tunnel` with `https://github.com`, `github.com:8443`, `*.github.com`, `140.82.112.3`, `github.com/owner` or `user@github.com`
- **THEN** the command fails naming the violated rule and stores nothing

#### Scenario: Hostname is normalized
- **WHEN** the operator adds the tunnel grant `GitHub.com.`
- **THEN** the stored grant names `github.com` on port 443

#### Scenario: Duplicate tunnel grant
- **WHEN** the operator adds a tunnel grant for `github.com` to a project that already holds one
- **THEN** the command fails stating that the grant is already stored, and the project's ACLs are unchanged

#### Scenario: Read ACL and tunnel grant for the same host
- **WHEN** a project holds the read ACL `https://github.com/` and the operator adds a tunnel grant for `github.com`
- **THEN** both are stored with different IDs and each can be removed alone

#### Scenario: Tunnel grant limit is independent of read ACLs
- **WHEN** a project holds 64 tunnel grants
- **THEN** adding a 65th tunnel grant fails naming the 64-tunnel-grant limit and stores nothing
- **AND** adding a read ACL for that project still succeeds while the project holds fewer than 64 read ACLs

#### Scenario: Launch snapshot accepts full limits of both kinds
- **WHEN** a project holds 64 read ACLs (including entries written by an earlier Hull product version) and up to 64 tunnel grants
- **THEN** mirror, audited and provider launches accept the launch snapshot and activate all stored read ACLs and tunnel grants
