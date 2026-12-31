# Session environment

Updated: 2026-12-31

What an agent session in a Hull product or the Hull monorepo looks like, and its traps.

## Shape

- Sessions run on more than one host, and several entries below differ
  between them. On 2026-12-17 a session ran on Linux `aarch64`. On
  2026-12-18 one ran on Linux `x86_64` under WSL2 (kernel
  `6.18.58.1-microsoft-standard-WSL2`), with the workspace on a `9p` `drvfs`
  mount of the Windows drive. Both had host Python 3.11.2.
  - How to apply: check `uname -m` and `findmnt -T <workspace>` before you rely
    on a host-specific entry.
- `$HOME`, `/tmp` and `/var/tmp` are `noexec`, and `/tmp` is a 128 MiB `tmpfs`.
  `/hull-scratch` is native storage (`ext4` or `xfs`) that allows
  execution.
  - How to apply: point `HULL_TEST_TMPDIR` at a new `0700` directory under
    `.scratch/<topic>/`. Do the same with `OPENSPEC_TOOLCHAIN_TEST_TMPDIR` in
    `openspec-toolchain`, `DOCGEN_TEST_TMPDIR` in `docgen-toolchain` and
    `BBRELAY_TOOLCHAIN_TEST_TMPDIR` in `bbrelay-toolchain` (otherwise the
    three macOS machine-lease cases in `tests/host/test_build_sh.py` skip,
    and the `bbrelay-toolchain` build and smoke tests skip without a private
    trusted temporary directory).
  - On a `drvfs` workspace, use a new `0700` directory under
    `/hull-scratch/<topic>/` instead, and remove it afterwards. `drvfs` does
    not enforce file modes: every directory reads `0777`, so wrapper tests stop
    with `state directory must be private`.
- Podman is a rootless TCP service (`CONTAINER_HOST=tcp://127.0.0.1:2375`),
  with client 4.3.1 and server 6.2.1 on both hosts.
  - Without unrestricted network access, pulls failed on the `aarch64` host,
    and the `localhost` registry refused connections. With unrestricted
    network access (2026-12-21), the `aarch64` host pulled public images
    including ShellCheck (`linux/amd64` under emulation) and `uv`. On the
    `x86_64` host the engine pulled the pinned ShellCheck image from
    `docker.io`.
  - Check `podman images` for what is available. The local toolchain images
    are `localhost/docgen:1.1.0` (Python 3.12.3),
    `localhost/al2023-systemd:1.1.0` (Python 3.9.25) and
    `localhost/powershell:1.1.0` (`arm64`). Historically, on 2026-12-17
    (`aarch64`) the images were the `1.0.0` tags of those three and a Rocky
    Linux 9 image; on 2026-12-18 (`x86_64`) they were the same without the
    PowerShell image, plus the pulled ShellCheck image and images of unrelated
    projects.
- Use Podman for missing tools, and keep host absolute paths in bind mounts,
  because the host service resolves them. `/toolchains/toolchains.md` lists the
  installed toolchains.
- The images have no Git. Mount a portable copy of the session's Git, with its
  own loader and libraries.
- There is no SSH and no `gh`. The user pushes, and checks on `origin` need a
  host.
- Outbound HTTPS can go through a filtering proxy that refuses some downloads
  (`502`).
  - How to apply: when a spike needs the internet, ask the user to enable
    unrestricted access for the session.

## Traps

- **Unix sockets:** on the `aarch64` host, `AF_UNIX` sockets are denied.
  - `tests.test_wrapper` `ProviderTests` fail on the session host and pass in
    `localhost/docgen:1.1.0`. For `test_wrapper` and `test_setup_wrapper` there,
    use `--user 1000:1000`, `--network=none`, the workspace read-only and
    `HULL_TEST_TMPDIR` on a `0700` directory of the container's own storage.
  - For that directory, `--mount type=tmpfs,destination=/work,tmpfs-mode=0700,U=true`
    works; Podman refuses `uid=` in `--tmpfs`. Point `HOME` there too: setup
    refuses an installation path under the world-writable `/tmp`. With it,
    `localhost/docgen:1.1.0` ran the Unix socket case of `test_setup_wrapper`
    on 2026-12-23.
  - On the `x86_64` host these sockets bind, and `tests.test_wrapper` passed on
    the session host, `ProviderTests` included.
