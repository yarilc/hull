# shared-test-harness Specification

## Purpose

Defines how the shared and generic tests of the monorepo find the product
under test, which profile each test reads, and which runtime cases every
product shares, so that one test suite covers the seven products.

## Requirements

### Requirement: Root suite tests the assembled reference product
The test harness SHALL take the product under test from the checkout it runs in. In a product tree, that is the tree itself. In the monorepo checkout, whose root holds no product, it SHALL assemble the reference product `hull-core` once per test process into private temporary storage and test that tree. Fixtures and test helpers SHALL come from the checkout's own `tests/`.

#### Scenario: Root run without a product copy
- **WHEN** `python3 -B tools/parallel_tests.py` runs in the monorepo checkout
- **THEN** every module that reads the product under test reads the assembled `hull-core` tree
- **AND** the run writes no file in the checkout

#### Scenario: Product test tree
- **WHEN** the same modules run in a product test tree
- **THEN** they read that tree, and nothing is assembled

#### Scenario: Definition changed
- **WHEN** `products/hull-core/agent/profile.json` changes and the root suite runs
- **THEN** the tests read the changed profile, with no synchronization command

#### Scenario: Private tree removed
- **WHEN** the test process ends
- **THEN** the assembled tree and its temporary directory no longer exist

### Requirement: Shared mechanics tests use the fixture profiles
The shared tests SHALL include agent-neutral fixture profiles and policies, one with at least two authentication methods on synthetic `.test` hosts, an approval-bypass variable and an agent-variable prefix. Tests of the shared modules SHALL use them, never the product's profile. Only the qualification gate, the session engine cases and the common runtime cases SHALL launch the product under test with its real profile.

#### Scenario: Provider mechanics in the reference
- **WHEN** the shared suite runs for `hull-core`, whose profile declares no authentication method
- **THEN** the provider policy, proxy and setup tests run against the fixture profile and pass

#### Scenario: Same result in every product
- **WHEN** the shared mechanics tests run in any product's test tree
- **THEN** the module-level tests read no value from that product's profile

#### Scenario: Tests that launch the product
- **WHEN** a test runs the product's entry for setup, the questionnaire or managed-launch admission
- **THEN** it is a generic end-to-end module, such as `tests/test_setup_wrapper.py`, that runs in the product's test tree, because products differ in mode admission

#### Scenario: Production code never loads the fixture
- **WHEN** a launcher, setup or qualification command runs outside the test suites
- **THEN** it loads only its own tree's or installation's `agent/profile.json`, and no variable or argument selects the fixture

### Requirement: Product profile checks
The shared tests SHALL check the profile and policy of the product under test: schema validity, identifier coverage, distinct variable names and, when the profile declares authentication methods, one policy profile per method with its declared hosts. A check that needs methods SHALL be skipped, with a stated reason, when the profile declares none.

#### Scenario: Reference profile without methods
- **WHEN** the profile checks run for `hull-core`
- **THEN** the schema and identifier checks pass, and the method-to-policy checks are skipped because no authentication method is declared

#### Scenario: Agent profile with a missing policy profile
- **WHEN** an agent product's profile declares a method whose policy profile is absent from its policy file
- **THEN** the profile checks in that product's test tree fail naming the method

### Requirement: Shared tests do not read product variable names
A shared test that uses a product's runtime harness SHALL obtain the values it needs without naming that product's variables, because the shared test sees only the fixture profile while the harness uses the product's own names.

#### Scenario: Guarded multiplex in an agent product
- **WHEN** the guard runner mode runs in a product test tree whose network runtime harness returns `HULL_AMBER_EGRESS_IMAGE`
- **THEN** the shared guarded-multiplex tests find the proxy image and pass, without a `KeyError`

#### Scenario: Ambiguous harness environment
- **WHEN** a harness environment contains no entry, or more than one entry, ending in `_EGRESS_IMAGE`
- **THEN** the shared test fails with a message naming the problem

### Requirement: Shared tests run the product image with its own profile
A shared test that runs a product's real image SHALL take every property of that image's layout, such as its native home, from that product's real profile, never from the fixture profile.

#### Scenario: Agent writes to its home at startup
- **WHEN** the guard runner mode runs for an agent product whose command creates directories under its native home
- **THEN** the guarded production-container test mounts that home writable and passes

#### Scenario: Reference product
- **WHEN** the same test runs for `hull-core`
- **THEN** it mounts the shell profile's home and passes

### Requirement: Provider sessions run through the fixture agent's launcher
The reference product's network runtime tests SHALL run provider sessions through the fixture installation's own launcher, after a real provider qualification gate of that installation. The session image SHALL derive from the reference runtime image and add a synthetic agent program. No test SHALL start a provider session without the launcher.

#### Scenario: Provider session in the reference
- **WHEN** the `--network` runner mode of `hull-core` runs a provider case
- **THEN** the fixture installation's launcher starts the session, its gate report for that identity exists, and no harness builds the agent container's options

