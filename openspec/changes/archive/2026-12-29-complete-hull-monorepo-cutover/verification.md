# Verification

Validated on 2026-12-29 for `complete-hull-monorepo-cutover` on branch
`complete-hull-monorepo-cutover` from `main` at
`b8e149baf492a129fbb02b6f080cf6a39ad870bc`.

## Starting state and session

Branch commits: `49f24c7` (proposal), `3849d8b` (task group 1), `f33afc9`
(group 2), `7b6b813` (group 3), `c1cdc64` (group 4), `e77f8b4` (group 5),
`0680b0f` (group 6), `396f9ec` (group 7), `e7bffb5` (group 8), `890738c`
(group 9), `041791a` (verification fixes). `041791a` corrects three checks
found by the first full run: `tools/legacy-names.py` ignores a main spec
retired by an active change's REMOVED-only delta (the old
`reference-propagation` spec awaits the archive sync), `tests/test_areas.py`
runs the full checklist against a clean commit range, and
`tests/test_release_packaging.py` creates the parent directory of its
working-tree-only validation link.

Session: Linux `aarch64`, host Python 3.11.2, workspace on `virtiofs`,
rootless Podman server 6.2.1 reached over TCP
(`CONTAINER_HOST=tcp://127.0.0.1:2375`), `SELinux=false`. Cached images
included `localhost/hull-core:latest` (Python 3.11.2, git 2.39.5),
`localhost/al2023-systemd:1.1.0` (Python 3.9.25),
`localhost/powershell:1.1.0`, the pinned ShellCheck image and
actionlint 1.7.7. Host Python in this session denies `AF_UNIX` binds; the
full unit and product suites ran in `localhost/hull-core:latest` as the
non-root user (`--userns=keep-id --user 501:1000`) with the checkout mounted
read-only and private tmpfs storage, as earlier records did. Containers ran
one or two at a time on the shared engine.

## Selection

`python3 -I tools/select-tests.py main` printed 163 changed paths at tier
default and selected everything because `tests/run-runtime.sh`,
`tests/sandbox_profile.py` and shared fixtures are in `full`. Its output
follows; map SHA-256 is
`0e81877fb572548402c7f09f35fc605e4ff33a82cb76d7ed98ef0f199544d4fb`
(the same value as `sha256sum tools/test-areas.json`).

