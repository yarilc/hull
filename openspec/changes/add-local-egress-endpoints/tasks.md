# Tasks

Work in `hull-core` only, on the branch `add-local-egress-endpoints`.

**Session rules:**

- **Scratch.** Session scratch (scripts, logs, `HULL_TEST_TMPDIR`, baseline
  archives) goes under `.scratch/add-local-egress-endpoints/` in the
  workspace root, with one subdirectory and one log per run or subagent.
  `HULL_TEST_TMPDIR` is a new `0700` directory there, with a short name such
  as `u-<name>`. Remove only the runner's own subdirectories once the record
  holds their results.
- **Unit runs.** Every run passes `-B` to Python, sets `HULL_TEST_TMPDIR` to a
  new private directory, and removes `/usr/local/bin` from `PATH`
  (`session-environment.md` in the shared memory).
- **Python 3.9.** Host-side modules and their tests (`setup/local.py`,
  `network/local_endpoints.py`, `network/policy.py`, `network/control.py`,
  `setup/netlog.py`, `setup/common.py`) stay compatible with Python 3.9:
  no `match`, no runtime `X | Y` annotations, no `asyncio.timeout`. Run
  their unit modules on Python 3.9 (Rocky Linux 9 or AL2023 image) as well
  as on the session's Python 3.11 or 3.12.
- **Subagents.** Independent checks run in parallel subagents on a cheaper,
  faster model. Each one gets a prepared script with its own scratch
  directory, log and `timeout 590`. Read every log yourself before you record
  a result. At most two containers run at once.
- **Unavailable checks.** A check that the session cannot run is recorded in
  `docs/validation.md` as unavailable with its reason, never as a pass.
- **Never edit** a main spec in `openspec/specs/`, any wrapper checkout, or a
  rendered file by hand. `help/*.txt`, the fixture help copies and the
  rendered docs come only from `tools/render_docs.py`.
- **No guard change.** `network/guard.c`, `network/guard_landlock.h` and
  `network/guard_seccomp.h` stay unchanged (design D5).
- Name no AI model in any file: write "a cheaper, faster model".

## 1. Branch and planning commit

- [ ] 1.1 Confirm that `hull-core` is clean on `main` at `083800ab`, apart from the untracked `openspec/changes/add-local-egress-endpoints/`, then run `git switch -c add-local-egress-endpoints main`. Stage only the change directory, run `python3 -I -B .github/scripts/privacy.py staged`, and commit it as `Propose add-local-egress-endpoints`. Verify that `openspec validate add-local-egress-endpoints --strict` reports no error or warning, that `git status` is clean, and that `git log --oneline -2` shows the commit on top of `083800ab`.
- [ ] 1.2 Run `python3 -I tools/select-tests.py` for the files that the proposal's Impact section names, and keep its output and `map sha256` in the scratch log for the record (task 8.3). Verify that the log holds the output.

## 2. Endpoint validator, store and host command

- [ ] 2.1 Add `network/local_endpoints.py` (design D1, D2, D4), using only the standard library and Python 3.9 syntax:
  - `endpoint(text)` parses and normalizes an endpoint;
  - `entry(text)` builds `{id, url}` with `mirror_policy.acl_id('local:' + url)`;
  - `snapshot(value)` validates a snapshot: at most 64 entries, unique IDs, one scheme per host and port, each entry equal to its recomputed entry;
  - `local_address(ip)` implements the D4 allowlist and metadata exclusions;
  - `literal(host)` tells an IP literal from a name.

  Refusals name the violated rule and never echo more than the normalized host. Add `tests/test_local_endpoints.py` with the accepted and refused forms of "Local endpoint validation", every row of the D4 table, the IPv4-mapped, IPv6 link-local, public and numeric-name cases (`127.1`, `0x7f.1`, `3232235777`), and snapshot tampering. Verify with `python3 -B tools/parallel_tests.py test_local_endpoints` on Python 3.9 and on the session's Python.
