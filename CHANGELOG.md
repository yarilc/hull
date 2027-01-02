# Changelog

All notable changes to the `hull` monorepo are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Product test preparation now builds each selected product's runtime, session
  engine and guard toolchain with one `product-tests.py --build` command.
  Mode preflight reports all missing prerequisites before assembly and preserves
  image overrides in its preparation command. Release verification uses this
  shared preparation, records all three image identities per product and
  isolates agent preparation failures. Explicit preparation acquires absent
  exact pinned bases and preserves normal build caching and opted-in CA secrets.

### Added

- **hull-jasper**: Mistral account policy `mistral-2027-01-01-v2` adds
  `chat.mistral.ai:443` to the account profile while keeping `mistral-api`
  limited to `api.mistral.ai:443`. Refresh protected installations from the
  updated assembled tree and requalify. Advanced setup may reuse a matching
  runtime image; basic setup refreshes images by default.
- **hull-jasper**: add Mistral Vibe with pinned CPython and CLI inputs,
  separate account/API provider profiles, setup guidance, and product tests.


### Fixed

- Configure `/etc/containers/containers.conf` (`http_proxy = false`, mode
  `0644`) in `Containerfile.base` with an inline build-time check so the remote
  `podman` client inside every product runtime image does not forward session
  proxy variables into nested containers by default (callers can still opt in
  with `--http-proxy=true`, `-e`, or `--build-arg`). Changing
  `Containerfile.base` updates `build-inputs-hash`, so all eight product
  runtime images read stale once and require a rebuild and restricted-mode
  requalification via `--hull-setup` or `tools/product-tests.py --build`.
- Preserve complete responses through graceful multiplexed stream retirement,
  including fast local HTTP and dependency reads. Record transport failures
  after TLS admission on the CONNECT close row with the original endpoint or
  grant ID, byte counters and sanitized reason. Shared runtime tests now stage
  unsafe checkout paths in private native volumes and use qualification-safe
  fault injection and explicit shell entry points. Rebuild runtime images and
  refresh proxy images from the updated assembled trees (`MUX_PROTOCOL = 4`),
  then rerun restricted setup and qualification before using them together.


## [1.3.0]

### Added

- **Six agent products in the monorepo.** `products/hull-amber/`,
  `products/hull-cobalt/`, `products/hull-jade/`, `products/hull-opal/`,
  `products/hull-quartz/` and `products/hull-slate/` hold the imported product
  definitions, image fragments, hooks, guides and install files. Each product's
  own tests live under `tests/products/<name>/` and run through
  `tools/product-tests.py` in an assembled tree; `tests/test_products.py` checks
  all seven definitions statically. Per-product validation history lives under
  `docs/validation/archive/`, network profiles moved into each product guide,
  the Rovo Dev spike is maintainer tooling outside every archive, and CI and
  lint cover all seven products. Wrapper checkouts and sibling repositories were
  retired by the monorepo cutover.
- **Product definitions and packaging foundation.** `products/<name>/` defines
  each product as data, `Containerfile.base` holds the shared runtime base and
  `tools/assemble.py` assembles, checks and builds product trees.
  `docs/setup.md` is rendered from `docs/templates/setup.md.tmpl` and
  `agent/setup-notes.md`. `package_release.py --product <name|all>` packages
  assembled products with one `SHA256SUMS`, a functional payload digest and a
  multi-pair archive self-check. Every product image reads stale once; rebuild
  each under maintenance and rerun setup to requalify. Product images are built
  from their assembled trees and product guides render from their notes.
- **Audited network mode (`<P>_NETWORK=audited`).** A restricted mode available
  in `hull-core` and every agent wrapper without a provider policy or profile.
  It is confined like `mirror` (unchanged static guard run with `--mirror`,
  relay, mux v3 and trusted proxy), admits public ASCII DNS names on port 443
  only when every resolved address is public, keeps provider TLS checks and
  end-to-end encryption, refuses IP literals, other ports and undeclared plain
  HTTP with zero upstream bytes, and records every destination in the traffic
  log. Mirrors, read ACLs, tunnel grants and declared local endpoints work with
  grant and local precedence over the public rule. It applies restricted agent
  settings without reserving a provider credential. Setup offers it with an
  explicit disclosure and acknowledgement, all entries pass it unchanged, and
  qualification is mode-bound with a fixture-only `qualification.invalid:443`
  address exception. `unrestricted` is presented as the emergency fallback.
  Rerun setup to rebuild the proxy and engine images, then requalify every
  restricted installation; the guard, `MUX_PROTOCOL`, `TLS_ENFORCEMENT` and
  qualification `REVISION` are unchanged.
