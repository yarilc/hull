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
`--hull-advanced-setup` chooses the network (`offline`, `mirror`, `audited`,
`provider` or `unrestricted`), state, workspace, paths, Podman endpoint,
approval preference, CA, lifetime and maintenance, and reruns propose saved
choices.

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
For `provider`, `audited` and `unrestricted` modes (`rovodev-account`), setup
prints the next authentication action; only `--hull-advanced-setup` offers
optional login through the activated wrapper (`hull-opal auth login`, which runs
`acli rovodev auth login`) after the sandbox smoke passes. Setup never prompts
for or stores credentials itself; postponing, cancelling or failing login leaves
the sandbox ready and reports authentication pending. On Windows run
`hull-opal.ps1 auth login` (or the managed command) before the first session that
needs the account. Real-account checks of the pre-monorepo wrapper passed on
2026-12-23; checks of the assembled product remain operator follow-up, and setup
makes no model request.

Completion reports `Authentication: verified (Rovo Dev account login succeeded;
no model request tested)` after the login command exits normally,
`Authentication: pending` when login is postponed, cancelled or fails, and
`Authentication: not applicable` for `offline` or `mirror` mode. "Verified" records only the login command's exit status, not a model request or
assembled-product operator verification.