- [ ] 2.2 Add `setup/local.py` (design D1) with the store path rule, `outside_mounts`, private directory and file checks (symlink, link count, owner, mode, drvfs), atomic `0600` writes under `mirrors.library_lock`, and the operations `add`, `list`, `remove`, `snapshot --writable ...` (banner on stderr, JSON on stdout) and `count --writable ...`. Print the disclosure of "Local endpoint risk disclosure" on `add`, `list` and in the banner. Usage errors mention `help`. Add `tests/test_local.py` with cases for every scenario of "Global host-managed local endpoint store", "Local endpoint command", "Local endpoint validation" (the duplicate, the other-scheme and the store-limit refusals) and "Local endpoint risk disclosure". Verify with `python3 -B tools/parallel_tests.py test_local` on Python 3.9 and on the session's Python.
- [ ] 2.3 Add `shared/local` to `allowed_host_sandbox_mount` in `setup/common.py`, and update its docstring. Add `setup/local.py`, `network/local_endpoints.py` and `help/local.txt` to `MANIFEST`. Extend the shared-directory and state-mount refusal cases in `tests/test_setup.py` and `tests/test_macos_launcher.py` for `shared/local/`, including a mixed-case path on a drive mount. Verify with `python3 -B tools/parallel_tests.py test_setup test_macos_launcher`.
- [ ] 2.4 Wire `--hull-local` into the entries (design D12):
  - in `launcher/core.sh`: the help case, the first-argument dispatch to `setup/local.py` (refusing `snapshot` and `count` as subcommands, like `--hull-acl`) and the "must be the first argument" refusal;
  - `HOST_COMMANDS` in `setup/launch.py`;
  - `HELP_TOPICS` in `launcher/macos/entry.py`;
  - `$helpTopics` in `launcher/windows/core.ps1`.

  Add cases to:
  - `tests/test_launcher.py`: the dispatch, the position refusal, and help without Python;
  - `tests/test_setup_wrapper.py` or `tests/test_setup.py`: managed pass-through without saved worktree options;
  - `tests/test_macos_launcher.py`: forwarding of `--hull-local add http://192.168.1.50:11434` and the help topic;
  - `tests/windows/shim_tests.ps1`: forwarding, and help with the machine stopped.

  Verify with `python3 -B tools/parallel_tests.py test_launcher test_setup test_macos_launcher`, `bash -n launcher/core.sh`, `bash tools/shellcheck.sh .` and `bash tools/powershell.sh .`.
- [ ] 2.5 Add `docs/templates/help/local.txt.tmpl`, with the content of the "Local endpoint help" scenario. Add the `--hull-local` row to the management command table and the help line in `tools/render_docs.py`. Run `python3 -I tools/render_docs.py` to produce `help/local.txt` and the fixture copies `tests/fixtures/{agent,shell-agent}/help/local.txt`. List both fixture copies literally in `tests/test_alignment.py` `SHARED_TESTS`. Verify with `python3 -I tools/render_docs.py --check`, `python3 -B tools/parallel_tests.py test_render_docs test_alignment test_propagate`, and a check that `tools/propagate.py` still reads `SHARED_TESTS` with `ast.literal_eval`.

## 3. Multiplex stream kind, relay and revisions

- [ ] 3.1 In `network/revisions.py`, set `MUX_PROTOCOL = 3` and add `GUARD_MUX = 2` with its comment (design D5). In `tests/test_guard.py` `GuardRevisionSource`, assert that the `mux=(\d+)` of the `--version` format in `guard.c` equals `GUARD_MUX` and that `GUARD_MUX <= MUX_PROTOCOL`. Replace hard-coded `mux=2` readiness strings in tests with values derived from `MUX_PROTOCOL`, including the readiness corruption in `tests/test_network_runtime.py`. Verify with `python3 -B tools/parallel_tests.py test_guard test_session test_launcher`, and with `git diff --stat main -- network/guard.c network/guard_landlock.h network/guard_seccomp.h` printing nothing.
- [ ] 3.2 In `network/mux.py`, add `HTTP_OPEN = 9` with payload limits `(1, MAX_OPEN)`, an `on_http` handler dispatched like `MIRROR_OPEN`, `Channel.open(..., kind=HTTP_OPEN)`, and the `OPEN_ERR` payload `invalid`. Extend `tests/test_mux.py` and the mux fault fixtures with these cases:
  - an `HTTP_OPEN` admitted and refused;
  - `HTTP_OPEN` counted in `MAX_STREAMS`;
  - an oversized or empty payload as a protocol error;
  - data before admission as a protocol error;
  - an unknown `OPEN_ERR` payload as a protocol error;
  - a magic mismatch between revisions 2 and 3.

  Verify with `python3 -B tools/parallel_tests.py test_mux`.
