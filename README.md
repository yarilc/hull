# Hull

Hull packages hardened, rootless Podman launchers for eight products: `hull-core`
plus seven AI coding agents. The launchers share one launcher core, network guard,
egress proxy, dependency mirror, resource budgets, toolchain library, and guided
setup.

## Download a product

The family release holds sixteen archives: a `.tar.gz` and a `.zip` for each
product, plus one `SHA256SUMS`. Download only the archives of the products you
use, verify them against `SHA256SUMS`, extract the archive, and run the setup
guide inside the extracted directory (`docs/setup.md`). Do not download every
product unless you use every product.

| Product | Display name | Harness | Archives (`vX.Y.Z`) |
| --- | --- | --- | --- |
| `hull-core` | Hull core | Bash shell | `hull-core-vX.Y.Z.tar.gz`, `hull-core-vX.Y.Z.zip` |
| [hull-amber](products/hull-amber/docs/claude.md) | Claude | Claude Code | `hull-amber-vX.Y.Z.tar.gz`, `hull-amber-vX.Y.Z.zip` |
| [hull-cobalt](products/hull-cobalt/docs/antigravity.md) | Antigravity | Antigravity CLI | `hull-cobalt-vX.Y.Z.tar.gz`, `hull-cobalt-vX.Y.Z.zip` |
| [hull-jade](products/hull-jade/docs/codex.md) | Codex | Codex CLI | `hull-jade-vX.Y.Z.tar.gz`, `hull-jade-vX.Y.Z.zip` |
| [hull-opal](products/hull-opal/docs/rovo-dev.md) | Rovo Dev | Rovo Dev CLI | `hull-opal-vX.Y.Z.tar.gz`, `hull-opal-vX.Y.Z.zip` |
| [hull-quartz](products/hull-quartz/docs/providers.md) | Pi | Pi Coding Agent | `hull-quartz-vX.Y.Z.tar.gz`, `hull-quartz-vX.Y.Z.zip` |
| [hull-slate](products/hull-slate/docs/opencode.md) | OpenCode | OpenCode | `hull-slate-vX.Y.Z.tar.gz`, `hull-slate-vX.Y.Z.zip` |
| [hull-jasper](products/hull-jasper/docs/mistral-vibe.md) | Mistral Vibe | Mistral Vibe CLI | `hull-jasper-vX.Y.Z.tar.gz`, `hull-jasper-vX.Y.Z.zip` |

Every product reports the same family version. The reference shell, `hull-core`,
is the source of the shared components; each agent product runs its agent CLI
inside the same restricted container boundary.

## Toolchain kits

The toolchain kits are separate repositories beside the monorepo, linked here
so one page reaches every kit:

- [go-toolchain](https://github.com/yarilc/go-toolchain)
- [node-toolchain](https://github.com/yarilc/node-toolchain)
- [python-toolchain](https://github.com/yarilc/python-toolchain)
- [rust-toolchain](https://github.com/yarilc/rust-toolchain)
- [jvm-toolchain](https://github.com/yarilc/jvm-toolchain)
- [openspec-toolchain](https://github.com/yarilc/openspec-toolchain)
- [powershell-toolchain](https://github.com/yarilc/powershell-toolchain)
- [al2023-systemd-toolchain](https://github.com/yarilc/al2023-systemd-toolchain)
- [rocky9-systemd-toolchain](https://github.com/yarilc/rocky9-systemd-toolchain)
- [docgen-toolchain](https://github.com/yarilc/docgen-toolchain)
- [bbrelay-toolchain](https://github.com/yarilc/bbrelay-toolchain)

## Contributing

The monorepo root holds no product copy. Products are definitions under
`products/<name>/`; assemble one to run it:

```bash
python3 -I tools/assemble.py list
python3 -I tools/assemble.py check
python3 -I tools/assemble.py build hull-core --output /tmp/hull-products
bash /tmp/hull-products/hull-core/hull-core.sh --hull-version
```

Run the product and unit suites from the monorepo:

```bash
python3 -I tools/product-tests.py --product all
python3 -B tools/parallel_tests.py
python3 -I tools/select-tests.py
```

See [docs/release-cycles.md](docs/release-cycles.md) for the release procedure,
[docs/launcher-contract.md](docs/launcher-contract.md) for the launcher
contract, and [docs/validation/README.md](docs/validation/README.md) for the
validation record policy.
