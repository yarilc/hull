# release-cycles Specification

## Purpose

Define how work reaches the Hull family: a continuous cycle in which `main` receives every verified piece of work, and a periodic cycle in which the seven Hull products are tagged and published as a downloadable release.

## Requirements

### Requirement: Work reaches main in the continuous cycle
Every piece of work in the monorepo or a toolchain kit SHALL reach `main` through the continuous cycle. The work is implemented and verified in the working session and merged locally, and the user pushes `main`. The work SHALL count as done only when the `verify` job passes on the pushed `main` commit that holds it. No commit SHALL be added only to record that result.

#### Scenario: Work merged but not pushed
- **WHEN** a maintenance update is merged into the monorepo's local `main` and the user has not pushed it
- **THEN** the shared memory lists it as merged and awaiting the push, not as done

#### Scenario: CI fails after the push
- **WHEN** the `verify` job fails on the pushed `main` commit that holds the work
- **THEN** a new piece of work in the continuous cycle fixes it, and its commit message names the failure and the fix

#### Scenario: CI passes after the push
- **WHEN** the `verify` job passes on the pushed `main` commit that holds the work
- **THEN** the work is done, and no commit records the CI result

### Requirement: Planned changes and maintenance updates
Work that changes the behavior a requirement states SHALL be a planned change: an OpenSpec change. Other work SHALL be a maintenance update, with no OpenSpec change. Examples are pins that the update admission policy admits, and a fix to tests, documentation or records.

#### Scenario: Agent CLI pin update
- **WHEN** the update check admits a new agent CLI release, and the pin moves with no requirement change
- **THEN** the pin moves in a maintenance update, without an OpenSpec change

#### Scenario: Pin update that changes a requirement
- **WHEN** a pin update moves the shared runtime to a new Node.js line that a requirement of `shared-runtime-base` names
- **THEN** it is a planned change whose delta updates that requirement

#### Scenario: Pin update with a new host
- **WHEN** the static inventory of a new agent CLI release finds a provider host that the policy's requirement does not list
- **THEN** the update is a planned change whose delta updates the host list

#### Scenario: New behavior
- **WHEN** work adds a launcher option
- **THEN** it is a planned change with a proposal, delta specs, a design when needed, and tasks

#### Scenario: Toolchain kit pin
- **WHEN** a kit's component pin moves under the policy, with no requirement change
- **THEN** it is a maintenance update in the kit, and the kit releases it through the `toolchain-releases` procedure

### Requirement: Pinned versions named by requirements
A requirement can name the release it pins, or the release on which it was measured. When a maintenance update moves that pin without changing the behavior the requirement states, the update SHALL change that version in the main spec in place, with no OpenSpec change. Its commit message SHALL name each spec line it changed.

#### Scenario: Measured hosts unchanged
- **WHEN** Antigravity moves from `1.5.25` to `1.6.1`, and the static inventory finds the same hosts that `agent-hull-cobalt` lists for `agy` `1.5.25`
- **THEN** the maintenance update changes `1.5.25` to `1.6.1` in those lines of the main spec, and its commit message names them

#### Scenario: Recorded image expectation
- **WHEN** a kit's base digest moves under the policy, and its `toolchain-image` spec records the digest as the current expectation
- **THEN** the kit's maintenance update changes the recorded digest in place

### Requirement: Maintenance updates are verified and recorded
A maintenance update SHALL follow the working-session rules of `change-validation`. Its commit message SHALL name its subject, each command the selector printed with its result, the checks not available in the session with their reason, and its follow-up. An update that moves pins SHALL add its admission table, and any pending follow-up, to the release record `docs/validation/vX.Y.md` of the next release.

#### Scenario: Record of a pin update
- **WHEN** a maintenance update moves an agent CLI pin in `products/hull-amber/`
- **THEN** its commit message names the update, each command with its result, the unavailable checks and the follow-up
- **AND** the next release's record holds its admission table and its pending follow-up

