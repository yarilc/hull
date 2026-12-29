# Design

## Context

See proposal.md, "Why". This is Phase 1 of three. Phase 2 moves the six
wrappers in as product definitions. Phase 3 renames the repository, retires the
root product copy and the propagation tools, and publishes one family release
with a payload-hash smoke. Phase 1 changes only `hull-core`. The sibling
wrappers were inspected read-only to fix the formats that Phase 2 has to fill.

Observed state that shapes the design:

- **Image recipe.** Every product starts from the same pinned
  `node:24-bookworm-slim` base. Only the reference splits its recipe into one
  shared Debian `RUN` step and a short tail. The wrappers differ from it
  before that step and inside it:
  - `ARG` lines come before the base step in four wrappers.
  - npm installs run inside the step in two.
  - One wrapper has a different package list and formatting and writes
    `nanorc` differently.
  - One wrapper has a parser directive, `SHELL` and `LABEL` lines and an extra
    `fd-find` package.
  - The `ENV` sets differ, and three wrappers lack `EDITOR`/`VISUAL`.

  Product-specific steps (CLI downloads, npm, entrypoint `COPY`) otherwise come
  after the shared part.
- **Build context filter.** Each `.containerignore` admits the same shared
  inputs. A product with `install.files` also admits those files, and one
  wrapper anchors its paths.
- **Launcher part.** Every wrapper's `agent/launcher.sh` holds about a dozen
  scalar and array assignments that its profile already determines, plus
  bounded hooks (`agent_build_args`, `agent_approval_bypass`,
  `agent_command_args`, `agent_validate`, `agent_environment`,
  `agent_mounts`). All six declare `network/revisions.py` in
  `agent_build_inputs`, because the core does not hash the module that the
  image copies beside the relay. The fixed environment arrays
  (`AGENT_SESSION_ENV`, `AGENT_RESTRICTED_ENV`, `AGENT_PROVIDER_ENV`,
  `AGENT_UNSET_ENV`, `AGENT_RESERVED_ENV`) have no profile field.
- **Setup guide.** `docs/setup.md` is hand-written in every repository. Once
  product names are normalized, the wrappers' guides differ from the
  reference's by about 700 to 1000 diff lines, and most of that is drift
  rather than product fact. The product facts are:
  - the default network mode and authentication methods;
  - the approval-bypass variable (`<P>_YOLO`) and, for two wrappers,
    `<P>_PROVIDER`;
  - a link to a harness guide (`docs/<harness>.md`, one per wrapper, linked
    from its README).
- **Documentation rendering.** `tools/render_docs.py` renders
  `docs/templates/*.md.tmpl` and help for the reference and, through
  `tools/propagate.py`, for each wrapper. A new top-level template would
  therefore reach every wrapper's next adoption.
- **Packaging.** `.github/scripts/package_release.py` packages one checkout
  root. Its payload is:
  - the `setup/common.py --manifest` paths;
  - the Windows entries;
  - `LICENSE`, `README.md`, `CHANGELOG.md` and `VERSION`;
  - `USER_DOCS` and the guides that `README.md` links.

  Its self-check accepts exactly one archive pair.
- **Test selection.** `tools/test-areas.json` lists `network/agent_profile.py`
  in `full`, so any change to the profile schema selects every check and
  runner mode.
- **Spec classes.** `container-launcher` and `shared-launcher` are product
  capabilities, which wrappers align with at adoption. `github-releases` is a
  family capability.

## Goals / Non-Goals

**Goals:**

- Make one product definition format that can express every wrapper's
  differences without product-specific code, and prove it with
  `products/hull-core/` and synthetic fixtures.
- Keep every current output of the root byte-identical where possible, and
  account for every byte that changes: the image recipe, the image label and
  `docs/setup.md`'s source.
- Keep shared code working unchanged in standalone wrapper checkouts until
  Phase 3. That means Python 3.9, the same Bash, an unchanged default CLI, and
  no hash change for the wrappers.

**Non-Goals:**

- Choosing the Phase 2 base package set, or whether quartz's extra packages
  join the base.
- Choosing where per-product validation records live after Phase 2.
- Per-product changelogs and the family version scheme, which belong to
  Phase 3.