```text
163 changed paths since main (working tree), tier default
Images:
  localhost/hull-core:latest
  localhost/hull-core-guard-toolchain:development
Prepare:
  podman build --pull=never --tag localhost/hull-core-engine:latest launcher/engine
Unit tests:
  python3 -B tools/parallel_tests.py
Lint:
  bash tools/shellcheck.sh .
  bash tools/powershell.sh .
  compile with Python 3.9 (Rocky 9 image): .github/scripts/package_release.py tests/engine_runtime_cases.py tests/sandbox_profile.py tests/test_alignment.py tests/test_areas.py tests/test_assemble.py tests/test_legacy_names.py tests/test_mirror_validate.py tests/test_parity.py tests/test_privacy.py tests/test_product_packaging.py tests/test_product_tests.py tests/test_products.py tests/test_release_packaging.py tests/test_release_run.py tests/test_render_docs.py tests/test_smoke_candidate.py tests/test_update_check.py tests/test_verify_published_release.py tools/areas.py tools/assemble.py tools/legacy-names.py tools/parity.py tools/product-tests.py tools/render_docs.py tools/select-tests.py tools/update-check.py tools/verify-published-release.py
Checks:
  git diff --check
  python3 -I tools/parity.py check block
  python3 -I tools/render_docs.py --check
  python3 -I tools/legacy-names.py
  python3 -I tools/assemble.py check
  python3 -I tools/product-tests.py --product hull-core
  python3 -I tools/product-tests.py --product hull-amber
  python3 -I tools/product-tests.py --product hull-cobalt
  python3 -I tools/product-tests.py --product hull-jade
  python3 -I tools/product-tests.py --product hull-opal
  python3 -I tools/product-tests.py --product hull-quartz
  python3 -I tools/product-tests.py --product hull-slate
  python3 -I -B .github/scripts/package_release.py --report-smoke
  podman run --rm -v "$PWD/toolchain-kit:$PWD/toolchain-kit:ro" -w "$PWD/toolchain-kit" docker.io/rhysd/actionlint:1.7.7 -no-color .github/workflows/ci.yml .github/workflows/release.yml
  openspec validate complete-hull-monorepo-cutover --strict
Runner modes:
  python3 -I tools/product-tests.py --product hull-core --mode setup
  python3 -I tools/product-tests.py --product hull-core --mode setup-runtime
  python3 -I tools/product-tests.py --product hull-core --mode qualification
  python3 -I tools/product-tests.py --product hull-core --mode wrapper
  python3 -I tools/product-tests.py --product hull-core --mode runtime
  python3 -I tools/product-tests.py --product hull-core --mode network-feasibility
  python3 -I tools/product-tests.py --product hull-core --mode network-policy
  python3 -I tools/product-tests.py --product hull-core --mode mux
  python3 -I tools/product-tests.py --product hull-core --mode guard
  python3 -I tools/product-tests.py --product hull-core --mode network
Manual:
  on a Windows host, from hull-core: .\tools\windows-validate.ps1 -Checkout <the Windows checkout>, on Windows PowerShell 5.1
  copy the Darwin dispatch from the reference Bash entry into the wrapper Bash entry, then verify setup and launch on Apple Silicon with rootless libkrun using the docs/macos.md checklist
Selects everything: .containerignore (no area of tools/test-areas.json covers it)
Selects everything: Containerfile (no area of tools/test-areas.json covers it)
Selects everything: agent/help.txt (no area of tools/test-areas.json covers it)
Selects everything: agent/launcher.sh (no area of tools/test-areas.json covers it)
Selects everything: agent/policies/default.json (no area of tools/test-areas.json covers it)
Selects everything: agent/profile.json (no area of tools/test-areas.json covers it)
Selects everything: agent/readme-notes.md (no area of tools/test-areas.json covers it)
Selects everything: agent/setup-notes.md (no area of tools/test-areas.json covers it)
Selects everything: help/acl.txt (no area of tools/test-areas.json covers it)
Selects everything: help/cache.txt (no area of tools/test-areas.json covers it)
Selects everything: help/local.txt (no area of tools/test-areas.json covers it)
Selects everything: help/main.txt (no area of tools/test-areas.json covers it)
Selects everything: help/mirror.txt (no area of tools/test-areas.json covers it)
Selects everything: help/netlog.txt (no area of tools/test-areas.json covers it)
Selects everything: help/toolchain.txt (no area of tools/test-areas.json covers it)
Selects everything: hull-core.sh (no area of tools/test-areas.json covers it)
Selects everything: tools/adoption-run.sh (no area of tools/test-areas.json covers it)
Selects everything: tools/propagate.py (no area of tools/test-areas.json covers it)
Selects everything: tools/spec-classes.json (no area of tools/test-areas.json covers it)
Selects everything: tests/fixtures/agent/help/main.txt (listed in "full")
Selects everything: tests/fixtures/shell-agent/help/main.txt (listed in "full")
Selects everything: tests/run-runtime.sh (listed in "full")
Selects everything: tests/sandbox_profile.py (listed in "full")
map sha256 0e81877fb572548402c7f09f35fc605e4ff33a82cb76d7ed98ef0f199544d4fb
```

## Unit and product suites

| Check | Result |
| --- | --- |
| Unit suite in `localhost/hull-core:latest` (`python3 -B tools/parallel_tests.py`) | `Ran 1555 tests in 191.625s with 4 workers`, `FAILED (failures=3, skipped=108)`, exit 1. The three failures are the session's SELinux-label baseline: both layouts of `test_launcher.LauncherHostStateTests.test_selinux_launch_labels_only_the_directories_it_creates` and `test_setup.SetupTests.test_selinux_smoke_labels_only_its_disposable_workspace` (`selinux=True`). The same three fail on `main` in the same container and session (focused baseline: `Ran 3 tests in 3.727s`, `FAILED (failures=3)`). No change-specific failure. |
| `python3 -I tools/product-tests.py --product all` in the same container | Exit 0: `hull-amber` `Ran 105 tests in 10.142s`, `OK (skipped=50)`; `hull-cobalt` `Ran 124 tests in 31.535s`, `OK (skipped=57)`; `hull-core` `Ran 32 tests in 5.709s`, `OK`; `hull-jade` `Ran 112 tests in 24.907s`, `OK (skipped=52)`; `hull-opal` `Ran 122 tests in 17.336s`, `OK (skipped=45)`; `hull-quartz` `Ran 121 tests in 32.389s`, `OK (skipped=53)`; `hull-slate` `Ran 116 tests in 28.632s`, `OK (skipped=53)`. |
| Python 3.9 compile of the 28 selected Python files in `localhost/al2023-systemd:1.1.0` | `PY39_COMPILE_OK 28`, exit 0. |

