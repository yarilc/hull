## MODIFIED Requirements

### Requirement: Management command help
`--hull-toolchain`, `--hull-mirror`, `--hull-acl`, `--hull-local`, `--hull-netlog` and `--hull-cache` SHALL print their detailed help and exit with status 0 when the only argument after them is `help` or `--help`. The detailed help SHALL state the command's purpose, the files or directories it reads or writes, every subcommand or option with its arguments, at least one example and the related guide.

#### Scenario: Toolchain help
- **WHEN** the operator runs `--hull-toolchain help`
- **THEN** the output describes `add <recipe.json>`, `check <recipe.json>`, `list`, `remove <name>`, `verify [<name>]`, `restore [<name>]` and `help`, names the toolchain library location and `<P>_TOOLCHAINS_DIR`, gives examples and points to `docs/toolchains.md`
- **AND** the status is 0

#### Scenario: Equivalent forms
- **WHEN** the operator runs `--hull-mirror --help`
- **THEN** the output is the same as for `--hull-mirror help`

#### Scenario: Help of every management command
- **WHEN** the operator runs `help` after `--hull-mirror`, `--hull-acl`, `--hull-netlog` or `--hull-cache`
- **THEN** the output describes, respectively, the mirror subcommands and the mirror guide, the ACL subcommands with the accepted rule forms and the project they act on, the `--follow`, `--denied`, `--summary`, `--session <n>` and `--json` options with the retained logs, and the `list`/`prune` subcommands with explicit targets, `--older-than`, `--dry-run`, `--json`, and managed guest storage locations

#### Scenario: Traffic summary help
- **WHEN** the operator runs `--hull-netlog help`
- **THEN** the output describes `--summary`: its groups, how a tunnel's opening and closing records count once, the totals line, the truncation notice, and that it cannot be combined with `--follow` or `--denied`
- **AND** it states that `mirror`, `audited` and `provider` sessions record traffic and that `offline` and `unrestricted` sessions record none

#### Scenario: Local endpoint help
- **WHEN** the operator runs `--hull-local help`
- **THEN** the output describes `add <http|https>://<host>:<port>`, `list`, `remove <id>` and `help`, the accepted endpoint forms, the local address class, the store locations, the modes that use the endpoints, the risk disclosure and `TRUST_HOST_CA`, with examples
- **AND** the status is 0

#### Scenario: Help with extra arguments
- **WHEN** the operator runs `--hull-acl help list`
- **THEN** the command fails with its usage message and prints no detailed help

#### Scenario: Usage errors point to help
- **WHEN** a management command receives an unknown subcommand or a wrong number of arguments
- **THEN** its usage message mentions `help`
