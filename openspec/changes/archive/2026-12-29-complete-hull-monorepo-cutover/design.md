# Design

## Context

See `proposal.md` for the motivation. This section records the state at
`b8e149b`, the merge of Phase 2, which this design starts from.

- **Products.** `products/<name>/` defines seven products. `tools/assemble.py`
  lists, checks and builds them. `tools/product-tests.py` tests the six agent
  products in assembled test trees, and refuses the reference product, which
  the ordinary root run tests through the root copy.
- **Root copy.** The root holds a runnable copy of the reference product:
  - `hull-core.sh` and `hull-core.ps1`;
  - `Containerfile`, `.containerignore` and `agent/`;
  - `help/`, `README.md` and the rendered guides
    `docs/{linux,macos,windows,mirrors,toolchains,security,setup}.md`.

  `assemble.py check` compares it with `products/hull-core/`, and `sync-root`
  rewrites it. The assembler takes every product's entry scripts from the root
  entry. `tests/sandbox_profile.py` reads the root `agent/profile.json` at
  import time, and about 45 test modules depend on it.
- **Releases.** `.github/workflows/release.yml` packages the root product
  only, under a title built from the root profile's name.
  `.github/scripts/package_release.py` already packages `--product all`
  (14 archives), computes functional digests and self-checks several pairs.
  `release-smoke.json` is a schema 1 record of the `1.2.0` reference release:
  one candidate commit, and nothing but the record changed since.
  `tools/verify-published-release.py` expects one archive pair per repository
  and derives the owner from `origin`.
- **Propagation.** The following still exist:
  - `tools/propagate.py` and `tests/test_propagate.py`;
  - `tools/adoption-run.sh` and `tests/test_adoption_run.py`;
  - `tests/spec_alignment.py` and `tools/spec-classes.json`;
  - the parity table of `docs/network-contract.md`;
  - `tools/parity.py`, with the items `table`, `block`, `section` and `specs`;
  - the four capabilities `reference-propagation` (40 requirements),
    `wrapper-spec-alignment` (10), `reference-release-adoption` (3) and
    `adoption-runner` (8).

  `tools/update-inputs.json` declares the six wrappers as repositories, with
  copies of nearly every product input in them.
- **Records.** `docs/validation.md` holds 21,825 lines, and the six
  `docs/validation/hull-*.md` records together 19,401 more. Every change,
  maintenance update, adoption and post-push CI result adds a prose section.
  The shared memory's `status.md` holds 581 lines of history.
- **Fixed constraints from the unit brief:**
  - only `hull-core` changes;
  - the family workspace block keeps its text;
  - `setup/family-paths.json` stays intact;
  - no workflow or tool hard-codes `hull-core` or `hull` as the repository
    name;
  - every requirement text stays within 500 characters;
  - no AI model is named.

### Spikes

All spikes ran in the planning session: Linux aarch64 container, Python
3.11.2, OpenSpec 2.4.1. They ran on disposable clones of `hull-core` at
`b8e149b`, under the workspace `.scratch/plan-complete-hull-monorepo-cutover/`,
which is removed after the plan.

1. **Can a capability be retired cleanly?**
   A spike change held REMOVED-only deltas naming all 61 requirements of the
   four propagation capabilities, each with a reason and a migration, and
   `retire_capabilities: true` in `.openspec.yaml`. The commands were
   `openspec validate <change> --strict`, then `openspec archive <change> -y`.
   - **Result:** the change was valid. Archive printed "Retiring
     openspec/specs/<cap>/spec.md: all requirements removed" for each of the
     four, and "Totals: + 0, ~ 0, - 61".
   - `openspec validate --specs` then passed 48 of 48.
2. **Does a MODIFIED delta that drops a scenario archive?**
   A spike changed `release-runner` "One archive per run", with its only
   scenario renamed.
   - **Result:** archive refused, because the current spec holds a scenario
     that the modified block lacks, and it changed nothing.
   - **Consequence:** this change uses REMOVED plus ADDED under a new name
     wherever a scenario becomes false.
3. **Do the validation records move without breaking the scans and the
   archives?**
   `git mv` moved `docs/validation.md` to `docs/validation/archive/hull-core.md`
   and the six product records to `docs/validation/archive/`. The commit used
   a GitHub noreply identity. Then:
   - `privacy.py check --ref HEAD` passed, and every move was a pure rename
     (`R100`, the same blobs);
   - `legacy-names.py .` found nothing;
   - the privacy line rules found nothing in the moved records or in a new
     `docs/validation/README.md`.

   `privacy.repository_record()` does not match the moved paths, so
   repository-only status must come from `package_release.py`. Packaging
   `--product all` first failed on two dead links: the rendered README's
   `docs/validation.md` and `docs/network-contract.md`'s `validation.md`.
   Three edits fixed it:
   - the validation token in `tools/render_docs.py` now points at
     `docs/validation/README.md`;
   - the two product guide links and the contract link now name the index;
   - the `docs/validation/[^/]+\.md` rule of `repository_only()` became a
     `docs/validation/` prefix rule.

   **Result:** all 14 archives and `SHA256SUMS` verified, no archive held a
   `docs/validation` path, and the README's validation link became a source
   URL ending in `docs/validation/README.md`.
