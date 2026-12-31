<!-- setup-notes: intro -->
Claude Code setup uses the product's `account` (`anthropic-account`) and `api`
(`anthropic-api`) authentication methods. See [Claude notes](claude.md) for
Claude-specific state, approval, provider and image details.

<!-- setup-notes: preparation -->
Basic setup selects `provider` with Claude account authentication
(`anthropic-account`) on a fresh installation and enables `HULL_AMBER_YOLO`
(`--dangerously-skip-permissions`). It defaults to shared state and the current
workspace; a rerun keeps a compatible saved authentication method and session
lifetime and prints authentication follow-up when needed.

`--hull-advanced-setup` chooses account or API authentication: the account
method selects the protected `anthropic-account` policy and the API method
selects `anthropic-api`. Fresh advanced setup proposes provider mode with the
account method, shared state and ordinary Claude approvals; `HULL_AMBER_YOLO`
can be enabled or disabled there. Mirror mode prepares the confined mirror
service and profile library without provider authentication.

Shared state uses `~/.claude` on native Linux (override with
`CLAUDE_CONFIG_DIR`) and is mounted at `/hull-home/.claude`; on desktop it
uses the shared default under `~/.config/hull/`. Isolated mode uses
`~/.local/share/hull-amber/home` on native Linux or the desktop isolated
default.

The protected egress runtime state is `~/.local/state/hull-amber-egress`.

<!-- setup-notes: readiness -->
Account login runs interactively in the activated sandbox through
`"$HOME/.local/bin/hull-amber" auth login --claudeai`. Claude displays the login
flow and owns credential persistence; setup never captures codes,
credential-bearing URLs or tokens. Login cancellation or failure leaves a ready
sandbox with authentication pending.

API setup does not collect or save an API key. Provider launches with the
`anthropic-api` profile forward `ANTHROPIC_API_KEY` by name; `anthropic-account`
never receives it, even through `HULL_AMBER_ENV_VARS`. Offline, mirror, audited
and unrestricted sessions forward no API key by default; in those modes,
`HULL_AMBER_ENV_VARS=ANTHROPIC_API_KEY` explicitly forwards it by name. On
Windows set `$env:ANTHROPIC_API_KEY = '...'` before `hull-amber.ps1` for the API
method, or run `hull-amber.ps1 auth login --claudeai` when account login was
postponed.
Setup makes no model request; shell/version smoke, account login and
authenticated model-response evidence remain separate.

The optional account login runs in a private temporary workspace,
never in the directory from which setup was started. A completed account login
reports `Sandbox: ready`, account login verified; no model request is tested.
