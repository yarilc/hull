# Spec Delta

## ADDED Requirements

### Requirement: Family version file
The monorepo SHALL store the family release version in a root `VERSION` file that holds a single-line semantic version `X.Y.Z` followed by LF. Assembly SHALL copy it into every product. It SHALL stay distinct from agent CLI version files such as `.version`.

#### Scenario: Every product reports the family version
- **WHEN** `VERSION` holds `1.3.0`
- **THEN** `--hull-version` of every assembled product prints its name and `1.3.0`
- **AND** `products/hull-quartz/.version` keeps its Pi pin

### Requirement: Hardened monorepo continuous integration
The monorepo SHALL ship `.github/workflows/ci.yml`, triggered on pushes to `main` and pull requests and callable from release verification. It SHALL make Git history and published tags available to its checks. Every external GitHub Action SHALL be pinned to a full 40-character commit SHA, with least-privilege permissions. CI SHALL run static checks, LF checks, ShellCheck, PSScriptAnalyzer and host unit tests.

#### Scenario: Pull request triggers the CI gate
- **WHEN** a pull request or a push to `main` runs `.github/workflows/ci.yml`
- **THEN** static checks, linters and host unit suites run with SHA-pinned actions, without a container runtime or any kit checkout

#### Scenario: History for the smoke and privacy checks
- **WHEN** CI starts from a fresh checkout for a pull request, a push to `main` or release verification
- **THEN** the commit selected by the event stays checked out, and the history that the privacy range check and the smoke record's ancestor check need is available

### Requirement: Family release hygiene
For every family release, the monorepo SHALL provide a Keep-a-Changelog `CHANGELOG.md` section for the version, the family `LICENSE` with its uniform MIT copyright holder, a root `README.md` landing page that tells an operator to download only the archives of the products they use, and download guidance in each product's rendered `README.md`.

#### Scenario: Monorepo is ready for a family release
- **WHEN** the monorepo is prepared for the release `X.Y.Z`
- **THEN** it passes `tools/legacy-names.py`, `tools/render_docs.py --check`, `tools/assemble.py check`, the license and changelog consistency checks and the landing page check

#### Scenario: A product joins the family
- **WHEN** a product definition is added under `products/`
- **THEN** the landing page and `setup/family-paths.json` list it, and the next release holds its two archives

### Requirement: Payload-hash operator smoke record
The monorepo SHALL keep `release-smoke.json` outside every archive, with `schema` 2 and, for each product and architecture, the operator's last run: the `functional_sha256` of the smoke-tested archive, its version, the full candidate commit, the date, the operator, the host and a result for `setup`, `version` and `session`. The file SHALL be JSON with sorted keys, two-space indentation, ASCII only and a final LF.

#### Scenario: Required checks
- **WHEN** an operator smoke-tests one product's candidate on one architecture
- **THEN** `setup` passes when guided setup from the extracted archive completes, including its sandbox smoke check
- **AND** `version` passes when the managed command prints the product's name and the archive's version
- **AND** `session` passes when the managed command opens an offline session with `--hull-shell -c true` that exits 0

#### Scenario: Deterministic layout
- **WHEN** the Linux, macOS or Windows helper writes the record for the same runs
- **THEN** the three files are byte-identical

#### Scenario: Version 1 record
- **WHEN** `release-smoke.json` does not declare `schema` 2
- **THEN** the smoke check refuses it, naming the schema

### Requirement: Smoke record check before publication
`--check-smoke vX.Y.Z` SHALL accept the record only when, for every product that `tools/assemble.py list` prints and for both `x86_64` and `aarch64`, the run holds every field, records the product's current functional digest, passes `setup`, `version` and `session`, and names a full commit that is an ancestor of the checked commit. It SHALL refuse a product that the record lists and the checkout does not define.

#### Scenario: Valid record
- **WHEN** every product has passing runs of its current digest on both architectures, the operator commits only `release-smoke.json` on top of the candidate, and tags that commit `v1.3.0`
- **THEN** the release workflow accepts the record

#### Scenario: Payload changed after smoke
- **WHEN** a commit after the smoke runs changes a functional file of `hull-amber`
- **THEN** the record is rejected, naming `hull-amber` and the stale architectures, and no release is published

#### Scenario: Unchanged product across releases
- **WHEN** the functional digest of `hull-core` is unchanged since its runs for `v1.3.0`
- **THEN** the check accepts those runs for `v1.3.1`

