# Status

Updated: 2026-12-29

- **Monorepo cutover (2026-12-29):** `hull-core` is the Hull monorepo.
  `products/<name>/` defines the seven products (`hull-core`, `hull-amber`,
  `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz`, `hull-slate`),
  assembled on demand by `tools/assemble.py`; `entry/`, `launcher/`,
  `network/`, `setup/` and the shared tests are single copies, and
  `tests/products/<name>/` holds product-specific cases. The six wrapper
  repositories no longer release. Their shared code, tests, docs and history
  are in this repository; detailed history is in Git and
  [the archived records](../../../docs/validation/archive/hull-core.md).
- **Cutover branch:** change `complete-hull-monorepo-cutover` implements the
  cutover on its branch from `main` (`b8e149b`): product-tree packaging and
  smoke helpers, family release and CI workflows, removed propagation and
  adoption tooling, `vX.Y.Z` release runner and product-tree validators, moved
  validation records and rewritten process documents, and the unified
  changelog. Its verification is `verification.md` in the change directory;
  the operator merges, tags and pushes.
- **Release model:** continuous-cycle work merges on `main`; a product release
  is one annotated `vX.Y.Z` tag in `hull-core`, with `VERSION` and
  `CHANGELOG.md` at `X.Y.Z`, a candidate smoke record in `release-smoke.json`,
  family packaging in `.github/workflows/release.yml`, and published-release
  verification. Records follow
  [the validation record policy](../../../docs/validation/README.md);
  [v1.3.md](../../../docs/validation/v1.3.md) opens the 1.3 line. Procedures:
  [release cycles](../../../docs/release-cycles.md) and
  [propagation](../../../docs/propagation.md).
- **Open follow-ups:** [open-items.md](open-items.md) lists the v1.3.0 host
  runs and operator cutover steps, bbrelay follow-ups, update checks and
  candidate changes. [working-practices.md](working-practices.md) records how
  the user wants work done.
- **Last published family state before the cutover:** `v1.2.0` (2026-12-21)
  and `hull-ref-25` (2026-12-29) on the former wrapper layout; the wrapper
  records are archived under `docs/validation/archive/hull-<name>.md`. The
  eleven kits are at `v1.1.0` (`bbrelay-toolchain` at `v0.3.0`) with the
  latest shared kit tag `kit-ref-8`. The next family release is `v1.3.0` from
  this monorepo.
- **Operator hosts:** Apple Silicon Mac with the `hull` Podman Machine;
  Windows host with a Podman machine (Git bundles move code); WSL and the
  macOS Podman Machine for release host runs; a native Linux host and a Rocky
  Linux 9 lab host with Python 3.9.
- **Workspace:** sibling kit checkouts and the independent `bbrelay` checkout
  remain beside `hull-core`; family-wide history and memory live under
  `hull-core/openspec/workspace-history/`. The workspace root is not a Git
  repository.
- **Next steps after verification:** the operator reviews and merges the
  cutover branch, pushes `hull-core` `main` only when asked, publishes
  `v1.3.0` with the unified changelog and `release-smoke.json`, runs the
  v1.3.0 host checks on WSL, macOS Podman Machine and Windows PowerShell 5.1,
  archives the six wrapper repositories, and refreshes installed products from
  the family release. The steps are listed in [open-items.md](open-items.md).
- **Host-run history:** earlier wrapper host runs, adoptions and published
  kit references remain in Git and under
  [docs/validation/archive](../../../docs/validation/archive/hull-core.md);
  `v1.3.0` is the first release driven by `tools/release-run.sh` and the
  product trees.
- **Working directories:** product trees are assembled into disposable
  destinations; the session scratch convention is `.scratch/<topic>/` at the
  workspace root, removed once its results are recorded. Container checks run
  at most two containers at once.
- **Current branch record:** commit history on `complete-hull-monorepo-cutover`
  holds the focused groups; `openspec/changes/complete-hull-monorepo-cutover/verification.md`
  holds the selector output, command results, archive identities, changelog
  review list and follow-up.
