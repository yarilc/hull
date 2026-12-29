# Design

## Context

See proposal.md, "Why". This is Phase 2 of three. Phase 1 is on `main`
(`7b43d32`), archived as
`openspec/changes/archive/2026-12-29-consolidate-hull-monorepo-foundation/`.
Its design D15 handed Phase 2 these tasks:

- fill `products/<name>/`;
- decide the base package set;
- move the fixed arrays and hooks;
- replace the hand-written guides;
- derive the reference setup sections;
- decide where per-product validation records live.

The six wrappers were inspected read-only. Each one's `main` is at its
`Merge adopt-hull-ref-25` commit, and its working tree is clean:

| Wrapper | Commit | Agent | Own capabilities |
| --- | --- | --- | --- |
| `hull-amber` | `543db97` | Claude Code | `claude-wrapper` |
| `hull-cobalt` | `fe3ee22` | Antigravity | `agent-authentication`, `container-session` |
| `hull-jade` | `3b7381e` | Codex | `container-session` |
| `hull-opal` | `5c754b1` | Rovo Dev | `rovo-dev-wrapper` |
| `hull-quartz` | `cc2a201` | Pi | `container-session` |
| `hull-slate` | `e21aae6` | OpenCode | `container-session` |

`v1.2.0` lies 60 to 82 commits behind each of these, so the import does not use
that tag.

Observed state that shapes the design:

- **Recipes.** All six use the base digest of `Containerfile.base`. Their
  package steps differ from the base step only by:
  - npm installs inside the step (`hull-amber`, `hull-jade`);
  - `hull-cobalt`'s one-line list with `gzip libc6 libgcc-s1 libstdc++6
    openssl` and a `printf` to `/etc/nanorc`;
  - `hull-quartz`'s `# syntax` directive, `SHELL`, four OCI `LABEL`s,
    `fd-find` and the `fd` link.

  `EDITOR`/`VISUAL` `ENV` lines appear in three of them. The core sets both at
  session start (`launcher/core.sh`, `--env "EDITOR=nano" --env
  "VISUAL=nano"`). The base step already appends `unset historylog`.
- **Launcher parts.** Every part ends with the same `agent_build_args`
  boilerplate (`agent_build_inputs=(network/revisions.py)`), which Phase 1
  made redundant: the core hashes `network/revisions.py` last. `hull-quartz`
  also passes `PI_VERSION`. The other hooks are:
  - approval bypass in all six;
  - command arguments in `hull-jade`, `hull-opal` and `hull-slate`;
  - validate and environment in `hull-quartz` and `hull-slate`;
  - mounts in `hull-slate`.

  `hull-opal` and `hull-slate` also hold private top-level variables.
- **Documents.** The wrappers' rendered guides (Linux, macOS, Windows,
  toolchains, mirrors, security, help) equal what `hull-core` renders for
  their profiles. Their `docs/setup.md` is hand-written, and their
  `docs/network-contract.md` is a per-wrapper document that mixes old copies
  of the shared sections with agent sections:
  - Claude migration examples;
  - provider profiles and approved hosts;
  - Antigravity's measured optional traffic;
  - intentional differences and port status.

  Product guides link `validation.md` for agent evidence.
- **Validation records.** Each wrapper's `docs/validation.md` (1,703 to 4,894
  lines) holds its agent evidence. `hull-core`'s holds only its own.
- **Specs.** The wrappers' own capabilities total 65 requirements, every one
  at most 500 characters. Their `openspec/reference-exceptions.json` files are
  identical:
  - three `omitted` reference-only requirements: `container-launcher`
    "Offline is the default runtime mode", `network-egress`
    "Destination-binding acceptance evidence" and `runtime-image` "The
    runtime image starts Bash";
  - four `persistent-state` variants that differ from the reference only by
    the profile's `config_home` and `config_dir_env` and the env prefix.
