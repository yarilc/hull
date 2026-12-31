<!-- setup-notes: intro -->
Antigravity setup uses the product's `account` (`google-account`) and `gemini`
(`gemini-api`) authentication methods. See [Antigravity notes](antigravity.md)
for login, telemetry, provider and restricted-session details.

<!-- setup-notes: preparation -->
Basic setup selects `provider`, keeps a compatible saved `gemini` method or
otherwise uses `account` (selecting `google-account`; `gemini` selects
`gemini-api`), and saves `HULL_COBALT_YOLO=1`, which adds
`agy --dangerously-skip-permissions` to every managed `agy` launch. To keep
`agy` approvals, use `--hull-advanced-setup` and answer no. Basic setup offers
no sign-in.

Fresh advanced setup proposes provider mode with the `account` method, shared
state, permission bypass off, the current workspace only and CA trust off. A
rerun offers saved choices, including a previously saved `offline`, `mirror`,
`audited` or `unrestricted` mode. Shared state mounts the selected configuration at `/hull-home/.gemini`
below an ephemeral home; native Linux defaults to `~/.gemini`, which other
Gemini tools may share. Use `HULL_COBALT_CONFIG_DIR` for another shared
directory or select isolated state (native Linux proposes
`~/.local/share/hull-cobalt/home`). Files under `~/.config/antigravity` inside
the container last only for the session.

The protected egress runtime state is `~/.local/state/hull-cobalt-egress`.

<!-- setup-notes: readiness -->
For the `account` method `agy` has no login command: the profile declares empty
`login_args` and Google sign-in happens in its own interactive session. Basic
setup starts no `agy` session; it reports `Authentication: pending` and prints
`Next authentication action: <command>` (the managed command, the Mac command or
`hull-cobalt.ps1` on Windows). Starting that command from a project directory
opens `agy`; choose Google OAuth there, open the printed URL in a host browser
and enter the code in the terminal. Existing shared credentials may already be
usable, and the selected state is reused.

Advanced setup asks `Run Antigravity account sign-in now? It opens Antigravity
interactively; exit it when signed in.` Accepting starts the installed wrapper
with no `agy` arguments in a private scratch workspace with the saved mode,
state and CA settings. Setup reports a normal session exit as verified without
observing whether sign-in succeeded; declining or failure leaves authentication
pending and prints the command. Tokens are files in the selected state,
protected only by Unix permissions; there is no keyring, published port or
host-network exception.

For the `gemini` method setup ends with `Authentication pending. Supply
GEMINI_API_KEY`. It never collects or saves the key. Provider launches forward
it by name only with the `gemini-api` profile; select `modelProvider: gemini`
in the Antigravity settings. Offline, mirror, audited and unrestricted sessions
forward no key unless `HULL_COBALT_ENV_VARS=GEMINI_API_KEY` lists it. On Windows set
`$env:GEMINI_API_KEY` before launching for the saved `gemini` method, or sign in
inside `agy` for `account`.

Setup smoke checks the `agy` executable and that `HULL_COBALT_CONFIG_DIR`
names a writable configuration directory (`/hull-home/.gemini`) in the
session.
