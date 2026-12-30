# Design

## Context

See `proposal.md` for the reason. The operator finished cutover steps 1 to
3 on `4171d540`: push and `verify`, the GitHub rename to `yarilc/hull`, and
`origin` set to `git@github.com:yarilc/hull.git`. The local checkout is now
`hull/`.

The tools already find their own checkout by location, whatever its name:
`update-check.py`, `parity.py`, `assemble.py`, `product-tests.py` and
`propagate_kit.py`. None of them holds the literal repository name. The
repository name appears only in these places:

- data: the inventory ids in `tools/update-inputs.json`;
- the kit template: `toolchain-kit/test_reference_copy.py.in`
  (`SIBLING = ROOT.parent / "hull-core"`);
- comments, guides, records and specs;
- test fixtures that name the checkout directory.

The eleven kits pin `kit-ref-8`. Their `tests/test_reference_copy.py` looks
for `../hull-core`, which is now absent. Their sibling tag check therefore
already skips in this workspace. That stays so until Unit B adopts
`kit-ref-9`.

## Goals / Non-Goals

**Goals:**

- One meaning per name: `hull` is the repository and its checkout, and
  `hull-core` is the reference product.
- Leave every product-facing name and path unchanged. The rename changes no
  product archive, command, prefix or installation.
- Prepare `kit-ref-9`: after this change merges, the tagged tree holds a
  template that looks for the sibling `hull`.

**Non-Goals:**

- Any edit outside `hull/`: kits, retired wrappers, `bbrelay`, the
  workspace root.
- Any edit in `products/`, `launcher/`, `network/`, `setup/`, `entry/`,
  `Containerfile.base` or `.github/scripts/privacy.py`, and any edit of
  history (see D9).
- Creating, moving or pushing a real tag. `kit-ref-9` is an operator step
  after the merge.

## Decisions

### D1. Classification rule

A `hull-core` occurrence names the repository when it means one of these:

- the GitHub repository or its slug;
- the workspace checkout directory, such as `hull-core/openspec/` or a
  sibling lookup;
- the place where specs, history, memory, the changelog, the inventory or
  maintainer tools live;
- the source of the shared kit files.

Those occurrences become `hull`, or "the monorepo" where the sentence reads
better. Every other occurrence names the product and stays. That covers
`products/hull-core/`, `hull-core.sh`, `HULL_CORE_*`, `io.hull-core.*`,
`localhost/hull-core*`, `~/.config/hull-core`, `--product hull-core`,
archive names and `docs/validation/archive/hull-core.md`.

Entries that describe events before the rename keep the name of their time,
for example "dropped in `hull-core` on 2026-12-24". Alternative considered:
rename every occurrence that is not a product path. Rejected, because it
would rewrite history and blur the product name.

### D2. Inventory id `hull`, no alias

In `tools/update-inputs.json`:

- `repositories.products` becomes `["hull"]`;
- every monorepo location changes from `"repo": "hull-core"` to
  `"repo": "hull"`. A mechanical replacement of exactly that JSON member
  changes 63 locations; the count is checked in task 1.1.

`update-check.py` needs no code change. `checkout_directory()` maps the one
products repository to its own checkout, and `select_inventory()` refuses
unknown `--repo` names with exit 2. As a result, `--repo hull-core` is
refused. Following `product-naming` "No compatibility with the old names",
no alias is added.

The inventory digest changes, so the next update check records a new
inventory SHA-256. Alternative considered: keep `hull-core` as the id. The
D19 follow-up of the cutover change left it optional ("if wanted").
Rejected, because the id would then name the product, not a repository.

`tests/test_update_check.py`:

- `CORE = 'hull'`;
- the renamed-checkout test moves the fixture checkout `hull` to
  `hull-core` (an older clone) and expects the same inventory;
- the guard tests expect `['hull']` and `('hull', path)`;
- a new subtest runs `inventory --repo hull-core` and expects exit 2,
  naming `hull-core`, before any checkout is read;
