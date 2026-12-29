<!-- setup-notes: intro -->
Rovo Dev setup uses the product's single `account` method with the
`rovodev-account` profile and the `HULL_OPAL_YOLO` approval preference. See
[Rovo Dev notes](rovo-dev.md) for command dispatch, provider destinations and
image details.

<!-- setup-notes: preparation -->
Basic setup selects `provider` and the `account` method (`hull-opal auth login`,
which runs `acli rovodev auth login`) with the protected `rovodev-account`
profile, whose exact destinations are `as.atlassian.com:443`,
`api.atlassian.com:443`, `api.statsig.com:443`, `mcp.atlassian.com:443` and
`acli.atlassian.com:443` (the Rovo Dev plugin download). Setup never asks for
credentials and does not perform real-account checks. Basic setup enables
`HULL_OPAL_YOLO`, which adds `--yolo` to ordinary `run` sessions;
`--hull-advanced-setup` chooses the network, state, workspace, paths, Podman
endpoint, approval preference, CA, lifetime and maintenance, and reruns propose
saved choices.

Shared state uses `~/.rovodev` on native Linux (override with
`HULL_OPAL_CONFIG_DIR`) and `.config/acli` as a private additional shared
directory. On desktop the shared default is `hull-opal/config` under the
verified host sandbox root and isolated state is `hull-opal/state`. Both shared
directories must be private.

Global skills are mounted read-only at `/hull-home/.agents` only with exact
`HULL_OPAL_AGENTS_DIR=1` (native Linux `~/.agents`; desktop
`~/.config/hull/shared/.agents`). A missing or inaccessible directory stops the
launch before engine queries, and the launcher never creates it. Repository
`.agents/skills` remain available through the workspace.

The protected egress runtime state is `~/.local/state/hull-opal-egress`.

<!-- setup-notes: readiness -->
For provider mode (`rovodev-account`), setup offers optional login assistance
through the activated wrapper (`hull-opal auth login`, which runs
`acli rovodev auth login`) after the sandbox smoke passes. Setup never prompts
for or stores credentials itself; postponing, cancelling or failing login
leaves the sandbox ready and reports authentication pending. On Windows run
`hull-opal.ps1 auth login` (or the managed command) before the first provider
session. Real-account Rovo Dev checks remain separately authorized operator
verification, and setup makes no model request.

Completion reports authentication complete after the login session exits
normally, authentication pending when login is postponed, cancelled or fails,
and authentication not applicable for `offline` or `mirror` mode.
