## Antigravity Notes

`agy` sends telemetry to `play.googleapis.com`, even with
`telemetryEnabled: false`. The `google-account` profile admits that host, so
account-mode telemetry reaches Google. The `gemini-api` profile denies it, as do
`offline` and `mirror` sessions; `audited` sessions admit and log it, and
`unrestricted` sessions do not filter it.

In restricted sessions `agy` can use only own-loopback TCP, pipes, connected
socket pairs and the destinations and mirror/local routes that the mode admits;
`audited` also admits and logs public HTTPS on port 443. Extensions, MCP
servers, remote connectors and plugin installs fail when they need a destination
outside those rules, and tools that need a named Unix socket or a host service
fail under the guard. The session and its restrictions stay unchanged. No
session has a D-Bus bus or a host Podman socket.

More details are in [docs/antigravity.md](docs/antigravity.md):

- [Authentication and persistent state](docs/antigravity.md#authentication-and-persistent-state)
- [Permissions](docs/antigravity.md#permissions)
- [TLS GREASE ECH compatibility](docs/antigravity.md#tls-grease-ech-compatibility)
- [Telemetry](docs/antigravity.md#telemetry)
- [Restricted-session limits](docs/antigravity.md#restricted-session-limits)
- [Image dependencies and project tools](docs/antigravity.md#image-dependencies-and-project-tools)
- [Telling the agent](docs/antigravity.md#telling-the-agent)
- [Updates and rollback](docs/antigravity.md#updates-and-rollback)
- [Engine verification records](docs/antigravity.md#engine-verification-records)
