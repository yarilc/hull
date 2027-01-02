# product-assembly Specification

## Purpose

Define every Hull product in the monorepo `hull` as data under `products/<name>/`, and assemble any product deterministically into a complete, runnable tree from that definition and the shared root components, so that one repository can build, check and package each product without product-specific code.

## Requirements

### Requirement: Product definitions under products/
The monorepo SHALL define each product in `products/<name>/`, where `<name>` is the profile's `name`. A definition SHALL hold `agent/profile.json`, `agent/policies/default.json`, `agent/help.txt` and `Containerfile.agent`, and otherwise only optional `agent/readme-notes.md`, `agent/setup-notes.md` and `agent/hooks.sh`, guides in `docs/` and its `install.files`. Assembly SHALL refuse other files, symbolic links, missing required files and install paths that the tree takes from another source.

#### Scenario: Products are listed
- **WHEN** `python3 -I tools/assemble.py list` runs in the monorepo checkout `hull`
- **THEN** it prints the name of every product definition, one per line in sorted order, and the reference product `hull-core` is among them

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
- **AND** the generated `agent/launcher.sh` of every product passes ShellCheck at warning level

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

### Requirement: Assembled products stay isolated
An assembled product tree SHALL be produced only from its own definition and the family files of the repository root. It SHALL contain no file of another product's definition, and no file in it SHALL be generated or rendered from another definition's data. A change to one product's definition SHALL leave every other product's assembled tree unchanged.

#### Scenario: Two products assembled side by side
- **WHEN** two synthetic products whose notes name no other product are assembled from one checkout
- **THEN** neither tree holds a file of the other's definition, and no file in either tree contains the other product's identifiers

#### Scenario: Another definition changes
- **WHEN** one product's profile, notes, hooks or fragment changes
- **THEN** every other product's assembled tree stays byte-identical, with the same modes

#### Scenario: Seven real products assembled
- **WHEN** seven real products are assembled side by side
- **THEN** no tree holds a file of another definition
- **AND** another product's name, environment prefix or label namespace appears only in the family files, in `setup/family-paths.json` and in files rendered from the reference product's own notes

#### Scenario: Eight real products assembled
- **WHEN** the eight products of the monorepo are assembled side by side
- **THEN** no tree holds a file of another definition
- **AND** another product's name, environment prefix or label namespace appears only in the family files, in `setup/family-paths.json` and in files rendered from the reference product's own notes
### Requirement: Agent products are product definitions
`products/` SHALL define the reference product `hull-core` and the agent products `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-jasper`, `hull-opal`, `hull-quartz` and `hull-slate`. An agent definition SHALL hold its fixed session settings in the profile's `native.environment`, and only the hooks the core calls and their private helpers in `agent/hooks.sh`. It SHALL declare `agent_build_args` only to pass a build argument.

#### Scenario: Seven products are listed
- **WHEN** `python3 -I tools/assemble.py list` runs in a checkout holding the original seven product definitions
- **THEN** it prints those seven product names, one per line
- **AND** `python3 -I tools/assemble.py check` passes for every one of them

#### Scenario: Eight products are listed
- **WHEN** `python3 -I tools/assemble.py list` runs in the monorepo checkout `hull`
- **THEN** it prints `hull-amber`, `hull-cobalt`, `hull-core`, `hull-jade`, `hull-jasper`, `hull-opal`, `hull-quartz` and `hull-slate`, one per line
- **AND** `python3 -I tools/assemble.py check` passes for every one of them

#### Scenario: Build hook only for a build argument
- **WHEN** the agent definitions are checked
- **THEN** only `hull-quartz` defines `agent_build_args`, and it passes `PI_VERSION` from its `.version` and declares no build input, because the core hashes `network/revisions.py` and the install files

#### Scenario: Generated launcher part
- **WHEN** an agent product is assembled
- **THEN** its generated `agent/launcher.sh` holds the profile and policy data and the hooks of `agent/hooks.sh`, passes `bash -n`, and passes ShellCheck at warning level
### Requirement: Agent capability for each agent product
Each product other than the reference SHALL have one capability `agent-<name>` with its agent's rules and its own names for the `persistent-state` requirements. `container-launcher` "Offline is the default runtime mode", `runtime-image` "The runtime image starts Bash" and `network-egress` "Destination-binding acceptance evidence" SHALL apply only to the reference product. An agent product SHALL follow its capability's entrypoint and evidence rules and the default mode of `network-egress`.

#### Scenario: Default mode of an agent product
- **WHEN** an agent product whose profile declares authentication methods launches with its network variable unset or empty
- **THEN** it selects `provider`, as `network-egress` states for profiles with methods, and not `offline`

#### Scenario: Agent image entrypoint
- **WHEN** a container starts from an agent product's runtime image
- **THEN** its entrypoint is the one its `agent-<name>` capability names, and the image holds that agent's CLI

