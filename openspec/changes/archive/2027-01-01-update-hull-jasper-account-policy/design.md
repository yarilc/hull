# Design

## Context

The merged Jasper baseline is `hull` `120bca21` (2027-01-01). The product definition and protected default policy currently agree on three account hosts and one API host under `mistral-2027-01-01-v1`. The current `tested.authentication` describes all real authentication checks as unverified.

### Operator evidence

The operator supplied the following sanitized results for `mistral-vibe 3.2.10` at that baseline on 2027-01-01. Both image builds succeeded, device-code account authentication succeeded, and ordinary live requests succeeded. Both sessions used `--hull-netlog --summary`.

| Destination (port 443) | macOS aarch64 allowed | Windows x86_64 allowed | macOS denied | Windows denied |
| --- | ---: | ---: | ---: | ---: |
| auth.mistral.ai | 1 | 0 | 0 | 0 |
| api.mistral.ai | 10 | 5 | 0 | 0 |
| console.mistral.ai | 1 | 1 | 0 | 0 |
| chat.mistral.ai | 0 | 0 | 1 | 1 |
| Total | 12 | 6 | 1 | 1 |

The startup denial reason was `policy-denied` on both platforms. The operator identified the once-per-startup managed configuration request (`/api/v1/code/managed-config`) in `vibe/core/config/admin_config.py` in the pinned CLI. There were zero connection attempts to `experiments.mistral.services`, `o4507101628137472.ingest.de.sentry.io`, and `pypi.org` in either summary.

These results describe the original v1 policy. The post-v2 zero-denial recheck, token refresh after expiry, and real API key session remain pending. The existing authenticated account-profile acceptance requirement applies.

## Goals / Non-Goals

**Goals**

- Keep the product definition, provider policy validator, assembled launcher, rendered guidance, and exact inventory tests in agreement.
- Bind the expanded account profile to a new protected policy and qualification identity.
- Preserve the measured baseline and pending follow-ups in the change record and shared memory.

**Non-Goals**

- Upstream CLI, Python, runtime recipe, shared proxy, guard, and launcher changes are outside this policy revision.
- Real authentication acceptance is operator follow-up after closure of the continuous-cycle change.

## Decisions

### D1. Revise the protected definition and policy together

In `products/hull-jasper/agent/profile.json`, append `chat.mistral.ai` to `auth.account.hosts`. Keep the account login arguments `["--setup"]` and API host list `["api.mistral.ai"]`. In `products/hull-jasper/agent/policies/default.json`, set `revision` to `mistral-2027-01-01-v2` and append `{"host": "chat.mistral.ai", "port": 443}` to the account destinations. Keep the existing API destination, authentication/environment settings, optional traffic controls, and CLI pin. The policy's `tested.authentication` must summarize both platform results, the one startup denial per platform, and the three pending checks. Its wording must identify the evidence as v1.

`network/agent_profile.py` derives base policy rules and generated launcher host lists from the product profile. `tools/assemble.py` generates `agent/launcher.sh` from the profile, default policy and hooks. Editing both JSON inputs keeps those paths consistent. The exact host addition follows the observed need and preserves the API-only boundary. The five common exclusions and three API-only exclusions are encoded by the delta spec.

### D2. Render host information from the definition

Update the explicit list in `products/hull-jasper/docs/mistral-vibe.md` and explain the account managed configuration host. The current `agent/help.txt` describes methods and `agent/setup-notes.md` describes login, state and regional policy extensions. Neither duplicates the provider host list. `agent/readme-notes.md` links to the product guide and likewise has no list. `tools/render_docs.py` generates provider help via `_help_provider` and the authentication table from `profile.auth[*].hosts`; `tools/assemble.py` renders these together with product notes. An in-memory render of the current definition confirmed the three-host account inventory in `README.md` and `help/main.txt`. Reassembly therefore updates the generated host lists. Inspect the resulting help, README and provider guidance for exact inventories. `docs/launcher-test-map.md` currently describes the six Jasper test files and their exact inventory/runtime coverage without hard-coded destinations. Its network inventory description can remain accurate or be clarified to name the distinct account and API exclusion sets.

### D3. Installation refresh and image identity

The runtime image hash is unaffected by this revision. `launcher/core.sh:core_build_inputs_hash` hashes `Containerfile`, `.containerignore`, the shared relay, mux and revision modules, `AGENT_INSTALL_FILES`, and hook-supplied build inputs. Jasper declares no install files and its hooks define no `agent_build_args`. `tools/assemble.py:_containerignore_text` excludes both JSON files from the runtime build context, and neither JSON contributes to the generated Containerfile. The runtime image's existing matching `build-inputs-hash` remains valid.

Qualification has a different identity. `network/qualification_records.py:SHARED_CODE` includes the protected profile and default policy, and `code_files` includes the generated launcher. Provider qualification also hashes the canonical selected policy. The revised definition, generated launcher and policy invalidate the previous qualification even if the image is reused. `setup/setup.py:copy_inputs` installs the reviewed inputs into a candidate release and `smoke_in` qualifies it before activation. Basic setup refreshes prepared images by design. Advanced setup offers reuse of valid inspected artifacts through `prepare_artifacts` when image refresh is declined.

State the same distinction in the unreleased changelog: a managed installation must refresh from the updated assembled product tree and obtain a new qualification. An existing matching runtime image can be reused through advanced setup. The policy alone creates no requirement to run `--hull-build`.

### D4. Verify both inventories at the existing test entry points

`tests/products/hull-jasper/test_network_runtime_agent.py` already verifies exact destination sets, then runs an opt-in credential-free guarded shell for each profile. Its positive path performs CONNECT and a certificate-verified TLS handshake with the matching hostname. The negative path verifies non-200 responses and exact sanitized `policy-denied` rows in the most recent session log. Move the account-only hosts into the API-specific denial set, add the fourth positive account destination, and preserve the guarded environment and denial-log assertions. Update the assembled help assertion in `test_wrapper_agent.py`.

The test selector covers the product paths with the product host suite, assembly, rendering and shared static tests, and covers the profile and changelog through alignment and release-related areas. Explicitly run the Jasper `network` product mode to exercise the updated opt-in method even when it is absent from the selector output. Use the existing runner entry points and record environment-limited checks in the change verification. Real credentials belong to operator follow-up.

## Risks / Trade-offs

- The additional account destination permits TLS to that host for the selected profile, including encrypted application traffic. The existing exact CONNECT/SNI rules and explicit profile selection constrain the expansion.
- Public endpoint availability and valid TLS may vary during the credential-free runtime check. Record the actual result and environment, and distinguish an unavailable environment from a product defect.
- The v1 login and live requests succeeded despite a denial, so a post-v2 recheck is necessary before claiming zero-denial acceptance. Record dated partial evidence and retain the pending checks.

## Migration Plan

Assemble the updated Jasper product and refresh the protected installation using its setup workflow. A matching existing runtime image is eligible for reuse in advanced setup. The candidate must complete qualification for the new inputs before activation. The existing setup transaction keeps the previous working release available on failure. After closure, the operator repeats the account-profile verification under v2 on both platforms, checks token refresh after expiry, and exercises a real API key session. Record sanitized results and clear the corresponding shared memory items when each closes.
