# Design

## Context

See `proposal.md` for the reason. State on `main` `732bb689`:

- `tools/smoke-candidate.sh`:
  - lines 274-354 run the product loop as `while IFS= read -r name; do ...
    done <<< "$selected"`, so `bash "./$name.sh" --hull-setup` (line 301)
    and `"$managed" --hull-shell -c true` (line 319) inherit the here-string
    as file descriptor 0;
  - line 91 already refuses to start without a terminal on standard input;
  - line 96 creates the work directory with
    `mktemp -d "${TMPDIR:-/tmp}/hull-smoke-candidate.XXXXXX"`. The extracted
    trees and the session workspaces `workspace-<name>` live there;
  - line 225 reads `uname -m`.
- The dedicated macOS machine shares only `/Users:/Users` and
  `/Volumes:/Volumes` (`BASELINE_VOLUMES` in `launcher/macos/machine.py`).
  The default macOS `TMPDIR` is under `/var/folders/`, which is not shared.
  The launcher's `core_workspace_refusal` refuses only fixed sensitive paths,
  `$HOME` itself and Windows profile folders, so a workspace under
  `$HOME/.cache/` is accepted.
- `tools/smoke-candidate.ps1` line 288 runs `& $hostExe -NoProfile -File
  $entryPath '--hull-setup'` in the extracted tree. In
  `launcher/windows/core.ps1`:
  - `--hull-setup` sets up the checkout it runs from;
  - only `--hull-install` copies the tree into
    `%LOCALAPPDATA%\Programs\<name>` and then runs setup there.
  The `version` and `session` checks call that installed copy.
- `tests/test_smoke_candidate.py` stubs `uname` with a script that prints
  `x86_64` for every argument. The stub products in
  `tests/fixtures/smoke/archives/` need no terminal. The `.ps1` stub
  installs the managed command on `--hull-setup`.

## Goals / Non-Goals

**Goals:**

- Every check of every selected product sees the operator's terminal.
- The macOS session check runs in a directory that the `hull` machine
  shares.
- The Windows checks test the candidate's freshly installed managed
  command.
- Stubs strict enough that the old helpers fail the tests.

**Non-Goals:**

- Any change to the products, the launchers, setup, the record layout or
  the packager.
- Other macOS portability questions of the helper, such as the
  availability of `sha256sum`. They are not part of this defect, and the
  macOS host run in the follow-up exercises them.

## Decisions

### D1. Selection array before the loop

The helper fills the array with a here-string loop, then iterates over it:

```bash
selected_names=()
while IFS= read -r name; do
    [[ -n "$name" ]] && selected_names+=("$name")
done <<< "$selected"
((${#selected_names[@]})) || { printf '... all products already have passing runs ...\n'; exit 0; }
for name in "${selected_names[@]}"; do
    ...
done
```

Only the filling loop reads the here-string. The product loop's commands
inherit the helper's own file descriptors 0 and 1, which line 91 already
requires to be a terminal. The Python here-documents inside the loop keep
their own standard input, and `$(...)` captures only standard output, so
neither changes.

The code is Bash 3.2-compatible, for the stock macOS `/bin/bash`:

- no `mapfile` or `readarray`;
- no `${var,,}`, associative arrays or `;&`.

Bash 3.2 treats `"${arr[@]}"` of an empty array as unbound under `set -u`.
So the length check comes before the loop, replacing the current
`[[ -z "$selected" ]]` early exit. The message and the exit status stay the
same.

Alternatives considered:

- `exec 3<<<"$selected"` with `read -u 3`. It keeps FD 0 too, but it is
  less obvious to reviewers.
- `< /dev/tty` on each command. Rejected, because it would bypass the
  terminal check and depend on a controlling terminal.

### D2. Work directory under `$HOME/.cache` on macOS

```bash
tmp_parent=${TMPDIR:-/tmp}
if [[ "$(uname -s)" == Darwin ]]; then
    case "${TMPDIR:-}" in
        "$HOME"/*|/Volumes/*) tmp_parent=${TMPDIR%/} ;;
        *)
            tmp_parent=$HOME/.cache
            if [[ ! -d "$tmp_parent" ]]; then
                mkdir -p -- "$tmp_parent"
                chmod 700 "$tmp_parent"
            fi
            ;;
    esac
fi
work=$(mktemp -d "$tmp_parent/hull-smoke-candidate.XXXXXX")
```

