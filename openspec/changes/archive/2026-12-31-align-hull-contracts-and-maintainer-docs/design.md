# Design

## Context

See `proposal.md` for motivation. The documents in scope are maintainer material. `docs/launcher-contract.md`, `docs/propagation.md` and `network/README.md` are repository-only source documents of `.github/scripts/package_release.py` (`SOURCE_DOCS`). `docs/network-contract.md` ships in every product archive (`FAMILY_FILES` in `tests/test_products.py`), so the packager checks its links and anchors. `network/README.md` is also copied into every assembled product tree, where `docs/setup.md` is rendered and `docs/templates/` is absent.

Every finding of the unit brief was checked against `main` at `cc1388fe`. The line numbers below are those of that commit. The implementer locates each passage by its text, because earlier edits move the lines. Evidence for each fix:

| Fix | Evidence on `main` |
| --- | --- |
| No resolved-mode export to Python helpers | `launcher/core.sh` exports nothing; `session.py` gets `--mode` (`core.sh:2057`, `2772`, `2793`); `qualify.py:761` and `qualification_records.selected_mode()` derive the mode from the profile |
| Name prefix not truncated | `core.sh:2175-2177` |
| Engine budgets derived, not verbatim | `core_engine_start`, `core.sh:2557-2597`: memory minus 2 GiB, floored at `min(memory, 512 MiB)`; PIDs `* 9 / 10`, floored at 128; same CPU; a notice when a floor applies |
| Thin entry | `entry/hull.sh`: `/usr/bin/uname -s` `Darwin` runs `launcher/macos/entry.py` through `python3 -IB` and `runpy`; directory from `readlink -f`, else the invoked path's directory, else `.` |
| Generated product files | `tools/assemble.py:613` writes `agent/launcher.sh`; `render_help` writes `help/*.txt`; the product supplies `agent/hooks.sh` |
| Environment order (M6) | `core_session_environment`, `core.sh:1863-1945`: toolchain variables (set earlier, `core.sh:2166`), `TERM`/`COLORTERM`/`LANG`/`LC_ALL`, unrestricted proxies, the selected provider credential, `agent_env`, `<P>_ENV_VARS`, `agent_bypass_env`, `HOME`/`USER`/`EDITOR`/`VISUAL`/`HULL_CACHE_DIR`/`HULL_SCRATCH_DIR`/config variable, CA variables, session/restricted/provider settings, `--unsetenv` of `AGENT_UNSET_ENV` and `CONTAINER_CONNECTION`, then `CONTAINER_HOST` and `DOCKER_HOST` set to the engine or unset. `session.py agent-args` output follows; `--env CONTAINER_NAME=<name>` is added at `podman create` (`core.sh:2818`) |
| Reserved names | `core_set_names` (`core.sh:1825-1829`) adds `COLORTERM`, `LANG`, `LC_ALL`, `DOCKER_HOST`, `CONTAINER_CONNECTION` and the four CA variables in every mode, unrestricted included. `reserved_name` adds proxies, `AGENT_RESTRICTED_ENV` and `AGENT_PROVIDER_ENV` names in restricted modes, and other methods' credentials in provider mode. `agent_environment` may return an `AGENT_RESERVED_ENV` name only as `NAME=VALUE` |
| Hook refusals | `agent_approval_bypass` entries must be `NAME=VALUE` and pass `reserved_name` (`core.sh:1904-1907`); `agent_mounts` refuses the whole `$AGENT_HOME/ca` tree (`core.sh:1711`); `agent_build_args` entries must match `NAME=VALUE` without CR or LF, and every build input must be a file inside the installation (`core.sh:1554-1567`) |
| Agent part data | `AGENT_INSTALL_FILES` and `AGENT_POLICY_HOSTS` (`tools/assemble.py:53-55`, `network/agent_profile.py:234-237`); `restricted` is every mode but `unrestricted` (`core.sh:210-211`) |
| `podman_access` gone; hooks and `args` | No `podman_access` in `core.sh`; `products/hull-opal/agent/hooks.sh` reads and shortens `args` (`rovodev [run]`), `products/hull-slate/agent/hooks.sh` reads `args` to add `--standalone` |
| Helper examples | `<P>_AGENTS_DIR=1` is core (`core.sh:375-395`); `hull-slate` checks `OPENCODE_CONFIG_CONTENT`; `hull-quartz` has `agent_validate`/`agent_environment` for `HULL_QUARTZ_PROVIDER` and `agent_build_args`, and no `NPM_CACHE_SIZE`, `GITCONFIG` or `PI_DEBUG` |
| `--hull-version` | Core: `--hull-help` wins in any order, then `--hull-version`, then exact topic help (`core.sh:97-115`). Windows shim: the same order (`core.ps1:221-262`). macOS entry: `--hull-help`, exact topic help, then `--hull-version`, all before the Apple Silicon and machine checks (`entry.py:384-401`) |
| `--hull-local` | Topic `local` in the core, the shim and the macOS entry; `shared/local/` is a host-root area like `shared/acl/` |
| `audited` | Egress modes are `mirror`, `audited`, `provider` (`core.sh:241-244`, `session.py:44`); the trusted mirror cache and the relay modules serve all three (`core.sh:1186-1210`, `session.py:553-556`) |
| Engine owner, managed bootstrap | `launcher_identity` prints `<pid>-<start time>[-<pidns>]` (`core.sh:676-688`); a managed launch runs `qualify.py bootstrap [--engine]`, a direct one `check [--engine]` (`core.sh:2731-2738`) |
| Cgroup manager, process budget | `core.sh:481-490`, `592`; `network/agent_budgets.py` |
| Windows checks and forwarding | `core.ps1:292-327`: names start with a letter or digit and hold no `..`; `<P>_WSL_INSTALLATION` holds no `..`, is not under `/mnt` and has no trailing `/`. Setup and launches forward `WRAPPER_WINDOWS_SANDBOX_CONFIG`, `WRAPPER_WINDOWS_SANDBOX_TRUSTED` and `WRAPPER_WINDOWS_SANDBOX_STATE` (`core.ps1:541-552`, `755-767`) |
| `SUFFIXES`, setup drops | `network/agent_profile.py:20-26` adds `ENGINE`, `ENGINE_IMAGE`, `MACOS_MACHINE`, `MACOS_INSTALL_DIR`; `runtime_environment(overrides=False)` drops `CONTAINER_CONNECTION`, `MAINTENANCE`, `ENV_VARS`, `READONLY_STATE`, `AGENTS_DIR`, `ENGINE` and the credential variables (`setup/common.py:509-516`) |
| Default mode, managed empty override | `core.sh:197`; `tests/test_setup_wrapper.py:257-261`: an explicit empty `<P>_NETWORK` in a managed launch is kept and selects the profile default, never the saved mode |
| Readiness line | `control.py:282-317` and `proxy.py:1028-1069`: the base policy identity, then ` mirror=<sha> mode=<mode> ca=<sha>`, ` acl=<sha>` and ` local=<sha>`, then ` guard=… mux=3 tls=… filter=…`. Each non-probe egress launch writes `mirror.json`, `acl.json` and `local.json` (`core.sh:2748-2763`), so all of these fields are present there |
| Netlog suggestion | `setup/netlog.py:276` prints `<name> --hull-acl add --tunnel <host>` |
| `session.py` refusal | `session.py:723-724`: only `--mode provider` or `--policy` |
| Guard ELF | `tests/test_guard.py:153-167` refuses only an interpreter segment; a static-PIE `PT_DYNAMIC` is allowed |
| Mux | `network/revisions.py:9`: `MUX_PROTOCOL = 3` |
| npm index | `network/mirror.py:22`: `MAX_INDEX = 64 << 20` for rewritten npm metadata; other indexes `8 << 20` |
| Packagers | `package_kit.py` always requires a `CHANGELOG.md` section; only `package_release.py` tolerates the untagged development version (`MissingChangelogSection`) |
| Kit propagation | `tools/propagate_kit.py` renders `tests/test_reference_copy.py` from `toolchain-kit/test_reference_copy.py.in`; `tools/verify-published-release.py --kit` verifies kit assets |
| Smoke session | `tools/smoke-candidate.sh:336` runs the managed `--hull-shell -c true` in the mode setup saved; no helper forces `offline` |
| Pinned components | `package_release.py:189-242` reads `Containerfile.base`, `products/<name>/Containerfile.agent` and `products/<name>/.version` |
| Release runner pulls | Product builds go through `--hull-build`, which pulls an absent exact `FROM` base (`core.sh:1634-1645`); the guard toolchain and engine builds use `--pull=never`; `tools/shellcheck.sh` and the actionlint check use `podman run`, which pulls a missing image |

