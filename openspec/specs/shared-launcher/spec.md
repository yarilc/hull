# shared-launcher Specification

## Purpose
Defines how every wrapper's launcher is built from one shared Bash core and a small agent part, so launcher behavior is specified, fixed and tested once for all wrappers.

## Requirements

### Requirement: One shared launcher core
Every product SHALL run through the shared Bash core `launcher/core.sh`, which assembly copies unchanged into every product tree and which contains no agent identifiers. It SHALL require only Podman, GNU coreutils, and (for restricted modes, setup, qualification, and toolchains) Python 3. Project cache keying (including linked Git worktrees without `git`), guest scratch setup, mount depth sorting, and crash reconciliation SHALL stay pure Bash/coreutils.

#### Scenario: Core edited in a wrapper
- **WHEN** a product definition's install files name `launcher/core.sh`
- **THEN** assembly refuses the definition, naming the path, because the core comes only from the shared directory

#### Scenario: Unrestricted session without host Python
- **WHEN** an unrestricted session with the toolchain library disabled starts on a host without Python
- **THEN** the core launches it, and only the optional diagnostics filter is skipped

#### Scenario: Unrestricted session computes project cache and scratch without host Python
- **WHEN** an unrestricted session with `<P>_TOOLCHAINS=0` launches in a linked Git worktree on a host without Python 3
- **THEN** `launcher/core.sh` resolves the verified main repository path, computes the SHA-256 project cache key, reconciles orphaned scratch directories, and mounts `/hull-cache` and `/hull-scratch` using only Bash and GNU coreutils

### Requirement: Thin wrapper entry script
Each product's `<name>.sh` SHALL be the shared `entry/hull.sh`. It SHALL only set shell options, keep the invoked path, hand a Darwin host to `launcher/macos/entry.py`, locate its directory with GNU `readlink -f` or, without readlink, from the invoked path, and source the core with the product's `agent/launcher.sh` and its arguments. A missing readlink SHALL be reported by the core in the same order as other host-tool prerequisites, so help and setup guidance still work without it.

#### Scenario: Comparing two wrappers
- **WHEN** the Bash entries of two assembled products are compared
- **THEN** they are byte-identical to `entry/hull.sh`

#### Scenario: Help without readlink
- **WHEN** `--hull-help` runs on a host without readlink, Podman or timeout
- **THEN** the help is printed and the exit status is 0

#### Scenario: Darwin host
- **WHEN** `<name>.sh` runs on a host whose `uname -s` is `Darwin`
- **THEN** it runs `launcher/macos/entry.py` with host Python 3 and its arguments, and never sources the core
- **AND** without host Python 3 it prints that Python 3 is required for the macOS launcher and exits 1

#### Scenario: Invoked by bare name without readlink
- **WHEN** `bash <name>.sh` runs from the product directory on a host without readlink
- **THEN** it sources the core from `./launcher/core.sh` with `./agent/launcher.sh`

### Requirement: Agent launcher part consistent with the profile
Each wrapper SHALL provide `agent/launcher.sh` with plain assignments of the profile values the core needs (including `AGENT_CACHE_DIRS` and `AGENT_SCRATCH_DIRS` matching `native.cache_dirs` and `native.scratch_dirs`), the agent's fixed session settings by scope (always, restricted, provider), unset and reserved variable names, and its hooks. The profile values SHALL equal `agent/profile.json` and `agent/policies/default.json`, checked by a credential-free test.

#### Scenario: Profile and launcher part disagree
- **WHEN** `agent/launcher.sh` and `agent/profile.json` declare different values for the same property
- **THEN** the alignment test fails naming the property

#### Scenario: Credentials follow the default policy
- **WHEN** the default policy declares a policy profile whose authentication method has a credential variable
- **THEN** `AGENT_CREDENTIALS` lists that profile with that variable, and the alignment test fails if it does not

#### Scenario: Profile guest cache and scratch directories match launcher part
- **WHEN** `agent/profile.json` declares `native.cache_dirs` or `native.scratch_dirs` entries and `agent/launcher.sh` omits or mismatches `AGENT_CACHE_DIRS` or `AGENT_SCRATCH_DIRS` (including `exec` flags)
- **THEN** the alignment test fails naming the mismatched field

