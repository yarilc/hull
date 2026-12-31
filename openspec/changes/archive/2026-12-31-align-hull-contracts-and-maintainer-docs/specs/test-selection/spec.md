## MODIFIED Requirements

### Requirement: One map of source areas
`tools/test-areas.json` SHALL map path patterns of the monorepo to the unit test modules, runner modes and their `-k` selections, images to prepare, lint, checks and manual steps that exercise them. It SHALL also list ignored paths and paths whose change selects everything. Python imports between repository files SHALL NOT need entries: the selector resolves them.

#### Scenario: File executed by the launcher
- **WHEN** a file is run by `launcher/core.sh` rather than imported, such as `setup/toolchains.py`
- **THEN** the map names the launcher tests for it

#### Scenario: Imported module
- **WHEN** `network/mirror_policy.py` changes and `tests/test_mirror_profiles.py` imports it, directly or through another repository module
- **THEN** the selector selects `test_mirror_profiles` without a map entry for that import
