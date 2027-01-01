# Repository Guidelines

## Family workspace

<!-- family-workspace:start -->
The Hull repositories are developed as sibling checkouts in one workspace:
`hull`, the monorepo whose reference product is `hull-core`, and the eleven
toolchain kits. Checkouts of the six retired wrapper repositories may remain
beside them and receive no family work. The workspace root is not a Git
repository: nothing kept there is versioned or safe from cleanup.

- Family-wide OpenSpec changes and specs live in `hull/openspec/`, even
  when a change touches every kit. The root `openspec/` only points there.
- Artifacts with historical or shared value that cannot be a spec or change of
  `hull` go to `hull/openspec/workspace-history/`, through a `hull` commit.
- Shared agent memory lives in `hull/openspec/workspace-history/memory/`.
  Read its `README.md` when a session starts. Record there, through a
  `hull` commit, what later sessions need and no repository records.
  Agents keep no harness-private memory. Keep every instruction and note
  for agents in `AGENTS.md` or in the shared memory.
- Pinned upstream inputs (agent CLIs, images, kit components, locked
  packages, GitHub Actions) change only to a release that the update
  admission policy admits: see "Updating pinned upstream inputs" in
  `hull/docs/propagation.md`.
- Session scratch (logs, check scripts, test temporary directories, disposable
  clones) goes under `.scratch/<topic>/` in the workspace root, never in a
  repository or in a new directory at the root, and is removed once its
  results are recorded.
- An agent that delegates checks to subagents gives each one a prepared script
  with its own scratch directory and log, and checks every report against its
  log.
- Write documentation in English, and talk with the user in Italian.
- On a pushing clone, explicitly enable the reviewed privacy hooks with
  `python3 -I .github/scripts/privacy.py hooks install`. If hooks are absent
  or use a custom path, run `python3 -I .github/scripts/privacy.py check --ref <ref>`
  for every proposed branch and tag. See `hull/docs/propagation.md` for
  activation, updates and manual integration.
- Commit and merge locally; push only when the user asks.
<!-- family-workspace:end -->

## Project Structure & Module Organization

This repository, `hull`, is the Hull monorepo. It assembles eight products from shared
code and product definitions:

- `products/<name>/` holds each product definition as data: the reference
  product `hull-core` and the seven agent products `hull-amber`, `hull-cobalt`,
  `hull-jade`, `hull-opal`, `hull-quartz`, `hull-slate` and `hull-jasper`. Each definition
  carries `agent/profile.json`, `agent/policies/default.json`,
  `agent/help.txt`, `Containerfile.agent`, optional `agent/readme-notes.md`,
  `agent/setup-notes.md`, `agent/hooks.sh`, product `docs/` guides and any
  `install.files`. Agent hooks go in `agent/hooks.sh`; agent-only image steps
  go in `Containerfile.agent`. Profile fields, policies, help text and guides
  live only under the product definition.
- `entry/hull.sh` and `entry/hull.ps1` are the shared thin entries. Assembly
  writes them into each product tree as `<name>.sh` and `<name>.ps1`.
- `launcher/`, `network/`, `setup/`, `tests/` (except `tests/products/`),
  `.github/` and `docs/templates/` hold the shared code and tests. The shared
  launcher is `launcher/core.sh`; the Windows shim is
  `launcher/windows/core.ps1`; the macOS entry and guest are under
  `launcher/macos/`; the session container engine is `launcher/engine/`.
- `tests/products/<name>/` holds one product's own cases (for example
  `test_runtime_agent.py` and `test_network_runtime_agent.py`). They run only
  in that product's assembled test tree through `tools/product-tests.py`, not
  in the monorepo default unit discovery.
- `Containerfile.base` is the shared product-neutral image base. Each product's
  `Containerfile.agent` fragment is composed with it during assembly. Product
  images are built from assembled product trees, never from a root copy.
- `tools/` holds the monorepo commands: `assemble.py`, `product-tests.py`,
  `select-tests.py` and `areas.py`, `parallel_tests.py`, `render_docs.py`,
  `release-run.sh`, `smoke-candidate.sh` and `.ps1`, the mirror and Windows
  validators, `verify-published-release.py`, `update-check.py` with
  `update-inputs.json`, `legacy-names.py` and `parity.py`.