### Requirement: Common launcher interface
Every wrapper SHALL accept the same `--hull-*` options and `<P>_*` variables (including `<P>_AGENTS_DIR=1` for read-only `/hull-home/.agents`) and SHALL export `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`. Default networking SHALL be `provider` with auth methods or `offline` otherwise, shell-command profiles always run in shell mode, and agent-specific variables appear after common ones in `--hull-help`.

#### Scenario: Agent profile without a mode
- **WHEN** a wrapper whose profile has authentication methods starts without `<P>_NETWORK` and without provider settings
- **THEN** it selects `provider`, stops with setup guidance, and performs no engine or state operation

#### Scenario: Shell-command profile
- **WHEN** a wrapper whose profile command is a shell starts with or without `--hull-shell`
- **THEN** it runs `/bin/bash` with the arguments in both cases

#### Scenario: Common storage environment variables and global skills opt-in
- **WHEN** any wrapper starts a session or prints `--hull-help`
- **THEN** the session exports `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`
- **AND** `--hull-help` lists `<P>_AGENTS_DIR=1` in the common variables section

### Requirement: Bounded agent hooks
The core SHALL call agent code only through the documented hooks `agent_validate`, `agent_approval_bypass`, `agent_command_args`, `agent_environment`, `agent_mounts` and `agent_build_args`, each at its documented point. A missing hook SHALL fall back to the core default. The core SHALL refuse a hook output outside its contract and SHALL stop with the hook's name when a hook fails. No hook SHALL run during shutdown or help.

#### Scenario: Agent part without hooks
- **WHEN** `agent/launcher.sh` defines none of the hooks
- **THEN** the session runs with the core's default behavior

#### Scenario: Hooks never see session identity
- **WHEN** the fixture agent part records the variables visible to each hook
- **THEN** none contains the session token or the container ID

#### Scenario: Hook output outside its contract
- **WHEN** a hook returns a writable bind, a mount over `/tmp`, `/run`, `/var/tmp`, `/hull-cache`, `/hull-scratch`, `/hull-home/.agents`, a profile `cache_dirs` or `scratch_dirs` destination, the workspace, the home or another mount, a malformed tmpfs size, or a variable name the core sets (including `HULL_CACHE_DIR` and `HULL_SCRATCH_DIR`)
- **THEN** the core refuses to start the session and names the hook

#### Scenario: Leftover help hook
- **WHEN** a wrapper's `agent/launcher.sh` still defines `agent_help`
- **THEN** the alignment check fails and names `agent/help.txt` as the place for its text
- **AND** the core never calls the function

### Requirement: Shared launcher tests
The core SHALL be tested by `tests/test_launcher.py` with the shared fake engine `tests/fake_podman.py`, which every product test tree holds unchanged. The tests SHALL run the core through the shared entry script with a fixture agent part that defines every hook and one that defines none. A product's own launcher tests SHALL cover only its hooks, its agent data and its real image.

#### Scenario: Lifecycle defect fixed once
- **WHEN** a lifecycle defect is fixed in the core together with a shared test
- **THEN** every product's assembled tree and test tree receive both, with no change to any product definition

#### Scenario: Unknown fake engine command
- **WHEN** the core issues an engine command the shared fake does not implement
- **THEN** the fake fails the test instead of succeeding silently

### Requirement: Shared launcher tests grouped by contract phase
Each test class in `tests/test_launcher.py` SHALL hold the cases of one phase of the launcher contract in `docs/launcher-contract.md`: arguments, host and state checks, mounts and image, the session container engine, creation, or shutdown. The class name SHALL name that phase, so a `-k` pattern selects one phase. The agent-profile cases and the fake engine's own checks SHALL keep separate classes.

#### Scenario: Change to shutdown handling
- **WHEN** a maintainer runs `tests/test_launcher.py` with the shutdown phase's `-k` pattern
- **THEN** every shared case of the signal, shutdown and recovery phase runs, and no case of another phase runs

#### Scenario: New shared case
- **WHEN** a change adds a shared launcher case
- **THEN** the case belongs to the class of the phase it verifies

