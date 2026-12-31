# Tasks

Line numbers name the passages on `main` at `cc1388fe`. Locate each passage by its text, because earlier edits move the lines. `design.md` holds the code evidence for every fix.

## 1. Scratch checks

- [x] 1.1 Under `.scratch/align-hull-contracts-and-maintainer-docs/` in the workspace root, write two read-only scripts. The first checks that every relative Markdown link and `#fragment` in the seven edited documents (`docs/launcher-contract.md`, `docs/network-contract.md`, `network/README.md`, `docs/propagation.md`, `docs/release-cycles.md`, `docs/rovo-dev-spike.md`, `AGENTS.md`) resolves in the monorepo. It also checks the inbound links to them from `AGENTS.md`, `docs/`, `products/*/docs/` and `docs/templates/`. The second checks that every backticked `test_*` name or glob in `docs/launcher-contract.md` matches a `def test_*` under `tests/` (D2). Run both on `main`. Verify that the first reports only the known `network/README.md` link to `../docs/setup.md` (line 272), and that the second lists the 16 citations of 13 names given in `design.md`.

## 2. Launcher contract

- [x] 2.1 In "Contract", "Files" (around lines 355-375) of `docs/launcher-contract.md`, state what `entry/hull.sh` does: the Darwin dispatch to `launcher/macos/entry.py`, and the `readlink -f`, invoked-path and `.` fallbacks. State that `agent/launcher.sh` and `help/*.txt` are generated at assembly from `products/<name>/` (profile, policy, `agent/hooks.sh`, `agent/help.txt`) and never committed at the monorepo root. Replace the mode export claim with derivation from the profile in each helper and `--mode` for `session.py`. Add `ENGINE`, `ENGINE_IMAGE`, `MACOS_MACHINE` and `MACOS_INSTALL_DIR` to the `SUFFIXES` row, with the `runtime_environment` drops. Give `tests/products/<name>/test_wrapper_agent.py` as the product hook tests and `tests/test_wrapper.py` as the shared profile-driven cases. Verify each statement against the evidence rows of `design.md`.
- [x] 2.2 In "Profile data in `agent/launcher.sh`", add `AGENT_INSTALL_FILES` and `AGENT_POLICY_HOSTS`, and say that `AGENT_RESTRICTED_ENV` applies in `offline`, `mirror`, `audited` and `provider`. In "Hooks", give each refusal rule as `launcher/core.sh` applies it:
  - `agent_environment` uses `reserved_name`, including `COLORTERM`, `LANG`, `LC_ALL`, `DOCKER_HOST`, `CONTAINER_CONNECTION`, `AGENT_UNSET_ENV` and the restricted `AGENT_RESTRICTED_ENV`/`AGENT_PROVIDER_ENV` names, and accepts an `AGENT_RESERVED_ENV` name only as `NAME=VALUE`;
  - `agent_approval_bypass` needs `NAME=VALUE` that passes `reserved_name`;
  - `agent_mounts` refuses the whole `$AGENT_HOME/ca` tree;
  - `agent_build_args` checks the argument syntax and that inputs are files inside the installation.

  Remove `podman_access` from the readable core state. Say that `args` is readable and that `agent_command_args` may shorten it, as `hull-opal` (`rovodev [run]`) does, while `hull-slate` reads it for `--standalone`. Replace the example host variables with `HULL_QUARTZ_PROVIDER` and `OPENCODE_CONFIG_CONTENT`. Verify against `core.sh:1554-1567`, `1695-1728` and `1825-1945` and the two products' `agent/hooks.sh`.
- [x] 2.3 In "Core rules added by the review":
  - rewrite **Ordering (M6)** in the order `core_session_environment` uses: the selected provider credential between core forwarding and `agent_env`; `HULL_CACHE_DIR` and `HULL_SCRATCH_DIR` among the core-set values; `CONTAINER_HOST` and `DOCKER_HOST` set or unset after the fixed settings and `--unsetenv`; `CONTAINER_NAME=<name>` at `podman create`, after the `session.py agent-args` output;
  - rewrite **Reserved names**: the CA variables in every mode, including `unrestricted`;
  - drop the `PI_DEBUG` sentence from **Messages**;
  - list the full probe exclusions under **Probe**;
  - in **Help (M8)**, generate the help at assembly and add the `local` topic.

  Verify each rule against `core.sh` with the evidence rows of `design.md`.
