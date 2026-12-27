## MODIFIED Requirements

### Requirement: Network contract references
In `docs/network-contract.md`, an applied run SHALL replace only:
- the old tag where the reference line names it with the old commit;
- the old commit outside the parity table;
- the old tag and commit in the contract adoption cells of the target's own row and of the reference row.

The target's own row SHALL be the row labeled with the `display_name` of the target's `agent/profile.json`. The dry run SHALL report the references it will replace and the old tag and commit mentions it keeps.

#### Scenario: Parity history keeps the old tag
- **WHEN** a real enforcement cell of the target's parity table records a result as `hull-ref-21 modes passed`, and the target adopts `hull-ref-22` from `hull-ref-21`
- **THEN** that cell still names `hull-ref-21` after the applied run, while the target's and the reference's contract adoption cells name `hull-ref-22`

#### Scenario: Parity history keeps commit-pinned record links
- **WHEN** the reference row's real enforcement cell links a release record at the old tag's commit, as in `https://github.com/yarilc/hull-core/blob/<hull-ref-18 commit>/docs/validation.md#release-hull-ref-18-2026-12-15`, and the target adopts `hull-ref-19` from `hull-ref-18`
- **THEN** that link still names the `hull-ref-18` commit after the applied run
- **AND** the reference line names `hull-ref-19` with the `hull-ref-19` commit

#### Scenario: Other wrappers keep their adoption
- **WHEN** Codex adopts `hull-ref-23` from `hull-ref-21`, and the Antigravity row of its parity table reads `Adopted hull-ref-21`
- **THEN** the Antigravity row is unchanged after the applied run, and only the Codex row's contract adoption cell names `hull-ref-23`

#### Scenario: Reference line
- **WHEN** the target's network contract says that the shared components come from `hull-core` at the old tag, with its commit
- **THEN** after the applied run that line names the new tag and the new commit

#### Scenario: Dry run counts kept mentions
- **WHEN** the tool runs without `--apply` against a target whose network contract mentions the old tag or the old commit in parity history entries
- **THEN** the documents line reports the references to replace and the mentions kept in the network contract, counting kept old-tag and old-commit mentions, and the target is unchanged

### Requirement: Checklist of an adopted target
With `--checklist`, the tool SHALL print the checklist for a target whose manifest names the new tag and its commit. It SHALL print one line for each entry, with:
- a short name, its kind and its command;
- one line for each preparation, such as the engine image rebuild;
- one line for each manual step.

It SHALL write nothing and SHALL NOT require a clean tree. A target on another tag SHALL be refused.

#### Scenario: Runner input
- **WHEN** the tool runs with `--checklist` against a wrapper that adopted `hull-ref-23` from `hull-ref-22`
- **THEN** it prints one tab-separated line per entry, preparation and manual step, and the target is unchanged

#### Scenario: Target not yet adopted
- **WHEN** the tool runs with `--checklist` against a wrapper whose manifest names the old tag
- **THEN** it exits nonzero naming the manifest's tag, and prints no entry

### Requirement: Reference changes of the range
The plan SHALL list each OpenSpec change of this repository whose directory a commit between the tags touched. For each change it SHALL give:
- its location at this checkout's `HEAD`, archived or active;
- whether it was still active at the new tag, whose main specs then lack its deltas;
- its delta spec files;
- the capabilities among them that `tools/spec-classes.json` classes as `family`, marked as not in the target.

#### Scenario: Changes archived after the tag
- **WHEN** the range from `hull-ref-19` to `hull-ref-20` holds `migrate-hull-runtime-node24`, which was archived after `hull-ref-20`
- **THEN** the plan lists it with its archive directory and its `shared-runtime-base` delta
- **AND** marks it as active at the new tag

#### Scenario: Reference-only capability
- **WHEN** a change of the range has a delta for `reference-propagation`, which `tools/spec-classes.json` classes as `family`
- **THEN** the plan marks that delta as not in the target

#### Scenario: Product capability the target lacks
- **WHEN** a change of the range has a delta for `wrapper-help`, a `product` capability that the target has no main spec for
- **THEN** the plan does not mark the delta as not in the target, and its requirement work lists the capability as missing

#### Scenario: Change still active
- **WHEN** a change of the range is still active at `HEAD`
- **THEN** the plan lists it as active

### Requirement: Release hosts verify a tag after it is created
A release is a product release `vX.Y.Z`. Its reference is the `hull-ref` tag that every wrapper pins at its candidates. After the release tags, every mode of the full tier SHALL run without `-k` on both release hosts as follow-up, through `tools/release-run.sh` at the reference tag. The product release record SHALL record each result per host and name the tags it covers. Other tags SHALL NOT need their own host runs. New work under a new tag SHALL fix a failure caused by shared code.

#### Scenario: Host results under the tag's section
- **WHEN** `v1.2.0` has the reference `hull-ref-20` and `v1.1.0` had `hull-ref-15`
- **THEN** the follow-up runs every mode in full at `hull-ref-20` on WSL and on the macOS Podman Machine once, the record of `v1.2.0` holds both, and the pending host follow-ups of `hull-ref-16` to `hull-ref-19` resolve to it

#### Scenario: Tag that is not a release
- **WHEN** a tag is created and a later tag becomes the next release's reference
- **THEN** its record holds the session's checks and names no host run of its own

#### Scenario: Shared defect found after the tag
- **WHEN** a follow-up run on the macOS Podman Machine fails because of shared code
- **THEN** a planned change or a maintenance update fixes it under a new tag, and the wrappers adopt that tag