- [ ] 3.3 In `network/relay.py` (design D6), send `CONNECT` as `OPEN`, unchanged. Send every other three-token request line as `HTTP_OPEN` with the full head, and bridge it after `OPEN_OK` without writing a status line. Map `OPEN_ERR` to `403`, `400` or `502`. Add relay cases to `tests/test_mux.py` or `tests/test_session.py`: a `POST` head with a buffered body prefix reaching the stream intact, each error mapping, and the 8 KiB head limit. Verify with `python3 -B tools/parallel_tests.py test_mux test_session`.
- [ ] 3.4 Update `network/README.md`:
  - the stream kinds and the `OPEN_ERR` payloads;
  - `MUX_PROTOCOL` 3 against the guard's recorded `GUARD_MUX` 2;
  - the readiness line with `local=`.

  Verify that the document names `HTTP_OPEN`, `GUARD_MUX` and `local=`.

## 4. Snapshot, readiness and address class in the trusted path

- [ ] 4.1 In `network/policy.py`, add the keyword-only `local=True` mode to `resolved_addresses()` (design D4): one resolution, and the whole answer refused with `local-address` when any address falls outside the class. Extend `tests/test_network_policy.py` with these cases: a private, a CGNAT, a link-local and a ULA answer; a metadata answer; a loopback answer; a public answer; a mixed answer; and a scoped IPv6 link-local answer. Verify with `python3 -B tools/parallel_tests.py test_network_policy` on Python 3.9 and on the session's Python.
- [ ] 4.2 In `network/control.py` (design D3), add `--local-config`, require it at `<session>/local.json`, revalidate it with `local_endpoints.snapshot`, write `config/local.json` (`0400`), and bind `identity['local']` and ` local=<sha>`. Add `network/local_endpoints.py` to the trusted-path list. In `network/session.py start`, pass `--local-config` when the file exists. Extend `tests/test_session.py` with these cases: the manifest and identity with and without endpoints; a tampered and an oversized snapshot refused; a snapshot outside the session refused; and probes without a local snapshot. Verify with `python3 -B tools/parallel_tests.py test_session test_qualification`.
- [ ] 4.3 In `launcher/core.sh`, run `setup/local.py snapshot` for every non-probe egress launch into `$session_dir/local.json`, next to the ACL snapshot and independent of the mirror snapshot. Add `core_inactive_local_notice` for offline launches. Extend `tests/test_launcher.py` with these cases: the snapshot in mirror and provider launches; the offline notice with 2 endpoints; no read in unrestricted mode; and an unsafe store stopping an egress launch before the agent. Verify with `python3 -B tools/parallel_tests.py -k Launcher test_launcher` and `bash tools/shellcheck.sh .`.
- [ ] 4.4 In `network/proxy.py` `main()`, read `/config/local.json` when `'local' in manifest`, verify its digest, and pass the endpoints to `Proxy(local=...)`. Require `protocol == 3` through `validate_manifest`. In `network/Containerfile`, copy `local_endpoints.py`. Extend `tests/test_tls_proxy.py` with these cases: a digest mismatch failing before readiness; the readiness line with `local=`; and a manifest of protocol 2 refused. Verify with `python3 -B tools/parallel_tests.py test_tls_proxy test_image_pins`.

## 5. Proxy forward path, HTTPS tunnels and records

- [ ] 5.1 Add the plain-HTTP head parser and grant lookup to `network/proxy.py` (design D7, steps 1 to 3), with the fixed reason codes `invalid-request`, `policy-denied`, `local-scheme` and `local-address`. Add `tests/test_local_forward.py` with cases for every scenario of these requirements:
  - "Plain HTTP only to declared endpoints";
  - "Trusted plain-HTTP request validation";
  - the refused framing forms of "Plain-HTTP framing and single exchange".

  Include the 100-field and 8 KiB limits, obsolete folding, `Host` with and without a default port, IPv6 literal targets and `OPTIONS` with an empty path. Verify with `python3 -B tools/parallel_tests.py test_local_forward`.
- [ ] 5.2 Implement admission, the rewritten upstream head, the `100 Continue` answer, request body forwarding (`Content-Length` and canonical chunked re-encoding with bounded chunk lines and dropped trailers), response head handling within 32 KiB (interim responses forwarded, `101` refused) and byte-for-byte response streaming until the upstream closes it (design D7, steps 4 to 7). Extend `tests/test_local_forward.py` with a loopback fixture upstream reached through an injected resolver. Cover:
  - a 50 MiB `POST` with `Expect`;
  - a chunked upload;
  - a pipelined second request never reaching the upstream;
  - an SSE response delivered event by event;
  - a `HEAD` request;
  - an oversized response head giving `502`;
  - peak buffered bytes per stream staying within the D7 bounds.

  Verify with `python3 -B tools/parallel_tests.py test_local_forward test_mux`.
