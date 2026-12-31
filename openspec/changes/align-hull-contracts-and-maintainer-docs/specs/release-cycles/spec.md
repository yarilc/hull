## MODIFIED Requirements

### Requirement: Pinned versions named by requirements
A requirement can name the release it pins, or the release on which it was measured. When a maintenance update moves that pin without changing the behavior the requirement states, the update SHALL change that version in the main spec in place, with no OpenSpec change. Its commit message SHALL name each spec line it changed.

#### Scenario: Measured hosts unchanged
- **WHEN** Antigravity moves from `1.5.25` to `1.6.1`, and the static inventory finds the same hosts that `agent-hull-cobalt` lists for `agy` `1.5.25`
- **THEN** the maintenance update changes `1.5.25` to `1.6.1` in those lines of the main spec, and its commit message names them

#### Scenario: Recorded image expectation
- **WHEN** a kit's base digest moves under the policy, and its `toolchain-image` spec records the digest as the current expectation
- **THEN** the kit's maintenance update changes the recorded digest in place

### Requirement: Version checks read the pin
A wrapper test that checks the agent CLI's version SHALL read the expected version from the wrapper's pin, instead of a literal. The pin is the build argument in `products/<name>/Containerfile.agent` or the file `products/<name>/.version`. A pin update SHALL then need no test edit.

#### Scenario: Agent CLI bump
- **WHEN** a maintenance update changes only the agent CLI pin, its checksums and the policy's `tested` metadata
- **THEN** the wrapper's unit tests pass without a test edit, and the runtime tests expect the new version

#### Scenario: Mismatch cases
- **WHEN** a pin test builds a recipe whose version diverges from the policy
- **THEN** it uses a synthetic version distinct from the current pin, and the mismatch message names both
- **AND** the synthetic version may be fixed or derived from the pin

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
