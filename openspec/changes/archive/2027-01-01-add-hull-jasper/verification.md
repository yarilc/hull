# Verification

## Selection

`python3 -I -B tools/select-tests.py main HEAD` selected 41 changed paths in the default tier. The map SHA-256 was `36210e2570aa010fa4a4ce46ad113a201f0f3af2f152b46abf5f1f36c652a862`.

The selected unit modules were `test_alignment`, `test_areas`, `test_assemble`, `test_image_pins`, `test_launcher`, `test_macos_launcher`, `test_network_runtime`, `test_network_tls_fixture`, `test_parity`, `test_product_tests`, `test_products`, `test_release_packaging`, `test_release_run`, `test_render_docs`, `test_runtime`, `test_setup`, `test_setup_runtime`, `test_setup_wrapper`, `test_toolchains`, `test_update_check`, `test_verify_published_release`, and `test_wrapper` (22 modules).

The selector chose these 12 changed Python files for Python 3.9 compilation: `tests/products/hull-jasper/test_image_pins_agent.py`, `tests/products/hull-jasper/test_network_runtime_agent.py`, `tests/products/hull-jasper/test_runtime_agent.py`, `tests/products/hull-jasper/test_setup_runtime_agent.py`, `tests/products/hull-jasper/test_setup_wrapper_agent.py`, `tests/products/hull-jasper/test_wrapper_agent.py`, `tests/test_areas.py`, `tests/test_products.py`, `tests/test_release_run.py`, `tests/test_render_docs.py`, `tests/test_update_check.py`, and `tools/render_docs.py`.

## Static and repository checks

- `python3 -I -B tools/assemble.py check`: passed.
- `python3 -I -B tools/render_docs.py --check`: passed.
- `python3 -I -B tools/legacy-names.py`: passed.
- `python3 -I -B tools/parity.py check block`: block and claude aligned.
- `python3 -I -B tools/update-check.py inventory --repo hull`: zero inventory gaps and zero differing copies.
- `openspec validate add-hull-jasper --strict`: passed.
- `python3 -I -B .github/scripts/privacy.py staged`: passed before the code commit; `privacy.py check --ref add-hull-jasper` passed after it.
- `git diff --check main..HEAD`: passed.
- `bash tools/shellcheck.sh .`: passed; Podman emitted only the expected amd64 image on arm64 warning.
- `bash tools/powershell.sh .`: 78 PowerShell cases and 7 product-selection cases passed, zero failures.
- Python 3.9.25 in `localhost/al2023-systemd:1.1.0` compiled all 12 selected changed Python files.

## Unit and product suites

The selected changed static and unit suites ran in `localhost/docgen:1.1.0` as UID 1000, with `/work` on a private native tmpfs. The command was `python3 -B tools/parallel_tests.py -j 1 test_alignment test_areas test_assemble test_image_pins test_products test_product_tests test_render_docs test_update_check test_release_run test_toolchains`. It reported `Ran 356 tests: 356 passed, 0 skipped, 0 failures`.

All eight product suites also ran in the same container with four workers. `python3 -I -B tools/product-tests.py --product all` reported `Ran 800 tests: 482 passed, 318 skipped, 0 failures`. The Jasper-only suite reported `Ran 68 tests: 60 passed, 8 skipped, 0 failures`.

The Jasper host suite ran with `HULL_RUNTIME_TESTS` unset. Its three real-Podman tests were skipped by their opt-in guards: two Jasper runtime image tests and one provider network runtime test. Two setup-runtime cases separately require WSL. The other three Jasper skips cover shared shell equivalence and reference-image fixtures. These host-suite skips are separate from the image-backed CLI runner modes: `localhost/hull-core:latest` and `localhost/hull-core-guard-toolchain:development` are both absent, so the selector's `hull-core --mode` commands cannot start their image-backed tests.

The repaired Jasper checks cover the full qualification/setup installation dependency set and host-side import, production proxy image preparation with immutable ID, runner-supplied `CONTAINER_HOST` preservation in clean credential-free environments, mocked `setUpClass` Podman calls, exact retained denial records for provider profiles, EOF handling, Vibe install/version and per-architecture pin checks with negative mutations, curl CA trust mutations, reserved environment behavior in all network modes, unset environment forwarding, exact exclusion arguments, and shell/probe command shapes.

## Offline package dry run

`python3 -I -B .github/scripts/package_release.py --product all --output-dir <scratch> --source-repository example/hull --source-revision cd9d79b2a77760e09b1d712b3693bc6071ddfc3a` and `python3 -I -B .github/scripts/package_release.py --verify-archives <scratch>` passed on the final code commit. The run produced 16 archives and 16 sorted `SHA256SUMS` entries; archive privacy, links, extracted checks, `--hull-version`, and `--hull-help` passed. Scratch output was removed.

## Image-backed build limits

The selector's image-backed `hull-core --mode` checks are blocked before test execution by the two missing local images named above. Separately, a direct Jasper wrapper `--hull-build` attempt rejected the configured remote TCP Podman context (`remote TCP/SSH Podman contexts are not supported; use a local Unix socket`); the nested build environment also could not resolve `deb.debian.org`. Jasper image build and real runtime qualification therefore remain unavailable in this session.