4. **Do the tests run without the root product copy?**
   The spike made these changes:
   - removed the root copy files listed above;
   - added `entry/hull.sh` and `entry/hull.ps1` (copies of the root entries);
   - pointed the assembler's entry source at them;
   - added a `REFERENCE_PRODUCT` constant;
   - dropped the root comparison from `check`;
   - made `tests/sandbox_profile.py` assemble the reference into a private
     temporary tree when the checkout has no `agent/profile.json`.

   Then `assemble.py check` passed, and these modules ran under
   `tools/parallel_tests.py` with `HULL_TEST_TMPDIR` on the workspace mount:
   `test_agent_profile`, `test_wrapper`, `test_setup_wrapper`,
   `test_image_pins`, `test_session`, `test_launcher`, `test_alignment`,
   `test_products`, `test_assemble`, `test_render_docs`,
   `test_product_packaging` and `test_release_packaging`.
   - The first run failed at import: `tests/wrapper_harness.py` reads
     `tests/fake_podman.py` through the product root. Copying the checkout's
     `tests/` into the private tree fixed it.
   - `test_agent_profile`, `test_wrapper`, `test_setup_wrapper`,
     `test_image_pins` and `test_session` passed.
   - `test_launcher` had 21 failures. An unmodified clone in the same session
     had the same 21, from the session: `noexec` state paths, missing SELinux
     labels, and the `pids` controller.
   - The failures expected from the removal were:
     - `test_assemble` 25: root consistency and `sync-root`;
     - `test_render_docs` 22: root targets;
     - `test_alignment` 10: sibling copy and spec alignment;
     - `test_products` 13 and `test_product_packaging` 3: fixtures that copy
       the root entry and profile.

     They are rewritten in tasks 2.2 to 2.4.
5. **Which changes move a product's functional digest?**
   `product_functional_hashes(root, 'all')` was compared before and after
   four edits:
   - a `VERSION` bump changed no digest;
   - a line added to `products/hull-amber/agent/hooks.sh` changed only
     `hull-amber`'s;
   - a line added to `launcher/core.sh` changed all seven;
   - a line added to `products/hull-amber/docs/claude.md` changed none;
   - a comment edited in `Containerfile.base` changed all seven, because the
     composed `Containerfile` is a functional file.

   This confirms that a smoke run keyed by digest stays valid for unchanged
   products.
6. **Do this change's deltas archive?**
   The change directory was copied into a clean clone and archived there.
   - **Result:** the four capabilities were retired, with "Totals: + 48,
     ~ 44, - 96".
   - `openspec validate --specs` passed 49 of 49.
   - With `--strict`, only the 12 earlier failures remained, all with
     requirements over 500 characters.
   - `shared-test-harness` received its Purpose.
   - `legacy-names.py` then reported one line, the new `product-naming` text
     "`sandbox-ref-N` tags SHALL remain as history". Its citation is updated
     in task 6.4.
   - After the verification-driven revision, which added the `network-egress`
     delta and the `shared-launcher` successors, the same dry-run on a clone
     of the implemented branch archived with "Totals: + 52, ~ 45, - 100".
     `openspec validate --specs` passed 49 of 49, `--strict` showed only the
     12 earlier failures, and `legacy-names.py` found nothing. The archived
     `network-egress` and `shared-launcher` specs then held no requirement on
     sibling wrapper checkouts, reference tags, adoption checklists or parity
     tables. The word "sibling" remains only for other products' host paths,
     the sibling `powershell-toolchain` kit, and statements that no sibling
     checkout is needed.
7. **How long does assembly take?**
   In memory: `hull-core` alone took 0.17 s (93 files), and all seven took
   1.05 s.

## Goals / Non-Goals

**Goals:**

- One clean monorepo checkout releases, verifies and smoke-tests the whole
  family, under either name, `hull-core` or `hull`.
- No product file exists twice in the repository, and no tool reads the root
  as a product.
- Every retired mechanism leaves no reference in current-state files, tests,
  the test map or the specs.
- A routine change or maintenance update writes no prose record, and only
  releases and real-host runs write release records.

**Non-Goals:**

- Changing any wrapper or kit checkout, or the family workspace block's text.
- Renaming the GitHub repository, archiving the wrappers, pushing, tagging or
  creating a release. The operator does these after the change.