The brief needed these corrections:

- `docs/launcher-contract.md` cites 13 distinct test names or globs that match no test, in 16 places: lines 139, 141-143, 192-193, 275, 296, 302-303, 305, 330-331 and 350. The brief counted 14. Line 371 also gives `tests/test_wrapper.py` as the product tree's hook test file. The monorepo has a shared `tests/test_wrapper.py`, and each product's hook tests are `tests/products/<name>/test_wrapper_agent.py`.
- "N18" in `network/README.md` is the restricted container hardening of the archived change `harden-restricted-containers`, not `add-enforced-network-egress`. "Tasks 1.6–1.8 and 4–7" are tasks of `add-enforced-network-egress`.
- The netlog `--denied` passage of `docs/network-contract.md` is at lines 154-155, not 144.
- The default-mode paragraph of `docs/network-contract.md` (lines 259-266) is stale beyond its last sentence. Agent products default to `provider`, and a managed empty override is kept and selects the profile default; it is not refused.
- Three spec requirements contradict the code they describe, beyond the brief's list: `shared-launcher` "Thin wrapper entry script" says the entry does "only" what excludes the Darwin dispatch; `release-runner` "Images built from the tag" says no build pulls; `github-releases` "Payload-hash operator smoke record" says the session is offline.

## Goals / Non-Goals