### Requirement: Launcher tests do not wait out production bounds
A shared launcher test that stalls an engine call bounded by `timeout(1)` SHALL shorten that bound inside the test and assert the nominal bound that the core requested. It SHALL NOT wait for the production duration. A test that proves an engine call is unbounded SHALL show that no `timeout(1)` wraps the call. It SHALL NOT rely on wall time alone.

#### Scenario: Stalled read-only query
- **WHEN** a test stalls the engine's `info` query
- **THEN** the launch stops with the query diagnostic, the test log shows the nominal 10 s bound and its 1 s kill delay, and the test takes a fraction of 10 s

#### Scenario: Healthy build and session
- **WHEN** a test runs a build and a session that last longer than every launcher bound
- **THEN** the test log shows no `timeout(1)` around `build`, `create` or `start`, and the session outlives the 20 s shutdown budget

#### Scenario: Grace periods measured by the core
- **WHEN** a bound is measured by the core itself, such as the 5 s grace after a forwarded signal
- **THEN** the test keeps the real duration and runs it for one representative signal

### Requirement: Shared rules compared as tables
A rule that `launcher/core.sh` defines as a function and shares with `network/agent_budgets.py` SHALL be compared with the Python rule over its whole value table in one shell, with no wrapper launch per value. A shared rule written inline in the core SHALL be checked with one launch per outcome. Full launches SHALL show how each outcome of a rule appears in the created command and in the launch messages.

#### Scenario: Kernel table of the process budget
- **WHEN** the shared tests compare the process-budget mechanism for every listed kernel version, with and without the `pids` controller
- **THEN** the core's rule and the Python rule agree on each pair, and one launch for each of `cgroup`, `rlimit` and `none` checks the created command

#### Scenario: Regression in the core's copy of the rule
- **WHEN** the core's rule accepts a kernel version that the Python rule refuses
- **THEN** the table comparison fails and names the kernel version

### Requirement: Launch matrices cover each choice
A shared launcher test that varies launch options SHALL run each value of each option at least once. It SHALL run the full product only of options whose combination changes the result, for example the network mode and the process-budget mechanism. A test of accepted values of one variable SHALL include a rejected value of the same variable, so the test proves that the variable was checked.

#### Scenario: Hardening across modes
- **WHEN** the hardening test runs the offline and unrestricted modes
- **THEN** shared and isolated state, the default entry and the shell option each appear in at least one launch, and the full product of the four options does not run

#### Scenario: Accepted values stopped before the engine
- **WHEN** a test checks accepted values of a variable through launches that a later validation stops before any engine query
- **THEN** a rejected value of the same variable, in the same kind of launch, stops with that variable's own message

### Requirement: Launcher files pass ShellCheck
`launcher/core.sh`, `launcher/windows/bootstrap.sh`, the launcher fixtures and every `agent/launcher.sh` SHALL each pass ShellCheck alone, at warning level. Each SHALL declare its shell with a `shell=bash` directive. A suppressed finding SHALL concern only data and state the core shares with the agent part, or an indirectly assigned variable, and SHALL carry a comment naming the reason. `tools/shellcheck.sh` SHALL run a pinned ShellCheck version.

#### Scenario: Shared files checked alone
- **WHEN** `bash tools/shellcheck.sh .` runs on the monorepo at warning level
- **THEN** it reports no finding for `launcher/core.sh`, `launcher/windows/bootstrap.sh`, `tests/fixtures/agent/launcher.sh`, `tests/fixtures/shell-agent/launcher.sh` or the `agent/launcher.sh` of any product, which it assembles in a private temporary directory

#### Scenario: New finding in the core
- **WHEN** a change to `launcher/core.sh` introduces a ShellCheck warning
- **THEN** the monorepo check fails naming the file and line

#### Scenario: Lint-only edits keep behavior
- **WHEN** the directives and quoting are added
- **THEN** the shared launcher tests pass unchanged

### Requirement: Scripts keep LF line endings in every repository
The monorepo SHALL carry one root `.gitattributes` that checks out text files with LF line endings regardless of the user's `core.autocrlf` setting, for the shared code and every product definition. A shared test SHALL fail when a tracked text file contains a carriage return.

