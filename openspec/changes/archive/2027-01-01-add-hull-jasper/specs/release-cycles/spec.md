# Spec Delta

## MODIFIED Requirements

### Requirement: Product releases start on the user's request
A product release SHALL start only when the user asks for it. It SHALL begin with a family update check, and the pins that check admits SHALL land in the continuous cycle before the candidate is chosen. The eight Hull products SHALL release together, under the version that the user chooses.

#### Scenario: The user asks for a release
- **WHEN** the user asks for release `1.3.0`
- **THEN** a family update check runs first, its admitted pins merge as maintenance updates, and only then is the candidate prepared

#### Scenario: Input held at the release check
- **WHEN** the release check holds an input whose candidate is too young
- **THEN** the release proceeds with the current pin, and the record names the held input
