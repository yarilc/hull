# Verification

Date: 2027-01-02

Change: `disable-client-http-proxy-in-base` on branch
`disable-client-http-proxy-in-base` from `main` (`134ef81105c912448257e2437203229f0e1ada29`).

## Selection

Selected from base `134ef811` with:

```sh
python3 -I tools/select-tests.py 134ef811
```

- Selector map SHA-256: `4251015ecc3eb48a464274b6d54f5bc3ea02f04e59b6f46a2ba0965590818646`
- Selected unit modules (20): `test_alignment test_assemble test_image_pins
  test_launcher test_macos_launcher test_network_runtime test_network_tls_fixture
  test_product_packaging test_product_tests test_products test_release_packaging
  test_render_docs test_runtime test_runtime_process test_setup
  test_setup_runtime test_setup_wrapper test_update_check
  test_verify_published_release test_wrapper`
- Selected Python 3.9 compile targets: `tests/engine_runtime_cases.py`,
  `tests/test_image_pins.py`, `tests/test_products.py`
- Selected checks: `git diff --check`, `python3 -I tools/assemble.py check`,
  `python3 -I tools/render_docs.py --check`, `python3 -I tools/legacy-names.py`,
  `python3 -I tools/product-tests.py --product <name>` for all eight products
  (`hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`,
  `hull-quartz`, `hull-slate`, `hull-jasper`), and
  `openspec validate disable-client-http-proxy-in-base --strict`
- Selected runner modes (`hull-core`): `setup`, `setup-runtime`, `qualification`,
  `wrapper`, `runtime`, `network-feasibility`, `network-policy`, `mux`, `guard`,
  `network`

## Static checks and Python 3.9 compilation

- `python3 -B -m py_compile tests/engine_runtime_cases.py`: PASS (exit 0).
- Python 3.9 compile in `docker.io/rockylinux/rockylinux@sha256:583f3198533de8d7550f78a2670519af5c4f821441721fff4309da5283a6fc25`
  (`Python 3.9.25`, `-e PYTHONPYCACHEPREFIX=/tmp/pycache`):
  `python3 -m py_compile tests/engine_runtime_cases.py tests/test_image_pins.py tests/test_products.py`
  -> PASS (`PY39_COMPILE_OK`, exit 0).
- `git diff --check`: PASS (exit 0).
- `python3 -I tools/assemble.py check`: PASS (exit 0).
- `python3 -I tools/render_docs.py --check`: PASS (exit 0).
- `python3 -I tools/legacy-names.py`: PASS (exit 0).
- `openspec validate disable-client-http-proxy-in-base --strict`: PASS
  (`Change 'disable-client-http-proxy-in-base' is valid`, exit 0).
- `env -u CONTAINER_HOST -u DOCKER_HOST -u CONTAINERS_CONF HOME=/tmp podman run --help | grep -E '^[[:space:]]+--http-proxy([[:space:]]|$)'`
  in the Debian Bookworm session environment (no `/etc/containers/containers.conf`):
  confirmed `--http-proxy ... (default true)`, matching the `Containerfile.base`
  build-time check pattern.

## Unit suites on the session host (`aarch64`, `virtiof`, `/usr/local/bin` removed from `PATH`)

- `python3 -B tools/parallel_tests.py test_runtime test_engine test_runtime_process test_network_runtime test_network_tls_fixture`:
  Ran 113 tests in 15.335s with 4 workers, **OK (skipped=67)**.
  Skip breakdown: 28 in `test_runtime`/`common_runtime_cases` (`set HULL_RUNTIME_TESTS=1 to use a real rootless engine`),
  11 in `engine_runtime_cases.SessionEngineTests` (`set HULL_RUNTIME_TESTS=1 to use a real rootless engine`),
  28 in `test_network_runtime` (`requires real rootless engine`).