- [ ] 5.3 In `Proxy.tunnel()` and `connect()` (design D8 and D11), accept the canonical IPv4 and bracketed IPv6 authorities, keep provider destinations and tunnel grants first, admit `https` local endpoints with the class check or the exact literal, and refuse `http`-only endpoints with `local-scheme`. In `network/tls_client_hello.py`, make `expected=None` require the absence of `server_name` for the initial and the retried ClientHello. Extend `tests/test_tls_client_hello.py` and `tests/test_tls_proxy.py` with these cases:
  - for a DNS-named local endpoint: a matching SNI, a mismatched SNI and a retried mismatched SNI;
  - for a literal endpoint: an absent SNI, an IP-literal SNI, ECH, GREASE ECH and a plaintext request, each refused with zero bytes;
  - a tunnel grant on the same host and port taking precedence;
  - the CONNECT to an `http`-only endpoint.

  Verify with `python3 -B tools/parallel_tests.py test_tls_client_hello test_tls_proxy`.
- [ ] 5.4 Record `http` exchanges and denials, and `connect` records of local tunnels with the endpoint ID, with an empty path (design D10). Extend `tests/test_local_forward.py` and `tests/test_tls_proxy.py` with these cases:
  - the "Inference request record" scenario, where the query secret is absent from both log files;
  - the "Denied plain request" scenario;
  - the "Local endpoint records" scenario of `egress-traffic-log`.

  Verify with `python3 -B tools/parallel_tests.py test_local_forward test_tls_proxy`.
- [ ] 5.5 In `setup/netlog.py`, add the D10 explanations for `http` groups, `local-address`, `local-scheme` and non-443 `connect` denials. Never print a full `--hull-local` command. Update `docs/templates/help/netlog.txt.tmpl` and render it. Extend `tests/test_netlog.py` with the "Plain-HTTP denials" scenario and with groups for both new reasons. Verify with `python3 -B tools/parallel_tests.py test_netlog` on Python 3.9 and on the session's Python, and with `python3 -I tools/render_docs.py --check`.

## 6. Qualification and runtime acceptance

- [ ] 6.1 Add the `http-forward-denied` check to `PROVIDER_CHECKS` and `MIRROR_CONNECT_CHECKS`, and set `REVISION = 'local-enforcement-v3'` in `network/qualification_records.py`. Add `network/local_endpoints.py` to `SHARED_CODE`. Implement the probe of design D9 in `network/qualification_probe.py` and `network/qualify.py`. Extend `tests/test_qualification.py` with these cases: the check lists; the revision making older reports stale; and the probe requiring `403` with zero peer bytes. Verify with `python3 -B tools/parallel_tests.py test_qualification test_areas`.
- [ ] 6.2 Extend the `--network` runtime mode (`tests/test_network_runtime.py`) with a controlled peer on a private-address engine network, declared through a disposable store and never through the host's real store. Cover:
  - a plain-HTTP `POST` with a streamed SSE response through the production guard, relay and proxy;
  - an `https://` literal endpoint with a fixture CA through `TRUST_HOST_CA`;
  - plain HTTP to an undeclared destination denied and recorded;
  - a direct socket to the peer still denied;
  - `--hull-netlog --denied` showing the local explanation.

  Run `bash tests/run-runtime.sh --network` and `bash tests/run-runtime.sh --qualification`, and record each result, or its unavailability with the reason, for the record of task 8.3.

## 7. Documentation, inventories and changelog

- [ ] 7.1 Update the README, security and mirrors templates in `docs/templates/`, and the Linux, macOS and Windows templates where they list the shared stores. Cover:
  - the store locations;
  - the command;
  - the modes;
  - the address class, with the host gateway names for pasta, slirp4netns and gvproxy;
  - binding a service to an address the backend reaches;
  - `TRUST_HOST_CA` for private CAs;
  - the disclosure;
  - streaming advice for long generations.

  Run `python3 -I tools/render_docs.py`. Verify with `python3 -I tools/render_docs.py --check` and `python3 -B tools/parallel_tests.py test_render_docs`.
