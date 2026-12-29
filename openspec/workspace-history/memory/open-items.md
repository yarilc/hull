# Open items

Updated: 2026-12-29

Open follow-ups and backlog. Each item names the record or change it comes
from. When an item closes, record the result there, then remove the item here.
The user reviewed every item on 2026-12-22 and dropped those that serve no
Windows or macOS use or add no information: record "Open items review
(2026-12-22)" in `hull-core` `docs/validation.md`.

## Host runs of the next product release

They resolve every pending host follow-up from `hull-ref-19` to the new
reference ("Open items review (2026-12-22)"). Record them in the new release
record.
- **Next reference tag (`hull-ref-25`) and six-wrapper adoption:** once
  `hull-core` `main` (carrying `support-large-mirror-indexes`,
  `add-local-egress-endpoints`, `add-audited-network-mode`, and the
  `tests/test_tls_proxy.py` fixture isolation fix) is pushed and passes hosted
  CI, tag `hull-ref-25` per `docs/propagation.md` and adopt across all six
  wrappers (`hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`,
  `hull-quartz`, `hull-slate`). During wrapper adoption, extend mode-branching
  hooks in `hull-quartz/agent/launcher.sh` and `hull-slate/agent/launcher.sh`
  (`HULL_QUARTZ_PROVIDER` / `HULL_SLATE_PROVIDER`, `OPENAI_BASE_URL`,
  `AZURE_OPENAI_BASE_URL`) for `audited` (and local endpoint use as
  appropriate); `hull-cobalt` (`GODEBUG=tlsechgrease=0`) and `hull-jade`
  (`sandbox_mode="danger-full-access"`, `--no-daemon`) already activate under
  `restricted=1`. After push and CI, rerun `--hull-setup` on each host/wrapper
  to rebuild the egress proxy and session engine images and requalify (no agent
  runtime image or C guard rebuild required).