## Checks

| Check | Result |
| --- | --- |
| `python3 -I tools/assemble.py check` | Exit 0. |
| `python3 -I tools/render_docs.py --check` | Exit 0. |
| `python3 -I tools/legacy-names.py .` | Exit 0, no output, on the branch and on the scratch copy with the change's specs synced. |
| `python3 -I tools/parity.py check block` | `block: aligned`, `claude: aligned`; exit 0. |
| `python3 -I tools/update-check.py inventory` | Exit 0; `Inventory gaps` and `Copies that differ` empty. |
| `python3 -I -B .github/scripts/package_release.py --report-smoke` | Exit 0; reports all 14 product/architecture pairs as missing (no run recorded). |
| `git diff --check main` | Exit 0. |
| `python3 -I -B .github/scripts/package_release.py --check-version` | `hull-core 1.2.0`, exit 0. |
| `openspec validate complete-hull-monorepo-cutover --strict` | `Change 'complete-hull-monorepo-cutover' is valid`, exit 0. |
| `openspec validate --specs` | `Totals: 52 passed, 0 failed (52 items)`, exit 0. |
| `openspec validate --specs --strict` | `Totals: 40 passed, 12 failed (52 items)`, exit 1; the 12 failures are the earlier long-requirement specs: `container-isolation`, `container-launcher`, `container-setup`, `dependency-mirror`, `host-ca-trust`, `macos-launcher`, `network-egress`, `persistent-state`, `session-container-engine`, `toolchain-library`, `windows-installation`, `windows-launcher`. |
| `bash tools/shellcheck.sh .` | Exit 0, including the generated launcher of every product; only the Podman platform-mismatch warning (`linux/amd64` on `linux/arm64`). |
| `bash tools/powershell.sh .` | Exit 0; PSScriptAnalyzer and shim tests: `78 cases, 0 failed`; smoke helper tests: `5 cases, 0 failed`. |
| Selector actionlint on `toolchain-kit/.github/workflows/{ci,release}.yml` | Exit 0, no output. |
| Additional actionlint on root `.github/workflows/release.yml` | Exit 0. Root `ci.yml` reports only the pre-existing SC2016 info also present on `main`; it is unchanged and outside the selector's workflow check. |
| `git diff --check main` and whitespace scan | Exit 0. |

## Packaging, archive identities and functional digests

At `SOURCE_DATE_EPOCH=1798580258` (the HEAD commit time),
`python3 -I -B .github/scripts/package_release.py --product all --output-dir <scratch>`
exited 0 and wrote 14 archives plus `SHA256SUMS` with 14 filename-sorted
lines, `LC_ALL=C sort -c -k2,2` passed, and no archive contains a
`docs/validation` member. `sha256sum -c SHA256SUMS` reported 14 OK.
`--verify-archives` verified all seven product archive pairs (92 to 94 files
each), with identical trees, complete manifests and passing
`--hull-version` and `--hull-help`.