- **Session engine egress proxy settings.** In `mirror`, `audited` and
  `provider` sessions the private container engine receives exactly the six
  fixed loopback settings (`HTTP_PROXY`, `HTTPS_PROXY`, `http_proxy`,
  `https_proxy` = `http://127.0.0.1:18080`; `NO_PROXY`, `no_proxy` =
  `localhost,127.0.0.1,::1`) and keeps `--http-proxy=false`. `podman pull` then
  goes through the trusted proxy under the active mode's policy and is logged.
  Offline and unrestricted engines get none. `containers.conf` sets
  `http_proxy = false` so nested containers do not inherit the variables by
  default; a `--network=host` build `RUN` step reaches `127.0.0.1:18080` and
  `:18081` and can be given `--build-arg HTTPS_PROXY=http://127.0.0.1:18080`.
- **`--hull-netlog --summary`.** Groups every record of the selected log by
  kind, host and port with allowed, denied and failed counts, open tunnels,
  bytes in each direction, first and last time, reasons and IDs. Opening and
  closing `connect` records count as one allowed tunnel and closing records
  supply the bytes; unreadable rows and truncation are reported on stderr and
  `--json` prints one object per group. It supports `--session <n>` and refuses
  `--follow` or `--denied`.
- **Local egress endpoints (`--hull-local`).** Operator-declared exact
  `http://` or `https://` host or LAN services, managed globally on the host
  (`--hull-local add|list|remove|help`; the store is
  `${XDG_DATA_HOME:-~/.local/share}/hull-local/` on native Linux and
  `shared/local/` under `~/.config/hull/` on Podman Machine hosts). Endpoints
  are active in `mirror` and `provider` sessions, snapshotted per launch and
  bound as `local=<sha256>`; `offline` names them as inactive and `unrestricted`
  reads none. Plain HTTP is admitted only to declared `http://` endpoints,
  validated by the trusted proxy (8 KiB head, strict framing, stripped proxy and
  connection fields, streamed request and SSE/chunked response bodies, 32 KiB
  response-head limit) and recorded as `http` records with the endpoint ID and
  an empty path. Declared `https://` endpoints use CONNECT with end-to-end TLS,
  SNI binding for names and no-SNI ClientHello binding for IP literals;
  `TRUST_HOST_CA` is the only way to trust private certificates. Only the local
  address class is admitted; loopback, metadata and public addresses stay
  refused. `--hull-netlog --denied` explains plain-HTTP and local-endpoint
  denials. The risk disclosure appears on `add`, `list` and every session
  banner. See `docs/mirrors.md` and `docs/network-contract.md`.
- **Tunnel grants.** `--hull-acl add --tunnel <host>` stores a project grant
  that lets mirror and provider sessions open CONNECT tunnels to one DNS host
  on port 443. Each project can hold up to 64 read ACLs and up to 64 tunnel
  grants. A grant gives full access to that host. Methods, paths, bodies and
  client credentials pass through the tunnel, and the host can receive session
  data. The command prints this before it stores the grant. Special and private
  addresses stay refused, and the proxy binds the TLS server name to the
  grant's host. `list` and `remove` cover both kinds, and the traffic log names
  the grant of each tunnel. See `docs/mirrors.md`.
- **`--hull-netlog --denied`** groups the denials of a session log by kind,
  host and port. For each CONNECT to port 443 that policy refused, it prints
  the `--hull-acl add --tunnel` command without running it, and it marks
  hosts that the project's grants already hold. Other denials name the reason
  a grant cannot help.
- **`<P>_ENGINE`.** `0`, `false` or `no` starts a session without its
  container engine: no `CONTAINER_HOST` or `DOCKER_HOST`, no engine container
  and no read-only host `/sys`. A restricted session without an engine needs no
  engine qualification. Engine errors now name this setting. See
  `docs/toolchains.md`.
- **Toolchain guide row.** `docs/toolchains.md` lists the `bbrelay-toolchain`
  kit, a default toolchain that pins a bbrelay release archive from GitHub.

