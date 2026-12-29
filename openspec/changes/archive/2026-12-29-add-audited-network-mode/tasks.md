# Tasks

Work in `hull-core` only, on the branch `add-audited-network-mode`.

**Session rules:**

- **Scratch.** Session scratch (scripts, logs, `HULL_TEST_TMPDIR`) goes under
  `.scratch/add-audited-network-mode/` in the workspace root, with one
  subdirectory and one log per run or subagent. `HULL_TEST_TMPDIR` is a new
  `0700` directory there, with a short name such as `u-<name>`. Remove only
  the runner's own subdirectories once the record holds their results, and
  keep the unit brief.
- **Unit runs.** Every run passes `-B` to Python, sets `HULL_TEST_TMPDIR` to a
  new private directory, and removes `/usr/local/bin` from `PATH`
  (`session-environment.md` in the shared memory).
- **Python 3.9.** These host-side modules and their tests stay compatible with
  Python 3.9: `setup/netlog.py`, `setup/engine.py`, `setup/common.py`,
  `setup/setup.py`, `setup/smoke.py`, `network/session.py`,
  `network/control.py`, `network/qualify.py` and
  `network/qualification_records.py`. That means no `match`, no runtime
  `X | Y` annotations and no `asyncio.timeout`. Run their unit modules on
  Python 3.9 (Rocky Linux 9 or AL2023 image) and on the session's Python.
- **Subagents.** Independent checks run in parallel subagents on a cheaper,
  faster model. Each one gets a prepared script with its own scratch
  directory, log and `timeout 590`. Read every log yourself before you record
  a result. At most two containers run at once.
- **Unavailable checks.** A check that the session cannot run is recorded in
  `docs/validation.md` as unavailable with its reason, never as a pass.
- **Never edit by hand:**
  - a main spec in `openspec/specs/`;
  - any wrapper checkout;
  - a rendered file. `help/*.txt`, the fixture help copies and the rendered
    docs come only from `tools/render_docs.py`.
- **No guard change.** `network/guard.c`, `network/guard_landlock.h` and
  `network/guard_seccomp.h` stay unchanged (design D2).
- **No revision change.** `network/revisions.py` and the qualification
  `REVISION` stay unchanged (design D9).
- Name no AI model in any file: write "a cheaper, faster model".

## 1. Branch and planning commit

- [x] 1.1 Create the branch and commit the plan:
  - Confirm that `hull-core` is clean on `main` at `294b8210`, apart from the untracked `openspec/changes/add-audited-network-mode/`.
  - Run `git switch -c add-audited-network-mode main`.
  - Stage only the change directory, run `python3 -I -B .github/scripts/privacy.py staged`, and commit it as `Propose add-audited-network-mode`.

  Verify that `openspec validate add-audited-network-mode --strict` reports no error or warning, that `git status` is clean, and that `git log --oneline -2` shows the commit on top of `294b8210`.
- [x] 1.2 Run `python3 -I tools/select-tests.py` for the files that the proposal's Impact section names. Keep its output and `map sha256` in the scratch log for the record (task 9.3). Verify that the log holds the output.
- [x] 1.3 Commit the plan revision that answers the verification of `b76a6042` (design D8 and D10; tasks 5.3, 6.1, 6.3 and 9.5 to 9.7):
  - Confirm that `hull-core` is on `add-audited-network-mode` at `b76a6042`, with changes only under `openspec/changes/add-audited-network-mode/`.
  - Stage only `design.md` and `tasks.md` of the change, run `python3 -I -B .github/scripts/privacy.py staged`, and commit them as `Revise add-audited-network-mode qualification plan`.

  Verify that `openspec validate add-audited-network-mode --strict` reports no error or warning and that `git status` is clean.

## 2. Mode plumbing, guard mapping and trusted identity

- [x] 2.1 In `launcher/core.sh` (design D1, D5):
  - Accept `audited` in both mode validation branches, and list it in the invalid-mode message.
  - Set `restricted=1` and `egress_enabled=1` for it, and reuse mirror mode's runtime-directory and egress-image guidance.
  - Add an `egress_modes` case pattern and use it where the core tests for mirror and provider together.
  - Change the offline local-endpoint notice to "mirror, audited or provider".

  Extend `tests/test_launcher.py`:
  - the `audited` launch in the reference and fixture agent profiles, reporting `network mode=audited`;
  - the guidance with the runtime directory or the image missing, before any engine query;
  - the unknown-mode message naming `audited`;
  - the mirror, ACL and local snapshots and the netlog activation in an `audited` launch;
  - `AGENT_RESTRICTED_ENV` applied, and no `AGENT_PROVIDER_ENV` and no credential reservation, with a credential forwarded through `<P>_ENV_VARS` and `HTTPS_PROXY` still skipped;
  - the offline notice text.

  Verify with `python3 -B tools/parallel_tests.py -k Launcher test_launcher`, `bash -n launcher/core.sh` and `bash tools/shellcheck.sh .`.
