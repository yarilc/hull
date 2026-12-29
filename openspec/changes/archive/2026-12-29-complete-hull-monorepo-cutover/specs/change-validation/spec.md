# Spec Delta

## ADDED Requirements

### Requirement: Guidelines reach every agent session
The monorepo's `AGENTS.md` SHALL state this rule in a section named "Change workflow and validation environments", outside the family workspace block. The monorepo SHALL have a `CLAUDE.md` that holds only the import `@AGENTS.md`.

#### Scenario: Claude session in the monorepo
- **WHEN** a Claude session works in the monorepo
- **THEN** it loads `AGENTS.md` through `CLAUDE.md`

#### Scenario: Guidelines edited
- **WHEN** a maintainer changes the guidelines
- **THEN** only `AGENTS.md` changes, and `CLAUDE.md` still holds only `@AGENTS.md`

#### Scenario: No conflicting guideline
- **WHEN** a maintainer reads `AGENTS.md`
- **THEN** no line asks for another environment within a change, and the Windows PowerShell 5.1 checks, sessions opened on other hosts and operator checks with real accounts are named as follow-up after closure

## MODIFIED Requirements

### Requirement: Unavailable checks do not block closure
A check the working session cannot run, or one that fails because of the session's environment, SHALL be recorded with its reason in the change's `verification.md`, or in a maintenance update's commit message, and SHALL move to the follow-up after closure. It SHALL NOT block the change's closure. A failure caused by the change itself SHALL be fixed in the change.

#### Scenario: No engine in the session
- **WHEN** the session has no container engine and a task names a runtime mode
- **THEN** the record shows the mode as unavailable in the session with that reason, the mode is listed in the follow-up, and the task can be completed

#### Scenario: Failure from the session's environment
- **WHEN** a budget subtest fails because the session's engine applies no cgroup limits
- **THEN** the record names that cause, the subtest is listed in the follow-up, and the change can close

#### Scenario: Failure from the change
- **WHEN** a unit test fails because of the change's code
- **THEN** the change does not close until the test passes

### Requirement: Follow-up after closure
Runs on other environments SHALL come after the change closes. `tasks.md` SHALL list them as plain bullets under "Follow-up after closure", never as checkboxes. The release record of the next release SHALL list each one as pending, and later its result or the host run that covered it. A defect they find SHALL be fixed by a new change; the closed change SHALL NOT be reopened.

#### Scenario: Windows check in the tasks
- **WHEN** a change needs a Windows PowerShell 5.1 check
- **THEN** it is a bullet under "Follow-up after closure" in `tasks.md`, and OpenSpec counts no open task for it

#### Scenario: Follow-up passes
- **WHEN** a follow-up run passes on the lab host
- **THEN** its result is added to the next release's record in `docs/validation/`, and its pending entry is resolved

#### Scenario: Release covers the host runs
- **WHEN** a change's pending follow-up is a runner mode on WSL or on the macOS Podman Machine, and the release's host runs pass
- **THEN** the pending entry resolves to those host runs, without a run of its own

#### Scenario: Follow-up finds a defect
- **WHEN** a follow-up run finds a defect
- **THEN** a new change fixes it, and the closed change's artifacts are unchanged

### Requirement: Verification comes from the selector
A change's verification task SHALL name `python3 -I tools/select-tests.py` and run what it prints, instead of a hand-written list of suites. The change's `verification.md`, in its change directory, SHALL keep the selector's output with the map's digest, one result per command, the unavailable checks with their reason and the follow-up. The change SHALL write no prose record under `docs/validation/`.

#### Scenario: Tasks of a reference change
- **WHEN** a change's `tasks.md` is written
- **THEN** its verification task names the selector, and lists no suite the selector would not print

#### Scenario: Record of a closed change
- **WHEN** a change closes
- **THEN** its `verification.md` holds the selector's output and `map sha256` and the result of each printed command
- **AND** the change adds nothing under `docs/validation/` except pending follow-up entries in the next release's record

## REMOVED Requirements

### Requirement: Guidelines reach every agent
**Reason**: The six wrapper repositories stop being developed, so the section has one copy, in the monorepo.
**Migration**: "Guidelines reach every agent session".