- **hull-quartz**: **`HULL_QUARTZ_PROVIDER` in audited mode.** `HULL_QUARTZ_PROVIDER` forwards
  the selected provider's variable set in `audited` sessions as well as
  `provider` and `unrestricted`, and `OPENAI_BASE_URL` /
  `AZURE_OPENAI_BASE_URL` now forward in `audited` and `unrestricted` modes
  (still omitted in `provider`). `offline` and `mirror` forward none.
- **hull-slate**: **`HULL_SLATE_PROVIDER` in audited mode.** `HULL_SLATE_PROVIDER` forwards
  the selected provider's variable set in `audited` sessions as well as
  `provider` and `unrestricted`, and `OPENAI_BASE_URL` now forwards in `audited`
  and `unrestricted` modes (still omitted in `provider`). `offline` and
  `mirror` forward none.

### Changed

- **Family release repository name.** The family release is published from the
  GitHub repository `hull`. Product names, archives, commands and paths keep
  their names.
- **BREAKING:** The six wrapper repositories (`hull-amber`, `hull-cobalt`,
  `hull-jade`, `hull-opal`, `hull-quartz` and `hull-slate`) no longer release
  independently. Every Hull product is downloaded from this monorepo's family
  GitHub Release as `hull-<name>-vX.Y.Z.tar.gz` and `.zip` with `SHA256SUMS`,
  and the shared components, tests and documentation live in the monorepo.
- **Build input hash covers the relay modules.** `build-inputs-hash` now also
  covers `network/revisions.py`, after the agent's own build inputs, with each
  path counted once. Every product image reads stale once; rebuild each through
  setup or `--hull-build` under maintenance.
- **Local endpoints require maintenance.** Rerun `--hull-setup` and rebuild
  the egress proxy image so its protected code includes
  `network/local_endpoints.py`, then requalify installations: the
  qualification revision is `local-enforcement-v3` with the new
  `http-forward-denied` check, and the multiplex protocol is revision 3
  (`HTTP_OPEN`, while the unchanged guard reports `GUARD_MUX = 2`).
- **ARM64 nested systemd check.** The setup guide uses the runtime test's
  ARM64 Rocky Linux fixture by default.
- **Session engine CPU budget.** The private engine gets the same CPU limit
  as the agent, with a default of 4 CPUs.
- **Session engine exec cleanup.** The private engine releases the two tasks
  held by a finished API exec session after 15 seconds instead of 300.
- **Container engine in every session.** Every session starts its private
  container engine, in every network mode and whether or not the toolchain
  library holds images, so the first image toolchain added during a session is
  available in it at once. The launch creates an empty image store when the
  library has none. Every session now waits for the engine's startup, runs
  beside the engine container with its documented hardening exceptions, and
  sees the host's `/sys` read-only. Setup's smoke session starts the engine
  too. `--hull-toolchain remove` still waits for engines that read the image
  store, which now means every open session of any Hull wrapper, and its
  message says so.
- **`<P>_TOOLCHAINS=0` keeps the engine.** **Breaking:** a session
  without the library now still has an engine, without the library's images.
  Use `<P>_ENGINE=0` for a session without an engine.
- **Mirror sessions run the CONNECT frontend.** Every mirror-enabled session
  sets `HTTP_PROXY`/`HTTPS_PROXY` (both cases) to `http://127.0.0.1:18080`
  with the loopback bypass, so a client that honors them gets a recorded
  CONNECT denial instead of a name resolution failure. In `mirror` mode only
  the project's tunnel grants are admitted. Mirror qualification now checks
  the frontend: a denied authority, then a fixture tunnel with matching and
  mismatched server names. Mirror installations requalify on their next
  launch.

- **hull-cobalt**: Pin Antigravity CLI `1.6.4` from the official update manifests, admitted at
  the 2026-12-27 update check (previously `1.6.1`). The provider hosts, the
  policy revision and the restricted-session `GODEBUG=tlsechgrease=0` setting
  are unchanged.
- **hull-jade**: Pin Codex `0.180.0`, admitted at the 2026-12-27 update check (previously
  `0.179.0`). The provider hosts, the policy revision and the protected `-c`
  overrides are unchanged.
