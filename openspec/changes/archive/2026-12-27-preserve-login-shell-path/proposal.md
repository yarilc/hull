# Proposal

## Why

The launcher appends the default toolchain directories (`/toolchains/<name>/bin`)
and, in mirror-enabled sessions, the client directory that holds `hull-fetch`
after the runtime image's `PATH`. Every login shell in the session container
(`sh -lc`, `bash -lc`) reads Debian's `/etc/profile`, which sets `PATH` to
Debian's default without a condition, so those entries are lost.
`/bin/sh -lc 'bbrelay --version'` then fails with `bbrelay: not found`, while
`/bin/sh -c 'command -v bbrelay'` finds it. All seven runtime images use the
same pinned `node:24-bookworm-slim` base. The Codex wrapper runs every tool
command through `/bin/sh -lc` by default, so every default toolchain and
`hull-fetch` are broken there out of the box. In `hull-core` and the other
wrappers, any explicit login shell has the same defect.

## What Changes

- The reference runtime image edits `/etc/profile` in its existing package
  step. A login shell keeps the `PATH` it starts with when every entry is an
  absolute path. Debian's own `PATH` block, unchanged, runs only when that
  `PATH` is empty or holds an empty or relative entry. The rest of
  `/etc/profile` stays as Debian ships it, the `/etc/profile.d/*.sh` loop and
  the `PS1` handling included.
- The same build step checks the result under `/bin/sh` (`dash`) and
  `/bin/bash`. If the base image's profile no longer takes the edit after a
  base update, the build fails, so a base update cannot bring the defect back
  silently.
- `tests/test_image_pins.py` checks the edit and its build-time check in the
  recipe, and rejects recipes that lack or change them. It also applies the
  recipe's exact edit to a copy of Debian bookworm's `/etc/profile` and
  sources the result under `/bin/sh` and `/bin/bash` on the host.
- The shared runtime case
  `test_toolchain_library_sources_environment_and_read_only_mount` in
  `tests/common_runtime_cases.py` checks that login shells keep the session's
  `PATH`, run a default toolchain by name, still resolve the image's `node` and
  `python3`, and fall back to a usable `PATH` when the `PATH` they start with
  is empty or relative.
- A `CHANGELOG.md` "Fixed" entry, and the change's record in
  `docs/validation.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-image`: adds the requirement "Login shells keep the session PATH".
  `toolchain-library` is not modified (design D6).

## Impact

- **Code:** `Containerfile` (one package step), `tests/test_image_pins.py`
  and `tests/common_runtime_cases.py`. No launcher, setup, network or guard
  code changes, and no pinned input changes. The base digest stays the same,
  so default toolchains verified on it keep their default environment.
- **Operators:** the runtime image's build inputs change. Rebuilding it
  through setup or `--hull-build` under maintenance gives existing
  installations the fix, as for any image change.
- **Shared files:** `tests/common_runtime_cases.py` is in `SHARED_TESTS`. The
  six wrappers get it, and the new `runtime-image` requirement in their
  manifest, through the next reference tag and their adoptions.
- **Documentation:** the `CHANGELOG.md` entry and the validation record.
- **Verification:** the image build runs the edit's own check. It needs an
  engine that can reach the pinned base image (design D8).
- **Out of scope** (follow-up units and operator steps):
  - edits to the six wrapper repositories. Each wrapper's adoption applies the
    same `/etc/profile` edit and checks to its own `Containerfile` and
    `tests/test_image_pins.py`;
  - Codex's `allow_login_shell` setting (design D1);
  - the next `hull-ref-*` tag, `docs/network-contract.md`, and the shared
    memory.
