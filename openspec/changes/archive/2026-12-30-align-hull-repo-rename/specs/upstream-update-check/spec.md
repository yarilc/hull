## MODIFIED Requirements

### Requirement: One inventory of pinned inputs
`tools/update-inputs.json` in the monorepo SHALL declare every pinned upstream input of the family: the monorepo, as repository `hull`, and the eleven toolchain kits. An entry SHALL name its group, `products` or `kits`, and its source. It SHALL also name its release line or stability channel, and the locations that hold its pin. One location SHALL be the owner. The others SHALL be copies that hold the same pin. Each location SHALL give a repository, a path and a pattern that reads the pin.

#### Scenario: Runtime base of the seven products
- **WHEN** `Containerfile.base` pins the `node:24-bookworm-slim` digest that every product's image starts from
- **THEN** the inventory holds one input whose owner is `Containerfile.base` in the monorepo, with no wrapper location

#### Scenario: One release pinned in several forms
- **WHEN** `network/guard-build.Containerfile` pins the Alpine 3.25.1 index digest, and the shared `tests/engine_runtime_cases.py` pins its `amd64` and `arm64` children
- **THEN** the inventory holds one input with these three locations, each pattern naming the form it reads

#### Scenario: Shared file in the kits
- **WHEN** the kit workflows pin `actions/checkout` through their copy of `toolchain-kit/.github/workflows/ci.yml`
- **THEN** the owner location is that file in the monorepo, and the kit copies are copies of it

#### Scenario: Release pinned by a kit recipe
- **WHEN** `bbrelay-toolchain/recipes/bbrelay.json` pins bbrelay `0.1.0` in its `version` and its archive URL, and the kit's `README.md` names that release and archive
- **THEN** the inventory holds one input `bbrelay`, whose owner is the recipe's `version`, and whose copies are the URL and the two README lines

#### Scenario: Monorepo repository id
- **WHEN** a location lies in the monorepo
- **THEN** its `repo` is `hull`, and the inventory's `products` repositories are exactly `hull`

### Requirement: Current pins are read offline
`python3 -I tools/update-check.py inventory` SHALL read each declared location: in the monorepo checkout that holds the tool, whatever its directory is named, and in the kit checkouts beside it. It SHALL then print each input with its owner's pin. It SHALL need no network. It SHALL exit 2, and print the location, when the inventory cannot be read, or when a checkout that the scope needs is missing.

#### Scenario: Workspace with every checkout
- **WHEN** a maintainer runs `inventory` in a workspace that holds the monorepo and the eleven kit checkouts
- **THEN** the tool prints every input with its group, its owner's pin and its locations, without any network access

#### Scenario: Scoped run with kits absent
- **WHEN** a maintainer runs `inventory --group products` in a workspace without the kit checkouts
- **THEN** the tool reads the monorepo only and does not refuse the run

#### Scenario: Checkout under its new name
- **WHEN** the monorepo checkout's directory is `hull`, the repository's name, or another name such as `hull-core` in an older clone
- **THEN** the tool reads the monorepo's locations from that checkout and reports the same inventory

### Requirement: Runs can be narrowed
Both commands SHALL accept `--group products|kits`, `--repo <name>` and `--input <id>`. Each may repeat, and together they select the inputs that match all of them. An unknown name SHALL make the command exit 2 before any query.

#### Scenario: One wrapper's agent CLI
- **WHEN** a maintainer runs `check --input opencode`
- **THEN** only the OpenCode input is queried and drafted

#### Scenario: Unknown repository
- **WHEN** a maintainer runs `check --repo hull-onyx`
- **THEN** the command exits 2 and names the unknown repository, before any query

#### Scenario: Former repository name
- **WHEN** a maintainer runs `inventory --repo hull-core` or `check --repo hull-core`
- **THEN** the command exits 2 and names `hull-core` as an unknown repository, before it reads a checkout or sends a query
- **AND** `--repo hull` selects the monorepo's locations