- **hull-jade**: **Codex always runs embedded.** Unrestricted Codex sessions now also add the
  protected `--no-daemon`, as restricted sessions already did; shell mode is
  unchanged, and the sandbox override and provider overrides keep their modes.
  Existing images stay valid; restricted installations requalify once (rerun
  setup, or `--hull-qualify` for a manual installation). Files left in
  `CODEX_HOME` by an earlier background server are not removed (see
  `docs/codex.md`).
- **hull-opal**: Document the ACLI login request for unauthenticated Rovo Dev commands and
  `hull-opal --hull-version` for the wrapper version.
- **hull-quartz**: Pin Pi `1.12.0` in `.version`, admitted at the 2026-12-27 update check
  (previously `1.10.0`). It includes the fix for the moderate `semver` ReDoS
  advisory `GHSA-rfgr-cjwv-66j6`. The 35-host `pi` profile, its key variables
  and the policy revision are unchanged.
- **hull-quartz**: **Restricted Pi settings.** Offline, mirror and provider sessions no longer
  set `PI_TELEMETRY=0`. Pi `1.7.0` removed the variable with its telemetry
  reporting, so the setting had no effect. `PI_OFFLINE=1` and
  `PI_SKIP_VERSION_CHECK=1` stay protected. A `PI_TELEMETRY` value from a
  toolchain or `HULL_QUARTZ_ENV_VARS` now reaches the session.
- **hull-slate**: Pin OpenCode `2.6.5` from the official GitHub release archives, admitted at
  the 2026-12-21 update check (previously `2.4.4`). The provider hosts and the
  policy revision are unchanged. For sessions, the upstream changes include:
  - Claude models above 432k tokens of context are capped at `432,000`, and
    GPT models used with a direct OpenAI API key are capped too. Set `limit.context`
    or disable the `opencode.provider.claude-context-caps` and
    `opencode.provider.openai-context-caps` plugins to opt out.
  - Shell commands of the agent run with `TERM=dumb`, `NO_COLOR=1`, `cat` as
    pager and Git prompts and editors disabled. Inline variables override them.
  - Configuration that OpenCode Console sends for a workspace (model, default
    agent, compaction and others) applies by itself. User and project
    configuration override it.
  - The database migrates forward only. Back up `~/.local/share/opencode` first
    if you may return to an earlier version.
  - Upstream now requires SSE4.2 and POPCNT on x64 CPUs.

### Fixed

- **Large mirror metadata.** npm metadata up to 64 MiB, and PyPI and Cargo
  metadata up to 8 MiB, now pass through the mirror, so `npm install next` or
  `typescript` and `--hull-mirror verify` for `registry.npmjs.org` work. The
  mirror accepts upstream `gzip` for rewritten metadata, refuses malformed
  npm metadata (duplicate names, a byte order mark, trailing data) with
  `invalid-mirror-index`, and serializes concurrent large indexes, which wait
  for each other and can fail with `mirror-index-busy`. Installations rebuild
  the egress proxy image through setup and requalify once.
- **Login shells keep the session `PATH`.** `sh -l` and `bash -l` keep the
  default toolchains and `hull-fetch`, and the image's profile still sets
  Debian's default `PATH` when the inherited one is empty or holds a relative
  entry. Rebuild the runtime image through setup or `--hull-build` under
  maintenance to get the fix.
- **Toolchain help state roots.** The `--hull-toolchain help` output no longer
  lists `.cache/` among Schema 3 state roots, matching the state validation.
- **Kit count.** The README lists the 11 standalone toolchain kits.
- **ACL store guides.** The macOS and Windows guides say that `shared/acl/`
  holds the project's read-only web access rules and, in `tunnel/`, tunnel
  grants.
- **README command table.** The table shows `--hull-acl add --tunnel <host>`
  and the `--denied` option of `--hull-netlog`.
- **Setup guide corrections.** `docs/setup.md` gives the 1024-task rlimit
  example, the host-backed mirror library locations, and the host/guest
  storage split for the Windows and Apple Silicon Podman Machine entries.
- **Session engine in the setup guide.** `docs/setup.md` states that every
  session runs the container engine unless `<P>_ENGINE=0`, and that
  sessions on an image store not yet rebuilt start their engine without the
  library's images, instead of without an engine.