- **Tests.** Every wrapper carries its own copies of the end-to-end modules
  (`test_wrapper`, `test_setup_wrapper`, `test_image_pins`, `test_runtime`,
  `test_network_runtime`, `test_setup_runtime`, `network_tls_fixture.py`,
  `run-runtime.sh`, `image-smoke.sh`). They share most cases with the
  reference's and add 9 to 24 agent cases per module. `hull-opal` adds
  `test_rovo_policy.py` (8 cases) and `test_spike_rovo_dev.py` (9 cases).

### Spikes

All spikes ran in the planning session: Linux aarch64 container, Python
3.11.2. They ran on a disposable clone of `hull-core` at `7b43d32`, under the
workspace `.scratch/plan-import-hull-wrappers/`, which is removed after the
plan.

1. **Do the six definitions assemble with Phase 1's tools unchanged?**
   A script copied each wrapper's profile, policy, help and notes. It added the
   fixed arrays as `native.environment`, made `agent/hooks.sh` from the part
   without its data and boilerplate, and added a placeholder fragment. It then
   ran `python3 -I tools/assemble.py list|check|build all`.
   - **Result:** `list` printed seven products. `check` passed after one fix:
     `hull-slate`'s rendered README did not link `docs/providers.md`.
   - **Launcher parts:** each generated `agent/launcher.sh` gave the same
     `AGENT_*` values as the wrapper's part. The only differences were the
     order of `AGENT_CREDENTIALS` and `AGENT_POLICY_HOSTS` (profile order, in
     `hull-amber` and `hull-jade`) and the missing `agent_build_args`
     function, except in `hull-quartz`, where nothing differed.
   - **Rendered guides:** they equaled the wrappers' copies. The only
     difference was the README footer that names the adopted reference tag.
   - **README lengths:** `hull-amber` 135, `hull-cobalt` 144, `hull-jade`
     141, `hull-opal` 146, `hull-quartz` 163 and `hull-slate` 125 lines.
2. **Do 14 archives package and self-check?**
   `package_release.py --product all --source-repository example/example`
   with `--verify-archives`.
   - **Result:** packaging failed on two `hull-cobalt` guide links: an anchor
     that the rendered setup guide lacks, and a `network-contract.md` anchor
     that only the wrapper's own contract has.
   - With the opal spike guide at root `docs/rovo-dev-spike.md` and committed,
     the existing `docs/*-spike.md` rule turned the README link into a source
     link.
   - After those two links were fixed, all 14 archives and `SHA256SUMS`
     verified.
3. **Do the imported records pass the repository scans?**
   The six records went under `docs/validation/`, the spike files at the
   root, and the raw agent specs under `openspec/specs/agent-*`.
   - `legacy-names.py` reported 1,773 pre-rename names, all in the records.
   - With `docs/validation/` skipped, as `docs/validation.md` already is, it
     reported none.
   - The privacy line rules found nothing in the records, the spike files or
     `test_rovo_policy.py`.
4. **What does removing the fixed reference text change?**
   `hull-core` was rendered with `is_reference=False`.
   - **Result:** 51 differing lines in `docs/setup.md`. The derived text is
     accurate for a profile without methods.
   - It drops the family-level explanations for agent wrappers. It also
     renders the smoke check as "the declared application executable", not as
     Bash.

## Goals / Non-Goals

**Goals:**

- `hull-core` alone assembles, tests, lints and packages all seven products.
- Each agent product keeps every behavior, pin and documented fact of its
  wrapper.
- No rule of the wrapper specs or their declared departures is lost.
- One generic copy of each end-to-end test, with per-product cases only where
  a product really differs.

**Non-Goals:**

- Changing any sibling wrapper or kit checkout.
- Changing what a wrapper release ships during Phase 2. The wrappers still
  release from their own repositories.
- Changing `release.yml`, the `release-smoke.json` format or `CHANGELOG.md`.
- Removing the root product copy, `sync-root`, `propagate.py`, `parity.py`,
  `adoption-run.sh`, `spec_alignment.py` or the propagation specs.