- [x] 2.2 In `network/session.py` (design D2, D4):
  - Add `EGRESS_MODES = ('mirror', 'audited', 'provider')`.
  - Add `audited` to the `prepare`, `start` and `agent-args` choices.
  - Pass `--mode` to `control_command` for every egress mode.
  - Apply the mirror-mode validation to `audited`, and allow the mirror cache.
  - In `agent-args`, map `audited` to the guard argument `--mirror`, with the transport and relay mounts, the proxy variables and `--mirror-with-provider`.
  - In `start`, write `mirror.json` for `audited` probes.

  Extend `tests/test_session.py`:
  - the `audited` agent command holding `--mirror -- ... --mirror-with-provider`;
  - its proxy variables;
  - a provider policy or profile refused for `audited` before any container operation;
  - the mirror cache accepted.

  Verify with `python3 -B tools/parallel_tests.py test_session` on Python 3.9 and on the session's Python, and with `git diff --stat main -- network/guard.c network/guard_landlock.h network/guard_seccomp.h` printing nothing.
- [x] 2.3 In `network/control.py` (design D4), treat `audited` like `mirror` in `snapshot`:
  - no policy;
  - the mirror snapshot required;
  - the ACL, local and cache inputs accepted;
  - `policy_identity = 'audited'` and `identity['mode'] = 'audited'`.

  Extend `tests/test_session.py`:
  - the manifest and the readiness identity `audited mirror=... mode=audited ca=... local=...`, with and without ACLs;
  - an `audited` snapshot without the mirror snapshot refused;
  - the identities of `mirror` and `audited` differing for the same inputs.

  Verify with `python3 -B tools/parallel_tests.py test_session test_qualification` on Python 3.9 and on the session's Python.

## 3. Public HTTPS rule in the trusted proxy

- [x] 3.1 In `network/proxy.py` (design D3), add these keyword arguments to `Proxy`: `audited=False`, and `audited_fixture` with an empty mapping as default. In `tunnel()`, add step 3 after the tunnel grants and the local endpoints:
  - an IP literal gives `invalid-request`;
  - a port other than 443 gives `policy-denied` before any resolution;
  - a DNS name on 443 is admitted with an empty ID and `expected = host`.

  In `resolve_route()`, resolve step-3 tunnels with `exception = self.audited_fixture.get((host, 443))` and `local=False`. Leave `http_forward()` unchanged.

  Extend `tests/test_tls_proxy.py`, using an injected resolver:
  - a public answer admitted with a matching SNI;
  - a mismatched initial or retried SNI, ECH, GREASE ECH, a retired ESNI and a plaintext client, each refused with zero upstream bytes;
  - a private, a loopback, a link-local, a metadata and a mixed answer, each refused with `unsafe-address` without any connection;
  - `:8443` refused with `policy-denied` and no resolver call;
  - `93.184.215.14:443` refused with `invalid-request`;
  - the `open` and `closed` records with an empty ID.

  Verify with `python3 -B tools/parallel_tests.py test_tls_proxy test_tls_client_hello`.
- [x] 3.2 Cover the precedence of design D3 in `tests/test_tls_proxy.py` and `tests/test_local_forward.py`:
  - a declared `https://llm.lan:443` with a private answer admitted under the local class, with its endpoint ID;
  - a declared `https://192.168.1.50:443` admitted without a server name, and refused with one;
  - a declared `http://llm.lan:443` refused with `local-scheme` even when the resolver offers a public answer;
  - a tunnel grant for `github.com` keeping its grant ID;
  - a tunnel grant plus a local endpoint on the same host and port following the grant;
  - `GET http://example.org/` refused with `policy-denied`, zero upstream bytes and a denied `http` record;
  - a declared `http://` endpoint still forwarded.

  Verify with `python3 -B tools/parallel_tests.py test_tls_proxy test_local_forward`.