- Changing `release.yml`, `release-smoke.json` or the published tag scheme.

## Decisions

### D1. A product definition is data under `products/<name>/`

The layout is in the spec, "Product definitions under products/". The
directory name must equal the profile's `name`, so the assembler never needs a
separate product manifest (alternative: a `product.json`, rejected because it
would duplicate the profile). The assembler checks the layout before it reads
anything else:

- it refuses unknown files, symbolic links, carriage returns in text and
  missing required files;
- each `install.files` path must exist at `products/<name>/<path>`;
- no `install.files` path may equal or lie under a path that the tree takes
  from another source:
  - the shared directories `launcher/`, `network/` and `setup/`;
  - `agent/`, `docs/` and `help/`, which hold the definition's copies and the
    rendered guides and help;
  - the family files `VERSION`, `LICENSE` and `CHANGELOG.md`;
  - the entries `<name>.sh` and `<name>.ps1`;
  - the generated `Containerfile`, `.containerignore` and `README.md`.

  The shared profile loader keeps its narrower rule (no install file under
  `network/`, `setup/` or `agent/`), because only the assembler knows the
  tree's other sources. Without this rule an install file could replace the
  shared core (`launcher/core.sh`), an entry (`<name>.ps1`) or the Windows
  shim (`launcher/windows/core.ps1`), or be silently replaced by rendered
  help (`help/main.txt`). No current wrapper's install file (an entrypoint
  script, a version file) is affected;
- product guides must not reuse the names of rendered guides
  (`linux`, `macos`, `windows`, `toolchains`, `mirrors`, `security`,
  `setup`), of family documents (`network-contract`) or of root-only
  maintainer documents (`launcher-contract`, `launcher-test-map`,
  `propagation`, `validation`, `release-cycles`);
- the rendered `README.md` must link every product guide, so that the
  existing payload rule ships it.

`products/hull-core/` holds:

- copies of the root `agent/profile.json`, `agent/policies/default.json`,
  `agent/help.txt` and `agent/readme-notes.md`;
- the new `agent/setup-notes.md`;
- `Containerfile.agent`;
- no hooks and no guides.

### D2. The image recipe is the base text followed by the product fragment

The root gains `Containerfile.base`, which holds:

- a product-neutral header comment: the shared base of every product image,
  with pinned inputs that change only through the maintenance procedure;
- the pinned `FROM`;
- `ENV DEBIAN_FRONTEND=noninteractive \` and `    HOME=/hull-home`;
- the current reference base `RUN` step with its comment block, byte for
  byte.

`products/hull-core/Containerfile.agent` holds:

- the reference's product comments: the image description from the current
  header and the comment on Bash history;
- `ENV HULL_CORE_CONFIG_DIR=… \ HISTFILE=… \ EDITOR=nano \ VISUAL=nano`;
- `WORKDIR /workspace`;
- the `COPY` of the three network modules;
- `ENTRYPOINT ["bash"]`.

The composed recipe has three parts:

- two generated comment lines naming `Containerfile.base` and
  `products/<name>/Containerfile.agent` and telling editors to run
  `tools/assemble.py sync-root`;
- the base;
- one blank line, then the fragment.

The image changes for hull-core in two ways. The session variables move after
the base step, which uses none of them, and the base step's files are
unchanged. The image ID changes once, and so does the label (D6).

The build cache can share layers only when every instruction up to the base
step is identical. For that reason the base is the only place for `FROM` and
the shared `ENV`, and every product `ARG`, `ENV`, `SHELL` and `LABEL` goes
after the base step (spec, "Composed runtime image recipe"). Two alternatives
were rejected:

- An `ARG`-parameterized single recipe fails because an `ARG` before the step
  enters the cache key.
- A multi-stage build with a shared stage name gains nothing over identical
  text, and it changes how the engine resolves the build.

The fragment refuses `FROM` and parser directives (`# syntax=`, `# escape=`,
`# check=`): a directive is valid only on the first lines, and the composed
recipe starts with the base. In Phase 2:

- quartz drops `# syntax=docker/dockerfile:1`, which nothing in its recipe
  needs;