#### Scenario: Clone with Git for Windows defaults
- **WHEN** the monorepo is cloned on Windows with `core.autocrlf=true`
- **THEN** the checked-out `.sh`, `.py` and `.ps1` files contain no carriage return

#### Scenario: Carriage return committed
- **WHEN** a tracked text file contains a carriage return
- **THEN** the shared test fails naming the file

### Requirement: PowerShell files pass PSScriptAnalyzer and logic tests
The shim and Windows entry SHALL pass PSScriptAnalyzer at warning level with a pinned analyzer version, and shim logic tests SHALL pass on PowerShell 7. The repository check SHALL run both without network on any checkout, selecting `HULL_POWERSHELL_IMAGE`, then a registered `powershell` toolchain image (`--pull=never`), then the `tools/powershell.Containerfile` fallback, enforcing `-RequiredVersion` for the pinned analyzer. Windows PowerShell 5.1 SHALL be validated on Windows and logged.

#### Scenario: New analyzer finding
- **WHEN** a change to the shim introduces a PSScriptAnalyzer warning
- **THEN** the repository check fails naming the file and line

#### Scenario: Shim logic regression
- **WHEN** a change breaks argument encoding, environment selection or a refusal rule
- **THEN** the shim logic tests fail without a Windows host

#### Scenario: Offline session with registered powershell toolchain
- **WHEN** the repository check runs in an offline session whose `/toolchains/index.json` registers a `powershell` image present in the session container engine
- **THEN** the check uses that image with `--pull=never --network=none`, verifies the exact pinned `PSScriptAnalyzer` version, and runs without network access or building `tools/powershell.Containerfile`

#### Scenario: Explicit HULL_POWERSHELL_IMAGE override missing locally
- **WHEN** `HULL_POWERSHELL_IMAGE` names an image that does not exist in `podman`
- **THEN** the repository check exits non-zero before attempting any network download or image build

#### Scenario: Toolchain image carries wrong PSScriptAnalyzer version
- **WHEN** the selected PowerShell image does not contain the exact pinned `PSScriptAnalyzer` version
- **THEN** `Import-Module PSScriptAnalyzer -RequiredVersion <pinned>` fails closed and the repository check exits non-zero

#### Scenario: Windows PowerShell 5.1 validation
- **WHEN** a release tag changes the shim, the bootstrap or the Windows entry
- **THEN** the validation log records the Windows host check of that tag on Windows PowerShell 5.1

### Requirement: Analyzer pin follows the powershell toolchain kit
The pinned PSScriptAnalyzer version SHALL be one value. It SHALL be the same in the repository check, its fallback image, the monorepo's CI workflow and the shared kit CI workflow `toolchain-kit/.github/workflows/ci.yml`. It SHALL equal the analyzer version that the `powershell` toolchain kit ships. A host unit test SHALL enforce both rules. It SHALL compare with the kit only when the sibling kit checkout is present, so CI needs no sibling checkout.

#### Scenario: Pins agree with the kit
- **WHEN** the repository check, its fallback, both shared CI workflows and the `powershell` toolchain kit name the same PSScriptAnalyzer version
- **THEN** the host unit test passes
- **AND** the repository check run in a session with that kit's image registered imports the pinned analyzer and checks the files

#### Scenario: Kit ships a different analyzer
- **WHEN** the sibling `powershell-toolchain` checkout ships a PSScriptAnalyzer version other than the shared pin
- **THEN** the host unit test fails and names both versions and the kit file it read

#### Scenario: Pins disagree inside a repository
- **WHEN** the repository check, its fallback or a shared CI workflow names a different PSScriptAnalyzer version or package hash than the others
- **THEN** the host unit test fails and names the file that differs, whether or not the kit checkout is present

#### Scenario: Kit checkout absent
- **WHEN** the host unit test runs without a sibling `powershell-toolchain` checkout, as in CI
- **THEN** the comparison with the kit is skipped with a reason that names the missing checkout
- **AND** the consistency check inside the repository still runs

### Requirement: Shared bootstrap tests
The bootstrap SHALL be tested by shared Linux tests that run it with a fake `wslpath` and a fake managed command. They SHALL cover argument decoding, working-directory translation and refusals, the missing installation and the entry-directory overlap.