- `docs/templates/` holds the README, setup, help and guide templates;
  `tools/render_docs.py` renders every product's documents in memory or into an
  assembled tree. `docs/` also holds the network and launcher contracts, the
  propagation and release guides, the Rovo Dev spike and the validation
  records.
- `docs/validation/README.md` states the record policy and indexes
  `docs/validation/vX.Y.md` release records and `docs/validation/archive/`
  history. These records are maintainer material, excluded from product
  archives.
- `openspec/` holds the OpenSpec project: `specs/` for durable capabilities,
  `changes/` for in-flight changes and archives, and `workspace-history/` for
  versioned family history and shared agent memory. The root workspace
  `openspec/` only points here.
- `toolchain-kit/` holds the shared files propagated to the eleven toolchain
  kits (`kit-ref-N`). `tools/propagate_kit.py` covers their packaging contract.
- `tests/fixtures/` holds agent-neutral fixture profiles (`agent/`,
  `shell-agent/`) and product fixture definitions used by shared tests.

## Shared and product-specific files

`network/`, `setup/`, `launcher/`, the entry scripts and the shared tests
listed in `tests/test_alignment.py` are shared by every product tree. Never add
an agent identifier (any product profile's `identifiers`) to them. Read
agent-specific values from the profile, or pass them from host code to
in-container helpers. In-container paths are neutral: `/opt/hull-egress`,
`/run/hull-egress`, `/tmp/hull-runtime` and `hull-egress-guard`.

These stay per product under `products/<name>/`:

- `agent/profile.json` is the single source of product values used by shared
  code: name, display name, wrapper, variable prefix, label namespace,
  identifiers, images, install metadata and the native home, command,
  configuration variable and directories. The reference profile declares no
  authentication method and no approval-bypass variable, so provider mode is
  unavailable for `hull-core`.
- `agent/policies/default.json` holds the default provider policy profiles and
  test evidence; `agent/help.txt`, `agent/readme-notes.md`,
  `agent/setup-notes.md`, `agent/hooks.sh`, `docs/` guides and
  `Containerfile.agent` complete the definition.
- Generated files such as `agent/launcher.sh`, `help/*.txt`, `docs/setup.md`
  and the guides exist only in an assembled product tree. Do not commit them at
  the monorepo root.

`tests/test_alignment.py` enforces the literal scan of shared files and
profile/launcher consistency. `tools/legacy-names.py` reports pre-rename names
in current-state files; history under `openspec/changes/`,
`openspec/workspace-history/` and `docs/validation/` is skipped, as are
released changelog sections.

`docs/network-contract.md` defines the shared network contract;
`docs/launcher-contract.md` and `docs/launcher-test-map.md` record the shared
launcher and its cases; product-specific network profiles live in
`products/<name>/docs/`.

## Build, Test, and Development Commands

Run these commands from the monorepo root:

```bash
python3 -I tools/assemble.py list        # list the eight product definitions
python3 -I tools/assemble.py check       # validate every definition in memory
python3 -I tools/assemble.py build hull-core --output /tmp/hull-build
python3 -I tools/product-tests.py --product all
python3 -I tools/product-tests.py --product hull-jade --mode wrapper
python3 -I tools/product-tests.py --product hull-amber --prepare /tmp/tree
python3 -I tools/select-tests.py         # checks for the working tree's changes
python3 -B tools/parallel_tests.py       # host unit tests, four workers
python3 -I tools/render_docs.py --check  # render every product in memory
python3 -I tools/legacy-names.py .
python3 -I tools/update-check.py inventory
bash tools/shellcheck.sh .               # ShellCheck at warning level
bash tools/powershell.sh .               # PSScriptAnalyzer and shim tests
python3 -I tools/parity.py check block   # family workspace block and CLAUDE.md
git diff --check                         # whitespace errors
```

Assemble a product into an empty destination to run it, its setup or its
guides. Never create a product copy at the monorepo root; `assemble.py check`
refuses root product paths. Runner modes run only in a product tree through
`tools/product-tests.py --product <name> --mode <mode>`; `tests/run-runtime.sh`
refuses the monorepo root.

Every tracked `*.sh` file passes `tools/shellcheck.sh` (pinned ShellCheck,
warning level). Suppress only narrowly with a reason. Every tracked `*.ps1`
file passes `tools/powershell.sh` (pinned PSScriptAnalyzer, warning level),
which also runs the shim tests `tests/windows/shim_tests.ps1` and the smoke
helper tests `tests/windows/smoke_candidate_tests.ps1` against stubs. The thin
entries, launcher scripts and shims stay ASCII and LF and run on Windows
PowerShell 5.1 and PowerShell 7; Windows PowerShell 5.1 itself is validated on
a Windows host as follow-up after closure.

Configured launches require host Podman and its launch engine must verify as
Linux and rootless. Unrestricted local use requires no API socket; explicit
same-host Unix `CONTAINER_HOST` use verifies that launch service, which never
reaches the session. Reject named connections and TCP/SSH contexts. Host Podman
delegation was removed: an exact `<P>_PODMAN=1` stops every launch with
migration guidance before any engine query. Container-based tests use the
session container engine instead: a private rootless engine started with every
session unless `<P>_ENGINE=0` (`launcher/engine/`). Never mount a host Podman
socket into a session or into the engine.

Setup is the mandatory first step for restricted use. An unset or empty
`<P>_NETWORK` selects the profile default (`offline` for the reference,
`provider` for a profile with authentication methods); `unrestricted` must be
explicit. An offline launch without a protected installation must stop with
setup guidance before engine queries or state creation. Help, setup and
standalone fixed qualification retain their dedicated checks. Qualification
never admits a supplied command. Maintenance consent does not select a runtime
mode. Restricted sessions must use the static ABI-3 Landlock/additive-seccomp
bootstrap before any application code; keep fail-closed per-session checks.
Never restore the superseded IP-only path.

Restricted modes require a verified same-host Unix launch service with
rootless Netavark/Podman >= 4.9, host Python 3, and protected installed code
outside all session-writable mounts. The `mirror` and `audited` modes require
a private native host-path runtime directory and an immutable egress image
ID/digest; `provider` mode also requires a protected versioned policy/profile.
Shared tests exercise provider mode with the fixture profile. Never silently
broaden support or fall back to unrestricted networking. Exact maintenance opt-in is separate from runtime policy and does
not constrain host image pulls or build RUN traffic. Native Linux and WSL2
x86_64 and Apple Silicon Podman Machine Linux aarch64 require a matching guard,
usable Landlock ABI >= 3 and current protected local enforcement qualification.
Exact kernel/server pins and upper bounds are not admission rules. Preserve
active SELinux/AppArmor without guaranteeing their compatibility. Never disable
policy or accept an unavailable required control. Keep shared platform rules in
protected code and validate qualification reports against current
boot, engine/backend/security, code/images, policy/profile, CA and hardening.
Unobservable active LSM identity requires requalification each launch.
Distinguish locally-qualified installations from exact release-measured
evidence; no exhaustive distribution matrix is required or implied.

## Coding Style & Naming Conventions

Use Bash with `set -Eeuo pipefail`, quote variables, and prefer explicit arrays
for commands with user-controlled arguments. Keep functions small and fail with
actionable messages. Use four-space indentation within Bash blocks,
lower-case `snake_case` for local variables, and upper-case names for
environment/configuration variables. Keep shared code neutral: product names,
agent identifiers and product-specific paths belong only in definitions or
product-specific files. Write documentation, code comments, help text and
user-facing messages in English. Keep Python modules compatible with Python
3.9.

## Change workflow and validation environments

Validate and close work in the session where it is developed, whether it is a
planned change or a maintenance update. Checks on other hosts, a real
installation or with the operator belong to the follow-up after closure.

- **Two cycles:** the continuous cycle takes planned changes and maintenance
  updates to `main`. The periodic cycle publishes a product release when the
  user asks. Use `docs/release-cycles.md` to choose the kind of work and follow
  the steps for each cycle.
- **Before the change starts:** while exploring, proposing or designing, a
  spike may run on another environment to answer one specific question. The
  design records the question, the environment, the command and the result.
  A spike is never a task.
- **During the change:** run every check the session supports. A check the
  session cannot run, or one that fails because of the session's environment,
  is recorded with its reason in the change's `verification.md`; a maintenance
  update states it in its commit message. It moves to the follow-up and does
  not block closure. A failure caused by the change is fixed in the change.
  Never ask for another environment within a change.
- **Choosing the checks:** run `python3 -I tools/select-tests.py` and keep its
  output with the `map sha256` and one result per command in
  `verification.md` in the change directory. The record policy is in
  `docs/validation/README.md`; a change writes no prose record under
  `docs/validation/`.
- **Parallel checks:** an agent that can start subagents runs independent
  checks in parallel on a faster model: separate runner modes, unit runs in
  different images, log summaries. Give each subagent a prepared script with
  its own scratch directory and log, and check every report against its log
  before recording it. The record names the checks that shared an engine. A
  check that failed because of another suite on the same engine runs again
  alone, and the record names both results. An agent without subagents runs the
  checks itself, in parallel processes where the tools allow.
- **Test storage in a session:** `$HOME`, `/tmp` and `/var/tmp` are `noexec`
  there. Point `HULL_TEST_TMPDIR` at a new private `0700` directory under
  `.scratch/<topic>/` on the workspace mount, and remove it afterwards, or
  tests with stubs fail for the session's reasons. `/hull-scratch`
  (`HULL_SCRATCH_DIR`) is executable native guest storage: on `drvfs`
  workspaces and for Git-clone tests on macOS `virtiofs`, use a new private
  `0700` directory under `/hull-scratch/<topic>/` instead, and remove it
  afterwards.
- **No conflicting guideline:** do not add a line that asks for another
  environment within a change. Put Windows PowerShell 5.1 checks, sessions
  opened on other hosts and operator checks with real accounts in the
  follow-up after closure.
- **After closure:** runs on other environments are follow-up verification:
  the release host runs on WSL and on the macOS Podman Machine,
  `tools/windows-validate.ps1` on Windows PowerShell 5.1, sessions opened on
  another host, and operator checks with real accounts. `tasks.md` lists them
  as plain bullets under "Follow-up after closure", never as checkboxes. The
  next release record under `docs/validation/` lists them as pending, then
  their results. Host runs use `tools/release-run.sh vX.Y.Z` once per product
  release, after its `vX.Y.Z` tag; mirror validation uses a product tree or
  `tools/mirror-validate.sh --product <name>`. Fix a defect from these runs
  through the continuous cycle; it ships in a patch release when the user
  asks.

`CLAUDE.md` imports this file for Claude Code and holds nothing else: edit
only `AGENTS.md`.

## Testing Guidelines

A change runs what `python3 -I tools/select-tests.py` prints for its files:
the unit modules, lint, checks, runner modes and manual steps that
`tools/test-areas.json` assigns to them, resolved through Python imports. A
file the map does not cover selects everything, and `tests/test_areas.py`
fails until the map covers it. Before a tag,
`python3 -I tools/select-tests.py --tag <previous tag>` prints the modes in
full; `--full` prints everything, for a release. Runner modes and `--checklist`
use product trees: the reference keeps its mode names, each agent product's
entries are `<product>-<mode>`, and every mode runs through
`tools/product-tests.py --product <product> --mode <mode>`.

Run the host unit tests with `python3 -B tools/parallel_tests.py`: every
module except `tests/products/`, in up to four worker processes, with the
slowest tests listed. Name modules, for example
`python3 -B tools/parallel_tests.py test_launcher test_wrapper`, or select
tests with `-k`. The shared launcher cases are grouped by contract phase, so
`python3 -B tools/parallel_tests.py -k LauncherShutdown test_launcher` runs
phase 7 only. Product host suites run assembled product trees with
`python3 -I tools/product-tests.py --product <name|all>`; a product's runner
mode uses its own image and stops with the `--hull-build` command when the
image is missing. Product cases stay under `tests/products/<name>/` and are
copied into that product's test tree.

Also run `bash -n` on changed shell scripts and `git diff --check`.
`test_image_pins.py` and the product checks verify that image inputs stay
pinned, no image installs an OpenSpec CLI, and inputs change only through the
maintenance procedures in `products/<name>/docs/` and
`docs/propagation.md#updating-pinned-upstream-inputs`. Every product container
drops capabilities and receives memory/CPU/process budgets in all modes; never
add a capability, and never drop a budget the engine can enforce to make a tool
work. A budget whose cgroup v2 controller the rootless engine does not delegate
(`Host.CgroupControllers`) is omitted, announced and bound into the
qualification identity; never require host changes to delegate it. Reported
controllers count as delegated only with the `systemd` cgroup manager
(`Host.CgroupManager`): a rootless `cgroupfs` engine reports controllers but
applies no limits, so it delegates none (`delegated()` in
`network/agent_budgets.py`, mirrored in `launcher/core.sh`). The process
budget alone falls back to a soft and hard process rlimit when the engine
kernel (`Host.Kernel`) is Linux 5.14 or later, which counts it per user
namespace; the mechanism (`cgroup`, `rlimit` or `none`) is one rule in
`network/agent_budgets.py` and `launcher/core.sh`, verified and qualified like
a cgroup budget. Each container's first process sets that limit: a fixed
`/bin/sh` step for the agent and the proxy, the startup program for the engine.
Never use `--ulimit nproc`: the engine applies it before it creates the
container's user namespace, so the kernel counts every container of the user
against it. Tests use synthetic HOME/configuration and fake Podman on
executable native temporary storage; `HULL_TEST_TMPDIR` overrides the
temporary directory. No real credentials or remote Git repositories belong in
tests.

With a built product image and a rootless engine, run the product modes with
`python3 -I tools/product-tests.py --product <name> --mode <mode>`, or inside a
product tree `HULL_RUNTIME_TESTS=1 python3 -m unittest discover -s tests -p
test_runtime.py -v` and `bash tests/run-runtime.sh`. The runner uses disposable
native state and same-host Unix service access. Verify both state modes,
privacy failures, escaped symlinks, the leftover delegation refusal,
shell/build/worktree composition, the session container engine and its
containment in both state modes, engine errors, argument/stdin forwarding, name
races, exit codes, signals and owned cleanup. Record runtime and internal
sandbox checks as passed, failed, or unavailable with versions. Where no
terminal attaches to a `--read-only` container through the runner's Podman
client, the guarded terminal tests skip with the engine's error
(`tests/guard_terminal_probe.py`); record them as unavailable there.

Run `python3 -I tools/product-tests.py --product hull-core --mode
network-feasibility`, `--mode network-policy`, `--mode guard`, `--mode
qualification` and `--mode network` for the isolated topology, trusted
policy/proxy tests, guard and production acceptance. Use disposable native
storage with protected ancestors for policy path tests; do not weaken path
checks for `/tmp`, `/hull-home`, or `/mnt/d` permissions. Provider sessions run
through the fixture agent's own launcher (`fixture-agent.sh`) from a protected
fixture installation, after a real provider gate of that installation, with a
test image that adds a synthetic `fixture` program to the runtime image. These
cases cover the provider lifecycle every product shares;
`docs/launcher-test-map.md` maps the agent product cases under
`tests/products/<name>/` to them. Authenticated checks belong to operator
follow-up. Installations the runtime tests build copy every path of the
qualified shared code (`SHARED_CODE`), never a hand-written list.

The `guard` runner mode (`python3 -I tools/product-tests.py --product <name>
--mode guard`, or `bash tests/run-runtime.sh --guard` inside an assembled tree)
builds and tests the static native bootstrap using a prepared immutable
toolchain image; see `network/README.md`. Link-time syscall mocks are
component instrumentation only and must never enter a shipped guard. The
recorded initial measured target is WSL 6.6.87.2 x86_64 with usable ABI 3;
other eligible installations pass their own local gate. The guard adds a
restrictive in-process seccomp filter while preserving the standard OCI profile
and SELinux policy. Existing connected pairs may have private inert names, but
cannot listen, retarget or publish in host binds. Production guard checks and
mocked component checks are separate. Preserve per-launch enforcement even with
a matching qualification report.

The `setup` and `setup-runtime` runner modes (`tools/product-tests.py --mode`,
or `tests/run-runtime.sh --setup` and `--setup-runtime` inside an assembled
tree) cover synthetic setup/PTY checks and opt-in real rootless installation
checks. They must not enable real user services, read real credentials or send
model requests. Record real systemd
activation/login as unavailable unless explicitly exercised. Keep help
independent of setup preferences, strict declarative JSON outside all writable
mounts, exact maintenance consent and last-working-release rollback.

Changes to host CA handling verify both modes: with `<P>_TRUST_HOST_CA` unset,
no CA mount or CA variables are present; with it set to `1`, the bundle is
mounted read-only at `/hull-home/ca/bundle.pem` and the four CA variables point
at it.

Without Podman, stub `podman` on `PATH` and run a copy of the script to check
the assembled arguments and validation errors. `/tmp` may be mounted `noexec`,
so put stubs in a non-`noexec` directory and remove them afterwards.

## Commit & Pull Request Guidelines

Use concise imperative commit subjects, for example `Add Podman socket
validation`. Keep each commit focused. Before each commit run
`python3 -I -B .github/scripts/privacy.py staged`; on a pushing clone follow
`docs/propagation.md#publication-privacy` for identity, hooks and `check --ref`.
Pull requests should explain behavior changes, list verification commands,
call out security or mount changes, and update documentation when usage
changes.

## Security & Configuration

Treat the reference shell's configuration directory (`~/.config/hull-core`,
which holds the Bash history), each agent product's configuration directory as
its profile declares it, and the launch service as sensitive. Do not copy
credentials into an image, broaden mounts unnecessarily, or add `--privileged`. Preserve the host
workspace's absolute path so containers launched by the host Podman service
can resolve child bind mounts correctly. A configuration directory is
intentionally writable because it holds session history.

