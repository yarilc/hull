## MODIFIED Requirements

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

### Requirement: Assembled products stay isolated
An assembled product tree SHALL be produced only from its own definition and the family files of the repository root. It SHALL contain no file of another product's definition, and no file in it SHALL be generated or rendered from another definition's data. A change to one product's definition SHALL leave every other product's assembled tree unchanged.

#### Scenario: Two products assembled side by side
- **WHEN** two synthetic products whose notes name no other product are assembled from one checkout
- **THEN** neither tree holds a file of the other's definition, and no file in either tree contains the other product's identifiers

#### Scenario: Another definition changes
- **WHEN** one product's profile, notes, hooks or fragment changes
- **THEN** every other product's assembled tree stays byte-identical, with the same modes

#### Scenario: Seven real products assembled
- **WHEN** the seven products of the monorepo are assembled side by side
- **THEN** no tree holds a file of another definition
- **AND** another product's name, environment prefix or label namespace appears only in the family files, in `setup/family-paths.json` and in files rendered from the reference product's own notes

### Requirement: Agent products are product definitions
`products/` SHALL define the reference product `hull-core` and the agent products `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz` and `hull-slate`. An agent definition SHALL hold its fixed session settings in the profile's `native.environment`, and only the hooks the core calls and their private helpers in `agent/hooks.sh`. It SHALL declare `agent_build_args` only to pass a build argument.

#### Scenario: Seven products are listed
- **WHEN** `python3 -I tools/assemble.py list` runs in the monorepo checkout `hull`
- **THEN** it prints `hull-amber`, `hull-cobalt`, `hull-core`, `hull-jade`, `hull-opal`, `hull-quartz` and `hull-slate`, one per line
- **AND** `python3 -I tools/assemble.py check` passes for every one of them

#### Scenario: Build hook only for a build argument
- **WHEN** the agent definitions are checked
- **THEN** only `hull-quartz` defines `agent_build_args`, and it passes `PI_VERSION` from its `.version` and declares no build input, because the core hashes `network/revisions.py` and the install files

#### Scenario: Generated launcher part
- **WHEN** an agent product is assembled
- **THEN** its generated `agent/launcher.sh` holds the profile and policy data and the hooks of `agent/hooks.sh`, passes `bash -n`, and passes ShellCheck at warning level
