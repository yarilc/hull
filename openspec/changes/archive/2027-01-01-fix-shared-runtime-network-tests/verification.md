# Verification

## Evidence and defect disposition

The change starts from `b2d34062a3178b4b0e04bb9a7899e7d3ae755134`.
The original operator runs on 2027-01-01 used an aarch64 Fedora CoreOS Podman
Machine with enforcing SELinux. The supplied workspace `.todo/` files were
read only. Their SHA-256 digests before and after the implementation were
identical.

| Evidence file | SHA-256 | Tests run | Passed methods | Skipped | Failures | Errors |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `hull-jasper-runtime-tests.txt` | `ef7c672bd117ba4fc97870e73d042e7a9350ed2191458a910d668c055ac84db9` | 43 | 34 | 5 | 4 | 0 |
| `hull-jasper-network-tests.txt` | `f7cb7336e39b0cb6a50cf88f78de3c54f7eff48e24b1e78784538a049e784525` | 35 | 25 | 2 | 13 | 1 |

The network failures include subtests of eight distinct failed methods. Four
runtime and five network Jasper-specific cases passed. Runtime skips were two
non-rlimit engine cases, one profile without cache/scratch declarations, one
non-shell profile and one unavailable systemd sample. Network skips were an
unprepared RPM mirror and the non-rlimit engine case.

| Bucket | Failed assertions/errors | Correction and host evidence |
| --- | ---: | --- |
| D1 | 3 | Remapped control caller and smoke workspace use native state; reserved or untrusted checkout ancestors and SELinux trigger private staged volumes. Fake Podman tests cover suitable, reserved, writable-ancestor and enforcing SELinux paths, shared labels, copy/runner failure, interruption and unsafe engine mountpoints. Existing reserved-path and SELinux refusals remain tested. |
| D2 | 10 | The four legacy fault shims resolve the executable before PATH interception and delegate when controls are stripped. Host tests exercise owned and foreign creates, interrupted creation, bootstrap injection, stalled removal and all readiness mutations. Captured process cleanup is registered immediately, bounded and idempotent. The original log has seven unclosed-resource warnings (14 warning/source lines); synthetic early-exit, failed marker, normal completion and terminate/kill tests pass with ResourceWarning promoted to an error. |
| D3 | 1 | The guarded pipe and PTY commands explicitly select `--hull-shell`. Shell and simulated non-shell wrapper tests verify the arguments and exit 37, including a real synthetic PTY. |
| D4 | 1 | The disposable audited installation qualifies with the effective immutable runtime/engine/proxy identities before the launch. The fake wrapper verifies gate ordering and that failure prevents launch. |
| D5 | 1 | The no-engine Bash program uses `-c`, and stdin carries only the release marker. Host Bash reproduces the original lost completion marker and verifies the corrected handshake, bounded readiness and cleanup. |
| D6 | 1 error | The previous local HTTPS record lookup hit a missing ID. The proxy now records a sanitized transport error on the admitted close row, with the original ID and byte counts. Tests cover pre-open failure, actual TLS rejection, ordinary closure, reset and timeout. `setup/netlog.py` readable and summary output preserve the close reason and count the tunnel once. The runtime case checks outcomes before reading IDs. |
| D7 | 1 | The audited request sequence failed after the denials with curl exit 52. Deterministic delayed-reader, stalled/cancelled drain and crossing-frame cases verify credit acknowledgement and healthy-stream progress. The production proxy/relay sequence denies CONNECT and plain HTTP, then completes a certificate-verified TLS exchange, a fast local HTTP response and a mirror response on the same live channel. Runtime output identifies each positive stage and asserts peer readiness. Wire revision 4 rejects the previous revision; the compiled guard's opaque transport identity remains 2. |

These host regressions demonstrate the implementation mechanisms. The
original real-image failure cases still require the operator repeat, because
the runtime and proxy images are unavailable in this session. The original
TLS log lacked the erroneous row's reason, and the audited log did not label
the failed positive request. The new diagnostics preserve those distinctions.