### Requirement: Product image fragments
`Containerfile.base` SHALL hold only the steps every product needs. A product's `Containerfile.agent` SHALL add, after the base step, every package, download and setting that only its product needs. An agent fragment SHALL NOT repeat a setting that the base or the shared core already applies, such as nano's history setting or `EDITOR` and `VISUAL`, which the core sets at session start.

#### Scenario: Package that one product needs
- **WHEN** `hull-quartz` needs `fd-find`
- **THEN** its fragment installs it in its own step over the base's verified HTTPS sources, and `Containerfile.base` and the reference image stay unchanged

#### Scenario: Dependency the base already provides
- **WHEN** `hull-cobalt` requires `gzip`, `libc6`, `libgcc-s1`, `libstdc++6` and `openssl`, which the base step installs or keeps
- **THEN** its fragment checks them offline with `dpkg-query` and runs no package installation

#### Scenario: Runtime dependency that one product needs
- **WHEN** `hull-jasper` requires standalone CPython 3.14 for `mistral-vibe`
- **THEN** its fragment downloads and verifies standalone CPython 3.14 in its own step, and `Containerfile.base` and every other product image stay unchanged

#### Scenario: Composed recipes keep the base text
- **WHEN** the eight products are assembled
- **THEN** each composed `Containerfile` holds the unchanged text of `Containerfile.base`, and no fragment holds `FROM`, a parser directive or a write to `/etc/nanorc`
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
The root `README.md` SHALL introduce Hull as eight products (`hull-core` plus the seven agent products) and list every product that `tools/assemble.py list` prints, with its display name, its harness and its two archive names. It SHALL tell the operator to download only the archives of the products they use, link the eleven toolchain kits, and give the contributor commands that list, check and assemble products. A test SHALL fail when the page misses a product or a kit.

#### Scenario: Operator chooses a product
- **WHEN** an operator reads the landing page to install the Codex product
- **THEN** it names `hull-jade-vX.Y.Z.tar.gz` and `hull-jade-vX.Y.Z.zip` from the family release, and points to the setup guide inside the extracted archive

#### Scenario: Product missing from the page
- **WHEN** a product definition is added and the landing page does not list it
- **THEN** the landing page test fails naming the product

#### Scenario: Kit list
- **WHEN** the landing page test runs
- **THEN** it checks that the page links each of the eleven toolchain kits that `docs/propagation.md` lists

#### Scenario: Landing page links to product guides resolve cleanly
- **WHEN** the root `README.md` links to `products/<name>/docs/<guide>.md`
- **THEN** each linked guide exists in the monorepo and every local link inside it resolves cleanly in the monorepo checkout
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
`tools/product-tests.py` SHALL assemble each selected product, including the reference, into a private test tree with generic tests and its own `tests/products/<name>/` cases. Modules SHALL read that tree as their checkout. `--product all` SHALL select every product. A runner mode SHALL use that product's resolved images and stop before assembly when a required image is missing, printing its `product-tests.py --build` command.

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
- **THEN** the tool stops before assembly and prints `python3 -I tools/product-tests.py --product <name> --build`, preserving non-default image overrides

#### Scenario: Prepared tree for a host script
- **WHEN** `python3 -I tools/product-tests.py --product hull-amber --prepare <dir>` runs with an empty `<dir>`
- **THEN** the tool writes `hull-amber`'s test tree there and runs nothing

#### Scenario: Runner staging on a host with restricted mount paths or SELinux
- **WHEN** a product runner mode is requested from a temporary or container-inaccessible checkout
- **THEN** the runner uses a private disposable native test tree at a container-accessible path outside reserved IPC hierarchies
- **AND** explicit test temporary storage is honored for assembly, disposable runner resources are removed, and operator paths and security policies are preserved
### Requirement: Validation records index
`docs/validation/README.md` SHALL state the record policy and index the records: the release records `docs/validation/vX.Y.md` and the archived records under `docs/validation/archive/`. Every product SHALL link it wherever its documents link the validation record. The records are maintainer material of the monorepo, outside `products/` and every archive.

#### Scenario: Product links the index
- **WHEN** `hull-cobalt` is assembled
- **THEN** its README's validation link, its rendered guides and its product guides name `docs/validation/README.md`, which packaging turns into a source link

#### Scenario: History before the cutover
- **WHEN** a maintainer looks for a record of `hull-jade` from before the cutover
- **THEN** the index links `docs/validation/archive/hull-jade.md`

### Requirement: Product guide links resolve in monorepo and assembled trees
Local Markdown links in `products/<name>/docs/*.md` SHALL resolve directly in the monorepo checkout. During assembly into `docs/<guide>.md`, `tools/assemble.py` SHALL rewrite monorepo links under `../../../docs/templates/<stem>.md.tmpl` (for rendered guides) to `<stem>.md` and `../../../docs/<path>` to `<path>`, preserving fragments outside code blocks and spans. Static product tests SHALL check local links in `README.md`, monorepo product guides, and every assembled `docs/*.md`.