- **Nested task limits.** The engine's `containers.conf` no longer sets the
  `pids_limit` that the engine ignored. `docs/toolchains.md` states that nested
  containers have no default task limit, and how to limit one of them.
- Advanced setup correctly explains shared state for profiles without shared
  directories.
- **Image tools in the security guide.** `docs/security.md` no longer says
  that the image installs no npm package, which was false for agents
  installed with npm. It says that every npm package or agent CLI an image
  installs comes from pinned inputs, and that every session sets `EDITOR`
  and `VISUAL` to `nano`.

- **hull-amber**: **Host CA for the Claude Code install.** The image build exports
  `NODE_EXTRA_CA_CERTS=/run/secrets/build-ca` before `npm install` when the
  optional `build-ca` secret is not empty. A trusted host CA now reaches npm on
  a TLS-intercepting network, as it reaches apt. The variable lives only in
  that build step, and no bundle stays in the image.
- **hull-amber**: **Guides.**
  - `docs/network-contract.md` states that every session gets a private
    container engine unless the operator starts it with `<P>_ENGINE=0`, names
    the six agent products, and states that Host Podman delegation was removed
    in every mode: an exact `<P>_PODMAN=1` stops the launch.
  - `docs/claude.md` gains "Updating pinned image inputs", which the
    `Containerfile` now cites.
- **hull-cobalt**: **Telemetry and restricted-session disclosure.** Help and README state the
  account-mode telemetry, and README and `docs/antigravity.md` name the
  workflows that fail in restricted sessions. Help names every mode that
  forwards a listed `GEMINI_API_KEY`.
- **hull-cobalt**: **Guide corrections.** `docs/network-contract.md` states
  that every session gets a private container engine unless the operator starts
  it with `<P>_ENGINE=0`, and that Host Podman delegation was removed in every
  mode: an exact `<P>_PODMAN=1` stops the launch. `docs/setup.md` gives the
  budget defaults `6g`, `4` and `1024`. `docs/antigravity.md` separates Google
  CLI requirements from project tools and records telemetry and
  restricted-session limits.
- **hull-cobalt**: **`agy` 1.6.1 TLS GREASE ECH in restricted sessions.** Restricted sessions
  set `GODEBUG=tlsechgrease=0` so `agy` (Go 1.28) no longer sends GREASE ECH
  (`0xfe0d`) that the trusted proxy rejects with `tls-ech`. Unrestricted
  sessions keep Go's default, and proxy ECH and server-name enforcement is
  unchanged. Existing installations must refresh their protected installation
  and requalify; no runtime image rebuild is needed.
- **hull-jade**: **Guide corrections and image rebuild.** `docs/network-contract.md`
  states that Host Podman delegation was removed in every mode: an exact
  `<P>_PODMAN=1` stops the launch, and that every session gets a private
  container engine unless the operator starts it with `<P>_ENGINE=0`.
  `docs/codex.md` describes the provider profiles and the forwarding of
  `OPENAI_API_KEY`. `docs/setup.md` adds the Apple Silicon Podman Machine
  section. Installed images need `HULL_JADE_MAINTENANCE=1 ./hull-jade.sh
  --hull-build` or a setup rerun after the `Containerfile` comment change.
- **hull-jade**: **Terminal editor.** The Codex runtime image now installs `nano`, the editor
  named by `EDITOR` and `VISUAL` in every session. Git commits without `-m`
  and other editor-aware commands therefore work, and nano keeps no history.
  Existing installations rebuild with `HULL_JADE_MAINTENANCE=1` and rerun
  setup or qualification.
- **hull-opal**: **Host CA for the ACLI download.**
  - The image build mounts the optional `build-ca` secret on the ACLI
    download step.
  - curl verifies the artifact against Debian's roots plus that secret when it
    is not empty, through a temporary bundle that the step removes, and
    accepts only HTTPS redirects.
  - A trusted host CA now reaches the download on a TLS-intercepting network,
    as it reaches apt. The SHA-256 check stays, and no host CA stays in the
    image.
- **hull-opal**: **Guides.**
  - `docs/setup.md` lists the default process limit `1024` and the
    process-rlimit fallback plan line for 1024 tasks.
  - `docs/network-contract.md` states that every session gets a private
    container engine unless the operator starts it with `<P>_ENGINE=0`.
    `docs/rovo-dev.md` describes the ACLI download and `build-ca` trust, the
    product hooks, and the real-account checks of 2026-12-23.