- [x] 2.4 Correct the current-state parts of the phase tables and later sections (D1):
  - the name-prefix "Core decision" (line 264, no truncation);
  - the session container engine paragraph (lines 590-620): the derived budgets and their floors, the `hull-engine.owner=<pid>-<start time>[-<pidns>]` format, and managed `qualify.py bootstrap [--engine]` beside `check [--engine]`;
  - the `systemd`-only delegation rule (`Host.CgroupManager`) and the Linux 5.14 process rlimit fallback, where the contract describes budgets;
  - `audited` beside `mirror` and `provider` for the trusted mirror cache (lines 580-581) and the relay modules (line 663).

  Add short "superseded by" notes to the historical H-a, H5 (`podman_access`) and "committed help" passages without rewriting them. Verify that each match of `grep -n "podman_access\|truncated to 64\|exports the resolved mode" docs/launcher-contract.md` is in a historical cell or carries a superseded note, and that no "Core decision" cell or current-state paragraph keeps the claim.
- [x] 2.5 Update the "Destination" column of "Agent-specific helpers" (lines 702-720):
  - `AGENTS_DIR` moved to the core's `<P>_AGENTS_DIR=1`, and `SYSTEM_CONFIG` stays an agent hook;
  - `OPENCODE_PERMISSION` became `OPENCODE_CONFIG_CONTENT`;
  - `hull-quartz`'s `NPM_CACHE_SIZE`, `GITCONFIG` and `PI_DEBUG` were removed, and `HULL_QUARTZ_PROVIDER` is handled in `agent_validate` and `agent_environment`;
  - add `hull-slate`'s `--standalone` and `hull-opal`'s `rovodev [run]` prefix under `agent_command_args`.

  Verify against `products/*/agent/hooks.sh`.
- [x] 2.6 Add the missing current features:
  - `--hull-version` for each entry, with the order in `design.md`: core and shim, `--hull-help` then `--hull-version` then topic help; macOS entry, `--hull-help`, then topic help, then `--hull-version`, before its host checks;
  - `--hull-local`, `help/local.txt` and `shared/local/` in the Windows help topic list (lines 932-934) and in the host sandbox boundary and overlap rules (lines 1310-1348);
  - in "Windows entry": names that start with a letter or digit and hold no `..`, the `<P>_WSL_INSTALLATION` rule (no `..`, not under `/mnt`, no trailing `/`), and forwarding of `WRAPPER_WINDOWS_SANDBOX_CONFIG`, `WRAPPER_WINDOWS_SANDBOX_TRUSTED` and `WRAPPER_WINDOWS_SANDBOX_STATE` for setup and launches (lines 944-990), plus those variables in the bootstrap inputs table (lines 1117-1121).

  Verify against `launcher/windows/core.ps1`, `launcher/macos/entry.py` and `launcher/core.sh`.
- [x] 2.7 Replace or remove every cited test that does not exist, following D2, in the "Covering tests" lines and the other passages (lines 139-143, 192-193, 275, 296, 302-305, 330-331 and 350). Verify that the second scratch script of 1.1 reports no unmatched citation, and that the first passes for `docs/launcher-contract.md`.

## 3. Network contract

