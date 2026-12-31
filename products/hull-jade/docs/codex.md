# Codex Notes

## Provider profiles and Codex's own traffic

| Profile | Allowed destinations | Credentials |
| --- | --- | --- |
| `openai-api` | `api.openai.com:443` | `OPENAI_API_KEY` |
| `openai-account` | `auth.openai.com:443`, `chatgpt.com:443`, `developers.openai.com:443` | ChatGPT sign-in stored in `CODEX_HOME` |
| `openai-api-docs` | `api.openai.com:443`, `developers.openai.com:443` | `OPENAI_API_KEY` |

- Offline and mirror sessions cannot reach the OpenAI API. `audited` also
  serves the dependency mirror and admits public DNS names on HTTPS port 443
  through the recorded proxy, so it can reach OpenAI and public dependency
  hosts without inspecting tunnel contents. Use `provider` for
  profile-restricted provider access or `audited` for broader recorded access.
- Outside provider mode, no `OPENAI_API_KEY` is forwarded automatically:
  `offline`, `mirror`, `audited` and `unrestricted` sessions forward a set host
  key by name only when `HULL_JADE_ENV_VARS` lists it. Provider forwarding is
  detailed below. No key is copied into the image or the policy.
- `developers.openai.com` serves the OpenAI documentation MCP server
  (`codex mcp add openaiDeveloperDocs --url https://developers.openai.com/mcp`).
  `openai-account` includes it. For the API key, setup proposes `openai-api`.
  To opt into the extension, set `HULL_JADE_NETWORK_PROFILE=openai-api-docs`.
  Managed launches qualify the selected profile as needed. For a manually
  prepared installation, run `--hull-qualify` with the same profile first.
- ChatGPT browser sign-in needs a callback on `localhost:1455` that the host
  browser cannot reach, and no port is published. Use
  `hull-jade login --device-auth`, after enabling device code sign-in in
  the ChatGPT security settings or workspace permissions, or an API key. On
  Windows, basic setup prints pending `hull-jade.ps1 login --device-auth`
  instructions while `--hull-advanced-setup` offers optional device-code
  sign-in inside the Podman Machine. It saves credentials in the selected
  wrapper state.
- Provider sessions place `-c` overrides before your arguments that turn off
  the update check, analytics, feedback, OpenTelemetry exporters, apps and
  plugins. A `-c` you pass after them wins. A remote MCP server in
  `config.toml` whose host is not in the profile fails with `HTTP CONNECT
  failed`: disable it under `[mcp_servers.<name>]`, or use a profile that
  allows its host. Changing Codex's writable settings cannot add network
  destinations.

## Codex's own sandbox

Codex's command sandbox cannot run under the guard: its Bubblewrap path needs
a Netlink socket that the guard denies, and its Landlock-only path refuses to
run without Bubblewrap. Every Codex launch, `unrestricted` included, adds a
protected `--no-daemon` before your arguments, so Codex always runs embedded,
without its background server. In `offline`, `mirror`, `audited` and `provider`
the wrapper also adds a protected `-c sandbox_mode="danger-full-access"`, so
commands run without Codex's inner sandbox; the guard stays the enforced
boundary. A `--sandbox` or `-c sandbox_mode=...` you pass after it wins, and an
inner sandbox selected that way fails before the command. `--hull-shell` gets
neither flag, and Codex's own sandbox keeps working in `unrestricted`, on
Windows too.

A background server started by an earlier unrestricted session ended with that
session's container. Its directories in `CODEX_HOME` are
`app-server-daemon`, `packages/app-server-daemon`, and `app-server-control`;
remove them by hand only after every Hull session and every host Codex that
uses that `CODEX_HOME` has stopped. The wrapper never removes them.

## Approval bypass

`HULL_JADE_YOLO=1` adds `--yolo` to that session, disabling Codex's approvals and
its sandbox. It accepts `1/true/yes` and `0/false/no` in any case; empty
means disabled, and any other value, including a word surrounded by spaces,
stops the launch before image operations. Shell mode validates the value but
never adds the flag. Disabling YOLO does not neutralize native flags or saved
settings. Use it only when the container and its mounts are a trusted
environment: `HULL_JADE_NETWORK` still sets the network boundary, which
YOLO and Codex's settings cannot widen.

## Codex state

On macOS and Windows the default shared Codex configuration and credentials
live under `~/.config/hull/hull-jade/config/` on the host. On Windows
`~` is `%USERPROFILE%`. The default isolated home is in `hull-jade/state/`
under the same sandbox root. Setup can recover those paths and its non-secret
preferences after machine recreation. When moving from native Codex or a
legacy guest `~/.codex` to this host-backed state, sign in again.

The isolated home of `HULL_JADE_STATE_DIR` holds its own `.codex`, with
its own configuration, sessions and sign-in: the shared `~/.codex` is neither
mounted nor imported, so sign in again there. Changing `CODEX_HOME` or the
isolated home selects other settings and sessions, and nothing is copied
between them. With `HULL_JADE_READONLY_STATE`, Codex cannot save
sign-ins or sessions.

## Toolchains and Codex

The wrapper never edits `AGENTS.md` or installs skills. To have Codex use the
toolchain library, add one line to the project's `AGENTS.md` or to
`$CODEX_HOME/AGENTS.md`:

```markdown
Read /toolchains/toolchains.md before using or looking for build tools.
```

Recipes cannot set Codex's own variables: `HULL_JADE_*`, `CODEX_HOME`,
`HULL_JADE_YOLO` and every `CODEX_` and `OPENAI_` variable (for example
`OPENAI_BASE_URL`). A toolchain installed by another wrapper that sets one
keeps working here without that variable, with a warning.