- extra apt packages become a product step that runs `apt-get update` again
  over HTTPS with the system CAs and the `build-ca` secret;
- or they join the base, which every product's image then carries.

That choice is Phase 2's, and nothing in this format prevents either.

The launcher passes `--label build-inputs-hash=…` and other `--label`
options on the command line. Nobody has verified whether the engine applies
CLI labels only to the final image config, which leaves base layers shareable,
or whether they enter the cache key of every step. This is a risk to check in
the apply session, not a spike: build two composed products on one engine and
compare `podman image inspect --format '{{.RootFS.Layers}}'` up to the base
step. If the check is unavailable in the session, record it as unavailable and
move it to the follow-up. The format stays correct either way, and only the
cache saving depends on the answer.

`tests/test_image_pins.py` keeps checking the composed root `Containerfile`:
one `FROM`, `HOME=/hull-home`, HTTPS transport, the mkdir guard. It gains
checks that `Containerfile.base` holds the only `FROM` and that each fragment
in `products/` and in the fixtures obeys the fragment rules. In
`tools/update-inputs.json`, `hull-core Containerfile.base` becomes the
`owner: true` location of the node-base pin. The generated root `Containerfile`
becomes `owner: false`, with the same pattern, so the scan for unread
pin-shaped text still covers both files.

### D3. `.containerignore` is generated

The generated filter reproduces the current root file line for line: the
comment, `**`, the admitted shared inputs including the `!network` and
`network/**` pair, and the build-secret comment and line. After those it adds
one `!<path>` line per `install.files` entry, in profile order. Anchored forms
such as one wrapper's `/network/relay.py` are equivalent and are normalized
away in Phase 2.

### D4. `agent/launcher.sh` is generated from profile, policy and hooks

The output has three parts:

1. **Header:**
   - `# shellcheck shell=bash disable=SC2034,SC2154`;
   - a generated notice naming the three inputs and `sync-root`.
2. **Data:** one line per name of `SCALARS`, then one per name of `ARRAYS`,
   in the order `tests/test_alignment.py` declares. Values come from the same
   profile mapping that `expected_agent_part` uses. `AGENT_CREDENTIALS` is
   sorted from the default policy's profiles. `AGENT_POLICY_HOSTS` is sorted
   from the auth hosts. The five environment arrays come from
   `native.environment` (D5).
3. **Hooks:** the hook file's text without its first line.

Quoting:

- a value matching `[A-Za-z0-9_./:=@%+,-]+` stays bare, and an empty scalar is
  `NAME=`;
- any other value takes single quotes, with `'\''` for a quote;
- an empty array is `NAME=()`, a single entry stays on one line, and several
  entries take one indented line each.

The hook file must start with the same directive line, so that
`tools/shellcheck.sh` checks the tracked source and the generated part alike.
It may hold comments, the documented `agent_*` hook functions, helper
functions and lower-case assignments. The generator checks this contract with
Bash itself: in one `env -i bash --noprofile --norc` process it records
`declare -F` and `declare -p` of every variable whose name is not all
lower-case, sources the file, records both again, and compares (the same
technique as the alignment dump). Bash is the only reliable parser here.

The comparison covers names, attributes and values, so it refuses:

- a new upper-case variable;
- a reassigned, exported, unset or otherwise modified baseline variable,
  such as `PATH`, `IFS`, `LC_ALL`, `OPTIND` or any `AGENT_*` name;
- output on standard output or standard error.

Comparing names alone is not enough: an assignment to a variable that Bash
already sets would pass, and would land at top level in the generated part,
which the core sources. A fixed list of Bash dynamic variables that change
without any assignment (`_`, `BASHPID`, `BASH_ARGC`, `BASH_ARGV`,
`BASH_COMMAND`, `BASH_LINENO`, `BASH_SOURCE`, `BASH_SUBSHELL`,
`EPOCHREALTIME`, `EPOCHSECONDS`, `FUNCNAME`, `LINENO`, `PIPESTATUS`, `RANDOM`,
`SECONDS`, `SRANDOM`) is left out of the comparison.
Comments in the current parts that explain values move to the hook file or to
the product's documents.

Two alternatives were rejected:

- A template with placeholders hides the order and quoting rules.
- Keeping `agent/launcher.sh` hand-written leaves the duplication that Phase 2
  is meant to remove.

### D5. Profile field `native.environment`

The rules are in the spec, "Fixed agent settings declared in the profile".
They live in `network/agent_profile.py`:

- the field is optional, and absence means empty lists;
- names follow the existing environment-name pattern;
- a name in the core's own set (`core_set_names` in `launcher/core.sh`, plus
  the configuration variable) is refused, and so are proxy names;
- values are restricted, so the generated assignment is always safely bare or
  single-quoted.

`AGENT_*` arrays hold exactly what wrappers set today, for example
`GODEBUG=tlsechgrease=0` and `XDG_CONFIG_HOME=/hull-home/.config`.
`tests/test_alignment.py` compares the five arrays only when the profile
declares the field, so wrappers keep passing until they adopt it in Phase 2.
The hull-core profile declares
`native.environment.session = ["HISTFILE=/hull-home/.config/hull-core/bash_history"]`.

The loader and the alignment test stay Python 3.9-compatible: no `match`, no
`|` in annotations, no `str.removeprefix` in shared code.

### D6. The core hashes `network/revisions.py` after the agent's inputs

`core_build_inputs_hash` lists these inputs, deduplicated on first occurrence:

- `Containerfile`, `.containerignore`, `network/relay.py`, `network/mux.py`;
- `AGENT_INSTALL_FILES`;
- `agent_build_inputs`;
- `network/revisions.py`, which is new.

For each of the six wrappers, which declare the module as their only or last
`agent_build_inputs` entry, the hashed line sequence is unchanged, so their
labels do not move. A removed declaration in Phase 2 also keeps the label,
because only install files come before it. For hull-core the label changes
once.

Placing the module after `network/mux.py` was rejected because it would change
every wrapper's label and force rebuilds with no functional change.

The `build_inputs_hash` helper in `tests/test_launcher.py` appends the module.
A new case proves that declaring the module in `agent_build_inputs` gives the
same label as not declaring it. `docs/launcher-contract.md` (Build, M12) is
updated to match.

### D7. The setup guide is rendered from a template with three note slots

`docs/templates/setup.md.tmpl` is the current reference guide with every
product fact replaced by a placeholder. The headings and anchors stay, for
example `#managed-installation-and-launch`, which other documents link.

New tokens computed from the profile:

- `SETUP_SESSION_ARGS`;
- `SETUP_BASIC_DEFAULTS`;
- `SETUP_ADVANCED_DEFAULTS`;
- `SETUP_DEFAULT_MODE_LAUNCH`;
- `SETUP_READINESS_TABLE`;
- `SETUP_AUTH_ASSISTANCE`.

Their text says "not applicable" where the profile declares no methods and no
bypass variable.

During Phase 1 the root reference product is the one exception: it renders
its existing reference-specific setup sections as fixed text
(`SETUP_REFERENCE_TEXT` in `tools/render_docs.py`), so that `docs/setup.md`
stays byte-identical to the current guide except for the generated notice.
That text keeps the current guide's examples, including the variables and
commands of other products. Every non-reference product, fixtures included,
derives all its setup sections from `agent/profile.json`. A change to the
hull-core profile therefore does not reach its guide until Phase 2 replaces
the fixed text (D15).

`agent/setup-notes.md` holds the marker lines
`<!-- setup-notes: intro -->`, `preparation` and `readiness`. Each slot's text
fills `SETUP_NOTES_<SLOT>`.

hull-core's notes take the reference-only text from the current guide: the
archived-change link and the paragraph on the reference role. The rendered
guide must equal the current `docs/setup.md` except for the generated notice
on its first line, which names the template and `agent/setup-notes.md` as the
other rendered guides do, and the review reads that diff.

The render scope:

- `render_all` gains a keyword `setup_guide=False`, and templates named in
  `PRODUCT_ONLY_TEMPLATES = ('setup.md.tmpl',)` are skipped unless it is true;
- the CLI passes `is_reference`, and the assembler passes `True`;
- `tools/propagate.py` needs no change, and `render_docs --check --target
  <wrapper>` stays clean, so wrapper guides stay hand-written until Phase 2.

