# Design

## Context

See `proposal.md`, Why. The current state that shapes the approach:

- **State on 2026-12-27, before the planning artifacts.** Each repository is
  clean on `main` at:
  - `hull-core` `b3d8904`;
  - `hull-jade` `ee55b4a`, `hull-cobalt` `b6e1ad9`, `hull-quartz` `0c6710d`;
  - `rust-toolchain` `b95b033`.

  The six wrappers pin `hull-ref-23`. The planning session is Linux `aarch64`
  on a `virtiofs` workspace. Podman is the rootless TCP service
  (`CONTAINER_HOST=tcp://127.0.0.1:2375`). Its store holds
  `localhost/docgen:1.1.0`, `localhost/powershell:1.1.0`,
  `localhost/al2023-systemd:1.1.0` and the Rocky Linux 9 image
  `459155a169a0`. It holds no `node:24-bookworm-slim` base, no wrapper runtime
  image and no pinned ShellCheck image. Outbound HTTPS goes through a filtering
  proxy that refused some hosts during the check with `502` (MCR,
  `www.powershellgallery.com`, `go.dev`, `api.adoptium.net`,
  `public.ecr.aws`).

### Check inputs

- **Drafts.** `.scratch/update-check-2026-12-27/` in the workspace root holds
  three drafts:
  - `products.md` and `kits.md` (`tools/update-check.py check`, `16:20Z`);
  - `github-recheck.md`, which reran 16 GitHub-backed inputs at `16:44Z`,
    after the anonymous rate limit reset.

  All three name the inventory `tools/update-inputs.json`, SHA-256
  `980adb87c0008c42f965d7397d7438fc14935b00a14c8b458783588b63798a77`, at
  `hull-core` `b3d8904f9c54`, and report no inventory gap and no copy that
  differs. The 36-hour cutoff is `2026-12-26T04:20Z`: at `16:44Z`, it is
  `04:44Z`.
- **Hand facts from the Coordinator's review** (the assignment's unit brief):
  - Codex `0.180.0`: npm `2026-12-23T01:52Z`. After it come only
    `0.181.0-alpha.*` pre-releases. The release notes were read.
  - Antigravity `1.6.4`: GitHub `2026-12-24T04:25Z`, artifact `Last-Modified`
    `01:42Z`. Both official update manifests designate `1.6.4`, and the notes
    of `1.6.2` to `1.6.4` were read. Artifacts:
    - `AGY_URL_AMD64` `https://storage.googleapis.com/antigravity-public/antigravity-cli/1.6.4-4620199824064512/linux-x64/cli_linux_x64.tar.gz`,
      SHA-512 `ec5844c3130cd78b9ccdb10ec9bf6f6ec960933b4cc3efe7c23c6a80b4635591d2a4b3cc9d8e25c5afe0b60adddca3452cbea67112bade42f09240ad5e1d3272`;
    - `AGY_URL_ARM64` `https://storage.googleapis.com/antigravity-public/antigravity-cli/1.6.4-4620199824064512/linux-arm/cli_linux_arm64.tar.gz`,
      SHA-512 `4ccca64dd7eb8aafcc0513350f4d7f3b46c71c2a71751eca329a0c492b4c59fe627d9e741786dcba0fb02c70143747392eb1380573ce0629690868afee409265`.
  - Pi `1.12.0`: npm `2026-12-25T18:49Z`, GitHub `18:51Z`. The notes of
    `1.11.0` and `1.12.0` were read. `1.12.0` moves `semver` to `7.8.6`, the fix
    of the moderate ReDoS advisory `GHSA-rfgr-cjwv-66j6`.
    `packages/ai/src/env-api-keys.ts` is identical at `v1.10.0` and
    `v1.12.0`.
  - Rust `1.101.0`: `static.rust-lang.org` `Last-Modified`
    `2026-12-24T14:02Z`. `RELEASES.md` was read. The official SHA-256 values
    of the eight archives:

    | Archive (`<x>-1.101.0-<target>.tar.xz`) | SHA-256 |
    | --- | --- |
    | `rustc`, `x86_64-unknown-linux-gnu` | `e4b015cbd2cc8abd44ab79e97f813e9f6053069ef1cb3093829d2f25e1a6baed` |
    | `cargo`, `x86_64-unknown-linux-gnu` | `3e345d27736d3fd84da125f6d9023c493bceaa3a8a6d5007cb3988a28fbca20e` |
    | `rust-std`, `x86_64-unknown-linux-gnu` | `6114df92459b012144a6cdefd7779549344a115cb145d55541a51cba7719b3b4` |
    | `rust-std`, `x86_64-unknown-linux-musl` | `51845309afbdfe1f5b4139f82c9843ad848ad3f909a54feb7ed5f5d28f60d368` |
    | `rustc`, `aarch64-unknown-linux-gnu` | `accc191a7172350b5e14938f3469e56eabd61be07633546dbd7d8191d226a16a` |
    | `cargo`, `aarch64-unknown-linux-gnu` | `4fcfeadf7d1bf075a53fc34f2aa9bbecb8e31eb67b94703238b7c74ce6583dd8` |
    | `rust-std`, `aarch64-unknown-linux-gnu` | `dab6c2ead08407a4c2ab2b28939811caa30d52d5119ef514f38cbef621748926` |
    | `rust-std`, `aarch64-unknown-linux-musl` | `3202ef1435128e17bfea24abbd542467c1028b9769682b9868f0142b37c85b74` |

  - AL2023 GUID `1440aede52946ab4a3801f6faee38c3a0f7e631e4a475c437a9668e9dd2bda76`:
    `mirror.list` `2026-12-19T19:15Z`, `repomd.xml` `06:09Z`. "Kit update check
    (2026-12-21)" admitted it for `al2023-systemd-toolchain`, whose mirrors pin
    it with revision `2023.12.20261219-<arch>`.

### Pin locations

