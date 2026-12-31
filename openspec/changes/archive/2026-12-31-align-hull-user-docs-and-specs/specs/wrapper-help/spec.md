# Spec Delta

## MODIFIED Requirements

### Requirement: Grouped common help
`--hull-help` SHALL list every `--hull-*` option the core accepts, grouped under session options, installation, management commands and information. Each management command (`--hull-toolchain`, `--hull-mirror`, `--hull-acl`, `--hull-local`, `--hull-netlog`, `--hull-cache`) SHALL have a one-line purpose and a pointer to its detailed help. The environment section, setup guidance and security notes SHALL follow the option groups.

#### Scenario: Operator looks for management commands
- **WHEN** the operator runs `--hull-help`
- **THEN** the output has a management commands group stating once that these commands must be the first argument
- **AND** it lists `--hull-toolchain`, `--hull-mirror`, `--hull-acl`, `--hull-local`, `--hull-netlog` and `--hull-cache`, each with its purpose and the line `details: --hull-<command> help`

#### Scenario: Every option is listed
- **WHEN** the core accepts a `--hull-*` option for operators
- **THEN** `--hull-help` lists it in exactly one group

#### Scenario: Existing content is kept
- **WHEN** the operator runs `--hull-help`
- **THEN** the output still lists the common environment variables with their defaults (including `<P>_NETWORK_RUNTIME_DIR`, `<P>_EGRESS_IMAGE` and `<P>_ENGINE_IMAGE` on every product), the agent-specific help after them, the setup guidance and the security notes

### Requirement: Single rendered help source
Help text SHALL be rendered per product from shared templates and the product's profile and static agent help text, and every entry SHALL print the rendered text unchanged. Rendered help SHALL be part of the assembled tree and installation inputs. Checking an assembled tree SHALL fail when its rendered help differs from what its templates and profile produce; the monorepo check SHALL render every product in memory.

#### Scenario: Same text on every platform
- **WHEN** `--hull-help` or `--hull-acl help` runs from the Linux, macOS and Windows entries of the same product tree
- **THEN** the common part of the output is the same text

#### Scenario: Installed copy serves help
- **WHEN** help runs from an installed release or an installed Mac or Windows copy without the checkout
- **THEN** it prints the rendered help of that release or copy

#### Scenario: Stale rendered help
- **WHEN** a template, the profile or the agent help text changes relative to an assembled product tree's `help/*.txt` files
- **THEN** `tools/render_docs.py --target <dir> --check` fails and names the stale file
