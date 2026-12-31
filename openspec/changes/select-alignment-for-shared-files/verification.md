# Verification

## Baseline and coverage

On `main` at `14b6a190`, the scan covered 137 tracked paths; 94 did not select `test_alignment`, including `network/README.md`. Baseline `python3 -B tools/parallel_tests.py test_areas`: 40 tests in 4.573s with 4 workers, OK. After the change, 137 paths were scanned and 0 lacked `test_alignment`. The updated `test_areas` run passed 50 tests in 10.143s with 4 workers, OK.

## Documentation review

- `CHANGELOG.md`: no entry needed. `[Unreleased]` is empty, and a case-insensitive search for `select-tests` or `test-areas` found no prior entry.
- `docs/launcher-test-map.md`: the `tests/test_areas.py` row still accurately describes the map, library and selector.
- `AGENTS.md` Testing Guidelines and `docs/release-cycles.md`: both describe how to run the selector, not its internal rules.
- `git diff --stat` before this record listed only the five intended code, map and test files. The change directory is the only additional edit location.

## Selection and checks

`python3 -I tools/select-tests.py` (working tree):

```text
11 changed paths since HEAD (working tree), tier default
Unit tests:
  python3 -B tools/parallel_tests.py test_alignment test_areas test_assemble test_product_tests test_products
Lint:
  compile with Python 3.9 (Rocky 9 image): tests/test_alignment.py tests/test_areas.py tools/areas.py tools/select-tests.py
Checks:
  git diff --check
  python3 -I tools/legacy-names.py
  openspec validate select-alignment-for-shared-files --strict
map sha256 362cf4a1536d98db578b5814ada58bb19307282b51484d9c95218930287d9f4b
```

- `python3 -B tools/parallel_tests.py test_alignment test_areas test_assemble test_product_tests test_products`: 145 tests in 60.945s with 4 workers, OK. A cheaper, faster model ran the prepared script; its report matched the log.
- Python 3.9 compile of `tools/areas.py`, `tools/select-tests.py`, `tests/test_areas.py`, `tests/test_alignment.py` in `localhost/al2023-systemd:1.1.0`: all four OK. The checkout was mounted read-only with `--network=none --pull=never`; `compile()` wrote no files. A cheaper, faster model ran the prepared script; its report matched the log. The selector calls this a Rocky 9 image, while the required session-library image was used.
- `git diff --check`: exit 0, no output.
- `python3 -I tools/legacy-names.py`: exit 0, no output.
- `openspec validate select-alignment-for-shared-files --strict`: exit 0, `Change 'select-alignment-for-shared-files' is valid`.
- `python3 -I -B .github/scripts/privacy.py staged`: exit 0, no output.
- `python3 -I -B .github/scripts/privacy.py check --ref HEAD`: run after commit; result reported to the coordinator.

## Focused checks

- `python3 -B tools/parallel_tests.py -k Library test_areas`: 14 tests in 0.357s, OK.
- `python3 -B tools/parallel_tests.py -k ScanReader test_areas`: 5 tests in 0.168s, OK.
- `python3 -I tools/select-tests.py network/README.md`: selected `test_alignment` under Unit tests, exit 0.
- `python3 -B tools/parallel_tests.py test_alignment`: 32 tests in 9.299s, OK; `git diff -U0 tests/test_alignment.py` showed only two comment lines.
- `python3 -I tools/select-tests.py --json HEAD HEAD`: exit 0 and loaded the map.
- The selector included `test_alignment` for `launcher/core.sh`, `setup/family-paths.json`, `tests/test_runtime.py`, and all seven tracked `products/*/agent/profile.json` paths.
- `python3 -B tools/parallel_tests.py -k Guard test_areas`: 3 tests in 9.069s, OK. With the new guard loop temporarily disabled, `test_mutations_are_named` failed as expected: 1 test in 3.923s, `FAILED (failures=1)`, missing `shared file without test_alignment: network/README.md`. The file was restored byte for byte.
- `python3 -B tools/parallel_tests.py test_areas`: 50 tests in 10.143s, OK; 5.570s slower than baseline.
