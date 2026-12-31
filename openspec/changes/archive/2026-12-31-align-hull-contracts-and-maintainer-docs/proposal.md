# Proposal

## Why

`align-hull-user-docs-and-specs` aligned the user-facing templates, product guides and ten specifications with the `v1.3.0` monorepo. The maintainer contracts and guides, `AGENTS.md` and nine pre-monorepo specifications still describe the old repositories or behavior the code no longer has. Examples: the core exporting the network mode to Python helpers, a 64-character name truncation, verbatim engine budgets, two restricted modes instead of four, a 4 MiB npm index limit, and test names that no longer exist. Maintainers and agents read these documents as the contract, so each error leads to wrong changes or wrong checks.

## What Changes

- **`docs/launcher-contract.md`:** bring the current-state sections in line with `launcher/core.sh`, `entry/hull.sh`, `launcher/windows/core.ps1`, `launcher/macos/entry.py`, `tools/assemble.py`, `network/agent_profile.py` and `setup/common.py`. This covers the thin entry with its Darwin dispatch, generated `agent/launcher.sh` and `help/*.txt`, mode derivation without an export, the untruncated name prefix, the scaled engine budgets, the M6 environment order, reserved names and hook refusals, `AGENT_INSTALL_FILES` and `AGENT_POLICY_HOSTS`, the four restricted modes, the removed `podman_access`, the hooks that read or change `args`, and the current helper examples. It also adds what the contract lacks: `--hull-version`, `--hull-local` with `shared/local/`, `audited`, the probe exclusions, the `hull-engine.owner` format, managed `qualify.py bootstrap`, the `systemd` cgroup manager rule and the process rlimit fallback, the Windows selection checks, `WRAPPER_WINDOWS_SANDBOX_*` forwarding, and the `SUFFIXES` and setup drops. Test names that do not exist are replaced with current ones or removed. The historical decision and review records stay as they are.
- **`docs/network-contract.md`:** fix the default-mode paragraph (profile default, managed empty override, standalone qualification), the order of the readiness line fields, and the four-mode guard, channel and budget wording. Add managed `qualify.py bootstrap --engine`, and put the product command before the netlog `--denied` suggestion.
- **`network/README.md`:** state the `session.py` refusal scope, replace the monorepo-root commands with product-tree commands, fix the `PT_DYNAMIC` contradiction and `mux v1`, replace the `docs/setup.md` link, and name the archived changes behind "N18" and the task numbers.
- **`docs/propagation.md`:** fix the 64 MiB npm index limit, the record routing for update checks, the owner of the auxiliary images, and the scope of the untagged build note. Document `tools/propagate_kit.py`, `toolchain-kit/test_reference_copy.py.in` and `tools/verify-published-release.py --kit` in the kit procedures.
- **`docs/release-cycles.md`:** fix the mode of the smoke session, the source of the pinned components, the single `vX.Y.Z` tag, and the base-image pull behavior of `tools/release-run.sh` and the pull script.
- **`docs/rovo-dev-spike.md`:** describe the spike as a diagnostic for new ACLI releases of the shipped `hull-opal`.
- **`AGENTS.md` (outside the family workspace block):** add `mirror` and `audited` to the mode rules, use the single release tag, name the configuration directory per product, and call `--guard`, `--setup` and `--setup-runtime` runner modes.
- **Specifications:** align seven capabilities with the monorepo. Purpose text cannot go in a delta, so tasks edit the Purpose of four main specs directly: `github-releases`, `release-runner`, `unit-test-runner` and `upstream-update-check`.
- **Shared memory:** remove the closed `project-egress-acl` entry from `openspec/workspace-history/memory/open-items.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-releases`: the archive-packaging scenario names a product release; the smoke record's `session` check runs in the network mode that setup saved; the Windows smoke helper's work directory lies under `%USERPROFILE%` or `-WorkDir`.
- `shared-runtime-base`: base-update checks run in the monorepo and in every product test tree, not in each repository.
- `shared-launcher`: the thin entry hands a Darwin host to the macOS entry and falls back to `.`; `tools/shellcheck.sh` checks every generated `agent/launcher.sh`; one monorepo `.gitattributes`; the analyzer pin covers the monorepo CI and the shared kit CI.
- `release-runner`: guard and engine builds never pull, and product builds pull only an absent exact base through `--hull-build`; archive names start with `hull-` and name no product.
- `release-cycles`: the measured-hosts example cites `agent-hull-cobalt`; pins live in `products/<name>/Containerfile.agent` or `.version`; runner-mode scenarios run `tests/run-runtime.sh` through `tools/product-tests.py`.
- `change-validation`: every product test tree's runtime suites, run through `tools/product-tests.py`, keep unique workspace names.
- `test-selection`: the area map covers the monorepo's path patterns.

`unit-test-runner` and `upstream-update-check` change only their Purpose, so they have no delta.

## Impact

- **Documents:** `docs/launcher-contract.md`, `docs/network-contract.md`, `network/README.md`, `docs/propagation.md`, `docs/release-cycles.md`, `docs/rovo-dev-spike.md` and `AGENTS.md`. The `<!-- family-workspace:start/end -->` block in `AGENTS.md` does not change.
- **Specifications:** seven deltas, plus direct Purpose edits in four main specs.
- **Shared memory:** `openspec/workspace-history/memory/open-items.md` and its `memory/README.md` index line.
- **No code, test, template or product definition changes.** `docs/launcher-test-map.md` is left to `align-hull-launcher-test-map`, the next unit. `bbrelay` and the toolchain kits are not changed.