#### Scenario: Check unavailable in the session
- **WHEN** a runner mode cannot run in the working session
- **THEN** the commit message names it as unavailable with its reason, the next release's record lists it as pending, and the update can merge

#### Scenario: Failure caused by the update
- **WHEN** a unit test fails because of the update
- **THEN** the update does not merge until the test passes

### Requirement: Admitted pins move in batches
At each update check, the admitted pins of a repository SHALL move on one branch, with one admission table for the check and one changelog entry per input. No input SHALL need its own OpenSpec change. An input held at the check SHALL keep its pin. The admission table SHALL show the held input with its pending candidate and recheck time.

#### Scenario: Four agent CLIs at one check
- **WHEN** one check admits Claude Code, Codex, ACLI and Pi and holds OpenCode and Antigravity
- **THEN** the four product definitions move their pins on one monorepo branch with one admission table, which names the two held inputs with their recheck times

#### Scenario: Several pins of one repository
- **WHEN** one check admits three GitHub Actions and the ShellCheck image of the monorepo
- **THEN** they move on one monorepo branch, under the same admission table

### Requirement: Product releases start on the user's request
A product release SHALL start only when the user asks for it. It SHALL begin with a family update check, and the pins that check admits SHALL land in the continuous cycle before the candidate is chosen. The seven Hull products SHALL release together, under the version that the user chooses.

#### Scenario: The user asks for a release
- **WHEN** the user asks for release `1.3.0`
- **THEN** a family update check runs first, its admitted pins merge as maintenance updates, and only then is the candidate prepared

#### Scenario: Input held at the release check
- **WHEN** the release check holds an input whose candidate is too young
- **THEN** the release proceeds with the current pin, and the record names the held input

### Requirement: Release gate
A `vX.Y.Z` tag SHALL be pushed only for a candidate that passes the `verify` job on the pushed `main`, and whose `release-smoke.json` holds, for every product on both `x86_64` and `aarch64`, a passing run of the product's current functional digest. Host runner modes SHALL NOT gate the tag.

#### Scenario: Candidate with CI and smoke
- **WHEN** a candidate passes `verify` on the pushed `main` and its smoke record is valid for every product
- **THEN** the user can push its `vX.Y.Z` tag while the host runner modes are still pending

#### Scenario: Smoke missing for one architecture
- **WHEN** the smoke record lacks the `aarch64` run of `hull-amber`
- **THEN** the tag is not pushed, and the release workflow refuses it if it is

#### Scenario: Patch release with one changed product
- **WHEN** only `hull-amber`'s functional digest changed since `v1.3.0`
- **THEN** only `hull-amber` needs new smoke runs for `v1.3.1`, and the runs of the other products stay valid

### Requirement: Version checks read the pin
A wrapper test that checks the agent CLI's version SHALL read the expected version from the wrapper's pin, instead of a literal. The pin is the build argument in `products/<name>/Containerfile.agent` or the file `products/<name>/.version`. A pin update SHALL then need no test edit.

#### Scenario: Agent CLI bump
- **WHEN** a maintenance update changes only the agent CLI pin, its checksums and the policy's `tested` metadata
- **THEN** the wrapper's unit tests pass without a test edit, and the runtime tests expect the new version

#### Scenario: Mismatch cases
- **WHEN** a pin test builds a recipe whose version diverges from the policy
- **THEN** it uses a synthetic version distinct from the current pin, and the mismatch message names both
- **AND** the synthetic version may be fixed or derived from the pin

### Requirement: Host runs on the macOS Podman Machine
On the macOS Podman Machine, `tools/release-run.sh` SHALL run inside the `hull` machine, from a clone kept on the Mac in a directory that the machine shares. The procedure in `docs/release-cycles.md` SHALL copy each run's archive to the Mac before the record cites it, because anything inside the machine may be deleted at any time.

