# Design

## Context

See proposal.md, "Why". The state this design builds on, at `hull-core`
`main` `2d5520f`:

- `launcher/core.sh` reads the image's `PATH` from its configuration and
  passes `--env PATH=<image PATH><toolchain entries>` to the engine. Without
  an image `PATH`, it uses `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`.
  The toolchain entries are the absolute `/toolchains/<name>/...` paths that
  `setup/toolchains.py launch-env` prints, then the absolute client directory
  of mirror-enabled sessions (`[[ "$client_dir" == /* ]]`). Every entry Hull
  puts on `PATH` is therefore absolute.
- The seven `Containerfile`s pin the same base,
  `docker.io/library/node:24-bookworm-slim@sha256:57701ab7…0202`. Each has one
  package step that ends with `echo 'unset historylog' >> /etc/nanorc`,
  `apt-get clean` and the `mkdir` of `/hull-home` and `/workspace`. The
  session user's login shell in `/etc/passwd` under `--userns=keep-id` is
  `/bin/sh` (`dash`).
- `tests/test_image_pins.py` is a per-wrapper test.
  `test_mutated_recipes_are_rejected` and `test_insecure_transport_recipes_are_rejected`
  insert text just before `    && echo 'unset historylog' >> /etc/nanorc \`, so
  that line must stay as it is.
- `tests/common_runtime_cases.py` is in `SHARED_TESTS` and runs in every
  product through the real profile, in unrestricted mode with
  `<P>_ENGINE=0`. `test_toolchain_library_sources_environment_and_read_only_mount`
  installs the default toolchains `hello` and `shadow` (`shadow` provides
  `node` and `python3` after the image's `PATH`) and runs one `--hull-shell`
  script.
- `tools/test-areas.json` maps `Containerfile` to `test_image_pins`,
  `test_launcher`, `test_setup`, `test_update_check` and the runner modes
  `""` and `--wrapper`. It maps `tests/common_runtime_cases.py` to
  `test_runtime` and mode `""`, and `CHANGELOG.md` to the `github-releases`
  units. Every mode needs `localhost/hull-core:latest`, which the session
  engine of the planning session lacks.

### Spikes (planning session, 2026-12-27)

The environment is this planning session's own container: a Hull wrapper
runtime image on Debian 12.15 (`base-files` 12.4+deb12u15, `dash` 0.5.12-2,
GNU bash 5.2.15), Linux `aarch64`, session UID 501. Its `/etc/profile` has
sha256 `75656c9c0f960573c7530d29286d273f6cef68d9b17cfeb0d74c712860d56b74`.
The session image may come from an older base digest than `57701ab7…`. Task
3.4 compares the pinned base's file.

1. Question: does a login shell reset `PATH` here? Commands:
   `env PATH=/probe/bin:/usr/bin:/bin /bin/sh -lc 'printf "%s\n" "$PATH"'`,
   the same with `/bin/bash`, and `/bin/sh -lc 'command -v bbrelay'`. Result:
   both print `/usr/local/bin:/usr/bin:/bin:/usr/local/games:/usr/games`, and
   `bbrelay` is not found. This is the defect.
2. Question: what `PATH` does each shell itself set before `/etc/profile`
   runs? Commands: `env -u PATH <shell> -c 'printf %s "$PATH"'` and
   `env PATH= <shell> -c …`. Result: with `PATH` unset, `dash` sets
   `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`, and bash
   sets `/usr/local/bin:/usr/local/sbin:/usr/bin:/usr/sbin:/bin:/sbin:.`, with
   the current directory last. An empty `PATH` stays empty in both.
3. Question: does the edit of D3 behave as D2 states? The edit was applied
   with GNU sed to a copy of `/etc/profile`, with `/etc/profile.d` pointed at
   a directory that holds one marker script. The copy was sourced under
   `/bin/sh` and `/bin/bash`. Result for both shells:
   - `/probe/bin:/usr/local/bin:/usr/bin:/bin` is kept;
   - `/usr/bin:/bin:.`, `/usr/bin::/bin`, `/usr/bin:/bin:` and
     `rel/bin:/usr/bin:/bin` become Debian's non-root default;
   - an empty `PATH` becomes Debian's non-root default, after Debian's own
     `id: not found` and `[` errors on standard error;
   - with `PATH` unset, `dash` keeps its own default and bash gets Debian's
     non-root default;
   - the marker script ran in every case, and `sh -n` and `bash -n` pass.
4. Question: does the build step of D3 parse, and does its check fail
   closed? Its lines were joined as the `Containerfile` parser joins them, and
   `sh -n` and `bash -n` pass. A copy of the step ran against copies of the
   profile, sourcing them instead of `-l` and expecting the non-root default.
   It exits 0 on Debian's profile, and exits 1 with its message on four
   changed profiles:
   - a changed `if` line;
   - a changed `export PATH` line;
   - a flat `PATH=…; export PATH`;
   - a profile with no `PATH` handling.

## Goals / Non-Goals

**Goals:**

- Login shells in every session keep the session's absolute `PATH`, in every
  network mode, with no launcher or agent profile change.
- Debian's fallback still applies to a `PATH` that would search the current
  directory.
- A base update that the edit no longer fits stops the image build.
- Host unit tests show the edit's behavior without building an image.

**Non-Goals:**

- No change to how the launcher builds `PATH`, and none to agent
  configuration.
- No change to Debian's `PS1` handling, `/etc/bash.bashrc` or
  `/etc/profile.d`.
- No wrapper edit in this change (D9).

## Decisions

### D1. Fix `/etc/profile` in the runtime image

The defect is in what the image's profile does to any inherited `PATH`, so
the image is where it is fixed.

Alternatives considered:

- Codex `-c allow_login_shell=false` in the Codex wrapper. Codex would reject
  explicit `login = true` tool calls, the setting would not reach unrestricted
  sessions through the current `agent_command_args` hook, and `sh -lc` would
  stay broken in the other six products.
- An `/etc/profile.d/*.sh` script that restores `PATH`. Debian sources these
  scripts only after its block has replaced `PATH`, so the inherited value is
  already lost.
- A Hull-owned `/etc/profile` that replaces Debian's. It would copy Debian's
  `PS1` and `profile.d` logic, and drift from it on base updates.
- An image `ENV PATH` that lists the toolchain directories. The profile
  replaces that `PATH` as well, and the image cannot know the library.

### D2. Keep a `PATH` whose entries are all absolute

The guard is `case ":${PATH-}:" in *:[!/]*)`, which matches when some entry
of `PATH` is empty or does not start with `/`. Only then does Debian's block
run, unchanged. An empty `PATH` reads as `::` and matches too.

The assignment proposed `if [ -z "${PATH:-}" ]`. Spike 2 shows why that is
not enough: bash sets its own default, with `.` last, when `PATH` is unset,
and today Debian's block removes it. A guard on emptiness alone would keep
`.` in every login bash started without `PATH`, for example from `env -i`.
The absolute-entries guard keeps every `PATH` that Hull builds (see Context)
and keeps Debian's protection.

The cost is Debian's existing behavior with an empty `PATH`: `id` is not
found, the `[` test fails, and the shell prints two errors and takes the
non-root default. Hull never starts a shell with an empty `PATH`, and Debian
behaves the same way today, so this is accepted.

### D3. One `sed` edit and a build-time check in the package step

Right after the `nanorc` line, and before `apt-get clean`, the package step
of `Containerfile` gains these lines:

```dockerfile
    && sed -i -e 's|^if \[ "$(id -u)" -eq 0 ]; then$|# Keep an inherited PATH whose entries are all absolute.\ncase ":${PATH-}:" in *:[!/]*)\n&|' \
        -e 's|^export PATH$|;; esac\n&|' /etc/profile \
    && for login_shell in /bin/sh /bin/bash; do \
        [ "$(env PATH=/hull-path-probe:/usr/bin:/bin "$login_shell" -lc 'printf %s "$PATH"')" = /hull-path-probe:/usr/bin:/bin ] \
            && [ "$(env PATH=/usr/bin:/bin:. "$login_shell" -lc 'printf %s "$PATH"')" = /usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin ] \
            || { echo "$login_shell login shells do not keep the session PATH; review the base image's /etc/profile" >&2; exit 1; }; \
    done \
```

- The two anchors are exact full lines of Debian's profile. The indented
  `if [ "$(id -u)" -eq 0 ]` of the `PS1` block does not match `^if`. The
  `case` arm wraps Debian's block, and the rest of the file is unchanged.
- The check runs as the build's root user, so the relative probe expects
  Debian's root default. It fails the build if an absolute `PATH` is not
  kept, or if a relative one is kept, in either shell. Spike 4 shows that this
  catches every way a base update could break the edit:
  - an anchor that no longer matches;
  - an anchor that matches twice, which leaves the profile with a syntax
    error;
  - a new assignment;
  - a profile that no longer handles `PATH` at all.

  A changed Debian default fails it too, which forces a review in the
  maintenance update that moves the base.
- The check tests behavior instead of comparing the profile's text, because
  behavior is what the requirement states. The anchors already pin the text
  that the edit touches.
- The `Containerfile` comment above the step gains one sentence on the
  profile edit.

Variable expansion: Containerfile instructions do not expand `$` in `RUN`, so
the shell receives the text as written.

### D4. Static and host behavior tests in `tests/test_image_pins.py`

- Constants hold the two `sed` expressions, the build-time check's two probes
  and their expected values. `login_path_violations(recipe)` joins
  continuation lines and returns one message per problem:
  - no `sed -i` of `/etc/profile`, or one whose `-e` expressions differ from
    the constants;
  - no check loop over both `/bin/sh` and `/bin/bash`, or one that lacks a
    probe or the failing `exit 1`;
  - the edit or the check outside the `RUN` step that installs the packages,
    or the check before the edit.
- `test_shipped_recipe_keeps_login_shell_path` asserts no violations.
  `test_login_path_recipes_are_rejected` asserts a named message for each of
  these mutations:
  - the edit removed;
  - the guard replaced by `if [ -z "${PATH:-}" ]`-style emptiness;
  - one anchor changed;
  - the check removed;
  - `/bin/bash` dropped from the loop;
  - the relative probe dropped;
  - `exit 1` replaced by `true`.
- `DEBIAN_PROFILE` holds Debian bookworm's `/etc/profile` text verbatim.
  A test asserts its sha256 (Spike environment), so that an accidental edit
  shows.
- `test_login_path_edit_behaves_under_sh_and_bash` takes the expressions from
  the recipe itself, not from the constants, so it runs exactly what ships.
  - It writes `DEBIAN_PROFILE` to a private temporary directory (under
    `HULL_TEST_TMPDIR` when it is set), with `/etc/profile.d` pointed at a
    directory there that holds one marker script, and applies the expressions
    with GNU `sed`.
  - It runs `<shell> -c '. <profile>; printf …'` with an explicit
    environment, for `/bin/sh` and `/bin/bash`, and asserts Spike 3's table:
    - an absolute `PATH` is kept;
    - `.`, a relative directory, an empty entry and a trailing `:` give
      Debian's default for the test's UID;
    - an empty `PATH` gives one of Debian's two defaults, since `id` is not
      found;
    - an unset `PATH` gives only absolute entries;
    - the marker ran.
  - It asserts that the unedited profile replaces the absolute `PATH`, which
    shows the defect, and that `sh -n` and `bash -n` pass on the edited
    profile.
  - It skips, naming the reason, when GNU `sed`, `/bin/sh` or `/bin/bash` is
    missing (for example on a macOS host). Sessions and CI have all three.
- The new code avoids syntax newer than Python 3.9, because the selector
  compiles changed Python files with Python 3.9.

### D5. Shared runtime assertions in the toolchain case

`test_toolchain_library_sources_environment_and_read_only_mount` gains a
second `--hull-shell` script, right after the first one's assertions and
before `remove imgtool`. The case asserts its success and its marker
`login-shells-ok`. In its own script, a red run names the login-shell lines
as the failure, while the first script still prints `toolchains-ok`. The
script holds these lines, then `echo login-shells-ok`:

```sh
test "$(/bin/sh -lc 'printf %s "$PATH"')" = "$PATH"
test "$(/bin/bash -lc 'printf %s "$PATH"')" = "$PATH"
test "$(/bin/sh -lc 'hello a')" = hello-a
test "$(/bin/bash -lc 'hello a')" = hello-a
test "$(/bin/sh -lc 'command -v node')" = /usr/local/bin/node
test "$(/bin/bash -lc 'command -v python3')" = /usr/bin/python3
for login_shell in /bin/sh /bin/bash; do
  for start_path in '' /usr/bin:/bin:.; do
    test "$(env PATH="$start_path" "$login_shell" -lc 'printf %s "$PATH"' 2>/dev/null)" = /usr/local/bin:/usr/bin:/bin:/usr/local/games:/usr/games
  done
  test "$(env -u PATH "$login_shell" -lc 'command -v python3')" = /usr/bin/python3
done
```

- The session user is never root under the rootless engine and
  `--userns=keep-id`, so the fallback is Debian's non-root default.
  With an empty `PATH`, `id` is not found and the non-root branch runs
  anyway, which is why the errors go to `/dev/null`.
- A dedicated case would install the two toolchains a second time. The
  existing case already has the toolchains and the image commands that the
  rule protects. The second script costs one more session start.
- The lines name no agent identifier, and every product's image uses the
  same Debian base and paths (`/usr/local/bin/node`, `/usr/bin/python3`), as
  the case's existing lines already assume.

### D6. One requirement in `runtime-image`

The new requirement "Login shells keep the session PATH" is in
`runtime-image` only, at 474 characters.

- `toolchain-library` "Default toolchain environment for new sessions"
  states what the launcher passes. The image requirement states what login
  shells do with it, and it also covers the mirror client directory, which is
  not a toolchain.
- A MODIFIED `toolchain-library` block would copy the whole requirement to
  add one scenario. It would change that requirement's digest in every
  wrapper's manifest, with no behavior change in the toolchain library.
- The text names the session container and the image's shell profile by
  their role, so every wrapper carries it unchanged once its image has the
  edit (`wrapper-spec-alignment`, "Reference product texts hold for every
  wrapper").

### D7. Changelog and record

- `CHANGELOG.md` `[Unreleased]` "Fixed" gains "Login shells keep the session
  `PATH`": `sh -l` and `bash -l` keep the default toolchains and `hull-fetch`,
  the fallback for a relative or empty `PATH`, and the image rebuild under
  maintenance. The change alters what the product ships, so
  `release-cycles` "Unreleased changelog entries" applies.
- `docs/validation.md` gains "Change `preserve-login-shell-path` (<date>)" at
  the top. It holds:
  - the selector output with its `map sha256`;
  - each check with its result, naming the checks that shared an engine;
  - the image builds, the runtime runs and the pinned base's `/etc/profile`
    digest;
  - the unavailable checks with their reasons;
  - the note that this is shared work waiting for the next `hull-ref-*` tag;
  - the follow-up after closure, as pending.

### D8. Verification needs the image

The build-time check of D3 and the runtime assertions of D5 run only with
`localhost/hull-core:latest`. The selector prints runner modes `""` and
`--wrapper`. `working-practices.md`, "Runner modes in change sessions", asks
for an unrestricted session that builds the images. The runner therefore
checks first whether the session engine can pull the pinned base. If it
cannot, the runner reports `blocked` and asks the operator, before any edit.

`--hull-build` refuses the session's TCP engine, so the runner builds with
`podman build`. It adds the `build-inputs-hash` label that
`core_build_inputs_hash` in `launcher/core.sh` computes, because the launcher
stops on an image whose label differs from the checkout's inputs. For the same
reason, the red run comes before the `Containerfile` edit.

With images, the runner shows red and then green:

- the extended runtime case runs against an image built from the unedited
  recipe. Its first script must pass and its login-shell script must fail;
- the edited recipe builds, which runs the check of D3;
- a scratch copy of the recipe that changes the `if` anchor before the edit
  must fail at the check with its message;
- the case runs again and must pass;
- the selected modes run as far as two containers allow.

Without images, the host tests of D4 and a scratch run of the step (as in
Spike 4) are the evidence. The build and runtime checks are then recorded as
unavailable, with their reason.

### D9. Wrappers and the tag follow the change

This change edits `hull-core` only. The next reference tag carries
`tests/common_runtime_cases.py` and the new requirement to the six wrappers.
The shared case fails in a wrapper whose image lacks the edit, so each
wrapper's adoption applies D3 and D4 to its own `Containerfile` and
`tests/test_image_pins.py` in the same adoption. These are follow-up units,
listed in tasks.md.

## Risks / Trade-offs

- [An empty `PATH` still prints Debian's `id` errors] → Debian's block is
  kept verbatim (D2). No Hull path starts a shell with an empty `PATH`.
- [`dash` started without `PATH` keeps its built-in default, which differs
  from Debian's non-root default] → every entry is absolute, and the image's
  commands resolve (D5 checks `python3`).
- [A `PATH` with a relative entry loses its entries in a login shell] →
  Debian replaces every `PATH` today. Now only such a `PATH` is replaced.
- [A base update changes `/etc/profile`] → the build fails with a message
  that names the file (D3). The maintenance update that moves the base
  reviews the profile, and updates the edit, the check and `DEBIAN_PROFILE`.
- [A wrapper adopts the tag without the image edit] → its shared runtime case
  fails. The follow-up units add the edit in the adoption itself (D9).
- [The host test needs GNU `sed`] → it skips with the reason elsewhere
  (D4). The image build runs the same edit with Debian's GNU `sed`.

## Migration Plan

- Operators rebuild the runtime image through setup or `--hull-build` under
  maintenance. Restricted installations requalify against the new image, as
  after any image change. The base digest does not change, so the toolchain
  library needs no `verify`.
- Rollback: the previous release's image, through setup's last-working-release
  rollback. No state changes.
