# Validation records

The validation records hold the maintainer evidence of the Hull family. They
belong to the monorepo, outside `products/` and every release archive.

## Policy

- **Release records.** A `docs/validation/vX.Y.md` record exists only for a
  release line. It holds the release evidence, the real-host runs and their
  pending list, and the update-check admission tables.
- **Changes.** A change keeps its verification in `verification.md` in its
  change directory, which is archived with it.
- **Maintenance updates.** A maintenance update states its verification in
  its commit message.
- **After CI.** Nothing is committed only to record a CI result.

## Records

- [v1.3.md](v1.3.md) — the Hull 1.3 release line and its pending host runs.
- [archive/hull-core.md](archive/hull-core.md) — the reference product record
  before the monorepo cutover.
- [archive/hull-amber.md](archive/hull-amber.md)
- [archive/hull-cobalt.md](archive/hull-cobalt.md)
- [archive/hull-jade.md](archive/hull-jade.md)
- [archive/hull-opal.md](archive/hull-opal.md)
- [archive/hull-quartz.md](archive/hull-quartz.md)
- [archive/hull-slate.md](archive/hull-slate.md)

### Product test image preparation

The release runner delegates preparation to
`python3 -I tools/product-tests.py --product <name> --build` for every product,
including filtered `--only` runs. Each `prepare-<name>.log` records runtime,
engine and guard toolchain preparation. All three resolved image identities are
reported before entries start. Nonempty product image overrides and
`HULL_GUARD_TOOLCHAIN` apply to preparation and mode preflight. Absent exact
pinned bases are acquired before native validation and `--pull=never` builds.
Layer caches are reused. Reference preparation failure stops entries; an agent
preparation failure skips its modes, permits other entries and fails the run.
