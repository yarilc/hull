# Tasks

Work in `hull-core` only, on the branch `support-large-mirror-indexes`.

**Session rules:**

- **Scratch.** Session scratch (scripts, logs, `HULL_TEST_TMPDIR`, live
  documents, the `main` baseline archive) goes under
  `.scratch/support-large-mirror-indexes/` in the workspace root, with one
  subdirectory and one log per run or subagent. Keep `HULL_TEST_TMPDIR` short,
  for example `.scratch/support-large-mirror-indexes/u-<name>`, in a new
  `0700` directory. Remove the scratch directory once the record holds its
  results. Never add a downloaded registry document to the repository: tests
  build synthetic documents.
- **Unit runs.** Every run passes `-B` to Python, sets `HULL_TEST_TMPDIR` to a
  new private directory, and removes `/usr/local/bin` from `PATH`
  (`session-environment.md` in the shared memory). On the `aarch64` session
  host `AF_UNIX` is denied: cases that use `socket.socketpair()` or Unix
  servers fail there for the session's reasons. Run every unit module also in
  `localhost/docgen:1.1.0` (Python 3.12) with `--network=none`,
  `--user 1000:1000`, the workspace mounted read-only at its host path and
  `--mount type=tmpfs,destination=/work,tmpfs-mode=0700,U=true` as `HOME`,
  `TMPDIR` and `HULL_TEST_TMPDIR`.
- **Python 3.9.** Run the Python 3.9 checks in the Rocky Linux 9 image
  `459155a169a0` and in `localhost/al2023-systemd:1.1.0` (both 3.9.25), with
  the same container options and `PYTHONPYCACHEPREFIX=/work/pycache`.
- **Subagents.** Independent checks run in parallel subagents on a cheaper,
  faster model. Each one gets a prepared script with its own scratch
  directory, log and `timeout 590`. Read every log yourself before you record
  a result. At most two containers run at once.
- **Unavailable checks.** A check that the session cannot run is recorded in
  `docs/validation.md` as unavailable with its reason, never as a pass.
- **Never edit:** `network/proxy.py`, `network/session.py`, `network/mux.py`,
  `network/Containerfile`, `setup/`, a main spec in `openspec/specs/`, any
  wrapper checkout, or a rendered file by hand (`docs/mirrors.md` comes only
  from `tools/render_docs.py`).
- Name no AI model in any file: write "a cheaper, faster model".

## 1. Branch and planning commit

- [x] 1.1 Confirm that `hull-core` is clean on `main` at `f75a26da`, apart from the untracked `openspec/changes/support-large-mirror-indexes/`, then run `git switch -c support-large-mirror-indexes main`. Stage only the change directory, run `python3 -I -B .github/scripts/privacy.py staged`, and commit it as `Propose support-large-mirror-indexes`. Verify that `openspec validate support-large-mirror-indexes --strict` reports no error or warning, that `git status` is clean, and that `git log --oneline -2` shows the commit on top of `f75a26da`.
- [x] 1.2 Export a `main` baseline with `git archive main` into the scratch directory. Run `tests.test_dependency_mirror` there on the host and in `localhost/docgen:1.1.0`, and record the counts and the failing IDs with their session reasons. Verify that the log holds both runs.

## 2. Strict npm rewriter (`mirror_metadata.py`)

- [x] 2.1 Red tests in `tests/test_dependency_mirror.py`, new class `NpmMetadataTests`:
  - a `legacy_npm(data, link)` oracle that copies today's `mirror_metadata.npm()`;
  - a differential case: for at least eight synthetic documents, `npm()` returns bytes equal to `legacy_npm()`. The documents cover scoped names, dropped versions, a non-object `dist` or item, non-ASCII text in names, values and keys, nested arrays, numbers with exponents, escaped surrogates, members before and after `versions`, empty `versions`, and every JSON whitespace character between tokens;
  - a strictness table that expects `ValueError` from `npm()` and `invalid-mirror-index` from `rewrite_index()`: trailing garbage, a second root value, an invalid escape, raw control characters, `NaN`, `Infinity`, `-Infinity`, `1e999`, an unclosed object, an unclosed string, nesting of depth 100,000, a non-object root, a missing or non-object `versions`, a duplicate top-level name, a duplicate version name (also when written with an escape, such as `"1.0.\u0030"`), invalid UTF-8, an encoded surrogate, a UTF-8 byte order mark, and UTF-16;
  - limit cases with `patch.object` on `MAX_MEMBER` and `MAX_MEMBERS`, expecting `IndexTooLarge` and `mirror-index-too-large`: one version over the limit, one top-level value over the limit, one name over the limit, too many versions and too many top-level members. A value that is invalid and shorter than the limit still yields `invalid-mirror-index`;
  - a window case: a number member at the initial window boundary decodes whole. Patch `WINDOW` small, so that the boundary falls inside the number.

  Verify that the new cases fail on the unchanged code (red), and that the existing cases are unchanged.
