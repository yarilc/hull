<!-- setup-notes: intro -->
OpenCode setup uses the product's single `opencode` authentication method with
the packaged `opencode` provider profile. See [OpenCode notes](opencode.md) and
[OpenCode providers](providers.md) for session, state and provider details.

<!-- setup-notes: preparation -->
Basic setup uses `provider` networking and the single `opencode` method with
the packaged `opencode` profile; it asks no provider question and keeps the
saved method on rerun or desktop recovery. Setup records the method when the
release activates and prints authentication guidance. `--hull-advanced-setup`
chooses network (`provider`, `mirror`, `audited`, `offline`, `unrestricted`),
the method (only `opencode` in provider, audited and unrestricted modes), shared
or fresh isolated state, permission bypass, worktree scope, CA trust, paths and
Podman endpoint.
First-run advanced setup defaults to provider mode, `opencode`, shared state,
ordinary OpenCode permissions, the current workspace only and CA trust off.
Setup never asks for the key itself.

Shared state uses `~/.config/opencode` on native Linux (override with
`HULL_SLATE_CONFIG_DIR`), with `.local/share/opencode` and
`.local/state/opencode` as private additional shared directories; desktop
shared state is `hull-slate/config` under the verified host sandbox root and
`.cache/opencode` is the executable project guest cache. `~/.claude` is never
mounted. Global skills require exact `HULL_SLATE_AGENTS_DIR=1` (read-only
`/hull-home/.agents`) and `/etc/opencode` requires exact
`HULL_SLATE_SYSTEM_CONFIG=1`.

The protected egress runtime state is `~/.local/state/hull-slate-egress`.

<!-- setup-notes: readiness -->
The single `opencode` profile declares no credential variable. Setup finishes
provider, audited and unrestricted modes with `Authentication: pending` and prints
`hull-slate auth login` as the next action; advanced setup also offers to run
it. Setup never collects or saves a key and makes no model request.
`HULL_SLATE_PROVIDER` forwards one provider's variables by name in `provider`,
`audited` and `unrestricted` modes, and `HULL_SLATE_ENV_VARS` forwards an
explicit list; supply keys through your normal private secret mechanism. Keys
stored with `hull-slate auth login` in the OpenCode data directory also work
because the profile restricts hosts, not credential sources. Browser-callback
and OAuth logins are unsupported because no port is published. On Windows the
entry forwards the variables described in [OpenCode notes](opencode.md) and
[OpenCode providers](providers.md); additional variables need
`HULL_SLATE_ENV_VARS`.

The optional login runs in a private temporary workspace, never in the
directory from which setup was started.

Setup smoke checks the `opencode` executable and that `HULL_SLATE_CONFIG_DIR`
names a writable configuration directory in the session.