- **hull-quartz**: **Nano history in the image.** The image now appends `unset historylog` to
  `/etc/nanorc`, as the reference image does, so nano keeps no search or
  replace history. Installed images need
  `HULL_QUARTZ_MAINTENANCE=1 ./hull-quartz.sh --hull-build` or a setup rerun.
- **hull-quartz**: **Guide corrections.** `README.md` states that the container
  is the only boundary around its tools and that restricted sessions deny named
  Unix sockets, host services and hosts outside the approved routes.
  `docs/setup.md` describes the single `pi` method and the budget defaults
  `6g`, `4` and `1024`. `docs/providers.md` names policy revision
  `pi-2026-12-07-v3`.
- **hull-quartz**: **`fd` in Pi restricted sessions.** The runtime image supplies `fd` from
  Debian `fd-find`, so restricted Pi sessions no longer warn that it is
  missing.
- **hull-slate**: **Windows forwarding list.** The Windows entry now forwards `GOOGLE_API_KEY`,
  which `HULL_SLATE_PROVIDER=google` selects. It no longer lists
  `AI_302_API_KEY`, which OpenCode does not read; 302.AI keys come from
  `hull-slate auth login`.
- **hull-slate**: **Nano history in the image.** The image now appends `unset historylog` to
  `/etc/nanorc`, as the reference image does. Installed images need
  `HULL_SLATE_MAINTENANCE=1 hull-slate --hull-build` or a setup rerun.
- **hull-slate**: **Guide corrections.** `docs/setup.md` describes the single
  `opencode` authentication method and provider profile. `docs/opencode.md`
  describes Windows forwarding and notes that container processes and engine
  inspection (`podman inspect`) can still read forwarded credentials;
  `docs/providers.md` also describes Windows forwarding.
- **hull-slate**: `hull-slate -p <prompt>`, the short form of `--prompt` since OpenCode `2.4.5`,
  gets `--standalone` also when the prompt is a single word that names a
  subcommand, such as `serve`.

## [1.2.0]

### Added

- **Storage classes.** Sessions get two native Linux guest stores. `/hull-cache`
  (`HULL_CACHE_DIR`) is a per-project cache, kept across sessions and separate
  for each project and state scope. `/hull-scratch` (`HULL_SCRATCH_DIR`) is an
  executable scratch directory removed when the session ends. Both are cleared
  when a Podman Machine is recreated. The ephemeral home moves from `tmpfs` to
  guest scratch, and `/tmp`, `/var/tmp` and `/run` are capped at 128, 64 and
  32 MiB. Exact `HULL_CORE_AGENTS_DIR=1` mounts the operator's global skills
  read-only at `/hull-home/.agents`. See `docs/security.md`.
- **Trusted mirror cache.** The dependency mirror keeps a cache across
  sessions, projects and wrappers in `~/.cache/hull/mirror/` on the guest,
  mounted only into the egress proxy. Entries are bound to the policy revision
  and the CA bundle, and mutable repository indexes stay uncached. The defaults
  are 2 GiB, 128 MiB per object, 4096 entries and 7 days. With
  `HULL_CORE_READONLY_STATE=1` an existing cache is mounted read-only. See
  `docs/mirrors.md`.
- **`--hull-cache`** shows and prunes the guest stores: `list [--json]` and
  `prune` with `--project`, `--all-projects`, `--orphaned`, `--mirror`,
  `--scratch`, `--netlog`, `--all`, `--older-than <days>` and `--dry-run`.
  It skips the caches of live sessions and never touches Podman images.
  `--hull-cache help` prints its help.

### Changed

- **Toolchain state (breaking).** A schema 3 recipe can no longer declare
  `state` below `.cache/`; only `.config/`, `.local/share/` and
  `.local/state/` remain. `--hull-toolchain check` and `add` refuse such a
  recipe. See `docs/toolchains.md`.
- Move the shared runtime base to Node.js 24.24.0 (`node:24-bookworm-slim`,
  Debian 12.15), supported until 2028-04-30 (previously Node.js 22.24.0 on
  `node:22-bookworm-slim`, supported until 2027-04-30). The image carries the
  glibc fix of DLA 4975-1. Rerun `--hull-setup` after the update, because the
  image identity changes.