#### Scenario: Gate reused within a run
- **WHEN** two provider cases of one run use the same identity
- **THEN** the gate runs once, and the second case reuses its report

### Requirement: Shared provider lifecycle cases
The reference product's network runtime tests SHALL cover the provider lifecycle that every product shares: creation recovery, signal forwarding, concurrent sessions, budgets and lifetime, and proxy cleanup. `docs/launcher-test-map.md` SHALL map each network runtime case of an agent product under `tests/products/` to the shared case that covers it, or mark it as agent-specific.

#### Scenario: Lifecycle case once for every product
- **WHEN** a provider lifecycle case uses only the shared launcher, session helper, proxy and guard with a localhost policy
- **THEN** it runs for `hull-core` with the fixture profile, and the map names the agent product cases it covers

#### Scenario: Agent-specific network case
- **WHEN** an agent product's network runtime case depends on the agent's CLI, its TUI or native sandbox, or its real policy profiles
- **THEN** the case stays in that product's `tests/products/<name>/` files, and the map lists it as agent-specific

### Requirement: Runtime test installations hold every qualified file
An installation that a runtime test builds for a qualification gate SHALL contain every path of the qualified shared code, except the guard, which it takes from the test's own guard build. A contract test SHALL fail, naming the path, when such an installation misses one.

#### Scenario: New file joins the qualified code
- **WHEN** a change adds a path to the qualified shared code
- **THEN** the runtime test installations copy it without a hand-written list change, and the contract tests pass

#### Scenario: Hand-written list misses a qualified file
- **WHEN** a runtime test installation omits `launcher/macos/guest.py`
- **THEN** its contract test fails naming `launcher/macos/guest.py`, before any gate runs

### Requirement: Shared session engine runtime cases
The session engine runtime cases SHALL be one shared set that the `tests/test_runtime.py` of every product test tree imports, so that the product's default runner mode runs them against its own image. The cases SHALL take the entry script, the variable names and the images from the product's profile, and their samples from shared pins and recipes. No product SHALL define session engine runtime cases of its own.

#### Scenario: Same cases in every product
- **WHEN** the default runner mode runs in the test tree of `hull-amber`
- **THEN** the shared cases run through `hull-amber.sh`, with the `HULL_AMBER_` variables and the `localhost/hull-amber` and `localhost/hull-amber-engine` images
- **AND** the same mode for `hull-core` runs the same cases through `hull-core.sh`

#### Scenario: Systemd sample in a product
- **WHEN** a product's systemd case runs without `HULL_TEST_SYSTEMD_SAMPLE`
- **THEN** it builds its sample offline from the shared recipe of the host's architecture

#### Scenario: Harness settings are neutral
- **WHEN** the shared cases choose their state root and samples
- **THEN** they read only `HULL_TEST_STATE_ROOT`, `HULL_TEST_ENGINE_SAMPLE`, `HULL_TEST_SYSTEMD_SAMPLE` and the variables that the product's profile names

#### Scenario: Product defines its own engine class
- **WHEN** a file under `tests/products/<name>/` defines a class named `SessionEngineTests`
- **THEN** the static product checks fail and name the file

### Requirement: Shared common runtime cases
The runtime cases of shared launcher, setup and storage behavior SHALL be one shared set, `CommonRuntimeTests`, that the `tests/test_runtime.py` of every product test tree imports, so that the product's default runner mode runs them against its own image. The cases SHALL take the entry script, the variable names, the image and every expected path from the product's profile.

#### Scenario: Same cases in every product
- **WHEN** the default runner mode runs in the test tree of `hull-amber`
- **THEN** the shared cases run through `hull-amber.sh`, with the `HULL_AMBER_` variables and the `localhost/hull-amber` image
- **AND** the same mode for `hull-core` runs the same cases through `hull-core.sh`

#### Scenario: Temporary storage follows the profile
- **WHEN** the shared temporary storage case runs for `hull-slate`, whose profile sets `native.exec_tmp`
- **THEN** it expects an executable `/tmp`, and for `hull-core` the same case expects a `noexec` `/tmp`

#### Scenario: Profile without the value a case needs
- **WHEN** a shared case checks the profile's guest cache and scratch directories, and the profile declares none
- **THEN** the case is skipped with a reason that names the missing profile value

#### Scenario: Harness settings are neutral
- **WHEN** the shared cases choose their state root and workspace root
- **THEN** they read only `HULL_RUNTIME_TESTS`, `HULL_TEST_STATE_ROOT`, `CONTAINER_HOST`, `XDG_RUNTIME_DIR` and the variables that the product's profile names

#### Scenario: Product defines its own common class
- **WHEN** a file under `tests/products/<name>/` defines a class named `CommonRuntimeTests`
- **THEN** the static product checks fail and name the file