- Changing any `product`-class requirement. Changing one would make every
  wrapper's declared exceptions stale at its next adoption.
- Changing the hull-core image.

## Decisions

### D1. Import source and method

Each definition is copied from its wrapper's `main` at the adoption commit in
the context table, or at a later `main` commit if the wrapper moves before the
implementation. The implementation records the full commit id per product in
`docs/validation.md`.

Files are added as ordinary commits. Git subtree and history imports are not
used. This keeps `privacy.py` `BOUNDARIES` and the history check unchanged.

| Wrapper file | Product file |
| --- | --- |
| `agent/profile.json` | `agent/profile.json`, with `native.environment` added |
| `agent/policies/default.json`, `agent/help.txt` | unchanged copies |
| `agent/readme-notes.md` | edited copy (D4) |
| `agent/launcher.sh` | `agent/hooks.sh` (D3) |
| hand-written `docs/setup.md` | `agent/setup-notes.md` (D5) |
| `Containerfile` | `Containerfile.agent` (D2) |
| agent guides (`claude.md`, `antigravity.md`, `codex.md`, `rovo-dev.md`, `providers.md`, `opencode.md`) | `docs/` guides (D4) |
| `container-entrypoint.sh`, `.version` | install files at the same paths |

Files not imported:

- the shared copies;
- `help/`, `README.md`, the rendered guides, `.containerignore`;
- `VERSION`, `CHANGELOG.md`, `release-smoke.json`;
- the per-wrapper `docs/network-contract.md`, whose agent content goes to D4;
- `tests/test_reference_copy.py`, which has no meaning when every tree is
  assembled from the same files;
- `hull-quartz`'s repository files: `CONTRIBUTING.md`, `SECURITY.md`,
  `.hadolint.yaml`, `.markdownlint.yaml`, `test.sh`, `test-wrapper.sh`,
  `tests/Containerfile.runner`, `tests/.containerignore`.

These files stay in the sibling until Phase 3. `CONTRIBUTING.md`'s "Updating
pinned image inputs" steps go into `products/hull-quartz/docs/providers.md`,
because they compare Pi's provider metadata with that guide.

*Alternatives:*

- Importing from `v1.2.0` would lose two reference adoptions.
- Importing with history would bring old objects under the privacy history
  check.

### D2. Image fragments and the base package set

`Containerfile.base` stays unchanged, so the hull-core image, its labels and
its recorded evidence stay valid. Each fragment holds the wrapper's
product-specific steps, with every `ARG` default, URL, checksum, install
command and check kept as it is. Each also holds `WORKDIR /workspace`, the
relay `COPY` and the entrypoint.

- **`hull-amber`, `hull-jade`:** the npm install moves out of the package
  step into its own `RUN`, after the base. That `RUN` mounts the optional
  `build-ca` secret and exports `NODE_EXTRA_CA_CERTS` only when the secret is
  nonempty, then removes `/root/.npm` and recreates `/hull-home`. `hull-amber`
  keeps `CLAUDE_CONFIG_DIR` and `DISABLE_AUTOUPDATER`, and `hull-jade` keeps
  `CODEX_HOME`.
- **`hull-cobalt`:** there is no apt step. `gzip` and `libc6` are essential.
  `libgcc-s1` and `libstdc++6` are dependencies of the base's Node.js, and
  `openssl` is a dependency of `ca-certificates`. The fragment's download
  step first runs `dpkg-query -W` on the five packages, so a future base that
  drops one fails the build. If the first build shows one missing, the
  fragment installs it in its own HTTPS apt step, as for `hull-quartz`, and
  the record says so.
  - The `printf` to `/etc/nanorc` is dropped (the base does it).
  - The entrypoint `COPY` and `chmod` stay, and so does
    `AGY_CLI_DISABLE_AUTO_UPDATE`.
- **`hull-opal`:** `ARG TARGETARCH` and the ACLI `ARG`s move below the base,
  as `ARG` must follow `FROM`. `HULL_OPAL_CONFIG_DIR` stays.