## Session and test provisioning

Linux aarch64, kernel `7.2.11-300.fc45.aarch64`, workspace on `virtiofs`, Python
3.11.2, Git 2.39.5, rootless Podman 4.3.1 client / 6.2.1 server over the session
TCP service, server SELinux disabled. The session itself denies AF_UNIX binds.
The host suite used private `0700` workspace `HULL_TEST_TMPDIR` and native
`/hull-scratch` `TMPDIR`; PATH excluded `/usr/local/bin` to avoid the known npm
fixture stall on the session's relay port. A first staging test run on native
storage hit the known cross-filesystem `shutil.copy2` extended-attribute
permission failure. The workspace repeat passed. Session scratch was removed
at completion.

For checks needing native storage and Unix sockets, the container was
`localhost/docgen:1.1.0` (image digest
`sha256:223abf3ab1edb934ec727b9352c2e27da4de2b44e79d4d7f37d07f9ccee949f2`,
Python 3.12.3). The exact common container options were `--rm --network=none
--pull=never --user 1000:1000 --volume "$PWD:$PWD:ro" --workdir "$PWD"
--mount type=tmpfs,destination=/work,tmpfs-mode=0700,U=true,tmpfs-size=1g
--env HOME=/work --env TMPDIR=/work --env HULL_TEST_TMPDIR=/work --entrypoint
/bin/bash`. The complete discovery used `tmpfs-size=2g`. The workspace
checkout was mounted at its own absolute path. No real credentials were used.

The image has no Git. A read-only scratch bundle mounted at `/portable-git`
contained `/usr/bin/git` from the session as `bin/git.real`, the aarch64 loader
`ld-linux-aarch64.so.1` and its `ldd` dependencies `libpcre2-8.so.0`, `libz.so.1`
and `libc.so.6` under `lib/`, plus a copy of `/usr/share/git-core/templates`.
The executable `bin/git` wrapper invoked
`/portable-git/lib/ld-linux-aarch64.so.1 --library-path /portable-git/lib
/portable-git/bin/git.real "$@"`. The bundle supplied `git-upload-pack`,
`git-receive-pack` and `git-upload-archive` wrappers in `bin/` and `exec/`.
Container PATH was `/portable-git/bin:/usr/bin:/bin`. The first full run set
`GIT_EXEC_PATH=/portable-git/exec` and
`GIT_TEMPLATE_DIR=/portable-git/templates` in the container environment. The
final targeted run exported the same defaults in the Git wrapper itself so
that a test sanitizing `GIT_*` still obtained the normal Git hook templates.
Git reported 2.39.5 in both runs. The baseline SELinux checks used a separate
read-only `git archive b2d34062` tree mounted at its own absolute path, with
the same 1 GiB tmpfs and Git bundle. The product and full/targeted container
runs shared the rootless engine; all sockets, fixtures and test trees were
private. No failure due to shared engine contention was observed.

## Host verification results

`tests/run-runtime.sh` is a full-selection input, so both complete host
discoveries ran all selected modules. Results below distinguish test methods
from subtest failure/skip events reported by the runner.