- `python3 -B tools/parallel_tests.py test_render_docs test_alignment test_assemble test_image_pins test_products`:
  Ran 133 tests in 114.979s with 4 workers, **OK** (0 skipped).
- `python3 -B tools/parallel_tests.py test_product_packaging test_product_tests test_release_packaging test_update_check test_verify_published_release`:
  Ran 144 tests in 257.579s with 4 workers, **OK** (0 skipped).
- `python3 -B tools/parallel_tests.py test_launcher test_macos_launcher`:
  Ran 227 tests in 197.509s with 4 workers, `FAILED (failures=20, skipped=34)` on
  the session host (`test_macos_launcher` passed; `test_launcher` failed on
  host-session `AF_UNIX` `Operation not permitted` binds, `rlimit` fallback, and
  `virtiof` SELinux labeling). `test_launcher` was re-run in `localhost/docgen:1.1.0`
  below.
- `python3 -B tools/parallel_tests.py test_setup test_setup_runtime`:
  Ran 146 tests in 45.917s with 4 workers, `FAILED (failures=1, errors=3, skipped=2)`
  on the session host (`AF_UNIX` `Operation not permitted`, `virtiof` `Bad file
  descriptor`, and SELinux smoke label check). Re-run in `localhost/docgen:1.1.0`
  below.

## Unit and product host suites in `localhost/docgen:1.1.0`

Provisioning: `podman run --rm --user 1000:1000 --network=none --pull=never --mount type=tmpfs,destination=/work,tmpfs-mode=0700,U=true -v .../hull:/repo:ro -w /repo -e HOME=/work -e HULL_TEST_TMPDIR=/work -e TMPDIR=/work -e PYTHONDONTWRITEBYTECODE=1 localhost/docgen:1.1.0`.
For `test_setup`/`test_launcher`/`product-tests.py`, a portable copy of the
session `git` binary (`git version 2.39.5`), its four shared libraries
(`ld-linux-aarch64.so.1`, `libpcre2-8.so.0`, `libz.so.1`, `libc.so.6`), and
`/usr/share/git-core/templates` was mounted read-only at `/pgit` with a wrapper
at `/pgit/bin/git` on `PATH`.

- `python3 -B tools/parallel_tests.py test_wrapper test_setup_wrapper`:
  Ran 18 tests in 10.238s with 4 workers, **OK** (0 skipped).
- `python3 -B tools/parallel_tests.py test_setup test_setup_runtime`:
  Ran 146 tests in 4.834s with 4 workers, `FAILED (failures=1, skipped=2)`.
  Skip breakdown: 2 in `test_setup_runtime` (`requires real rootless WSL engine`).
  All host `AF_UNIX` and `Bad file descriptor` failures passed; the sole failure
  is the known `main`-baseline container-environment case
  `test_setup.SetupTests.test_selinux_smoke_labels_only_its_disposable_workspace (selinux=True)`
  (`label_for_containers` called 0 times because `tmpfs` already satisfies
  `container_accessible()`).
- `python3 -B tools/parallel_tests.py test_launcher`:
  Ran 186 tests in 137.623s with 4 workers, `FAILED (failures=2, skipped=1)`.
  Skip breakdown: 1 in `test_launcher.LauncherHostStateTests.test_wsl_drive_roots_refused_but_subdirectories_accepted`
  (`no single-letter drive root under /mnt`).
  All host `AF_UNIX` and `test_process_rlimit_step_wraps_the_entry_program`
  cases passed; the 2 failures are both subtests (`isolated`, `shared`) of the
  known `main`-baseline container-environment case
  `test_launcher.LauncherHostStateTests.test_selinux_launch_labels_only_the_directories_it_creates`
  (`fixture-shell: toolchain library has no container label on this SELinux host`).
