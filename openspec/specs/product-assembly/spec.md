# product-assembly Specification

## Purpose

Define every Hull product in `hull-core` as data under `products/<name>/`, and
assemble any product deterministically into a complete, runnable tree from
that definition and the shared root components, so that one repository can
build, check and package each product without product-specific code.

## Requirements

### Requirement: Product definitions under products/
`hull-core` SHALL define each product in `products/<name>/`, where `<name>` is the profile's `name`. A definition SHALL hold `agent/profile.json`, `agent/policies/default.json`, `agent/help.txt` and `Containerfile.agent`, and otherwise only optional `agent/readme-notes.md`, `agent/setup-notes.md` and `agent/hooks.sh`, guides in `docs/` and its `install.files`. Assembly SHALL refuse other files, symbolic links, missing required files and install paths that the tree takes from another source.

#### Scenario: Products are listed
- **WHEN** `python3 -I tools/assemble.py list` runs in `hull-core`
- **THEN** it prints the name of every product definition, one per line in sorted order, and `hull-core` is among them

#### Scenario: Definition outside its layout
- **WHEN** a definition holds an unlisted file or a symbolic link, lacks `Containerfile.agent` or an `install.files` path, or its directory name differs from its profile's `name`
- **THEN** assembling or checking that product fails, names the product and the path, and writes nothing

#### Scenario: Install file collides with an assembled path
- **WHEN** a profile's `install.files` names a path that equals or lies under `launcher/`, `network/`, `setup/`, `agent/`, `docs/` or `help/`, or equals `VERSION`, `LICENSE`, `CHANGELOG.md`, `<name>.sh`, `<name>.ps1`, `Containerfile`, `.containerignore` or `README.md`, for example `launcher/core.sh`, `launcher/windows/core.ps1`, `<name>.ps1` or `help/main.txt`
- **THEN** assembling or checking that product fails, names the product and the path, and writes nothing

#### Scenario: Product guide with a reserved name
- **WHEN** a definition's `docs/` holds a guide named like a rendered guide or a family document, such as `docs/setup.md` or `docs/network-contract.md`
- **THEN** assembly fails and names the guide

### Requirement: Deterministic product assembly
The assembler SHALL write a complete product tree into an absent or empty destination. The tree SHALL hold `<name>.sh` and `<name>.ps1`, the family files `VERSION`, `LICENSE`, `CHANGELOG.md`, `docs/network-contract.md`, `launcher/`, `network/` and `setup/` from the repository root, the definition's files, and the composed, generated and rendered files. The same inputs SHALL give identical paths, bytes and modes, which are `0755` for scripts and executables and `0644` otherwise.

#### Scenario: Assembled product starts offline from any directory
- **WHEN** `python3 -I tools/assemble.py build hull-core --output <dir>` writes into an empty directory outside the repository
- **THEN** `<dir>/hull-core/` holds every path that its own `setup/common.py --manifest` lists
- **AND** `bash ./hull-core.sh --hull-version` run there prints `hull-core` and the version in `VERSION`, and `--hull-help` prints `help/main.txt`, without network access, Podman or an installation

#### Scenario: Assembly is reproducible
- **WHEN** the same product is assembled twice from unchanged inputs into two destinations
- **THEN** both trees hold the same paths with identical bytes and modes

#### Scenario: Unsafe destination
- **WHEN** the destination exists and is not empty, equals or contains the repository root, or lies inside one of the assembly's source directories
- **THEN** the assembler refuses it before writing anything

### Requirement: Composed runtime image recipe
A product's `Containerfile` SHALL consist of generated comment lines, then `Containerfile.base`, then the product's `Containerfile.agent`. The base SHALL hold the only `FROM`, the shared `ENV` and the shared Debian package `RUN` step. A fragment SHALL hold no `FROM` and no parser directive. Every product SHALL reach the end of the base through the same instructions, so that a host's build cache can reuse the base layers between products.

#### Scenario: Products share the base text
- **WHEN** the recipes of two products are composed
- **THEN** each recipe holds `Containerfile.base` byte for byte before its first product instruction
- **AND** every product `ARG`, `ENV`, `SHELL`, `LABEL`, `RUN`, `COPY`, `WORKDIR` and `ENTRYPOINT` follows the base `RUN` step

#### Scenario: Fragment outside its contract
- **WHEN** a `Containerfile.agent` holds a `FROM` instruction, a parser directive such as `# syntax=`, or a carriage return
- **THEN** composition fails, naming the product and the offending line

#### Scenario: Base layers reused between products
- **WHEN** the composed recipes of two products are built one after the other on one engine from an unchanged base
- **THEN** the second build reuses the layers of the first through the base `RUN` step, and the two images report the same layer digests up to that step

### Requirement: Generated agent launcher part
A product's `agent/launcher.sh` SHALL be generated from its profile, default policy and optional `agent/hooks.sh`: fixed header comments with the ShellCheck directive, one assignment per `AGENT_*` value in a fixed order with deterministic quoting, then the hook file without its directive line. The hook file SHALL start with that directive. Sourced alone in an empty Bash environment, it SHALL print nothing, define only functions and lower-case variables, and change no other variable.