#### Scenario: Bootstrap regression
- **WHEN** a change to the bootstrap drops empty arguments
- **THEN** the shared bootstrap tests fail on Linux without Windows

### Requirement: Shared macOS entry tests
Shared tests SHALL exercise macOS dispatch and the guest bootstrap with synthetic machine metadata and a fake transport on Linux. Tests SHALL distinguish transport behavior they simulate from observations on a real macOS host.

#### Scenario: Transport regression
- **WHEN** the macOS entry drops an empty argument, accepts an ineligible machine, forwards a reserved variable, alters piped data or accepts a writable overlap
- **THEN** a shared test detects the regression without access to a Mac

#### Scenario: Linux and Windows invocation
- **WHEN** the existing Linux or Windows entry launches a session
- **THEN** its invocation continues through the corresponding launcher path

### Requirement: Harness metadata in the agent profile

The agent profile SHALL accept an optional `harness` object with the harness's full product `name` and its `vendor`. A profile that declares authentication methods SHALL declare it. Only documentation rendering SHALL read it.

#### Scenario: Wrapper profile without harness metadata

- **WHEN** a profile declares authentication methods and no `harness` object
- **THEN** profile validation fails naming the field

#### Scenario: Profile without authentication methods

- **WHEN** a profile declares no authentication methods and no `harness` object
- **THEN** it validates, and its rendered documentation carries no non-affiliation notice

### Requirement: Shared variables stay outside product prefixes
Shared files SHALL name the variables they define with the `HULL_` prefix. No shared variable SHALL start with the environment prefix of any product that the monorepo defines under `products/`.

#### Scenario: Shared variable inside a product prefix
- **WHEN** a shared file names a variable that starts with `HULL_CORE_` or with another product's prefix, such as `HULL_AMBER_`
- **THEN** the shared identifier scan reports the file and line

### Requirement: Product version reporting via --hull-version
The shared launcher core `launcher/core.sh` SHALL accept `--hull-version`, handle it before host engine, setup, or Python checks, print `<name> <version>` from the checkout or installation `VERSION` file, fail closed on a missing or malformed `VERSION`, and document `--hull-version` in `--hull-help`.

#### Scenario: Print product version without Podman
- **WHEN** the operator runs `<name>.sh --hull-version` from a checkout or installed command where `VERSION` contains `1.0.0`
- **THEN** the launcher prints `<name> 1.0.0` and exits 0 without querying Podman or creating state

#### Scenario: Fail closed when VERSION is missing or invalid
- **WHEN** the operator runs `<name>.sh --hull-version` with a missing or malformed `VERSION` file
- **THEN** the launcher prints an actionable error to stderr and exits non-zero

### Requirement: Static agent help text
Each wrapper SHALL keep the help of its agent-specific variables as static text in `agent/help.txt`. That text SHALL appear in `--hull-help` after the common variables on the Linux, macOS and Windows entries, without running agent code.

#### Scenario: Agent help on every platform
- **WHEN** a wrapper's `agent/help.txt` documents its agent-specific variables
- **THEN** the Linux, macOS and Windows entries print that text after the common variables in `--hull-help`

#### Scenario: Wrapper without agent help
- **WHEN** a wrapper's `agent/help.txt` is empty
- **THEN** `--hull-help` prints the common help without an agent part

### Requirement: Agent session settings win over toolchain variables
The launcher core SHALL apply the agent part's fixed session settings after toolchain and forwarded variables, so those settings keep their values. A toolchain recipe SHALL NOT override them.

#### Scenario: Toolchain sets an agent setting
- **WHEN** a toolchain sets a variable the agent part fixes
- **THEN** the session keeps the agent part's value

### Requirement: Fixed agent settings declared in the profile
The profile SHALL accept an optional `native.environment` object with the lists `session`, `restricted` and `provider` of `NAME=VALUE` settings and the lists `unset` and `reserved` of names, each unique and at most 16 entries long. No entry SHALL name a variable that the core sets or a proxy variable, and a value SHALL use only letters, digits and `_./:=,+@%-`. When a profile declares the field, the alignment test SHALL compare the agent part's fixed settings and names with it.

