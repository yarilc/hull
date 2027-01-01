# Spec Delta

## MODIFIED Requirements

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