- **`hull-quartz`:**
  - `fd-find` gets its own fragment step. That step runs `apt-get update` and
    `install --no-install-recommends fd-find` against a temporary bundle: the
    system roots plus the nonempty `build-ca` secret. It then runs
    `ln -s /usr/bin/fdfind /usr/local/bin/fd`, `apt-get clean`, removes the
    lists, and removes the bundle in the same step.
  - The `# syntax` directive goes. `SHELL` with `pipefail` stays.
  - `test -n "${PI_VERSION}"` moves into the npm step.
  - The four OCI `LABEL`s go. No other product sets them, the launcher keeps
    its own labels, and the source label names the old repository.
    Task 1.2 confirms that no test reads them.
- **`hull-slate`:** the OpenCode download step moves unchanged, and
  `OPENCODE_DISABLE_AUTOUPDATE` stays.
- **`EDITOR`/`VISUAL`:** dropped from the agent fragments, because the core
  sets them at every session start. `runtime-image` only requires `nano` to be
  available. The reference fragment keeps its two lines, which `AGENTS.md`
  documents, so the hull-core image does not change in this change.

The seven composed recipes share the base text byte for byte, so one engine
builds the base layer once (Phase 1 D2).

*Alternative:* adding `fd-find` to the base would rebuild and requalify every
image, the reference included, for one product's tool.

### D3. Launcher data and hooks

Each wrapper's `AGENT_SESSION_ENV`, `AGENT_RESTRICTED_ENV`,
`AGENT_PROVIDER_ENV`, `AGENT_UNSET_ENV` and `AGENT_RESERVED_ENV` become the
profile's `native.environment` lists. Every value passes Phase 1's rules
(spike 1). The rest of the `AGENT_*` data already comes from the profile and
policy.

`agent/hooks.sh` starts with the ShellCheck directive. It holds the hook
functions with their comments, their private helpers (`pi_provider_names`,
`opencode_provider_names`, `opencode_opt_in`) and the private variables
(`rovodev_yolo_run`, `opencode_system_config`). Five products drop
`agent_build_args`. `hull-quartz` keeps it, without `agent_build_inputs`,
because `.version` is already hashed as an install file.

The generated parts keep the arrays in profile order. Ported tests compare
these arrays as sets, or in that order.

### D4. Product guides, README notes and the family network contract

- Every product ships the family `docs/network-contract.md`. Each wrapper's
  own agent network content moves into the product's main guide under a
  `## Network profile` heading:
  - `hull-amber`: `claude.md`;
  - `hull-cobalt`: `antigravity.md`;
  - `hull-jade`: `codex.md`;
  - `hull-opal`: `rovo-dev.md`;
  - `hull-quartz` and `hull-slate`: `providers.md`.

  That content is the provider profiles, approved hosts, measured optional
  traffic, intentional differences, migration examples and port status. Links
  to agent anchors of the old contract point to that section. A second guide
  file per product would need another README link, and `hull-quartz` has no
  lines left (below).
- `hull-cobalt`'s link to `setup.md#macos-and-windows-with-podman-machine`
  points to the rendered guide's heading. Every product guide link must
  resolve in the archive (spike 2).
- `hull-quartz`'s README notes are compacted to at most 160 rendered lines.
  The two paragraphs that repeat the provider counts become one. The base-URL
  sentence is corrected: `OPENAI_BASE_URL` and `AZURE_OPENAI_BASE_URL` are
  forwarded in `audited` and `unrestricted` modes, as `pi_provider_names` and
  `agent-hull-quartz` state, not in `unrestricted` only.
- `hull-slate`'s README notes link `docs/providers.md`.
- `hull-opal`'s spike link stays. It renders as a source link (D7).
- Every README stays at or below 160 lines. The preview test reads
  `products/` instead of sibling checkouts, so its known `hull-quartz` failure
  ends.

### D5. Setup guides: profile-derived for every product