- Pin the guard compiler image to Alpine Linux 3.25.1 with gcc 15.2.0-r9,
  musl-dev 1.2.6-r7 and binutils 2.45.1-r1 (previously Alpine 3.20, out of
  support since 2026-04-01, with gcc 13.2.1). Setup builds the guard again.
- Pin the egress proxy base to the 2026-12-19 rebuild of
  `python:3.11-slim-bookworm` (`239247b4474b`, Python 3.11.18), which carries
  the glibc fix of DLA 4975-1 (previously `94a8fee35252`).
- Pin the session engine to Podman 6.2.1 (`quay.io/podman/stable:v6.2.1-immutable`,
  previously 6.2.0).
- The toolchains guide points to each kit's GitHub Releases for verified
  archives, and no longer lists a nonexistent Ubuntu kit.
- **Session engine on kernel overlay (breaking for image toolchains).** The session engine and the toolchain store helper run nested containers and image builds on the kernel's overlay file system instead of fuse-overlayfs, and no longer get the FUSE device; the engine's hardening exceptions and its qualification follow. Two parallel systemd test targets ran 2.8 times faster in the measurements. An image store written by an earlier release must be rebuilt once: setup deletes it when no toolchain lists an image, and otherwise stops with the steps for macOS and Windows (recreate the machine and restore) or native Linux (remove, rerun setup, add). Until then, `--hull-toolchain add`, `restore` and `verify` refuse image toolchains, and sessions start without an engine. Nested containers started with `--userns=keep-id` take about 1.5 s longer to start. See `docs/setup.md`.
- On macOS and Windows, the guidance for an image store written by an earlier release also names the toolchains with local images, which the restore after the machine recreation cannot bring back, with their rebuild: build the image again in the new machine, for example with its kit, and add the recipe that build writes. `--hull-toolchain restore` reports a saved recipe whose local image is missing from the machine before it fetches anything, instead of failing after the download with a step that cannot work. See `docs/setup.md` and `docs/toolchains.md`.
- Documented in `docs/setup.md`, `docs/toolchains.md`, and `docs/mirrors.md` (via `docs/templates/`) that shared host stores (`hull-toolchains` and host-saved recipe snapshots, `hull-mirrors`, and `hull-acl`) are not guaranteed backward-compatible across Hull upgrades, with pre-upgrade removal and post-upgrade reload instructions using `--hull-toolchain`, `--hull-mirror`, and `--hull-acl` while preserving wrapper credentials and persistent toolchain state.
- Setup labels every session engine, egress proxy, and guard toolchain image it builds with `io.hull.product=<wrapper>` and requires a matching product label before reusing an existing image. Different wrappers on the same Podman engine therefore get distinct immutable image IDs while sharing filesystem layers on disk, so `podman ps` lists each session under its own wrapper's tags and rerunning `--hull-advanced-setup` without refresh migrates off pre-existing unlabeled shared images.
- Setup tags a reused proxy image, and an existing toolchain image that compiles the guard, with the release's `setup-<release>` tag, as it already did for the runtime and engine images. The tags of a release now name every image it uses, and a setup that does not activate its candidate removes these tags too.

### Fixed

- The setup guide's manual removal of old `setup-*` tags no longer untags images that installations still use. The proxy, engine and toolchain images are shared by every wrapper whose build inputs are identical, and setup records them by ID, which the previous steps did not check. The new commands keep every tag that a release names or whose image ID a release records, in every installation root of every wrapper on the same engine, and only print the removable tags. The guide also explains why `podman ps` can show another wrapper's tag for the egress and engine containers.

## [1.1.0]

### Changed

- Update the shared runtime base to Node.js 22.24.0, which includes security fixes.
  Rebuild the runtime image under maintenance to use the updated base.
- **OpenSpec migration (breaking).** The runtime image drops the bundled OpenSpec CLI and the session drops the automatic mount of the host's `~/.config/openspec`. Register the recipe from the [standalone OpenSpec kit](https://github.com/yarilc/openspec-toolchain) with `hull-core --hull-toolchain add <recipe.json>`. Copy the contents of your existing configuration manually into `openspec/.config/openspec/` under the toolchain state root. That root defaults to `~/.config/hull-toolchain-state/` on Linux and WSL and to `.config/hull/shared/.config/hull-toolchain-state/` under the desktop host home on macOS and Windows. See [toolchain state](docs/toolchains.md#toolchain-state) for the layouts. The runtime keeps Node.js and the change to build inputs requires an image rebuild.