- the fixture path `docs/validation/archive/hull-core.md` stays, because
  it is a record file name.

### D3. Kit reference template and headers

`toolchain-kit/test_reference_copy.py.in`:

- `SIBLING = ROOT.parent / "hull"`;
- the docstring names the `hull` monorepo and its
  `tools/propagate_kit.py`;
- both skip messages say "sibling hull checkout".

The header comments of `toolchain-kit/.github/workflows/ci.yml`,
`release.yml` and `scripts/package_kit.py` say "copied byte-for-byte from
the hull monorepo's toolchain-kit/". They stay comment-only edits, so
`actionlint-kit` and `test_kit_packaging` keep passing.

`toolchain-kit/.github/scripts/privacy.py` is not edited. `cmp` with
`.github/scripts/privacy.py` must still pass.

`propagate_kit.py` renders the template from the tag's tree. So the kits
see the new lookup only through a `kit-ref-N` made after this merge.

End-to-end check (task 2.2). The check runs in disposable clones under
`.scratch/align-hull-repo-rename/e2e/`:

1. Clone `hull` at the branch head and create the annotated tag
   `kit-ref-99` there. The tag matches `kit-ref-[1-9][0-9]*` and cannot
   collide with the real series.
2. Clone `go-toolchain`.
3. Run `propagate_kit.py --apply`.
4. Run the kit's `tests/test_reference_copy.py`. With the sibling `hull`
   present, `test_sibling_reference_tag` runs and passes. With that sibling
   renamed away, it skips naming `hull`.

The real checkouts get no tag and no edit. Alternative considered:
checking only the rendered text. Rejected, because the skip path hides a
wrong sibling name, which is exactly the failure that kit tests show now.

### D4. Family workspace block text

Replace the block body in `AGENTS.md` with the following text. Kits and
the workspace root receive it verbatim in Unit B.

```markdown
The Hull repositories are developed as sibling checkouts in one workspace:
`hull`, the monorepo whose reference product is `hull-core`, and the eleven
toolchain kits. Checkouts of the six retired wrapper repositories may remain
beside them and receive no family work. The workspace root is not a Git
repository: nothing kept there is versioned or safe from cleanup.

- Family-wide OpenSpec changes and specs live in `hull/openspec/`, even
  when a change touches every kit. The root `openspec/` only points there.
- Artifacts with historical or shared value that cannot be a spec or change of
  `hull` go to `hull/openspec/workspace-history/`, through a `hull` commit.
- Shared agent memory lives in `hull/openspec/workspace-history/memory/`.
  Read its `README.md` when a session starts. Record there, through a
  `hull` commit, what later sessions need and no repository records.
  Agents keep no harness-private memory. Keep every instruction and note
  for agents in `AGENTS.md` or in the shared memory.
```

The remaining bullets keep their text, except that both references to
`hull-core/docs/propagation.md` become `hull/docs/propagation.md`. These
bullets are the pinned inputs, scratch, subagents, language, privacy hooks
and local commits.

The first sentence of "Project Structure & Module Organization" becomes
"This repository, `hull`, is the Hull monorepo." The other `hull-core`
occurrences in `AGENTS.md` name the product and stay.

Transitional state: after this edit, `parity.py check block` prints one
`block: <kit>/AGENTS.md differs ...` line for each of the eleven kits, one
line for the root `AGENTS.md`, then `block: 12 copies differ` and
`claude: aligned`. It exits 1. That result is expected (`family-alignment`,
"Copies before the block sync"), and `verification.md` records it. `sync`
is not run in this unit.

### D5. Test fixtures

- `tests/test_parity.py`: the fixture checkout is `hull`.
  `test_checkout_named_hull_gives_same_result` becomes a test of another
  name: it copies the checkout to `hull-core` and expects `block: aligned`.