`SETUP_REFERENCE_TEXT` and the reference branch of `_setup_tokens` go. Every
product's setup sections are derived from its profile, as Phase 1 D15
planned. The reference keeps only its own generated-notice line.

Where spike 4 lost a reference fact, the derived token states it from the
profile. For example, the smoke check names the profile's command, `bash` for
the reference. Derived sentences keep the guide's line width. The review of
the root `docs/setup.md` diff goes into the change record.

The agent facts that the template cannot derive come from each wrapper's
hand-written guide and go into the product's `setup-notes.md` slots
(`intro`, `preparation`, `readiness`). Examples are sign-in commands such as
`hull-opal auth login`, `agy`'s remote sign-in, `HULL_QUARTZ_PROVIDER` and
the unified `opencode` profile.

Task 4.1 compares each wrapper guide with its rendered guide line by line, and
the record lists where each product-specific fact went. Spike 3 counted 1 to
35 such lines per product.

*Alternative:* keeping the fixed text until Phase 3 would leave two
derivation paths. It would also keep agent identifiers (`hull-amber.ps1`,
`ANTHROPIC_API_KEY`) in the reference guide.

### D6. Validation records per product

Each wrapper's `docs/validation.md` is imported unchanged as
`docs/validation/<name>.md`. It is a maintainer record: it is not shipped, is
skipped by `legacy-names.py` like `docs/validation.md`, and is selected by no
test.

`hull-core`'s `docs/validation.md` stays the reference record and the record of
this change. Product evidence from later `hull-core` changes is added to the
product's own file. Phase 3 slims `docs/validation/`.

Wiring:

- **`package_release.py`:** one generic rule, `docs/validation/[^/]+\.md`,
  joins `repository_only`, so links become source links and no archive holds
  them. `privacy.py` stays unchanged.
- **`render_docs.py`:** a validation-record token replaces every mention of
  the record in the generated README link and the templates:
  `macos.md.tmpl`, `security.md.tmpl`, `setup.md.tmpl` and
  `help/main.txt.tmpl`. It renders `docs/validation/<name>.md` (and
  `validation/<name>.md` from `docs/`) for an assembled agent product, and
  `docs/validation.md` otherwise. Renders for wrapper checkouts and for the
  reference stay byte-identical.
- **Product guides:** links to `validation.md` become
  `validation/<name>.md`.

*Alternative:* appending 19,401 lines to the reference record would make one
record of every product.

### D7. Rovo Dev spike outside the product

The spike becomes maintainer files of `hull-core`, at the paths its own guide
and test already use:

- `tools/spike-rovo-dev.sh`;
- `tools/spike_rovo_dev.py`;
- `docs/rovo-dev-spike.md`;
- `tests/test_spike_rovo_dev.py`, a top-level module that the ordinary run
  discovers.

`products/hull-opal/` holds no spike file. The README link resolves through
`package_release.py`'s existing `docs/*-spike.md` rule (spike 2), so the
assembler and the packager get no spike case. The root `docs/` files that are
not rendered guides are never shipped: archives take only the listed user
guides. `AGENTS.md` names the spike as `hull-opal` maintainer tooling.

### D8. Agent capabilities

The six capabilities are named `agent-hull-<name>`. They are distinct from
every wrapper capability name, so no wrapper sees a collision. Each holds its
wrapper's requirements, with only these adaptations:

- "agent part" becomes "product definition".
- The four "build inputs from the agent part" requirements become
  "<Agent> build inputs". The core hashes `network/revisions.py`, and the
  definition declares no `agent_build_args`.
- The two "Nano keeps no history" requirements state the shared base step.
- "Pi finds fd" states the fragment step.
- `tests/test_image_pins.py` becomes "the product's image pin tests".
- Links to the per-wrapper network contract become links to the product
  guide.
- The spike requirement adds that the spike stays outside the product.