| Product | Archive | Bytes | SHA-256 |
| --- | --- | --- | --- |
| hull-amber | `hull-amber-v1.2.0.tar.gz` | 396781 | `5c609a0584133c596130385ef049c1f0e216ab1807d92f647e349095ef48e15a` |
| hull-amber | `hull-amber-v1.2.0.zip` | 1450626 | `06e959e9d5d95eab93c8da25f1331db9daf05a5f7f522743ae0e2fe489da3742` |
| hull-cobalt | `hull-cobalt-v1.2.0.tar.gz` | 404230 | `20d13943638f9c4d9b42388662476eec49428d58094d8cc47449ae04352d3171` |
| hull-cobalt | `hull-cobalt-v1.2.0.zip` | 1473159 | `fd3d948aa5c1d29b800ea2db218380482143328e35da4d82f81f001c55804527` |
| hull-core | `hull-core-v1.2.0.tar.gz` | 392018 | `580130086e9928a5b1166cbe9362d5babad84d3b20e48c789801de829b7fb6dc` |
| hull-core | `hull-core-v1.2.0.zip` | 1436582 | `e2c22af5b6e11831a9eb59f9e80a0a392401147a09594fa75704513c44819149` |
| hull-jade | `hull-jade-v1.2.0.tar.gz` | 398729 | `b808bed1f21e80475abbfcd459ff923267c72ed2503f741b7827177853422fc9` |
| hull-jade | `hull-jade-v1.2.0.zip` | 1455955 | `87a76cfaab3a3557d65aad21f2a4674e829544dd64c6e06f0008e85d3d0fc9ab` |
| hull-opal | `hull-opal-v1.2.0.tar.gz` | 399975 | `68d95b5deba2d872d494cf183d4581aed17cfa51080e5e857bb23799c5065cda` |
| hull-opal | `hull-opal-v1.2.0.zip` | 1460444 | `ef692cdbc44a5bbe5bd79792a3231160970eeacfba0dbb6627c63de53591365c` |
| hull-quartz | `hull-quartz-v1.2.0.tar.gz` | 404549 | `22361c183b32c2df866d976bed0d292e3f5871484b53d3f5af6ca4df61d5040f` |
| hull-quartz | `hull-quartz-v1.2.0.zip` | 1477086 | `3678c8cebe724f611cf34ef0f3b97e2b0c97cfee4684aecbcfde999062ace198` |
| hull-slate | `hull-slate-v1.2.0.tar.gz` | 406633 | `e35d68cffff4e57fa0ca64cf9c0b61ad8ff23dac05c50ba70090f6bb9048e5ff` |
| hull-slate | `hull-slate-v1.2.0.zip` | 1482448 | `e8ec050b25d4620b30821871686fa3159bd2fb56e12f13c7c4eba16a32e542b8` |

`SHA256SUMS` (`1251` bytes) has SHA-256
`7ae18a45aecf10028db288eaa996903f5843333ead7bfd91b1bee43ed4b3298f`.
`VERSION` remains `1.2.0` on this branch; the family `v1.3.0` release bump
is an operator release step.

Functional payload digests (`--verify-archives`, printed per product):
`hull-amber` `17ae65241a2d02474985d8f9514eb10b6900dca3f44e02faae30e93b6d4cdd47`
(93 files), `hull-cobalt`
`e3826f8864208b5294d7eafb9b7ecbd682afb68c033fa6ead14d7f31624cb1b5`
(94), `hull-core`
`bb28fb32fc572027fa70f70460f66b65eb9992c58c1226833a5f9fd82ac3c134`
(92), `hull-jade`
`59e27617105eb507f0ce453463fe7cfcd08efe1a389ef0bb0a0a9b80a5342e5e`
(93), `hull-opal`
`1a2775e72bae0eae98c3a1546cde3fa1d3e0003cb6f34f9da1cde14fe37111c1`
(93), `hull-quartz`
`2f4665f6a78199aecc1f64ce470026442ecf2acfce10fbeaa0394bb10c880492`
(94), `hull-slate`
`9a7d328b67c2e1e60568617d5f6289465c4225d91d82b82e25df043875c72cf4`
(94).

## Images and runner modes

| Item | Result |
| --- | --- |
| Product image builds (`python3 -I tools/product-tests.py --product all --build`) | **Unavailable in this session**: all seven products exited 1 before any build with `<name>: remote TCP/SSH Podman contexts are not supported; use a local Unix socket`. The session has only the TCP Podman service, no local Unix socket, and its seccomp policy denies `AF_UNIX` binds. |
| Agent product runner modes (`python3 -I tools/product-tests.py --product <agent> --mode <mode>`) | **Unavailable**: the six agent images (`localhost/hull-<agent>:latest`) are missing; `--product all --mode setup` exits 1 naming each missing image and its `--hull-build` command. No agent image was built because builds are unavailable above. |
| `hull-core` runner modes (`python3 -I tools/product-tests.py --product hull-core --mode <mode>`) | **Unavailable**: `--product hull-core --mode setup` exited 1 during fixture creation with `PermissionError: [Errno 13] Permission denied` on the engine volume path `/var/lib/hull-engine/storage/volumes/.../_data/hull-fixture-...` because the remote TCP Podman service's volume path is not writable by the test container user, and session launches on this context are refused as remote TCP/SSH contexts. |
| `podman image inspect` layer comparison | **Unavailable**: no product image was built. |

