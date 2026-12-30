# Status

Updated: 2026-12-30

- **Monorepo cutover complete:** Phases 1, 2 and 3 are archived and merged
  locally onto `main` (`13637ce0`), awaiting the operator push and GitHub
  cutover. Phase 3, `complete-hull-monorepo-cutover`, was archived in
  `d347a4b2`; its verification is
  [openspec/changes/archive/2026-12-29-complete-hull-monorepo-cutover/verification.md](../../changes/archive/2026-12-29-complete-hull-monorepo-cutover/verification.md).
- **Monorepo layout:** `hull` is the Hull monorepo. `products/<name>/`
  defines the seven products (`hull-core`, `hull-amber`, `hull-cobalt`,
  `hull-jade`, `hull-opal`, `hull-quartz`, `hull-slate`), assembled on demand
  by `tools/assemble.py`; `entry/`, `launcher/`, `network/`, `setup/` and the
  shared tests are single copies, and `tests/products/<name>/` holds
  product-specific cases. The six wrapper repositories no longer release.
  Their shared code, tests, docs and history are in this repository; detailed
  history is in Git and
  [the archived records](../../../docs/validation/archive/hull-core.md).
- **Release model:** continuous-cycle work merges on `main`; a product release
  is one annotated `vX.Y.Z` tag in `hull`, with `VERSION` and
  `CHANGELOG.md` at `X.Y.Z`, a candidate smoke record in `release-smoke.json`,
  family packaging in `.github/workflows/release.yml`, and published-release
  verification. Records follow
  [the validation record policy](../../../docs/validation/README.md);
  [v1.3.md](../../../docs/validation/v1.3.md) opens the 1.3 line. Procedures:
  [release cycles](../../../docs/release-cycles.md) and
  [propagation](../../../docs/propagation.md).
- **Open follow-ups:** [open-items.md](open-items.md) lists the v1.3.0 host
  runs, the exact operator GitHub cutover sequence, bbrelay follow-ups, update
  checks and candidate changes. [working-practices.md](working-practices.md)
  records how the user wants work done.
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
  remain beside `hull`; family-wide history and memory live under
  `hull/openspec/workspace-history/`. The workspace root is not a Git
  repository.
- **Cutover state:** steps 1 to 3 are done on `4171d540` (push and `verify`,
  GitHub rename to `yarilc/hull`, `origin` set to
  `git@github.com:yarilc/hull.git`, local checkout renamed to `hull/`). Next
  before `v1.3.0`: this change (`align-hull-repo-rename`, Unit A), the
  operator push of `hull` `main` with annotated `kit-ref-9`, then Unit B
  (propagate `kit-ref-9`, sync the `AGENTS.md` block, update kit sibling
  lookups and workspace root files). `tools/parity.py check block` exits 1
  until Unit B; that is expected. See [open-items.md](open-items.md).
- **Host-run history:** earlier wrapper host runs, adoptions and published
  kit references remain in Git and under
  [docs/validation/archive](../../../docs/validation/archive/hull-core.md);
  `v1.3.0` is the first release driven by `tools/release-run.sh` and the
  product trees.
- **Working directories:** product trees are assembled into disposable
  destinations; the session scratch convention is `.scratch/<topic>/` at the
  workspace root, removed once its results are recorded. Container checks run
  at most two containers at once.