**Goals:**

- Make each current-state statement of the seven documents true of `main`.
- Make the seven delta specs and four Purpose texts describe the monorepo.
- Keep `openspec validate --strict`, `tools/parity.py check block` and `tools/legacy-names.py` passing.

**Non-Goals:**

- Changing code, tests, templates, product definitions or rendered help.
- `docs/launcher-test-map.md`, which `align-hull-launcher-test-map` aligns next.
- Rewriting the historical records of `docs/launcher-contract.md`: the six-launcher comparison columns, the U1-U18 decisions, the review finding tables, "Visible changes", "Spec deltas for the implementation change" and the "Product tests" totals.
- The family workspace block of `AGENTS.md`.

## Decisions

### D1. Current state is corrected, history is annotated

`docs/launcher-contract.md` mixes the pre-core comparison with the contract that the core implements. These parts state the current contract, and they are corrected in place:

- the "Core decision" and "Hook" columns of the phase tables, and their "Covering tests" lines;
- "Contract": "Files", "Profile data in `agent/launcher.sh`", "Hooks" and "Core rules added by the review";
- "Toolchain state" and the "Destination" column of "Agent-specific helpers";
- "Windows entry", "macOS entry" and the host sandbox section.

A historical cell or decision that a later change superseded keeps its text and gains a short note naming the change. The document already does this, for example "`storage-classes` superseded this layout". This applies to `podman_access` in the H5 row, the H-a "the core exports the resolved mode" row and the help files described as "committed".

Alternative: rewrite the whole document as a pure contract. Rejected: it discards the record of why each core decision was taken. The test map, the next unit, still depends on it.

### D2. Cited tests match a test that exists