- Linux and WSL keep the exact `${TMPDIR:-/tmp}` parent.
- `$HOME` on macOS lies under the shared `/Users`. An existing
  `$HOME/.cache` keeps its mode, because it belongs to the operator. The
  work directory itself is still made `0700` by line 97.
- `${TMPDIR%/}` drops the trailing slash of a macOS-style `TMPDIR`.

`uname -s` runs once, before `mktemp`. `--keep` already prints the path,
and the tests read it there.

Alternatives considered:

- `$HOME` on every OS. Rejected, because it changes Linux and WSL behavior.
- Asking operators to set `TMPDIR`. Rejected, because it leaves the trap
  in place.

### D3. Windows setup check runs `--hull-install`

Line 288 passes `'--hull-install'` instead of `'--hull-setup'`.
`--hull-install`:

- must be used alone, which it is;
- is refused only from an installed copy, which an extracted tree is not;
- copies the candidate into `%LOCALAPPDATA%\Programs\<name>` and then
  runs guided setup there.

A nonzero exit is the `setup` check failing, as before. The record keeps
the check name `setup`, so the layout and the byte equality with the Linux
helper stay. The header comments do not name the option, so only that
literal changes. The file stays ASCII with LF line endings.

### D4. Stricter stubs and regenerated fixtures

In each stub product tree (`hull-amber`, `hull-jade`), make these changes:

- `<name>.sh` under `--hull-setup` first runs
  `[[ -t 0 && -t 1 ]] || { printf '%s: --hull-setup requires an interactive
  terminal.\n' "$name" >&2; exit 1; }`.
- The managed command that `<name>.sh` writes runs `[[ -t 0 ]] || exit 1`
  under `--hull-shell`.
- `<name>.ps1` installs `$env:LOCALAPPDATA\Programs\$name\$name.ps1` only
  on `--hull-install`, keeping the `fail-setup-<name>` marker there. It
  exits 2 on `--hull-setup`.

Everything else stays byte-identical, so `--hull-version` and
`--hull-help`, which the packager's self-check runs without a terminal,
still pass.

Regeneration recipe. A planning spike rebuilt the current fixtures
byte-identical with it:

1. Extract both `.tar.gz` stubs into a scratch tree, then edit the three
   files of each product.
2. Run a scratch script that loads `.github/scripts/package_release.py` and
   calls `write_archives(tree, out, stem, sorted_files, {}, 1700000123)` for
   each stem.
3. Write `SHA256SUMS` in the current order: amber `.tar.gz`, amber `.zip`,
   jade `.tar.gz`, jade `.zip`.
4. Take the two new functional digests from the `Functional digest:` lines
   of `package_release.py --verify-archives <out>`. Put them into
   `candidates.json`, keeping its commit and version, and into the
   `functional_sha256` fields of `golden/all-pass.json`,
   `golden/one-product.json` and `golden/version-fail.json`. No other
   golden byte changes.

### D5. Tests

`tests/test_smoke_candidate.py`:

- The `uname` stub prints `${SMOKE_UNAME_S:-Linux}` for `-s` (and with no
  argument), and `x86_64` for `-m`.
- A test of `--product all` asserts `setup=pass` and `session=pass` for
  both products. It runs under the existing pty helper.
- macOS test: set `SMOKE_UNAME_S=Darwin` and
  `TMPDIR=/var/folders/zz/hull-smoke-test/T/`, which does not exist and
  would make `mktemp` fail if used. Run `--product hull-amber --keep`, then
  assert that:
  - the kept path lies under `$HOME/.cache/hull-smoke-candidate.`;
  - `$HOME/.cache` has mode `0700`;
  - the record equals `golden/one-product.json`.
- A macOS run with `TMPDIR` under the fake `$HOME` keeps that parent.
- A Linux run with `TMPDIR` set to a scratch directory outside `$HOME`
  keeps that parent.

`tests/windows/smoke_candidate_tests.ps1`:

- The existing cases also assert that
  `Programs\<name>\<name>.ps1` exists for every run product.
- A new case "earlier installation refreshed" pre-creates a managed
  `hull-amber.ps1` that prints `hull-amber 1.2.0`. It expects
  `version=pass` and the golden bytes.

Mutation checks, recorded in `verification.md`: with the new stubs, the
`main` copies of both helpers fail:

- `git show 732bb689:tools/smoke-candidate.sh` gives `setup=fail`;
- the old `.ps1` gives `setup=fail` because of exit 2.

### D6. Release guide

`docs/release-cycles.md` step 3 changes in two places:

