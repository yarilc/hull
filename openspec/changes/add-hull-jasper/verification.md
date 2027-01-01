# Verification

## Selection

`python3 -I tools/select-tests.py` selected the default tier with 30 changed paths. The selected map SHA-256 was `36210e2570aa010fa4a4ce46ad113a201f0f3af2f152b46abf5f1f36c652a862`.

## Product and static checks

- `python3 -I tools/assemble.py list`: listed all eight products.
- `python3 -I tools/assemble.py check`: passed.
- `python3 -I tools/render_docs.py --check`: passed.
- `python3 -I tools/legacy-names.py`: passed.
- `python3 -I tools/parity.py check block`: `block: aligned`, `claude: aligned`.
- `python3 -I tools/update-check.py inventory --repo hull`: zero inventory gaps and zero differing copies, including `mistral-vibe` and `cpython-3.14`.
- `openspec validate add-hull-jasper --strict`: passed.
- `git diff --check` and `git diff --cached --check`: passed.
- `python3 -I -c "import network.agent_profile ..."` as written in task 1.1 cannot import the repository package under Python isolated mode (`ModuleNotFoundError: network`). Repeated the schema validation with the absolute repository path inserted into `sys.path`; profile and policy both validated.
- `bash -n products/hull-jasper/agent/hooks.sh`: passed. `tools/shellcheck.sh` accepts a directory, so the file-specific command from task 1.2 refused the file path; `bash tools/shellcheck.sh products/hull-jasper/agent` and the selected full `bash tools/shellcheck.sh .` both passed.
- Python 3.9 compilation of every file selected by the map passed in `localhost/al2023-systemd:1.1.0` (Python 3.9.25). The selected Rocky 9 image was not present locally.
- `python3 -I tools/product-tests.py --product hull-jasper`: passed, 59 tests; runtime and setup-runtime image cases skipped because `HULL_RUNTIME_TESTS` was not enabled.
- `python3 -I tools/product-tests.py --product hull-jasper --prepare /hull-scratch/jasper-run/prepare`: passed; prepared tree was removed.
- `python3 -B tools/parallel_tests.py test_products test_render_docs test_areas test_release_run test_update_check`: passed, 162 tests.
- Containerized selected subsets in `localhost/docgen:1.1.0`: `test_wrapper test_setup_wrapper` passed (18 tests); `test_assemble test_image_pins test_product_tests` passed (43 tests). `test_launcher test_setup test_runtime test_network_runtime test_setup_runtime` ran 401 tests with 3 SELinux-label test failures; the other cases passed or were skipped.
- Host selected unit groups ran as separate prepared scripts. `unit-a` ran 130 tests and exited 1 with 6 errors: Python `copytree`/`copy2` hit `EACCES` while copying extended attributes from the workspace's `virtiofs` mount to `/hull-scratch`. `unit-b` ran 562 tests and exited 1 with 16 failures and 1 error: the session denied AF_UNIX socket creation (`EPERM`), did not delegate the cgroup `pids` controller, and rejected SELinux labeling. These failures are session-host limitations; no failing assertion identified a Jasper regression.
- Host `python3 -I tools/product-tests.py --product all` exited 1 in provider tests for six existing agent products; Jasper and hull-core passed. The failures were provider control-socket operations denied with `PermissionError: [Errno 1] Operation not permitted`. In `localhost/docgen:1.1.0`, `python3 -I tools/product-tests.py --product all` passed all eight products (790 tests); the final Jasper-only rerun after the last test-file edits passed 59 tests.

## Release archive dry run

`python3 -I -B .github/scripts/package_release.py --product all --output-dir <scratch> --source-repository example/hull --source-revision <HEAD>` packaged 16 archives. `--verify-archives <scratch>` passed manifest, privacy, links, extracted self-checks, `--hull-version`, and `--hull-help`; `SHA256SUMS` contained 16 sorted entries. The scratch output was removed after recording the result.

## Image and runner-mode checks

The session reported a working rootless Linux Podman engine. The selector listed runner modes that need `localhost/hull-core:latest` and `localhost/hull-core-guard-toolchain:development`; neither image nor the selected Rocky 9 image was present. The workspace practice asks for an unrestricted session to build missing runner images. The operator was asked whether to restart unrestricted or record the unavailable runner modes. Until that is resolved, the Jasper image build and image-backed runtime, qualification, setup-runtime, and network modes remain unavailable.