- [x] 2.2 Implement design D3 in `network/mirror_metadata.py`. Add `MAX_MEMBER = 4 << 20`, `MAX_MEMBERS = 100_000`, `WINDOW = 16 << 10`, `class IndexTooLarge(ValueError)`, a module `DECODER`, `value_at()`, the two-level object reader with digest sets, and `npm_pieces(data, link)`. Make `npm(data, link)` return `b''.join(npm_pieces(data, link))`. Use the standard library only, and nothing newer than Python 3.9. Leave `pypi()`, `SimplePage` and `absolute_link()` unchanged. Verify that 2.1 passes on the host, and that `python3 -B -m py_compile network/mirror_metadata.py` passes in both Python 3.9 images.
- [x] 2.3 Add a heap test: build a synthetic packument of about 32 MiB with at least 4,000 versions and non-ASCII text before tracing. Under `tracemalloc`, consume `npm_pieces()` while only summing lengths and hashing. Verify that the peak stays below 16 MiB, and that the hash equals that of `legacy_npm()` computed after tracing stops. Record the measured peak and time.

## 3. Bounded reading, `gzip` and the large-index lock (`mirror.py`)

- [x] 3.1 Red tests, new class `LargeIndexTests` and additions to the existing classes:
  - **`upstream_request()`.** `Accept-Encoding: gzip, identity` for a PyPI simple page, an npm packument (plain and scoped), and Cargo `config.json`. `Accept-Encoding: identity` for an npm tarball, a PyPI or Cargo artifact route, a Cargo index entry, RPM, Maven, Go, `sumdb` and an ACL route. The existing exact-request cases keep their bytes.
  - **`index_data()`.**
    - It decodes identity, `gzip` and `GZIP` bodies, chunked or with a `Content-Length`. Fed in 1-byte chunks, it produces the same bytes.
    - A 100 KiB `gzip` body of 100 MiB zeros raises `mirror-index-too-large`, with a `tracemalloc` peak under the limit plus 2 MiB. A `Content-Length` over the limit raises without reading.
    - Truncated `gzip`, a corrupt header and bytes after the first member raise `invalid-mirror-index`.
    - `br`, `deflate`, `zstd`, `x-gzip`, `gzip, identity` and `identity, gzip` raise `unsupported-mirror-index-encoding` before reading.
    - The existing `INDEX_TIMEOUT` patch case still raises `asyncio.TimeoutError`.
  - **`transfer()` with a fake `fetch`.**
    - An npm packument above `SMALL_INDEX`, sent with `gzip`, returns `200` with `Content-Length` equal to the body length, no `Content-Encoding` and the bytes of `legacy_npm()`.
    - An invalid, oversized or unsupported body raises the fixed reason with no `sink()` call.
    - `HEAD` and the `Range` refusal are unchanged.
    - The guard of D4 raises `mirror-index-rewrite-mismatch` when the second pass differs; patch `npm_pieces`.
  - **`Proxy.dependency()`.** An invalid metadata body yields `502` and the reason in the traffic log.
  - **Concurrency, with `SMALL_INDEX`, `MAX_INDEX` and `INDEX_TIMEOUT` patched small.**
    - Eight concurrent large npm requests all succeed, and an instrumented `large_index` is never held by two requests at once.
    - Small requests proceed while a large one waits on a slow sink.
    - A waiter times out with `mirror-index-busy`, and the lock is free afterwards.
    - Cancelling a request that holds the lock or a slot releases both.
    - A small PyPI request whose result passes `SMALL_INDEX` takes the lock before it sends.
    - Under `tracemalloc`, the peak of eight concurrent requests stays within the D7 formula for the patched constants.
    - `Client().rewrite_limit._value == MAX_CONCURRENT_REWRITES`, and it is `8`.
  - **`verify()`.** An npm probe of more than 4 MiB, sent with `gzip`, passes. RPM, Maven and Go probes are unchanged.

  Verify that the new cases fail on the unchanged code.