Never expose the host Podman API socket to a session. The session container
engine shares the session's network namespace, mounts only the workspace and
the library's read-only image store, holds no secrets, and keeps only its
documented hardening exceptions; never widen them to make a nested tool work.
Only the startup step that delegates the engine's own cgroup subtree runs as
root of the engine's user namespace; the launcher's commands in the engine run
as its `podman` user.

Host CA trust is opt-in. Mount only the selected CA bundle file, read-only, at
`/hull-home/ca/bundle.pem`. Never mount the host certificate directory
(`/etc/ssl/certs/`), and never make it writable from the container.

Keep each product's configuration directory and `shared_dirs` as declared in
its profile; a nonempty `<P>_STATE_DIR` selects an isolated writable home and
conflicts with a nonempty host config directory. Create private state, validate
ownership/access/modes, and reject isolated configuration paths escaping that
home. Do not recursively repair permissions or import credentials. Keep
`noexec` tmpfs and standard seccomp/SELinux policy; do not automatically relabel
host binds or add privileges to make an internal sandbox work. On SELinux
engines, launches label only the copies and directories they create, and setup
labels the product-owned state directories and toolchain library with consent.
Operator workspaces are never relabeled. SELinux and AppArmor enforcement
remain untested for the tools in the toolchain library. Product containers keep
automatic read-only tmpfs provisioning only so a terminal can attach. The
engine provides `/dev` and its `devpts`; do not mount either explicitly,
because an explicit `devpts` gets `ptmxmode=000` and no pseudo-terminal can be
opened. Override `/dev/shm` with an empty read-only tmpfs, and add no other
writable provisioned path.