- **`support-large-mirror-indexes` host checks:** confirm the hosted CI run ID
  for `083800ab` if needed; run the unavailable `--qualification`, `--network`
  and 256 MiB proxy load checks on WSL and the macOS Podman Machine at the next
  release host runs; run `bash tools/mirror-validate.sh` on WSL or the Windows
  Podman Machine with an npm profile for `registry.npmjs.org` (`--hull-mirror
  verify` and `npm install next typescript`).
  [Record](../../../docs/validation.md#change-support-large-mirror-indexes-2026-12-28).
- **`add-local-egress-endpoints` host checks:** runner modes `--network`,
  `--qualification` and `--network-policy` on WSL and the macOS Podman Machine
  (including `host.containers.internal` across pasta, slirp4netns and gvproxy);
  an operator check with a real local inference server over plain HTTP and
  HTTPS with a private CA through `TRUST_HOST_CA` in `mirror` and provider
  sessions; and `--hull-local add|list|remove|help` via the managed macOS
  command and Windows PowerShell 5.1.
  [Record](../../../docs/validation.md#change-add-local-egress-endpoints-2026-12-28).
- **`add-audited-network-mode` host checks:** selected runner modes (`--setup`,
  `--setup-runtime`, `--qualification`, `--wrapper`, default,
  `--network-feasibility`, `--network-policy`, `--mux`, `--guard`, `--network`)
  on WSL and the macOS Podman Machine; task 4.3 engine runtime case
  (`test_egress_session_engine_proxy_environment_readiness_nested_and_build`)
  and recording the observed design D7 Buildah `--network=host` `RUN` proxy-var
  propagation (updating docs if the observation differs from the conservative
  `--build-arg` note); task 6.4 `audited` qualification (all three phases:
  `shared`, `isolated`, `tls`) and network runtime cases; an operator live check
  of an `audited` session with real public hosts (web fetch, release download
  and `podman pull` from a public registry in the session engine, reviewed with
  `--hull-netlog --summary`); an operator check of `podman pull` in a `mirror`
  session with and without a registry tunnel grant; `<P>_NETWORK=audited` via
  the managed macOS command and Windows PowerShell 5.1; and an agent wrapper's
  `audited` session with real authentication after adoption.
  [Record](../../../docs/validation.md#change-add-audited-network-mode-2026-12-29).
- **`hull-ref-24` / `preserve-login-shell-path` / `adopt-hull-ref-24` host
  checks:** rebuilt `hull-jade` already confirmed live Codex default
  `/bin/sh -lc` with `bbrelay` without `allow_login_shell=false`; pending are
  the explicit `hull-fetch` login-shell check, any remaining wrapper rebuilds
  on each host, and
  `bash tools/adoption-run.sh <wrapper> hull-ref-23 hull-ref-24` for all six
  wrappers.
- **`hull-jade` `disable-codex-daemon-in-all-modes` remaining host checks:**
  group-5 runtime checks (`tests/run-runtime.sh` and `--wrapper`) on WSL and
  the macOS Podman Machine at the next product release run; explicit `exec`
  and native-sandbox check in `unrestricted`; and an explicit
  stale-qualification refusal check on a managed restricted installation
  (`hull-jade/docs/validation.md`, "Host validation and CI:
  `disable-codex-daemon-in-all-modes` (2026-12-28)").
- **Pre-existing sibling preview budget:** `hull-core`'s
  `test_render_preview_against_sibling_wrappers` fails on the current
  `hull-quartz` `README.md` preview (165 lines against the 160-line budget;
  `add-audited-network-mode` compacted `docs/templates/README.md.tmpl` from 91
  to 89 lines, reducing the preview from 166 to 165 lines; still above the
  160-line cap; `hull-quartz/agent/readme-notes.md` remains untouched).
- `tools/release-run.sh <new reference>` on WSL and on the macOS Podman
  Machine, all modes in full. Follow the [host run procedure](../../../docs/propagation.md#releases).
  They cover the whole `--guard` mode
  (`fix-non-dumpable-guard-tests`, `add-relay-memory-denial-test`,
  `drop-unguarded-vsock-control`), the mirror
  CONNECT gate and mirror runtime case (`add-acl-tunnel-grants`) and the
  engine cases (`always-start-session-engine`,
  `tune-session-engine-capacity`,
  [`align-nested-task-limit`](../../../docs/validation.md#change-align-nested-task-limit-2026-12-23)).
  - On the macOS Podman Machine (SELinux), check that the guard tests'
    privileged observer works. If an engine refuses it, a new change decides.
  - `test_existing_late_sockets_and_aliases_across_bind_roots` must pass in
    `--guard`; on the macOS Podman Machine it is its first run under SELinux
    past the control.
  - Follow the procedure's image pull step on each host and record the
    images it pulled ("Mac host run procedure fixes (2026-12-22)", "Host
    run follow-ups review (2026-12-23)").
  - [Host and harness validation](../../../docs/validation.md#change-host-runs-on-wsl-and-macos-2026-12-22).
- `tools/adoption-run.sh` for each wrapper from `hull-ref-15` to the new
  reference, on WSL or the macOS Podman Machine. It covers the
  `hull-ref-21` adoptions' unavailable cases:
  `SessionEngineTests`, the full `--setup-runtime`, `--qualification` and
  `--network`, and the `RuntimeTests` cases that need three containers. They
  cover the `hull-opal` qualification and network modes against its current
  Rovo Dev policy, the `hull-cobalt` cases of "Antigravity CLI update
  (2026-12-20)", and the eight updated provider cleanup cases of
  [Change `fix-wrapper-netlog-runtime-cleanup`](../../../docs/validation.md#change-fix-wrapper-netlog-runtime-cleanup-2026-12-24)
  across `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-quartz` and
  `hull-slate`. It also covers the `hull-ref-23` wrapper adoptions
  (`share-runtime-cases`, and `share-common-runtime-tests` including
  `test_containerized_caller_with_remapped_socket` and
  `test_concurrent_reservation_with_stopped_container`), `hull-jade`
  `add-jade-nano-editor` (the bare `bwrap` check
  `test_tools_and_codex_sandbox_without_capabilities` and `--wrapper`),
  `hull-quartz` `fix-quartz-fd-warning` (`SessionEngineTests` and the full
  `--network`), and `hull-cobalt`
  `disable-grease-ech-in-restricted-sessions` (the deferred `--network`,
  `--qualification` runtime, `--setup-runtime`, and default/engine modes).
- Windows: `tools/windows-validate.ps1` on Windows PowerShell 5.1 from `main`
  (the Node.js 24.24.0 recipe and the renamed `tests/windows/shim_tests.ps1`
  labels), which also covers the six wrappers' `hull-ref-23` adoption
  follow-ups. For `hull-quartz`, refresh a managed Windows installation to
  confirm warning-free provider startup (`hull-quartz` `docs/validation.md`,
  "Change: `fix-quartz-fd-warning` (2026-12-24)").
- On each remaining operator host, run the 2026-12-27 image rebuilds
  (`HULL_<P>_MAINTENANCE=1 ./hull-<p>.sh --hull-build`) and rerun
  `--hull-setup` or `--hull-qualify` for `hull-jade` Codex `0.180.0`,
  `hull-cobalt` `agy` `1.6.4` and `hull-quartz` Pi `1.12.0` (without
  `PI_TELEMETRY=0`). Run the real-account checks for Codex, Antigravity and
  Pi named there; no real-key `gemini-api` check is listed. Verify
  `tools/mirror-validate.{sh,ps1}` against the live AL2023 repository and
  nested DNF install for GUID `1440aede5294`; cover the `rust-toolchain`
  `1.101.0` smoke tests on `x86_64` and `aarch64` and Windows PowerShell 5.1
  at the next kit release. Record: [Family update check (2026-12-27)](../../../docs/validation.md#family-update-check-2026-12-27).
  For `hull-cobalt`, verify the authenticated `google-account` provider
  session with `agy` `1.6.4` without passing `GODEBUG` manually
  (`hull-cobalt` `docs/validation.md`, "Antigravity CLI update (2026-12-27)").
- Mac: the Apple Silicon checklist, and the candidate self-check and
  published-release verifier for the seven products (`verify-archives-on-macos`).
- Engine sessions on Windows and on the Mac (`always-start-session-engine`),
  in one pass per host with the installed release: a default session and
  one with `<P>_ENGINE=0` (`$env:<P>_ENGINE='0'` on Windows), each timed,
  unrestricted and offline, next to the S2 results. On the Mac, also add
  the first image toolchain from another shell during a session and run it
  there without a restart. For `hull-jade`, open a session after rebuilding
  and run `git commit` without `-m` in a disposable repository to confirm
  `nano` opens with no history-directory warning (`hull-jade`
  `docs/validation.md`, "Change: `add-jade-nano-editor` (2026-12-24)").
  Record: "Host run follow-ups review (2026-12-23)".
- In the next host runs, check the remediated container and recovery paths:
  container rebuilds on `hull-amber` and `hull-opal` (corporate CA `build-ca`
  secret), and on `hull-slate` and `hull-quartz` (`/etc/nanorc`
  `unset historylog`); Windows PowerShell 5.1 `tests/build_ps1_tests.ps1`
  (including read-only recipe checks); and macOS/Windows recreated Podman
  Machine `--hull-toolchain restore` plus surviving host mirror profile checks
  across the aligned kits.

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
  open. Records: `hull-core` `docs/validation.md`, "Windows x86_64
  bbrelay-toolchain v0.2.0 operator validation (2026-12-27)",
  `bbrelay-toolchain` `docs/validation.md`, and `bbrelay`
  `docs/validation.md`.
- **Open `bbrelay` Windows and macOS follow-ups:** `actionlint` on
  `bbrelay/.github/workflows/{ci,release}.yml`; a real multi-harness group
  run covering one unit through a failed round to archive, idle wake-ups per
  hour of each harness, the 3600 s and 260 s timeout checks, "No permission
  prompt on the CLI" and "No automatic loading" in
  Claude Code, Pi and Codex sessions, and "Explicit invocation in Codex"
  (`$bbrelay-*`); Q2 `bbrelay
  wait` latency for writes from a process on the macOS host and through WSL
  `/mnt/c`; and the Windows half of "Two hosts, one archive" (`tools/pack.py`
  under Windows Python with `core.autocrlf=true`) (`bbrelay`
  `docs/validation.md` and `add-bbrelay`).

## Update checks and watches

- **2026-12-27 update check follow-ups:** see
  [Family update check (2026-12-27)](../../../docs/validation.md#family-update-check-2026-12-27).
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
  release moves to `skills >= 1.11.0` (`openspec-toolchain`
  `docs/validation.md`, `hull-core` `docs/validation.md`, "Kit update check
  (2026-12-21)", [Family update check (2026-12-27)](../../../docs/validation.md#family-update-check-2026-12-27)).

## Candidate changes

- **Low-priority qualification proxy hardening:** `network/qualification_proxy.py`
  flips its `post-tls` phase at `len(counts) == 2`; single faults are all
  caught, and destination-separated attribution is optional later hardening
  against a simultaneous double fault noted during `add-local-egress-endpoints`.
  Record:
  [Change `add-local-egress-endpoints`](../../../docs/validation.md#change-add-local-egress-endpoints-2026-12-28).
- **`bbrelay` merge-only archiver no-op branch risk (`R1`):** if a
  repository's unit branch adds no commits beyond its base branch,
  `git merge --no-ff` creates no merge commit and `archiver_violations`
  refuses `done` unless base `HEAD` is already a merge commit containing the
  verified commit (`allow-units-without-openspec-change`,
  `bbrelay/docs/validation.md`).
- **ACLI deprecation** (`hull-opal`): the ACLI 1.3.43 help announces that
  Atlassian will deprecate ACLI in favor of the Teamwork Graph CLI (`twg`).
  Read-only check (2026-12-24): Atlassian shipped `twg` GA and introduced a
  unified Rovo CLI (`rovo`, currently Beta, bundling `twg`) as the direct
  successor to `acli rovodev`, while `acli` stays supported with no EOL date.
  Under the update admission policy (no Beta admissions), `hull-opal` remains
  on `acli` `1.3.43-stable` until `rovo` reaches stable GA and a dedicated
  change evaluates the move.
- **Low-priority polish deferred from `polish-align-wrapper-specs-followups`**:
  drop redundant `ENV EDITOR=nano` / `VISUAL=nano` lines from the four
  `Containerfile`s (`hull-core`, `hull-amber`, `hull-cobalt`, `hull-opal`) and
  the matching sentences in `hull-core/AGENTS.md` and `hull-amber/AGENTS.md`
  (only those two carry the sentence) at the next routine image maintenance
  rebuild. Record:
  [Change `polish-align-wrapper-specs-followups`](../../../docs/validation.md#change-polish-align-wrapper-specs-followups-2026-12-24).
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
  [Validation record](../../../docs/validation.md#audit-remediation-closure-and-shared-memory-sync-2026-12-27).