- [x] 3.3 In `proxy.main()` (design D4, D10):
  - Accept the mode `audited` and check it against `EGRESS_MODE` and `manifest['mode']`.
  - Load the mirror, ACL and local snapshots as in mirror mode, and build `Proxy(..., audited=True)`.
  - Add the keyword argument `audited_fixture=None`, refused outside `audited` mode, and refuse `connect_fixture` in `audited` mode.

  Extend `tests/test_tls_proxy.py`:
  - the readiness line of an `audited` manifest;
  - a mode mismatch between manifest and environment failing before readiness;
  - `audited_fixture` refused in `mirror` mode;
  - the production entry passing no fixture.

  Verify with `python3 -B tools/parallel_tests.py test_tls_proxy test_image_pins`.

## 4. Engine proxy settings

- [x] 4.1 In `setup/engine.py` (design D6):
  - Add `PROXY_URL` and `NO_PROXY`.
  - Add `container_options(..., egress=False)`, which adds `--env` for the six fixed settings when true and keeps `--http-proxy=false`.
  - Accept `--egress 1` in `parse_options` and the `options` usage, and refuse any other value.

  In `launcher/core.sh` `core_engine_start`, pass `--egress 1` when `egress_enabled` is set.

  Extend `tests/test_engine.py`:
  - the exact six settings and `--http-proxy=false` with `egress=True`;
  - no proxy setting by default;
  - `--egress 0` and a missing value refused;
  - the constants equal to `network/session.py` `PROXY_URL` and `LOCAL`.

  Extend `tests/test_launcher.py` with the engine options in `mirror`, `audited` and `provider` launches, and none in `offline` and `unrestricted` launches.

  Verify with `python3 -B tools/parallel_tests.py test_engine test_launcher` on Python 3.9 and on the session's Python, and with `bash tools/shellcheck.sh .`.
- [x] 4.2 Set `http_proxy = false` in `[containers]` of `launcher/engine/containers.conf`, with a comment that names design D6. Extend `tests/test_engine.py` with a check of the setting. Verify with `python3 -B tools/parallel_tests.py test_engine test_image_pins`.
- [x] 4.3 Extend `tests/engine_runtime_cases.py` with an egress-session case through the production guard, relay and proxy, using the controlled qualification peer or a private-address engine network, never the Internet:
  - the engine's `.Config.Env` holding exactly the six settings and no caller proxy variable;
  - the readiness probe succeeding with no proxy record;
  - a nested container without options holding no proxy variable;
  - a `--network=host` build `RUN` step reaching `127.0.0.1:18080`. Record whether it received the proxy variables by default (design D7).

  Run the engine runtime cases through the runner mode that `select-tests.py` printed, and record each result, or its unavailability with the reason, for task 9.3.

## 5. Traffic summary

- [x] 5.1 Add `--summary` to `setup/netlog.py` (design D8):
  - grouping, counting and skipping rules;
  - the readable and the `--json` forms;
  - the notices on stderr;
  - the empty-log message;
  - the new `USAGE`;
  - `NONE` naming `mirror`, `audited` and `provider`;
  - the refusals with `--follow` and `--denied`.

  Extend `tests/test_netlog.py` with every scenario of "Traffic summary":
  - a mixed log with 40 mirror reads, 2 ACL denials and 12 tunnels;
  - 3 opening rows, 2 closing rows and 1 TLS rejection;
  - an incomplete last line;
  - the truncation marker;
  - a non-object line;
  - a `bool` port and a missing time;
  - a log with only the marker;
  - `--json` parsed line by line;
  - `--session <n>`;
  - both refused combinations.

  Verify with `python3 -B tools/parallel_tests.py test_netlog` on Python 3.9 and on the session's Python.
- [x] 5.2 Update `docs/templates/help/netlog.txt.tmpl` with the "Traffic summary help" scenario of `wrapper-help`, and run `python3 -I tools/render_docs.py`. Verify with `python3 -I tools/render_docs.py --check` and `python3 -B tools/parallel_tests.py test_render_docs`.
- [x] 5.3 In `setup/netlog.py` `summary()`, catch `RecursionError` together with `ValueError` and `PolicyError` where a line is parsed, and count that line as skipped (design D8). Extend `tests/test_netlog.py` with a log holding one valid record, then a line of 100000 nested `[`, then another valid record. The summary must count both valid records and report one skipped line, with exit status 0. Verify with `python3 -B tools/parallel_tests.py test_netlog` on Python 3.9 and on the session's Python.

## 6. Qualification

