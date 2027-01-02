# release-runner Specification

## Purpose

Run a family release's host verification on WSL and the macOS Podman Machine after the release tag. Each run builds every product's images from the tag and runs every entry of the full test tier, with full logs, a summary and one archive for the maintainer.

## Requirements

### Requirement: Runner runs the full tier at the release tag
`tools/release-run.sh` SHALL take one annotated tag named `vX.Y.Z`. It SHALL refuse before anything runs when the tag is not an annotated tag of the checkout, when it does not match `VERSION`, when the checkout's `HEAD` is not the tag's commit, or when `git status --porcelain` is not empty. It SHALL then run, from the checkout's root and in order, each unit, lint, check and mode entry that `python3 -I tools/select-tests.py --full --checklist` prints, without `-k`.

#### Scenario: Checkout at the release tag
- **WHEN** the operator runs `bash tools/release-run.sh v1.3.0` in a clean checkout whose `HEAD` is the commit of `v1.3.0`
- **THEN** the runner runs every entry of the full tier, and only those

#### Scenario: Main has moved past the tag
- **WHEN** the checkout's `HEAD` is a later commit of `main`
- **THEN** the runner exits nonzero naming the tag's commit and `HEAD`, and runs nothing

#### Scenario: Uncommitted file
- **WHEN** the checkout has an untracked or modified file
- **THEN** the runner exits nonzero naming it, and runs nothing

#### Scenario: Former reference tag
- **WHEN** the operator passes `hull-ref-25`
- **THEN** the runner exits nonzero, naming the `vX.Y.Z` form it needs, and runs nothing

### Requirement: Images built from the tag
Before any entry, the runner SHALL prepare every product's runtime, engine and guard toolchain from the tag through `product-tests.py --build` and record their IDs and logs. Preparation SHALL acquire only absent exact pinned bases, then build with `--pull=never`. A failed reference preparation SHALL run no entry. A failed agent product preparation SHALL skip that product's modes, continue other entries and make the run fail.

#### Scenario: Guard base image missing
- **WHEN** the reference product's pinned guard base is absent and acquiring it fails
- **THEN** the summary names the failed preparation and its log, no entry runs, and the runner exits nonzero

#### Scenario: Images built
- **WHEN** every build succeeds
- **THEN** the summary records the IDs of all three images for every product before the first entry runs

#### Scenario: One product image fails
- **WHEN** the build of `hull-cobalt`'s image fails
- **THEN** the summary names that build and its log, every `hull-cobalt` mode is listed as not run, the other entries run, and the runner exits nonzero

#### Scenario: Product base image missing
- **WHEN** the digest-pinned base of `Containerfile.base` is absent from the host's image store
- **THEN** the first product preparation pulls that exact base by digest before building, and auxiliary preparation acquires only its absent exact pinned bases before `--pull=never` builds

#### Scenario: Agent auxiliary image preparation fails
- **WHEN** preparing the engine or toolchain for `hull-jade` fails
- **THEN** its preparation log identifies the failed role, its modes are listed as not run, other products' entries run and the release run exits nonzero

#### Scenario: Every product reaches its prerequisites
- **WHEN** the full release checklist runs with every preparation successful
- **THEN** every product's runtime, network and qualification preflight finds its resolved runtime, engine and guard toolchain images without manual tagging

### Requirement: Preflight before the builds
Before the builds, the runner SHALL record the checkout's commit and tag, the kernel, the Podman version, the cgroup manager and controllers, the OCI runtime and the free space of the home and temporary directories. When less than 1 GiB is free in either, it SHALL build nothing, run nothing, and still write the summary and the archive.

#### Scenario: Low disk space
- **WHEN** the temporary directory has less than 1 GiB free
- **THEN** the summary names the free space, no image is built, no entry runs, and the runner exits nonzero

### Requirement: Unit tests with private storage
The runner SHALL run the unit entry with `HULL_TEST_TMPDIR` on a new private directory. On the host's Python 3.11 or later it SHALL run there, otherwise in the runtime image without network and with a private tmpfs. The summary SHALL say where it ran.

#### Scenario: Native host with Python 3.9
- **WHEN** the runner runs on the Rocky 9 lab host with Python 3.9
- **THEN** the unit tests run in the runtime image just built, and the summary says so

### Requirement: Full logs, summary and exit status
Each entry SHALL write its full output to its own log, and a failed entry SHALL NOT stop the later ones. The summary SHALL list each entry with its exit status and its last `OK` or `FAILED` line, then every skipped test with its reason, then each manual step and workspace check as not run. The runner SHALL exit zero only when every build and entry passed and no test skipped because an image was not prepared.

#### Scenario: One mode fails
- **WHEN** `--mux` fails and the other modes pass
- **THEN** every later mode still runs, the summary shows `--mux` with its exit status, and the runner exits nonzero

#### Scenario: Manual steps listed
- **WHEN** the full tier prints the macOS and Windows manual steps
- **THEN** the summary lists both as manual and not run, and they do not change the exit status

#### Scenario: Workspace check listed
- **WHEN** the checklist prints `python3 -I tools/parity.py check block` with the kind `workspace`, and the host has no toolchain kit checkouts
- **THEN** the runner does not run it, the summary lists it as a workspace check not run, and it does not change the exit status

### Requirement: One archive per run
Each run SHALL write a new log directory and one archive in the home directory. Their names SHALL start with `hull-`, then name the tag, the host and the start time, and SHALL name no product. The run SHALL record the image list before the builds and after the entries, and the image tags around each `--setup-runtime` mode with their difference.

#### Scenario: Second run of the same release
- **WHEN** the operator runs the runner twice for `v1.3.0` on one host
- **THEN** the second run writes a new directory and archive, and the first archive is unchanged

### Requirement: Rerun of chosen entries
With `--only` and a comma-separated list of checklist entry names, the runner SHALL run the preflight, the builds and only those entries, into a new log directory and archive. It SHALL refuse an unknown entry name before anything runs, naming the valid names.

#### Scenario: Rerun of one mode
- **WHEN** the operator runs the runner with `--only network` after fixing a host problem
- **THEN** the builds run, and of the entries only `--network` runs, in a new directory and archive

### Requirement: No side effects outside the logs and images
The runner SHALL NOT commit, switch branches, fetch, push, change the checkout, or remove images or containers. Besides its logs, its archive, its private temporary directory and the product test trees inside it, it SHALL change only the tags of the images it builds.

#### Scenario: Checkout after a run
- **WHEN** a run finishes
- **THEN** `git status --porcelain` is still empty and `HEAD` is still the tag's commit

### Requirement: Runner covers every product
The full tier SHALL hold the runner modes of every product. The reference product's modes SHALL keep their mode names, and each agent product's modes SHALL be named `<product>-<mode>`. Each mode SHALL run in its product's test tree with that product's own image.

#### Scenario: Agent product mode
- **WHEN** the runner runs the full tier
- **THEN** the entry `hull-amber-network` runs the `--network` mode in `hull-amber`'s test tree with the `localhost/hull-amber` image

#### Scenario: Rerun of one product's mode
- **WHEN** the operator runs the runner with `--only hull-jade-runtime`
- **THEN** the builds run, and of the entries only the default runtime mode of `hull-jade` runs