#### Scenario: Product or check missing
- **WHEN** the record has no `aarch64` run for `hull-jade`, or its `x86_64` run lacks a pass for `session`
- **THEN** the record is rejected with a reason per product and architecture, and no release is published

#### Scenario: Unknown product
- **WHEN** the record lists a product that `products/` does not define
- **THEN** the check refuses the record, naming that product

### Requirement: Smoke readiness report in CI
`--report-smoke` SHALL print one line per product and architecture that says whether its run is valid for the product's current digest, stale, missing or failing. It SHALL exit 0 whatever the record holds. CI SHALL run it, and its result SHALL NOT depend on the record.

#### Scenario: Stale products reported
- **WHEN** only `hull-amber`'s digest changed since the recorded runs
- **THEN** the report names `hull-amber` as stale on both architectures and every other product as ready, and CI passes

#### Scenario: Malformed record
- **WHEN** `release-smoke.json` is missing or is not valid JSON
- **THEN** the report prints a note with the reason and exits 0

### Requirement: Smoke helpers record operator runs
`tools/smoke-candidate.sh` SHALL smoke-test candidates on Linux and macOS hosts. It SHALL package every product from a clean checkout, or take a packaged directory, and verify `SHA256SUMS` and the archives. It SHALL run the required checks of each selected product from its extracted archive with the operator, and record each run in `release-smoke.json`. It SHALL NOT commit, push or change any other file of the checkout.

#### Scenario: Stale products only
- **WHEN** the operator runs `bash tools/smoke-candidate.sh --product stale`
- **THEN** it selects each product whose entry for the host's architecture lacks a passing run of the candidate's digest

#### Scenario: One product
- **WHEN** the operator runs the helper with `--product hull-amber`
- **THEN** only `hull-amber`'s entry for the host's architecture changes

#### Scenario: Dirty checkout
- **WHEN** the checkout holds a modified or untracked file other than `release-smoke.json` and the helper must package
- **THEN** it names the file and exits nonzero before packaging

#### Scenario: Failed check
- **WHEN** the `version` check of a product fails
- **THEN** the helper records the run with `version` failed, and exits nonzero

#### Scenario: Package only
- **WHEN** the operator runs the helper with `--package-only --output DIR`
- **THEN** it writes the archives, `SHA256SUMS` and `candidates.json`, which names the version, the commit and each product's digest, and runs no check

### Requirement: Windows smoke helper
`tools/smoke-candidate.ps1` SHALL run on Windows PowerShell 5.1 and PowerShell 7 without Python. It SHALL take a packaged directory with its `candidates.json` and verify `SHA256SUMS`. It SHALL run the required checks of each selected product from its extracted `.zip`, through the product's PowerShell entry and with the operator, and write the record in the layout of the Linux helper.

#### Scenario: Windows run
- **WHEN** the operator runs the helper for `hull-slate` on Windows
- **THEN** setup runs through `.\hull-slate.ps1 --hull-setup`, the `version` and `session` checks run through the managed command, and the `x86_64` entry of `hull-slate` is written

#### Scenario: Checksum mismatch
- **WHEN** an archive does not match `SHA256SUMS`
- **THEN** the helper names the archive and exits nonzero before extracting anything

#### Scenario: Same bytes as the Linux helper
- **WHEN** both helpers record the same fixture runs
- **THEN** they write byte-identical records

#### Scenario: Analyzer and encoding
- **WHEN** `bash tools/powershell.sh .` runs
- **THEN** the helper passes PSScriptAnalyzer at warning level and holds only ASCII

### Requirement: Packaging every product from its definition
In the monorepo, the packager SHALL accept `--product <name|all>` with `--output-dir` and assemble each selected product into private staging. It SHALL apply the payload, link, import, privacy and determinism rules to each product. It SHALL write both archives of each product and one `SHA256SUMS` listing all of them, sorted. Without `--product`, it SHALL work only on a product tree given with `--root`.

#### Scenario: Every product packaged at once
- **WHEN** `--product all` runs in the monorepo with seven product definitions
- **THEN** the output directory holds 14 archives and one `SHA256SUMS` with their 14 lines sorted by file name
- **AND** each archive holds only its own product's files under `<name>-vX.Y.Z/`

#### Scenario: Monorepo without a product option
- **WHEN** `--output-dir` or `--functional-hash` runs without `--product` in a checkout that holds product definitions
- **THEN** the packager names `--product`, exits nonzero and writes nothing