- `--hull-help` prints the same common help on Linux/WSL, macOS and Windows. The macOS and Windows entries print their platform part and then the common help of the checkout or installed copy, without contacting Podman, WSL or the machine, whether the machine runs, is stopped or is missing. The option list is grouped (session options, installation, management commands, information); the environment section, setup guidance and security notes are unchanged.
- The macOS entry no longer treats a bare `--help` as wrapper help: it reaches the session command like on Linux and Windows. Use `--hull-help` for the wrapper help.
- Help text has one source: `tools/render_docs.py` renders `docs/templates/help/<topic>.txt.tmpl` into the per-wrapper files `help/*.txt`, which every entry prints unchanged and which are part of the installation inputs. `render_docs.py --check` reports stale help files.

### Added

- Project egress ACLs (`--hull-acl`) grant read-only HTTPS access to explicitly approved paths. `hull-fetch` uses those grants, and `--hull-netlog` shows the project's session traffic log.
- Toolchain state: a schema 3 recipe can declare `state`, home paths below `.config/`, `.local/share/`, `.local/state/` or `.cache/` that persist between sessions. In shared state mode each path is mounted at its native home path from a private host directory. Isolated state keeps the paths in the isolated home, and read-only state mounts the existing directories read-only. `--hull-toolchain remove` keeps the data. A state path that overlaps the wrapper's configuration, shared directories or mounts stops the launch with an error naming every conflict and its remedies.
- `--hull-toolchain check <recipe.json>` validates a recipe offline, against the state rules and the family reserved-path table `setup/family-paths.json`, without fetching anything. `add` runs the same check before fetching, prints the declared state paths, and keeps the recipe's schema and `state` in host snapshots.
- `--hull-toolchain help`, `--hull-mirror help`, `--hull-acl help` and `--hull-netlog help` (or `--help`) print the detailed help of each management command without Python, Podman, a machine or saved state. Their usage errors mention `help`.

### Fixed

- `--hull-netlog --follow` emits the selected session's final complete records exactly once, in order, even when retention moves the log between reads.
- The release packager includes the guides linked from the README and checks local paths and headings in both `.tar.gz` and `.zip` archives. Repository-only links point to the source revision of the build.

### Removed

- **Breaking for wrapper authors:** the `agent_help` launcher hook. Move its text verbatim into the static, ASCII, LF file `agent/help.txt`, delete the hook, and render `help/` with `tools/propagate.py`. `tests/test_alignment.py` fails when an agent part still defines `agent_help`. Operators see the same text as before.

## [1.0.0] - 2026-12-07

### Added

- Initial `1.0.0` release of `hull-core`, the reference offline-by-default Podman shell wrapper and source of shared components for the Hull wrapper family.
- Native Landlock ABI-3 and additive seccomp confinement (`hull-egress-guard`), local enforcement qualification (`--hull-qualify`), and read-only dependency mirror proxy (`mirror` mode via `--hull-mirror` and `.hull-mirrors.json`).
- Guided interactive setup (`--hull-setup`, `--hull-advanced-setup`) across Linux/WSL, Apple Silicon macOS (dedicated `hull` Podman Machine), and Windows (`--hull-install` / `--hull-uninstall` in `%LOCALAPPDATA%\Programs\hull-core`).
- Shared host toolchain library (`--hull-toolchain`), private session container engine (`launcher/engine/`) with nested systemd support, resource budgets, and opt-in host CA bundle trust.
- Product version file (`VERSION`) and `--hull-version` option on Linux/WSL, macOS, and Windows without starting Podman, WSL, or the Podman Machine.
- Shared GitHub Actions CI (`ci.yml`), tag-triggered release automation (`release.yml`) with deterministic `.tar.gz`/`.zip` archives, `SHA256SUMS`, and build provenance attestations, plus templated user guides (`docs/templates/`).

### Changed

- Pinned base runtime image to `docker.io/library/node:22-bookworm-slim` (Node.js 22.23.5 multi-arch) with OpenSpec CLI `2.3.0`.
