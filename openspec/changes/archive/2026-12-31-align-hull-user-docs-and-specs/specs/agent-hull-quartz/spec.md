# Spec Delta

## MODIFIED Requirements

### Requirement: Pi has no approval layer to bypass
Pi runs its tools without approval prompts, so an enabled `HULL_QUARTZ_YOLO` SHALL print one stderr notice that it has no effect and SHALL NOT change engine arguments; a disabled value SHALL be silent. `hull-quartz` help, README and product guides SHALL state that the container is the only boundary around Pi's tools.

#### Scenario: YOLO variable set
- **WHEN** `HULL_QUARTZ_YOLO` is enabled for a Pi session
- **THEN** one notice states that Pi has no tool-approval layer and the setting has no effect, and the engine arguments equal those of the same launch without the variable

#### Scenario: YOLO disabled
- **WHEN** `HULL_QUARTZ_YOLO` is disabled for a Pi session
- **THEN** no YOLO notice is printed and the engine arguments are unchanged

#### Scenario: Project-file trust is separate
- **WHEN** a reader looks up Pi's `--approve` option in the help or README
- **THEN** it is described as trust in project-local files, not as tool approval or YOLO