#### Scenario: Monorepo product guide links to rendered and shared guides
- **WHEN** `products/hull-cobalt/docs/antigravity.md` links `../../../docs/templates/setup.md.tmpl#windows-with-podman-machine` and `../../../docs/validation/README.md`
- **THEN** both paths exist in the monorepo checkout
- **AND** after assembly, `docs/antigravity.md` links `setup.md#windows-with-podman-machine` (with a valid heading in assembled `docs/setup.md`) and `validation/README.md` (which release packaging turns into a commit-pinned source URL)

#### Scenario: Code examples are not rewritten
- **WHEN** a product guide contains `../../../docs/templates/setup.md.tmpl` inside a fenced code block or inline code span
- **THEN** assembly leaves that code text unchanged

#### Scenario: Broken link fails static product tests
- **WHEN** monorepo `README.md`, a monorepo product guide, or an assembled product document links a missing target or missing heading anchor
- **THEN** the static product test suite fails naming the document and the broken link

### Requirement: Explicit preparation of all product test images
`--product <name|all> --build` SHALL build the runtime, session engine and guard toolchain for every selected product. It SHALL honor nonempty product image overrides and `HULL_GUARD_TOOLCHAIN`, use the pinned recipes, preserve layer-cache reuse and return nonzero on any failed preparation. Runtime builds SHALL use the product wrapper under maintenance.

#### Scenario: One preparation command
- **WHEN** `python3 -I tools/product-tests.py --product hull-jade --build` succeeds
- **THEN** `localhost/hull-jade:latest`, `localhost/hull-jade-engine:latest` and `localhost/hull-jade-guard-toolchain:development` are available

#### Scenario: Overrides and all products
- **WHEN** `--product all --build` runs with non-default image overrides
- **THEN** every selected product is prepared at its resolved names, shared layers remain cacheable, and a shared toolchain override is usable by every selected product

#### Scenario: Build failure
- **WHEN** any runtime or auxiliary image preparation fails
- **THEN** the command identifies the failed product and image role and exits nonzero, while attempting preparation of the remaining products

### Requirement: Pinned bases and opted-in build CA
Explicit test-image preparation SHALL acquire only absent exact pinned bases, validate native images and build with `--pull=never`. Opted-in host CA trust SHALL use a private staged `build-ca` secret for package-fetching recipes, with cleanup on success and failure. With trust disabled, preparation SHALL pass no host CA secret.

#### Scenario: Cold image store
- **WHEN** an exact pinned auxiliary base is absent during `--build`
- **THEN** preparation acquires that exact base before building and propagates an acquisition failure

#### Scenario: CA selection
- **WHEN** a product enables host CA trust and selects a readable custom bundle
- **THEN** runtime and guard toolchain package fetches use that bundle as a build secret and the operator's bundle is preserved

### Requirement: Mode prerequisites checked before assembly
A runner mode SHALL check every required image for every selected product before assembly or execution, without preparing images. All modes require the runtime. `runtime`, `network` and `qualification` also require engine and toolchain. `guard` and `guard-idle` also require toolchain. Other modes require only runtime. Missing-image output SHALL name every missing image and give one shell-safe preparation command per affected product with its image overrides.

#### Scenario: Missing auxiliary images
- **WHEN** the runtime exists but engine and toolchain are absent for `--mode runtime`
- **THEN** both missing names and the single product preparation command are printed, no tree is assembled and no test runs

#### Scenario: Mode requiring only runtime
- **WHEN** `--mode wrapper` runs with a runtime image present and auxiliary images absent
- **THEN** the prerequisite check permits the runner

#### Scenario: All products checked
- **WHEN** multiple products lack different prerequisites in `--product all --mode network`
- **THEN** the diagnostic includes every missing prerequisite for every product before any product tree is assembled

### Requirement: Test runner receives image overrides
`tests/run-runtime.sh` SHALL pass a nonempty product engine image override into the runner container. It SHALL pass the resolved guard toolchain selection in every mode that consumes it, including `runtime`, `qualification` and `network`. Guard modes SHALL retain immutable toolchain identity resolution and their existing opt-in flags.

#### Scenario: Runtime and network overrides
- **WHEN** engine and toolchain overrides select prepared images for runtime or network tests
- **THEN** the runner container receives both overrides and its shared and product-specific cases use those images

#### Scenario: Guard idle mode
- **WHEN** `guard-idle` runs with a toolchain override
- **THEN** the runner receives the inspected toolchain identity, `HULL_GUARD_TESTS=1` and `HULL_IDLE_TESTS=1`
