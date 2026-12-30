# Proposal

## Why

The operator renamed the monorepo's GitHub repository from `yarilc/hull-core`
to `yarilc/hull`, pointed `origin` at `git@github.com:yarilc/hull.git` and
renamed the workspace checkout from `hull-core/` to `hull/`, after `main`
`4171d540` passed `verify`. The specs, guidance, inventory, kit reference
template and records of the monorepo still use `hull-core` for the
repository and its checkout. The same name also belongs to the reference
Bash shell product, so the double use is now wrong as well as ambiguous.
The kits can adopt a `kit-ref-9` that names the sibling `hull` only after
the monorepo carries that name.

## What Changes

- Name the monorepo repository and its workspace checkout `hull` in every
  current-state spec, guide and tool comment of this repository. Keep
  `hull-core` only for the reference product: `products/hull-core/`, its
  archives, entry scripts, command, prefixes, paths and records, and
  `setup/family-paths.json`.
- **BREAKING** (maintainer tooling): `tools/update-inputs.json` names the
  products repository `hull`, and every monorepo location uses
  `"repo": "hull"`. `tools/update-check.py --repo hull-core` exits 2 as an
  unknown repository. No alias is kept, following the `product-naming` rule
  against compatibility names.
- `toolchain-kit/test_reference_copy.py.in` looks for the monorepo as the
  sibling `hull`. The header comments of the shared kit workflows and
  packager name the `hull` monorepo. The change takes effect in a kit only
  when it adopts a `kit-ref-N` made after this change (`kit-ref-9`, Unit B).
  `toolchain-kit/.github/scripts/privacy.py` stays byte-identical to
  `.github/scripts/privacy.py`.
- The family workspace block in `AGENTS.md` names `hull` as the monorepo
  checkout. Its sibling layout lists `hull` and the eleven kits, and states
  that checkouts of the six retired wrapper repositories receive nothing.
  The repository section opens with the `hull` name. Until Unit B syncs the
  block, `tools/parity.py check block` reports the eleven kits and the
  workspace root as different copies and exits 1. This transitional result
  is expected.
- The parity, product and update-check tests use `hull` as the checkout
  name in their fixtures. They keep a case for a checkout under another
  name.
- Current docs, tool comments and records name `hull` where they mean the
  repository: `docs/propagation.md`, `docs/release-cycles.md`,
  `docs/validation/v1.3.md`, the header and `[Unreleased]` section of
  `CHANGELOG.md`, `tools/test-areas.json`, `tools/shellcheck.sh`,
  `tools/powershell.sh`, `tools/render_docs.py` and
  `tests/test_verify_published_release.py`.
- The shared memory and `openspec/workspace-history/README.md` name `hull`.
  The memory marks operator cutover steps 1 to 3 as done on `4171d540`, and
  names the push of `hull` `main`, `kit-ref-9` and Unit B as the next steps
  before `v1.3.0`.

Out of scope for this change: the eleven kit checkouts, the six retired
wrapper checkouts, `bbrelay`, the workspace root files (`../AGENTS.md`,
`../openspec/README.md`), and `products/`, `launcher/`, `network/`,
`setup/`, `entry/`, `Containerfile.base` and `.github/scripts/privacy.py`.
History stays as written: released `CHANGELOG.md` sections,
`docs/validation/archive/`, `openspec/changes/archive/` and
`openspec/workspace-history/changes/`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `family-workspace`: the block names `hull/openspec/`,
  `hull/docs/propagation.md` and `hull` commits. It states the `hull` and
  eleven-kit layout and the retired wrapper checkouts. The memory lives in
  the `hull` monorepo. The repository count in the admission rule scenario
  is corrected.
- `family-alignment`: the source checkout is `hull`. A checkout under
  another name gives the same result. The copies that differ before a block
  sync are reported.
- `product-naming`: the monorepo repository, its `origin` and its checkout
  are named `hull`, and `hull-core` names only the reference product. A kit
  looks for the sibling `hull` from `kit-ref-9` on.
- `toolchain-releases`: the monorepo `hull` is the source of the shared kit
  files and the kit release verifier. The reference copy compares with the
  tag in a sibling `hull` checkout.
- `upstream-update-check`: the inventory's monorepo repository id is `hull`,
  and `--repo hull-core` is refused as unknown.
- `upstream-update-admission`: pinned inputs are those of the monorepo
  `hull`, its products and the kits.
- `release-cycles`: the test harness rule covers the monorepo and every
  product tree, in place of `hull-core` and each wrapper.
- `shared-runtime-base`: the products share the base pinned in
  `Containerfile.base` of the monorepo, in place of per-repository root
  `Containerfile`s.
- `product-assembly`: the monorepo defines and lists the products, and
  `hull-core` stays a product name.
- `agent-hull-opal`: the spike tool and its guide are maintainer files of
  the monorepo.

## Impact

- Data and tools: `tools/update-inputs.json` (repository ids),
  `tools/test-areas.json` (one manual step text, and the map digest),
  comments in `tools/shellcheck.sh`, `tools/powershell.sh` and
  `tools/render_docs.py`. No behavior of `update-check.py`, `parity.py`,
  `assemble.py` or `propagate_kit.py` changes. They already find their
  checkout by location.
- Kit template: `toolchain-kit/test_reference_copy.py.in` and three header
  comments. Kits are unaffected until they adopt `kit-ref-9`.
- Tests: `tests/test_update_check.py`, `tests/test_parity.py`,
  `tests/test_products.py` and `tests/test_verify_published_release.py`.
- Guidance and records: `AGENTS.md`, `docs/propagation.md`,
  `docs/release-cycles.md`, `docs/validation/v1.3.md`, `CHANGELOG.md`,
  `openspec/workspace-history/README.md` and five memory files.
- Specs: ten delta specs. After sync, the archiver rewrites two `## Purpose`
  sections and one scenario title, as the design lists.
- Operator follow-up: push `hull` `main` and create annotated `kit-ref-9`.
  Then Unit B propagates `kit-ref-9` and syncs the block into the kits and
  the workspace root.