- [ ] 7.2 Update `docs/network-contract.md`: the mode table, where `mirror` and `provider` admit declared local endpoints; a local endpoint section with the plain-HTTP boundary, the IP-literal TLS rule and the precedence rule; and the readiness identity. Add an `Unreleased` entry to `CHANGELOG.md` that names the setup rerun, the proxy image rebuild and the requalification. Verify with `python3 -B tools/parallel_tests.py test_alignment test_parity`.
- [ ] 7.3 Add `local-egress-endpoints` to the `product` list of `tools/spec-classes.json`. Map `setup/local.py`, `network/local_endpoints.py`, `docs/templates/help/local.txt.tmpl`, `help/local.txt` and the new test modules in `tools/test-areas.json`. List the shared test modules `tests/test_local_endpoints.py`, `tests/test_local.py` and `tests/test_local_forward.py` literally in `tests/test_alignment.py` `SHARED_TESTS`. Verify with `python3 -B tools/parallel_tests.py test_areas test_parity test_alignment` and `python3 -I tools/select-tests.py` covering every new path without selecting everything.

## 8. Integration verification and record

- [ ] 8.1 Run what `python3 -I tools/select-tests.py` prints for the changed files, with independent checks in parallel subagents on a cheaper, faster model, each with its own prepared script, scratch directory and log under `.scratch/add-local-egress-endpoints/`. Run the host-side modules on Python 3.9 as well. Also run `git diff --check main`, `python3 -I tools/legacy-names.py .`, `bash tools/shellcheck.sh .`, `bash tools/powershell.sh .` and `openspec validate add-local-egress-endpoints --strict`. Verify each report against its log, and confirm that no failure is caused by the change.
- [ ] 8.2 Check that `git diff --stat main...HEAD` touches no file under `openspec/specs/`, no wrapper checkout and no guard source, and that no artifact names an AI model.
- [ ] 8.3 At the top of `docs/validation.md`, below the title, add a dated record headed `## Change: add-local-egress-endpoints (<date>)` with actual evidence:
  - the starting state (`main` at `083800ab`) and the session;
  - the `select-tests.py` output and `map sha256`;
  - the unit results on the session's Python and on Python 3.9;
  - the runtime and qualification results of group 6, each as passed, failed or unavailable with its reason;
  - the maintenance note: setup rebuilds the egress proxy image and installations requalify (`local-enforcement-v3`, mux 3);
  - the checks that shared an engine;
  - a "Follow-up after closure (pending)" list.

  Commit the implementation in focused commits and the record as `Record add-local-egress-endpoints`, each after `python3 -I -B .github/scripts/privacy.py staged`. Verify that `python3 -I -B .github/scripts/privacy.py check --ref HEAD` passes and that `git status` is clean.
- [ ] 8.4 Remove the runner's own scratch subdirectories under `.scratch/add-local-egress-endpoints/`, keeping the unit brief. Verify that they no longer exist. Stop here: the runner does not sync specs, archive, merge, tag, propagate, update the shared memory, delete the branch or push.

## Follow-up after closure

- The runner modes `--network`, `--qualification` and `--network-policy` on WSL and on the macOS Podman Machine, at the next product release's host runs. These include `host.containers.internal` through pasta, slirp4netns and gvproxy.
- An operator check on a host with a real local inference server, over both plain HTTP and HTTPS with a private CA through `TRUST_HOST_CA`, in a mirror session and in an agent wrapper's provider session.
- `--hull-local add`, `list`, `remove` and `help` through the managed macOS command and the Windows entry on Windows PowerShell 5.1.
- Adoption of the next reference tag by the six wrappers, each with its checklist.

## Workflow follow-up

- Run `openspec-verify-change` on the branch, and revise the plan through `openspec-update-change` if needed.
- Sync the deltas into `openspec/specs/` (the new `local-egress-endpoints` spec, plus `network-egress`, `egress-traffic-log`, `wrapper-help`, `windows-launcher` and `macos-launcher`), then archive the change.
- Merge `add-local-egress-endpoints` into `main` with `--no-ff` as `Merge add-local-egress-endpoints`, and run `privacy.py check` on `main`.
- Start `add-audited-network-mode` on top of the merged change. It reuses the mode-agnostic snapshot step, `Proxy(local=...)` and the `http` records.
- Record the merge and the pending host follow-ups in the shared memory through a `hull-core` commit.
- Push only when the user asks.
