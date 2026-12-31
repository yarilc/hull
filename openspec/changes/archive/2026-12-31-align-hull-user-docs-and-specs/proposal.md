# Proposal

## Why

A cross-repository documentation and specification audit after the `v1.3.0` monorepo release surfaced factual contradictions between Hull's user-facing documentation, rendered templates, product guides, OpenSpec specifications, validation record, and shared agent memory on one side and the actual implementation on the other. In addition, linking product guides from the monorepo `README.md` (commit `6a59297f`) exposes 11 broken relative links on GitHub because product guides currently use assembled-tree relative paths instead of monorepo-valid paths. Resolving these user-facing and family-spec discrepancies in `hull` first establishes a single consistent source of truth before aligning maintainer contracts, `bbrelay`, and the eleven toolchain kits.

## What Changes

- **Monorepo-safe product guide links (Option A):**
  - Update relative links inside `products/<name>/docs/*.md` to resolve directly in the monorepo (`../../../docs/validation/README.md`, `../../../docs/network-contract.md`, `../../../docs/templates/{setup,security,toolchains}.md.tmpl`).
  - Teach `tools/assemble.py` to rewrite those monorepo-relative links to assembled-tree links (`validation/README.md`, `network-contract.md`, `{setup,security,toolchains}.md`, preserving fragments) when assembling each product tree, so assembled trees and `package_release.py` commit-pinned URL rewriting stay intact.
  - Extend `tests/test_products.py` and `tests/test_assemble.py` to check local links in `hull/README.md`, `products/*/docs/*.md` in the monorepo, and every `docs/*.md` file in assembled product trees.
  - Fix the product count wording in `hull/README.md` (seven products: `hull-core` plus six AI coding agents).
- **Rendered documentation and template fixes (`tools/render_docs.py` & `docs/templates/`):**
  - Fix `SETUP_AUTH_METHODS` and `SETUP_AUTH_ASSISTANCE` in `tools/render_docs.py` so rendered `docs/setup.md` matches `setup/setup.py` (no fresh-install provider prompt when `prompt_for_provider` is false; setup never prompts for an API key).
  - Include `<P>_NETWORK_RUNTIME_DIR` and `<P>_EGRESS_IMAGE` in `hull-core`'s rendered `help/main.txt` and omit `provider` from `hull-core`'s direct-launch section.
  - Document `native.forwarded_env` and `native.approval_bypass_env` forwarding in `docs/templates/windows.md.tmpl` (removing the false "No other Windows environment variable is forwarded" claim).
  - Reconcile the macOS host-persistence contradiction, build-time HTTPS hosts (`quay.io` and per-product registries), Windows forwarded setup variables (`WRAPPER_WINDOWS_SANDBOX_*`), `shared/local/` exclusions, `hull-local` upgrade reset notes, and pre-monorepo clone/test commands across `docs/templates/{setup,security,linux,macos,README,toolchains}.md.tmpl` and `docs/templates/help/*.txt.tmpl` (including `<P>_ENGINE_IMAGE` and `audited` mode).
- **Product definition documentation and pin-tracking fixes (`products/*/` & `tools/update-inputs.json`):**
  - Fix factual errors across all seven product definitions: `HULL_AMBER_CONFIG_DIR` -> `CLAUDE_CONFIG_DIR` (`hull-amber`), `audited` mode coverage, proxy allow+deny logging and `--no-cache` comment (`hull-cobalt`), `yarilc/hull` policy source URL (`hull-core`), `*_ENV_VARS` forwarding and hook attribution (`hull-amber`, `hull-jade`), `Authentication: verified` and consistent operator verification status (`hull-opal`), `HULL_QUARTZ_PROVIDER` and direct `--hull-build` guidance (`hull-quartz`), `HULL_SLATE_PROVIDER`/`OPENAI_BASE_URL` in `audited` and `128`-host cap (`hull-slate`), pre-monorepo `hull-core` `docs/propagation.md` / `Containerfile` / `agent/launcher.sh` references, and missing `AGY_URL_ARM64` tracking in `tools/update-inputs.json`.