- **`hull-jade`.**
  - The pin: `Containerfile` line 5 (`ARG CODEX_VERSION=0.179.0`) and
    `tested.cli` (line 7 of `agent/policies/default.json`, policy revision
    `openai-2026-11-11-v1`).
  - Other version text: the `openai-account` row of `docs/network-contract.md`
    (line 105), and the comment of
    `test_codex_native_sandbox_fails_closed_under_the_guard` (line 543 of
    `tests/test_network_runtime.py`).
  - `tests/test_image_pins.py` reads the version from the `Containerfile` and
    compares it with `tested.cli`.
  - `agent/launcher.sh` adds `--no-daemon` and
    `-c sandbox_mode="danger-full-access"` in restricted modes, and ten
    optional-traffic `-c` overrides in provider mode: eleven protected
    overrides in all. Requirements that depend on Codex behavior:
    `container-session` lines 17 to 84.
- **`hull-cobalt`.**
  - The pin: `Containerfile` lines 7 to 11 (version, both URLs, both SHA-512
    values) and `tested.cli` (line 10, policy revision
    `antigravity-2026-12-07-v1`).
  - `openspec/specs/agent-authentication/spec.md` names `1.6.1` at lines 111,
    120, 123, 131 and 134. The body of "Measured Google account hosts" is 497
    characters long, so adding a version there would exceed the
    500-character limit of `openspec validate --strict`.
  - Other version text: `agent/launcher.sh` line 34 (comment on GREASE ECH),
    `docs/antigravity.md` lines 152, 171 and 189, and
    `docs/network-contract.md` lines 56, 126, 127, 164 (a heading, whose anchor
    `docs/antigravity.md` line 177 links) and 168.
  - `tests/test_image_pins.py` reads the pins from the `Containerfile`. Requirements that
    depend on `agy` behavior: `agent-authentication` lines 111 to 168
    (`AGY_CLI_DISABLE_AUTO_UPDATE`, `GODEBUG=tlsechgrease=0`).