Each capability gains "<Agent> state paths". It states the four
`persistent-state` variants as one rule: the env prefix, `config_dir_env` and
`config_home` replace the reference's names. `persistent-state` itself is not
modified. `product-assembly` "Agent capability for each agent product" scopes
the three `omitted` reference-only requirements to the reference.

All six are classed `family`. `parse_classes` in the shared
`tests/spec_alignment.py` accepts only `product` and `family`, and `family`
already means "stays in hull-core". The next adoption's manifest lists them
as family capabilities that no wrapper carries, so no wrapper needs a
departure.

`test_parity.py` gains the check from `wrapper-spec-alignment` that matches
products to capabilities. `legacy-names.py` needs no new citation (spike 3).

### D9. Product test trees

- **The runner.** `tools/product-tests.py [--product NAME|all] [--mode MODE]
  [-k PATTERN]` runs each selected agent product through the same steps:
  - list the products with the assembler;
  - assemble the product into `$HULL_TEST_TMPDIR/product-tests/<name>/`, or
    a private temporary directory;
  - copy `tests/` without `tests/products/`, then overlay
    `tests/products/<name>/`;
  - run the host modules with `tools/parallel_tests.py -s <tree>/tests`, or
    `bash <tree>/tests/run-runtime.sh <mode>` for a runner mode, against the
    product's image.

  `sandbox_profile.REAL_ROOT` is the tests directory's parent, so every
  module reads the assembled tree as its checkout, with no change to the
  shared helper.
- **Case modules.** A product's own cases are named after the generic module
  they extend, such as `test_wrapper_agent.py`, `test_setup_wrapper_agent.py`
  and `test_image_pins_agent.py`, and `test_runtime_agent.py`,
  `test_network_runtime_agent.py` and `test_setup_runtime_agent.py`.
  `run-runtime.sh`'s mode patterns become `test_runtime*.py`,
  `test_network_runtime*.py` and `test_setup_runtime*.py`, and its
  `--wrapper` pattern already matches `test_wrapper_agent.py`.
  `test_rovo_policy.py` becomes `tests/products/hull-opal/test_policy_agent.py`.
  Each case is ported from the wrapper with its assertions. Only its imports
  of the wrapper's local helpers change, to the shared harness.
- **Generic modules.** `test_wrapper.py`, `test_setup_wrapper.py`,
  `test_image_pins.py`, `test_runtime.py`, `test_network_runtime.py`,
  `test_setup_runtime.py`, `network_tls_fixture.py`, `run-runtime.sh` and
  `image-smoke.sh` stay one copy. They read every product fact from the
  profile:
  - the default mode (`provider` with methods, `offline` without);
  - the bypass variable;
  - the command and entrypoint;
  - the image names;
  - the env prefix.

  A reference-only case is selected by a profile fact, never by a name.
  - The fake-Podman helpers that the wrappers' modules duplicate move into
    one harness module, `tests/wrapper_harness.py`.
  - `network_tls_fixture.py` holds one table of synthetic API shapes
    (messages, responses, chat completions, generate content). Each product
    case picks one by its key.
  - `image-smoke.sh` runs the generic checks, then sources the product's
    `tests/products/<name>/image-smoke-agent.sh` when it exists, for checks
    such as `acli rovodev auth login --help`.
  - `run-runtime.sh` reads the image name and env prefix from the profile.
- **Checkout classes.** `ProductRecipeTests` moves from `test_image_pins.py`
  to `tests/test_products.py`, because a product tree has no
  `Containerfile.base` or `products/`. `test_image_pins.py` keeps only checks
  of the checkout's composed recipe, context and images.
- **What runs where.** The default `parallel_tests.py` run in `hull-core`
  never discovers `tests/products/`, because the directory has no
  `__init__.py`. The reference product is tested by the ordinary run, never by
  `product-tests.py`.

*Alternatives:*

- Six copies of each module would keep the duplication this phase removes.
- Making the modules loop over products in one process would mean
  rewriting the module-level constants of the shared `sandbox_profile.py`.

### D10. Static all-product checks

