## MODIFIED Requirements

### Requirement: Runtime suites run in parallel on one engine
The runtime suites of every product test tree, run through `tools/product-tests.py` or inside an assembled product tree, SHALL name each run's workspace uniquely, so that the sessions they launch from it never share a name prefix with another run's. A check of remaining containers or engines SHALL match only the names derived from its own run's workspace. Sessions of a qualification gate keep the gate's own workspace name; the launcher resolves their name collisions.

#### Scenario: Two runner modes at the same time
- **WHEN** `python3 -I tools/product-tests.py --product hull-core --mode network` and `python3 -I tools/product-tests.py --product hull-core --mode qualification` run at the same time on one engine
- **THEN** the sessions each suite launches from its workspace take names with different prefixes, and a collision between the two runs' gate sessions ends in a started session, not a failed launch

#### Scenario: Cleanup check beside another run
- **WHEN** the runtime suite checks that its session left no container, while another run's session container exists on the engine
- **THEN** the check passes, because it matches only its own workspace's names
