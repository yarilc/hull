# Spec Delta

## ADDED Requirements

### Requirement: Agent products are product definitions
`products/` SHALL define the reference product `hull-core` and the agent products `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz` and `hull-slate`. An agent definition SHALL hold its fixed session settings in the profile's `native.environment`, and only the hooks the core calls and their private helpers in `agent/hooks.sh`. It SHALL declare `agent_build_args` only to pass a build argument.

#### Scenario: Seven products are listed
- **WHEN** `python3 -I tools/assemble.py list` runs in `hull-core`
- **THEN** it prints `hull-amber`, `hull-cobalt`, `hull-core`, `hull-jade`, `hull-opal`, `hull-quartz` and `hull-slate`, one per line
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

#### Scenario: Composed recipes keep the base text
- **WHEN** the seven products are assembled
- **THEN** each composed `Containerfile` holds the unchanged text of `Containerfile.base`, and no fragment holds `FROM`, a parser directive or a write to `/etc/nanorc`

### Requirement: Products are tested in product test trees
`tools/product-tests.py` SHALL assemble each selected agent product into a private test tree, add the generic end-to-end modules of `hull-core` and the product's own cases from `tests/products/<name>/`, and run them there, so that every module reads the tree as its checkout. The generic modules SHALL choose reference-only cases from profile facts, never from product names. A runner mode SHALL use the product's own image and SHALL stop naming the build command when the image is missing.

#### Scenario: Host suites of one product
- **WHEN** `python3 -I tools/product-tests.py --product hull-jade` runs
- **THEN** the generic `test_wrapper`, `test_setup_wrapper` and `test_image_pins` modules and `hull-jade`'s own `*_agent.py` cases run against the assembled `hull-jade` tree, and the tool exits nonzero if any of them fails

#### Scenario: Product cases outside the default run
- **WHEN** `python3 -B tools/parallel_tests.py` runs in `hull-core`
- **THEN** it runs no module of `tests/products/`, which runs only in its product's test tree

#### Scenario: Unknown or reference product
- **WHEN** `--product` names no product of `products/`, or names the reference product
- **THEN** the tool exits nonzero before assembling anything, naming the product, because the reference is tested by the ordinary run

#### Scenario: Runner mode without the product image
- **WHEN** a runner mode is requested for a product whose image is not built
- **THEN** the tool stops before running tests and prints the product's `--hull-build` command

### Requirement: Per-product validation records
`docs/validation/<name>.md` SHALL hold the validation history of each agent product. It is a maintainer record of `hull-core`, kept outside `products/` and every product archive. An assembled agent product SHALL link that record wherever its documents link the validation record. The reference product and wrapper checkouts SHALL keep linking `docs/validation.md`.

#### Scenario: Agent product links its record
- **WHEN** `hull-cobalt` is assembled
- **THEN** its README's validation link, its rendered guides and its product guides name `docs/validation/hull-cobalt.md`, which packaging turns into a source link

#### Scenario: Reference and wrapper renders unchanged
- **WHEN** the reference checkout or a wrapper checkout renders its documents
- **THEN** their validation links still name `docs/validation.md`

## MODIFIED Requirements

### Requirement: Setup guide rendered for products
Each product's `docs/setup.md` SHALL be rendered from `docs/templates/setup.md.tmpl`, from sections derived from its profile, and from the optional `intro`, `preparation` and `readiness` slots of `agent/setup-notes.md`. Rendering SHALL refuse text outside a slot, an unknown or repeated slot and an unresolved placeholder. It SHALL run only for the reference checkout and assembled products, never for a sibling wrapper.

#### Scenario: Reference guide matches its template
- **WHEN** `python3 -I tools/render_docs.py --check` runs in `hull-core`
- **THEN** it also compares `docs/setup.md` with its rendered output and exits nonzero naming the file when they differ

#### Scenario: Profile decides the product facts
- **WHEN** the guide renders for a profile with authentication methods and an approval bypass variable, and for one without them
- **THEN** each guide states its own default network mode, its methods or the absence of methods, and its own bypass variable or the absence of a bypass

#### Scenario: Reference guide keeps its sections
- **WHEN** the guide renders for the reference product while the repository root holds its copy
- **THEN** its setup sections come from its profile as for every other product: `offline` by default, no authentication method, no approval bypass and a smoke check of its `bash` command
- **AND** only its generated notice line differs from an assembled product's

#### Scenario: Agent facts come from the notes
- **WHEN** an agent product's guide renders
- **THEN** its sign-in commands, provider selection and other facts that the profile does not hold come from its `agent/setup-notes.md` slots

#### Scenario: Sibling wrapper guide untouched
- **WHEN** `tools/render_docs.py --target <wrapper checkout>` runs with or without `--check`, or `tools/propagate.py` renders documentation for a wrapper checkout
- **THEN** the wrapper's `docs/setup.md` is neither written nor reported as stale

#### Scenario: Notes outside a slot
- **WHEN** `agent/setup-notes.md` holds text before its first slot marker, an unknown slot or the same slot twice
- **THEN** rendering fails naming the file and the slot, and writes nothing

### Requirement: Assembled products stay isolated
An assembled product tree SHALL be produced only from its own definition and the family files of the repository root. It SHALL contain no file of another product's definition, and no file in it SHALL be generated or rendered from another definition's data. A change to one product's definition SHALL leave every other product's assembled tree unchanged.

#### Scenario: Two products assembled side by side
- **WHEN** two synthetic products whose notes name no other product are assembled from one checkout
- **THEN** neither tree holds a file of the other's definition, and no file in either tree contains the other product's identifiers

#### Scenario: Another definition changes
- **WHEN** one product's profile, notes, hooks or fragment changes
- **THEN** every other product's assembled tree stays byte-identical, with the same modes

#### Scenario: Seven real products assembled
- **WHEN** the seven products of `hull-core` are assembled side by side
- **THEN** no tree holds a file of another definition
- **AND** another product's name, environment prefix or label namespace appears only in the family files, in `setup/family-paths.json` and in files rendered from the reference product's own notes
