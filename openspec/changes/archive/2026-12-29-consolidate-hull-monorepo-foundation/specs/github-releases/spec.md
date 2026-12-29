# Spec Delta

## ADDED Requirements

### Requirement: Packaging products from their definitions
In a checkout with product definitions, the packager SHALL accept `--product <name|all>` with `--output-dir`. It SHALL assemble each selected product into private staging and apply the payload, link, import, privacy and determinism rules of packaging without `--product`, resolving repository-only links against the checkout. It SHALL write both archives of each product and one `SHA256SUMS` listing all of them. Without `--product` its behavior SHALL be unchanged.

#### Scenario: Root product packaged both ways
- **WHEN** at one commit and one `SOURCE_DATE_EPOCH` the packager runs once without `--product` and once with `--product hull-core`
- **THEN** both runs write byte-identical archives and an identical `SHA256SUMS`

#### Scenario: Every product packaged at once
- **WHEN** `--product all` runs in a checkout with three product definitions
- **THEN** the output directory holds six archives and one `SHA256SUMS` with their six lines sorted by file name
- **AND** each archive holds only its own product's files under `<name>-vX.Y.Z/`

#### Scenario: Product mode without definitions
- **WHEN** `--product` is given in a checkout without `products/` or `tools/assemble.py`, names an unknown product, or is combined with an option other than `--root`, `--output-dir`, `--tag`, `--source-repository`, `--source-revision` and `--functional-hash`
- **THEN** the packager exits nonzero before writing anything and names the cause

### Requirement: Functional payload digest
The packager SHALL compute a product's functional digest as the SHA-256 of a versioned header line and one line `<mode> <sha256> <path>` per functional path, sorted by path. The functional paths are those of `setup/common.py --manifest` without `VERSION`, plus `<name>.ps1` and `launcher/windows/*.ps1`, with modes as in the archives. `--functional-hash` SHALL print `<name> <digest>` for the checkout or for each selected product. The self-check SHALL print it for each archive.

#### Scenario: Metadata and guides do not change the digest
- **WHEN** only `VERSION`, `CHANGELOG.md`, `README.md` or a Markdown guide changes
- **THEN** the product's functional digest is unchanged

#### Scenario: Functional files change the digest
- **WHEN** `launcher/core.sh`, `agent/launcher.sh`, a Windows entry file or the executable bit of a payload file changes
- **THEN** the product's functional digest changes

#### Scenario: Same digest from source and archive
- **WHEN** the digest of one product is computed from the checkout, from its assembled tree and from its extracted release archive
- **THEN** the three digests are equal

### Requirement: Self-check of several archive pairs
The archive self-check SHALL accept a `SHA256SUMS` that lists the `<name>-vX.Y.Z.tar.gz` and `.zip` pairs of several products of one version, and SHALL verify every pair with the checks of a single pair. It SHALL fail when a listed file is missing, a pair is incomplete, the versions differ or a product repeats.

#### Scenario: Several pairs pass
- **WHEN** the self-check runs on the output of `--product all` for two or more products
- **THEN** every pair passes the checks of a single pair, and the self-check prints one result line per product

#### Scenario: Inconsistent listing
- **WHEN** `SHA256SUMS` lists a `.tar.gz` without its `.zip`, archives of two versions, or the same product twice
- **THEN** the self-check fails naming the archive, before extracting anything

#### Scenario: One pair keeps working
- **WHEN** the self-check runs on the output of packaging without `--product`
- **THEN** it verifies that pair as before
