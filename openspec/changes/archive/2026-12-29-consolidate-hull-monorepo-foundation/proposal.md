# Proposal

## Why

The operator approved consolidating the seven Hull product repositories
(`hull-core` and the six wrappers) into one repository by evolving
`hull-core` in place, in three phases. Today each wrapper hand-maintains a
`Containerfile`, a `docs/setup.md` and an `agent/launcher.sh` that repeat
shared content and drift from the reference. With product names normalized,
each wrapper's setup guide differs from the reference's in roughly 700 to
1000 diff lines, and every wrapper's base `RUN` step differs from the
reference's. Phase 1 builds, inside `hull-core` alone, the
foundation that lets one repository define, assemble and package any product
deterministically. Phase 2 then imports the wrappers as data, without special
cases.

## What Changes

- Add the `products/<name>/` layout. A product definition holds only data and
  small product files: `agent/profile.json`, `agent/policies/default.json`,
  `agent/help.txt`, optional `agent/readme-notes.md`, `agent/setup-notes.md`
  and `agent/hooks.sh`, a `Containerfile.agent` fragment, optional
  product-owned guides in `docs/`, and the profile's `install.files`, which
  may not take the place of any path that the assembled tree takes from
  another source. `products/hull-core/` is the first definition.
- Add `Containerfile.base`, the shared runtime base: the pinned `FROM`, the
  shared `ENV` and the one Debian base `RUN` step. A product's image recipe is
  the base followed by its `Containerfile.agent`. Product `ARG`, `ENV`, agent
  installation and `ENTRYPOINT` always come after the base, so the base layer
  is the same instruction sequence in every product, and a host's build cache
  can reuse it between products on a host with several CLIs. The apply
  session measures that reuse (design D2).
- Generate `agent/launcher.sh` from `agent/profile.json`,
  `agent/policies/default.json` and an optional `agent/hooks.sh` that holds only
  hook functions. A new optional profile field, `native.environment`, declares
  the fixed session settings (`session`, `restricted`, `provider`) and the
  `unset` and `reserved` names that today exist only in the launcher part.
  `network/agent_profile.py` validates it. The alignment test compares it when
  a profile declares it.
- `launcher/core.sh` hashes `network/revisions.py` itself, after the agent's
  inputs, so the `agent_build_args` boilerplate of the six wrappers becomes
  unnecessary while their `build-inputs-hash` stays the same. The `hull-core`
  image hash changes once, because `hull-core` never hashed the module.
- Generate each product's `.containerignore` from the shared build inputs and
  the profile's `install.files`.
- Render `docs/setup.md` from the new template `docs/templates/setup.md.tmpl`,
  from profile-driven sections and from optional `agent/setup-notes.md` slots
  (`intro`, `preparation`, `readiness`). The guide renders only for this
  repository's products. Rendering for a sibling wrapper checkout, including
  through `tools/propagate.py`, leaves the wrapper's hand-written guide
  unchanged until Phase 2.
- Add `tools/assemble.py`, a standard-library tool that discovers and
  validates the products. It assembles any product into a complete, runnable
  tree in an empty destination, and checks during the transition that the
  root files of `hull-core` equal the assembled `products/hull-core` (`check`,
  and `sync-root` to rewrite them). Hook files are checked with Bash, so that
  they define only functions and lower-case variables and change no other
  variable.
- Extend `.github/scripts/package_release.py` with `--product <name|all>`. It
  assembles each product into private staging, then runs the existing
  deterministic packaging, link, import and privacy checks on it, and writes
  one `SHA256SUMS` for every archive. `--verify-archives` verifies every
  archive pair that `SHA256SUMS` lists. `--functional-hash` prints each
  product's functional payload digest: the manifest paths without `VERSION`,
  plus the Windows entry files, over normalized modes and contents. The
  default behavior without `--product` is unchanged.
- Update `tools/update-inputs.json` (`Containerfile.base` owns the base
  digest), `tools/test-areas.json`, `tools/spec-classes.json`, the CI static
  and packaging dry-run steps (guarded so that wrapper checkouts are
  unaffected), `AGENTS.md`, `docs/launcher-contract.md`, `docs/propagation.md`
  (where node-base pin updates are edited) and the changelog.

Not in this change: importing the wrappers (Phase 2), multi-archive releases
in `release.yml`, a payload-keyed `release-smoke.json` and a unified changelog
(Phase 3), and retiring `tools/propagate.py`, `tools/parity.py`,
`tools/adoption-run.sh`, `tests/spec_alignment.py` and the propagation specs
(Phase 3). `launcher/`, `network/` and `setup/` stay at the repository root.
No sibling wrapper or toolchain kit is edited.

## Capabilities

### New Capabilities

- `product-assembly`: product definitions under `products/`, deterministic
  assembly of a product tree, the composed runtime image recipe, the
  generated agent launcher part and build context filter, the rendered setup
  guide, isolation between products, and the transitional consistency of the
  root product. Family capability.

### Modified Capabilities

- `github-releases`: packaging selected products from their definitions,
  the functional payload digest, and the self-check of several archive pairs
  (added requirements; existing requirements unchanged).
- `shared-launcher`: fixed agent settings declared in the profile
  (`native.environment`) and checked against the agent part (added
  requirement).
- `container-launcher`: `build-inputs-hash` covers every relay module that the
  runtime image copies, without changing the hash of an agent part that
  already declares it (added requirement).

## Impact

- New: `Containerfile.base`, `products/hull-core/`, `tools/assemble.py`,
  `docs/templates/setup.md.tmpl`, `agent/setup-notes.md`,
  `tests/test_assemble.py`, `tests/test_product_packaging.py` and
  `tests/fixtures/products/`.
- Changed and generated at the root: `Containerfile`, `.containerignore`,
  `agent/launcher.sh`, `agent/profile.json` (adds `native.environment`) and
  `docs/setup.md` (now rendered).
- Shared code that the next reference tag copies to every wrapper:
  `launcher/core.sh` (build hash), `network/agent_profile.py` (new optional
  field, Python 3.9), `.github/scripts/package_release.py` and
  `.github/workflows/ci.yml` (product steps run only where
  `tools/assemble.py` exists), and the shared tests `test_launcher`,
  `test_alignment`, `test_agent_profile` and `test_release_packaging`.
- Operators of `hull-core`: the runtime image is stale once and needs a
  maintenance rebuild, and installations requalify after rerunning setup
  (profile, launcher part and image change). Wrapper image hashes do not
  change when they adopt the new core.
- Because `network/agent_profile.py` is in the map's `full` list,
  `tools/select-tests.py` selects every check, and with it every runner mode.