- [x] 3.1 In `docs/network-contract.md`, rewrite the default-mode paragraph (lines 259-266). An unset or empty `<P>_NETWORK` selects the profile default: `provider` for a profile with authentication methods, which stops with setup guidance without provider settings, and `offline` for `hull-core`, which refuses `provider`. A managed launch keeps an explicit empty override, which selects that default, never the saved mode. Standalone qualification uses the same profile default (`qualify.py` `selected_mode`) and its fixed controls. Verify against `core.sh:197-257`, `qualify.py:761` and `tests/test_setup_wrapper.py:257-261`.
- [x] 3.2 Rewrite the readiness-line passage (lines 193-198). The ` mirror=<sha> mode=<mode> ca=<sha>`, ` acl=<sha>` and ` local=<sha>` fields follow the base policy identity and come before ` guard=`. On non-probe launches in an egress mode they are always present, and probes take no local snapshot. Verify against `network/control.py:270-318`, `network/proxy.py:1028-1069` and `core.sh:2748-2763`.
- [x] 3.3 Replace the two-mode wording (lines 299-336) with four restricted modes (`offline`, `mirror`, `audited`, `provider`) and three egress modes (`mirror`, `audited`, `provider`). This covers the bootstrap requirement, the `/run/hull-egress` exception, the single preconnected data channel and the proxy startup verification of budgets and hardening. Verify against `network/guard.c` (`--provider`/`--mirror`), `network/session.py` `EGRESS_MODES` and `start`.
- [x] 3.4 Name managed `qualify.py bootstrap --engine` beside `qualify.py check --engine` (lines 485-487). Say that `--hull-netlog --denied` prints `<name> --hull-acl add --tunnel <host>` (lines 154-155). Verify against `core.sh:2731-2738` and `setup/netlog.py:276`, and verify that the first scratch script of 1.1 passes for `docs/network-contract.md`.

## 4. Network README

- [x] 4.1 In `network/README.md`:
  - limit the `session.py` refusal of a profile without authentication methods to `--mode provider` or a `--policy` input (lines 19-21);
  - fix the static-PIE contradiction: the suite refuses an interpreter segment and allows the static-PIE `PT_DYNAMIC` (line 340, against lines 310-312 and 326-327);
  - change `mux v1` to `mux v3` (lines 524-525);
  - replace "N18 hardening" with the restricted container hardening of `harden-restricted-containers` (line 231);
  - replace "tasks 1.6–1.8 and 4–7" with the archived change `add-enforced-network-egress` (line 347).

  Verify against `network/session.py:723-724`, `tests/test_guard.py:153-167` and `network/revisions.py:9`.
- [x] 4.2 Give each command that fails at the monorepo root as an assembled-tree command or a `python3 -I tools/product-tests.py --product hull-core --mode <mode>` command (D5). These are `tests/run-runtime.sh --qualification`, `--guard`, `--guard-idle` and `--mux`, and `network/agent_profile.py image`/`env` (lines 266, 288-291, 320-322, 411 and 456). Replace the `../docs/setup.md` link (line 272) with text that names `docs/setup.md` of a product tree and its template `docs/templates/setup.md.tmpl`. Verify that `python3 -I network/agent_profile.py image toolchain development` and `bash tests/run-runtime.sh --guard` still refuse at the root as the text now says, and that the first scratch script of 1.1 passes for `network/README.md`.

## 5. Propagation guide

- [x] 5.1 In `docs/propagation.md`:
  - give the npm index limit as 64 MiB for rewritten npm metadata, with 8 MiB for other indexes, and drop the package examples (D6, lines 461-463);
  - route update-check records only to the release record, as `docs/validation/README.md` does (lines 365-367);
  - make the auxiliary images belong to the monorepo `hull` (lines 143-145);
  - limit the untagged development-version note to the product packager `package_release.py`, since `package_kit.py` always requires the changelog section (lines 115-117).

  Verify against `network/mirror.py:22-23`, `docs/validation/README.md` and both packagers.
- [x] 5.2 In the kit sections, document `python3 -I tools/propagate_kit.py [--apply] <kit> kit-ref-N`, which copies the tag's `toolchain-kit/.github/` and renders `tests/test_reference_copy.py` from `toolchain-kit/test_reference_copy.py.in` (lines 88-95). Add `python3 -I tools/verify-published-release.py --kit vX.Y.Z <kit>...` to the kit release's verification step, beside `sha256sum -c` and `gh attestation verify` (lines 132-133). Verify the documented usage against the scripts' docstrings, and verify that the first scratch script of 1.1 passes for `docs/propagation.md`.

## 6. Release cycles and Rovo Dev spike

- [x] 6.1 In `docs/release-cycles.md`:
  - the smoke session runs `<name> --hull-shell -c true` in the mode that setup saved, not offline (lines 98-100, D4);
  - the record names the pinned components from `Containerfile.base`, `products/<name>/Containerfile.agent` and `products/<name>/.version` (lines 157-158);
  - use the single tag `vX.Y.Z` (line 164);
  - in lines 187-191 and 230-257, product builds pull only an absent exact base through `--hull-build`, the guard toolchain and engine builds never pull, and the ShellCheck and actionlint images are pulled on demand unless already present, which the pull script prepares.

  Verify against `tools/smoke-candidate.sh:336`, `package_release.py:189-242`, `core.sh:1634-1645` and `tools/shellcheck.sh`.