| Command / environment | Run | Passed records | Skips (runner) | Failures (assertions) | Errors | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `python3 -B tools/parallel_tests.py test_product_tests` (first native scratch) | 10 | 9 | 0 | 0 | 1 | Environment `copy2` xattr refusal, repeated below |
| `python3 -B tools/parallel_tests.py test_product_tests test_runtime_process test_network_runtime test_runtime test_engine` (workspace) | 118 | 51 | 67 | 0 | 0 | Passed |
| `python3 -B tools/parallel_tests.py test_mux test_tls_proxy test_local_forward test_local_endpoints test_netlog test_dependency_mirror` (first run) | incomplete | 232 | 0 recorded | 3 recorded | 0 recorded | Interrupted at known npm stall; three early test-fixture assertions corrected |
| Same network command, PATH without npm | 236 | 235 | 1 | 0 | 0 | Passed |
| `python3 -W error::ResourceWarning -B -m unittest discover -s tests -p test_runtime_process.py -v` (final) | 6 | 6 | 0 | 0 | 0 | Passed, no ResourceWarning |
| `python3 -B -m unittest discover -s tests -p test_product_tests.py -k test_runner_staging_and_cleanup -v` (final) | 1 | 1 | 0 | 0 | 0 | Passed |
| `python3 -B -m unittest discover -s tests -p test_tls_proxy.py -k test_denials_then_fast -v` (verified TLS fixture) | 2 | 2 | 0 | 0 | 0 | Passed |
| `python3 -B -m unittest discover -s tests -p test_netlog.py -k test_admitted_connect_transport -v` | 1 | 1 | 0 | 0 | 0 | Passed |
| `python3 -B tools/parallel_tests.py` (session, initial) | 1614 | 1452 | 162 | 24 | 44 | Environment failures and three early fixture assertions; see below |
| `python3 -B tools/parallel_tests.py` (Docgen) | 1614 | 1499 | 109 | 6 | 1 | Five failed methods (six assertions) and one error, all dispositioned below |
| Final Docgen explicit combined command below | 527 | 435 | 92 | 0 | 0 | Passed |
| Rocky 9 Python 3.9 focused command below | 123 | 123 | 0 | 0 | 0 | Passed |
| Baseline Docgen `python3 -B tools/parallel_tests.py -k test_selinux_launch_labels_only_the_directories_it_creates test_launcher` | 1 | 0 | 0 | 2 | 0 | Same baseline SELinux failure in both layouts |
| Baseline Docgen `python3 -B tools/parallel_tests.py -k test_selinux_smoke_labels_only_its_disposable_workspace test_setup` | 1 | 0 | 0 | 1 | 0 | Same baseline SELinux failure |

Final explicit command (Docgen with the private native tmpfs):

```sh
python3 -B tools/parallel_tests.py test_product_tests test_network_runtime test_runtime test_engine test_mux test_tls_proxy test_local_forward test_local_endpoints test_runtime_process test_netlog test_network_policy test_session test_guard test_areas test_products test_alignment test_privacy
```

The 92 skips comprise 39 requiring `HULL_RUNTIME_TESTS=1`, 28 requiring a real
rootless engine, and 25 requiring the prepared native guard toolchain. The
118-test run had 39 and 28 of the first two reasons. Its parallel runner
emitted unrelated pipe ResourceWarnings at interpreter exit in
`tools/parallel_tests.py`; the final six-case direct warning-as-error run
isolated the corrected process helpers and emitted no warnings. The 236-test
network run skipped the npm-client-only case because npm was unavailable on
the deliberately restricted PATH.

The initial 1614-test session run reported 19 failed method records and 23
error method records with 24 failure and 44 error assertions, including
subtests. The 1452 `ok` records include methods with skipped subtests. The
runner reported 162 skips (161 emitted skip records, including 43 subtest
records). Emitted reasons were 39 opt-in runtime, 31 unavailable unprivileged
user/mount namespaces, 28 real rootless engine, 25 prepared guard toolchain,
22 AF_UNIX unavailable, nine native rootless harness, two profile without
an authentication method, two rootless WSL, one npm unavailable, one no
single-letter drive below `/mnt`, and one opt-in runtime with rootless engine.
Cross-filesystem xattr permission failures, AF_UNIX denial, `virtiofs` cache
validation and transient file-descriptor failures affected the session run.
The three initial test-fixture assertions were corrected and the affected
network and netlog modules passed on retry.