- `tests/test_products.py`: `test_family_table_ignores_former_wrapper_checkouts`
  copies the checkout to `workspace / 'hull'`. The assertion
  `lines[0] == 'hull-core'` reads the reference product's name and stays.
- `tests/test_verify_published_release.py`: the origin URLs become
  `git@github.com:someone/hull.git` and `https://github.com/other/hull.git`.

### D6. Docs, comments and records

- `docs/propagation.md`:
  - "`tools/update-inputs.json` in `hull-core` ... for the 18 repositories"
    becomes "in the monorepo ... for the monorepo and the eleven kits";
  - the kit reference section states that `tests/test_reference_copy.py`
    compares with the tag in the sibling `hull` checkout, and that kits
    pinned before `kit-ref-9` look for `hull-core`;
  - "Family alignment" notes that after a block edit `check block` reports
    every copy until `sync` runs;
  - "the auxiliary images of `hull-core`" names the reference product's
    images and stays;
  - the build commands at lines 412-413 use the product and stay.
- `docs/release-cycles.md`:
  - `--repo <owner>/hull vX.Y.Z`;
  - `reference="$HOME/hull-releases/hull"`;
  - the Windows `mirror-validate.ps1 -Checkout D:\path\to\hull-core`
    examples are product trees and stay.
- `docs/validation/v1.3.md`: line 31 becomes "assembled from `hull`". This
  corrects one pending item and adds no prose record, as
  `docs/validation/README.md` requires. Archive links stay.
- `CHANGELOG.md`:
  - the header names the `hull` monorepo;
  - in `[Unreleased]`, "Six agent products in `hull-core`" becomes "in the
    monorepo";
  - one `### Changed` entry, with no product prefix, states that the
    family release is published from the GitHub repository `hull`, and
    that product names, archives, commands and paths keep their names;
  - "available in `hull-core` and every agent wrapper" names the product
    and stays;
  - released sections are untouched.
- `tools/test-areas.json` line 88: "from the `hull` checkout". The
  `map sha256` changes, and `test_areas` covers it.
- `tools/shellcheck.sh` and `tools/powershell.sh`: "this tool lives in the
  `hull` monorepo and is never copied". The retired "any wrapper checkout"
  wording is dropped.
- `tools/render_docs.py`: the docstring says "from the monorepo's
  templates".
- Audited, unchanged: `README.md`, `docs/network-contract.md`,
  `docs/launcher-contract.md`, `docs/validation/README.md` and
  `tools/select-tests.py`, all product references; `tools/assemble.py`
  `REFERENCE_PRODUCT`; and the historical measurement table in
  `docs/launcher-test-map.md`.

### D7. Shared memory and workspace history

All touched files get `Updated: 2026-12-30`, and the index lines in
`memory/README.md` change with them.

- `status.md` stays between 50 and 80 lines:
  - `hull` is the monorepo, with the product list unchanged;
  - cutover steps 1 to 3 are done on `4171d540`;
  - the next steps before `v1.3.0` are this change, then the operator push
    of `hull` `main` with annotated `kit-ref-9`, then Unit B (propagation,
    block sync, kit sibling lookups, workspace root files);
  - the parity exit 1 is expected until Unit B.
- `open-items.md`:
  - the operator cutover sequence marks steps 1 to 3 done;
  - step 4 becomes the Unit A, `kit-ref-9`, Unit B order, and the inventory
    id is done;
  - step 5 uses `--repo <owner>/hull`;
  - one candidate item records the `<owner>/hull-core` URLs left in
    `products/hull-core/agent/policies/default.json` `sources` and in the
    `project-egress-acl` examples (D9).
- `working-practices.md`: the family changelog is in `hull`.
- `session-environment.md`:
  - the `HULL_REFERENCE_DIR` trap names an absolute path to `hull` and the
    relative `../hull`;
  - "the full `hull-core` unit suite" and the known-failure heading name
    the monorepo unit suite;
  - historical entries keep `hull-core` (D1).
