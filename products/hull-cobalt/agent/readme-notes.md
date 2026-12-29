## Antigravity Notes

`agy` sends telemetry to `play.googleapis.com`, even with
`telemetryEnabled: false`. The `google-account` profile admits that host, so
account-mode telemetry reaches Google. `gemini-api`, offline and mirror
sessions deny it, and unrestricted sessions do not filter it.

In restricted sessions `agy` can use only own-loopback TCP, pipes, connected
socket pairs and the hosts and mirror routes that the mode admits.
Extensions, MCP servers, remote connectors and plugin installs that need
another host fail there, and so do tools that need a named Unix socket or a
host service. The session and its restrictions stay unchanged. No session has
a D-Bus bus or a host Podman socket.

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