- `python3 -I tools/product-tests.py --product <name>` (all eight products, all passed with exit 0):
  - `hull-core`: Ran 34 tests in 3.117s with 4 workers, **OK** (0 skipped).
  - `hull-amber`: Ran 107 tests in 6.238s with 4 workers, **OK (skipped=50)**
    (25 `common_runtime_cases`, 11 `engine_runtime_cases`, 6 `test_network_runtime_agent`,
    3 `test_runtime_agent`, 2 `test_setup_runtime_agent`, 2 `test_image_pins`
    reference-shell skips, 1 `test_wrapper` `test_shell_option_is_equivalent`).
  - `hull-cobalt`: Ran 126 tests in 19.248s with 4 workers, **OK (skipped=57)**
    (25 `common_runtime_cases`, 11 `engine_runtime_cases`, 7 `test_network_runtime_agent`,
    6 `test_runtime_agent`, 5 `test_setup_runtime_agent`, 2 `test_image_pins`,
    1 `test_wrapper`).
  - `hull-jade`: Ran 114 tests in 13.250s with 4 workers, **OK (skipped=52)**
    (25 `common_runtime_cases`, 11 `engine_runtime_cases`, 9 `test_network_runtime_agent`,
    2 `test_runtime_agent`, 2 `test_setup_runtime_agent`, 2 `test_image_pins`,
    1 `test_wrapper`).
  - `hull-opal`: Ran 124 tests in 18.276s with 4 workers, **OK (skipped=45)**
    (25 `common_runtime_cases`, 11 `engine_runtime_cases`, 2 `test_network_runtime_agent`,
    2 `test_runtime_agent`, 2 `test_setup_runtime_agent`, 2 `test_image_pins`,
    1 `test_wrapper`).
  - `hull-quartz`: Ran 123 tests in 39.760s with 4 workers, **OK (skipped=53)**
    (25 `common_runtime_cases`, 11 `engine_runtime_cases`, 6 `test_network_runtime_agent`,
    3 `test_runtime_agent`, 5 `test_setup_runtime_agent`, 2 `test_image_pins`,
    1 `test_wrapper`).
  - `hull-slate`: Ran 118 tests in 49.492s with 4 workers, **OK (skipped=53)**
    (25 `common_runtime_cases`, 11 `engine_runtime_cases`, 6 `test_network_runtime_agent`,
    6 `test_runtime_agent`, 2 `test_setup_runtime_agent`, 2 `test_image_pins`,
    1 `test_wrapper`).
  - `hull-jasper`: Ran 70 tests in 19.961s with 4 workers, **OK (skipped=8)**
    (1 `test_network_runtime_agent`, 2 `test_runtime_agent`, 2 `test_setup_runtime_agent`,
    2 `test_image_pins`, 1 `test_wrapper`).

## Real-image builds and runner modes (environment-unavailable)

- `podman image exists localhost/hull-core:latest`: exited `1` (absent on
  `CONTAINER_HOST=tcp://127.0.0.1:2375` in this restricted offline session).
- `python3 -I tools/product-tests.py --product hull-core --mode runtime`:
  exited `1` reporting missing `localhost/hull-core:latest`,
  `localhost/hull-core-engine:latest`, and
  `localhost/hull-core-guard-toolchain:development`, printing
  `env python3 -I tools/product-tests.py --product hull-core --build`.
- Deferred to a capable host with container build network access and full
  rootless engine support:
  - Building updated product runtime images from `Containerfile.base` across all
    eight products (`--hull-setup` or `tools/product-tests.py --product <name> --build`),
    which exercises the new inline `stat` + `podman run --help` build-time
    verification inside `podman build`.
  - Restricted-mode requalification and `--mode runtime` (including
    `SessionEngineTests.test_egress_session_engine_proxy_environment_readiness_nested_and_build`
    verifying both default no-proxy and explicit opt-in `--http-proxy=true` /
    `--build-arg HTTPS_PROXY=...`), plus the remaining `hull-core` runner modes
    (`setup`, `setup-runtime`, `qualification`, `wrapper`,
    `network-feasibility`, `network-policy`, `mux`, `guard`, `network`).
