# Proposal

## Why

The family update check of 2026-12-27 (check time `2026-12-27T16:20Z`, with
a GitHub recheck at `16:44Z`) found five candidates that the update admission
policy admits and that this session can verify: Codex `0.180.0`, Antigravity
`1.6.4`, Pi `1.12.0`, Rust `1.101.0`, and the Amazon Linux 2023 repository
`1440aede5294` of `tools/mirror-validate`. The check itself must also be
recorded in `hull-core` `docs/validation.md`, as "Recording a check" in
`docs/propagation.md` requires, with a decision for every one of the 42
inventory inputs.

Each admitted release is the newest general-availability release of its line,
and was at least 36 hours old at the check. Pi `1.12.0` also carries the fix
for the moderate `semver` ReDoS advisory `GHSA-rfgr-cjwv-66j6`.

## What Changes

- **`hull-jade`.** Codex `0.179.0` to `0.180.0`: `Containerfile`
  `CODEX_VERSION`, `tested.cli` in `agent/policies/default.json`, the
  `openai-account` row of `docs/network-contract.md`, the measurement comment
  of the native sandbox runtime case, a `CHANGELOG.md` entry and a
  `docs/validation.md` record.
- **`hull-cobalt`.** Antigravity `1.6.1` to `1.6.4`: the five `Containerfile`
  arguments (version, both URLs, both SHA-512 values), `tested.cli`, the
  version lines of `openspec/specs/agent-authentication/spec.md` (changed in
  place), the `agy` version notes in `agent/launcher.sh`,
  `docs/antigravity.md` and `docs/network-contract.md`, a `CHANGELOG.md`
  entry and a `docs/validation.md` record.
- **`hull-quartz`.** Pi `1.10.0` to `1.12.0`, in the wrapper's own planned
  change `hull-quartz/openspec/changes/update-verified-pins-2026-12-27/`
  (revision 1, design D6). Besides the pin, that change drops the restricted
  setting `PI_TELEMETRY=0`, which Pi `1.7.0` removed. Its `container-session`
  delta keeps `PI_OFFLINE=1` and `PI_SKIP_VERSION_CHECK=1`. It updates the
  help, the guides and the tests, and adds two `CHANGELOG.md` entries and a
  `docs/validation.md` record.
- **`rust-toolchain`.** Rust `1.100.1` to `1.101.0`: both recipes (version,
  eight archive URLs, SHA-256 values and extraction paths), the version
  assertions of `tests/test_build_sh.py` and `tests/build_ps1_tests.ps1`,
  the Rust version in `README.md` (its `v1.1.0` download links and `VERSION`
  stay unchanged), the version lines of
  `openspec/specs/rust-toolchain/spec.md` (changed in place), a `CHANGELOG.md`
  entry and a `docs/validation.md` record. No kit release.
- **`hull-core`.** The Amazon Linux 2023 repository GUID of
  `tools/mirror-validate.sh` and `tools/mirror-validate.ps1` moves from
  `ef51fd8bd6ba` to `1440aede5294`, the GUID that `al2023-systemd-toolchain`
  already pins. The matching profile revision moves to
  `2023.12.20261219-<arch>`. `docs/launcher-contract.md` stops naming
  `PI_TELEMETRY` among the fixed settings that the help texts name.
  `docs/validation.md` gains the family check record for all 42 inputs. It
  holds the `hull-core` update, and names the three other maintenance records
  and the `hull-quartz` change record. No reference tag is needed.
- **Stop gate.** Before any pin edit, the static endpoint, provider and
  control checks of Codex, Antigravity and Pi run. If one of them finds a new or
  changed required host, environment variable, or behavior that a requirement
  states, the work stops and reports `blocked`, so that a delta spec can be
  planned first (design D3). At the first run it fired on Pi: `PI_TELEMETRY`
  has been gone since Pi `1.7.0`. Revision 1 plans that requirement change in
  `hull-quartz`, and checks the two remaining Pi controls.
- **Held inputs keep their pins.** OpenCode `2.6.7`, OpenSpec `2.4.2` and its
  lock, the `docgen-toolchain` inputs, and the inputs that are pending or
  unavailable in this session. The record names each one with its reason and
  its recheck time (design D9).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The change declares `skip_specs: true`. Under `release-cycles`
("Planned changes and maintenance updates"), each pin that moves without a
requirement change is a maintenance update. "Pinned versions named by
requirements" changes the version lines of the `hull-cobalt`
`agent-authentication` and `rust-toolchain` `rust-toolchain` main specs in
place, and each record names the lines. This change plans the four
maintenance updates and carries them, with the `hull-quartz` change, through
the `bbrelay` group. It adds no requirement (design D1). The stop gate fired
on `PI_TELEMETRY`, which `hull-quartz` `container-session` "Pi session
settings from the agent part" names. That requirement belongs to the wrapper,
so its delta lives in the `hull-quartz` change of the same name, not here.

## Impact

- **Repositories:** `hull-core`, `hull-jade`, `hull-cobalt`, `hull-quartz` and
  `rust-toolchain`, each on a branch `update-verified-pins-2026-12-27`.
  `hull-amber`, `hull-opal`, `hull-slate` and the other ten kits are not
  touched.
- **Workflow:** the Runner commits on the five branches and never merges. The
  Verifier verifies this change and the `hull-quartz` change, and changes
  nothing in any repository. The Archiver syncs and archives the
  `hull-quartz` change on its branch and archives this change on the
  `hull-core` branch. It then merges each branch into its local `main` with
  `git merge --no-ff`, and deletes no branch. The Coordinator edits no repository. Deleting the branches and
  pushing `main` remain explicit operator actions (design D11).
- **Images:** the runtime images of `hull-jade`, `hull-cobalt` and
  `hull-quartz` change identity. On each host, the follow-up rebuilds them with
  the maintenance opt-in, and setup or requalification runs again.
- **Shared files:** none. `tools/mirror-validate.{sh,ps1}` stay in
  `hull-core`, and `tools/update-inputs.json` is unchanged, because every
  location keeps its pattern.
- **Shared memory:** this change does not edit it. After the five merges, a
  separate `--planned` follow-up unit on `hull-core` updates it through the
  `bbrelay` group (Runner, Verifier, Archiver). That unit records the five
  local merge SHAs in `status.md`, and updates `open-items.md` and the memory
  `README.md`.
- **Out of scope:** the held inputs above, a `rust-toolchain` release
  (`VERSION` stays `1.1.0`), and the examples in `docs/propagation.md` and
  `release-cycles` that name older versions.