Each test name or glob that the contract cites must match a `def test_*` under `tests/`, product cases included. A missing name is replaced by the current case that covers the same behavior, found by its assertion. When no case covers the behavior, the citation is removed. A temporary rename note is never added. A scratch scan checks the rule, as task 1.1 describes.

### D3. Purpose text is edited in the main specs

OpenSpec ignores `## Purpose` in a delta for an existing capability. Task 8.1 edits the Purpose paragraph of four main specs directly:

- `github-releases`: "Defines the single family version of the Hull monorepo, deterministic release archive packaging of every product, SHA-pinned GitHub Actions CI and release workflows with build provenance attestations, and family release hygiene."
- `release-runner`: "Run a family release's host verification on WSL and the macOS Podman Machine after the release tag. Each run builds every product's images from the tag and runs every entry of the full test tier, with full logs, a summary and one archive for the maintainer."
- `unit-test-runner`: "Run the monorepo's unit test modules in parallel worker processes, with the same tests and the same verdict as a serial `unittest` run, so a change's unit checks take a fraction of the serial time."
- `upstream-update-check`: "A reference tool" becomes "A monorepo tool"; the rest stays.

Archive merges only requirement deltas, so the direct edits survive it. `openspec validate <spec> --type spec --strict` checks each of the four specs.

### D4. The smoke session runs in the mode setup saved

The Linux, macOS and Windows helpers run `--hull-shell -c true` through the managed command, with the mode the operator chose in guided setup. The spec scenario and `docs/release-cycles.md` follow the helpers.

Alternative: set `<P>_NETWORK=offline` in the three helpers, so that the record means "offline". Rejected for this unit: it changes code and the meaning of existing records. It can be its own change if the user wants an offline session check.

### D5. `network/README.md` names the setup guide without a relative link

No relative link resolves in both places that hold the file. `../docs/setup.md` exists only in an assembled tree, and `../docs/templates/setup.md.tmpl` only in the monorepo. The sentence names the interactive setup guide: `docs/setup.md` of a product tree, rendered from `docs/templates/setup.md.tmpl`. The commands that fail at the monorepo root are rewritten the same way. They run in an assembled product tree, or through `python3 -I tools/product-tests.py --product hull-core --mode <mode>`, which is what `tests/run-runtime.sh` itself suggests at the root.

### D6. The npm limit is stated without unverified examples

`docs/propagation.md` states the 64 MiB limit for rewritten npm metadata and the 8 MiB limit for other indexes. It drops the claim that `@openai/codex` and `opencode-ai` exceed the limit: that claim was measured against the old 4 MiB limit, and measuring again needs network access.

### D7. Shared memory edit

Task 9.1 removes the closed `project-egress-acl` entry from `open-items.md` and updates its `Updated:` line. It also updates the matching index line of `memory/README.md`. The runner commits these files with the change, so the memory stays tied to the change that closed the item.

## Risks / Trade-offs

- [An inbound anchor breaks when a heading changes] → No heading of the seven documents is renamed. For example, `AGENTS.md` links `docs/propagation.md#updating-pinned-upstream-inputs` and `#publication-privacy`. A scratch link and anchor check runs over the edited documents and the files that link them.
- [`docs/network-contract.md` ships in every archive] → Run the packaging checks that the selector prints, at least the product packaging dry-run with link verification.
- [A historical record is lost through over-editing] → D1 limits the edits to current-state parts. Historical rows get only notes.
- [New text reintroduces a pre-rename name] → `python3 -I tools/legacy-names.py .` runs after the edits. The `CITATIONS` lines stay intact.
- [`AGENTS.md` edits drift from the family block] → The edits stay outside `<!-- family-workspace:start -->`…`end`, and `python3 -I tools/parity.py check block` must report `aligned`.
- [A requirement passes 500 characters] → Every MODIFIED description in the deltas is 500 characters or fewer, and `openspec validate align-hull-contracts-and-maintainer-docs --strict` passes. A later edit to a delta must run it again.