- [x] 3.2 Implement design D1, D2, D4, D5 and D6 in `network/mirror.py`:
  - the constants;
  - `rewritten_metadata()` and `index_limit()`;
  - the encoding choice in `upstream_request()`;
  - `index_data()` with `limit`, `on_large`, the bounded `gzip` decoder and a read deadline that pauses during the lock wait;
  - `rewrite_pieces()`;
  - `rewrite_index()` without the encoding check and with the `IndexTooLarge` mapping first;
  - `Client.large_index`, the lock wait task, and the two-pass npm path with 64 KiB send buffers bounded by `BODY_TIMEOUT`;
  - the retry for small whole-document results over `SMALL_INDEX`;
  - `verify()` with `index_limit()`.

  Keep `MAX_CONCURRENT_REWRITES = 8`. Verify that 3.1 and every older case of `tests.test_dependency_mirror` pass on the host where the session allows it and in `localhost/docgen:1.1.0`, and that `git diff --stat` touches only `network/mirror.py`, `network/mirror_metadata.py` and `tests/test_dependency_mirror.py`.
- [x] 3.3 Run `tests.test_dependency_mirror` in both Python 3.9 images, and `python3 -B -m py_compile network/mirror.py network/mirror_metadata.py` there. Verify that every case passes, or that a failure also fails on the `main` baseline of 1.2 for a named session reason.
- [x] 3.4 Commit groups 2 and 3, after `python3 -I -B .github/scripts/privacy.py staged`, as `Serve large mirror indexes within the proxy memory budget`. Verify that `git status` is clean.

## 4. Documentation

- [x] 4.1 In `docs/templates/mirrors.md.tmpl`, after the ecosystems table, add the "Index limits" paragraph of design D8. Run `python3 -I tools/render_docs.py`, then `python3 -I tools/render_docs.py --check`. Verify that only `docs/mirrors.md` changes among the rendered files, and that `python3 -B tools/parallel_tests.py test_render_docs test_propagate` passes.
- [x] 4.2 In `docs/network-contract.md`, "Dependency mirror", add the two sentences of D8. Leave the parity table and every wrapper row unchanged. Verify with `python3 -I tools/parity.py check` that it reports every check aligned.
- [x] 4.3 Under `CHANGELOG.md` `## [Unreleased]`, add a `### Fixed` entry (create the heading in that section if it is absent). It says:
  - npm metadata up to 64 MiB, and PyPI and Cargo metadata up to 8 MiB, now pass through the mirror, so `npm install next` or `typescript` and `--hull-mirror verify` for `registry.npmjs.org` work;
  - upstream `gzip` is accepted for rewritten metadata;
  - malformed npm metadata (duplicate names, a byte order mark, trailing data) is refused with `invalid-mirror-index`;
  - concurrent large indexes wait for each other and can fail with `mirror-index-busy`;
  - installations rebuild the egress proxy image through setup and requalify once.

  Verify with `git diff -- CHANGELOG.md` that only that entry is added, in the existing style.
- [x] 4.4 Commit group 4, after `privacy.py staged`, as `Document mirror index limits`. Verify that `git status` is clean.

## 5. Live and runtime checks

- [x] 5.1 Live check, only if the session reaches `registry.npmjs.org` and `pypi.org`. Run a scratch script on the host and in the Rocky Linux 9 image. With `--network` allowed and the workspace read-only, it:
  - builds an npm and a PyPI profile in memory;
  - runs `Client().verify()` for both;
  - runs `Client().transfer()` for the abbreviated `next` packument, the full `npm` packument, and the PyPI `numpy` page in JSON and HTML. It uses a sink that counts and hashes, and records status, `Content-Length`, the absence of `Content-Encoding`, the time and the `tracemalloc` peak;
  - checks that every `dist.tarball` of the `next` result routes back, through `route()`, to an approved URL.

  Verify that each step passes and record the numbers. Otherwise record the live check as unavailable with the reason.
- [x] 5.2 Runner modes `--network-policy`, `--network` and `--qualification`, as `tools/select-tests.py` prints them. Prepare the images as `session-environment.md` "Runner modes" describes, and run the modes from a copy of `tests/run-runtime.sh` under the scratch directory, with `--user 1000:1000`. If the egress proxy image builds, also start it with `--memory=256m` and the D7 load in a scratch harness: eight concurrent npm requests of 60 MiB through a local TLS fixture. Record the proxy's peak `memory.peak` or `podman stats` value and its idle resident memory. Verify that every mode that can run passes and that the proxy is not killed. Record each mode or case that cannot run, with its reason.

## 6. Records and closure checks