- The Windows paragraph says that the PowerShell helper runs each
  product's `.\<name>.ps1 --hull-install`, which installs or refreshes the
  managed command, and then runs the checks through that command.
- The Linux and macOS paragraph notes that on macOS the work directory is
  under `$HOME/.cache` unless `TMPDIR` is under `$HOME/` or `/Volumes/`.

### D7. Checks and digests

A selector preview with placeholder edits to the planned files printed:

- units: `test_alignment`, `test_smoke_candidate`, `test_update_check`,
  `test_windows_bootstrap` and `test_windows_enter`;
- lint: `powershell`, `shellcheck`, and the Python 3.9 compile of
  `tests/test_smoke_candidate.py`;
- checks: `git diff --check`, `render_docs.py --check`, `legacy-names.py`
  and `assemble.py check`;
- the manual Windows PowerShell 5.1 step, with no runner mode.

The tasks add `test_release_packaging` and `test_product_packaging`,
because the fixtures are packaging data.

The product functional digests on `main` `732bb689`, from
`package_release.py --product all --functional-hash`, must be unchanged
after the change:

| Product | Functional digest |
| --- | --- |
| `hull-amber` | `17ae65241a2d02474985d8f9514eb10b6900dca3f44e02faae30e93b6d4cdd47` |
| `hull-cobalt` | `e3826f8864208b5294d7eafb9b7ecbd682afb68c033fa6ead14d7f31624cb1b5` |
| `hull-core` | `bb28fb32fc572027fa70f70460f66b65eb9992c58c1226833a5f9fd82ac3c134` |
| `hull-jade` | `59e27617105eb507f0ce453463fe7cfcd08efe1a389ef0bb0a0a9b80a5342e5e` |
| `hull-opal` | `1a2775e72bae0eae98c3a1546cde3fa1d3e0003cb6f34f9da1cde14fe37111c1` |
| `hull-quartz` | `2f4665f6a78199aecc1f64ce470026442ecf2acfce10fbeaa0394bb10c880492` |
| `hull-slate` | `9a7d328b67c2e1e60568617d5f6289465c4225d91d82b82e25df043875c72cf4` |

Spikes run while planning, in this session, with all scratch removed:

- **Terminal loss.**
  - Question: does the here-string loop drop the terminal, and does the
    array loop keep it?
  - Command: a Bash script run under a Python pty that tests
    `[[ -t 0 && -t 1 ]]` in both loop forms.
  - Result: `tty=no` for both products in the old form, `tty=yes` in the
    new form.
- **Fixture recipe.**
  - Question: can the stub archives be rebuilt deterministically?
  - Command: `write_archives(..., {}, 1700000123)` on the extracted trees.
  - Result: all four archives byte-identical to the fixtures.
- **Archive dry run.**
  - Question: does the delta sync cleanly?
  - Command: `openspec archive fix-smoke-candidate-tty-and-windows-install
    --yes` on a copy of `hull/openspec/`.
  - Result: `~ 2` applied; `openspec validate --specs` 49 of 49 passed;
    `--strict` showed the same 12 earlier failures as `main`, and
    `github-releases` passed `--strict`.

## Risks / Trade-offs

- [Bash 3.2 `set -u` with an empty array] → The length check comes before
  the loop. A static grep in the tasks forbids `mapfile` and `readarray`,
  and the macOS host smoke run in the follow-up runs the stock Bash.
- [`--hull-install` changes the operator's Windows installation] →
  Intended: the smoke run must test the candidate's managed command. The
  release guide says so. Rollback is the next `--hull-install` from the
  release.
- [Fixture regeneration drift] → D4 is a deterministic recipe, and the
  tests compare the golden records byte for byte. The mutation checks show
  that the stubs fail the old helpers.
- [A `TMPDIR` of the operator on macOS outside the shares is ignored] →
  Intended. Shared parents under `$HOME/` or `/Volumes/` are kept, and
  `--keep` prints the path used.

## Migration Plan

1. The implementing session applies `tasks.md` on the unit branch in
   `hull`. The runner commits.
2. The archiver, not the runner:
   - syncs and archives the change;
   - merges into `main` with `--no-ff`;
   - checks that `openspec validate --specs` passes 49 of 49.

   No `## Purpose` rewrite is needed.
3. The operator reruns the `v1.3.0` candidate smoke runs with the fixed
   helpers on macOS, WSL and Windows. Because the functional digests do not
   change, the record keeps its meaning across the merge.

Rollback: revert the merge. The products are unaffected.
