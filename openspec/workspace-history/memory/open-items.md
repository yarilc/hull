# Open items

Updated: 2026-12-29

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

The local merge is complete (`13637ce0`, archive sync `d347a4b2`); the
operator carries out this sequence when pushing and cutting over GitHub:

1. Push `main` to GitHub and confirm the `verify` CI job passes on the pushed
   commit.
2. Rename the `hull-core` GitHub repository to `hull` (update repository
   references and keep the checks/rulesets as GitHub requires).
3. Update `origin` in every local clone to the renamed repository and move
   branch protection if needed.
4. Sync the `AGENTS.md` "Family workspace" block after the rename: edit the
   block in the renamed checkout, run `python3 -I tools/parity.py sync` into
   the eleven kit checkouts and workspace root, commit the block in each kit,
   and adopt a `kit-ref-N` that names the new sibling directory (`hull`
   instead of `hull-core`); update the inventory id to `hull` if wanted.
5. Smoke-test the `v1.3.0` candidates on the supported hosts (`x86_64`
   Windows/WSL and `aarch64` macOS Podman Machine), write `release-smoke.json`
   in `hull-core`, publish the annotated `v1.3.0` family release with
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
  (`virtiofs` -> `/hull-scratch`).** The metadata-free `copy_tree` helper
  added to `tools/product-tests.py` and `tests/sandbox_profile.py` in
  `complete-hull-monorepo-cutover` (task 12.1) does not yet cover the
  remaining test fixture helpers that still use `shutil.copytree` /
  `shutil.copy2` (for example `tests/test_products.py`,
  `tests/test_product_tests.py`, `tests/test_alignment.py`,
  `tests/test_setup.py`, `tests/test_render_docs.py`, and the product test
  overlays). Copying from a `virtiofs` checkout into `/hull-scratch` can
  still fail with `EACCES` on `security.selinux`; extend the helper there.
  Record:
  [Phase 3 verification](../../changes/archive/2026-12-29-complete-hull-monorepo-cutover/verification.md).
- **Low-priority non-blocking follow-up: Bash 5.1.8 multiline `declare -p
  COMP_WORDBREAKS` in `_hook_snapshot` on Rocky 9.** On Rocky Linux 9's
  Bash 5.1.8, `declare -p COMP_WORDBREAKS` can emit a multiline declaration
  that `tools/assemble.py`'s `_hook_snapshot` parser rejects (it expects
  one-line `declare -... name=` records); teach the snapshot parser
  multiline values or normalize its output. Record:
  [Phase 3 verification](../../changes/archive/2026-12-29-complete-hull-monorepo-cutover/verification.md).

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
- **Low-priority non-blocking audit-remediation follow-ups:** in `hull-core`,
  `docs/templates/windows.md.tmpl` `native.forwarded_env` and
  `tools/render_docs.py --help-only` fixture layout; resolving a relative
  `HULL_REFERENCE_DIR` in kit unit tests; adding a Podman Machine recreation
  note to `powershell-toolchain/README.md`; dropping Windows-only
  `--hull-install` from `node-toolchain`/`rust-toolchain` macOS prerequisites;
  and deciding in `hull-core` whether `toolchain-kit-storage` "Smoke tests
  refuse an older Hull" applies to kits without cache/scratch variables and
  whether `toolchain-releases` notes archive-only smoke tests like
  `docgen-toolchain`. Record:
  [Validation record](../../../docs/validation/archive/hull-core.md#audit-remediation-closure-and-shared-memory-sync-2026-12-27).