- Changing `.github/scripts/privacy.py`. It must stay byte-identical to
  `toolchain-kit/.github/scripts/privacy.py`, and changing both needs a
  `kit-ref-N` adoption by the kits.
- Changing behavior that an installed product shows to its operator, apart
  from where releases are published.
- Fixing the 12 earlier `--strict` spec failures, or renaming "wrapper" in
  behavior specs. There, "wrapper" denotes an assembled product, and the
  term stays.

## Decisions

### D1. Order of the work

Work on one `hull-core` branch, `complete-hull-monorepo-cutover`, in this
order, so that each commit leaves a tested tree:

1. Reference identity and shared entry scripts.
2. The test harness without a root copy.
3. Removal of the root copy, then rendering, assembly and the landing page.
4. Packaging, smoke schema 2 and the helpers.
5. The release and verification workflows.
6. Retirement of the propagation machinery, and the inventory and test map.
7. The records and documents.
8. The memory.

The alternative, one large commit, would hide which step broke a test.

### D2. One declaration of the reference product

`tools/assemble.py` declares `REFERENCE_PRODUCT = 'hull-core'`. Every tool
that needed the root profile's name imports it:

- `product-tests.py`, `render_docs.py` and `select-tests.py`;
- `package_release.py`, through its assembler loader;
- `tests/sandbox_profile.py`.

The reference product is the one the root suite tests and whose shared cases
run with the fixture agent. `tools/` is outside the identifier scan, so the
constant breaks no neutrality rule.

The alternative, a field in `setup/family-paths.json`, was rejected because
that file must stay intact. A marker in `products/hull-core/` would be a new
product file read by tools.

### D3. Shared entry scripts

`hull-core.sh` and `hull-core.ps1` move with `git mv` to `entry/hull.sh` and
`entry/hull.ps1`:

- their comments become product-neutral ("the same in every product");
- the ShellCheck `source=launcher/core.sh` directive stays valid, because
  `tools/shellcheck.sh` runs from the checkout root.

The assembler writes them as `<name>.sh` (mode 0755) and `<name>.ps1`,
byte for byte, and refuses a missing shared entry. The shim tests
`tests/windows/shim_tests.ps1` copy `entry/hull.ps1` under the fixture name.
The launcher tests copy `entry/hull.sh` instead of the checkout's
`<name>.sh`.

Only their comments change, to product-neutral text; their code is
unchanged. The entries are functional files, so the comment change moves
every product's functional digest, which D9 already expects.

### D4. No product at the root

The following go:

- the files listed in Context, through `git rm`;
- `tools/assemble.py sync-root`, `_root_differences` and their tests.

`assemble.py check` validates and assembles every definition in memory. It
also refuses any root path that is a product path: an entry script,
`agent/`, `help/`, `Containerfile`, `.containerignore` or one of the rendered
guide names.

`tools/render_docs.py` changes:

- it loses the reference and wrapper footer variants: the "adopted from
  `hull-core` tag" line, the Propagation guide link and the two
  `GENERATED_NOTICE` forms become one product form;
- `--check` with no `--target` renders every product's documents in memory,
  like assembly, and writes nothing;
- `--target <tree>` and `--help-only` stay for assembled trees and for the
  fixture help outputs under `tests/fixtures/*/help/`, which stay tracked and
  checked;
- a target without `agent/profile.json`, such as the monorepo root, is
  refused, naming `tools/assemble.py build`.

`docs/templates/README.md.tmpl` and the guide templates stay, because every
product renders from them.

Alternative considered: keeping a root copy as a convenience checkout. It is
the duplicate this phase removes. Developers run a product with
`tools/assemble.py build <name> --output <dir>`, as the landing page says.

### D5. Tests without a root copy

`tests/sandbox_profile.py` separates two roots, as spike 4 showed:

- `REPOSITORY` is the tests' parent;
- `REAL_ROOT` is the product under test.

In a product tree the two coincide. In the monorepo checkout, which has no
`agent/profile.json`, `REAL_ROOT` is built once per process:

1. It builds the reference product into a private directory under
   `HULL_TEST_STATE_ROOT`, `HULL_TEST_TMPDIR` or the system temporary
   directory.
2. It copies the checkout's `tests/` into that tree, without `products/` and
   caches.
3. It removes the tree at exit.

Fixtures and helpers come from `REPOSITORY`. Measured cost: 0.17 s per worker
process. `tools/parallel_tests.py` keeps its four workers, and each one
assembles once.

`tools/product-tests.py` changes:

- it accepts `hull-core`, and `--product all` includes it;
- the three generic host modules then also run in the reference tree, which
  costs a little time in CI, and is accepted for one uniform rule;