The Docgen complete discovery used 109 skips (39 opt-in runtime, 28 real
rootless engine, 25 prepared guard toolchain, nine native rootless harness,
two profile without an authentication method, two rootless WSL, one npm
unavailable, one no single-letter drive under `/mnt`, one opt-in rootless
runtime, one sibling PowerShell kit not mounted). Two SELinux layouts of
`test_selinux_launch_labels_only_the_directories_it_creates` failed because the
synthetic toolchain library had no container label, and
`test_selinux_smoke_labels_only_its_disposable_workspace` failed because the
label mock had no calls. Both reproduced on the exact starting commit under
identical container conditions. Three Rovo Dev spike tests failed because
Docgen lacks curl; all nine spike tests passed in the session host discovery.
The `test_hook_conflicts_are_preflighted` error arose because the test strips
`GIT_TEMPLATE_DIR`, leaving the portable Git without hook templates. The
final explicit 527-test run, including all privacy cases with the corrected
wrapper, passed. All twelve `test_powershell_tool` tests passed on the session
host, where the sibling kit exists. There are no unresolved change-caused
host failures.

Rocky 9 executable compatibility used the already cached immutable image
`docker.io/rockylinux/rockylinux@sha256:583f3198533de8d7550f78a2670519af5c4f821441721fff4309da5283a6fc25`
with Python 3.9.25, the same read-only checkout and native 1 GiB tmpfs, no
network and UID/GID 1000. The command
`python3 -B tools/parallel_tests.py test_mux test_tls_proxy test_local_forward test_runtime_process`
passed 123 tests, including the Python 3.9 async fallback.

## Product host suites

Each exact command `python3 -I tools/product-tests.py --product <name>` first
ran in the session and then in Docgen with its private native storage. The
first environment failed synthetic Unix socket binds or refused guest cache
state on `virtiofs`. The table gives passed method records and failure/error
assertion counts, which can include multiple subtests per method.

| Product | Session run | Session passed | Session skipped | Session failed assertions | Session errors | Docgen run | Docgen passed | Docgen skipped | Docgen failures/errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `hull-core` | 32 | 32 | 0 | 0 | 0 | 32 | 32 | 0 | 0/0 |
| `hull-amber` | 105 | 52 | 50 | 3 | 0 | 105 | 55 | 50 | 0/0 |
| `hull-cobalt` | 124 | 57 | 57 | 26 | 1 | 124 | 67 | 57 | 0/0 |
| `hull-jade` | 112 | 53 | 52 | 13 | 0 | 112 | 60 | 52 | 0/0 |
| `hull-opal` | 122 | 73 | 47 | 2 | 0 | 122 | 77 | 45 | 0/0 |
| `hull-quartz` | 121 | 61 | 53 | 10 | 1 | 121 | 68 | 53 | 0/0 |
| `hull-slate` | 116 | 56 | 53 | 17 | 0 | 116 | 63 | 53 | 0/0 |
| `hull-jasper` | 68 | 52 | 8 | 36 | 0 | 68 | 60 | 8 | 0/0 |
| **Docgen total** | | | | | | **800** | **482** | **318** | **0/0** |

For each agent product there are three skips for the incompatible reference
shell/agent entrypoint checks. The remaining Docgen skips by product were
Jasper (three opt-in runtime, two WSL), Amber (39 opt-in, six real rootless,
two WSL), Cobalt (36 opt-in, seven real rootless, six local Podman service,
five WSL), Jade (38 opt-in, nine real rootless, two WSL), Opal (40 opt-in, two
WSL), Quartz (39 opt-in, six real rootless, five WSL), and Slate (42 opt-in,
six real rootless, two WSL). The session-only additional two Opal skips were
Unix socket binding refusals. All eight Docgen product commands exited 0.

## Runner modes and preparation