#### Scenario: Generated part matches its profile
- **WHEN** the launcher part of any product is generated
- **THEN** the alignment comparison with its profile and default policy passes, including the fixed settings of `native.environment`, and `bash -n` accepts the part
- **AND** the generated root `agent/launcher.sh` passes ShellCheck at warning level

#### Scenario: Hook file outside its contract
- **WHEN** `agent/hooks.sh` lacks the directive line, assigns, exports or unsets an `AGENT_*` value or another upper-case variable, including one that Bash already sets such as `PATH`, `IFS`, `LC_ALL` or `OPTIND`, prints output, defines `agent_help` or an `agent_` function that is not a documented hook
- **THEN** generation fails, naming the file and the rule

#### Scenario: Generation is deterministic
- **WHEN** a launcher part is generated twice from unchanged inputs
- **THEN** both outputs are byte-identical

### Requirement: Generated build context filter
A product's `.containerignore` SHALL be generated to exclude every path, then admit only `Containerfile`, `.containerignore`, `network/relay.py`, `network/mux.py`, `network/revisions.py`, the build secret files that remote Podman clients place in the context, and each path of the profile's `install.files`, in that order.

#### Scenario: Install file admitted
- **WHEN** a product's profile names `container-entrypoint.sh` in `install.files`
- **THEN** its generated `.containerignore` admits that file after the shared inputs, and no other product's filter admits it

#### Scenario: Shared inputs only
- **WHEN** a product's profile names no install file
- **THEN** its generated `.containerignore` admits only the shared build inputs and the build secret files

### Requirement: Setup guide rendered for products
Each product's `docs/setup.md` SHALL be rendered from `docs/templates/setup.md.tmpl`, sections derived from its profile (fixed reference sections for the reference product while the root holds its copy) and the optional `intro`, `preparation` and `readiness` slots of `agent/setup-notes.md`. Rendering SHALL refuse text outside a slot, an unknown or repeated slot and an unresolved placeholder. It SHALL run only for the reference checkout and assembled products, never for a sibling wrapper.

#### Scenario: Reference guide matches its template
- **WHEN** `python3 -I tools/render_docs.py --check` runs in `hull-core`
- **THEN** it also compares `docs/setup.md` with its rendered output and exits nonzero naming the file when they differ

#### Scenario: Profile decides the product facts
- **WHEN** the guide renders for a non-reference profile with authentication methods and an approval bypass variable, and for one without them
- **THEN** each guide states its own default network mode, its methods or the absence of methods, and its own bypass variable or the absence of a bypass

#### Scenario: Reference guide keeps its sections
- **WHEN** the guide renders for the reference product while the repository root holds its copy
- **THEN** its setup sections are the fixed reference text, whatever methods or bypass variable its profile declares, and the rest of the guide comes from the template and its notes

#### Scenario: Sibling wrapper guide untouched
- **WHEN** `tools/render_docs.py --target <wrapper checkout>` runs with or without `--check`, or `tools/propagate.py` renders documentation for a wrapper checkout
- **THEN** the wrapper's `docs/setup.md` is neither written nor reported as stale

#### Scenario: Notes outside a slot
- **WHEN** `agent/setup-notes.md` holds text before its first slot marker, an unknown slot or the same slot twice
- **THEN** rendering fails naming the file and the slot, and writes nothing

### Requirement: Root product stays consistent with its definition
While the repository root also holds a runnable product, every file of that product's assembled tree SHALL equal the root file of the same path in bytes and normalized mode, and the root copies of its readme and setup notes SHALL equal the definition's. `tools/assemble.py check` SHALL validate every definition and fail naming each differing root path and the `sync-root` command. `sync-root` SHALL rewrite only differing root files.

#### Scenario: Consistent checkout
- **WHEN** `python3 -I tools/assemble.py check` runs in a `hull-core` checkout whose root matches `products/hull-core/`
- **THEN** it validates and assembles every product in memory and exits zero

#### Scenario: Root file edited without its definition
- **WHEN** the root `agent/profile.json`, `Containerfile` or `agent/launcher.sh` differs from what `products/hull-core/` produces
- **THEN** `check` exits nonzero, naming each differing path and `python3 -I tools/assemble.py sync-root`

#### Scenario: Definition changed and synchronized
- **WHEN** a file of `products/hull-core/` changes and `sync-root` runs
- **THEN** only the root files that differ are rewritten, and `check` then exits zero

### Requirement: Assembled products stay isolated
An assembled product tree SHALL be produced only from its own definition and the family files of the repository root. It SHALL contain no file of another product's definition, and no file in it SHALL be generated or rendered from another definition's data. A change to one product's definition SHALL leave every other product's assembled tree unchanged.

#### Scenario: Two products assembled side by side
- **WHEN** two synthetic products whose notes name no other product are assembled from one checkout
- **THEN** neither tree holds a file of the other's definition, and no file in either tree contains the other product's identifiers

#### Scenario: Another definition changes
- **WHEN** one product's profile, notes, hooks or fragment changes
- **THEN** every other product's assembled tree stays byte-identical, with the same modes