These are covered by the `v1.3.0` host runs in
[docs/validation/v1.3.md](../../../docs/validation/v1.3.md).

**Checks that shared an engine.** The rootless Podman 6.2.1 server over TCP
served every container invocation: the ShellCheck, PowerShell, actionlint
and Python 3.9 compile containers ran one at a time; the unit and product
suite containers ran as non-root with read-only checkout mounts and private
tmpfs storage, at most two containers concurrently; the final runner-mode
attempt and focused `main` baseline shared the same engine. Host checks
(packaging, `git diff --check`, selector, OpenSpec, inventory) used no
container. All container mounts were read-only except private tmpfs, and no
engine image was built.

## Changelog review list

Every wrapper `[Unreleased]` section was read read-only from the existing
wrapper checkouts:

- **Merged with product prefix:** `hull-amber`: Host CA for the Claude Code
  install; Guides. `hull-cobalt`: Telemetry and restricted-session
  disclosure; Guide corrections; `agy` 1.6.1 TLS GREASE ECH in restricted
  sessions; Pin Antigravity CLI `1.6.4`. `hull-jade`: Pin Codex `0.180.0`;
  Codex always runs embedded; Guide corrections and image rebuild; Terminal
  editor. `hull-opal`: Document ACLI login request; Host CA for the ACLI
  download; Guides; ARM64 nested systemd check removed. `hull-quartz`:
  `HULL_QUARTZ_PROVIDER` in audited mode; Pin Pi `1.12.0`; Restricted Pi
  settings; Nano history; Guide corrections; `fd` in restricted sessions.
  `hull-slate`: `HULL_SLATE_PROVIDER` in audited mode; Pin OpenCode `2.6.5`;
  Windows forwarding list; Nano history; Guide corrections;
  `hull-slate -p`.
- **Added:** the **BREAKING** distribution entry stating that the six wrapper
  repositories no longer release and every product is downloaded from the
  monorepo family release.
- **Not merged:** wrapper copies of shared `hull-core` entries (audited
  network mode, session engine proxy settings, netlog summary and denied
  groups, local endpoints, tunnel grants, per-product `HULL_<NAME>_ENGINE`,
  toolchain guide row, and other shared items); standalone adoption lines
  ("Adopt shared reference `hull-ref-23`" and `hull-ref-21`); duplicate
  revision build-input entries for amber, cobalt and slate; and wrapper
  copies of shared setup/network guide text already represented by the
  monorepo product definitions and templates.

## Shared memory and boundary checks

- `openspec/workspace-history/memory/status.md` is 66 lines (within 50 to
  80); `privacy.py` document rules pass on `status.md`, `open-items.md`,
  `working-practices.md` and `README.md`; all local Markdown links and
  anchors resolve; no instruction remains to adopt, propagate or record in
  `docs/validation.md`.
- Before this record commit, `git diff --stat main...HEAD` showed
  `153 files changed, 8592 insertions(+), 13079 deletions(-)`; every path is
  inside `hull-core`; no file outside `hull-core` changed; the six wrapper
  checkouts, eleven kit checkouts and the `bbrelay` checkout are clean;
  `openspec/specs/` is unchanged.
- `.github/scripts/privacy.py` is byte-identical to
  `toolchain-kit/.github/scripts/privacy.py`; `setup/family-paths.json` is
  unchanged.
- `git grep -n -E 'hull-core|/hull\b' .github/workflows/release.yml
  tools/verify-published-release.py` finds no repository name.
- The `AGENTS.md` family-workspace block is byte-identical to `main`
  (`SHA-256 36f842936a687246edcd9108b84c639774850accde8f0f698c5da18b7d0e0e4e`);
  `parity.py check block` passes.
- `git diff -M --stat main...HEAD` shows the moved validation records as
  pure `R100` renames: `docs/validation.md` to
  `docs/validation/archive/hull-core.md` and `docs/validation/hull-*.md` to
  `docs/validation/archive/hull-*.md`.
- No artifact or document authored or modified by this change names an AI
  model; moved validation records and historical text retain their original
  content. The six wrapper repositories and eleven kit repositories were not
  modified.

## Follow-up after closure

- Image builds of the seven products and their runner modes, recorded
  unavailable above; covered by the `v1.3.0` host runs.
