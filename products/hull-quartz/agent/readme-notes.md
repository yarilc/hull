## Pi session notes

Pi has no tool-approval layer; the container is the only boundary around its
tools. `HULL_QUARTZ_YOLO` is accepted for compatibility and has no effect.
Project trust controls whether Pi loads project resources: `--approve` for one
run or `/trust` saves the decision. The image provides `fd` from `fd-find`.

Provider, audited and unrestricted sessions can forward one provider's API-key
variables by name with `HULL_QUARTZ_PROVIDER` (default `none`;
`OPENAI_BASE_URL` and `AZURE_OPENAI_BASE_URL` are forwarded only in `audited`
and `unrestricted` modes, and `offline`/`mirror` modes forward no provider
variable). Managed restricted sessions use the single `pi` profile: see
[docs/providers.md](docs/providers.md) for all 38 built-in Pi providers (35
HTTPS hosts) enabled by the profile and their credential variables. You can
also store credentials for any supported provider with `/login` inside Pi
(saved in `~/.pi/agent/auth.json`) or forward variables explicitly with
`HULL_QUARTZ_ENV_VARS`. Desktop launchers (`hull-quartz.sh` on macOS and
`hull-quartz.ps1` on Windows) also forward variables listed in
`native.forwarded_env` under the shared blocklist; list any additional
variables in `HULL_QUARTZ_ENV_VARS`.

Restricted sessions deny named Unix sockets, host services and hosts outside
the approved routes; an extension, tool or runtime package install needing one
fails while the session and its restrictions stay unchanged. Mirror, audited and
provider sessions expose approved dependency mirrors; audited also permits
recorded public HTTPS on port 443. Extensions needing other endpoints require
an unrestricted session. See the applicable release record under `docs/validation/`.

On Linux, Pi reads `~/.pi` in shared mode. On desktop Podman Machines the
shared default is `hull-quartz/config` under the verified host sandbox root;
isolated mode uses `hull-quartz/state`. Set `HULL_QUARTZ_CONFIG_DIR` to an
eligible absolute configuration path in shared mode.

Global skills are not mounted by default. Exact `HULL_QUARTZ_AGENTS_DIR=1`
mounts `~/.agents`, or `shared/.agents` under the host sandbox root on
desktop, read-only at `/hull-home/.agents`; repository `.agents/skills` stay
available through the workspace. Pi's npm cache stays in the session's guest
scratch home, or in the project's guest cache in isolated mode. The host
`~/.gitconfig` is never mounted, so keep a repository's Git identity in its
`.git/config`.
