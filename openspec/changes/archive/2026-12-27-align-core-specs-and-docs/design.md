# Design

## Context

See proposal.md, "Why". The state this design builds on, at `hull-core`
`main` `af15a24`:

- `python3 -I tools/parity.py check` reports `table`, `block`, `section`,
  `specs` and `claude` aligned. The six wrappers pin `hull-ref-23`, which
  they adopted from `hull-ref-22`. `python3 -I tools/render_docs.py --check`,
  `python3 -I tools/legacy-names.py` and
  `python3 -I tools/update-check.py inventory` exit 0.
- The existing `hull-ref-*` tags are `hull-ref-1` to `hull-ref-23`. The tags
  created before the family rename are `sandbox-ref-*`. `rename-to-hull`
  gave the numbered tags of spec scenarios the new prefix as illustrations
  (its design D1), and some guides mapped real history the same way. So
  `hull-ref-25`, `hull-ref-36`, `hull-ref-48` and others name tags that never
  existed, and `hull-ref-21 (2026-11-16)` names a date that is not the date
  of the real `hull-ref-21` (2026-12-22).
- `tools/legacy-names.py` reports `sandbox-ref-` in every current-state
  file, specs included, outside its `CITATIONS`. Real pre-rename tags
  therefore cannot be written back into these texts.
- `openspec validate --strict` rejects:
  - an ADDED requirement whose text is over 500 characters;
  - a MODIFIED requirement that grows past 500 characters;
  - a MODIFIED block that omits a scenario name of the main spec, so a
    MODIFIED block cannot rename a scenario.
- A delta cannot change a `## Purpose`. Earlier changes edited Purposes
  directly in the main spec (`rename-to-hull` task 5.3,
  `consolidate-family-release-specs` task 1.1).
- `tests/fixtures/agent/help/` and `tests/fixtures/shell-agent/help/` hold
  rendered copies of every help template. `test_fixture_help_files_match_the_renderer`
  compares them with the renderer. They are in `SHARED_TESTS`, and
  `tools/test-areas.json` lists both fixture directories under `"full"`.
- `tools/render_docs.py --help-only --target <fixture>` does not fit the
  fixture layout: the tool reads `<target>/agent/profile.json`, while a
  fixture keeps `profile.json` at its root.
- Only one relative link of the edited hand-written docs is broken today:
  `docs/propagation.md:1195`, `../README.md#macos-with-podman-machine`
  (checked with the slug rules of `tests/test_render_docs.py`).

## Goals / Non-Goals

**Goals:**

- Each corrected sentence states what the code, the rendered help or a
  record shows, and each delta stays within the 500-character limit.
- Scenarios and guides name only tags that exist, or no tag.
- `tools/parity.py check`, `tools/render_docs.py --check`,
  `tools/legacy-names.py` and `tools/update-check.py inventory` stay green.

**Non-Goals:**

