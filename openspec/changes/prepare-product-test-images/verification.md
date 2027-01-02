# Verification

## Scope and environment

Base commit `906a19f62b8bb20a1c8c37aad820068f47145e52`; implementation branch
`prepare-product-test-images`. All three image names derive from each raw
product profile. The engine default derives from `images.agent + '-engine'`.
No raw profile schema change was needed.

Session Linux aarch64, kernel `7.2.11-300.fc45.aarch64`, Python 3.11.2, Git
2.39.5, rootless Podman client 4.3.1/server 6.2.1 over the session TCP service.
Workspace filesystem is `virtiofs`; the session denies Unix socket binds.
Host tests used private executable storage at workspace
`.scratch/prepare-product-test-images/tmp`. PATH omitted `/usr/local/bin` to
avoid the existing npm fixture stall on the session relay port.

Independent checks ran through prepared scripts on parallel check agents.
Their reports were checked against individual logs. The full host and Docgen
checks shared the rootless engine, with private fixtures/storage per process.
No image contention failure was observed. All scratch logs, scripts, bundles
and temporary trees were removed after recording the results.

Docgen verification used `localhost/docgen:1.1.0`, Python 3.12.3, UID/GID
1000:1000, `--network=none`, the checkout read-only at its identical absolute
path, and a private executable tmpfs using
`--mount type=tmpfs,destination=/work,tmpfs-mode=0700,U=true,tmpfs-size=2g`.
`HOME`, `TMPDIR` and `HULL_TEST_TMPDIR` pointed to `/work`. A read-only scratch
Git bundle mounted at `/portable-git` supplied session Git 2.39.5, its aarch64
loader and `libpcre2-8.so.0`, `libz.so.1`, `libc.so.6`, and the session
`/usr/share/git-core/templates`. The `bin/git` wrapper exported
`GIT_EXEC_PATH=/portable-git/exec`,
`GIT_TEMPLATE_DIR=/portable-git/templates` and invoked
`/portable-git/lib/ld-linux-aarch64.so.1 --library-path /portable-git/lib
/portable-git/bin/git.real "$@"`. The bundle included upload-pack,
receive-pack and upload-archive wrappers delegating to that Git. Container
PATH was `/portable-git/bin:/usr/bin:/bin`. No package or credential imports
were needed.

## Targeted tests

`python3 -B tools/parallel_tests.py test_product_tests test_release_run test_areas test_render_docs`
passed all **100 tests**, zero failures, errors or skips, in 56.296 seconds.
Earlier iterations ran 20 (one failure and one error from legacy expectations),
93 (passed) and 98 (one path-spelling assertion failure and two synthetic-map
errors, then all passed after correction). The final run includes cold-base
acquisition failure, wrong native architecture, staged CA cleanup on failed
build, complete-mode prerequisites, guard flag forwarding, shell-safe override
commands, aggregate continuation and private temporary cleanup.

Additional direct checks passed two auxiliary-helper tests, one runner override
forwarding test and one aggregate continuation/cleanup test. All eight product
profiles use a fresh isolated setup subprocess; helpers reuse setup's native
image validation, exact pinned-base acquisition, recipe-parent contexts,
product labels and private CA secret lifetime.

Follow-up verification after fixing filtered runtime forwarding in
`tests/run-runtime.sh` and extending `test_runner_forwards_product_images_and_guard_flags`
with direct and `run_mode` `-k example` cases ran through parallel check
agents (`test_product_tests test_release_run test_areas`: **80 tests**, 0
failures/errors/skips, 46.993s; `test_render_docs test_products test_alignment`:
**95 tests**, 0 failures/errors/skips, 46.375s; combined `python3 -B
tools/parallel_tests.py test_product_tests test_release_run test_areas
test_render_docs test_products test_alignment`: **175 tests**, 0
failures/errors/skips, 59.816s) alongside `bash -n`, `shellcheck.sh .`, Python
3.9.25 compilation of the 5 changed `.py` files, `assemble.py check`,
`render_docs.py --check`, `legacy-names.py`, `openspec validate
prepare-product-test-images --strict` and `git diff --check`.

## Structural checks

Every command below completed with exit 0.

- `python3 -I tools/assemble.py check`
- `python3 -I tools/render_docs.py --check`
- `python3 -I tools/legacy-names.py`
- `python3 -I tools/parity.py check block`
- `bash -n tests/run-runtime.sh tools/release-run.sh`
- `bash tools/shellcheck.sh .` (pinned amd64 image under emulation)
- `bash tools/powershell.sh .` (78 and 7 test cases, zero failures)
- `git diff --check` and `git diff --cached --check`
- `python3 -I -B .github/scripts/package_release.py --report-smoke` (inventory
  reports stale/missing release records for unreleased code)
- `podman run --rm -v "$PWD/toolchain-kit:$PWD/toolchain-kit:ro" -w "$PWD/toolchain-kit" docker.io/rhysd/actionlint:1.7.7 -no-color .github/workflows/ci.yml .github/workflows/release.yml`
- `openspec validate prepare-product-test-images --strict`

All five modified Python files compiled with Python 3.9.25 using the cached
Rocky 9 image
`docker.io/rockylinux/rockylinux@sha256:583f3198533de8d7550f78a2670519af5c4f821441721fff4309da5283a6fc25`,
UID/GID 1000, no network and the checkout mounted read-only at its own absolute
path. Compilation used `compile(path.read_bytes(), str(path), 'exec')` for
all paths from `git diff --name-only 906a19f6 -- '*.py'`.

## Runtime availability

