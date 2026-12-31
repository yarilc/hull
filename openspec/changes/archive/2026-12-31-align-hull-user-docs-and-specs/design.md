# Design

## Context

See `proposal.md` for motivation and scope. In the `hull` monorepo, each product definition under `products/<name>/` provides profile data, policy, static help text, optional hooks, setup/README notes, and optional product guides (`products/<name>/docs/*.md`). During assembly, `tools/assemble.py` copies shared files, renders templates from `docs/templates/` through `tools/render_docs.py`, and copies product guides into `<dest>/docs/<guide>.md`. During release packaging, `.github/scripts/package_release.py` rewrites links targeting `repository_only` paths (`docs/validation/*`, `openspec/*`, `docs/*-spike.md`) into commit-pinned GitHub URLs.

Until now, product guides under `products/<name>/docs/*.md` wrote relative links assuming they already lived inside an assembled `docs/` directory (`setup.md`, `security.md`, `toolchains.md`, `network-contract.md`, `validation/README.md`). After `hull/README.md` linked directly to those guides in commit `6a59297f`, eleven relative links inside four product guides resolve to 404 when browsed on GitHub. Separately, `tools/render_docs.py`, templates, product guides, ten OpenSpec capabilities, `docs/validation/v1.3.md`, and shared agent memory drifted behind recent `v1.3.0` behavior (`audited` mode, `--hull-local`, `shared/local/`, `<P>_ENGINE_IMAGE`, `native.forwarded_env`, monorepo layout).

## Goals / Non-Goals

**Goals:**
- Make every local Markdown link reachable from `hull/README.md` and `products/*/docs/*.md` resolve in the monorepo (no 404s on GitHub) while producing byte-identical assembled-tree relative links and commit-pinned release archive links.
- Enforce link resolution statically in `tests/test_products.py` for both the monorepo source layout and every assembled product tree.
- Reconcile all confirmed factual errors in `tools/render_docs.py`, `docs/templates/`, `products/*/`, the ten affected specs, `docs/validation/v1.3.md`, and `openspec/workspace-history/memory/`.
- Settle the open kit-facing spec rules (`toolchain-kit-storage`, `toolchain-releases`, `product-naming`, `project-egress-acl`) so downstream kit alignment has an unambiguous baseline.

**Non-Goals:**
- Rewriting `docs/launcher-contract.md`, `docs/network-contract.md`, `docs/launcher-test-map.md`, `docs/propagation.md`, `docs/release-cycles.md`, `network/README.md`, or `hull/AGENTS.md` (deferred to a separate maintainer-docs change).
- Modifying `bbrelay` or any of the eleven sibling toolchain kit repositories (handled in later changes once `hull` specs are settled).
- Changing runtime launcher, setup, proxy, or guard behavior beyond documentation/template rendering and assembly link rewriting.

## Decisions

### D1. Monorepo-to-assembled link rewriting for product guides (Option A)

**Decision:** Author cross-guide links inside `products/<name>/docs/*.md` as monorepo-valid relative paths:
- `../../../docs/templates/<file>.md.tmpl[#fragment]` for rendered shared guides (`setup`, `security`, `toolchains`, `linux`, `macos`, `windows`, `mirrors`);
- `../../../docs/<path>[#fragment]` for monorepo documents (`network-contract.md`, `validation/README.md`).

When `tools/assemble.py` copies a product guide into `<dest>/docs/<guide>.md`, rewrite inline Markdown link destinations outside fenced code blocks and inline code spans (reusing the same Markdown token / fence masking logic used by `.github/scripts/package_release.py` or an equivalent shared helper):
- `../../../docs/templates/<stem>.md.tmpl` -> `<stem>.md` (preserving `#fragment`) when `<stem>.md` is one of `RENDERED_GUIDES` (`setup.md`, `security.md`, `toolchains.md`, `linux.md`, `macos.md`, `windows.md`, `mirrors.md`);
- `../../../docs/<rest>` -> `<rest>` (preserving `#fragment`) for other monorepo `docs/` targets (`network-contract.md`, `validation/README.md`).

Links between sibling product guides in the same `products/<name>/docs/` directory (for example `opencode.md` -> `providers.md`) already resolve in both layouts and remain unchanged.

**Rationale:**
- Zero 404s when browsing `hull/README.md` -> `products/<name>/docs/*.md` on GitHub.
- Assembled product trees receive the exact same relative paths (`setup.md`, `security.md`, `toolchains.md`, `network-contract.md`, `validation/README.md`) they already expect, so `.github/scripts/package_release.py` continues to verify anchors and convert `validation/README.md` into commit-pinned GitHub URLs with zero changes to release packaging logic.
- Linking `.md.tmpl` from monorepo guides follows the convention already used by `docs/release-cycles.md` and all eleven toolchain kits.

**Alternatives considered:**
- *Removing product-guide links from `hull/README.md` (Option B):* Avoids touching `assemble.py`, but degrades GitHub discoverability that `6a59297f` intentionally added.
- *Committing rendered product docs inside `hull`:* Violates `product-assembly` ("Repository root holds no product copy") and reintroduces drift between templates and committed copies.

### D2. Static link verification in `tests/test_products.py`