`tests/test_products.py` runs in the ordinary run. It reads `products/` and
in-memory assembled trees, with one `subTest` per product:

- **Definitions.** The seven definitions validate. Each generated launcher
  part passes `bash -n`, and its `AGENT_*` data matches the profile and
  policy.
- **Recipes.** Each composed recipe passes the pin, transport, `WORKDIR` and
  login-path rules (`ProductRecipeTests`).
- **Pins.**
  - The CLI pin of each fragment, or of `.version`, equals the policy's
    `tested.cli`.
  - Every download is HTTPS-only, through a temporary bundle with the
    optional `build-ca` secret, and checks a recorded SHA-256 or SHA-512 for
    each architecture.
  - npm installs export `NODE_EXTRA_CA_CERTS` only from a nonempty secret.
- **Build contexts.** Each `.containerignore` admits every `COPY` input.
- **Documents.**
  - Each README has at most 160 lines, and every local link resolves in the
    assembled tree.
  - Help documents the bypass variable, when one is declared, and the hosts
    of each policy profile.
- **Family table.** `setup/family-paths.json` names exactly the seven
  products. Their config, shared, cache (without `:exec`), scratch and
  mount entries match the profiles.
- **Isolation.** The seven trees stay isolated as the modified
  `product-assembly` requirement states.

The shared `test_alignment.py` changes in two agent-neutral ways. The family
table check and `sibling_identifiers` also read `products/*/agent/profile.json`,
so a standalone checkout scans shared files for every other product's
identifiers. The shared files stay free of identifiers.

### D11. CI and lint

`.github/` is shared and scanned for identifiers, so `ci.yml` names no
product. Its steps read `tools/assemble.py list`, and each new step runs only
when `tools/product-tests.py` exists:

- `assemble.py build all --output "$RUNNER_TEMP/products"`, then ShellCheck at
  warning level on `"$RUNNER_TEMP"/products/*/agent/launcher.sh`. The tracked
  `products/*/agent/hooks.sh` and `products/*/*.sh` files are already covered
  by the existing `git ls-files '*.sh'` step;
- `python3 -I tools/product-tests.py --product all` with its own
  `HULL_TEST_TMPDIR`;
- the existing `--product all` packaging step also checks that the output
  holds twice as many archives as `assemble.py list` prints.

`tools/shellcheck.sh <checkout>` also assembles all products into a private
temporary directory when the checkout has `tools/assemble.py`. It checks their
generated parts in the same pinned run.

The PowerShell checks need no product step: every product's `<name>.ps1` is
`hull-core.ps1` under another name, and the tracked `.ps1` files are already
analyzed.

### D12. Pin inventory

Each agent CLI input gains `hull-core` locations that mirror the wrapper's:

- `products/<name>/Containerfile.agent`: the `ARG *_VERSION=` line and the
  URL lines that the wrapper's entry reads;
- `products/hull-quartz/.version`;
- `agent/policies/default.json`: the `tested.cli` line and the opal
  `sources` URL.

The `hull-core` version location becomes the owner, and every wrapper
location becomes a copy. A Phase 2 pin update changes `hull-core` first,
where all seven products are tested, then the wrapper copy that still
releases, as for shared files. Phase 3 deletes the wrapper locations without
moving the owner.

The `version-file` scan glob becomes `*.version`, which matches `.version`
and `products/*/.version`. `test_update_check.py`'s inventory expectations
change accordingly. `docs/propagation.md`, "Updating pinned upstream inputs",
states the order.

### D13. Test map

`tools/test-areas.json` gains these entries:

- One area per agent product, `agent-<name>`, with paths
  `products/<name>/` and `tests/products/<name>/`. Each selects the
  `test_products`, `test_assemble`, `test_render_docs` and `test_update_check`
  units, the `assemble` and `render` checks, and a check named
  `product-<name>`:
  `python3 -I tools/product-tests.py --product <name>`.
  The reference's `products/hull-core/` keeps the existing
  `product-assembly` area, whose `products/` pattern narrows to
  `products/hull-core/`.