- `memory/README.md`: commits go to `hull`, and the memory is published
  with `hull`.
- `openspec/workspace-history/README.md`: `hull` replaces the repository
  uses. The mention of the retired `tools/propagate.py` becomes "the
  OpenSpec CLI does not list it". The historical sentence about changes
  moving "to `hull-core`" keeps the name of its time.

### D8. Delta specs and archiver edits

The ten delta specs follow D1. They keep every existing scenario name in
MODIFIED requirements, because OpenSpec 2.4.1 refuses scenario loss at
validation and archive time. New scenarios are added beside the old ones.

Two requirements are renamed:

- `family-workspace` "Agents share one memory in hull-core" becomes "...
  in the monorepo";
- `shared-runtime-base` "Hull repositories share ..." becomes "Hull
  products share ...".

Every ADDED or MODIFIED requirement text is 500 characters or fewer; the
longest is 496.

A delta cannot change these three items, so the archiver edits them in
`openspec/specs/` after the sync:

1. `product-assembly` `## Purpose`: "Define every Hull product in the
   monorepo `hull` as data under `products/<name>/`, and assemble any
   product deterministically into a complete, runnable tree from that
   definition and the shared root components, so that one repository can
   build, check and package each product without product-specific code."
2. `shared-runtime-base` `## Purpose`: "Defines the family-wide contract for
   the shared digest-pinned `docker.io/library/node:24-bookworm-slim`
   runtime base image in `Containerfile.base` of the monorepo `hull`, from
   which every Hull product image starts, ensuring lockstep updates,
   multi-architecture manifest coverage, and maintenance-gated rebuilds."
3. `family-alignment` scenario title "AGENTS.md edited in hull-core" becomes
   "AGENTS.md edited in the monorepo". Its body already says "the
   monorepo's `AGENTS.md`".

Then the archiver runs these checks:

- `openspec validate --specs` must report 49 of 49 passed;
- `openspec validate --specs --strict` must report the same 12 earlier
  failures, all long requirements outside this change;
- `python3 -I tools/legacy-names.py .` must pass.

### D9. References kept on purpose

- `products/hull-core/agent/policies/default.json` holds
  `"sources": ["https://github.com/yarilc/hull-core"]`. `products/` is
  outside this unit, and GitHub redirects the old URL. The item is recorded
  in `open-items.md` as a candidate.
- The `project-egress-acl` spec uses `yarilc/hull-core` URLs as public ACL
  matching examples, such as the `hull-core-evil` prefix case. The meaning
  does not depend on the repository name. The spec is not among this
  unit's deltas, and the same candidate item covers it.
- `windows-launcher` "Different letter case" (`C:\Work\hull-core`) is a
  product tree path. The `persistent-state`, `container-launcher`,
  `shared-test-harness`, `mirror-validation`, `toolchain-library`,
  `github-releases` and `agent-hull-*` occurrences are all product names,
  prefixes or record files.
- Test fixtures and comments that cite history keep their text:
  `tests/test_legacy_names.py`, and the `hull-ref-37` citation in
  `tests/products/hull-jade/test_image_pins_agent.py`.

### D10. Checks the session can and cannot run

A planning preview of `select-tests.py` ran on the planned file set. The
`tests/test_products.py` fixture edit selects the reference product's
runner modes and the `localhost/hull-core*` images, through the import
closure. The edit changes no runtime path. Where the session engine lacks
those images, `verification.md` records the modes as unavailable with that
reason, following `AGENTS.md` "During the change". They move to the
follow-up, and the `v1.3.0` host runs cover them.

Spikes run while planning:

