# Spec Delta

## ADDED Requirements

### Requirement: Repository root holds no product copy
The monorepo root SHALL hold no product: no entry script, `agent/`, `help/`, `Containerfile`, `.containerignore` or rendered guide such as `docs/setup.md`. A product SHALL exist only as its definition and the shared files, assembled on demand. `tools/assemble.py check` SHALL validate and assemble every definition in memory, and SHALL fail naming any root product path that appears.

#### Scenario: Clean monorepo
- **WHEN** `python3 -I tools/assemble.py check` runs in the monorepo
- **THEN** it validates and assembles every product in memory, writes nothing and exits zero

#### Scenario: Root product file reintroduced
- **WHEN** `hull-core.sh` or `agent/profile.json` is added at the root
- **THEN** `check` exits nonzero naming the path

#### Scenario: No synchronization command
- **WHEN** a maintainer runs `python3 -I tools/assemble.py sync-root`
- **THEN** the assembler names the command as unknown and exits nonzero

### Requirement: Monorepo landing page
The root `README.md` SHALL introduce Hull and list every product that `tools/assemble.py list` prints, with its display name, its harness and its two archive names. It SHALL tell the operator to download only the archives of the products they use, link the eleven toolchain kits, and give the contributor commands that list, check and assemble products. A test SHALL fail when the page misses a product or a kit.

#### Scenario: Operator chooses a product
- **WHEN** an operator reads the landing page to install the Codex product
- **THEN** it names `hull-jade-vX.Y.Z.tar.gz` and `hull-jade-vX.Y.Z.zip` from the family release, and points to the setup guide inside the extracted archive

#### Scenario: Product missing from the page
- **WHEN** a product definition is added and the landing page does not list it
- **THEN** the landing page test fails naming the product

#### Scenario: Kit list
- **WHEN** the landing page test runs
- **THEN** it checks that the page links each of the eleven toolchain kits that `docs/propagation.md` lists

### Requirement: Templates render without unresolved placeholders
Rendering SHALL fail, before writing any file, on an unknown or unresolved `{{...}}` placeholder in a template, naming the placeholder and the template. Raw templates SHALL hold no agent identifier.

#### Scenario: Unresolved placeholder
- **WHEN** a template under `docs/templates/` contains an unknown or unexpanded `{{...}}` token
- **THEN** rendering fails naming the placeholder and the template, and writes nothing

#### Scenario: Neutral templates
- **WHEN** the shared identifier scan reads `docs/templates/`
- **THEN** it finds no product's identifiers

### Requirement: Setup guide rendered for every product
Each product's `docs/setup.md` SHALL be rendered from `docs/templates/setup.md.tmpl`, from sections derived from its profile, and from the optional `intro`, `preparation` and `readiness` slots of `agent/setup-notes.md`. Rendering SHALL refuse text outside a slot, an unknown or repeated slot and an unresolved placeholder. `tools/render_docs.py --check` SHALL render every product's documents in memory and write nothing.

#### Scenario: Every product renders
- **WHEN** `python3 -I tools/render_docs.py --check` runs in the monorepo
- **THEN** it renders the documents of every product in memory, writes nothing, and exits nonzero naming the product and the file of any failure

#### Scenario: Profile decides the product facts
- **WHEN** the guide renders for a profile with authentication methods and an approval bypass variable, and for one without them
- **THEN** each guide states its own default network mode, its methods or the absence of methods, and its own bypass variable or the absence of a bypass

#### Scenario: Reference guide keeps its sections
- **WHEN** the guide renders for the reference product
- **THEN** its setup sections come from its profile as for every other product: `offline` by default, no authentication method, no approval bypass and a smoke check of its `bash` command

#### Scenario: Agent facts come from the notes
- **WHEN** an agent product's guide renders
- **THEN** its sign-in commands, provider selection and other facts that the profile does not hold come from its `agent/setup-notes.md` slots

#### Scenario: Notes outside a slot
- **WHEN** `agent/setup-notes.md` holds text before its first slot marker, an unknown slot or the same slot twice
- **THEN** rendering fails naming the file and the slot, and writes nothing

### Requirement: Every product is tested in its product test tree
`tools/product-tests.py` SHALL assemble each selected product, the reference included, into a private test tree. It SHALL add the generic end-to-end modules and the product's own cases from `tests/products/<name>/`, and run them there, so that every module reads the tree as its checkout. `--product all` SHALL select every product. A runner mode SHALL use the product's own image, and SHALL stop naming the build command when the image is missing.

#### Scenario: Host suites of one product
- **WHEN** `python3 -I tools/product-tests.py --product hull-jade` runs
- **THEN** the generic `test_wrapper`, `test_setup_wrapper` and `test_image_pins` modules and `hull-jade`'s own `*_agent.py` cases run against the assembled `hull-jade` tree, and the tool exits nonzero if any of them fails