The renderer refuses a slot marker that is unknown or repeated, and text
before the first marker.

Every product renders the full shared guide. This settles the open question
about hull-opal, whose guide links harness details elsewhere. The
product-specific harness and provider detail stays in each product's own guide
(for example `docs/rovo-dev.md` or `docs/providers.md`), which
the intro slot links. A short guide that links the reference was rejected,
because each archive must stand alone.

A new test, `test_setup_guide_preview_against_sibling_wrappers` in
`tests/test_render_docs.py`, renders the guide for every sibling profile into
memory. It checks that no placeholder is left, that the headings equal the
reference's, and that the guide contains no other product's identifiers. It
is separate from the existing README preview test, whose hull-quartz length
failure (165 lines against 160) predates this change.

### D8. `tools/assemble.py`

The tool uses only the standard library and runs on Python 3.9 or later. Its
subcommands:

- `list`;
- `build <name|all> --output DIR`, which writes `DIR/<name>/` for each
  product;
- `check`;
- `sync-root`.

One function builds a product tree in memory as a mapping from relative path
to bytes and mode. `build`, `check`, `sync-root` and the packager all use it,
so they cannot disagree. Writing goes through a private temporary directory
beside the destination, then a rename, and modes are set explicitly.

The tree's sources:

- `launcher/`, `network/` and `setup/` from the root, without `__pycache__`
  and `bin`;
- `<name>.sh` and `<name>.ps1` as byte copies of the root entries, which the
  alignment test keeps product-neutral;
- `LICENSE`, `VERSION`, `CHANGELOG.md` and `docs/network-contract.md`;
- the rendered `README.md`, guides and `help/`;
- the definition's profile, policy, help text, guides and install files;
- the generated `Containerfile`, `.containerignore` and
  `agent/launcher.sh`.

Notes, hooks and the fragment are inputs only and are not copied into the
tree. Each tree path has exactly one source: the in-memory tree refuses a
second entry for a path it already holds, naming both sources. This backs up
the `install.files` rule of D1. The root product renders with `is_reference=True` and the others with
`False`. No reference tag is involved, because all products come from one
commit.

Refused destinations, before anything is written:

- a destination that equals or contains the repository root;
- one inside `launcher/`, `network/`, `setup/`, `docs/`, `products/`,
  `agent/` or `help/`;
- one that is non-empty.

### D9. The root product stays a checked copy during Phase 1

`products/hull-core/` is the source, and the root files are its outputs.
`check` compares every path of the in-memory `hull-core` tree with the root
file: bytes, and mode normalized to `0755` or `0644`. It also compares the
root `agent/readme-notes.md` and `agent/setup-notes.md` with the definition's
copies. Those notes are edited only in `products/hull-core/agent/`. The root
copies are outputs, and `sync-root` overwrites them like every other root
file, so an edit made to a root copy is lost. Any difference is listed together with
`python3 -I tools/assemble.py sync-root`. `sync-root` rewrites only differing
files and prints them.

The root product is the product that the root `agent/profile.json` names, so
the tool has no hard-coded name. `check` is a `checks` entry
(`"assemble": "python3 -I tools/assemble.py check"`). It is selected by the
new `product-assembly` area and by the areas of every root file it compares.

Every tool that reads the root keeps working unchanged: launcher, setup,
`render_docs.py`, `propagate.py`, packaging and the tests. Making the root the
source and `products/hull-core/` a copy was rejected, because Phase 2 adds
definitions with no root copy.

### D10. Packaging with `--product`

`package_release.py --product <name|all> --output-dir DIR` works as follows:

1. It loads `<root>/tools/assemble.py` with `importlib`. Where `products/` or
   the tool is missing, it exits with a clear message, which is what happens
   in wrapper checkouts.
2. It assembles each product into a private staging directory below
   `DIR/.staging-*`, which it removes on exit.
3. It runs the existing single-root pipeline with the tree as root and the
   checkout as the link source. A link target present in the tree stays
   local. A repository-only target resolves to the checkout's GitHub URL at
   the same path. A target found in neither fails.
4. It writes one combined, sorted `SHA256SUMS`.

