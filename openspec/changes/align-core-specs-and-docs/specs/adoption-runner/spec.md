## MODIFIED Requirements

### Requirement: Runner runs the checklist of an adopted wrapper
`tools/adoption-run.sh` SHALL take a wrapper checkout, the old tag and the new tag. It SHALL run, from the checkout's root and in order, exactly the commands that `tools/propagate.py --checklist` prints for that checkout. A checkout whose manifest does not name the new tag and its commit SHALL be refused before anything runs.

#### Scenario: Adopted checkout
- **WHEN** the operator runs the runner on a wrapper checkout whose manifest names `hull-ref-23` and its commit, from `hull-ref-22`
- **THEN** it runs each command of the checklist for that range, and only those

#### Scenario: Checkout on another tag
- **WHEN** the wrapper checkout's manifest still names the old tag
- **THEN** the runner exits nonzero naming both tags, and runs no command