- [x] 6.2 In `docs/rovo-dev-spike.md` (lines 4-5), describe the spike as a diagnostic for new ACLI releases of the shipped `hull-opal`, not a step before its runtime contract. Verify that the first scratch script of 1.1 passes for both documents.

## 7. Monorepo guidelines

- [x] 7.1 Make these edits in `AGENTS.md`, outside the `<!-- family-workspace:start/end -->` block:
  - add `mirror` and `audited` to the mode rules (lines 175-190): `mirror` and `audited` also need the private runtime directory and the immutable egress image, while `provider` also needs the policy and profile;
  - use the single release tag ("after its `vX.Y.Z` tag", line 268);
  - name `~/.config/hull-core` as the reference shell's configuration directory, holding the Bash history, while agent products use the directory their profile declares (lines 397-402);
  - call `--guard`, `--setup` and `--setup-runtime` modes of `tools/product-tests.py --mode`, or `tests/run-runtime.sh` flags inside an assembled tree (lines 358 and 369).

  Verify that `python3 -I tools/parity.py check block` prints `block: aligned` and `claude: aligned`, that `python3 -I tools/legacy-names.py .` exits 0, and that the first scratch script of 1.1 passes for `AGENTS.md`.

## 8. Specifications

- [x] 8.1 Edit the `## Purpose` paragraph of `openspec/specs/github-releases/spec.md`, `openspec/specs/release-runner/spec.md`, `openspec/specs/unit-test-runner/spec.md` and `openspec/specs/upstream-update-check/spec.md` to the texts in D3, with no other change to those files. Verify that `openspec validate github-releases --type spec --strict` and the same command for the other three specs pass.
- [x] 8.2 Confirm that the seven deltas under `specs/` still match the edited documents: `github-releases`, `shared-runtime-base`, `shared-launcher`, `release-runner`, `release-cycles`, `change-validation` and `test-selection`. For example, `docs/release-cycles.md` and the smoke `session` scenario must give the same mode. Verify that `openspec validate align-hull-contracts-and-maintainer-docs --strict` reports the change valid with no warning, and that every MODIFIED requirement keeps every scenario header of its main spec.

## 9. Shared memory

- [x] 9.1 Remove the closed "`project-egress-acl` main-spec examples still using `hull-core`" entry from `openspec/workspace-history/memory/open-items.md`. Set its `Updated:` line and its index line in `openspec/workspace-history/memory/README.md` to the apply date. Verify that `grep -c "project-egress-acl" openspec/workspace-history/memory/open-items.md` prints 0 and that the memory's relative links resolve.

## 10. Integration verification and record

- [x] 10.1 Run `python3 -I tools/select-tests.py` and every check it prints that the session supports. Expected: at least `git diff --check`, `python3 -I tools/legacy-names.py`, `python3 -I tools/parity.py check block` and `openspec validate align-hull-contracts-and-maintainer-docs --strict`, plus the checks the map assigns to `network/README.md` and `docs/rovo-dev-spike.md`. Run independent checks in parallel on a cheaper, faster model where the agent can start subagents, each with a prepared script, its own scratch directory and log, and check every report against its log. With the change's files staged, before the runner commits them, also run `python3 -I -B .github/scripts/privacy.py staged`. Verify that every printed command passed or is recorded as unavailable with its reason.
- [x] 10.2 Record the selector output with its `map sha256`, one result per command, the scratch-script results of 1.1 and any unavailable check with its reason in `openspec/changes/align-hull-contracts-and-maintainer-docs/verification.md`. Then remove `.scratch/align-hull-contracts-and-maintainer-docs/`. Verify that the record names every printed command and that the scratch directory is gone.

## Follow-up after closure

- No check on another host is expected for documentation and specification edits. A manual step that `tools/select-tests.py` prints for these files is listed here as pending, with the host it needs, and runs after closure.
- Sync the delta specs and archive the change when the user asks.