#### Scenario: Machine recreated after a run
- **WHEN** the operator recreates the `hull` machine after a release run there
- **THEN** the clone and the archive that the record cites are still on the Mac

#### Scenario: Procedure for the Mac
- **WHEN** a maintainer reads the release host runs in `docs/release-cycles.md`
- **THEN** it names the clone location, the command that runs inside the machine, the samples to pull for `arm64` and the copy of the archive to the Mac

### Requirement: Test harness runs on both release hosts
The unit tests of the monorepo and the runner modes of every product tree SHALL make no architecture, SELinux or seccomp profile assumption that fails on a release host. Default test images and fixtures SHALL follow the host's architecture, with admitted pins. `tests/run-runtime.sh` SHALL pass on the `HULL_TEST_*_SAMPLE` overrides that the tests read. No container SHALL run without SELinux labels, except the runner container of `tests/run-runtime.sh`, which holds the engine socket.

#### Scenario: Default samples on aarch64
- **WHEN** the `SessionEngineTests` of the reference product `hull-core` run on the macOS Podman Machine without sample overrides
- **THEN** the engine sample is the `arm64` Alpine child, and the systemd sample builds from the `arm64` Rocky Linux 9 UBI Init child
- **AND** an agent product's `SessionEngineTests` use the same `arm64` Alpine child

#### Scenario: Guard fixture on aarch64
- **WHEN** `test_production_filter_and_landlock_on_real_rootless_kernel` runs on `aarch64`
- **THEN** the fixture checks the guard with the `aarch64` syscall numbers
- **AND** its output reports the i386 compatibility step as not applicable

#### Scenario: Engine profile that denies AF_VSOCK
- **WHEN** `test_existing_late_sockets_and_aliases_across_bind_roots` runs on an engine whose seccomp profile denies `AF_VSOCK` sockets
- **THEN** its unguarded control passes with its three `AF_UNIX` sends and creates no `AF_VSOCK` socket
- **AND** the test then runs its guarded half

#### Scenario: Runner under SELinux
- **WHEN** `python3 -I tools/product-tests.py --product hull-core --mode wrapper` runs the tree's `tests/run-runtime.sh --wrapper` on an engine that reports SELinux enabled
- **THEN** the runner container runs with `label=disable` and reaches the engine socket
- **AND** every container that the tests start keeps its SELinux labels

#### Scenario: Engine without SELinux
- **WHEN** a product tree's `tests/run-runtime.sh` runs, through `tools/product-tests.py` or inside the assembled tree, on an engine that reports SELinux disabled
- **THEN** the runner container gets no `label` option

#### Scenario: Sample override
- **WHEN** the operator sets `HULL_TEST_SYSTEMD_SAMPLE` and runs a runner mode with `tools/product-tests.py`, or `bash tests/run-runtime.sh` inside an assembled product tree
- **THEN** the tests in the runner container use that image

#### Scenario: Report that is not reusable
- **WHEN** the `--setup-runtime` mode (`python3 -I tools/product-tests.py --product hull-core --mode setup-runtime`) runs where qualification reports are not reusable
- **THEN** the test checks that the first release's report keeps its identity, fingerprint and checks, and accepts a new measurement time

#### Scenario: Fake engine on aarch64
- **WHEN** `tests/test_setup.py` or `tests/test_session.py` runs on `aarch64`
- **THEN** the fake engine reports `arm64`, the restricted-platform rules accept it, and the expected guard filter is `native-aarch64-v1`

### Requirement: Unreleased entries in the family changelog
A merge that changes what a product ships SHALL add an entry under `## [Unreleased]` of the monorepo's `CHANGELOG.md` in the same merge: a change to its behavior, its pins, its setup or the instructions of its user guides. An entry that concerns only some products SHALL start with their names in bold, such as `**hull-amber**:`. Tests, CI, records, OpenSpec artifacts and the shared memory SHALL need no entry.