#### Scenario: Declared settings and agent part disagree
- **WHEN** the profile declares `native.environment` and `agent/launcher.sh` declares a different `AGENT_SESSION_ENV`, `AGENT_RESTRICTED_ENV`, `AGENT_PROVIDER_ENV`, `AGENT_UNSET_ENV` or `AGENT_RESERVED_ENV`
- **THEN** the alignment test fails naming the array

#### Scenario: Invalid fixed setting
- **WHEN** `native.environment` names `HOME`, `HTTPS_PROXY` or the configuration variable, repeats an entry, holds more than 16 entries in a list, holds an unknown list, or a value with a space, a quote or a control character
- **THEN** the profile is refused naming `native.environment`, and setup, qualification and restricted startup stop before any session

#### Scenario: Profile without declared settings
- **WHEN** a profile omits `native.environment`
- **THEN** it loads as before, and the alignment test does not compare the agent part's fixed settings and names

### Requirement: Shared PowerShell entry script
Each product's `<name>.ps1`, next to its Bash entry, SHALL be the shared `entry/hull.ps1`. It SHALL only set strict error handling and run the shared shim with its own directory, its arguments and whether it received pipeline input. It SHALL hold no agent identifier and only ASCII.

#### Scenario: Comparing two products
- **WHEN** the PowerShell entries of two assembled products are compared
- **THEN** they are byte-identical to `entry/hull.ps1` and contain no agent identifier

#### Scenario: Shim tests use the shared entry
- **WHEN** `bash tools/powershell.sh .` runs the shim tests
- **THEN** their fixture checkouts copy `entry/hull.ps1` under the fixture's name

### Requirement: Shared Windows shim and bootstrap in every product
The shared launcher SHALL include the Windows shim `launcher/windows/core.ps1`, the installer scripts under `launcher/windows/` and the bootstrap `launcher/windows/bootstrap.sh`, which assembly copies byte for byte into every product tree, beside its `<name>.ps1` from `entry/hull.ps1`. None SHALL contain agent identifiers: the shim and the installer SHALL read the product name, file name and variable prefix from `agent/profile.json`. Setup SHALL install the bootstrap in every release.

#### Scenario: Assembled products carry the shared shim
- **WHEN** two products are assembled
- **THEN** their `launcher/windows/` files are byte-identical to the monorepo's `launcher/windows/`, and their `<name>.ps1` to `entry/hull.ps1`

#### Scenario: Shim named by a product definition
- **WHEN** a product definition's install files name a path under `launcher/windows/`
- **THEN** assembly refuses the definition, naming the path, because the shim comes only from the shared directory

#### Scenario: Agent-neutral shim
- **WHEN** the alignment test scans the shim and the bootstrap
- **THEN** neither contains any product's name, prefix or other profile identifiers

#### Scenario: Agent-neutral installer
- **WHEN** the alignment test scans the installer scripts
- **THEN** none contains any product's name, prefix or other profile identifiers, and each is ASCII

### Requirement: Agent-neutral macOS launcher in every product
The shared launcher SHALL include the macOS entry path and guest bootstrap under `launcher/macos/`, which assembly copies byte for byte into every product tree. Each product's `<name>.sh`, from `entry/hull.sh`, SHALL dispatch a macOS host to `launcher/macos/entry.py`. Product identity and forwarding rules SHALL come from the agent profile and shared contracts. Setup SHALL package every guest-side file required by the bootstrap in the protected release.

#### Scenario: Comparing two products' macOS launchers
- **WHEN** the macOS launchers of two assembled products are compared
- **THEN** their `launcher/macos/` files are byte-identical to the monorepo's and contain no agent identifiers
- **AND** their Bash entries are `entry/hull.sh`, which dispatches a Darwin host to `launcher/macos/entry.py`

#### Scenario: macOS launcher change selects the Apple Silicon check
- **WHEN** a change touches `launcher/macos/`
- **THEN** `python3 -I tools/select-tests.py` prints `test_macos_launcher` and the manual macOS step, which verifies setup and launch of an assembled product tree on Apple Silicon

#### Scenario: Subsequent launch from another project
- **WHEN** a managed macOS session launches from a different project after setup
- **THEN** the guest bootstrap and Linux launcher are loaded from the protected release