Toolchain state never overlaps product paths: a state path must not equal,
contain or lie inside `.config/hull-*`, `.agents`, `.cache`, `.npm`, the running
product's configuration directory, `shared_dirs`, `cache_dirs`, `scratch_dirs`
or `agent_mounts` destinations, a path of the family table, or another
toolchain's state. `--hull-toolchain check` and `add` refuse such a recipe, and
a conflict found at launch stops the session before any state directory is
created; never skip the mount or narrow the check to let a session start. State
lives only below `.config/`, `.local/share/` or `.local/state/`, in private host
directories, and `remove` keeps it. `setup/family-paths.json` is the one shared
file that names products and their paths; the literal scan skips it by name,
and `tests/test_products.py` compares it with every product definition under
`products/`.

Provider tunnels require trusted-proxy initial TLS 1.2/1.3 ClientHello
inspection and exact normalized SNI/CONNECT binding before forwarding client
bytes. After a TLS 1.3 HelloRetryRequest the retried ClientHello is bound the
same way; client bytes stay held until the upstream's first handshake message
is classified. TLS 1.2 renegotiation is encrypted and remains an accepted,
documented limitation. Reject missing/malformed/mismatched SNI, non-TLS, ECH
including GREASE, limits and absolute timeouts without unchecked fallback.
Require `tls-clienthello-sni-v2` (defined once in `network/revisions.py`) in
protected manifest/readiness identities; old images must fail before agent
execution. Preserve end-to-end certificate validation. This does not prove
exclusive provider application access: encrypted HTTP Host, shared services
and provider forwarding remain opaque, and allowed services can receive data.
Run parser and proxy suites (`test_tls_client_hello.py`, `test_tls_proxy.py`),
then controlled shared-address TLS acceptance through the production guard,
relay and proxy. Record zero-byte rejection, positive controls, both profile
inventories and actual target/environment evidence separately from
historical/authenticated results. Include parser inputs in protected setup
releases and image builds.
