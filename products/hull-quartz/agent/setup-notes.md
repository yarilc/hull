<!-- setup-notes: intro -->
Pi setup uses the product's single `pi` authentication method with the packaged
`pi` provider profile. See [Pi providers](providers.md) for the complete
provider catalog and pinned-release update procedure.

<!-- setup-notes: preparation -->
Basic setup uses `provider` networking and the single `pi` method with the
packaged `pi` profile; it asks no provider question. A fresh install uses `pi`;
a rerun or desktop recovery keeps a compatible saved method. A saved method
the profile no longer declares, such as `anthropic` or `gemini`, resets to `pi`
with a notice (or to `none` in offline and mirror preferences). Setup asks for
resource budgets and CA trust and reuses the host CA choice collected by the
desktop entry. `--hull-advanced-setup` chooses another network mode (`offline`,
`mirror`, `audited`, `provider` or `unrestricted`), the authentication method
(only `pi` in `provider`, `audited` and `unrestricted` modes), state, paths,
worktree scope and launch endpoint; setup never asks for API keys.

Pi has no tool-approval layer: its tools run without prompts and the container
is the only boundary. The permission-bypass question is kept so the managed
launcher saves `HULL_QUARTZ_YOLO=0` or `1`; `0` is silent and `1` prints a
notice that the setting has no effect.

Project trust controls whether Pi loads resources such as `.agents/skills` and
`.pi/mcp.json`. Use `--approve` for one invocation or `/trust` in Pi to save the
decision in `~/.pi/agent/trust.json`.

Shared state uses `~/.pi` on native Linux (override with
`HULL_QUARTZ_CONFIG_DIR`), or `hull-quartz/config` under the desktop host
sandbox root; isolated desktop state is `hull-quartz/state`. Global skills are
unmounted unless exact `HULL_QUARTZ_AGENTS_DIR=1` opts into the read-only
`/hull-home/.agents` mount.

The protected egress runtime state is `~/.local/state/hull-quartz-egress`.

<!-- setup-notes: readiness -->
The single `pi` method declares no credential variable. For `provider`,
`audited` and `unrestricted` modes, setup prints the managed command as the next
authentication action; only `--hull-advanced-setup` offers the interactive
sign-in prompt `Run Pi pi sign-in now?`. Completions report
`Authentication: pending` when sign-in is postponed, cancelled or fails, and
`Authentication: verified` only after the interactive session exits
successfully; no model request is tested. Setup never collects or saves a key.

`HULL_QUARTZ_PROVIDER` forwards one provider's variable set by name in
`provider`, `audited` and `unrestricted` modes, and `HULL_QUARTZ_ENV_VARS`
forwards an explicit list by name; supply keys through your normal private
secret mechanism. A key stored in `~/.pi/agent/auth.json` also works because
the profile restricts hosts, not credential sources. Subscription,
browser-callback and OAuth logins (`/login`) are unsupported in restricted
modes because no port is published. In `unrestricted` mode,
`HULL_QUARTZ_PROVIDER` also forwards the selected provider's variables;
individual keys can instead be listed in `HULL_QUARTZ_ENV_VARS`, for example
`HULL_QUARTZ_ENV_VARS=ANTHROPIC_API_KEY`.

The optional sign-in session runs in a private temporary workspace, never in
the directory from which setup was started.

Setup smoke checks the `pi` executable and that `HULL_QUARTZ_CONFIG_DIR`
names a writable configuration directory (`/hull-home/.pi`) in the session.
