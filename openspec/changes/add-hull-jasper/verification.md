# Verification

## Selection

`python3 -I -B tools/select-tests.py main HEAD` selected 43 changed paths in the default tier. The map SHA-256 was `36210e2570aa010fa4a4ce46ad113a201f0f3af2f152b46abf5f1f36c652a862`. The selector included all unit modules, eight product suites, ShellCheck, Python 3.9 compilation, static checks, and the `hull-core` runner modes.

## Static and repository checks

- `python3 -I -B tools/assemble.py list`: listed all eight products.
- `python3 -I -B tools/assemble.py check`: passed.
- `python3 -I -B tools/render_docs.py --check`: passed.
- `python3 -I -B tools/legacy-names.py`: passed.
- `python3 -I -B tools/parity.py check block`: `block: aligned`, `claude: aligned`.
- `python3 -I -B tools/update-check.py inventory --repo hull`: zero inventory gaps and zero differing copies.
- `openspec validate add-hull-jasper --strict`: passed.
- `python3 -I -B .github/scripts/privacy.py staged`: passed before commit.
- `python3 -I -B .github/scripts/privacy.py check --ref add-hull-jasper`: passed after commit.
- `bash tools/shellcheck.sh .`: passed. Podman emitted only the expected amd64 image on arm64 warning.
- `bash tools/powershell.sh .`: passed, including 78 PowerShell cases and 7 product-selection cases; zero failures.
- `git diff --check main..HEAD`: passed after commit.
- Python 3.9.25 compiled all 12 changed Python files selected by the map in `localhost/al2023-systemd:1.1.0`.

## Unit and product suites

All containerized host suites ran as UID 1000 in `localhost/docgen:1.1.0`, with the checkout copied into a private native `/work` tmpfs. The all-product and Jasper-only runs each used four workers. The full unit suite used one worker to avoid a worker being killed under memory pressure when the npm metadata test ran concurrently.

- `python3 -B tools/parallel_tests.py -j 1`: 1,598 passed, 109 skipped, zero failures. A private `curl` prerequisite stub was on `PATH` for this unit run; `test_spike_rovo_dev` supplies its own synthetic CLI for every network-facing case and did not invoke the stub.
- `python3 -I tools/product-tests.py --product all`: all eight products passed; 796 tests, 318 skipped, zero failures.
- `python3 -I tools/product-tests.py --product hull-jasper`: 56 passed, 8 skipped, zero failures (64 total).
- Jasper `--mode runtime`, `--mode setup-runtime`, and `--mode network` test classes were skipped because `HULL_RUNTIME_TESTS=1` requires unavailable image-backed runtime prerequisites.

The Jasper test changes now cover a disposable allowlisted build context; production-wrapper runtime assertions for the dynamically read Vibe pin, fixed environment, and noexec `/tmp`; fake-Podman launcher behavior across all network modes; opt-in guarded provider traffic; reusable pin and CA validators with negative mutations; an active-versus-archived capability checkout; and PTY account readiness. Documentation and the launcher test map describe these cases.

## Offline package dry run

`python3 -I -B .github/scripts/package_release.py --product all --output-dir <scratch> --source-repository example/hull --source-revision 89106973484a8443eb5ecdbd841f2013b2c934b8` and `python3 -I -B .github/scripts/package_release.py --verify-archives <scratch>` passed after the final code commit. The dry run produced 16 archives and 16 sorted `SHA256SUMS` entries; privacy, links, extracted self-checks, `--hull-version`, and `--hull-help` passed. The scratch output was removed.

## Image-backed checks and follow-up

The selector's image-backed runner modes need `localhost/hull-core:latest` and `localhost/hull-core-guard-toolchain:development`; neither image is available in this session. Running the assembled wrapper's `--hull-build` directly returned `remote TCP/SSH Podman contexts are not supported; use a local Unix socket`. The session's direct build attempt also could not resolve `deb.debian.org` from the nested build environment. The Jasper image build and image-backed build, runtime, qualification, setup-runtime, and network modes are therefore recorded as unavailable and move to **Follow-up after closure**, per `AGENTS.md`.