- `--build` builds the product image from its test tree, running
  `--hull-build` under maintenance with the tree's own variables;
- `--prepare DIR` writes the test tree to an empty directory and runs
  nothing, for host scripts and the release runner;
- `-k` is kept.

`tests/run-runtime.sh` runs only in a product tree. At the monorepo root it
exits nonzero and names `python3 -I tools/product-tests.py --product hull-core
--mode <mode>`. Runner modes always go through `product-tests.py`.

The static checks that the alignment checkout check held move to
`tests/test_products.py`: no product file under `tests/products/` may define
`SessionEngineTests` or `CommonRuntimeTests`.

Alternative considered: a tracked, generated reference tree under `tests/`.
It would bring back the duplicate and its synchronization.

### D6. Landing page

The root `README.md` is hand-written. It holds:

- what Hull is;
- a table of the seven products, with display name, harness and both archive
  names for `vX.Y.Z`;
- guidance to download only the needed archives from the family release, and
  to run the setup guide inside the extracted archive;
- the eleven kits as links;
- the contributor commands: `assemble.py list|check|build`, `product-tests.py`,
  `parallel_tests.py`, `select-tests.py` and the release guide.

A new test in `tests/test_products.py` reads the names from
`assemble.py list`, the display names and harness names from each profile,
and the kit names from `tools/parity.py`'s `KITS`. That tuple stays checked
against `docs/propagation.md` "Toolchain kits". The test fails naming the
missing entry. Generated rendering was rejected because the page is
prose-heavy and changes rarely.

### D7. Family release workflow

`release.yml` keeps its two jobs and its pinned actions:

- `verify` reuses `ci.yml`;
- `release` checks out the tag with full history, sets `tag=$GITHUB_REF_NAME`,
  then:
  1. runs `--check-tag "$tag"` and `--check-smoke "$tag"`;
  2. sets `SOURCE_DATE_EPOCH` from the tag's commit;
  3. runs `--product all --tag "$tag" --output-dir dist`;
  4. runs `sha256sum -c` inside `dist` and `--verify-archives dist`;
  5. runs `--extract-notes "${tag#v}"` into a notes file;
  6. runs `actions/attest-build-provenance` on `dist/*`;
  7. runs `gh release create "$tag" dist/* --title "Hull $tag" --notes-file
     … --verify-tag`.

`gh` targets `GITHUB_REPOSITORY`, so the workflow names no repository and no
product. The packager resolves archived source links from `GITHUB_REPOSITORY`,
as it does today.

### D8. Packager in the monorepo

`package_release.py` changes:

- `--check-version` checks `VERSION` and that every product definition
  assembles;
- `--check-tag` is unchanged;
- `--output-dir` and `--functional-hash` without `--product` refuse a
  checkout with `products/`, and keep working on a product tree given with
  `--root`. Tests use it that way, and so does the self-check of extracted
  archives;
- `repository_only()` treats every path under `docs/validation/` as
  repository-only (spike 3).

`--extract-notes X.Y.Z` prints the changelog section, then
"### Pinned runtime components":

- the base image of `Containerfile.base`, once;
- one sub-list per product, with its `ARG *_VERSION` pins and `.version`, in
  `assemble.py list` order;
- a product without agent pins, such as `hull-core`, is listed as "shell
  only".

The notes pass the existing notes privacy check.

`read_profile_name(root)` stays for product trees only.

### D9. Smoke record schema 2

```json
{
  "products": {
    "hull-amber": {
      "aarch64": {
        "commit": "<40 hex>",
        "date": "YYYY-MM-DD",
        "functional_sha256": "<64 hex>",
        "host": "<host text>",
        "operator": "<handle>",
        "tests": {"session": "pass", "setup": "pass", "version": "pass"},
        "version": "1.3.0"
      }
    }
  },
  "schema": 2
}
```

Each test result is `pass`, `fail` or `not-run`. The canonical bytes are
those of `json.dumps(record, indent=2, sort_keys=True, ensure_ascii=True)`
plus LF. The packager writes the record through one function, and the
PowerShell helper reproduces those bytes with a small hand-written
serializer. The serializer handles objects, strings and the integer `2`, and
escapes like Python, with lowercase `\uXXXX` for any non-ASCII character.

`--check-smoke vX.Y.Z` does the following, without network:

1. It runs `--check-tag`.
2. It reads the record and refuses a schema other than 2.
3. It computes every listed product's current functional digest.
4. For each product and each of `x86_64` and `aarch64`, it requires:
   - every field;
   - `functional_sha256` equal to the current digest;
   - three `pass` results;
   - a full commit that `git merge-base --is-ancestor` accepts against
     `HEAD`.
5. It refuses an entry for a product that `products/` does not define.

It reports every failure, grouped per product and architecture. The recorded
`version` is not compared with the tag, so an unchanged product's run stays
valid in later releases.