`--product` is accepted only with `--root`, `--output-dir`, `--tag`,
`--source-repository`, `--source-revision` and `--functional-hash`, so it is
refused with `--verify-archives`, `--report-smoke` and the other
single-purpose actions (spec scenario). Without `--product` the code
path is the current one.

The proof that the change is safe: at one commit and `SOURCE_DATE_EPOCH`,
`--product hull-core` and the default mode write byte-identical archives and
`SHA256SUMS`. The test suite asserts this, and the CI dry run compares the two
in a checkout with `tools/assemble.py`.

### D11. Functional digest

The function lives in `package_release.py`, so that the self-check and
Phase 3's smoke have no other dependency.

Paths:

- the tree's `setup/common.py --manifest` output without `VERSION`;
- `<name>.ps1` and the `launcher/windows/*.ps1` files that the payload rule
  admits.

Text: `hull-functional-sha256 v1\n`, then one line per path, sorted by path:
`<4-digit octal mode> <sha256> <path>\n`.

The digest is the SHA-256 of that text.

The brief named the manifest alone. Adding the Windows entry files is a
deliberate widening: the Windows smoke runs `<name>.ps1` and the shim, and two
archives whose Windows entry differs are functionally different. Markdown,
`LICENSE` and `CHANGELOG.md` stay out by construction.

`--functional-hash` works in both modes and prints `<name> <hex>` per product.
The self-check prints `Functional digest: <name> <hex>` for each verified
pair after extraction. Tests assert that the checkout, tree and archive
digests are equal.

### D12. The self-check accepts several pairs

`read_release_assets` groups the `SHA256SUMS` entries by product name. It
requires both archives of each product and a single version across products,
and refuses a repeated product, all before extraction. Each pair then runs the
existing checks unchanged. Every verified pair, a single pair included, adds
one line `Functional digest: <name> <hex>` (D11). Otherwise the one-pair
output stays the same. Neither CI nor `release.yml` parses the self-check
output, so neither is affected.

### D13. Tests and fixtures

`tests/test_assemble.py` and `tests/test_product_packaging.py` are
reference-only tests, kept out of `SHARED_TESTS`. They use synthetic products
under `tests/fixtures/products/`:

- one agent with two `.test` methods, a bypass variable, an install file,
  hooks, `native.environment` and setup notes;
- one shell product with nothing optional.

Multi-product tests copy the tracked files of the checkout into a temporary
directory and add the fixture products under its `products/`. The real
`products/` holds only `hull-core` in Phase 1.

Neither product holds pin-shaped text (`ARG *VERSION=`, `@sha256:`), so the
update scan needs no new skip rule. Their identifiers are fixture identifiers,
which `test_fixture_identifiers_stay_in_the_fixtures` already confines to
`tests/fixtures/`.

The tests cover:

- layout refusals, including install files that collide with a shared
  directory, an entry, the Windows shim or rendered help (D1);
- determinism of two builds;
- unsafe destinations;
- composed text rules;
- launcher generation, through the alignment comparison, `bash -n`, the hook
  refusals (new upper-case names, and reassigned or exported baseline
  variables such as `PATH=/nonexistent`, `IFS=:`, `export LC_ALL=POSIX` and
  `OPTIND=5`) and ShellCheck when the pinned image is available;
- filter generation;
- slot refusals;
- the root check and `sync-root`;
- isolation: no foreign definition file, no foreign identifier, and unchanged
  trees when another definition's profile, notes, hooks, fragment or install
  file changes;
- product packaging in both directions;
- digests;
- the multi-pair self-check.

The shared tests gain cases that use only the fixture profiles:

- `test_launcher`: the hash order;
- `test_agent_profile`: `native.environment` rules;
- `test_alignment`: the conditional array comparison;
- `test_release_packaging`: the default `--functional-hash` and the
  multi-pair self-check on synthetic archives.

### D14. Inventories and CI