- No change to the launcher, setup, proxy, renderer logic or selector map.
- No edit to the texts that `tools/parity.py` syncs (proposal.md, "Out of
  scope"), to the parity table, or to `docs/validation.md` history.
- No wrapper edit, no new `hull-ref-*` tag (D7), and no fix of the
  `--help-only` layout mismatch (noted under "Open Questions").

## Decisions

### D1. Split "Bounded multiplexed proxy data transport" by stream types

The requirement text is 755 characters, and its mirror sentence is wrong:
`network/proxy.py` (`Proxy.__init__`) accepts CONNECT in every mirror
session, with the project's tunnel grants as its allowlist, and
`network/relay.py` opens the CONNECT frontend on the same channel as the
mirror listener.

- The MODIFIED block keeps its header, its ten scenarios and four rules:
  resource bounds, failing closed, idle channels with finite deadlines, and
  stream-local isolation (454 characters).
- The ADDED requirement "Streams carried by the multiplexed transport" takes
  the stream types of each mode and the rule against a finite socket pool
  (482 characters). Its mirror sentence is corrected. Two new scenarios
  cover a granted tunnel and a refused CONNECT in a mirror session.

Alternatives: keeping one requirement and only fixing the sentence would
pass the validator, because the text gets shorter, but it breaks the
coordinator's rule of at most 500 characters per ADDED or MODIFIED text.
Shortening every sentence to fit would change the wording of rules that the
wrappers transcribe and that their records cite.

### D2. `family-alignment` names the four items

- "Shared texts and where they live" names `specs` and the three texts that
  `sync` writes, labeled `table`, `block` and `section` (498 characters,
  with tighter wording of the three locations).
- "Check reports every difference" says that `check` prints the `CLAUDE.md`
  lines when it checks `block`, as `check()` in `tools/parity.py` does. A
  new scenario covers it.
- The Purpose is edited in the main spec to:

  > Keep the texts that must be identical across the Hull family aligned with
  > one reference tool, and report where the wrappers' specs depart from the
  > reference. The texts are the parity table, the "Family workspace" block
  > and the shared guideline section: the tool checks every copy against its
  > source and writes the source into the copies that differ. It compares the
  > wrappers' specs with the reference at each wrapper's pinned tag and never
  > writes them.

- The `mirror-validation` Purpose changes "the five sibling agent wrappers"
  to "the six sibling agent wrappers", with no other edit.

### D3. Replace the requirement that holds "Claude's adoption of hull-ref-36"

The scenario name holds a tag that does not exist, and a MODIFIED block
cannot rename a scenario. The delta therefore removes "Checklist commands for
each changed component" and adds "Checklist commands by changed component":

- the requirement text and the other thirteen scenarios are unchanged;
- the renamed scenario, "Launcher, engine, setup and qualification changed
  together", describes the range by its files and names no tag. It is the
  input of `test_claude_adoption_of_sandbox_ref_36` in
  `tests/test_propagate.py`, so a unit test keeps backing it. The real range
  was `sandbox-ref-35`..`sandbox-ref-36`, which `tools/legacy-names.py`
  forbids in a spec;
- the new name is the one that "Verification checklist after adoption"
  already cites. So the cross-reference at line 81 is fixed from the other
  side and needs no edit.

Alternatives:

- Keep the requirement and the scenario name, and rewrite only the scenario
  body. `host-runs-on-wsl-and-macos` did this for "Both native hosts", but
  here the name itself is the wrong tag.
- Add the requirement under a third name, and edit line 81 to match. This
  would edit one more requirement for the same result.

The comments of `tests/test_propagate.py` that cite the old name or the old
tags are updated: they are not part of the shared inventory.

### D4. Real tags in the remaining scenarios

| Requirement, scenario | New tags | Fact behind them |
| --- | --- | --- |
| `reference-propagation` "Network contract references", "Parity history keeps the old tag" | `hull-ref-21 modes passed`, adoption `hull-ref-21` to `hull-ref-22` | Illustration with existing tags |
| Same requirement, "Other wrappers keep their adoption" | Codex `hull-ref-21` to `hull-ref-23`, Antigravity `Adopted hull-ref-21` | Illustration with existing tags |
| "Checklist of an adopted target", "Runner input" | `hull-ref-22` to `hull-ref-23` | Every wrapper made this adoption; `python3 -I tools/propagate.py ../hull-amber hull-ref-22 hull-ref-23 --checklist` prints tab-separated lines today |
| "Reference changes of the range", "Changes archived after the tag" | `hull-ref-19` to `hull-ref-20`, `migrate-hull-runtime-node24` | `range_changes()` gives `archive/2026-12-20-migrate-hull-runtime-node24`, state `active` at `hull-ref-20`, delta `shared-runtime-base` |
| "Release hosts verify a tag after it is created", "Host results under the tag's section" | `v1.2.0` on `hull-ref-20`, `v1.1.0` on `hull-ref-15`, follow-ups of `hull-ref-16` to `hull-ref-19` | "Product release v1.2.0 (2026-12-21)": "this release covers `hull-ref-16` to `hull-ref-20`" |
| `adoption-runner` "Runner runs the checklist of an adopted wrapper", "Adopted checkout" | `hull-ref-23` from `hull-ref-22` | Every wrapper's manifest names `hull-ref-23` |

### D5. Historical tags in guides become change names

Real history is named by the change it came from, never by a
`sandbox-ref-*` tag (Context). The sources are the "Reference tag" sections
of `docs/validation.md`.

| Location | Today | Replacement |
| --- | --- | --- |
| `docs/propagation.md` "A review line asks one question" | "at `hull-ref-36` Claude's `tests/test_network_runtime.py` copied..." | "in Claude's adoption of `support-nested-systemd-containers`, its `tests/test_network_runtime.py` copied..." |
| `docs/propagation.md` step 2, `tests/test_network_runtime.py` item | "since `hull-ref-53`" | "since `cover-provider-lifecycle-in-reference`" |
| Same list, random workspace suffix | "since `hull-ref-54`" | "since `retry-released-container-names`" |
| Same list, `TMPDIR` item | "staged CA bundle since `hull-ref-48`" | "staged CA bundle since `support-selinux-toolchains-and-ca`" |
| `docs/propagation.md` "Dependency mirror end-to-end validation" | "the `hull-ref-37` dependency mirror delta" | "the dependency mirror of `add-read-only-dependency-mirror`" |
| `tools/mirror-validate.sh`, `tools/mirror-validate.ps1` headers | "the hull-ref-37 dependency mirror delta", "the five sibling agent wrappers" | the same change name, "the six sibling agent wrappers" (the `.ps1` stays ASCII) |
| `docs/launcher-contract.md` "Launchers read" | "the five agent wrappers' `<wrapper>-container.sh`, all on `hull-ref-21` (2026-11-16)" | the five agent wrappers' entry scripts as they stood on 2026-11-16, before the family rename, today each wrapper's `<name>.sh` |
| `docs/launcher-contract.md` "Reported delegation socket" | "(`verify-delegated-socket-path`, `hull-ref-25`)" | "(`verify-delegated-socket-path`)" |
| `docs/launcher-test-map.md` opening | "the six repositories on `hull-ref-21`" | the six repositories as they stood on 2026-11-16, before the family rename |
| `docs/launcher-test-map.md` "Network runtime cases" | "at their adopted tag (`hull-ref-38`)" | at the tag they had adopted, the one that carried `fix-go-mirror-and-toolchain-catalog` |
| `docs/launcher-test-map.md` toolchain example row | "obsolete from `hull-ref-49`" | "obsolete since `remove-bundled-catalogs`" |

`launcher-contract.md` and `launcher-test-map.md` are inventories of
2026-11-16. Their "five agent wrappers" stays: Rovo Dev joined later.

### D6. Corrections in the other files, with their evidence

- **Toolchain help** (`docs/templates/help/toolchain.txt.tmpl`): state lies
  below `.config/`, `.local/share/` or `.local/state/`, as the
  `toolchain-state` spec and `state_path_problem()` in
  `setup/toolchains.py` say. `.cache/` is refused.
- **README** (`docs/templates/README.md.tmpl`): "the 11 standalone toolchain
  kits", as `KITS` in `tools/parity.py` lists.
- **macOS and Windows guides**: `shared/acl/` holds the project read ACLs,
  and its `tunnel/` directory the tunnel grants (`TUNNELS = 'tunnel'` in
  `setup/acl.py`; `docs/mirrors.md`, "Tunnel grants").
- **`tools/render_docs.py`**:
  - the usage line becomes `[--target DIR] [--templates DIR] [--tag TAG]
    [--help-only] [--check]`, the options `main()` accepts;
  - the everyday table row reads like "Grant this project read-only web
    access or a tunnel grant", with `--hull-acl add <rule>` /
    `add --tunnel <host>` / `list` / `remove <id>`, and the traffic log row
    shows the usage of `help/netlog.txt`,
    `--hull-netlog [--follow | --denied] [--session <n>] [--json]`;
  - in a GitHub Flavored Markdown table, an unescaped `|` ends the cell even
    inside a code span (GFM spec, example 200). The traffic log row
    therefore writes the pipe as `\|`:
    `--hull-netlog [--follow \| --denied] [--session <n>] [--json]`. The
    table parser drops the backslash, so the cell shows the usage of
    `help/netlog.txt`, and the row keeps its two cells. The f-string in
    `_everyday_usage_table()` holds `\\|`, because `\|` is an invalid
    escape sequence in a Python string. A test in `tests/test_render_docs.py`
    fails on any rendered table row whose code span holds an unescaped `|`.
    The broken row was added on this branch and never reached `main`, so
    `CHANGELOG.md` needs no further entry;
  - the approval bypass bullet says that the variable reaches only the
    application, can relax at most the application's own approval prompts
    where it has them, and never relaxes capabilities, mounts, budgets or
    network restrictions. `hull-quartz` declares `HULL_QUARTZ_YOLO`, and Pi
    has no approval prompts (its README). `agent/profile.json` is unchanged.
    The reference declares no bypass variable, so `docs/security.md` of
    `hull-core` renders the other branch and is not expected to change.
- **`docs/setup.md`**:
  - the process rlimit example says 1024 tasks (`PIDS_LIMIT` in
    `network/agent_budgets.py`);
  - the mirror library is `${XDG_DATA_HOME:-$HOME/.local/share}/hull-mirrors`
    on native Linux and standalone WSL, and `~/.config/hull/shared/mirrors/`
    (`%USERPROFILE%\.config\hull\shared\mirrors\`) through the macOS and
    Windows entries (`library_path()` in `setup/mirrors.py`; `docs/mirrors.md`);
  - in the Windows part, the installation and the command stay in the
    distribution's native storage, while configuration and state live on
    the Windows host under `%USERPROFILE%\.config\hull\` (`docs/windows.md`);
  - in the Apple Silicon part, setup creates the dedicated `hull` machine and
    launches start and stop it (`docs/macos.md`); settings, credentials,
    state, mirror profiles and recipe snapshots persist on the Mac under
    `~/.config/hull/`, while the installation, the toolchain library and
    caches stay on guest storage.

  Correct only what the code or the rendered guides contradict, and point
  to `docs/macos.md` or `docs/windows.md` rather than restating them.
- **`docs/network-contract.md`**, outside the parity table: six agent
  wrappers; `--network=none` in offline, mirror and provider mode (the
  engine takes the session's `--network=` option in `launcher/core.sh`, and
  `agent_args()` in `network/session.py` gives it to every restricted
  mode); no
  `install.runtime_build`, which `tests/test_agent_profile.py` refuses; N01
  adopted by the six wrappers, in the map row and in the closing paragraph.
  The N01 row belongs to the "N01–N14 implementation and acceptance map",
  not to the parity table, so it is the only table row this change edits in
  the file. The parity table, from its `| Wrapper | Contract adoption |`
  header to the next blank line, stays identical to `main`.
- **`docs/propagation.md`**:
  - the Apple Silicon checklist link becomes `macos.md#verification-checklist`;
  - the `check specs` note drops "stays red against `hull-ref-22` until..."
    (all six wrappers pin `hull-ref-23`, and `check specs` is aligned);
  - the `hull-ref-23` paragraph of "First adoption with the shared engine
    cases" is written in the past tense: the inventory commit `c3f7a3c`
    moved the locations, and `inventory` passes;
  - `hull-core.ps1` becomes `<name>.ps1`;
  - `hull-opal` contributes `.rovodev`, its shared directory `.config/acli`
    and its guest cache directory `.local/share/acli` (`setup/family-paths.json`);
    `.agents` is reserved for every product by the centralized read-only
    skills opt-in;
  - the help check reads `python3 -I tools/render_docs.py --check --target
    <wrapper> --tag <tag>`, run with the templates of that tag
    (`--templates`): `--tag` sets only the footer, and the templates come
    from the running checkout by default.
- **`docs/launcher-contract.md`**:
  - the help topics include `cache` and `--hull-cache` (`launcher/core.sh`,
    `launcher/windows/core.ps1`);
  - the Windows launch also forwards the profile's `native.forwarded_env`
    names and the variables matching its `_`-terminated prefixes, and never
    forwards `PODMAN_*` (`launcher/windows/core.ps1`);
  - the host storage list adds `shared/acl/` (with `tunnel/`) and
    `shared/.agents/`, and shared directories must not overlap
    `shared/mirrors`, `shared/toolchains`, `shared/acl` or `shared/.agents`
    (`allowed_host_sandbox_mount()` in `setup/common.py`);
  - a note at U7 and the temporary-storage rows: `storage-classes`
    superseded the 512m layout. `/tmp` is 128m, `/var/tmp` 64m and `/run`
    32m, and the ephemeral home lies on per-session guest scratch
    (`launcher/core.sh`);
  - `<wrapper>-container.sh` becomes `<name>.sh`.
- **`AGENTS.md`**, outside the synced block and section:
  - Rovo Dev joins both wrapper lists;
  - nano's history log is off because the session home is per-session
    scratch, removed when the session ends;
  - the network contract line drops "sibling wrappers remain independently
    unassessed": each wrapper's parity row records its own evidence;
  - the reserved state paths name `.agents`, `.cache`, `.npm`,
    `cache_dirs` and `scratch_dirs`, as the `toolchain-state` spec does;
  - state lies below `.config/`, `.local/share/` or `.local/state/`.
- **`tests/test_areas.py`**: `test_reference_range_and_json` uses
  `hull-ref-19`..`hull-ref-20`. Of the 22 consecutive pairs, only this one
  meets every assertion of the test through the map rather than through
  "Selects everything": it selects `--qualification`, `--network` and
  `--guard`, and names `test_network_runtime` among the unit modules. The
  range changes `network/guard-build.Containerfile` and
  `tests/test_network_runtime.py`, which `test_guard` imports; the comment
  says so. The skip stays for a checkout without the two tags. CI checks
  out with `fetch-depth: 0`, so the test now runs there.

### D7. Shared work without its own tag

The two fixture help files are in `SHARED_TESTS`, so this change is shared
work. "Each shared change is tagged when it merges" puts one tag on the last
merge of the session's shared work, after the pre-tag modes of
`python3 -I tools/select-tests.py --tag hull-ref-23`. The unit asks to
correct the texts before the next tag, and the wrapper adoption follows as
its own unit. This change therefore creates no tag. Its record says that it
is shared work waiting for the session's tag, and the step that creates the
tag adds its name to the record.

### D8. Checks and their environment

- `tools/select-tests.py` selects everything, because the fixture help files
  are in `"full"`: the whole unit discovery, the lints, the checks and every
  runner mode. `add-acl-tunnel-grants` recorded the same full selection.
- Unit groups run in parallel on a cheaper, faster model where the harness
  allows it, each from a prepared script with its own scratch directory and
  log under `.scratch/align-core-specs-and-docs/`. The log is the evidence.
- Runner modes need the images in the session engine. When they are absent,
  the operator decides, as `working-practices.md` ("Runner modes in change
  sessions") requires, between an unrestricted session that builds them and
  recording the modes as unavailable in the session.
- A failure is compared with the same test on `main` `af15a24`, run in a
  disposable worktree under `.scratch/`. Only failures that `main` does not
  have block the change.
- A scratch link checker with the slug rules of `tests/test_render_docs.py`
  covers the edited hand-written docs. It must report zero broken links,
  where `main` has one.

## Risks / Trade-offs

- [The product deltas change the wrappers' next adoption] → They are `range`
  items of the next tag. `check specs` keeps using `hull-ref-23` until then,
  and no wrapper needs work before the tag.
- [Renaming the checklist requirement breaks citations] → The old name stays
  in archived changes and records, which are history. The two test comments
  that cite it are updated.
- [The tag-free scenario of D3 may drift from the test] → It describes the
  input of `test_claude_adoption_of_sandbox_ref_36`, and task 5.2 checks them
  against each other.
- [`hull-ref-19`..`hull-ref-20` may stop matching after a map change] → The
  test then fails and names the missing mode, which is the purpose of a
  test on real history. The comment states why the range was chosen.
- [Runner modes unavailable in the session] → They are recorded with their
  reason and move to the follow-up after closure. This change edits no code
  that they exercise.
- [A guide correction claims more than the code shows] → Each correction
  cites its source in D6, and the tasks of group 4 compare the edited
  sentences with it.

## Open Questions

- `tools/render_docs.py --help-only` says it is for the fixture profiles,
  but it cannot read their layout. Fixing the option or the layout is a
  separate maintenance update. This change regenerates the two fixture
  files with `render_help()`, as the fixture test does.