- **`hull-quartz`.**
  - The pin: `.version` and `tested.cli` (line 11). Line 7 names the
    tagged `env-api-keys.ts` source `blob/v1.10.0`. The policy revision is
    `pi-2026-12-07-v3`.
  - Other version text: `docs/network-contract.md` line 116,
    `docs/providers.md` line 9 and `docs/setup.md` line 31 ("Pi 1.10.0 has no
    tool-approval layer").
  - `tests/test_image_pins.py` reads `.version`. Requirements that depend on Pi
    behavior: `container-session` "Pi has no approval layer to bypass"
    (line 48), and the 35-host, 38-provider `pi` profile with
    `native.forwarded_env` (37 variables) and `pi_provider_names` in
    `agent/launcher.sh`. The launcher sets `PI_OFFLINE`, `PI_SKIP_VERSION_CHECK`
    and `PI_TELEMETRY`. The stop gate found that Pi no longer reads the last
    one (see "Revision 1" below).
- **`rust-toolchain`.**
  - The pin: `recipes/rust.x86_64.json` and `recipes/rust.aarch64.json`, five
    sources each, from four archives.
  - `build.sh` and `build.ps1` derive the recipe file name from the recipe
    version. The tests name `1.100.1` and the old checksums:
    `tests/test_build_sh.py` (lines 77 to 152, 240 to 294, 492, 493, 571, 585
    and 664) and `tests/build_ps1_tests.ps1` (lines 119 to 175).
  - Other version text: `README.md` lines 3, 11, 12, 20, 22, 84, 144, 148 and
    194, and `openspec/specs/rust-toolchain/spec.md` lines 5, 9, 10, 12, 16,
    36, 40, 44 and 93. Replacing `1.100.1` with `1.101.0` keeps every length.
  - `VERSION` is `1.1.0`. The `toolchain-releases` requirement "The README
    names the kit's own release" makes the packager refuse a README whose
    release links name a version other than `VERSION`.
- **`hull-core`.**
  - The pin: `tools/mirror-validate.sh` line 98 (GUID, owner) and
    `tools/mirror-validate.ps1` lines 50 and 375 (copies).
  - Profile revisions: `2023.12.20261120-${rpm_arch}` (`.sh` line 299) and
    `2023.12.20261120-x86_64` (`.ps1` line 369). The kit's history pairs that
    revision with the old GUID `ef51fd8bd6ba`.
  - `tools/` is outside the release archive (`FORBIDDEN_PREFIXES` in
    `.github/scripts/package_release.py`), and not among the propagated shared
    files.
  - `tools/test-areas.json` area `mirror-validation` selects
    `test_mirror_validate` and `test_update_check`, plus the lint rules for
    `*.sh` and `*.ps1`. The area `docs` adds the `render` and `legacy`
    checks.
  - `tools/powershell.sh` finds `localhost/powershell:1.1.0` through
    `/toolchains/index.json`. `tools/shellcheck.sh` needs the pinned ShellCheck
    image, which the session store lacks.
  - `docs/launcher-contract.md` lines 97 to 100 list the native variables
    that the help texts name, including `PI_TELEMETRY`. The file is a source
    document of `hull-core` (`SOURCE_DOCS` in
    `.github/scripts/package_release.py`), and is not propagated. The
    "Phase 5" table at line 222 compares the six ports at unification, and
    keeps its history.

### Revision 1 (after the stop gate)

The Runner reported `blocked` at task 3.5, before any pin edit.

- **State.** The five repositories are on `update-verified-pins-2026-12-27`,
  with clean trees:
  - `hull-core` is at `3f2c151`, which holds only "Propose
    update-verified-pins-2026-12-27";
  - `hull-jade` `ee55b4a`, `hull-cobalt` `b6e1ad9`, `hull-quartz` `0c6710d`
    and `rust-toolchain` `b95b033` are at their `main` commits.
- **Done work.** Groups 1 and 2 and tasks 3.1 to 3.4 are done. Their logs,
  downloads, sources and extractions are under `<scratch>` and `<native>`.
- **The fired trigger.** `gate-pi.log`:
  - `PI_TELEMETRY` is in 0 files of `1.10.0` and of `1.12.0`. `PI_OFFLINE` is
    in 11 and 12 files, and `PI_SKIP_VERSION_CHECK` in 3 and 3.
  - The `pi-coding-agent` changelog, under `[1.7.0]` "Breaking Changes", says
    that Pi removed its telemetry reporting, the `enableInstallTelemetry`
    setting and `PI_TELEMETRY`.
  - `hull-quartz` `container-session` "Pi session settings from the agent
    part" (lines 120 and 128) still requires `PI_TELEMETRY=0`. The
    requirement belongs to the wrapper: it is in neither
    `openspec/reference-requirements.json` nor
    `openspec/reference-exceptions.json`.
- **The coordinator's added checks.**
  - The set of `PI_*` identifiers is the same in both versions.
  - `@earendil-works/pi-telemetry` `1.12.0` is a contract and schema library
    with no dependencies, no exporter and no `process.env` read.
  - So `PI_OFFLINE` and `PI_SKIP_VERSION_CHECK` are the only optional-traffic
    controls of `1.12.0`.
- **Other notes of the first run.**
  - The session's Go `1.27.5` cannot read the Go `1.28` build info of `agy`
    `1.6.4` with `go version -m`. The Runner read the embedded build-info
    string instead: `go1.28-20261220-RC00` for both architectures.
  - The GitHub release asset comparison for `agy` returned `502`. The
    checksums matched the design and both manifests.
  - `pi --version` from a private prefix timed out: the session npm mirror
    returned `502` for `openai`.

## Goals / Non-Goals

**Goals:**

- Move the five admitted pins in their own repositories, with the record and
  changelog entry that `release-cycles` requires. Four are maintenance
  updates. Pi moves in the `hull-quartz` change, because its gate found a
  requirement change (revision 1).
- Run every comparison that each input's own procedure provides before a pin
  moves, and stop for planning when a comparison finds a requirement change.
- Record the family check with a decision for all 42 inputs.

**Non-Goals:**

- Building the wrapper runtime images or running the runner modes in this
  session. The engine holds no base image and cannot pull one, and the
  launcher refuses the TCP engine for `--hull-build`. Both move to the
  follow-up.
- Changing a held input, `VERSION` of a kit, a reference tag,
  `tools/update-inputs.json`, or a policy revision.
- Running real-account checks. The operator runs them, as follow-up.

## Decisions

### D1. One family planning change, and a `hull-quartz` change for Pi

`release-cycles` makes an admitted pin with no requirement change a
maintenance update, with no OpenSpec change. The `bbrelay` group needs a plan
that the Runner can apply and the Verifier can verify, so this change exists
for planning only:

- it declares `skip_specs: true` and holds no delta, like
  `2026-12-24-polish-align-wrapper-specs-followups`;
- each repository gets its own maintenance record and changelog entry, as if
  the update had no change;
- the in-place spec edits follow "Pinned versions named by requirements".

The Verifier checks the Runner's commits against this change with
`openspec-verify-change` and the checks that it names, and changes nothing.
The Archiver archives it with `openspec-archive-change`. Because the change
declares `skip_specs: true`, no main spec sync applies (D11). Alternatives:

- five unplanned maintenance updates: they give the Verifier nothing to verify
  against;
- one change per repository: family-wide changes live in `hull-core`.

Revision 1: the stop gate found a requirement change in `hull-quartz`, so the
Pi update is no longer a maintenance update. The requirement belongs to the
wrapper's `container-session`, so its delta lives in the wrapper's OpenSpec
project, in `hull-quartz/openspec/changes/update-verified-pins-2026-12-27/`.
That change has the unit's name and holds every `hull-quartz` edit, its
checks and its record (D6). This change keeps `skip_specs: true`. It keeps
the update check, the stop gate, the other four updates and the workflow
after the Runner. A delta here would target `hull-core`'s own specs, which do
not hold the requirement.

### D2. Admission facts and artifacts come first

Before any edit, the Runner re-reads the admission facts by hand with a script
under `<scratch>/scripts/`, saving every response under
`<scratch>/sources/`:

- the npm version documents of `@openai/codex` `0.180.0` and
  `@earendil-works/pi-coding-agent` `1.12.0`: `time`, `dist-tags.latest` and
  `deprecated`;
- both Antigravity update manifests;
- the GitHub release Atom feeds of `google-antigravity/antigravity-cli` and
  `earendil-works/pi`;
- `channel-rust-stable.toml`;
- the AL2023 `mirror.list` of both architectures.

It then downloads every artifact under `<scratch>/downloads/` and checks it:

| Input | Artifacts | Checks |
| --- | --- | --- |
| Codex | npm tarballs of `0.179.0` and `0.180.0`: the main package and the `linux-arm64` and `linux-x64` platform versions | `dist.integrity` (SHA-512) of each version document. The main package's `optionalDependencies` name the platform versions. |
| Antigravity | `1.6.4`, both architectures; `1.6.1` `arm64` from its pinned URL | `1.6.4`: SHA-512 equal to the values under "Check inputs" and to both manifests, and each archive byte-identical to its GitHub release asset when GitHub serves it. `1.6.1`: SHA-512 equal to its pin. |
| Pi | npm tarballs of `pi-coding-agent` `1.10.0` and `1.12.0`, and of each `@earendil-works/*` package at the version it declares | `dist.integrity` of each version document |
| Rust | the eight archives above | SHA-256 equal to the table above, to the `.sha256` file published beside each archive and to `channel-rust-stable.toml` |
| AL2023 | `repodata/repomd.xml` of the new GUID, `x86_64` and `aarch64` | HTTP 200, and its `<revision>` |


When a source is refused, the Runner records it as unavailable, with its error.
A refused GitHub asset, release feed or `repomd.xml` does not stop the work,
because the check already has its fact. A checksum mismatch, a withdrawn or
deprecated candidate, or a manifest that designates another version stops the
work. So does a release published after the check whose notes fix a defect of
the candidate that affects the family's use. In each of these cases the Runner
reports `blocked`.

### D3. The stop gate

The static checks of Codex, Antigravity and Pi run on the verified artifacts,
in `<scratch>` only. The Runner finishes all three before it edits any pin.
Then, if any trigger below fires, it stops. It reports `blocked` once, naming
each finding with its log, and leaves the four wrapper and kit branches as
created. The planner then adds the delta spec and revises the tasks.

Containers run as `--network=none --read-only --cap-drop=all --user
1000:1000`, with a `0700` `tmpfs` home. No more than two containers run at
once.

**Codex `0.180.0`** (against `0.179.0`):

- Static inventory: from the `strings` of both platform binaries of each
  version, list the URL and host literals, then diff the two versions per
  architecture.
- In `localhost/docgen:1.1.0` with the `linux-arm64` binary:
  - `codex --version` prints `codex-cli 0.180.0`;
  - `codex --help` still lists `--no-daemon`, `--sandbox`, `-c` and `--yolo`,
    the flag that `HULL_JADE_YOLO` adds;
  - with the eleven protected overrides of `agent/launcher.sh`,
    `codex features list` accepts each and shows its value, and an unknown key
    fails with an error;
  - `codex sandbox --enable use_legacy_landlock -- sh -c 'touch inner'` stops
    with `requires bubblewrap`, and `inner` does not exist.
- `OPENAI_API_KEY` is still a literal of the binary.

The gate fires when:

- any of the four profile hosts (`api.openai.com`, `auth.openai.com`,
  `chatgpt.com`, `developers.openai.com`) is missing;
- the release notes or the literals show a new host that sign-in, requests or
  the documentation MCP need;
- an override, `--no-daemon`, `--sandbox` or `--yolo` is refused or
  renamed;
- the sandbox refusal no longer stops the command;
- the API key variable changes.

A new optional host, such as the Statsig hosts of `0.179.0`, stays denied by
every profile. It does not fire the gate, and the record lists it.

**Antigravity `1.6.4`** (against `1.6.1`):

- Static inventory: host literals of both `arm64` binaries, diffed, and the
  `1.6.4` `amd64` binary, which must show the same host set as `1.6.4`
  `arm64`.
- `. /toolchains/go/env.sh && go version -m` on the `1.6.4` binaries gives the
  Go version and the build settings. When the session's Go cannot read the
  binary's build info, as Go `1.27.5` cannot read the Go `1.28` format, the
  embedded build-info string gives them instead, and the log names which
  source it used (revision 1).
- These literals are still present: `tlsechgrease`,
  `AGY_CLI_DISABLE_AUTO_UPDATE`, `GEMINI_API_KEY`, `antigravity-oauth-token`
  and `dangerously-skip-permissions`.
- `agy --version` prints `1.6.4` in `localhost/docgen:1.1.0`.
- The notes of `1.6.2` to `1.6.4`.

The gate fires when:

- one of the seven `google-account` hosts or
  `generativelanguage.googleapis.com` is missing;
- the notes or the literals show a new required host, for example a new
  default Cloud Code endpoint;
- one of the five literals is missing;
- the Go version is outside the 1.28 line and `tlsechgrease` is gone.

New built-in MCP server URLs and other optional hosts stay denied. They update
`docs/antigravity.md` line 189 (D5) and do not fire the gate.

**Pi `1.12.0`** (against `1.10.0`):

- In the installed JavaScript and JSON of both versions:
  - the URL and host literals;
  - the provider ids;
  - the key variable names of `env-api-keys`.
- Compare them with the `pi` profile's 35 hosts, the 38 providers of
  `docs/providers.md`, `pi_provider_names` and `native.forwarded_env`. When
  GitHub serves them, also compare `packages/ai/src/env-api-keys.ts`,
  `packages/coding-agent/docs/providers.md` and `packages/ai/catalog/providers/`
  at both tags.
- `engines.node` of `1.12.0`.
- The controls (revision 1). Both versions are read from the extractions under
  `<scratch>/pi-extract/`, with no new download:
  - `PI_OFFLINE` and `PI_SKIP_VERSION_CHECK` are still present;
  - `PI_TELEMETRY` is still absent, and the `pi-coding-agent` changelog
    still records its removal under `[1.7.0]`;
  - the set of `PI_*` identifiers of `1.12.0` equals that of `1.10.0`, and
    the log records its count;
  - `@earendil-works/pi-telemetry` at its `1.12.0` version declares no
    dependency, and its JavaScript reads no `process.env` and names no URL
    host.
- The notes of `1.11.0` and `1.12.0`, read for a tool-approval layer and for
  changes to `--approve`, `/trust` and `~/.pi/agent/trust.json`.
- `pi --version` prints `1.12.0` from a private prefix
  (`npm install --prefix <scratch>/pi-1.12.0 --ignore-scripts --no-audit --no-fund`,
  with `PI_OFFLINE=1`). When the install is refused or times out, this check
  is recorded as unavailable.

The gate fires when:

- a provider host or a provider is added or removed;
- a key variable is added, renamed or removed;
- `engines.node` excludes Node.js 24;
- a tool-approval layer appears ("Pi has no approval layer to bypass");
- `PI_OFFLINE` or `PI_SKIP_VERSION_CHECK` is gone;
- `PI_TELEMETRY` appears again, a `PI_*` identifier is added or removed, or
  `pi-telemetry` gains a dependency, an environment read or a host.

The first run checked three controls, and fired because `PI_TELEMETRY` was
gone. Revision 1 plans that change in `hull-quartz` (D6). The two remaining
controls are the ones the `hull-quartz` delta requires.

A trust-flow change that a requirement states also fires the gate. One that
only a guide describes is a documentation edit, in D6.

**Rust `1.101.0`** has a gate of its own:

- every extraction `path` of both recipes exists in the new archives;
- `rustc/lib/rustlib/<arch>-unknown-linux-gnu/bin/rust-lld` exists;
- on `aarch64`, the session's architecture, the archives are extracted as the
  recipe lays them out, under `<native>/rust/`. There `rustc --version` and
  `cargo --version` print `1.101.0`, and `cargo build --offline` of a new crate,
  with `CARGO_BUILD_TARGET=aarch64-unknown-linux-musl` and the `rust-lld`
  linker, gives a binary that prints `Hello, world!`.

A missing path or a failed build changes the recipe structure that
`rust-toolchain` states, and fires the gate. On `x86_64`, only the members are
checked.

### D4. `hull-jade` edits

- `Containerfile` line 5: `ARG CODEX_VERSION=0.180.0`.
- `tested.cli`: `0.180.0 (static endpoint inventory diff against 0.179.0 and
  -c override check on 2026-12-27; provider hosts unchanged)`.
- `docs/network-contract.md` line 105: "static inventory rechecked with
  0.179.0 (2026-12-20)" becomes "static inventory rechecked with 0.179.0
  (2026-12-20) and 0.180.0 (2026-12-27)".
- `tests/test_network_runtime.py` line 543: "the Landlock refusal rechecked
  on 0.179.0" becomes "on 0.180.0". The line changes only if D3 confirmed the
  refusal on `0.180.0`.
- `CHANGELOG.md`, last entry of `[Unreleased]` `### Changed`: "Pin Codex
  `0.180.0`, admitted at the 2026-12-27 update check (previously `0.179.0`).
  The provider hosts, the policy revision and the protected `-c` overrides are
  unchanged."

### D5. `hull-cobalt` edits

- `Containerfile` lines 7 to 11: `AGY_VERSION=1.6.4` and the four values
  under "Check inputs".
- `tested.cli`: `1.6.4 (static inventory 2026-12-27; required hosts unchanged
  from 1.6.1)`.
- **Main spec, in place.** In `openspec/specs/agent-authentication/spec.md`:
  - lines 111, 123, 131 and 134 change `1.6.1` to `1.6.4`;
  - line 120 becomes "Static inventories of 1.6.4 and 1.6.1 and operator-run
    authenticated sessions measured them." The requirement body goes from
    497 to 496 characters.

  The `1.5.25` measurement stays in `docs/network-contract.md` and in the
  records. Keeping three versions in that sentence would exceed the
  500-character limit.
- **Versions in the other files.** A line that states what the pinned CLI
  does moves to `1.6.4`, with the Go version that D3 read where it names one.
  The embedded build info reads `go1.28-20261220-RC00`, and these lines name
  the line as "Go 1.28", as they do today. A line that records a live
  measurement keeps its versions and gains the new static one:
  - `agent/launcher.sh` line 34 and `docs/antigravity.md` line 152:
    `agy 1.6.4 (Go 1.28)` and "`agy` 1.6.4 is built with Go 1.28";
  - `docs/antigravity.md` line 171: `1.6.4`, because the telemetry host is
    still a literal;
  - `docs/antigravity.md` line 189: `1.6.4`, with the built-in MCP server URLs
    that D3 found;
  - `docs/network-contract.md` line 56: `1.6.4`;
  - `docs/network-contract.md` lines 126 and 127: "Static inventory verified
    on 1.6.4 (2026-12-27), 1.6.1 (2026-12-20) and 1.5.25 (…)";
  - `docs/network-contract.md` line 168 names both releases with their Go
    versions;
  - the heading at line 164, "measured on 1.5.3 and 1.6.1", and its anchor
    stay, because no live measurement ran.
- `CHANGELOG.md`, last entry of `[Unreleased]` `### Changed`: "Pin
  Antigravity CLI `1.6.4` from the official update manifests, admitted at the
  2026-12-27 update check (previously `1.6.1`). The provider hosts, the
  policy revision and the restricted-session `GODEBUG=tlsechgrease=0` setting
  are unchanged."

### D6. `hull-quartz` edits

Revision 1 moves every `hull-quartz` edit into the wrapper's change
`hull-quartz/openspec/changes/update-verified-pins-2026-12-27/` (D1). Its
design holds:

- D3: the pin edits that this decision held before revision 1 (`.version`,
  `agent/policies/default.json` lines 7 and 11, `docs/network-contract.md`
  line 116, `docs/providers.md` line 9, `docs/setup.md` line 31 and the pin's
  `CHANGELOG.md` entry);
- D4 and D5: dropping `PI_TELEMETRY=0` from `agent/launcher.sh`, the help,
  `AGENTS.md`, `docs/network-contract.md` and `docs/providers.md`, and the
  test edits that keep the precedence and protection checks of both
  remaining settings;
- D6: rendering `help/main.txt` with the templates that a
  `git archive hull-ref-23` export holds, never with `hull-core` `main`;
- D7 and D8: its checks, commits, changelog entries and record.

Its delta changes `container-session` "Pi session settings from the agent
part" and its "Restricted settings" scenario to `PI_OFFLINE=1` and
`PI_SKIP_VERSION_CHECK=1`. The Runner applies that change in group 6 of
`tasks.md`.

### D7. `rust-toolchain` edits

- **Both recipes.** `version` becomes `1.101.0`, and every URL, `sha256` and
  extraction `path` moves to its `1.101.0` archive. Nothing else changes.
- **Tests.** In `tests/test_build_sh.py` and `tests/build_ps1_tests.ps1`,
  every `1.100.1` becomes `1.101.0`, and the eight checksums take their new
  values.
- **`README.md`.** Its nine `1.100.1` become `1.101.0`. Every `v1.1.0`
  download link and `rust-toolchain-v1.1.0` path stays, and `VERSION` stays
  `1.1.0`.
- **Main spec, in place.** In `openspec/specs/rust-toolchain/spec.md`, its
  nine `1.100.1` become `1.101.0`. These lines include the title "Publish a
  pinned Rust 1.101.0 musl recipe" and its two scenario titles. Every length is
  unchanged, so the 486-, 481- and 466-character bodies stay under 500.
- **`CHANGELOG.md`.** A new `### Changed` section above `### Fixed` in
  `[Unreleased]`: "Rust `1.101.0` (previously `1.100.1`): `rustc`, `cargo` and
  `rust-std` for the `gnu` and `musl` targets, SHA-256 pinned for `x86_64` and
  `aarch64`. `build.sh` and `build.ps1` install `rust-1.101.0.json`."

The next kit release, which the operator starts, bumps `VERSION` and runs the
smoke tests on both architectures.

### D8. `hull-core` edits

- The GUID of `tools/mirror-validate.sh` line 98 and of `.ps1` lines 50 and
  375 becomes `1440aede52946ab4a3801f6faee38c3a0f7e631e4a475c437a9668e9dd2bda76`.
- The revision of `.sh` line 299 becomes `2023.12.20261219-${rpm_arch}`, and
  that of `.ps1` line 369 becomes `2023.12.20261219-x86_64`: the release that
  the GUID names, as the kit records it. The cache keys on the URL, and the
  URL already changes with the GUID, so keeping the old revision would only
  leave a wrong label.
- No `CHANGELOG.md` entry, because `tools/` does not ship. No tag, because no
  shared file and no inventory location changes.
- Revision 1: `docs/launcher-contract.md` lines 99 and 100 end the list of
  fixed session settings with "`PI_OFFLINE` and `PI_SKIP_VERSION_CHECK`.":

  ```text
  `AGY_CLI_DISABLE_AUTO_UPDATE`, `OPENCODE_DISABLE_AUTOUPDATE`, `PI_OFFLINE` and
  `PI_SKIP_VERSION_CHECK`.
  ```

  The line count stays the same. The "Phase 5" table at line 222 keeps its
  history. The file is a source document, not a user guide, so this edit
  needs no `CHANGELOG.md` entry under `release-cycles` "Unreleased changelog
  entries". It selects the `docs` area of `tools/test-areas.json`, which adds
  the `render` and `legacy` checks that D10 already runs. Without this edit, the
  contract would name a setting that no help text names after the
  `hull-quartz` change.

### D9. The family check record

`hull-core` `docs/validation.md` gains "Family update check (2026-12-27)" at
the top, built from the three drafts as "Recording a check" requires:

- the check time `16:20Z`, and the recheck at `16:44Z` for its 16 inputs,
  whose rows come from `github-recheck.md`;
- the inventory SHA-256 and `b3d8904f9c54`;
- the draft's tables per group, with "Excluded" completed and every "Decision"
  replaced by the decision below;
- support windows, emergencies and follow-up;
- one row per maintenance update, and one for the `hull-quartz` change:
  repository, branch, edit commits, record commit and record heading;
- the stop gate of D3: the first run, its fired `PI_TELEMETRY` trigger, and
  the revision 1 evaluation.

The record keeps no "review:" or "keep:" reading of the draft.

| Inputs | Decision | Reason or pending time |
| --- | --- | --- |
| `codex` | admit `0.180.0` | "Check inputs", D3 |
| `antigravity-cli` | admit `1.6.4` | recheck `16:44Z`; `1.6.2` and `1.6.3` superseded |
| `pi` | admit `1.12.0` | recheck `16:44Z`; `1.11.0` superseded; a planned change in `hull-quartz`, because the stop gate found `PI_TELEMETRY` gone (D1, D6) |
| `rust-stable` | admit `1.101.0` | "Check inputs", D3 |
| `mirror-validate-al2023` | admit `1440aede5294…` | admitted for the kit on 2026-12-21 |
| `claude-code` | keep `2.1.352` | `stable` designates it; `2.1.353` to `2.1.358` outside the channel |
| `opencode` | hold, candidate `2.6.7` | its review cannot run: `models.opencode.ai` and `release-assets.githubusercontent.com` return `502` on the session proxy; a separate update |
| `openspec`, `openspec-lock` | hold, candidate `2.4.2` and lock `chardet` `2.2.2` | `skills` still requires `tar@7.5.24` (watch open); operator decision pending; `chardet` `2.2.3` pending at `2026-12-28T08:27Z` |
| `ubuntu-24.04`, `ubuntu-snapshot`, `docgen-lock` | hold `541f4bc68ba6`, `20261226T000000Z`, `pygments` `2.21.1` and `rpds-py` `2026.12.2` | Ubuntu USN feed `502`; `tools/lock.sh` and the image build need pulls that the session engine refuses; snapshot `20261227T000000Z` pending at `2026-12-28T12:00Z` |
| `rocky-sample`, `rocky-9-kits` | keep | `1b05109335cb` pending at `2026-12-28T18:55Z` |
| `al2023-image` | keep | unavailable: `public.ecr.aws` `502`. A Docker Hub push at `2026-12-27T01:30Z` would be under 36 hours until `2026-12-28T13:30Z`. |
| `powershell-lint-base`, `powershell-kit-base` | keep | unavailable: MCR `502`. Candidate `14ef568e2950` seen by hand; its config blob was refused. |
| `psscriptanalyzer`, `psscriptanalyzer-kits`, `go`, `temurin-21` | keep | unavailable: `502` from `www.powershellgallery.com`, `go.dev` and `api.adoptium.net` |
| `shellcheck`, `powershell-lint`, `powershell-kit`, `cpython-3.13`, `uv-image`, `bbrelay` and the six Actions inputs | keep | nothing newer (recheck `16:44Z`) |
| `acli`, `node-runtime-base`, `proxy-python-base`, `guard-alpine`, `session-engine`, `windows-node`, `maven-3.9`, `node-24-kits`, `al2023-mirror` | keep | nothing newer |

That is 42 inputs. The locked package rows keep the draft's exclusions. Every
`openspec-lock` row is held with its OpenSpec bundle. The `docgen-lock` rows
other than `pygments` and `rpds-py` keep their pins. The other sections:

- **Support windows:** none past or within 180 days.
- **Emergencies:** the 22 `tar` `7.5.24` advisories of `openspec-lock`, which
  stay outside the family's use, with the watch still open.
- **`GHSA-rfgr-cjwv-66j6`:** this advisory moves with an admitted release, so
  it is a note, not an emergency.
- **Follow-up:** each pending time and unavailable input, with its recheck.

### D10. Verification in the session

Each run uses a prepared script under `<scratch>/scripts/`. Every script:

- writes one log under `<scratch>/logs/`;
- sets a `PATH` without `/usr/local/bin`;
- runs under `timeout 590`;
- uses a new `0700` `HULL_TEST_TMPDIR`, under `<scratch>/u-<name>/` (keep it
  short, for `AF_UNIX`).

`TMPDIR` goes under `<native>` for the wrapper modules, which avoids the
guest-cache refusal on `virtiofs`. Independent scripts may run in parallel
through subagents on a cheaper, faster model. The Runner reads every log
itself and takes figures only from logs that hold their exit line.

| Repository | Checks |
| --- | --- |
| `hull-core` | `python3 -I tools/select-tests.py main HEAD` and its `map sha256`; every item it prints: `test_mirror_validate` and `test_update_check` through `tools/parallel_tests.py`, `bash -n` and `bash tools/shellcheck.sh .`, `bash tools/powershell.sh .`, `render_docs.py --check`, `legacy-names.py`, `git diff --check main HEAD`, `parity.py check` (after revision 1, `docs/launcher-contract.md` also selects the `docs` area); `openspec validate update-verified-pins-2026-12-27 --strict`; after all five branches are edited, `python3 -I tools/update-check.py inventory` (exit 0, no gap, no differing copy) |
| `hull-jade` and `hull-cobalt` | the checklist that `propagate.py --checklist <wrapper> hull-ref-23 hull-ref-23` prints; on the host, `test_image_pins`, `test_agent_profile`, `test_network_policy`, `test_alignment`, `test_reference_copy` and `test_release_packaging`; `test_wrapper` and `test_setup_wrapper` in `localhost/docgen:1.1.0` (see below); in-memory compilation of each changed Python test file; `legacy-names.py .`; `git diff --check main HEAD`; `package_release.py --check-version`, `--output-dir` and `--verify-archives` at the edit commit (the archive excludes `docs/validation.md`) |
| `hull-cobalt` too | `openspec validate agent-authentication --type spec --strict` and `openspec validate --specs` (24 specs) |
| `hull-quartz` | the checks of design D7 of its change: the wrapper checks of the row above, the `hull-ref-23` render check, `bash -n agent/launcher.sh`, `openspec validate update-verified-pins-2026-12-27 --strict`, `openspec validate container-session --type spec --strict`, `openspec validate --specs` (23 specs) and `parity.py check` |
| `rust-toolchain` | `python3 -I -B -m unittest discover -s tests -v`, with `TMPDIR`, `HULL_TEST_TMPDIR` and `RUST_TOOLCHAIN_TEST_TMPDIR` on one private directory and `HULL_REFERENCE_DIR` as the absolute `hull-core` path; `tests/build_ps1_tests.ps1` in `localhost/powershell:1.1.0`; `bash ../hull-core/tools/powershell.sh .`; `bash -n build.sh`; ShellCheck; `./build.sh --recipe-dir` into `<scratch>` for both `--arch` values, with byte equality to the recipes; `package_kit.py --check-version`, `--check-tag v1.1.0`, `--report-smoke` and an `--output-dir` dry run with `sha256sum -c`; `openspec validate --all --strict` |
| every branch | `python3 -I .github/scripts/privacy.py check --ref refs/heads/update-verified-pins-2026-12-27` |

Setup of `localhost/docgen:1.1.0` for `test_wrapper` and `test_setup_wrapper`,
because the `aarch64` host denies `AF_UNIX`:

- `--user 1000:1000`, `--network=none`, and the checkout read-only at its
  absolute path;
- `--mount type=tmpfs,destination=/work,tmpfs-mode=0700,U=true`, with `HOME`
  and `HULL_TEST_TMPDIR` under `/work`;
- a portable Git mounted if a case needs one.

When a case fails, the same script runs on `main` in a `git worktree` under
`<native>`. A failure on both is recorded as caused by the session. A failure
only on the branch is fixed in the branch, or stops the work when D3 applies.

Unavailable in the session, with these reasons:

- ShellCheck: the pinned image is absent, unless `podman image exists` finds
  it. `bash -n` runs instead.
- The image builds, `--hull-build`, setup and qualification, and the runner
  modes that the checklist prints: there is no base image, and no pull or
  same-host Unix service.
- Real-account sessions.
- The kit smoke tests in a Hull session with the recipe registered.
- Windows PowerShell 5.1.

### D11. Branches, commits, changelog entries and records

The branch is `update-verified-pins-2026-12-27` in all five repositories.
Every commit ends with the co-author trailer.

| Repository | Edit commit | Record commit and heading |
| --- | --- | --- |
| `hull-core` | "Propose update-verified-pins-2026-12-27" (the four artifacts), "Revise update-verified-pins-2026-12-27 plan for revision 1" (the revised artifacts), "Move the mirror-validate AL2023 repository to 1440aede5294" (the two tools), then "Drop PI_TELEMETRY from the launcher contract" (`docs/launcher-contract.md`) | "Record the 2026-12-27 family update check" (`docs/validation.md` and `tasks.md`): "Family update check (2026-12-27)" |
| `hull-jade` | "Pin Codex 0.180.0" (D4 files) | "Record the Codex 0.180.0 update": "Agent CLI update (2026-12-27)" |
| `hull-cobalt` | "Pin Antigravity CLI 1.6.4" (D5 files) | "Record the Antigravity CLI 1.6.4 update": "Antigravity CLI update (2026-12-27)" |
| `hull-quartz` | the commits of design D8 of its change: "Propose update-verified-pins-2026-12-27", "Pin Pi 1.12.0" and "Drop the obsolete PI_TELEMETRY setting" | "Record update-verified-pins-2026-12-27" (`docs/validation.md` and its `tasks.md`): "Change: `update-verified-pins-2026-12-27` (2026-12-27)" |
| `rust-toolchain` | "Pin Rust 1.101.0" (D7 files) | "Record the Rust 1.101.0 update": "Rust stable update (2026-12-27)" |

The body of each pin edit commit reads "Admitted under the update admission
policy at the 2026-12-27 check." The body of "Drop PI_TELEMETRY from the
launcher contract" reads "Pi 1.7.0 removed PI_TELEMETRY; the hull-quartz
change update-verified-pins-2026-12-27 drops it from the help." Each record
goes at the top of its `docs/validation.md`, and holds:

- its admission row;
- the D2 and D3 results;
- every D10 command with its result, and each check that was unavailable,
  with its reason;
- the spec lines edited in place (`hull-cobalt` and `rust-toolchain`), or
  the delta that reaches the main spec at archive (`hull-quartz`);
- its follow-up as pending entries.

The Runner does not merge, archive, update the shared memory, delete
branches or push. The steps after its `done` report follow the `bbrelay` role
contracts:

- **Verifier.** It verifies the Runner's commits with `openspec-verify-change`
  against both changes: this one and
  `hull-quartz/openspec/changes/update-verified-pins-2026-12-27/`. It runs the
  checks of D10 and of the "Verify" steps of both `tasks.md` files. It
  changes nothing in any repository: its scratch stays outside them, and every
  working tree stays clean at the commits that the Runner's report names.
- **Archiver.** After a `pass`:
  1. On the branch in `hull-quartz`, it syncs `container-session` with
     `openspec-sync-specs` into `openspec/specs/container-session/spec.md`.
     It checks that `openspec validate container-session --type spec --strict`
     passes, archives the change with `openspec-archive-change`, and commits
     the archive on the branch as "Archive update-verified-pins-2026-12-27".
  2. On the branch in `hull-core`, it archives this change with
     `openspec-archive-change`. With `skip_specs: true`, no main spec sync
     applies. It commits the archive on the branch with the same subject.

  Then it merges the branch into the local
  `main` of `hull-jade`, `hull-cobalt`, `hull-quartz`, `rust-toolchain` and
  `hull-core` with `git merge --no-ff` and "Merge
  update-verified-pins-2026-12-27". It checks that
  `python3 -I .github/scripts/privacy.py check --ref refs/heads/main` passes
  in each, and leaves every working tree clean. It deletes no branch: the
  branch stays in all five repositories.
- **Coordinator.** It edits no repository. It checks each report, assigns the
  next role, and queues the shared memory unit below. It removes
  `.scratch/update-check-2026-12-27/`, which lies outside every repository,
  once the family record is verified and archived.
- **Shared memory.** It records the five local merges, which come after the
  Archiver's work. A separate `--planned` follow-up unit on `hull-core` updates
  it through the `bbrelay` group (Runner, Verifier, Archiver). That unit records
  the five local merge SHAs in `status.md`, and updates `open-items.md` and
  the memory `README.md`.
- **Operator.** Deleting the branches with `git branch -d` and pushing `main`
  remain explicit operator actions. No `bbrelay` role performs them.

## Risks / Trade-offs

- [The static inventory misses a host that the CLI builds at run time] → It
  matches the precedent records. Provider sessions deny any host outside the
  profile, and the real-account checks of the follow-up catch a missing
  required host.
- [The new runtime images are not built in the session] → The precedents
  built them, but this session's engine has no base and cannot pull one. D3
  runs each CLI binary offline in `localhost/docgen:1.1.0`. The host
  `--hull-build` and setup belong to the follow-up, and no product release is
  cut before they run.
- [The `README.md` on `main` names `rust-1.101.0.json` while its links still
  download `v1.1.0`, which installs `rust-1.100.1.json`] → The packager
  requires the `v1.1.0` links until `VERSION` moves. The `v1.1.0` archive
  carries its own README, and `build.sh` prints the file it installed. The
  next kit release closes the gap, and the changelog entry names the new
  version.
- [Shortening the `hull-cobalt` measurement sentence drops `1.5.25` from the
  requirement] → The network contract and the records keep the full history.
  The requirement still names two static inventories and the operator
  sessions.
- [The Coordinator's hand facts age while the work runs] → D2 re-reads them
  and stops on any change that matters to admission.
- [A gate finding after some branches are edited] → D3 runs before every pin
  edit, so a `blocked` report leaves only the planning commit and empty
  branches. This is what happened at the first run.
- [Revision 1 resumes on evidence gathered before it] → The admission facts
  and artifacts of groups 1 and 2 do not depend on the plan. The revision 1
  Pi check reads the existing extractions, and `gate.md` keeps the first
  evaluation beside the new one. Nothing is downloaded again.
- [Two changes for one unit drift apart] → The `hull-quartz` change holds
  every `hull-quartz` edit, and D6 here only points to it. The Verifier checks
  both changes, and the Archiver archives both before any merge.

## Migration Plan

1. Runner: D2 and D3, then D4 to D8, D10 and the records of D9 and D11, then
   the `done` report. After revision 1 it resumes with tasks 1.4 and 3.5, and
   applies D6 through the `hull-quartz` change.
2. Verifier: `openspec-verify-change` and the checks of both changes. It changes
   nothing in any repository, and leaves every working tree clean at the
   Runner's recorded commits (D11).
3. Archiver: on the branch in `hull-quartz`, sync `container-session`,
   archive that change and commit the archive. On the branch in `hull-core`,
   archive this change (no main spec sync, `skip_specs: true`) and commit the
   archive. Then merge the branch into the local `main` of the five
   repositories with `git merge --no-ff`, check
   `privacy.py check --ref refs/heads/main` in each, and delete no branch
   (D11).
4. Coordinator: queue the separate `--planned` shared memory unit on
   `hull-core`, which the Runner, the Verifier and the Archiver carry. Remove
   `.scratch/update-check-2026-12-27/` once the family record is verified and
   archived. The Coordinator edits no repository.
5. Operator: delete the merged branches with `git branch -d` and push `main`,
   as explicit operator actions. Then hosted CI.
6. Operator, on each host: rebuild the three wrapper images with the
   maintenance opt-in, then rerun `--hull-setup`, or `--hull-qualify` for a
   manually prepared installation.

Rollback: revert the merge in the affected repository, through a new unit
that the Coordinator queues at the operator's request. On a host, tag the
previous image before the rebuild (`localhost/<wrapper>:previous`) and start
with `HULL_<P>_IMAGE` set to it, as the wrapper guides describe.
