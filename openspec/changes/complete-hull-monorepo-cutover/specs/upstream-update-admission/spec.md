# Spec Delta

## MODIFIED Requirements

### Requirement: Every check is recorded
Each update check SHALL be recorded. A check of the monorepo's pins, or a family-wide check, SHALL go in the monorepo's release record `docs/validation/vX.Y.md` of the next release; a check of one kit's pins SHALL go in that kit's `docs/validation.md`. The record SHALL hold the check time in UTC, the current pins, each release considered with its publication time, each exclusion with its condition, the sources read, the decision and, for each pending release, when it can become a candidate.

#### Scenario: Pin held
- **WHEN** a check admits no release for an input
- **THEN** the record still lists the releases considered and their exclusions

#### Scenario: Later question
- **WHEN** a later check needs to know why a version was skipped
- **THEN** it finds the condition and the source in the earlier record