#### Scenario: Pin of one product
- **WHEN** a maintenance update moves the Codex pin of `products/hull-jade/`
- **THEN** `CHANGELOG.md` gains an entry under `## [Unreleased]` that starts with `**hull-jade**:` and names the new and the previous version

#### Scenario: Shared change
- **WHEN** a change to `launcher/core.sh` changes the behavior of every product
- **THEN** its entry names no product

#### Scenario: Test-only fix
- **WHEN** a maintenance update changes only tests
- **THEN** the changelog is unchanged

### Requirement: One candidate for the family release
A family release SHALL have one candidate, a commit of the monorepo's `main`. In it, `VERSION` SHALL hold `X.Y.Z`, the `[Unreleased]` entries SHALL move under `## [X.Y.Z]`, and an empty `## [Unreleased]` section SHALL remain above it.

#### Scenario: Candidate prepared
- **WHEN** the user asks for release `1.3.0` and the admitted pins have merged
- **THEN** one commit sets `VERSION` to `1.3.0` and moves the entries, and every assembled product reports `1.3.0`

#### Scenario: Product without changes of its own
- **WHEN** `## [1.3.0]` holds no entry that names `hull-opal`
- **THEN** `hull-opal` is still released at `1.3.0`, with the family notes

### Requirement: Release record
A product release SHALL need no OpenSpec change. Its record SHALL be a section of the monorepo's `docs/validation/vX.Y.md`, headed with the release `vX.Y.Z` and its date. The section SHALL name the update check and its admission tables, the candidate commit, the CI run, each product's smoke runs per architecture, the tag, the release URL, the published-asset check and the host runs.

#### Scenario: Family release published
- **WHEN** `Hull v1.3.0` is published and verified
- **THEN** `docs/validation/v1.3.md` names the candidate, the CI run, the smoke runs, the tag, the release URL and the output of `tools/verify-published-release.py`

#### Scenario: Patch release in the same line
- **WHEN** `v1.3.1` is published
- **THEN** its section is added to `docs/validation/v1.3.md`

#### Scenario: Publication blocked
- **WHEN** the candidate lacks a passing `verify` run
- **THEN** the record marks the release as pending with its blocker, and no tag is pushed

### Requirement: Host runs follow the release tag
After the `vX.Y.Z` tag, `tools/release-run.sh` SHALL run at that tag on the two release hosts, WSL and the macOS Podman Machine, as follow-up, for every product. The release record SHALL list each run as pending, then its result. A defect they find SHALL be fixed in the continuous cycle, and SHALL ship in a patch release when the user asks.

#### Scenario: Host runs pass
- **WHEN** the release runs pass on WSL and on the macOS Podman Machine
- **THEN** the release record holds their summaries, and the pending host follow-ups of the changes since the previous release resolve to it

#### Scenario: Host run finds a defect
- **WHEN** a host run fails because of shared code after `v1.3.0` is published
- **THEN** a planned change or a maintenance update fixes it on `main`, and `v1.3.1` ships it when the user asks

#### Scenario: No release run on the native Linux host
- **WHEN** `v1.3.0` is published
- **THEN** its record lists a pending release run for WSL and one for the macOS Podman Machine, and none for the native Linux host
- **AND** the native Linux host keeps its documentation and its support

### Requirement: The cycles are documented in the monorepo
`docs/release-cycles.md` SHALL describe both cycles and the two kinds of work, the changelog rule, the release steps with the smoke helpers, the gate, the record and the host runs. The "Change workflow and validation environments" section of the monorepo's `AGENTS.md` SHALL point to it.

#### Scenario: Agent decides the kind of work
- **WHEN** an agent must decide whether a pin update needs an OpenSpec change
- **THEN** `AGENTS.md` points it to `docs/release-cycles.md`, which answers the question

#### Scenario: Maintainer prepares a release
- **WHEN** a maintainer reads the release steps
- **THEN** they name the update check, the candidate commit, `--report-smoke`, the smoke helpers, the tag, `tools/verify-published-release.py` and the release record