Explicit preparation was attempted with
`python3 -I tools/product-tests.py --product hull-core --build` and the same
command for `hull-jasper`. The first default temporary path was noexec, so the
wrapper execution was refused by the filesystem. Repeating Jasper preparation
with the executable workspace `HULL_TEST_TMPDIR` reached the normal wrapper
and failed because the session TCP/SSH Podman context is unsupported. Runtime,
engine and toolchain images remain absent. No successful real preparation is
claimed.

Every selected reference mode was attempted through
`python3 -I tools/product-tests.py --product hull-core --mode <mode>` for
`setup`, `setup-runtime`, `qualification`, `wrapper`, `runtime`,
`network-feasibility`, `network-policy`, `mux`, `guard` and `network`.
Each exited 1 before assembly with all of its missing prerequisites and its
single preparation command. Each mode ran zero tests and is unavailable in
this session. Cold-store real builds, caching and real SELinux behavior remain
release follow-up checks. Stub tests verify the required build and refusal
contracts without bypassing the normal launcher.

## Selection


```text
19 changed paths since 906a19f6 (working tree), tier default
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
  compile with Python 3.9 (Rocky 9 image): tests/test_areas.py tests/test_product_tests.py tests/test_release_run.py tools/product-tests.py tools/select-tests.py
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
  python3 -I tools/product-tests.py --product hull-jasper
  python3 -I tools/parity.py check block
  python3 -I -B .github/scripts/package_release.py --report-smoke
  podman run --rm -v "$PWD/toolchain-kit:$PWD/toolchain-kit:ro" -w "$PWD/toolchain-kit" docker.io/rhysd/actionlint:1.7.7 -no-color .github/workflows/ci.yml .github/workflows/release.yml
  openspec validate prepare-product-test-images --strict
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
  on a Windows host, from the `hull` checkout, in Windows PowerShell 5.1: .\tools\windows-validate.ps1 -Checkout <assembled or extracted product tree>, never on the monorepo root
Selects everything: tests/run-runtime.sh (listed in "full")
map sha256 4251015ecc3eb48a464274b6d54f5bc3ea02f04e59b6f46a2ba0965590818646
```

## Complete discovery and product suites

Docgen complete discovery ran 1622 test methods in 216.417 seconds. It emitted 1506 passed method records, 109 skips, five failed methods (six failure assertions) and two errors. The two errors came from synthetic maps without an engine descriptor and were corrected by checking descriptor availability. Both tests pass in the final 100-test retry. Two existing SELinux methods account for three assertions, reproduced on the preceding unit’s exact baseline and recorded in its verification.md. Three spike methods require curl, which Docgen lacks; those methods pass in the session host discovery. No change-caused failure remains after the targeted retry.

Docgen skip breakdown follows.

- 28 — requires real rootless engine
- 25 — run tests/run-runtime.sh --guard with a prepared toolchain
- 39 — set HULL_RUNTIME_TESTS=1 to use a real rootless engine
- 9 — requires disposable native rootless harness
- 2 — the checkout profile declares no authentication method
- 1 — npm client unavailable
- 1 — no single-letter drive root under /mnt
- 1 — set HULL_RUNTIME_TESTS=1 with a rootless engine
- 1 — no sibling powershell-toolchain checkout: <workspace>/powershell-toolchain/build.sh is missing
- 2 — requires real rootless WSL engine

Each product command was `python3 -I tools/product-tests.py --product <name>`. All eight exited 0 in Docgen.

| Product | Ran | Passed | Skipped | Failures/errors |
| --- | ---: | ---: | ---: | --- |
| hull-jasper | 68 | 60 | 8 | 0/0 |
| hull-core | 32 | 32 | 0 | 0/0 |
| hull-amber | 105 | 55 | 50 | 0/0 |
| hull-cobalt | 124 | 67 | 57 | 0/0 |
| hull-jade | 112 | 60 | 52 | 0/0 |
| hull-opal | 122 | 77 | 45 | 0/0 |
| hull-quartz | 121 | 68 | 53 | 0/0 |
| hull-slate | 116 | 63 | 53 | 0/0 |

The 318 product skips comprise 223 opt-in shared runtime cases, 34 real rootless engine cases, 20 rootless WSL cases, seven agent/shell distinction cases, seven missing reference agent CLI cases, seven reference-shell cases, seven opt-in real Podman runtime cases, six local Podman service cases, six opt-in real rootless cases and one opt-in rootless Podman case. These are suite-declared skips.

The complete session-host discovery ran 1620 methods in 471.121 seconds, with 1469 passed method records, 22 failure assertions, 23 error assertions and 162 skipped events. Counts include subtests and cannot be subtracted directly to obtain passed methods. Two test-areas errors were corrected and both pass in the final targeted run. Unix socket EPERM, process-budget/SELinux fixtures and four setup dispatcher file-descriptor errors affected this environment. Corresponding host modules ran again in Docgen, where the environment-sensitive cases passed except the known SELinux baseline and missing curl cases. The three curl-dependent spike tests passed in the session host.

Emitted host skip reasons follow (the runner reports 162 skipped events, with 161 emitted skip rows).

- 25 — run tests/run-runtime.sh --guard with a prepared toolchain
- 28 — requires real rootless engine
- 39 — set HULL_RUNTIME_TESTS=1 to use a real rootless engine
- 9 — requires disposable native rootless harness
- 2 — the checkout profile declares no authentication method
- 1 — npm client unavailable
- 22 — AF_UNIX unavailable; run on the host
- 31 — unprivileged user and mount namespaces are unavailable
- 1 — no single-letter drive root under /mnt
- 1 — set HULL_RUNTIME_TESTS=1 with a rootless engine
- 2 — requires real rootless WSL engine

Delta requirement lengths are 430, 355, 329, 462, 336 and 428 characters, all within 500. Strict validation passed. Staged privacy checks passed before the implementation commit; the resulting HEAD is checked after committing.