#### Scenario: Reference product
- **WHEN** `python3 -I tools/product-tests.py --product hull-core` runs
- **THEN** the generic modules run against the assembled `hull-core` tree

#### Scenario: Product cases outside the default run
- **WHEN** `python3 -B tools/parallel_tests.py` runs in the monorepo
- **THEN** it runs no module of `tests/products/`, which runs only in its product's test tree

#### Scenario: Unknown product
- **WHEN** `--product` names no product of `products/`
- **THEN** the tool exits nonzero before assembling anything, naming the product

#### Scenario: Runner mode without the product image
- **WHEN** a runner mode is requested for a product whose image is not built
- **THEN** the tool stops before running tests and prints the product's `--hull-build` command

#### Scenario: Prepared tree for a host script
- **WHEN** `python3 -I tools/product-tests.py --product hull-amber --prepare <dir>` runs with an empty `<dir>`
- **THEN** the tool writes `hull-amber`'s test tree there and runs nothing

### Requirement: Validation records index
`docs/validation/README.md` SHALL state the record policy and index the records: the release records `docs/validation/vX.Y.md` and the archived records under `docs/validation/archive/`. Every product SHALL link it wherever its documents link the validation record. The records are maintainer material of the monorepo, outside `products/` and every archive.

#### Scenario: Product links the index
- **WHEN** `hull-cobalt` is assembled
- **THEN** its README's validation link, its rendered guides and its product guides name `docs/validation/README.md`, which packaging turns into a source link

#### Scenario: History before the cutover
- **WHEN** a maintainer looks for a record of `hull-jade` from before the cutover
- **THEN** the index links `docs/validation/archive/hull-jade.md`

## MODIFIED Requirements

### Requirement: Deterministic product assembly
The assembler SHALL write a complete product tree into an absent or empty destination. The tree SHALL hold `<name>.sh` and `<name>.ps1` from the shared `entry/hull.sh` and `entry/hull.ps1`, the family files `VERSION`, `LICENSE`, `CHANGELOG.md`, `docs/network-contract.md`, `launcher/`, `network/` and `setup/`, the definition's files, and the composed, generated and rendered files. The same inputs SHALL give identical paths, bytes and modes: `0755` for scripts and executables, `0644` otherwise.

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

#### Scenario: Entry scripts of two products
- **WHEN** `hull-amber` and `hull-jade` are assembled
- **THEN** `hull-amber.sh` and `hull-jade.sh` are byte-identical to `entry/hull.sh`, and both `.ps1` entries are byte-identical to `entry/hull.ps1`

### Requirement: Generated agent launcher part
A product's `agent/launcher.sh` SHALL be generated from its profile, default policy and optional `agent/hooks.sh`: fixed header comments with the ShellCheck directive, one assignment per `AGENT_*` value in a fixed order with deterministic quoting, then the hook file without its directive line. The hook file SHALL start with that directive. Sourced alone in an empty Bash environment, it SHALL print nothing, define only functions and lower-case variables, and change no other variable.

#### Scenario: Generated part matches its profile
- **WHEN** the launcher part of any product is generated
- **THEN** the alignment comparison with its profile and default policy passes, including the fixed settings of `native.environment`, and `bash -n` accepts the part
- **AND** the generated `agent/launcher.sh` of every product passes ShellCheck at warning level

#### Scenario: Hook file outside its contract
- **WHEN** `agent/hooks.sh` lacks the directive line, assigns, exports or unsets an `AGENT_*` value or another upper-case variable, including one that Bash already sets such as `PATH`, `IFS`, `LC_ALL` or `OPTIND`, prints output, defines `agent_help` or an `agent_` function that is not a documented hook
- **THEN** generation fails, naming the file and the rule

#### Scenario: Generation is deterministic
- **WHEN** a launcher part is generated twice from unchanged inputs
- **THEN** both outputs are byte-identical

## REMOVED Requirements

### Requirement: Setup guide rendered for products
**Reason**: The root holds no reference copy, and no sibling wrapper is rendered.
**Migration**: "Setup guide rendered for every product".

### Requirement: Root product stays consistent with its definition
**Reason**: The root product copy and `sync-root` are removed.
**Migration**: "Repository root holds no product copy".

### Requirement: Products are tested in product test trees
**Reason**: The reference product gets a test tree like every other product.
**Migration**: "Every product is tested in its product test tree".

### Requirement: Per-product validation records
**Reason**: The records are archived under `docs/validation/archive/`, and every product links one index.
**Migration**: "Validation records index".
