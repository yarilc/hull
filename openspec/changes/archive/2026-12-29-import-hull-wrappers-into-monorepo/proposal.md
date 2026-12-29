# Proposal

## Why

Phase 1 (`consolidate-hull-monorepo-foundation`, archived on 2026-12-29) gave
`hull-core` product definitions under `products/`, the assembler, the setup
guide template and product packaging, but only the reference product and two
test fixtures use them. The six agent products still live only in their own
repositories, so `hull-core` cannot assemble, test or package them, and their
agent rules, pins and tests are maintained six times. Phase 2 moves the six
wrappers into `hull-core` as product definitions, so that one checkout tests
and packages all seven products before Phase 3 switches releases to it.

## What Changes

- Add `products/hull-amber/`, `products/hull-cobalt/`, `products/hull-jade/`,
  `products/hull-opal/`, `products/hull-quartz/` and `products/hull-slate/`,
  imported as ordinary files from each wrapper's `main` at its `hull-ref-25`
  adoption merge or later, recorded by commit:
  - the profile, now with the fixed environment arrays in
    `native.environment`;
  - the default policy and the help text;
  - README notes and new setup notes;
  - `agent/hooks.sh`, holding only the hooks and their helpers, without the
    `agent_build_args` boilerplate (only `hull-quartz` keeps the hook, for
    `PI_VERSION`);
  - `Containerfile.agent` with the exact CLI versions, URLs and checksums;
  - the product guides and the install files (`hull-cobalt`'s
    `container-entrypoint.sh`, `hull-quartz`'s `.version`).
- Keep `Containerfile.base` unchanged. `hull-quartz`'s `fd-find` moves to its
  own fragment step. Fragments lose the parser directive and the `EDITOR` and
  `VISUAL` settings that the core already sets.
- Move each agent's own network content (provider profiles, measured hosts and
  optional traffic) from its wrapper's `docs/network-contract.md` into the
  product's guide. Every product ships the family contract.
- Import each wrapper's validation history into
  `docs/validation/<name>.md`, a maintainer record outside every product
  archive. Product guides, the README and the rendered guides of an assembled
  agent product link that record.
- Render every product's setup guide from its profile, the reference product
  included. This removes the fixed reference text of Phase 1 (design D15).
- Keep the Rovo Dev diagnostic spike as maintainer files of `hull-core`:
  `tools/spike-rovo-dev.sh`, `tools/spike_rovo_dev.py`,
  `docs/rovo-dev-spike.md` and `tests/test_spike_rovo_dev.py`. They live
  outside `products/hull-opal/` and every archive, with no special case in the
  assembler or the packager.
- Import the wrappers' agent capabilities as six family-class capabilities,
  `agent-hull-amber` to `agent-hull-slate`. `hull-cobalt`'s two specs merge into
  one. Each capability carries its product's `persistent-state` values.
- Test every product in `hull-core`, in two ways:
  - `tests/test_products.py` checks all seven definitions statically;
  - `tools/product-tests.py` runs each agent product's end-to-end suites in an
    assembled test tree. The tree holds the generic, profile-driven modules of
    `hull-core` and the product's own cases from `tests/products/<name>/`.

  `run-runtime.sh`, `image-smoke.sh` and `network_tls_fixture.py` become
  profile-driven.
- Extend CI and the local lint tool to all seven products:
  - assembly check;
  - ShellCheck of every generated launcher part and of the tracked
    `products/` scripts;
  - the product test trees;
  - `--product all` packaging of 14 archives with `--verify-archives`.

  The new steps are guarded so sibling checkouts keep passing until Phase 3.
- Make `hull-core`'s product locations the owners of the six CLI pins in
  `tools/update-inputs.json`. The sibling locations stay as copies until
  Phase 3. Map every new file in `tools/test-areas.json`.

## Capabilities

### New Capabilities

- `agent-hull-amber`: Claude Code rules of the `hull-amber` product: approvals,
  authentication profiles and evidence, state paths, image.
- `agent-hull-cobalt`: Antigravity rules of the `hull-cobalt` product: sign-in,
  credentials, profiles and measured hosts, telemetry, session and TLS
  settings, YOLO, state paths, image.
- `agent-hull-jade`: Codex rules of the `hull-jade` product: YOLO, native
  sandbox, profiles, protected arguments, state paths, image.
- `agent-hull-opal`: Rovo Dev rules of the `hull-opal` product: dispatch,
  approval preference, ACLI installation, private state, exact destinations,
  spike confidentiality, state paths, image.
- `agent-hull-quartz`: Pi rules of the `hull-quartz` product: provider variable
  sets, no approval layer, outer boundary, `pi` profile, session settings,
  state paths, image with `fd`.
- `agent-hull-slate`: OpenCode rules of the `hull-slate` product: layout,
  integrations, environment allowlist, provider sets, YOLO, `opencode`
  profile, standalone server, state paths, image.

### Modified Capabilities

- `product-assembly`: the six imported agent products, each with its own agent
  capability. Reference-only requirements apply only to the reference product.
  Every product's setup sections are derived from its profile. Real products
  stay isolated. Products are tested in product test trees. Per-product
  validation records are kept.
- `github-releases`: per-product validation records are repository-only link
  targets, and CI covers every product of the checkout.
- `upstream-update-check`: the product definitions in `hull-core` own the agent
  CLI pins, and wrapper locations stay copies while the wrappers remain.
- `test-selection`: each product's definition and cases select that product's
  test-tree check.
- `wrapper-spec-alignment`: each agent capability matches one product and is
  classed `family`.

## Impact

- New files:
  - `products/<six names>/`, `tests/products/<six names>/` and
    `docs/validation/<six names>.md`;
  - `tests/test_products.py`, `tools/product-tests.py` and the Rovo Dev
    spike files;
  - the six agent specs.
- Changed files:
  - `tools/render_docs.py` (the reference text is removed and a validation
    record token is added);
  - `.github/scripts/package_release.py` (one generic records rule);
  - `.github/workflows/ci.yml` and `tools/shellcheck.sh`;
  - `tools/update-inputs.json`, `tools/test-areas.json`,
    `tools/spec-classes.json` and `tools/legacy-names.py` (skips
    `docs/validation/`);
  - the generic end-to-end tests and runners;
  - `tests/test_alignment.py` (family table and identifier scan read
    `products/`), `tests/test_render_docs.py` and `tests/test_parity.py`;
  - `AGENTS.md`, `docs/propagation.md` and `docs/launcher-test-map.md`.
- The hull-core image stays unchanged: its base and fragment are not
  modified. The root `docs/setup.md` changes only in its derived setup
  sections. Six new product images can be built from `hull-core`.
- Unchanged:
  - no sibling wrapper or kit checkout;
  - `release.yml`, the `release-smoke.json` format and `CHANGELOG.md`;
  - the root product copy and `sync-root`;
  - `tools/propagate.py`, `tools/parity.py`, `tools/adoption-run.sh`,
    `tests/spec_alignment.py` and the propagation specs (Phase 3).
- No product-class requirement changes, so the wrappers' reference manifests
  and exceptions stay valid at their next adoption.