- [x] 6.1 In `network/qualification_records.py` (design D10):
  - Replace the `provider` and `mirror` arguments of `expected_checks` with `mode`, and update every caller.
  - Add `AUDITED_CHECKS`.
  - Accept `audited` in the `fingerprint` mode list.

  Fix the qualification input so the non-TLS `audited` phases can run (design D10, Fixture):
  - In `network/qualify.py`, move the input construction of `Gate.case()` into one helper that `case()` itself uses. It writes `audited: true` in every phase of an `audited` gate (`shared`, `isolated` and `tls`), and `mirror: true` only in the `tls` phase.
  - In `network/control.py` `fixed_qualification_input`, require `audited` to be true exactly when the mode is `audited`. Require `mirror` to be true when the mode is `audited` and `tls` is true. Keep refusing `mirror: true` with `tls: false` in every mode. Remove the rule that requires `tls` on every `audited` input.

  Extend `tests/test_qualification.py`:
  - the check list of each mode;
  - an `audited` report not satisfying `mirror` or `provider`, and the reverse;
  - a contract test that builds every phase's input through the helper, for `offline`, `mirror`, `audited` and `provider`, and for `shared`, `isolated` and, in egress modes, `tls`, and asserts that `control.fixed_qualification_input` accepts each one;
  - refusals of `mirror: true` with `tls: false`, of `audited: true` in each other mode, of `audited: false` or a missing `audited` in `audited` mode, and of an `audited` TLS input without `mirror: true`.

  Verify with `python3 -B tools/parallel_tests.py test_qualification test_session` on Python 3.9 and on the session's Python.
- [x] 6.2 Implement the `audited` fixture (design D10):
  - `qualify.py case()` writes the `audited` `connect.json` and the qualification input;
  - `session.py start` checks `connect.json` as a trusted file for `audited` probes;
  - `qualification_proxy.py` reads `connect.json` only in `audited` mode, passes `audited_fixture`, and resolves `qualification.invalid:443` and `qualification-unsafe.invalid:443` to the peer at `127.0.0.1:8443`;
  - `qualify.py main` accepts `--mode audited`.

  Extend `tests/test_qualification.py`:
  - a tampered `connect.json` refused;
  - the fixture never passed in `mirror` or `provider` mode;
  - `--mode audited` accepted.

  Verify with `python3 -B tools/parallel_tests.py test_qualification test_tls_proxy`.
- [x] 6.3 Implement the `audited` probe sequence in `network/qualification_probe.py`, and the gate checks in `network/qualify.py` (design D10, the probe and gate tables):
  - the counters;
  - the post-TLS evidence window, with a message that names the leaking probe;
  - the record checks through `unique_object`;
  - the mirror evidence.

  Update `verify_audited_records` to the exact counts of the D10 gate table. These replace the "exactly one" rule for the tunnel rows:
  - 2 `open` and 2 `closed` `connect` rows for `qualification.invalid:443` with an empty ID;
  - of those `closed` rows, exactly 1 with `bytes_out > 0` and exactly 1 with `bytes_out == 0` and `bytes_in == 0`;
  - 1 `tls-identity` denial for `qualification.invalid:443`;
  - 1 row for each of the four other denials.

  A failure names the group and the count found.

  In `engine_case`, pass `egress=(mode in EGRESS_MODES)`, and verify the engine's environment and the nested probe container's environment.

  Extend `tests/test_qualification.py`:
  - each probe's expected status;
  - a leak of one connection or one byte in the window failing without a report;
  - `audited_traffic_rows` updated to the real rows: two `open` rows, the `tls-identity` denial, two `closed` rows (one with bytes, one with zero bytes), and the four other denials;
  - negative variants of those rows, each failing closed with its group named:
    - a missing `open`, `closed` or denial row;
    - a duplicated row in each group;
    - a malformed row (a duplicate key, a non-object, an extra field, a `bool` port);
    - wrong byte counts (both `closed` rows with bytes, both with zero bytes, and a mismatch row with `bytes_in > 0`);
  - an engine environment with a seventh proxy variable failing;
  - an offline engine with a proxy variable failing.

  Add an end-to-end contract test to `tests/test_tls_proxy.py`, next to `AuditedProxyTests`. It drives the real `audited` `Proxy` through `ProxyHarness`, with the qualification fixture exception, a local TLS peer and the fixture resolver:
  - a positive TLS tunnel and a mismatched-SNI tunnel to `qualification.invalid:443`;
  - the four denied probes (`qualification-denied.invalid:8443`, `qualification-unsafe.invalid:443`, `127.0.0.1:443`, and plain HTTP to `qualification.invalid:8443`);
  - the resulting `traffic.jsonl` fed to `qualify.Gate.verify_audited_records`, which must accept it.

  Verify with `python3 -B tools/parallel_tests.py test_qualification test_tls_proxy` on Python 3.9 for `test_qualification` and on the session's Python for both.
