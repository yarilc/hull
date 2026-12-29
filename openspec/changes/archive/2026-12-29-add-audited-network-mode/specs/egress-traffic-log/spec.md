## ADDED Requirements

### Requirement: Traffic summary
`--hull-netlog --summary` SHALL summarize every record of the log the command selects, with `--session <n>` and `--json` as for the record view, and SHALL be refused with `--follow` or `--denied`. Groups SHALL be by kind, host and port, with allowed, denied and failed counts, tunnels still open, total bytes in each direction, first and last time, reason codes and IDs. A tunnel's opening and closing records SHALL count as one admitted tunnel. The command SHALL change no store.

#### Scenario: Summary of a session
- **WHEN** the selected log holds 40 allowed mirror reads of `registry.npmjs.org:443`, 2 denied ACL reads and the records of 12 tunnels to `docs.example.org:443`
- **THEN** the summary prints one line per group with its counts, bytes in each direction, first and last time and reasons, then one totals line

#### Scenario: Tunnel records counted once
- **WHEN** a group holds 3 opening `connect` records, 2 closing records and 1 TLS rejection written after one of the openings
- **THEN** the group shows 3 allowed tunnels, 1 denial and 1 tunnel still open, and its bytes are the sums of the closing records

#### Scenario: Running session
- **WHEN** the operator runs `--hull-netlog --summary` while the selected session is still writing its log
- **THEN** the summary covers the complete records written so far and ignores an incomplete last line

#### Scenario: Truncated log
- **WHEN** the selected log ends with the truncation marker
- **THEN** the summary states that the log reached its size limit and that later traffic is missing

#### Scenario: Unreadable records
- **WHEN** the selected log holds a line that is not a JSON object, or a record without a valid time or port
- **THEN** the summary skips it and states how many records it skipped

#### Scenario: Machine-readable summary
- **WHEN** the operator runs `--hull-netlog --summary --json`
- **THEN** each group is printed as one JSON object with its kind, host, port, allowed, denied, failed and open counts, bytes in each direction, first and last time, reasons and IDs, and no totals line is printed

#### Scenario: Log without records
- **WHEN** the selected log holds no record other than the truncation marker
- **THEN** the command states that the log has no records and exits successfully

#### Scenario: Refused combinations
- **WHEN** the operator runs `--hull-netlog --summary --follow` or `--hull-netlog --summary --denied`
- **THEN** the command fails with usage guidance and reads no log