The digest at the recorded commit is not recomputed. That would mean running
the packager of an old commit in CI, and the digest equality with the
candidate already proves that the released payload is the tested one.

`--report-smoke` prints `<product> <arch>: ready|stale|missing|failing
(<detail>)` and exits 0, even when the record is missing or malformed.

Migration: `release-smoke.json` becomes `{"products": {}, "schema": 2}` in
canonical form. Every functional digest changes in this phase anyway (D17
changes recipe comments), so no `1.2.0` run could stay valid. The `1.2.0`
runs stay in Git history and in the archived record.

### D10. Smoke helpers

`tools/smoke-candidate.sh`, for Linux and macOS (Bash, ShellCheck-clean):

```text
bash tools/smoke-candidate.sh --operator HANDLE --host TEXT \
    [--product NAME|all|stale] [--archives DIR] [--keep]
bash tools/smoke-candidate.sh --package-only --output DIR
```

1. It refuses a dirty checkout (except `release-smoke.json`) before it
   packages anything.
2. It packages `--product all` into a new private `0700` work directory, or
   takes `--archives`. Then it runs `sha256sum -c` and `--verify-archives`,
   which print each archive's digest.
3. It writes `candidates.json` (version, commit, digest per product) beside
   the archives.
4. It selects products: `stale` (the default) selects those whose entry for
   `uname -m`, with `arm64` mapped to `aarch64`, lacks a passing run of the
   candidate digest.
5. Per product, it extracts the `.tar.gz` into the work directory, then runs
   these checks:
   - `bash ./<name>.sh --hull-setup` attached to the operator's terminal,
     because setup refuses a non-interactive terminal. The helper itself
     refuses when standard input is not a terminal;
   - `version`: `~/.local/bin/<name> --hull-version` must print
     `<name> <version>`;
   - `session`: `~/.local/bin/<name> --hull-shell -c true`, from a new empty
     workspace directory.

   Checks after a failed `setup` are `not-run`.
6. It writes each run at once, through
   `package_release.py --record-smoke <product> <arch> <run.json>`, which
   validates the run and rewrites the record canonically. A failed run is
   recorded, and the helper exits nonzero.

The helper never commits, pushes or edits another file. It removes the work
directory unless `--keep` is given.

`tools/smoke-candidate.ps1`, for Windows (PowerShell 5.1 and 7, ASCII,
PSScriptAnalyzer-clean, no Python):

```text
powershell -File tools\smoke-candidate.ps1 -Archives DIR -Operator HANDLE `
    -HostDescription TEXT [-Product NAME|all|stale] [-Record FILE]