- **Archive dry run.**
  - Question: does the delta set sync cleanly under OpenSpec 2.4.1?
  - Environment: this session, on a copy of `hull/openspec/` under
    `.scratch/align-hull-repo-rename/plan-archive-check/`.
  - Command: `openspec archive align-hull-repo-rename --yes`, then
    `openspec validate --specs` and `--specs --strict`.
  - Result: `+ 1, ~ 19, - 0, → 2` applied; 49 of 49 passed; `--strict`
    showed the same 12 earlier failures as `main`. Only the three items in
    D8 still named the repository `hull-core`. The copy was removed.
- **Selector preview.**
  - Question: which checks does the planned file set select?
  - Environment: a disposable clone with placeholder edits to the 24
    planned files.
  - Command: `python3 -I tools/select-tests.py`.
  - Result:
    - units: `test_alignment`, `test_areas`, `test_image_pins`,
      `test_kit_packaging`, `test_launcher`, `test_macos_launcher`,
      `test_network_runtime`, `test_network_tls_fixture`, `test_parity`,
      `test_powershell_tool`, `test_product_tests`, `test_products`,
      `test_release_packaging`, `test_render_docs`, `test_runtime`,
      `test_setup`, `test_setup_runtime`, `test_setup_wrapper`,
      `test_update_check`, `test_verify_published_release` and
      `test_wrapper`;
    - lint: ShellCheck, PowerShell, and Python 3.9 compile;
    - checks: the seven `product-tests.py --product` runs and
      `actionlint-kit`;
    - runner modes: the ten `hull-core` modes, all selected by
      `tests/test_products.py`.

    The real selection is rerun in task 6.1. The clone was removed.

## Risks / Trade-offs

- [`parity.py check block` exits 1 from this merge until Unit B] → Expected
  and specified ("Copies before the block sync"). `verification.md`,
  `status.md` and `open-items.md` say so. Unit B closes it.
- [Kits pinned to `kit-ref-8` skip their sibling tag check while
  `../hull-core` is absent] → This is already the case since the checkout
  rename. The `kit-ref-99` end-to-end check proves the new lookup, and
  Unit B adopts `kit-ref-9`.
- [Scripts or notes that pass `--repo hull-core` now exit 2] → Intended, with
  no alias. The spec scenario and the changelog entry name the new id.
- [A mechanical replacement could hit product references] → Tasks name
  each file and the expected counts. Task 6.2 greps the diff for any
  change under `products/`, `setup/` or an archive path, and for an edited
  `hull-core` product token.
- [A post-sync edit by the archiver could be missed] → D8 lists the three
  items exactly, and the "Workflow follow-up" repeats them with the checks
  that confirm them.

## Migration Plan

1. The implementing session applies `tasks.md` on the unit branch in
   `hull`. It commits nothing in other repositories and creates no real
   tag. The runner commits the unit's work.
2. The archiver, not the runner, then does the following:
   - runs the OpenSpec sync (`openspec archive align-hull-repo-rename`);
   - applies the post-sync edits in D8 (two `## Purpose` rewrites and one
     scenario title);
   - runs the D8 checks;
   - merges the unit branch into `main` with `--no-ff`.
3. The operator pushes `hull` `main`, confirms `verify`, and creates and
   pushes the annotated tag `kit-ref-9` on that `main`.
4. Unit B, a separate unit:
   - propagates `kit-ref-9` into the eleven kits with
     `tools/propagate_kit.py`;
   - runs `python3 -I tools/parity.py sync`;
   - commits the block in each kit;
   - updates the kits' own sibling lookups;
   - updates the workspace root's `AGENTS.md` and `openspec/README.md`.

   `parity.py check block` then returns to exit 0.
5. The `v1.3.0` release follows `docs/release-cycles.md`, with
   `--repo <owner>/hull`.

Rollback: before the push, drop the unit branch or revert the merge. After
the push and before `kit-ref-9`, revert the merge. The kits still pin
`kit-ref-8` and are unaffected. After `kit-ref-9`, fix forward with
`kit-ref-10`, because tags are never moved.