- `bash tools/release-run.sh v1.3.0` on WSL and on the macOS Podman Machine,
  pending in `docs/validation/v1.3.md`.
- Windows PowerShell 5.1 checks on a Windows host:
  `tools/smoke-candidate.ps1`, `tools/windows-validate.ps1`, the shim tests
  and an extracted product's entry.
- Smoke runs of the seven `v1.3.0` candidates on `x86_64` (Windows and WSL)
  and `aarch64` (macOS Podman Machine), with the helpers.
- Operator GitHub cutover: push `main` and confirm `verify`; rename
  `hull-core` to `hull`; update `origin` in every clone and branch
  protection if needed; archive the six wrapper repositories.
- Post-rename block sync (design D19): edit the block, run
  `python3 -I tools/parity.py sync`, commit in each kit and adopt a
  `kit-ref-N` naming the new sibling directory; then rename the inventory id
  to `hull` if wanted.
- Operator checks with real accounts for each agent product of the family
  release.

## Workflow follow-up

- Run `openspec-verify-change` on the branch and revise the plan through
  `openspec-update-change` if needed.
- Sync the deltas into `openspec/specs/` and archive the change. Archive
  retires `reference-propagation`, `wrapper-spec-alignment`,
  `reference-release-adoption` and `adoption-runner`, and creates
  `shared-test-harness`; then confirm `openspec validate --specs` passes 49
  of 49 and `python3 -I tools/legacy-names.py .` passes.
- Merge `complete-hull-monorepo-cutover` into `main` with `--no-ff` and run
  `privacy.py check` on `main`.
- Record the merge and operator cutover steps in the shared memory through a
  `hull-core` commit; push only when the user asks.

The session stops after this record: it does not sync specs, archive, merge,
tag, push or rename; the branch is committed locally with the session scratch
removed.

## Remediation re-verification (tasks 11.1-11.6, 2026-12-29)

The plan revision and task fixes were committed in focused commits
`8832bb6` (revised plan artifacts), `64d191a` (11.1), `a65d0d4` (11.2),
`aba1ba7` (11.3), `fbcd11c` (11.4), `87f0043` (11.5) and `f364662` (11.6),
followed by this record update. The selector map digest changed from the
earlier record because task 11.1 rewrote the two manual steps. Its final
value is
`d0013c0e29b8014ec23685437671de3db8753cd6b3c888d3819bef8fc18b2556`.

`python3 -I tools/select-tests.py 444e8ee` printed 14 changed paths at tier
default and selected everything because `tests/sandbox_profile.py` is listed
in `full`:

```text
14 changed paths since 444e8ee (working tree), tier default
Images:
  localhost/hull-core:latest
  localhost/hull-core-guard-toolchain:development
Prepare:
  podman build --pull=never --tag localhost/hull-core-engine:latest launcher/engine
Unit tests:
  python3 -B tools/parallel_tests.py
Lint:
  bash tools/powershell.sh .
  bash tools/shellcheck.sh .
  compile with Python 3.9 (Rocky 9 image): .github/scripts/package_release.py tests/sandbox_profile.py tests/test_products.py tools/product-tests.py
Checks:
  git diff --check
  python3 -I tools/render_docs.py --check
  python3 -I tools/legacy-names.py
  python3 -I tools/assemble.py check
  python3 -I tools/product-tests.py --product hull-core
  python3 -I tools/product-tests.py --product hull-amber
  python3 -I tools/product-tests.py --product hull-cobalt
  python3 -I tools/product-tests.py --product hull-jade
  python3 -I tools/product-tests.py --product hull-opal
  python3 -I tools/product-tests.py --product hull-quartz
  python3 -I tools/product-tests.py --product hull-slate
  python3 -I tools/parity.py check block
  python3 -I -B .github/scripts/package_release.py --report-smoke
  podman run --rm -v "$PWD/toolchain-kit:$PWD/toolchain-kit:ro" -w "$PWD/toolchain-kit" docker.io/rhysd/actionlint:1.7.7 -no-color .github/workflows/ci.yml .github/workflows/release.yml
  openspec validate complete-hull-monorepo-cutover --strict
Runner modes:
  python3 -I tools/product-tests.py --product hull-core --mode setup
  python3 -I tools/product-tests.py --product hull-core --mode setup-runtime
  python3 -I tools/product-tests.py --product hull-core --mode qualification
  python3 -I tools/product-tests.py --product hull-core --mode wrapper
  python3 -I tools/product-tests.py --product hull-core --mode runtime
  python3 -I tools/product-tests.py --product hull-core --mode network-feasibility
  python3 -I tools/product-tests.py --product hull-core --mode network-policy
  python3 -I tools/product-tests.py --product hull-core --mode mux
  python3 -I tools/product-tests.py --product hull-core --mode guard
  python3 -I tools/product-tests.py --product hull-core --mode network
Manual:
  on Apple Silicon with rootless libkrun, verify setup and launch of an assembled product tree using that tree's rendered docs/macos.md checklist
  on a Windows host, from hull-core, in Windows PowerShell 5.1: .\tools\windows-validate.ps1 -Checkout <assembled or extracted product tree>, never on the monorepo root
Selects everything: tests/sandbox_profile.py (listed in "full")
map sha256 d0013c0e29b8014ec23685437671de3db8753cd6b3c888d3819bef8fc18b2556
```