The selected product images `localhost/hull-core:latest`,
`localhost/hull-core-guard-toolchain:development` and
`localhost/hull-jasper:latest` were absent. Attempting
`python3 -I tools/product-tests.py --product hull-jasper --build` exited 1
with the wrapper's refusal of the session TCP Podman context. The selected
engine preparation `podman build --pull=never --tag
localhost/hull-core-engine:latest launcher/engine` exited 125 because the
pinned base image was absent. The following commands each exited 1 at the
runner's missing-product-image check, printing the correct build command;
zero tests ran in each mode. They are unavailable in this session.

| Command | Result |
| --- | --- |
| `python3 -I tools/product-tests.py --product hull-core --mode setup` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-core --mode setup-runtime` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-core --mode qualification` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-core --mode wrapper` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-core --mode runtime` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-core --mode network-feasibility` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-core --mode network-policy` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-core --mode mux` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-core --mode guard` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-core --mode network` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-jasper --mode runtime` | Unavailable |
| `python3 -I tools/product-tests.py --product hull-jasper --mode network` | Unavailable |

The real SELinux runtime/network repeat, macOS Apple Silicon libkrun checklist,
Windows PowerShell 5.1 checklist and other real-image checks remain in the
follow-up after closure in `tasks.md`. Refresh runtime and proxy images and
rerun restricted setup and qualification before these checks.

## Lint and structural checks

| Command | Result |
| --- | --- |
| `python3 -I tools/assemble.py check` | Passed |
| `python3 -I tools/render_docs.py --check` | Passed |
| `python3 -I tools/legacy-names.py` | Passed |
| `python3 -I tools/parity.py check block` | Passed (block and CLAUDE aligned) |
| `git diff --check` and `git diff --cached --check` | Passed |
| `bash -n tests/run-runtime.sh` | Passed |
| `bash tools/shellcheck.sh .` | Passed, pinned image under amd64 emulation |
| `bash tools/powershell.sh .` | Passed (exit 0) |
| `python3 -I -B .github/scripts/package_release.py --report-smoke` | Passed as an inventory check, reports stale/missing release smoke records as expected for unreleased code |
| `podman run --rm -v "$PWD/toolchain-kit:$PWD/toolchain-kit:ro" -w "$PWD/toolchain-kit" docker.io/rhysd/actionlint:1.7.7 -no-color .github/workflows/ci.yml .github/workflows/release.yml` | Passed (exit 0) |
| `openspec validate fix-shared-runtime-network-tests --strict` | Passed |
| Python 3.9 compilation (`compile(path.read_bytes(), str(path), 'exec')` for every changed `.py` path in pinned Rocky 9 image) | Passed, 16 files, Python 3.9.25 |
| `python3 -I -B .github/scripts/privacy.py staged` | Passed before the candidate commit |

Each modified requirement body is within 500 characters (product assembly
448, egress traffic log 497, local egress endpoints 437, network egress 361).
The readiness identity is derived from `network/revisions.py`; the old mux v3
handshake is rejected and the v4 handshake passes the controlled peer tests.
Active wire-revision guidance and generated product guidance passed the
render check. Historical documentation retains its historical revisions.

## Test selection


```text
31 changed paths since b2d34062 (working tree), tier default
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
  compile with Python 3.9 (Rocky 9 image): network/mux.py network/proxy.py network/revisions.py tests/common_runtime_cases.py tests/engine_runtime_cases.py tests/mux_fault_boundary.py tests/runtime_process.py tests/test_dependency_mirror.py tests/test_mux.py tests/test_netlog.py tests/test_network_runtime.py tests/test_product_tests.py tests/test_runtime.py tests/test_runtime_process.py tests/test_tls_proxy.py tools/product-tests.py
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
  openspec validate fix-shared-runtime-network-tests --strict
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
map sha256 b211aab1089e114290c699da8ab7b82721efda39509224b75d71c703c0c41b37
```

## Candidate privacy

`python3 -I -B .github/scripts/privacy.py check --ref HEAD` passed (exit 0)
after commit `2c75c55b7ea0c75a6e5d57d81ff47573a1bff30e`. The completion record
commit is subject to the same staged and committed-ref checks.