- [x] 6.4 Run `bash tests/run-runtime.sh --qualification` with `audited` among the modes. Run `bash tests/run-runtime.sh --network`, extended in `tests/test_network_runtime.py` with an `audited` session:
  - a fixture tunnel on 443;
  - a denied `:8443` and a denied plain-HTTP request;
  - a direct socket still denied;
  - a mirror read;
  - a declared local endpoint reached;
  - `--hull-netlog --summary` over that session's log.

  Record each result, or its unavailability with the reason, for task 9.3.

## 7. Setup and platform entries

- [x] 7.1 In `setup/common.py` and `setup/setup.py` (design D11):
  - Add `EGRESS_MODES` and the full mode tuple, and use them in the schema, the saved-preference checks and every egress branch.
  - Add `audited` to `NETWORK_MODES`.
  - Write the explanation texts, with `unrestricted` as the emergency fallback.
  - Add the `audited` acknowledgement: asked on first selection, recorded after an explicit yes, and returning to network selection on a decline.
  - Ask the authentication question for `audited`, and make `authenticate()` treat it like `unrestricted`.

  Extend `tests/test_setup.py`:
  - each scenario of "Audited mode in setup";
  - the "First setup choices" and "Previously saved network mode" scenarios;
  - basic setup unchanged;
  - the saved `audited` preference launching through the managed launcher;
  - a test that `setup/common.py` `EGRESS_MODES` equals `network/session.py` `EGRESS_MODES`.

  Verify with `python3 -B tools/parallel_tests.py test_setup` on Python 3.9 and on the session's Python.
- [x] 7.2 In `setup/smoke.py`, add the `audited` deny path of design D11. Extend the smoke cases in `tests/test_setup.py`. Verify with `python3 -B tools/parallel_tests.py test_setup`.
- [x] 7.3 Platform entries:
  - Add `audited` to `$modeList` in `launcher/windows/core.ps1` and to the literal in `tests/windows/shim_tests.ps1`, with a forwarding case.
  - Add a case to `tests/test_macos_launcher.py` asserting that `<P>_NETWORK=audited` reaches the guest unchanged.

  Verify with `bash tools/powershell.sh .` and `python3 -B tools/parallel_tests.py test_macos_launcher test_windows_enter`.

## 8. Documentation, inventories and changelog

- [x] 8.1 Update the renderer and the templates (design D12):
  - In `tools/render_docs.py`, update `_help_network` and add the `audited` row of `_network_and_auth_section`.
  - In `docs/templates/README.md.tmpl`, merge the mode sentence with the local-endpoint paragraph, so the template stays at or under 91 lines.
  - Update the security, mirrors and toolchains templates, the README anchor of the renamed mirrors heading, and the disclosure of "Audited mode disclosure and the emergency fallback".
  - Add a check to `tests/test_render_docs.py` that the README template has no more lines than on `main`.

  Run `python3 -I tools/render_docs.py`. Verify with `python3 -I tools/render_docs.py --check`, `python3 -B tools/parallel_tests.py test_render_docs`, and `wc -l docs/templates/README.md.tmpl` printing at most 91.
- [x] 8.2 Update the other documents:
  - `docs/network-contract.md`: the `audited` row of the mode table, the public rule and its precedence, the readiness identity, and the engine section with the pull and build behavior of design D6 and D7;
  - `network/README.md`: the readiness line and the public rule;
  - `CHANGELOG.md`: an `Unreleased` entry naming the setup rerun, the proxy and engine image rebuilds and the requalification.

  Verify with `python3 -B tools/parallel_tests.py test_alignment test_parity`.
- [x] 8.3 Add `audited-network-mode` to the `product` list of `tools/spec-classes.json`, in alphabetical order. Verify with `python3 -B tools/parallel_tests.py test_parity test_areas test_alignment` and `python3 -I tools/select-tests.py` for the changed files.

## 9. Integration verification and record

- [x] 9.1 Run what `python3 -I tools/select-tests.py` prints for the changed files, with independent checks in parallel subagents on a cheaper, faster model. Each check has its own prepared script, scratch directory and log under `.scratch/add-audited-network-mode/`. Run the host-side modules on Python 3.9 as well. Also run:
  - `git diff --check main`;
  - `python3 -I tools/legacy-names.py .`;
  - `bash tools/shellcheck.sh .` and `bash tools/powershell.sh .`;
  - `openspec validate add-audited-network-mode --strict`.

  Verify each report against its log, and confirm that no failure is caused by the change.
