# Open items

Updated: 2026-12-30

Open follow-ups and backlog. Each item names the record or change it comes
from. When an item closes, record the result there, then remove the item here.
The user reviewed every item on 2026-12-22 and dropped those that serve no
Windows or macOS use or add no information: record "Open items review
(2026-12-22)" in the archived validation record under `docs/validation/archive/hull-core.md`.

## Host runs of v1.3.0

The pending host runs live in [docs/validation/v1.3.md](../../../docs/validation/v1.3.md).
Record each result there. They cover:

- `tools/release-run.sh v1.3.0` on WSL and on the macOS Podman Machine, every
  product's modes in full, including `--guard` on SELinux, the image pull step
  and `SessionEngineTests`.
- Windows PowerShell 5.1 (`tools/windows-validate.ps1` against product trees,
  `tests/build_ps1_tests.ps1`) and the Apple Silicon checklist.
- Operator image rebuilds and `--hull-setup` refreshes, real-account checks for
  each product, `tools/mirror-validate.{sh,ps1}` on product trees, and the
  remaining change-specific checks listed in
  [v1.3.md](../../../docs/validation/v1.3.md).

Earlier pending modes and their evidence are archived in
[docs/validation/archive/hull-core.md](../../../docs/validation/archive/hull-core.md).

## Operator cutover steps

The local cutover merge is complete (`13637ce0`, archive sync `d347a4b2`), and
steps 1 to 3 are done on `4171d540`:

1. **Done (`4171d540`):** push `main` to GitHub and confirm the `verify` CI
   job passes on the pushed commit.
2. **Done:** rename the GitHub repository to `<owner>/hull`.
3. **Done:** update `origin` to `<owner>/hull` and rename the local checkout
   to `hull/`.
4. **Done locally (awaiting operator push of the 11 kits and `hull`):**
   - Unit A (`align-hull-repo-rename`): merged, pushed and verified at
     `ca79dca2` (inventory id is now `hull`).
   - Operator: tagged and pushed annotated `kit-ref-9` at `ca79dca2`.
   - Unit B (`adopt-kit-ref-9-and-sync-hull-rename`): propagated `kit-ref-9`
     into all 11 kits, synced `AGENTS.md` across all 11 kits and the workspace
     root, updated kit sibling lookups and `../openspec/README.md`, and
     updated this memory.
5. Smoke-test the `v1.3.0` candidates on the supported hosts (`x86_64`
   Windows/WSL and `aarch64` macOS Podman Machine), write `release-smoke.json`
   in the monorepo checkout, publish the annotated `v1.3.0` family release with
   `VERSION` and `CHANGELOG.md` at `1.3.0`, and verify the published release
   with `python3 -I tools/verify-published-release.py --repo <owner>/hull
   v1.3.0`.
6. Archive the six wrapper GitHub repositories (`hull-amber`, `hull-cobalt`,
   `hull-jade`, `hull-opal`, `hull-quartz`, `hull-slate`) once `v1.3.0` is
   verified; their shared code, tests and records are already in this
   monorepo.
7. Refresh host installations from the published `v1.3.0` product archives
   with `--hull-setup` or `--hull-qualify`, and retire the former wrapper
   installations and checkouts.

## bbrelay and its kit

- **bbrelay and bbrelay-toolchain host follow-ups:** macOS/Windows
  `--hull-toolchain restore`, Windows PowerShell 5.1 / 7
  `tests/build_ps1_tests.ps1` (including the Windows-only UNC case), and the
  remaining `x86_64` stress repeat of the `bbrelay`
  `test_removed_board_exits_2_with_one_bbrelay_line` and
  `test_removed_board_ends_a_unit_follow_with_the_removal_refusal` cases for
  the race fixed on `bbrelay` `main` `8f49066d` in
  `fix-bbrelay-follow-race-and-docs`. Hosted CI run `52131897768` passed on
  Python 3.9/3.12 at `8f49066d`, leaving only that `x86_64` stress repeat
  open. Records: `docs/validation/archive/hull-core.md`, "Windows x86_64
  bbrelay-toolchain v0.2.0 operator validation (2026-12-27)",
  and the bbrelay-toolchain and bbrelay validation records.
- **Open `bbrelay` Windows and macOS follow-ups:** `actionlint` on
  `bbrelay/.github/workflows/{ci,release}.yml`; a real multi-harness group
  run covering one unit through a failed round to archive, idle wake-ups per
  hour of each harness, the 3600 s and 260 s timeout checks, "No permission
  prompt on the CLI" and "No automatic loading" in
  Claude Code, Pi and Codex sessions, and "Explicit invocation in Codex"
  (`$bbrelay-*`); Q2 `bbrelay
  wait` latency for writes from a process on the macOS host and through WSL
  `/mnt/c`; and the Windows half of "Two hosts, one archive" (`tools/pack.py`
  under Windows Python with `core.autocrlf=true`) (the bbrelay validation record and `add-bbrelay`).

## Update checks and watches