- **Git clone on `virtiofs`.** On the macOS session workspace, a clone's
  `.git/config` can become invisible by path in less than a second. Git may
  then report a missing identity or configuration read error, or omit the
  configured remote. [Validation record](../../../docs/validation/archive/hull-core.md#change-clean-alignment-pending-and-privacy-clone-2026-12-22)
  - How to apply. Set `HULL_TEST_TMPDIR` to a new private directory under
    `/hull-scratch/<topic>/` for tests that clone. Listing `<clone>/.git`
    also makes the config visible again.
- **Test storage on the macOS `virtiofs` workspace.** The guest cache refuses
  a `TMPDIR` on `virtiofs`, so `test_launcher` and `test_wrapper` cases fail
  there. On native `/hull-scratch`, `shutil.copy2` and `copytree` stop with
  `EACCES` when they copy extended attributes from the workspace: the
  fixture root (`HULL_TEST_TMPDIR`) and `test_render_docs` fail there.
  [Validation record](../../../docs/validation/archive/hull-core.md#change-tune-session-engine-capacity-2026-12-22)
  - How to apply. For modules that import the fixture root, such as
    `test_launcher`, `test_wrapper` and `test_render_docs`, keep
    `HULL_TEST_TMPDIR` under `.scratch/<topic>/` (the clone tests above use
    `/hull-scratch` instead). Run `test_launcher` and `test_wrapper` with
    `TMPDIR` under `/hull-scratch/<topic>/`, and `test_render_docs` with
    `TMPDIR` under `.scratch/<topic>/`.
- **Runner modes:** without network access the product runtime images are
  absent, so the modes exit 125 (image pull refused) or 1 ("Build the image
  first"), and are recorded as unavailable. Direct product builds also refuse
  the TCP engine for `--hull-build`.
  - How to apply: from the `hull` checkout, assemble with
    `python3 -I tools/assemble.py build <name> --output <dir>` and run modes
    through `python3 -I tools/product-tests.py --product <name> --mode <mode>`.
    The latter prepares the assembled test tree; never invoke
    `tests/run-runtime.sh` from the monorepo root. Build product images from
    the assembled tree's `Containerfile` and prepare the guard toolchain as
    `network/README.md` describes, using the documented `build-ca` secret on
    TLS-intercepting networks.
  - Run at most two containers at once. Most full modes need three; run case
    selections that fit two, record the full modes as unavailable, and name
    any engine shared by the checks.
  - The session engine cannot start a nested engine (`newuidmap`), so
    `SessionEngineTests` and the `--setup-runtime` smoke session stay
    unavailable. Test harnesses keep `<P>_ENGINE=0` by default.
  - **Session UID 501 and the engine-owned test volume.** `tests/run-runtime.sh`
    runs its runner as `$(id -u):$(id -g)`, the session UID 501, which cannot
    write the test volume the engine (user 1000) owns. Run the mode from a
    scratch copy of the script instead. How to apply: prepare the assembled
    test tree with `python3 -I tools/product-tests.py --product <name> --prepare
    <dir>`, where `<dir>` is a new empty directory under `.scratch/<topic>/`.
    Copy that tree's `tests/run-runtime.sh` to a file under `.scratch/<topic>/`,
    set its `project_root` to `<dir>` (the copy no longer sits inside the
    tree), and replace `--user "$(id -u):$(id -g)"` with `--user 1000:1000` in
    its `podman run` commands. Run the copy with the mode's flag, for example
    `--setup`, then remove the scratch copy and the prepared tree. Record the
    mode as run from a scratch copy with the engine user.
- **Fixture path length:** the `AF_UNIX` sockets of the setup tests stop with
  `AF_UNIX path too long` under a long `HULL_TEST_TMPDIR`.
  - How to apply: use a short directory such as `.scratch/<topic>/u-<name>`.
- **`/usr/local/bin`:** remove it from `PATH` for the full monorepo unit
  suite. Otherwise the npm fixture stalls on port 18081, which the session's
  relay holds, and
  `test_npm_install_uses_rewritten_tarball_in_a_fresh_cache` can hang a
  worker.
- **Systemd sample base on `aarch64`:** the pinned Rocky Linux base of
  `tests/systemd-sample.aarch64.Containerfile` (`583f…`) is the image of the
  `rocky9-systemd` toolchain. Where the library holds it, the reference
  resolves through the library's store with `--pull=never`, also in a
  restricted session (checked with `podman image inspect` on 2026-12-23).
  - How to apply: check `podman image exists <reference>` before preparing
    that base by hand.
- **Pinned images in a restricted session:** the engine pulls nothing there,
  so `podman pull` fails at name resolution. Only the session's processes reach
  the proxy, and only for hosts the operator opened as tunnel grants. Quay.io
  blobs redirect to `cdn01.quay.io`, which needs its own grant. Record:
  "Change `align-nested-task-limit`" (engine image preparation).
  - How to apply: ask the operator to open the registry hosts. With `curl`
    through the proxy, fetch the pinned index, the instance manifest of the
    engine's architecture, its config and its layers into
    `.scratch/<topic>/`. Check every digest and size. Pack an OCI archive whose
    `index.json` points at the pinned index, then `podman load` it and
    `podman tag` it with the pinned name. `FROM name:tag@digest` then
    resolves with `--pull=never`.
- **Linters:** with unrestricted network access, `tools/shellcheck.sh` pulls
  the pinned ShellCheck image and runs on both hosts (on `aarch64` under
  `linux/amd64` emulation, confirmed on 2026-12-21); without network access,
  the pull fails unless the image is cached. For PSScriptAnalyzer, use
  `localhost/powershell:1.1.0` with `--user 1000` where it exists (note that
  `docgen-toolchain`'s `tests/windows/build_ps1_tests.ps1` also needs
  `python3` in the same environment, which that image omits). The `mcr`
  PowerShell images are `amd64` and hang under emulation.
- **`--tmpfs`:** Podman client 4.3 rejects `--tmpfs` with `uid=`. Use
  `setpriv` to drop to a non-root user.
- **PTY:** a `script -qec` PTY run of `openspec init` hangs waiting for input.
- **macOS entry without a Mac:** mount a script that prints `Darwin` over
  `/usr/bin/uname` in `localhost/docgen:1.1.0`, and the Bash entry runs
  `launcher/macos/entry.py`. It covers only what needs no Podman Machine, such
  as `--hull-help` and `--hull-version`. Record: "Published-release check on
  macOS (2026-12-21)".
- **`git merge -F -`:** it does not read standard input. Use `-m`.
- **`pkill -f`:** `pkill -f <pattern>` kills its own shell when the command
  line contains the pattern.
- **`bbrelay` unit tests `TMPDIR`:** set `TMPDIR` to a fresh private `0700`
  directory outside the workspace tree (under `/tmp`, not `.scratch/` and not
  `/hull-scratch/`), because `test_no_board` walks upward and finds
  `.bbrelay/`, while `shutil.copy2` onto `/hull-scratch` hits SELinux xattr
  `EACCES`.
- **`HULL_REFERENCE_DIR` in kit tests:** pass an **absolute** path to
  `hull`, because recipe-check subprocesses run from temporary working
  directories where a relative path such as `../hull` fails to resolve.
- **`docgen-toolchain` live build tests offline:** running
  `docgen-toolchain/tests/host/test_build.py` (live image builds, outside
  `release.json`'s `unit` list) in an offline session fails on network access
  and leaves dangling intermediate images in the Podman engine. Run the
  `release.json` `unit` list offline instead.

## Known failures that are not regressions

- **Monorepo unit suite:** the failing IDs in a session are listed, with
  their session reasons, in the record "Release `hull-ref-20`".
- **`al2023-systemd-toolchain`:** on `aarch64`, seven cases in
  `tests/test_build_sh.py` (4 fail, 3 error) and three cases in
  `tests/build_ps1_tests.ps1` fail because they omit `--arch`/`-Arch` and
  assert the default `x86_64` mirror filename. The `x86_64` CI is the
  reference.
- **`rocky9-systemd-toolchain`:** on `aarch64`, two unit tests fail because
  they expect `x86_64` digests:
  `test_smoke_dnf_mirror_passes_default…` and `SandboxCrossValidationTests`.
  The `x86_64` CI is the reference.
- **`--guard` control:**
  `test_existing_late_sockets_and_aliases_across_bind_roots` failed in its
  unguarded positive control on current engines, in sessions and on the
  release hosts: the standard OCI seccomp profile denies `AF_VSOCK` sockets
  with `EPERM`, even without the guard ("Windows Podman Machine `--guard`
  run (2026-12-23)"). `drop-unguarded-vsock-control` removed that step;
  current product trees run the control without it.
  - How to apply: if the removed step fails, record the engine-profile cause;
    do not restore it.
- **`hull-core` guard fixture on `aarch64`:** since
  `host-runs-on-wsl-and-macos`, the fixture of
  `test_production_filter_and_landlock_on_real_rootless_kernel` follows the
  host's syscall numbers. It passed in an `aarch64` session on 2026-12-23
  ("Change `drop-unguarded-vsock-control`"). Its first run on the macOS
  Podman Machine's own engine, under SELinux, is the next Mac release run
  (see `open-items.md`).
