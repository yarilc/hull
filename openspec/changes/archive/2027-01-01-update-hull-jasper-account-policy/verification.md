# Verification

Date: 2027-01-01

Runner follow-up from base commit `3298f21` addressed verifier metadata and
link findings.

## Operator-supplied historical evidence

The operator supplied sanitized evidence from Mistral Vibe 3.2.10 under the
original policy revision `mistral-2027-01-01-v1`, at baseline `120bca21`.
Both image builds, device-code account sign-in, and ordinary live requests
succeeded on macOS aarch64 and Windows x86_64. The sessions used
`--hull-netlog --summary`.

| Destination (port 443) | macOS aarch64 allowed | Windows x86_64 allowed | macOS denied | Windows denied |
| --- | ---: | ---: | ---: | ---: |
| `auth.mistral.ai` | 1 | 0 | 0 | 0 |
| `api.mistral.ai` | 10 | 5 | 0 | 0 |
| `console.mistral.ai` | 1 | 1 | 0 | 0 |
| `chat.mistral.ai` | 0 | 0 | 1 | 1 |
| **Total** | **12** | **6** | **1** | **1** |

Each denied row had reason `policy-denied`. The operator identified the
once-per-startup `/api/v1/code/managed-config` request in
`vibe/core/config/admin_config.py` as the chat destination use. Both summaries
had zero attempts to `experiments.mistral.services`,
`o4507101628137472.ingest.de.sentry.io`, and `pypi.org`. These results are
historical v1 evidence and do not establish acceptance of v2. The post-v2
zero-denial account recheck on both platforms, token refresh after expiry, and
a real API key session remain pending.

## Automated checks

The implementation diff was selected with:

```text
python3 -I tools/select-tests.py 120bca21 5fdd8f1862645e9b52da877e9ecdca0de0ffccde --json
```

The second revision is the staged tree used for the selection. The selector
reported map SHA-256
`36210e2570aa010fa4a4ce46ad113a201f0f3af2f152b46abf5f1f36c652a862`, ten
unit modules (`test_alignment test_assemble test_launcher test_macos_launcher
test_products test_release_packaging test_render_docs test_setup
test_update_check test_verify_published_release`), Python 3.9 compilation of
both changed product tests, checks `diff`, `legacy`, `assemble`, `render`,
`product-hull-jasper`, and strict OpenSpec validation.

Checks completed:

- `python3 -I -B tests/test_products.py`: PASS, 43 tests.
- `python3 -I tools/assemble.py check`: PASS.
- `python3 -I tools/render_docs.py --check`: PASS.
- `python3 -I tools/legacy-names.py`: PASS.
- `python3 -I -B tools/product-tests.py --product hull-jasper`: PASS, 68 ran,
  60 passed, 8 skipped, 0 failures. Five skips were runtime-only: two Jasper
  image checks requiring `HULL_RUNTIME_TESTS=1`, one guarded network runtime
  requiring opt-in rootless Podman, and two WSL setup runtime checks. Three
  skips covered reference-image/shell-equivalence assumptions: the shell-mode
  equivalence case, a reference image without the agent CLI, and a reference
  image expected to start Bash. Ran in `localhost/docgen:1.1.0` with private
  tmpfs storage, `HOME=/work/home`, `TMPDIR=/work/scratch`, and
  `HULL_TEST_TMPDIR=/work/scratch`.
- Python 3.9 `compile()` of `test_network_runtime_agent.py` and
  `test_wrapper_agent.py`: PASS, two files, using `localhost/al2023-systemd:1.1.0`.
- `openspec validate update-hull-jasper-account-policy --strict`: PASS.
- An assembled `README.md` and `help/main.txt` explicitly show the four
  account hosts and the single API host. The setup notes, readme notes, help
  source, and launcher test map have no competing host inventory.
- The selected ten-module host suite ran in `localhost/docgen:1.1.0` with
  private tmpfs storage, `HOME=/work/home`, `TMPDIR=/work/scratch`, and
  `HULL_TEST_TMPDIR=/work/scratch`: 606 tests, 3 failure instances and 1
  expected skip. Provisioning mounted `/usr/bin/git` read-only as `/usr/bin/git`,
  mounted the checkout read-only at `/source`, copied it with
  `cp -r /source/. /work/src/`, and chowned `/work/src`, `/work/scratch`,
  `/work/home`, and the bound log directory to UID/GID 1000. The suite then ran
  as that user through `setpriv --reuid=1000 --regid=1000 --clear-groups`. The
  exact in-container command was:

  ```sh
  cd /work/src
  export HOME=/work/home TMPDIR=/work/scratch HULL_TEST_TMPDIR=/work/scratch
  python3 -B tools/parallel_tests.py test_alignment test_assemble test_launcher test_macos_launcher test_products test_release_packaging test_render_docs test_setup test_update_check test_verify_published_release
  ```

  The three failures are two
  subcases of `test_launcher.LauncherHostStateTests.test_selinux_launch_labels_only_the_directories_it_creates`
  and `test_setup.SetupTests.test_selinux_smoke_labels_only_its_disposable_workspace`.
  Running those exact tests from the unchanged `120bca21` baseline reproduced
  all three failures: this container environment reports SELinux but cannot
  provide the expected container labels. No selected failure was introduced by
  this change.
- Explicit `python3 -I -B tools/product-tests.py --product hull-jasper
  --mode network`: BLOCKED before test execution because
  `localhost/hull-jasper:latest` is absent from the rootless Podman engine at
  `CONTAINER_HOST=tcp://127.0.0.1:2375`. The tool reported that the image must
  first be built from the assembled tree. The requested build command was also
  attempted in unrestricted mode and refused by the launcher with `remote
  TCP/SSH Podman contexts are not supported; use a local Unix socket`. No
  direct build bypass was used, and no network-mode result is claimed.
- Runtime build-input comparison: the assembled input set remains
  `Containerfile`, `.containerignore`, `network/relay.py`, `network/mux.py`,
  and `network/revisions.py`; Jasper declares no install files or build-arg
  hook inputs. The changed profile and policy are excluded from the runtime
  build context and do not generate the Containerfile. The calculated
  `build-inputs-hash` is
  `31976ed162117cc3134bdf179017cb6ee44baf00ef52ffe8d37bb18c66840d43`; these
  same input bytes apply before and after the JSON-only policy revision.

`git diff --cached --check`, `python3 -I -B .github/scripts/privacy.py staged`,
and strict OpenSpec validation passed on the staged candidate. After the
follow-up commit, `git diff --check 120bca21..HEAD` passed, and the post-commit
privacy scan passed with `python3 -I -B .github/scripts/privacy.py check
--ref HEAD`.

The runner follow-up re-ran `python3 -I -B tests/test_products.py` (43 tests,
PASS), assembly check, rendered-doc check, legacy-name check, and the Jasper
host product suite (68 ran, 60 passed, 8 skipped, 0 failures). The revised
`tested.authentication` summary is 119 characters and identifies the v1
startup denial and all three pending checks.