#### Scenario: Product mode errors
- **WHEN** `--product` names an unknown product, or is combined with an option other than `--root`, `--output-dir`, `--tag`, `--source-repository`, `--source-revision` and `--functional-hash`
- **THEN** the packager exits nonzero before writing anything and names the cause

### Requirement: Continuous integration covers every product of the monorepo
The monorepo's CI SHALL, for every product that `tools/assemble.py list` prints, check the assembly, run ShellCheck at warning level on its generated `agent/launcher.sh` and run its test-tree host suites. It SHALL package `--product all` and verify its `SHA256SUMS` and archives, expecting two archives per product. The workflow SHALL name no product.

#### Scenario: CI with seven products
- **WHEN** CI runs with seven product definitions
- **THEN** it assembles and checks all seven, runs ShellCheck on their seven generated launcher parts, runs the seven test trees, and verifies 14 archives and a `SHA256SUMS` of 14 sorted lines

#### Scenario: Workflow stays agent-neutral
- **WHEN** the shared identifier scan reads `.github/workflows/ci.yml`
- **THEN** it finds no product name and no agent identifier, because the workflow reads the product list from `tools/assemble.py list`

## MODIFIED Requirements

### Requirement: Release gate, attestation, and publication workflow
The monorepo SHALL ship `.github/workflows/release.yml`, triggered on `v*.*.*` tag pushes. Before publication it SHALL check that the tag matches `v<VERSION>` and a `CHANGELOG.md` section, run the CI gate, check the smoke record for the tag, package every product and self-check every pair. It SHALL then attest every asset and publish one GitHub Release, `Hull vX.Y.Z`, in the repository that runs it.

#### Scenario: Matching version tag publishes verified GitHub Release
- **WHEN** an annotated tag `v1.3.0` matching `VERSION` and `CHANGELOG.md` is pushed to the public monorepo, CI passes, the smoke record is valid and the self-check passes
- **THEN** the workflow publishes `Hull v1.3.0` with both archives of every product, one `SHA256SUMS`, build provenance attestations, and release notes with each product's pinned components

#### Scenario: Mismatched tag and VERSION fails before publication
- **WHEN** a pushed tag `v1.3.1` does not match `VERSION` (`1.3.0`) or lacks a `CHANGELOG.md` entry
- **THEN** the release workflow fails during validation and creates no GitHub Release

#### Scenario: Smoke record or self-check fails before publication
- **WHEN** a pushed tag matches `VERSION` and `CHANGELOG.md`, but its smoke record is not valid for the tag or the extracted-archive self-check fails
- **THEN** the release workflow fails, names the reason, and creates no GitHub Release or attestation

#### Scenario: Workflow names no repository
- **WHEN** the repository is renamed on GitHub
- **THEN** the workflow publishes to the renamed repository without an edit, because it reads the repository from the workflow context and names no repository or product

### Requirement: Publication uses a verified commit on main
The monorepo SHALL require the GitHub Actions CI `verify` status check for merges into `main`. The release procedure SHALL require a commit reachable from published `main` with successful CI, including the packaging and checksum dry-run of every product, before pushing its annotated `vX.Y.Z` tag.

#### Scenario: Failed CI blocks a merge into main
- **WHEN** a pull request targets `main` and the required CI check fails
- **THEN** GitHub blocks the merge under the branch rules

#### Scenario: Product tag is ready for publication
- **WHEN** a maintainer prepares the release tag for a commit reachable from published `main` and CI on that commit has passed, including the dry-run of archive generation and checksum verification
- **THEN** the maintainer may push the annotated tag, and the release workflow runs its verification on the tagged commit before publication

#### Scenario: Product tag candidate has no successful CI run
- **WHEN** the candidate is outside published `main` or its exact commit has a failed, pending, or missing CI run
- **THEN** the publication procedure defers pushing the release tag until both requirements are met

### Requirement: Product artifacts are checked before publication
Packaging dry-runs and tagged releases SHALL check both finished archive formats of every product for forbidden members and identifying documentation. The checks SHALL keep `docs/validation/`, `AGENTS.md`, `CLAUDE.md` and `release-smoke.json` out of every payload and inspect the final release notes. Any failure SHALL prevent attestation and publication. Verification of previously published assets SHALL retain its existing contract.

#### Scenario: Only one format contains prohibited material
- **WHEN** one archive contains a repository-only record or a rendered help file containing a personal path
- **THEN** the privacy check fails even if the other archive passes and the checksums match

#### Scenario: Notes contain data introduced during rendering
- **WHEN** the generated release notes contain a private address absent from the source changelog
- **THEN** verification reports a redacted failure before the notes are published