- [x] 9.2 Check that `git diff --stat main...HEAD` touches no file under `openspec/specs/`, no wrapper checkout, no guard source and no line of `network/revisions.py`. Check that no artifact names an AI model.
- [x] 9.3 Add the record to `docs/validation.md`, at the top, below the title, headed `## Change: add-audited-network-mode (<date>)`, with actual evidence:
  - the starting state (`main` at `294b8210`) and the session;
  - the `select-tests.py` output and `map sha256`;
  - the unit results on the session's Python and on Python 3.9;
  - the runtime, engine and qualification results of tasks 4.3 and 6.4, each as passed, failed or unavailable with its reason;
  - the observed build-step behavior of design D7;
  - the maintenance note: setup rebuilds the proxy and engine images, and every restricted installation requalifies, with unchanged revisions;
  - the checks that shared an engine;
  - a "Follow-up after closure (pending)" list.

  Commit the implementation in focused commits and the record as `Record add-audited-network-mode`, each after `python3 -I -B .github/scripts/privacy.py staged`. Verify that `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes and that `git status` is clean.
- [x] 9.4 Remove the runner's own scratch subdirectories under `.scratch/add-audited-network-mode/`, keeping the unit brief. Verify that they no longer exist.
- [x] 9.5 After tasks 5.3, 6.1 and 6.3, run again what `python3 -I tools/select-tests.py` prints for the files they change, with the same subagent, scratch and log rules as task 9.1, and the host-side modules on Python 3.9 as well. Also run:
  - `git diff --check main`;
  - `openspec validate add-audited-network-mode --strict`;
  - `bash tests/run-runtime.sh --qualification` with `audited` among the modes, so that all three `audited` phases run.

  Record each result, or its unavailability with the reason. Verify each report against its log, and confirm that no failure is caused by the change.
- [x] 9.6 Update the record of task 9.3 in `docs/validation.md`. Add a "Verification fixes" part that holds:
  - the verification of `b76a6042` and its two defects: the non-TLS `audited` qualification inputs refused, and the gate's tunnel row counts not matching the real proxy;
  - the netlog `RecursionError` polish;
  - the fixes and the new tests;
  - the results of task 9.5;
  - the updated "Follow-up after closure (pending)" list.

  Commit the fixes in focused commits and the record as `Update add-audited-network-mode record`, each after `python3 -I -B .github/scripts/privacy.py staged`. Verify that `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes, that `git status` is clean, and that `git diff --stat main...HEAD` still touches no file under `openspec/specs/`, no guard source and no line of `network/revisions.py`.
- [x] 9.7 Remove the runner's own scratch subdirectories under `.scratch/add-audited-network-mode/`, keeping the unit brief. Verify that they no longer exist. Stop here: the runner does not sync specs, archive, merge, tag, propagate, update the shared memory, delete the branch or push.

## Follow-up after closure

- The runner modes `--network`, `--qualification` and `--network-policy`, and the engine runtime cases, on WSL and on the macOS Podman Machine, at the next product release's host runs.
- An operator check of an `audited` session with real public hosts: a web fetch, a release download and a `podman pull` from a public registry in the session engine, each reviewed with `--hull-netlog --summary`.
- An operator check of a `podman pull` in a `mirror` session with a tunnel grant for a registry host, and its refusal without one.
- `<P>_NETWORK=audited` through the managed macOS command, and through the Windows entry on Windows PowerShell 5.1.
- An agent wrapper's `audited` session with real authentication, after its adoption.
- Adoption of the next reference tag by the six wrappers, each with its checklist. This includes aligning the wrappers' own mode-dependent hooks, such as provider URL settings.

## Workflow follow-up

- Run `openspec-verify-change` on the branch, and revise the plan through `openspec-update-change` if needed.
- Sync the deltas into `openspec/specs/`, then archive the change. The deltas are the new `audited-network-mode` spec, plus `network-egress`, `local-egress-endpoints`, `egress-traffic-log`, `session-container-engine`, `container-launcher`, `container-setup`, `windows-launcher` and `wrapper-help`.
- Merge `add-audited-network-mode` into `main` with `--no-ff` as `Merge add-audited-network-mode`, and run `privacy.py check` on `main`.
- Record the merge and the pending host follow-ups in the shared memory through a `hull-core` commit.
- Push only when the user asks.
