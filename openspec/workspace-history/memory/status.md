# Status

Updated: 2027-01-01

- **Monorepo cutover complete:** Phases 1, 2 and 3 merged onto `main`
  (`13637ce0`), pushed and verified at `4171d540`. Phase 3,
  `complete-hull-monorepo-cutover`, was archived in `d347a4b2`; its verification
  is
  [openspec/changes/archive/2026-12-29-complete-hull-monorepo-cutover/verification.md](../../changes/archive/2026-12-29-complete-hull-monorepo-cutover/verification.md).
  The six former wrapper GitHub repositories (`hull-amber`, `hull-cobalt`,
  `hull-jade`, `hull-opal`, `hull-quartz`, `hull-slate`) are archived on
  GitHub.
- **Current release (`v1.3.0`):** published and verified on 2026-12-30 from
  annotated tag `v1.3.0` (`3de50177` -> `8bd07586`): 7 products, 14 archives,
  `SHA256SUMS` and SLSA attestations (`verify-published-release.py --repo
  <owner>/hull v1.3.0`: `OK (7 products, self-check passed)`). Operator macOS
  and Windows installations of all seven products were refreshed to `v1.3.0`
  during the smoke runs. Release record and pending deep host runs:
  [v1.3.md](../../../docs/validation/v1.3.md#product-release-v130-2026-12-30).
- **Kits:** the eleven toolchain kits were pushed at `kit-ref-9` (`v1.1.0`;
  `bbrelay-toolchain` at `v0.3.0`), with `AGENTS.md` synced across every kit
  and the workspace root after `align-hull-repo-rename` (`ca79dca2`). Local
  `main` in every kit now also holds the 2026-12-31 documentation alignment
  commits below, awaiting push.
- **Monorepo layout:** `hull` is the Hull monorepo. `products/<name>/`
  defines the eight products (`hull-core`, `hull-amber`, `hull-cobalt`,
  `hull-jade`, `hull-opal`, `hull-quartz`, `hull-slate`, `hull-jasper`), assembled on demand
  by `tools/assemble.py`; `entry/`, `launcher/`, `network/`, `setup/` and the
  shared tests are single copies, and `tests/products/<name>/` holds
  product-specific cases. The six wrapper repositories no longer release;
  their shared code, tests, docs and history are in this repository
  ([archived records](../../../docs/validation/archive/hull-core.md)).
- **Documentation alignment, merged locally and awaiting push:** the
  2026-12-31 documentation and specification alignment pass is merged onto
  local `main` across all 13 repositories:
  - `hull`: archived
    [align-hull-user-docs-and-specs](../../changes/archive/2026-12-31-align-hull-user-docs-and-specs/verification.md)
    (`cc1388fe`), archived
    [align-hull-contracts-and-maintainer-docs](../../changes/archive/2026-12-31-align-hull-contracts-and-maintainer-docs/verification.md)
    (`4cc9e1bc`), and `align-hull-launcher-test-map` (`c78b0b1d`);
  - `bbrelay`: archived `align-bbrelay-docs-and-specs` (`094bf58a`);
  - all 11 toolchain kits: `align-lease-kits-docs-and-specs`
    (`al2023-systemd-toolchain` `4378dd90`, `docgen-toolchain` `54d81568`,
    `powershell-toolchain` `94dcb309`), `align-cli-kits-docs-and-specs`
    (`bbrelay-toolchain` `455786d2`, `openspec-toolchain` `1499e549`),
    `align-go-jvm-python-kits-docs` (`go-toolchain` `29601c6b`,
    `jvm-toolchain` `7f6ae57d`, `python-toolchain` `179498f5`), and
    `align-node-rocky9-rust-kits-docs` (`node-toolchain` `4ac12789`,
    `rocky9-systemd-toolchain` `c14c241b`, `rust-toolchain` `c98ce908`).
- **Jasper:** merged at `120bca21` on 2027-01-01. The archived [add-hull-jasper verification](../../changes/archive/2027-01-01-add-hull-jasper/verification.md) records its baseline validation.
- **Release model:** continuous-cycle work merges on `main`; a product release
  is one annotated `vX.Y.Z` tag in `hull`, with `VERSION` and
  `CHANGELOG.md` at `X.Y.Z`, a candidate smoke record in `release-smoke.json`,
  family packaging in `.github/workflows/release.yml`, and published-release
  verification. Records follow
  [the validation record policy](../../../docs/validation/README.md).
  Procedures: [release cycles](../../../docs/release-cycles.md) and
  [propagation](../../../docs/propagation.md).
- **Open follow-ups:** [open-items.md](open-items.md) lists the pending
  `v1.3.0` deep host runs, bbrelay follow-ups, update checks and watches, and
  candidate changes. [working-practices.md](working-practices.md) records how
  the user wants work done.
- **Operator hosts:** Apple Silicon Mac with the `hull` Podman Machine;
  Windows host with a Podman machine (Git bundles move code); WSL and the
  macOS Podman Machine for release host runs; a native Linux host and a Rocky
  Linux 9 lab host with Python 3.9.
- **Workspace:** sibling kit checkouts and the independent `bbrelay` checkout
  remain beside `hull`; family-wide history and memory live under
  `hull/openspec/workspace-history/`. The workspace root is not a Git
  repository.
- **Prior published baseline:** `v1.2.0` (2026-12-21) and `hull-ref-25`
  (2026-12-29) on the former wrapper layout; earlier wrapper host runs and
  adoptions remain in Git and under
  [docs/validation/archive](../../../docs/validation/archive/hull-core.md).
- **Working directories:** product trees are assembled into disposable
  destinations; the session scratch convention is `.scratch/<topic>/` at the
  workspace root, removed once its results are recorded. Container checks run
  at most two containers at once.