**Decision:** Extend `tests/test_products.py` beyond `README.md` to validate:
1. Every local link in monorepo `README.md` and in every `products/<name>/docs/*.md` resolves to an existing monorepo path (and valid heading anchor when targeting a `.md` file; `.md.tmpl` targets check file existence and that the rewritten rendered `.md` file holds the fragment anchor).
2. Every local link in every `docs/*.md` file of every assembled product tree resolves to a tree member (with valid heading anchor) or to a valid `repository_only` monorepo path.

**Rationale:** Catches broken links in either browsing context before commit, including any future product guide added under `products/*/docs/`.

### D3. Fixing `tools/render_docs.py` setup and Windows forwarding templates

**Decision:**
- **`SETUP_AUTH_METHODS`:** Generate prompt wording conditionally from `profile.prompt_for_provider and len(profile.auth) > 1`. When false (all six current agent products), state that basic setup selects the default method (`default_auth`) automatically and `--hull-advanced-setup` offers declared methods (when more than one exists) with that default, never contradicting `agent/setup-notes.md`.
- **`SETUP_AUTH_ASSISTANCE`:** State unconditionally that setup never prompts for or stores API keys, and only prints instructions for supplying declared credential variables at launch.
- **`hull-core` help and direct launch:** Emit `<P>_NETWORK_RUNTIME_DIR` and `<P>_EGRESS_IMAGE` in `_help_provider()` (or a shared egress block) even when `profile.auth` is empty, since `mirror` and `audited` modes require them on `hull-core`; omit `provider` from `_direct_launch_section` when `profile.auth` is empty.
- **`docs/templates/windows.md.tmpl` (`native.forwarded_env` and `approval_bypass_env`):** Render an accurate token from `profile.forwarded_env` (exact names and `_`-terminated prefixes) and `profile.approval_bypass_env` alongside `credential_envs`, removing the false "No other Windows environment variable is forwarded" claim for profiles like `hull-quartz` and `hull-slate`.
- **Shared-store upgrade sections:** Include `hull-local` (`--hull-local list`, `--hull-local remove <id>`, `--hull-local add <endpoint>`) in `docs/templates/setup.md.tmpl` and `docs/templates/mirrors.md.tmpl`, matching `container-setup` spec.

### D4. Aligning kit-facing and product specs to observed ground truth

**Decision:** Apply the four confirmed spec resolutions:
1. `toolchain-kit-storage`: Scope "Smoke tests refuse an older Hull" to kits whose recipes use `/hull-cache` or `/hull-scratch` (matching "Kits state the minimum Hull" and the five applicable kits).
2. `toolchain-releases`: Permit an archive-only operator smoke procedure in a kit's README (covering `docgen-toolchain`), while keeping clone-only tests in the maintainer section; replace the retired `hull-ref-N` contrast with product releases.
3. `product-naming`: State that the legacy-name check (`tools/legacy-names.py`) lives in `hull` and scans `hull` and the toolchain kits; add `hull-acl`, `hull-local`, `hull-toolchain-state`, and managed guest cache/scratch roots to shared host names.
4. `agent-hull-quartz`: Require the absent tool-approval layer disclosure in `hull-quartz` help, README, and product guides without requiring product-specific notes in the neutral monorepo `AGENTS.md`.

Additionally keep every added or modified requirement paragraph under the 500-character `openspec validate --strict` limit, and preserve all deliberate citation strings matched by `tools/legacy-names.py` `CITATIONS` in `openspec/specs/product-naming/spec.md`.

### D5. Tracking `AGY_URL_ARM64` in `tools/update-inputs.json`

**Decision:** Add the `AGY_URL_ARM64` location in `products/hull-cobalt/Containerfile.agent` to the `antigravity-cli` entry of `tools/update-inputs.json`, matching `opencode`'s dual-architecture URL tracking, and verify `python3 -I tools/update-check.py inventory` exits 0 with zero gaps.

## Risks / Trade-offs

- **GitHub rendering of `.md.tmpl` links** -> On GitHub, the three links in `products/hull-cobalt/docs/antigravity.md` pointing to `../../../docs/templates/*.md.tmpl#fragment` open with HTTP 200 as raw template text rather than jumping to rendered Markdown headings. Mitigation: this matches the existing `docs/release-cycles.md` and toolchain kit link convention, eliminates 404 errors on GitHub, and `tools/assemble.py` rewrites them to `.md#fragment` with verified heading anchors in every assembled tree and release archive.
- **Rendered README 160-line budget (`tests/test_products.py`)** -> Editing `docs/templates/README.md.tmpl` or `products/*/agent/readme-notes.md` could push `hull-quartz` (currently 158 lines) over 160 lines. Mitigation: run `python3 -I tools/render_docs.py --check` and `tests/test_products.py` after edits and keep `README.md.tmpl` / `hull-quartz` notes concise so all seven products stay at or under 160 lines.
- **Rewriting inside code blocks or inline code in `tools/assemble.py`** -> Naive regex replacement on product guides could corrupt literal examples. Mitigation: reuse the fence- and backtick-aware Markdown link scanner pattern from `.github/scripts/package_release.py` and add unit tests in `tests/test_assemble.py` covering fenced blocks, inline code, fragments, and non-matching links.
- **`tools/legacy-names.py` citations in `product-naming/spec.md`** -> Rewording a cited line in `product-naming/spec.md` would cause `legacy-names.py` to fail. Mitigation: keep cited lines intact and verify with `python3 -I tools/legacy-names.py .`.