| Task | Rerun result |
| --- | --- |
| 11.1 | `tests/test_areas.py`: 40 tests passed (`OK`, exit 0). `python3 -I tools/select-tests.py --full --checklist` prints both new manual steps, naming the assembled or extracted product tree, the rendered `docs/macos.md`, and no monorepo-root or Darwin-dispatch copy. |
| 11.2 | Scratch link checker using the packager's `local_links()` and `markdown_headings()`: `links=23 anchors=22 problems=0` (the two `#change-...` anchors before the fix were missing). |
| 11.3 | `tests/test_products.py`: 31 tests passed. The test reads all 11 kit URLs from `docs/templates/toolchains.md.tmpl`; deleting the `go-toolchain` link yields `README.md: missing link to kit go-toolchain`. `privacy.py staged` passed for every commit. |
| 11.4 | `--check-version` printed `hull-core 1.2.0`, exit 0. `--extract-notes 1.3.0` on a scratch copy whose `[Unreleased]` was renamed printed 64 entries (26 product-prefixed), with `<P>_ENGINE`, `<P>_TOOLCHAINS=0` and the every-product stale-image wording; unprefixed entries contain no `HULL_CORE_` name (0 occurrences overall in the extracted notes). Wrapper-repository-only file bullets were removed from the merged Guides entries. Released sections are unchanged. |
| 11.5 | New `RealProductIsolationTests.test_shared_launchers_and_entries_match_the_monorepo` passed. Changing one byte of the assembled `launcher/windows/core.ps1` produces `hull-amber: launcher/windows/core.ps1 differs from the monorepo shared file`; changing its entry produces `hull-amber: hull-amber.sh differs from entry/hull.sh`. `git grep -n -i -E 'parity\|sibling' docs/network-contract.md` finds no match (exit 1, no line). |
| 11.6 | `copy_function=shutil.copy` is passed to every `shutil.copytree` call in `tools/product-tests.py` and `tests/sandbox_profile.py`; `.github/scripts/package_release.py` has two blank lines before `def main`. Reruns below. |

**Remediation reruns.**

| Check | Result |
| --- | --- |
| Unit suite in `localhost/hull-core:latest` as non-root (`python3 -B tools/parallel_tests.py`) | `Ran 1556 tests in 190.804s with 4 workers`, `FAILED (failures=3, skipped=108)`, exit 1. The three are the same SELinux-label baseline recorded above and reproduced on `main`; no other failure. |
| `python3 -I tools/product-tests.py --product all` in the same container | Exit 0: `hull-amber` 105 OK (skipped 50), `hull-cobalt` 124 OK (skipped 57), `hull-core` 32 OK, `hull-jade` 112 OK (skipped 52), `hull-opal` 122 OK (skipped 45), `hull-quartz` 121 OK (skipped 53), `hull-slate` 116 OK (skipped 53). |
| `bash tools/shellcheck.sh .` | Exit 0. |
| `bash tools/powershell.sh .` | Exit 0; `78 cases, 0 failed` and `5 cases, 0 failed`. |
| Selector actionlint on `toolchain-kit/.github/workflows/{ci,release}.yml` | Exit 0. |
| Python 3.9 compile of the four selected files in `localhost/al2023-systemd:1.1.0` | `PY39_COMPILE_OK 4`, exit 0. |
| `git diff --check main` | Exit 0. |
| `python3 -I tools/assemble.py check` | Exit 0. |
| `python3 -I tools/render_docs.py --check` | Exit 0. |
| `python3 -I tools/legacy-names.py .` | Exit 0, no output. |
| `python3 -I tools/parity.py check block` | `block: aligned`, `claude: aligned`, exit 0. |
| `python3 -I -B .github/scripts/package_release.py --report-smoke` | Exit 0; all 14 product/architecture pairs missing (no run recorded). |
| `python3 -I -B .github/scripts/package_release.py --check-version` | `hull-core 1.2.0`, exit 0. |
| `openspec validate complete-hull-monorepo-cutover --strict` | `Change 'complete-hull-monorepo-cutover' is valid`, exit 0. |
| v1.3 local links and anchors | `links=23 anchors=22 problems=0`, exit 0. |
| `git grep -n -i -E 'parity\|sibling' docs/network-contract.md` | No match (exit 1), as required. |
| `python3 -I -B .github/scripts/privacy.py check --ref HEAD` | Passed after the record commit; `git status` is clean and the session scratch is removed. |