#### Scenario: Adoption before the host runs
- **WHEN** a wrapper adopts a tag whose host runs wait for the next product release
- **THEN** the adoption proceeds, and its record cites that pending follow-up

#### Scenario: Runner line in the release follow-up
- **WHEN** a product release record lists its host follow-up as pending
- **THEN** it names `bash tools/release-run.sh hull-ref-N` at the release's reference tag for WSL and for the macOS Podman Machine, and the archive of each run holds the results that replace the pending entry

## ADDED Requirements

### Requirement: Checklist commands by changed component

The checklist SHALL name the host unit tests of the reference copy, the alignment and the agent profile, which read the target's real profile. For the changed files it SHALL add what `tools/test-areas.json` selects, limited to the map's wrapper modes that the target's runner offers, including the modes of each changed shared test module and of the target's test modules that import it. It SHALL name each command once, and drop a `-k` selection of a mode it already names in full.

#### Scenario: Launcher core changed

- **WHEN** the range changes `launcher/core.sh`
- **THEN** the checklist names `--setup-runtime`, `--qualification`, `--wrapper`, the default runtime mode and `--network`

#### Scenario: Setup module run by the launcher changed

- **WHEN** the range changes `setup/toolchains.py`
- **THEN** the checklist names `--setup-runtime` and `--wrapper`, and not `--setup`

#### Scenario: Session code changed

- **WHEN** the range changes `network/session.py`
- **THEN** the checklist names `--network` and `--qualification`, and not `--guard`

#### Scenario: Fixture-only modes stay in the reference

- **WHEN** the range changes `network/mux.py`, and the target's runner offers `--shared`, `--mux` and `--guard`
- **THEN** the checklist names the default runtime mode and `--network`, and names neither `--shared`, `--mux` nor `--guard`

#### Scenario: Engine inputs changed in a target with the engine cases

- **WHEN** the range changes `setup/engine.py` or a file under `launcher/engine/`, and the target's `tests/test_runtime.py` imports the shared `SessionEngineTests` or defines its own, and its `tests/test_network_runtime.py` defines `test_offline_session_engine_has_no_external_path`
- **THEN** the checklist names `bash tests/run-runtime.sh -k SessionEngineTests` and `bash tests/run-runtime.sh --network -k test_offline_session_engine_has_no_external_path`, unless it names the full mode

#### Scenario: Engine inputs changed in a target without the engine cases

- **WHEN** the range changes `launcher/engine/Containerfile`, and the target's tests neither import nor define those cases
- **THEN** the checklist names the full default runtime mode and the full `--network` mode

#### Scenario: Shared engine cases changed

- **WHEN** the range changes `tests/engine_runtime_cases.py`, and the target's `tests/test_runtime.py` imports it
- **THEN** the checklist names the full default runtime mode, the mode that runs `tests/test_runtime.py`

#### Scenario: Shared common runtime cases changed

- **WHEN** the range changes `tests/common_runtime_cases.py`, and the target's `tests/test_runtime.py` imports it
- **THEN** the checklist names the full default runtime mode, the mode that runs `tests/test_runtime.py`

#### Scenario: Qualified file changed

- **WHEN** the range changes a file listed in the new tag's `SHARED_CODE`, such as `network/session.py`
- **THEN** the checklist names `--qualification`

#### Scenario: Shared test module without a runner mode

- **WHEN** the range changes `tests/test_engine.py` and `tests/test_toolchains.py`
- **THEN** the checklist's host unit command lists only `tests.test_reference_copy`, `tests.test_alignment` and `tests.test_agent_profile`

#### Scenario: Shared test helper changed

- **WHEN** the range changes `tests/fake_podman.py`, and the target's `tests/test_launcher.py` names it
- **THEN** the checklist names `--wrapper`, the mode that runs `tests/test_launcher.py`

#### Scenario: Windows files changed

- **WHEN** the range changes a file under `launcher/windows/`
- **THEN** the checklist names a manual step: `tools/windows-validate.ps1` on a Windows host

#### Scenario: File the map does not cover

- **WHEN** the range changes a shared file that no area of the map covers
- **THEN** the checklist names every wrapper mode the target's runner offers, and the report names the file

#### Scenario: Launcher, engine, setup and qualification changed together

- **WHEN** the checklist is computed for `hull-amber`, which has its own `tests/test_image_pins.py` and `tests/test_setup_wrapper.py` and defines the engine cases, over a range that changes `launcher/core.sh`, files under `launcher/engine/`, `setup/engine.py`, `setup/toolchains.py`, `network/qualify.py` and the shared tests `tests/fake_podman.py`, `tests/test_engine.py` and `tests/test_toolchains.py`
- **THEN** it names, in order, the host unit tests of `tests.test_reference_copy`, `tests.test_alignment`, `tests.test_agent_profile`, `tests.test_image_pins` and `tests.test_setup_wrapper`, then `--setup-runtime`, `--qualification`, `--wrapper`, the default runtime mode and `--network` in full

## REMOVED Requirements

### Requirement: Checklist commands for each changed component
**Reason**: Its scenario "Claude's adoption of hull-ref-36" names tags that do not exist, and a MODIFIED block cannot rename a scenario. The name also differed from the one "Verification checklist after adoption" cites.
**Migration**: "Checklist commands by changed component" keeps the requirement text and every other scenario unchanged, and gives that scenario a name and a range without tags.