```

1. It takes the archives that `--package-only` wrote, for example in the WSL
   distribution, from a clean checkout at the candidate commit.
2. It verifies `SHA256SUMS` with `Get-FileHash` before extracting anything.
3. It reads the digests from `candidates.json`.
4. Per product, it extracts the `.zip` and runs `.\<name>.ps1 --hull-setup`
   interactively. Then it runs `version` and `session` through
   `%LOCALAPPDATA%\Programs\<name>\<name>.ps1`, and records the run as
   `x86_64`.
5. `-Record` defaults to `release-smoke.json` in the checkout that holds the
   script.

Tests run offline with fixtures under `tests/fixtures/smoke/`:

- stub archives whose entry scripts and managed commands are small scripts
  that print the expected output, or fail on request;
- a fake `HOME` and `LOCALAPPDATA`;
- golden records.

`tests/test_smoke_candidate.py` runs the Bash helper under a
pseudo-terminal. `tests/windows/smoke_candidate_tests.ps1` runs the PowerShell
helper under PowerShell 7 in the pinned image, through `tools/powershell.sh`.
Both compare their output with the same golden records, so the Python
writer and the PowerShell serializer cannot drift. Windows PowerShell 5.1 is
follow-up.

Alternatives considered:

- Recording runs by hand: error-prone and non-deterministic.
- A Python helper on Windows: Windows hosts are not guaranteed to have
  Python.

### D11. Verifying the published release

`tools/verify-published-release.py` has two modes:

```text
python3 -I tools/verify-published-release.py [--repo OWNER/NAME] [--dest DIR] vX.Y.Z
python3 -I tools/verify-published-release.py --kit [--owner OWNER] [--dest DIR] vX.Y.Z REPO...
```

In family mode:

1. The slug is `--repo`, or `origin`'s `OWNER/NAME`, resolved through
   `gh api repos/<slug> --jq .full_name`. GitHub's rename redirect then gives
   the current name.
2. It requires exactly the two archives of each `assemble.py list` product,
   plus one `SHA256SUMS`.
3. It peels the tag, downloads into a new directory and runs
   `sha256sum`-equivalent checks.
4. It runs `gh attestation verify` for each archive with `--repo <slug>
   --signer-workflow <slug>/.github/workflows/release.yml`.
5. It ends with `verify_archives` over all pairs.

Kit mode keeps its contract. The resolved slug is printed for the record.

### D12. One changelog

Hull-core's `CHANGELOG.md` becomes the family changelog. Product-specific
entries start with the bold product name. Task 8.6 reads each wrapper's
`CHANGELOG.md` `[Unreleased]` section at its `main`, read-only, and sorts its
entries into two kinds:

- copies of `hull-core` entries, which adoption added: they are dropped;
- agent-specific entries: they are added with the product prefix.

The review list of the decisions goes into this change's `verification.md`.

The `[Unreleased]` section also gains a **BREAKING** entry: the six wrapper
repositories no longer release, and products are downloaded from the family
release. The released sections `[1.2.0]` and earlier stay as they are; they
describe the reference product.

### D13. Host scripts take product trees

- **`tools/release-run.sh vX.Y.Z`** checks four things: the tag is annotated,
  matches `VERSION`, is `HEAD`, and the tree is clean. Then it:
  - prepares each product's test tree with `product-tests.py --prepare` under
    its private directory;
  - builds every product image with `--build`, the guard toolchain and the
    engine;
  - runs the full checklist; mode entries call
    `python3 -I tools/product-tests.py --product <p> --mode <m>`.

  Logs and the archive are named `hull-<tag>-<host>-<time>`.
  `tools/run-common.sh` stays, now used by the release runner only. A failed
  product build skips only that product's modes.
- **`tools/mirror-validate.sh`** takes a product tree, or `--product NAME`, in
  which case it assembles privately.
- **`tools/mirror-validate.ps1` and `tools/windows-validate.ps1`** take a
  product tree, extracted from a `.zip` or assembled. Their default directory
  is refused when it is the monorepo.
- **`tests/smoke-macos.sh` and `tests/smoke-windows.ps1`** take the product
  tree as `--checkout` and `-Checkout`, and default to their tree's parent as
  before. Inside a prepared test tree, that is the product.

Every refusal names `tools/assemble.py build <name> --output <dir>` or
`product-tests.py --prepare`.

### D14. Retired machinery

- **Removed:** `tools/propagate.py`, `tests/test_propagate.py`,
  `tools/adoption-run.sh`, `tests/test_adoption_run.py`,
  `tests/spec_alignment.py` and `tools/spec-classes.json`. So are the
  propagation and adoption sections of the documents.
- **`tools/propagate_kit.py`** stays: the kits still receive
  `toolchain-kit/.github/` through `kit-ref-N`.
- **`tools/parity.py`** keeps only `block`:
  - the source is the checkout that holds the tool (`ROOT`), so a checkout
    named `hull` works;
  - the kits are found in `ROOT.parent`, or in `--workspace`;
  - the workspace root's `AGENTS.md` and `CLAUDE.md` are checked;
  - other item names are refused with exit 2;
  - `KITS` stays, checked against `docs/propagation.md`.
- **`tests/test_parity.py`** keeps the block tests and the `KITS` equality.
  Its "agent capability per product" check moves to `tests/test_products.py`.
  Its spec-class checks go.
- **`tests/test_alignment.py`** keeps the identifier scan of the shared
  directories and `.github/`, with the identifiers of every
  `products/*/agent/profile.json`. It loses the sibling copying, the sibling
  family-table comparison, `ADOPTION_PENDING` and `SpecAlignmentCheckout`. The
  family table is compared with the definitions only, in
  `tests/test_products.py`.
- **`tools/legacy-names.py`** loses:
  - `docs/validation.md` from `SKIPPED_FILES`; the `docs/validation/`
    prefix covers the archive;
  - `PARITY_HEADER` and its table logic;
  - the two `reference-propagation` citations.

  The `product-naming` citation follows the new text (spike 6).

### D15. Inventory without wrappers

- **`tools/update-inputs.json`:**
  - `repositories.products` becomes `["hull-core"]`, a logical id;
  - every location in the six wrappers is deleted;
  - the skip list gains `docs/validation/`.
- **`tools/update-check.py`** resolves the products repository to its own
  checkout (`ROOT`), whatever its directory is named, and the kits to
  `--workspace`, by default `ROOT.parent`. Drafts print the commit of that
  checkout under the logical id.

The id stays `hull-core`, to avoid rewriting 64 locations for a label. It can
become `hull` in the post-rename follow-up. `tests/test_update_check.py`
asserts that no repository or location names a former wrapper. Task 6.5
checks that `inventory` reports zero gaps and zero differing copies.

### D16. Test map

`tools/test-areas.json` changes:

- **Removed areas:** propagation, release adoption, family alignment
  (table and specs), reference specs and the root product paths (`hull-core.sh`,
  `agent/launcher.sh` and the rest).
- **New areas:**
  - `entry/` selects the launcher tests and every product check;
  - the smoke helpers select their tests and the PowerShell lint;
  - `release-smoke.json` selects the smoke report;
  - `docs/validation/` stays in `ignore`.
- **Mode commands:** they become product-tree commands. The checklist adds
  agent product images and `<product>-<mode>` entries for the full tier,
  which replace the manual `product-hull-*-<mode>` steps.
- **`workspace_checks`:** `guidelines` runs `parity.py check block`.
- **Images:** `select-tests.py` reads the image names from
  `products/hull-core/agent/profile.json`.

### D17. Validation records and the record policy

The records move with `git mv`:

- `docs/validation.md` becomes `docs/validation/archive/hull-core.md`;
- `docs/validation/hull-<x>.md` becomes `docs/validation/archive/hull-<x>.md`.

They are never edited again. Pure renames add no new blobs, so the history
privacy scan is unaffected (spike 3).

`.github/scripts/privacy.py` is unchanged. Its stale `docs/validation.md`
entry is harmless, and its document line rules still scan the moved files.

`docs/validation/README.md` states the policy:

- **Release records.** A `docs/validation/vX.Y.md` record exists only for a
  release line. It holds the release evidence, the real-host runs and their
  pending list, and the update-check admission tables.
- **Changes.** A change keeps its verification in `verification.md` in its
  change directory, which is archived with it.
- **Maintenance updates.** A maintenance update states its verification in
  its commit message.
- **After CI.** Nothing is committed only to record a CI result.

`docs/validation/v1.3.md` opens the `1.3` line. Its "Pending host runs"
section is built from the memory's "Host runs of next product release" and
from the pending entries recorded since `v1.2.0`. Each entry cites its
archived section.

Links and their tokens:

- `VALIDATION_RECORD` renders `docs/validation/README.md` from the README and
  help, and `validation/README.md` from `docs/`;
- the product guides, `docs/network-contract.md` and `network/README.md`
  link the index or the archived files;
- `tests/engine_runtime_cases.py` skip messages and
  `tools/windows-validate.ps1` name the release record;
- the comments of `Containerfile.base`, the agent fragments and the
  `tests/systemd-sample.*.Containerfile` recipes name the record policy.

Recipe comments are build inputs, so every image's build-inputs hash changes.
Local images then need a maintenance rebuild. The `v1.3.0` candidate needed
new images and new smoke runs anyway.

### D18. Process documents

- **`docs/propagation.md`:**
  - keeps "Publication privacy", "Toolchain kits" and "Updating pinned
    upstream inputs", with all its subsections;
  - "Recording a check" names the release record;
  - "Applying a pin in the reference" becomes "Applying a pin";
  - its title and introduction describe what remains: publication privacy,
    kit propagation and update admission;
  - everything else goes: sections 1 to 5, spec exceptions, all "First
    adoption" chapters, "Keeping the tool in step", and "Family alignment"
    beyond the block (about 1,200 lines).

  The file keeps its name, because the family workspace block names
  "Updating pinned upstream inputs" in `hull-core/docs/propagation.md`.
- **`docs/release-cycles.md`** receives the release procedure, rewritten for
  one release:
  - the update check;
  - the candidate;
  - `--report-smoke` and the smoke helpers;
  - CI and the tag;
  - verification;
  - the record;
  - the host runs on WSL and the macOS Podman Machine, with the image pull
    script and the machine procedure;
  - the mirror validators.

  It describes the changelog rule with product prefixes, and the record
  policy by reference to `docs/validation/README.md`.
- **`AGENTS.md`**, outside the block, describes the monorepo layout:
  - `entry/`, `products/`, the shared directories and `tests/products/`;
  - the commands to assemble, test and release;
  - the change workflow under the new record policy;
  - no wrapper or propagation text.

  The "Change workflow and validation environments" section stays, with its
  heading.
- **`docs/network-contract.md`** loses the "Six-wrapper parity checklist",
  the parity table and the sibling-wrapper sentences. Its egress contract
  stays, and the N12 row of its acceptance map names the contract without
  parity. "Reference shell examples" run from an assembled tree.
- **`docs/launcher-contract.md` and `docs/launcher-test-map.md`** name product
  trees and `tests/products/<name>/` instead of wrappers and adoption. The
  spec-impact table row that names `reference-propagation` is updated.
- **`network/README.md`** names product trees and the new record links.

### D19. Family workspace block during and after the cutover

The block keeps its bytes, so `parity.py check block` stays green against
the eleven untouched kits. Its text still names six wrappers and
`hull-core`. That stays true until the operator renames the repository. The
post-rename follow-up then does the following, in order:

1. Edit the block in the monorepo.
2. Run `parity.py sync` to write it into the kits and the workspace root.
3. Commit it in each kit.
4. Release a `kit-ref-N` whose `test_reference_copy.py` and kit tools name
   the new sibling directory.

All of this is outside this change.

### D20. Shared memory

- **`status.md`** becomes a current-state summary of 50 to 80 lines:
  - layout, release model and state of the cutover;
  - next steps and pointers.

  The history moves out: it is in Git and the archived records.
- **`open-items.md`:**
  - loses adoption items;
  - keeps the host runs of `v1.3.0`, now pointing to
    `docs/validation/v1.3.md`;
  - adds the operator cutover steps.
- **`working-practices.md`:**
  - replaces "Releases and adoptions" with release, smoke and record
    practice;
  - keeps the kit and subagent rules.
- **`README.md`:** the index's dates are updated.

### D21. Verification in the working session

This change applies the new policy to itself:

- Task 10.1 runs what `select-tests.py` prints for the change's files.
- Independent checks run in parallel subagents on a cheaper, faster model,
  each from a prepared script with its own scratch directory and log under
  `.scratch/complete-hull-monorepo-cutover/`.
- The results go into the change's `verification.md`. No prose goes under
  `docs/validation/`, except the pending entries of `v1.3.md`.

Image builds and runner modes that need an engine the session lacks are
recorded as unavailable, and follow at the `v1.3.0` host runs.

### D22. Spec delta strategy

- The four propagation capabilities are retired with REMOVED-only deltas, and
  `retire_capabilities: true` (spike 1).
- Still-valid test rules move to the new `shared-test-harness`, with monorepo
  wording.
- A requirement whose scenarios stay true is MODIFIED with every scenario
  name kept.
- Otherwise it is REMOVED, with a migration that names its ADDED successor
  (spike 2).
- Behavior specs that say "wrapper" for an assembled product stay unchanged.
  A behavior requirement that relies on sibling checkouts, reference tags,
  adoption checklists or a parity table gets a successor in the same way:
  `network-egress` takes product identifiers from `products/` and drops the
  parity status, and `shared-launcher` assembles the Windows shim and the
  macOS launcher into every product.

## Risks / Trade-offs

- **[A test silently tests a different product after the root copy goes]**
  `sandbox_profile` assembles the reference in each process.
  `tests/test_products.py` asserts that `REAL_PROFILE.name` is `hull-core` in
  the monorepo, and the product's name in a product tree. Spike 4 showed the
  generic modules unchanged.
- **[The PowerShell serializer and the Python writer drift]** Both are tested
  against the same golden records. The record writer is the only path that
  writes the file.
- **[A rename breaks attestation verification]**
  `verify-published-release.py` resolves the canonical slug through GitHub,
  and `release.yml` uses the workflow context. The follow-up updates
  `origin` anyway, so that source links and drafts use the new name.
- **[A stale block text misleads agents until the post-rename sync]**
  `AGENTS.md` (outside the block) and the memory state the monorepo layout.
  The block's directives, such as scratch, privacy and push rules, stay
  valid.
- **[The CI time grows with seven test trees]** The reference tree runs only
  the three generic modules. If CI time becomes a problem, a later change can
  skip `hull-core` in the product step, because the root run covers it.
- **[The wrapper changelog merge loses an entry]** Task 8.6 lists every
  wrapper entry with its decision, in `verification.md`.
- **[Local images go stale]** Recipe comments change the build-inputs hash.
  Operators rebuild under maintenance, as for any recipe change, and the
  release notes say so.

## Migration Plan

1. The change lands on the branch as focused commits, in the order of D1.
   Then come `openspec-verify-change`, the spec sync and archive, and a local
   `--no-ff` merge.
2. The operator does the following, outside this change:
   - pushes `main` and waits for `verify`;
   - renames the GitHub repository `hull-core` to `hull`;
   - updates `origin` in every clone, and moves branch protection if needed;
   - archives the six wrapper repositories;
   - runs the post-rename block sync and the `kit-ref-N` adoption (D19).
3. The first family release, `v1.3.0`, follows `docs/release-cycles.md`:
   - the update check;
   - the candidate;
   - smoke runs of all seven products on `x86_64` and `aarch64`;
   - the tag;
   - verification;
   - the record;
   - the host runs.

Rollback before the push: drop the branch. After the push and before the
rename: revert the merge, which restores the root copy and the propagation
tools. The wrappers, untouched, still hold their `v1.2.0` releases.

## Open Questions

- The exact wording of the `**BREAKING**` changelog entry and of the landing
  page's introduction. Task 8.6 and task 2.5 write them, and the spec fixes
  only what they must contain.