#### Scenario: A safe release remains reproducible
- **WHEN** both archives contain only permitted documentation and the notes pass
- **THEN** the checks leave the archive bytes, executable modes, checksum files and commit-pinned documentation links unchanged

### Requirement: Functional payload digest
The packager SHALL compute a product's functional digest as the SHA-256 of a versioned header line and one line `<mode> <sha256> <path>` per functional path, sorted by path. The functional paths are those of `setup/common.py --manifest` without `VERSION`, plus `<name>.ps1` and `launcher/windows/*.ps1`, with archive modes. `--functional-hash` SHALL print `<name> <digest>` for each selected product, or for a product tree given with `--root`. The self-check SHALL print it for each archive.

#### Scenario: Metadata and guides do not change the digest
- **WHEN** only `VERSION`, `CHANGELOG.md`, `README.md` or a Markdown guide changes
- **THEN** the product's functional digest is unchanged

#### Scenario: Functional files change the digest
- **WHEN** `launcher/core.sh`, `agent/launcher.sh`, a Windows entry file or the executable bit of a payload file changes
- **THEN** the product's functional digest changes

#### Scenario: Same digest from source and archive
- **WHEN** the digest of one product is computed from the checkout, from its assembled tree and from its extracted release archive
- **THEN** the three digests are equal

#### Scenario: Change in one product definition
- **WHEN** only `products/hull-amber/agent/hooks.sh` changes
- **THEN** only `hull-amber`'s functional digest changes

### Requirement: Self-check of several archive pairs
The archive self-check SHALL accept a `SHA256SUMS` that lists the `<name>-vX.Y.Z.tar.gz` and `.zip` pairs of several products of one version, and SHALL verify every pair with the checks of a single pair. It SHALL fail when a listed file is missing, a pair is incomplete, the versions differ or a product repeats.

#### Scenario: Several pairs pass
- **WHEN** the self-check runs on the output of `--product all` for two or more products
- **THEN** every pair passes the checks of a single pair, and the self-check prints one result line per product

#### Scenario: Inconsistent listing
- **WHEN** `SHA256SUMS` lists a `.tar.gz` without its `.zip`, archives of two versions, or the same product twice
- **THEN** the self-check fails naming the archive, before extracting anything

#### Scenario: One pair keeps working
- **WHEN** the self-check runs on the output of `--product hull-amber`
- **THEN** it verifies that pair with the checks of a single pair

### Requirement: Validation records are repository-only
The packager SHALL treat every file under `docs/validation/` as repository-only material, with one rule that names no product or record. An archived link to one of them SHALL become an HTTPS source link at the build's commit, and no archive SHALL hold them.

#### Scenario: Agent guide links its product record
- **WHEN** `--product hull-opal` packages a guide that links `validation/README.md`
- **THEN** the archived link names `docs/validation/README.md` at the source revision, and the archive holds no file under `docs/validation/`

#### Scenario: Missing record
- **WHEN** an archived link names a file under `docs/validation/` that the source revision lacks
- **THEN** packaging exits unsuccessfully and names the referring document and the destination

#### Scenario: Archived record linked
- **WHEN** a contract links `validation/archive/hull-core.md`
- **THEN** the archived link names that file at the source revision

## REMOVED Requirements

### Requirement: Per-repository product version file
**Reason**: The family keeps one `VERSION` in the monorepo, and no reference copy exists.
**Migration**: "Family version file".

### Requirement: Hardened continuous integration workflow
**Reason**: The historical inventory tag check belonged to `tools/propagate.py`, which is removed, and only the monorepo runs this workflow.
**Migration**: "Hardened monorepo continuous integration".

### Requirement: Repository release hygiene
**Reason**: `docs/network-contract.md` holds no parity table, and one repository publishes every product.
**Migration**: "Family release hygiene".

### Requirement: Product operator smoke record
**Reason**: A schema 2 record keyed by functional digest replaces the version-and-commit record, so that unchanged products keep their runs across releases.
**Migration**: "Payload-hash operator smoke record", "Smoke record check before publication" and "Smoke readiness report in CI". The v1 record is replaced by an empty schema 2 record.

### Requirement: Packaging products from their definitions
**Reason**: The repository root holds no product to package without `--product`.
**Migration**: "Packaging every product from its definition".

### Requirement: Continuous integration covers every product
**Reason**: Only the monorepo runs this workflow, and `hull-core` gets a test tree like every other product.
**Migration**: "Continuous integration covers every product of the monorepo".