- [x] 6.1 Run `python3 -I tools/select-tests.py main HEAD` and keep its output with its `map sha256`. Run every unit module it prints, at least `test_dependency_mirror`, `test_mirror_profiles`, `test_network_policy`, `test_session`, `test_tls_proxy`, `test_mux`, `test_render_docs`, `test_propagate`, `test_alignment`, `test_privacy` and the `github-releases` area modules. Use `python3 -B tools/parallel_tests.py` on the host and in `localhost/docgen:1.1.0`. Then run the full unit suite, `python3 -B tools/parallel_tests.py`, the same way. Compare every failure with the `main` baseline. Verify that each failure also exists there with a session reason, and fix any failure caused by the change in the change.
- [x] 6.2 Run the repository checks and verify that each exits 0:
  - `python3 -I tools/render_docs.py --check`;
  - `python3 -I tools/parity.py check`;
  - `python3 -I tools/legacy-names.py .`;
  - `openspec validate support-large-mirror-indexes --strict` with no error or warning;
  - `git diff --check main`;
  - a Markdown link and table check over the changed Markdown files.

  Run markdownlint (`davidanson/markdownlint-cli2`) over `CHANGELOG.md`, `docs/network-contract.md`, `docs/mirrors.md`, `docs/validation.md` and the change Markdown, on the branch and on `main`. Verify that the branch adds no finding beyond the kinds the records accept, or record markdownlint as unavailable.
- [x] 6.3 In a scratch copy of `openspec/`, archive the change and verify that `dependency-mirror` gets 3 added requirements, that each requirement text is at most 500 characters, and that `openspec validate dependency-mirror --type spec --strict` reports only the warning that `main` already reports: the first requirement, "Operator-managed mirror library", is longer than 500 characters. Do not archive in the repository.
- [x] 6.4 Check that `git diff --stat main...HEAD` touches only `network/mirror.py`, `network/mirror_metadata.py`, `tests/test_dependency_mirror.py`, `docs/templates/mirrors.md.tmpl`, `docs/mirrors.md`, `docs/network-contract.md`, `CHANGELOG.md`, `docs/validation.md` and `openspec/changes/support-large-mirror-indexes/`.
- [x] 6.5 At the top of `docs/validation.md`, below the title, add a dated record headed ## Change: `support-large-mirror-indexes` (<date>). It holds actual evidence:
  - the starting state (`main` at `f75a26da`) and the session (host, kernel, Python, file system, Podman, available images, network access);
  - the spike of the design, by reference;
  - the red and green runs with counts on the host, in `localhost/docgen:1.1.0` and in both Python 3.9 images, against the `main` baseline;
  - the heap and concurrency measurements of 2.3 and 3.1;
  - the live check and runtime results of group 5, or each as unavailable with its reason;
  - the `select-tests.py` output and `map sha256`, and the checks of 6.1 to 6.3;
  - the maintenance note: setup rebuilds the egress proxy image, and installations requalify once;
  - the checks that shared an engine;
  - a "Follow-up after closure (pending)" list.

  Keep passed, failed and unavailable evidence apart. Verify with the Markdown checks of 6.2.
- [x] 6.6 Commit the record, after `python3 -I -B .github/scripts/privacy.py staged`, as `Record support-large-mirror-indexes`. Run `git diff --check main` and `python3 -I -B .github/scripts/privacy.py check --ref HEAD`. Verify that both pass, that `git status` is clean, and that `main` still points at `f75a26da`.
- [x] 6.7 Check the contents of `.scratch/support-large-mirror-indexes/`, then remove it. Verify that it no longer exists. Stop here: the runner does not sync specs, archive, merge, tag, propagate, update the shared memory, delete the branch or push.

## Follow-up after closure

- The user pushes `hull-core` `main` after the merge. Then check hosted CI on the exact commit.
- The runtime modes and the 256 MiB proxy load of 5.2 that were unavailable, at the next product release's host runs on WSL and on the macOS Podman Machine.
- `bash tools/mirror-validate.sh` on native Linux, WSL and the Windows Podman Machine, with an npm profile for `registry.npmjs.org`. Check `--hull-mirror verify` and `npm install next typescript` in a mirror session.
- Adoption of the next reference tag by the six wrappers, each with its checklist.

## Workflow follow-up

- Run `openspec-verify-change` on the branch, and revise the plan through `openspec-update-change` if needed.
- Sync the delta into `openspec/specs/dependency-mirror/spec.md`, then archive the change.
- Merge `support-large-mirror-indexes` into `main` with `--no-ff` as `Merge support-large-mirror-indexes`, and run `privacy.py check` on `main`.
- Record the merge and the pending host follow-ups in the shared memory through a `hull-core` commit.
- Push only when the user asks.
