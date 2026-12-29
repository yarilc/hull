<!-- setup-notes: intro -->
Codex setup uses the product's `account` (`openai-account`) and `api`
(`openai-api`, plus the `openai-api-docs` extension) authentication methods and
`HULL_JADE_YOLO`. See [Codex notes](codex.md) for provider, state, sandbox and
image details.

<!-- setup-notes: preparation -->
Basic setup selects `provider` with account authentication (`openai-account`,
or a compatible saved provider method on rerun) and enables `HULL_JADE_YOLO`.
On a fresh install it uses shared state, the current workspace and default
paths; reruns keep applicable saved choices and skip the optional login prompt,
printing pending login instructions instead.

`--hull-advanced-setup` chooses networking (`offline`, `mirror`, `provider`,
`unrestricted`), authentication (`openai-account` or `openai-api`), shared or
fresh isolated state, `HULL_JADE_YOLO`, worktree scope, budgets, lifetime, CA
trust, paths, Podman endpoint and refresh/apply confirmation. Fresh advanced
setup proposes provider mode with account authentication, shared state,
ordinary Codex approvals, the current workspace only and CA trust off. Mirror
mode prepares the mirror without provider authentication. Shared state uses
`~/.codex` on native Linux (override with `CODEX_HOME`) and the desktop shared
default below `~/.config/hull/`.

Codex's command sandbox cannot start under the guard (Bubblewrap needs a
Netlink socket that the guard denies; the Landlock-only path refuses to run).
Managed and direct `offline`, `mirror` and `provider` launches add a protected
`-c sandbox_mode="danger-full-access"` before your arguments; the guard,
network mode, read-only image root and capability drop remain the enforced
boundary. A later `--sandbox` or `-c sandbox_mode=...` is your explicit choice
and fails closed if Codex's sandbox cannot start. `unrestricted` sessions keep
Codex's own sandbox.

The protected egress runtime state is `~/.local/state/hull-jade-egress`.

<!-- setup-notes: readiness -->
Account users run device-code login in the selected sandbox through
`"$HOME/.local/bin/hull-jade" login --device-auth`. Device-code login must be
enabled in the ChatGPT security settings or workspace permissions. Codex
displays the code and verification URL and owns credential persistence; setup
never captures codes, URLs or tokens. Browser sign-in through a callback on
`localhost:1455` is unsupported because no port is published. Cancellation or
failure leaves a ready sandbox with authentication pending.

API setup never collects or saves a key. Provider launches with `openai-api` or
`openai-api-docs` forward `OPENAI_API_KEY` by name; `openai-account` and
operator profiles never receive it. Unrestricted sessions forward it only when
`HULL_JADE_ENV_VARS=OPENAI_API_KEY` lists it. On Windows set
`$env:OPENAI_API_KEY = '...'` before `hull-jade.ps1` for the API method, or run
`hull-jade.ps1 login --device-auth` for account login. Setup makes no model
request; shell/version smoke, account login and authenticated model-response
evidence remain separate.

The optional account login runs in a private temporary workspace,
never in the directory from which setup was started. A completed account login
reports `Sandbox: ready`, account login verified; no model request is tested.