- **OpenSpec alignment in `hull/openspec/specs/`:**
  - Align the ten capabilities below with implemented `audited`, `--hull-local`, `shared/local/`, and monorepo conventions, and resolve the open kit-spec questions (`toolchain-kit-storage`, `toolchain-releases`, `product-naming`, `project-egress-acl`, `agent-hull-quartz`).
- **Validation record, shared memory, and workspace hygiene:**
  - Close the already-resolved `hull-quartz` README line-budget item (`158 <= 160`) and clarify kit vs `hull` PowerShell test paths in `docs/validation/v1.3.md` and `openspec/workspace-history/memory/open-items.md`.
  - Update `openspec/workspace-history/memory/session-environment.md` (replacing broken pre-monorepo `Containerfile` / `run-runtime.sh` instructions with monorepo assembly and `tools/product-tests.py`) and `memory/status.md`.
  - Remove the stray duplicate `release-smoke.json` at the workspace root and empty leftover `hull/.scratch/import-hull-wrappers-into-monorepo/tmp/`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `product-assembly`: Rewrite monorepo-relative links in product guides (`products/<name>/docs/*.md`) to assembled-tree links during assembly and validate local links in both monorepo and assembled trees.
- `wrapper-help`: Include `--hull-local` in grouped common help and clarify that stale rendered help checks apply to assembled product trees (while monorepo checks render in memory).
- `macos-launcher`: Include `--hull-local help` in macOS management command help and `shared/local/` in macOS host-root isolation requirements.
- `container-setup`: Include `--hull-local` in host management command passthrough and `shared/local/` in protected host-root isolation requirements.
- `windows-launcher`: Include `audited` among accepted saved network modes in Windows bootstrap and `shared/local/` in the host-verified Windows NTFS sandbox data directory requirement.
- `project-egress-acl`: State both the native Linux (`hull-acl`) and Podman Machine (`shared/acl`) store paths, replace `yarilc/hull-core` example URLs with `yarilc/hull`, and remove pre-monorepo sibling-wrapper phrasing.
- `product-naming`: List `hull-acl`, `hull-local`, `hull-toolchain-state`, and managed guest storage roots under shared host names, and state that the legacy-name check lives in `hull` and scans `hull` and the toolchain kits.
- `toolchain-kit-storage`: Scope the requirement that kit smoke tests verify `HULL_CACHE_DIR` and `HULL_SCRATCH_DIR` to kits whose recipes use `/hull-cache` or `/hull-scratch`.
- `toolchain-releases`: Permit an operator README smoke procedure when it uses only files present in the kit archive (such as `docgen-toolchain`), and replace the retired `hull-ref-N` contrast with product releases.
- `agent-hull-quartz`: Require the absent tool-approval layer disclosure in `hull-quartz` help, README, and product guides without requiring product-specific notes in the neutral monorepo `AGENTS.md`.

## Impact

- **Code & tests:** `tools/assemble.py`, `tools/render_docs.py`, `tools/update-inputs.json`, `tests/test_assemble.py`, `tests/test_products.py`, `tests/test_render_docs.py`, `tests/test_update_check.py`.
- **Templates & product definitions:** `README.md`, `docs/templates/*.md.tmpl`, `docs/templates/help/*.txt.tmpl`, `products/hull-{core,amber,cobalt,jade,opal,quartz,slate}/`.
- **Specifications, records & memory:** 10 specs under `openspec/specs/`, `docs/validation/v1.3.md`, `openspec/workspace-history/memory/{status,open-items,session-environment}.md`.
- **Downstream alignment (out of scope for this change, unblocked by it):** `hull` maintainer contracts & `docs/launcher-test-map.md`, `bbrelay`, and the eleven toolchain kits.