- `tools/spec-classes.json` adds `product-assembly` to `family`.
- `tools/test-areas.json`:
  - a new area `product-assembly`, with paths `tools/assemble.py`,
    `products/`, `Containerfile.base`, `tests/test_assemble.py`,
    `tests/test_product_packaging.py` and `tests/fixtures/products/`, units
    `test_assemble`, `test_product_packaging`, `test_image_pins`,
    `test_update_check`, `test_alignment` and `test_render_docs`, and checks
    `assemble` and `render`;
  - `Containerfile.base` also joins `runtime-image`, so that
    `test_every_location_here_selects_the_guard` holds;
  - `agent/setup-notes.md` joins `rendered-docs`;
  - `tests/test_areas.py` must pass.
- `tools/update-inputs.json`: the node-base owner moves, as in D2.
- `.github/workflows/ci.yml` (shared) gains steps guarded by
  `if [ -f tools/assemble.py ]`:
  - `assemble.py check`;
  - a `--product hull-core` dry run whose `SHA256SUMS` must equal the
    default run's;
  - a `--product all` dry run followed by `--verify-archives`.

  Wrapper CI skips these steps. `release.yml` does not change.

### D15. Phase handoff

The change records the following:

- **Phase 2:**
  - fill `products/<name>/` from each wrapper;
  - decide the base package set and drop parser directives;
  - move fixed environment arrays into profiles;
  - move per-wrapper hooks into `agent/hooks.sh`;
  - replace hand-written guides with setup notes and product guides;
  - derive the reference product's setup sections from its profile,
    replacing the fixed reference text of D7;
  - decide where per-product validation records live.
- **Phase 3:**
  - remove the root product copy and `sync-root`;
  - retire the propagation tools and specs;
  - drop family names from `setup/family-paths.json` and
    `docs/network-contract.md` where products must not see each other;
  - add the payload-hash smoke on the functional digest.

## Risks / Trade-offs

- [The engine's CLI `--label` may enter the cache key of every step] → the
  format is unaffected. Measure layer sharing in the apply session, or record
  it as unavailable. If sharing fails, Phase 2 moves labels into the fragment
  or accepts the cost.
- [The hull-core image and its qualification identity change once (new label,
  `ENV` order)] → state it in `CHANGELOG.md` Unreleased: the next launch
  reports the image stale, a maintenance rebuild fixes it, and qualification
  reruns after setup. No wrapper label moves (D6).
- [Duplicate root copies during Phase 1] → `assemble.py check` is a selected
  check and a CI step, and every failure names `sync-root`.
- [Family files name every product (`setup/family-paths.json`,
  `docs/network-contract.md`), which falls short of "zero trace of other
  CLIs"] → allowed explicitly as verbatim family files in Phase 1, and listed
  for Phase 3.
- [The profile schema change selects every check and runner mode] → run the
  runner modes that the session supports. Ask the operator for an unrestricted
  session or prepared images as the working practices describe, and record
  the rest as unavailable with its reason.
- [Setup template drift from the current guide] → the review compares the
  rendered guide with the current file. The template keeps headings, so links
  from other documents stay valid, and `render --check` guards it afterwards.
- [Generated files edited by hand] → each starts with a notice naming its
  sources and `sync-root`, and `check` fails on any difference.

## Migration Plan

1. Land the shared pieces that keep the root byte-identical:
   - profile field, loader and alignment rule;
   - core hash order and its tests and contract text;
   - renderer scope and slots;
   - packaging digest and multi-pair self-check.
2. Add `products/hull-core/` and `Containerfile.base`, write
   `tools/assemble.py`, and run `sync-root`. The root `Containerfile`,
   `.containerignore`, `agent/launcher.sh`, `agent/profile.json` and
   `docs/setup.md` become generated outputs, and their diffs are reviewed
   (only the `Containerfile` `ENV` split, the hull-core profile's new field
   and the generated notices change).
3. Add `--product`, fixtures, tests, inventories, CI steps and documentation:
   `AGENTS.md`, `docs/launcher-contract.md`, `docs/propagation.md` (pin owner)
   and `CHANGELOG.md`.
4. Validate as `tasks.md` lists, record in `docs/validation.md`, and commit.

Rollback: reverting the commits restores hand-written root files. Wrappers are
unaffected until they adopt a reference tag that contains the change, and
their labels do not move when they do.

## Open Questions

- Whether CLI `--label` options keep base layers shareable. This is measured
  in the apply session (D2). The answer changes only the cache saving, not the
  format, the specs or the tasks.