## Image

The image pins the `node:24-bookworm-slim` base by digest and Codex CLI by
`CODEX_VERSION`; from the monorepo root,
`python3 -I tools/product-tests.py --product hull-jade` runs the checks that
reject floating tags, `@latest` and version ranges and assert that the image
installs no OpenSpec CLI. OpenSpec comes from the operator-managed toolchain
library instead. Codex cannot update itself inside a session, because the image
root is read-only.

## Updating pinned image inputs

1. In the monorepo, change `CODEX_VERSION` in
   `products/hull-jade/Containerfile.agent` and update the matching `tested.cli`
   and review evidence in `products/hull-jade/agent/policies/default.json`.
   Change the shared Node base digest only in `Containerfile.base`; never edit
   the generated `Containerfile` in an assembled tree. Resolve and verify a new
   base digest using the `RepoDigests` procedure in `hull`
   `docs/propagation.md`.
2. From the monorepo root, assemble and rebuild with
   `python3 -I tools/product-tests.py --product hull-jade --build`, then run
   `python3 -I tools/product-tests.py --product hull-jade`.
3. Check `codex --version` in the image and that `openspec` is absent, then run
   the selected runner modes with
   `python3 -I tools/product-tests.py --product hull-jade --mode <mode>`.
4. Record the admission check, tested version, digest and results in the
   appropriate release record under `docs/validation/`; record change
   verification in the change's `verification.md` or maintenance-update
   verification in the commit message, as directed by
   `docs/validation/README.md`.

## Network profile

A managed launch selects `provider` by default. Without the saved provider
settings it stops with setup guidance before engine queries and state creation,
and a managed empty override never restores the saved mode. Offline sessions
cannot reach the OpenAI API. Codex cannot reach it in `mirror` mode either.
The protected `--no-daemon` applies in every mode and
`-c sandbox_mode="danger-full-access"` in restricted modes, without the
provider-only overrides.

### Provider profiles

| Profile | Destinations | Status |
| --- | --- | --- |
| `openai-api` | `api.openai.com:443` | Synthetic coverage; real API key unverified |
| `openai-account` | `auth.openai.com:443`, `chatgpt.com:443`, `developers.openai.com:443` | Static inventory and documentation MCP revalidated with Codex 0.173.0 (2026-12-06; previously 0.169.0 on 2026-11-18); static inventory rechecked with 0.179.0 (2026-12-20) and 0.180.0 (2026-12-27). Account sign-in, request and refresh await operator verification. |
| `openai-api-docs` | `api.openai.com:443`, `developers.openai.com:443` | Extension of `openai-api`; same documentation MCP measurement |

In provider mode, a set `OPENAI_API_KEY` is forwarded automatically by name only
for default-policy profiles whose authentication method declares it—currently
`openai-api` and `openai-api-docs`. `openai-account` and operator profiles absent
from the default policy do not receive it. `HULL_JADE_ENV_VARS` cannot override
these provider reservations; reserved names are skipped with a notice. Offline,
mirror, audited and unrestricted sessions forward it, by name, only when
`HULL_JADE_ENV_VARS` lists it.

Base profiles are exact (the shared policy code refuses added hosts): the
account method's hosts include the documentation MCP host, while the API
method's base stays exact and `openai-api-docs` is the explicit extension; setup
proposes only the base profiles. Revision `openai-2026-11-11-v1` removed
`openai-account-docs`; existing provider installations requalify once. ChatGPT
sign-in uses `codex login --device-auth`; the browser callback is unsupported.
Optional traffic (update checks, analytics, feedback, OTEL export, connectors
and remote plugins) is disabled with `-c` overrides placed before the operator's
arguments, which take precedence over the agent-writable `config.toml`. Remote
MCP servers in `config.toml` have no disable control; the proxy denies them,
except the OpenAI documentation MCP under `openai-account` or
`openai-api-docs`. Every Codex launch passes a protected `--no-daemon`: the
shared background server serves nothing in a container that ends with the
session, and in restricted modes the guard also denies its Unix listener;
restricted launches also pass `-c sandbox_mode="danger-full-access"`. The flag
keeps Codex from printing its embedded-mode notice.

### Intentional differences and port status

The Codex product definition carries the profile values (`hull-jade`, prefix
`HULL_JADE`, labels `io.hull-jade.*`, images `localhost/hull-jade`,
`localhost/hull-jade-egress`, `localhost/hull-jade-guard-toolchain`, home
`/hull-home`, command `codex`, `CODEX_HOME`, the approval variable
`HULL_JADE_YOLO`, no shared host directories, and no executable temporary
storage by default), the policy (`openai-api`, `openai-account` and the
`openai-api-docs` extension, revision `openai-2026-11-11-v1`), and the hooks
(`agent_command_args` adds protected `--no-daemon`, the restricted sandbox
override and provider optional-traffic overrides; `agent_approval_bypass` adds
`--yolo` when the profile-declared `HULL_JADE_YOLO` is enabled). Credential
forwarding is derived from the profile and default policy into
`AGENT_CREDENTIALS` and applied by the shared launcher, not by
`agent/hooks.sh`: currently `OPENAI_API_KEY` for `openai-api` and
`openai-api-docs`. The Codex image has its entrypoint and copies of
`network/relay.py`, `network/mux.py` and `network/revisions.py`.

The shared suites, wrapper integration, restricted runtime and setup acceptance
are recorded in the validation record; authenticated OpenAI checks remain
operator-run and pending.