- An area for `tools/product-tests.py`, `tests/wrapper_harness.py`,
  `tests/test_products.py` and the generic end-to-end modules. It selects
  every `product-<name>` check as well as their present units and modes.
- An area for the spike files, selecting `test_spike_rovo_dev`.
- `docs/validation/` goes to `ignore`, like `docs/validation.md`.

Runner modes for agent products cannot run without their images. They are
`manual` steps that name `tools/product-tests.py --product <name> --mode
<mode>`.

### D14. Shared files changed in this change

Three shared files change, each without naming a product:

- `tests/test_alignment.py` (D10);
- `.github/scripts/package_release.py` (D6);
- `.github/workflows/ci.yml` (D11).

The wrappers keep their pinned copies until they adopt the next reference
tag, which is wrapper work outside this change. In a wrapper checkout the new
CI steps are skipped and the `products/` reads find nothing, so the adopted
copies pass unchanged there.

`tests/run-runtime.sh` and the other end-to-end modules are per-wrapper files,
so the wrappers never receive the generic versions. `run-runtime.sh` is listed
in `full`, so changing it selects every check.

### D15. Validation in the working session

The change follows `change-validation`. The working session runs what
`tools/select-tests.py` prints and every check it supports:

- unit runs;
- `product-tests.py --product all` host suites;
- assembly, render, legacy and ShellCheck;
- packaging with `--verify-archives`;
- `openspec validate`.

Building the six agent images needs maintenance consent and network access to
the npm registry, `storage.googleapis.com`, `acli.atlassian.com` and
`github.com`. The session builds them if it can. A build or runner mode that
the session cannot run, or that fails because of the session's environment,
is recorded as unavailable with its exact reason. It moves to "Follow-up after
closure" and does not block the change. No task waits for an unrestricted
session or an operator.

### D16. Phase 3 handoff

Phase 3 does the following:

- switches `release.yml` to family releases from `hull-core`;
- adopts payload-hash smoke records;
- unifies `CHANGELOG.md`;
- slims `docs/validation/` and the memory status;
- removes the root product copy and `sync-root`;
- deletes the wrapper locations from `update-inputs.json`;
- retires `propagate.py`, `spec_alignment.py`, `adoption-run.sh` and the
  propagation specs;
- retires the wrapper repositories.

Until then, agent changes land in `products/<name>/` first and are copied to
the wrapper that still releases. `docs/propagation.md` and the shared memory
record that rule.

## Risks / Trade-offs

- [Drift between a product definition and its still-releasing wrapper] →
  Pins are inventory copies, so a pin that differs is reported. For other
  agent files, `docs/propagation.md` states that changes land in `hull-core`
  first. The record lists the import commits, so a diff against the wrapper
  is always possible.
- [The generic modules lose a wrapper case that only a local helper
  exercised] → Each product's ported cases keep their wrapper names. Task 5.4
  compares the case names that a product runs with the wrapper's own case
  names, and lists every case not ported with its reason.
- [The fragment split changes behavior: npm out of the package step, `fd`
  through a new apt step] → The pin tests check each step's CA handling. The
  image builds and smoke checks run in the session where possible, otherwise
  as follow-up. The sibling images, which still ship, are untouched.
- [Removing the reference fixed text drops family explanations] → Each agent
  product now has its own rendered guide with those facts. The reference diff
  is reviewed and recorded.
- [CI time grows with six test trees] → Each tree runs only the host suites,
  in parallel workers. Runner modes stay manual.
- [The guarded `ci.yml` and `test_alignment.py` changes reach the wrappers at
  their next adoption] → The new steps run only when
  `tools/product-tests.py` exists, and the `products/` reads find nothing in a
  wrapper checkout.

## Migration Plan

The change lands on `main` as focused commits, in the order of `tasks.md`.
Nothing changes for an installed product. Rollback reverts the merge:
`products/` loses the six definitions, and the wrappers, untouched, keep
releasing.