- **2026-12-27 update check follow-ups:** see
  [Family update check (2026-12-27)](../../../docs/validation/archive/hull-core.md#family-update-check-2026-12-27).
  Held: `opencode` `2.6.7`; `openspec` `2.4.2` and `chardet` `2.2.3` at
  `2026-12-28T08:27Z`; `docgen-toolchain` `ubuntu:24.04` `541f4bc68ba6`,
  `ubuntu-snapshot` `20261226T000000Z` (with `20261227T000000Z` at
  `2026-12-28T12:00Z`), `pygments` `2.21.1` and `rpds-py` `2026.12.2`.
  Pending (`< 36h`): `rockylinux:9-ubi-init` `1b05109335cb` at
  `2026-12-28T18:55Z`, `amazonlinux:2023` Docker Hub push
  `~2026-12-28T13:30Z`. Proxy `502` unavailable rechecks:
  `dotnet/runtime-deps:10.0-noble` `14ef568e2950`,
  `www.powershellgallery.com`, `go.dev`, `api.adoptium.net`,
  `public.ecr.aws` and the Ubuntu USN feed.
- **`tar@7.5.24` security watch:** `openspec-toolchain` 2.4.1 ships
  `tar@7.5.24`; the 2026-12-27 check confirmed `@fission-ai/openspec` `2.4.2`
  still pins `skills` `1.10.1` (`tar@7.5.24`), so watch until an upstream
  release moves to `skills >= 1.11.0` (`openspec-toolchain` validation record, `docs/validation/archive/hull-core.md`, "Kit update check
  (2026-12-21)", [Family update check (2026-12-27)](../../../docs/validation/archive/hull-core.md#family-update-check-2026-12-27)).

## Candidate changes

- **Low-priority non-blocking follow-up: `copy_tree` in test fixture helpers
  (`virtiofs` -> `/hull-scratch`).** Running
  `python3 -B tools/parallel_tests.py test_product_tests test_products` from
  a `virtiofs` checkout with `HULL_TEST_TMPDIR` on `/hull-scratch` failed
  with 15 `shutil.Error ... Permission denied` errors from `copy_checkout`
  (`tests/test_products.py:78`); the full suite in that configuration hit 82
  such errors across fixture helpers in `test_update_check`,
  `test_products`, `test_parity`, `test_smoke_candidate`, `test_assemble`,
  `test_product_packaging` and `test_release_packaging` (all pass with
  `HULL_TEST_TMPDIR` on the workspace mount or from a native clone). Extend
  the metadata-free `copy_tree` helper from `tools/product-tests.py` and
  `tests/sandbox_profile.py` to the remaining fixture helpers.
- **Low-priority qualification proxy hardening:** `network/qualification_proxy.py`
  flips its `post-tls` phase at `len(counts) == 2`; single faults are all
  caught, and destination-separated attribution is optional later hardening
  against a simultaneous double fault noted during `add-local-egress-endpoints`.
  Record:
  [Change `add-local-egress-endpoints`](../../../docs/validation/archive/hull-core.md#change-add-local-egress-endpoints-2026-12-28).
- **`bbrelay` merge-only archiver no-op branch risk (`R1`):** if a
  repository's unit branch adds no commits beyond its base branch,
  `git merge --no-ff` creates no merge commit and `archiver_violations`
  refuses `done` unless base `HEAD` is already a merge commit containing the
  verified commit (`allow-units-without-openspec-change`,
  the bbrelay validation record).
- **ACLI deprecation** (`hull-opal`): the ACLI 1.3.43 help announces that
  Atlassian will deprecate ACLI in favor of the Teamwork Graph CLI (`twg`).
  Read-only check (2026-12-24): Atlassian shipped `twg` GA and introduced a
  unified Rovo CLI (`rovo`, currently Beta, bundling `twg`) as the direct
  successor to `acli rovodev`, while `acli` stays supported with no EOL date.
  Under the update admission policy (no Beta admissions), `hull-opal` remains
  on `acli` `1.3.43-stable` until `rovo` reaches stable GA and a dedicated
  change evaluates the move.
- **Repository URLs still using `hull-core`:**
  `products/hull-core/agent/policies/default.json` `sources` and the
  `project-egress-acl` spec examples still show `<owner>/hull-core` URLs
  (`align-hull-repo-rename` D9). GitHub redirects the old URL and the ACL
  examples do not depend on the repository name; update them in a later
  change.
- **Kit OpenSpec specs still naming sibling `hull-core`:**
  `openspec-toolchain/openspec/specs/openspec-toolchain/spec.md` (lines 38,
  41) and `bbrelay-toolchain/openspec/specs/bbrelay-toolchain/spec.md` (lines
  111, 114, 118) still name the sibling `hull-core` directory while their
  tests look for `hull` (`adopt-kit-ref-9-and-sync-hull-rename`). Update them
  in dedicated kit OpenSpec changes (and optionally make
  `toolchain-kit/test_reference_copy.py.in` skip when `git` is absent in a
  future `kit-ref-N`).
- **Low-priority non-blocking audit-remediation follow-ups:** in `hull`,
  `docs/templates/windows.md.tmpl` `native.forwarded_env` and
  `tools/render_docs.py --help-only` fixture layout; resolving a relative
  `HULL_REFERENCE_DIR` in kit unit tests; adding a Podman Machine recreation
  note to `powershell-toolchain/README.md`; dropping Windows-only
  `--hull-install` from `node-toolchain`/`rust-toolchain` macOS prerequisites;
  and deciding in `hull` whether `toolchain-kit-storage` "Smoke tests
  refuse an older Hull" applies to kits without cache/scratch variables and
  whether `toolchain-releases` notes archive-only smoke tests like
  `docgen-toolchain`. Record:
  [Validation record](../../../docs/validation/archive/hull-core.md#audit-remediation-closure-and-shared-memory-sync-2026-12-27).
