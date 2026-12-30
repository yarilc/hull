# Proposal

## Why

The `v1.3.0` candidate smoke runs cannot pass on the operator hosts, because
the smoke helpers have three defects:

- `tools/smoke-candidate.sh` reads the selected products with
  `while ... done <<< "$selected"`, so every command in the loop gets that
  here-string as standard input. Each product's guided `--hull-setup`, and
  the `--hull-shell -c true` session, therefore never see the operator's
  terminal.
- On macOS, the helper puts its work directory under `$TMPDIR`
  (`/var/folders/...`), which the rootless `hull` Podman Machine does not
  share. The session check's workspace there is unreachable.
- On Windows, `tools/smoke-candidate.ps1` runs `.\<name>.ps1 --hull-setup`
  from the extracted tree. That sets up the extracted copy but neither
  installs nor refreshes `%LOCALAPPDATA%\Programs\<name>\<name>.ps1`, the
  managed command that the `version` and `session` checks then call.

The unit-test stubs did not catch any of this: they need no terminal, and
they install the managed command on `--hull-setup`.

## What Changes

- `tools/smoke-candidate.sh` reads the selection into an array before the
  product loop, in Bash 3.2-compatible code with no `mapfile`. Each setup
  and session check then keeps the operator's terminal on standard input and
  standard output.
- On macOS (`uname -s` is `Darwin`), the helper creates its work directory
  under `$HOME/.cache` when `TMPDIR` is unset or lies outside `$HOME/` and
  `/Volumes/`. It creates `$HOME/.cache` with mode `0700` when absent. A
  `TMPDIR` under `$HOME/` or `/Volumes/` is used as given. Linux and WSL keep
  `${TMPDIR:-/tmp}`.
- `tools/smoke-candidate.ps1` runs the setup check as
  `.\<name>.ps1 --hull-install`. That installs or refreshes the managed
  command before the `version` and `session` checks call it.
- The stub products in `tests/fixtures/smoke/` become stricter:
  - the `.sh` entry refuses `--hull-setup` without a terminal on standard
    input and output, and the managed command refuses `--hull-shell` without
    a terminal on standard input;
  - the `.ps1` entry installs the managed command only on `--hull-install`,
    and exits 2 on `--hull-setup`.

  The archives, `SHA256SUMS`, `candidates.json` and golden records are
  regenerated to match.
- `tests/test_smoke_candidate.py` covers terminal preservation across
  `--product all`, and the macOS work directory placement. Its `uname` stub
  answers `-s` and `-m` separately.
- `docs/release-cycles.md` step 3 states that the Windows helper runs
  `--hull-install`, and that on macOS the helper's work directory is under
  `$HOME/.cache`.

No product payload changes: every product's functional digest stays as on
`main` `732bb689`. The helpers are maintainer tools outside the product
archives, so `CHANGELOG.md` needs no entry, as the `release-cycles` rule
for unreleased entries states.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-releases`: in "Smoke helpers record operator runs", the Linux and
  macOS helper keeps the operator's terminal for every check, and uses a
  work directory that the macOS Podman Machine can reach. In "Windows smoke
  helper", setup runs `--hull-install`, so the checks use the refreshed
  managed command.

## Impact

- Tools: `tools/smoke-candidate.sh` and `tools/smoke-candidate.ps1`.
- Tests and fixtures: `tests/test_smoke_candidate.py`,
  `tests/windows/smoke_candidate_tests.ps1`, and
  `tests/fixtures/smoke/archives/` and `golden/`.
- Docs: `docs/release-cycles.md`.
- Unchanged: `products/`, `launcher/`, `network/`, `setup/`, `entry/`,
  `VERSION`, `CHANGELOG.md`, `release-smoke.json` and every other
  repository.
- Operator: the `v1.3.0` smoke runs on macOS, WSL and Windows use the fixed
  helpers. Because no functional digest moves, the change makes no recorded
  smoke run stale.