## Second remediation re-verification (tasks 12.1-12.2, 2026-12-29)

The planner's revised `tasks.md` and fixes were committed as `7c81288`
(task 12.1) and this record commit (task 12.2).

### Task 12.1

- Added a metadata-free `copy_tree` helper (directories by `os.makedirs`,
  files by `shutil.copy`, symlinks by `os.symlink` with `symlinks=True`, and
  the same ignore callbacks) and used it for every `shutil.copytree` call in
  `tools/product-tests.py` (`prepare_tree`) and `tests/sandbox_profile.py`
  (`_reference_root` and `fixture_root`). The remaining overlay copy in
  `prepare_tree` uses `shutil.copy`. Neither file calls `copytree`, `copy2`,
  `copystat` or an extended-attribute function.
- From the `virtiofs` checkout into private `0700` directories under
  `/hull-scratch/`:
  - `python3 -I tools/product-tests.py --product hull-core --prepare <dir>`
    and `--product hull-amber --prepare <dir>` exited 0; each prepared
    tree's `<name>.sh --hull-version` printed `hull-core 1.2.0` and
    `hull-amber 1.2.0`.
  - `HULL_TEST_TMPDIR=<dir> python3 -B -c 'import sandbox_profile'` run
    from `tests/` exited 0 and left no files or trees in `<dir>`.
- `python3 -B tools/parallel_tests.py test_product_tests test_products`:
  `Ran 40 tests in 24.205s with 4 workers`, `OK`, exit 0.
- `git grep -n -E 'copytree|copy2|copystat' -- tools/product-tests.py
  tests/sandbox_profile.py` found no match (exit 1).
- Python 3.9 compile of `tools/product-tests.py` and
  `tests/sandbox_profile.py`: `PY39_COMPILE_OK 2`, exit 0.

### Task 12.2

- Removed from "Build input hash covers the relay modules" the two obsolete
  sentences "An agent part that already declares the module keeps its label."
  and "Wrapper image labels do not change when a wrapper adopts this change."
- Audited every kept merged product `Guides` and guide-correction bullet
  against the assembled product trees (`python3 -I tools/assemble.py build all
  --output <dir>`): 47 content checks across the files named in the kept
  bullets, 0 failures. Removed or redirected wrapper-only misattributions
  (`hull-ref-23`, "six wrappers", `HULL_<PRODUCT>_ENGINE=0`,
  `HULL_JADE_PODMAN=1`, `install.runtime_build`, unshipped setup-guide claims)
  and removed hull-opal's obsolete ARM64 nested-systemd removal bullet.
  Released sections are unchanged.
- `--check-version`: `hull-core 1.2.0`, exit 0.
- `--extract-notes 1.3.0` on a scratch copy with `[Unreleased]` renamed
  `[1.3.0]` and `VERSION` set to `1.3.0`: exit 0 (344 lines), with no
  `hull-ref-`, `adopts`, `six wrappers` or removed misattributed
  `docs/network-contract.md`/`docs/setup.md` claim.
- `git diff --check main` exit 0; `openspec validate
  complete-hull-monorepo-cutover --strict`: valid, exit 0.
- `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passed after
  the record commit; `git status` is clean and the session scratch is removed.
