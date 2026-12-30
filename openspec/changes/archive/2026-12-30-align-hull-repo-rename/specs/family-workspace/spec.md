## RENAMED Requirements

- FROM: `### Requirement: Agents share one memory in hull-core`
- TO: `### Requirement: Agents share one memory in the monorepo`

## MODIFIED Requirements

### Requirement: The block states the workspace rules
The block SHALL state the sibling layout and that the workspace root is unversioned. It SHALL state that family-wide changes and specs live in `hull/openspec/` and family history in `hull/openspec/workspace-history/`, and that session scratch goes under `.scratch/<topic>/` in the workspace root. It SHALL also state how subagents run checks, that documentation is in English and chat with the user in Italian, and that commits and merges stay local until the user asks for a push.

#### Scenario: Family change started from a wrapper
- **WHEN** an agent is asked, in a retired wrapper checkout, for a change that touches the family, and reads the block of the workspace root or of a kit
- **THEN** the block directs it to `hull/openspec/changes/`
- **AND** the retired wrapper checkout receives no change

#### Scenario: Scratch for a check
- **WHEN** an agent needs logs, scripts or a test temporary directory for a check
- **THEN** it creates them under `.scratch/<topic>/` in the workspace root, never in a repository or in a new directory at the root
- **AND** it removes them once their results are recorded

#### Scenario: Work committed
- **WHEN** an agent has committed and merged a change's work
- **THEN** it does not push until the user asks

#### Scenario: Sibling layout after the repository rename
- **WHEN** an agent reads the block after the monorepo repository was renamed to `hull`
- **THEN** the block names the sibling checkouts `hull` and the eleven toolchain kits, and uses `hull-core` only as the name of the reference product
- **AND** it states that checkouts of the six retired wrapper repositories receive no family work

### Requirement: Agents share one memory in the monorepo
The family SHALL keep one agent-neutral memory in the monorepo `hull` under `openspec/workspace-history/memory/`, with a `README.md` that indexes every file in one line. Each file SHALL cover one topic and carry the date of its last update. The memory SHALL hold only what the repositories do not record, and SHALL NOT hold personal data, credentials or account details, because it is published with `hull`.

#### Scenario: Agent looks for open follow-ups
- **WHEN** an agent in any repository of the family needs the open follow-ups or a past decision of the user
- **THEN** it finds them in a file that the memory's `README.md` lists, with the date of that file's last update

#### Scenario: Fact already recorded in a repository
- **WHEN** a fact is already recorded in a spec, a change, a validation record or the Git history
- **THEN** the memory holds at most a pointer to that record, never a copy of it

#### Scenario: Nothing private is published
- **WHEN** an agent writes to the memory
- **THEN** the text names the user only as "the user" or "the operator", and holds no email address, credential, token or account detail

### Requirement: The block directs agents to the shared memory
The family workspace block SHALL tell every agent to read the shared memory's index when a session starts, and to keep the memory current through `hull` commits. No agent SHALL keep a harness-private memory. Every instruction and note for the agents SHALL live in `AGENTS.md` or in the shared memory. A note that applies to one harness SHALL name that harness inside its entry.

#### Scenario: Session starts in a wrapper
- **WHEN** an agent starts in a retired wrapper checkout, such as Codex in `hull-jade`
- **THEN** no tool keeps that checkout's block current, and the block of the workspace root and of every kit directs agents to `hull/openspec/workspace-history/memory/README.md` before they rely on any earlier knowledge of the workspace

#### Scenario: Agent learns a lasting fact
- **WHEN** an agent learns something that later sessions need and no repository records
- **THEN** it updates the topic file and the index line, with the date, in a `hull` commit
- **AND** it pushes only when the user asks

#### Scenario: Entry contradicted by the repositories
- **WHEN** an agent finds a memory entry that the repositories contradict
- **THEN** it corrects or removes the entry in the same way, instead of acting on it

#### Scenario: Harness with a private memory
- **WHEN** an agent's harness offers a private memory, such as Claude Code's project memory
- **THEN** the agent writes nothing there, and records the note in the shared memory, naming the harness when the note applies only to it

#### Scenario: Instruction only in a harness-specific file
- **WHEN** an instruction for the agents exists only in a file that one harness reads
- **THEN** it is added to `AGENTS.md` or to the shared memory, so that every CLI reads it

#### Scenario: Session starts in a kit
- **WHEN** an agent starts in a toolchain kit checkout, such as Codex in `go-toolchain`
- **THEN** the block directs it to `hull/openspec/workspace-history/memory/README.md` before it relies on any earlier knowledge of the workspace

### Requirement: The block directs agents to the update admission policy
The family workspace block SHALL state that a pinned upstream input changes only to a release that the update admission policy admits. It SHALL name the section of `hull/docs/propagation.md` that describes the procedure.

#### Scenario: Agent asked to update a component
- **WHEN** an agent in a toolchain kit or in the monorepo is asked to update a pinned upstream input
- **THEN** the block directs it to the policy's procedure before it chooses a version

#### Scenario: Same rule everywhere
- **WHEN** `tools/parity.py check` runs after the rule is added and the block is synced
- **THEN** the block, with the rule, is identical in the monorepo, in the eleven toolchain kits and in the workspace root
