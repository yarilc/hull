# Spec Delta

## ADDED Requirements

### Requirement: Product guide links resolve in monorepo and assembled trees
Local Markdown links in `products/<name>/docs/*.md` SHALL resolve directly in the monorepo checkout. During assembly into `docs/<guide>.md`, `tools/assemble.py` SHALL rewrite monorepo links under `../../../docs/templates/<stem>.md.tmpl` (for rendered guides) to `<stem>.md` and `../../../docs/<path>` to `<path>`, preserving fragments outside code blocks and spans. Static product tests SHALL check local links in `README.md`, monorepo product guides, and every assembled `docs/*.md`.

#### Scenario: Monorepo product guide links to rendered and shared guides
- **WHEN** `products/hull-cobalt/docs/antigravity.md` links `../../../docs/templates/setup.md.tmpl#windows-with-podman-machine` and `../../../docs/validation/README.md`
- **THEN** both paths exist in the monorepo checkout
- **AND** after assembly, `docs/antigravity.md` links `setup.md#windows-with-podman-machine` (with a valid heading in assembled `docs/setup.md`) and `validation/README.md` (which release packaging turns into a commit-pinned source URL)

#### Scenario: Code examples are not rewritten
- **WHEN** a product guide contains `../../../docs/templates/setup.md.tmpl` inside a fenced code block or inline code span
- **THEN** assembly leaves that code text unchanged

#### Scenario: Broken link fails static product tests
- **WHEN** monorepo `README.md`, a monorepo product guide, or an assembled product document links a missing target or missing heading anchor
- **THEN** the static product test suite fails naming the document and the broken link

## MODIFIED Requirements

### Requirement: Monorepo landing page
The root `README.md` SHALL introduce Hull as seven products (`hull-core` plus the six agent products) and list every product that `tools/assemble.py list` prints, with its display name, its harness and its two archive names. It SHALL tell the operator to download only the archives of the products they use, link the eleven toolchain kits, and give the contributor commands that list, check and assemble products. A test SHALL fail when the page misses a product or a kit.

#### Scenario: Operator chooses a product
- **WHEN** an operator reads the landing page to install the Codex product
- **THEN** it names `hull-jade-vX.Y.Z.tar.gz` and `hull-jade-vX.Y.Z.zip` from the family release, and points to the setup guide inside the extracted archive

#### Scenario: Product missing from the page
- **WHEN** a product definition is added and the landing page does not list it
- **THEN** the landing page test fails naming the product

#### Scenario: Kit list
- **WHEN** the landing page test runs
- **THEN** it checks that the page links each of the eleven toolchain kits that `docs/propagation.md` lists

#### Scenario: Landing page links to product guides resolve cleanly
- **WHEN** the root `README.md` links to `products/<name>/docs/<guide>.md`
- **THEN** each linked guide exists in the monorepo and every local link inside it resolves cleanly in the monorepo checkout
