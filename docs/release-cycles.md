# Release cycles

The continuous cycle takes work to `main` in the monorepo. The periodic cycle
publishes one version of the seven Hull products when the user asks for a
release.

```text
Continuous: plan or maintenance -> verify in session -> merge -> push -> verify CI
                                                           |
Periodic: request -> update check -> verified main --------+
                                                           v
               VERSION and changelog -> candidate -> smoke and CI -> tag -> publish
                                                                              |
                                         host runs <- published-asset check <-+
```

## Continuous cycle

Use an OpenSpec planned change when work changes the behavior a requirement
states. Examples include a new launcher option, a new Node.js line named by
`shared-runtime-base`, or a new provider host in a CLI's static inventory.
Prepare a proposal, delta specs, a design when needed, and tasks. Implement
and verify on a branch, record the results, and merge locally with `--no-ff`.
Archive the change on the user's request.

Use a maintenance update for admitted pins and fixes to tests, documentation
or records that keep the stated behavior. Work on one branch with edit
commits, then a record commit and a `--no-ff` merge. Include the changelog
entry in the edit commit when required. Kits use their
[kit release procedure](propagation.md#toolchain-kits).

Both kinds of work follow the working-session rules in the
[`change-validation` spec](../openspec/specs/change-validation/spec.md).
Run `python3 -I tools/select-tests.py` and fix failures caused by the work
before merging. A change keeps its verification in `verification.md` in its
change directory; a maintenance update states its verification in its commit
message. The [record policy](validation/README.md) describes where records
belong.

The user pushes the local merges. The work is done when GitHub's `verify`
job passes on the pushed `main` commit containing it. Until the push,
record it as merged and awaiting the push. If CI fails after the push,
fix it in new continuous-cycle work and record the failure and fix.

### Pin batches

One update check can evaluate many inputs. Start it from the draft of
`python3 -I tools/update-check.py check`, as
[Running a check](propagation.md#running-a-check) describes. Apply its
admitted pins on one branch with one record and one changelog entry per input.
Keep held pins and record their pending candidates and recheck times. When a
requirement names a pinned or measured version and the update preserves its
behavior, update that version in the main spec in place and identify each
edited line in the record. See the
[update admission policy](propagation.md#updating-pinned-upstream-inputs).

Product definitions under `products/<name>/` own their pins. A product's
`Containerfile.agent` build argument or `.version` file is the owner;
`agent/policies/default.json` carries the matching `tested` CLI pin. A pin
bump with its checksums, policy metadata and tests needs no wrapper copy.
Kits keep their own recipes and procedure.

### Changelog

The monorepo's `CHANGELOG.md` is the family changelog. In the merge that
changes what a product ships, add an entry to `## [Unreleased]` under
`Added`, `Changed` or `Fixed`. Cover behavior, pins, setup and user guide
instructions. A shared entry carries no product prefix; a product-specific
entry starts with the bold product name, for example `**hull-amber**: ...`.
A pin entry names the previous and new versions. Tests, CI, records, OpenSpec
artifacts and shared memory need no changelog entry.

## Product release

The user requests the release and chooses one `X.Y.Z` for all seven products.
A product release needs no OpenSpec change.

1. **Update check.** Run a family update check for both groups, starting from
   the draft of `tools/update-check.py check` (see
   [Running a check](propagation.md#running-a-check)). Land admitted pins
   through the continuous cycle before choosing the candidate. Release with
   the current pins for held inputs and name them in the release record. The
   draft's admission tables belong in the release record.
2. **Candidate.** Set `VERSION` to `X.Y.Z`. Move the contents of
   `## [Unreleased]` in `CHANGELOG.md` to `## [X.Y.Z]`, leaving an empty
   `## [Unreleased]` above it. The packager takes release notes from the
   versioned section, including entries with product prefixes. Confirm
   `python3 -I -B .github/scripts/package_release.py --check-version` passes.
3. **Smoke test the candidate.** From a clean checkout at the candidate
   commit, package and smoke-test the products whose payload changed (or every
   product on the first run of a release line):

   ```bash
   bash tools/smoke-candidate.sh --operator HANDLE --host 'HOST DESCRIPTION' --product stale
   ```

   The helper packages `--product all`, verifies `SHA256SUMS` and the archive
   self-checks, extracts each selected product and runs its guided setup,
   `<name> --hull-version` and a `<name> --hull-shell -c true` session in the
   mode that setup saved. On macOS, the work directory is created under `$HOME/.cache` unless
   `TMPDIR` is under `$HOME/` or `/Volumes/`, so the Podman Machine can reach
   it. It records each run in `release-smoke.json` as it finishes; use
   `--product NAME` for one product, `--product all` for every product, and
   `--archives DIR` for an already packaged directory. The helper never
   commits or pushes.

   For Windows, package the candidate on WSL with `--package-only`, copy the
   directory to Windows, and run the PowerShell helper there (it needs no
   Python):

   ```bash
   bash tools/smoke-candidate.sh --package-only --output /path/to/hull-candidates
   ```

   ```powershell
   powershell -File tools\smoke-candidate.ps1 -Archives C:\path\hull-candidates -Operator HANDLE -HostDescription 'HOST DESCRIPTION' -Product stale
   ```

   The PowerShell helper verifies `SHA256SUMS` with `Get-FileHash`, uses
   `candidates.json`, creates its temporary extraction and session workspace
   under `%USERPROFILE%\hull-smoke-<id>` (outside `AppData`, which the launcher
   refuses as a sensitive workspace; `-WorkDir` overrides the parent
   directory), runs each product's `.\<name>.ps1 --hull-install` (which
   installs or refreshes the managed command), runs the version and session
   checks through that managed command, and records the `x86_64` runs in
   `release-smoke.json`. After the operator
   runs, commit only `release-smoke.json` on top of the candidate commit. Do
   not include other files in that commit: `--check-smoke vX.Y.Z` and the
   release workflow require that record.
4. **Report, CI and tag.** Run
   `python3 -I -B .github/scripts/package_release.py --report-smoke` and check
   that the release candidate is covered for both architectures. Push `main`
   and require a passing `verify` job for the exact commit to tag. The release
   workflow checks the tag `vX.Y.Z`, `VERSION`, the changelog section and the
   smoke record, packages fourteen archives with one `SHA256SUMS`, checks
   their self-checks and attestations, and publishes the GitHub Release. The
   tag is an annotated `vX.Y.Z` tag on the candidate record commit.
5. **Verify the published release.** Run the published-release verifier with a
   logged-in `gh`:

   ```bash
   python3 -I tools/verify-published-release.py --repo <owner>/hull vX.Y.Z
   ```

   It resolves the repository slug, requires both archives of every product
   and `SHA256SUMS`, verifies checksums and each archive's build provenance
   attestation, and runs the extracted-archive self-check. Kit releases keep
   their mode:

   ```bash
   python3 -I tools/verify-published-release.py --kit vX.Y.Z <kit>...
   ```

6. **Record.** Add a `vX.Y.Z` record under `docs/validation/` following the
   [record policy](validation/README.md). Name the update check, the
   monorepo candidate commit, the smoke runs on `x86_64` and `aarch64`, the CI
   run, the tag and release, the published-asset check, and the pinned
   components that the packager reads from `Containerfile.base`,
   `products/<name>/Containerfile.agent` and `products/<name>/.version`. Record every host check as
   pending, then add its result by host. See
   [the validation records](validation/README.md) for the record layout.

### Host runs and patch releases

After the `vX.Y.Z` tag, run host verification once on WSL (`x86_64`) and
once on the macOS Podman Machine (`aarch64`, SELinux enforcing). The runner
takes the release tag and runs every entry of
`python3 -I tools/select-tests.py --full`, with every product's runner modes
in full:

```bash
bash tools/release-run.sh vX.Y.Z
```

The runner refuses, with exit status 2 and before it writes anything, unless
`vX.Y.Z` is an annotated tag, matches `VERSION`, is `HEAD`, and
`git status --porcelain` is empty. It then:

- records the commit and tag, kernel, Podman, cgroup manager and controllers,
  OCI runtime and free space, and builds and runs nothing when less than
  1 GiB is free in the home or temporary directory;
- prepares every product's test tree in a private directory and builds every
  product's runtime image from its assembled tree with `--hull-build` under
  maintenance, which pulls an exact base only when it is absent, the guard
  toolchain image from `network/guard-build.Containerfile` and the engine image
  from the checklist's preparation command, both with `--pull=never`, recording
  each image ID; a failed product build skips only that product's modes, while
  a failed guard or engine build runs no entry;
- runs the unit tests with `HULL_TEST_TMPDIR` on a private directory: on the
  host's Python when it is 3.11 or later, otherwise in the runtime image it
  built;
- runs every lint, check and runner mode to its own full log, also after a
  failure, and records image tags around every `--setup-runtime` mode;
- lists manual steps and workspace checks as not run. Workspace checks, such
  as `python3 -I tools/parity.py check block`, need the kit checkouts beside
  the monorepo, so the session that changes the guidelines runs them instead;
- writes `summary.txt`: each build and entry with its exit status and result
  line, then every skipped test with its reason. A skip that asks to prepare
  an image is marked `NOT PREPARED` and fails the run;
- packs the logs, `summary.txt`, `checklist.txt`, `env.txt` and image lists
  into `~/hull-vX.Y.Z-<host>-<time>.tar.gz`, a new archive for each run,
  beside the directory of the same name.

Its exit status is zero only when every build and entry passed. It never
commits, switches branches, fetches, pushes or removes images. To rerun only
some entries, name them as `checklist.txt` does, for example `unit`,
`hull-jade-runtime` or `hull-amber-setup-runtime`. The preflight and builds run
again into a new archive:

```bash
bash tools/release-run.sh --only hull-jade-runtime vX.Y.Z
```

Record each host result in the release record with the archive name and the
build, entry, skip and `result:` lines of its `summary.txt`. Keep archives
with the operator's records; the repository holds only the summaries. Fix a
defect from these runs through the continuous cycle. A fix ships in a patch
release when the user asks.

#### Pull the pinned images

The runner pulls a product base only when it is absent and never pulls for the
guard toolchain and engine builds, so each host first pulls the digest-pinned
bases of the checked-out recipes and the test samples of its architecture, `x86_64` or `aarch64` as `uname -m` reports it. The recipes
cover the runtime base, guard toolchain, session engine, proxy, PowerShell
lint image and the architecture's systemd sample. The Alpine sample comes
from `tests/engine_runtime_cases.py`. The ShellCheck and actionlint images are
not in this list: `tools/shellcheck.sh` and the actionlint check run them with
`podman run`, which pulls a missing image on demand and reuses a present one.
Without the systemd sample,
`test_systemd_runs_in_nested_containers` skips as `NOT PREPARED` and the run
fails. Write the pull script once on each host, beside the clones and outside
the monorepo clone, because the release runner refuses a clone with untracked
files. The commands use `~/hull-releases`. On the Mac, write it from the Mac
into the directory shared with the machine.

```bash
mkdir -p "$HOME/hull-releases"
cat > "$HOME/hull-releases/pull-release-images.sh" <<'SCRIPT'
#!/usr/bin/env bash
# Pull the pinned bases and test samples of a Hull monorepo checkout for this host.
set -Eeuo pipefail
cd -- "$1"
arch=$(uname -m)
case "$arch" in
    x86_64 | aarch64) ;;
    *) printf 'unsupported architecture: %s\n' "$arch" >&2; exit 1 ;;
esac
bases=$(awk '$1 == "FROM" && $2 ~ /@sha256:/ {print $2}' \
    Containerfile.base network/guard-build.Containerfile launcher/engine/Containerfile \
    network/Containerfile tools/powershell.Containerfile \
    "tests/systemd-sample.$arch.Containerfile")
mapfile -t images <<< "$bases"
alpine=$(sed -n "s/^ *'$arch': '\([^']*\)',\$/\1/p" tests/engine_runtime_cases.py)
[[ -n "$alpine" ]] || { printf 'no %s engine sample in tests/engine_runtime_cases.py\n' "$arch" >&2; exit 1; }
images+=("$alpine")
for image in "${images[@]}"; do
    podman pull "$image"
done
SCRIPT
```

#### WSL

After the user pushes `main` and the annotated `vX.Y.Z` tag, run these lines
in the WSL clone:

```bash
git fetch origin --tags
git switch --detach vX.Y.Z
bash "$HOME/hull-releases/pull-release-images.sh" "$PWD"
bash tools/release-run.sh vX.Y.Z
```

#### macOS Podman Machine

Keep the monorepo clone on the Mac under the home directory in a directory
shared at the same path by the rootless `hull` machine. The commands use
`~/hull-releases`. The machine's default user needs Bash, Git, Python 3.11 or
later, GNU tar, coreutils and its rootless Podman service. Fetch and check out
the tag from the Mac.

```bash
reference="$HOME/hull-releases/hull"
tag=vX.Y.Z
git -C "$reference" fetch origin --tags
git -C "$reference" switch --detach "$tag"
```

Write the pull script above from the Mac. The machine runs it from the shared
path, with no SSH standard input, and pulls the `aarch64` images.

```bash
podman machine ssh hull "bash '$HOME/hull-releases/pull-release-images.sh' '$reference'"
```

Start the release runner inside the machine as a user service. It continues
if the SSH connection drops. Follow its output with the user journal.

```bash
unit="hull-release-$tag-$(date +%Y%m%d%H%M%S)"
podman machine ssh hull "cd '$reference' && systemd-run --user --same-dir --collect --unit='$unit' bash tools/release-run.sh '$tag'"
podman machine ssh hull "journalctl --user -f -u '$unit'"
```

Copy each completed archive from the machine's home directory to the Mac.
Use the archive name reported by the runner. The release record cites the Mac
copy, which survives machine recreation.

```bash
archive=hull-vX.Y.Z-machine-time.tar.gz
archives="$HOME/hull-releases/archives"
mkdir -p "$archives"
podman machine ssh hull "cp -- \"\$HOME/$archive\" '$archives/'"
test -s "$archives/$archive"
```

## Mirror validators

To verify the dependency mirror end to end against a product tree, use the
two reference-only validators. Both read the product's `agent/profile.json`,
derive its name, environment prefix and shell invocation, and refuse the
monorepo checkout while naming `python3 -I tools/assemble.py build <name>
--output <dir>`.

Assemble a product privately from the monorepo or pass an extracted or
assembled product tree:

```bash
python3 -I tools/assemble.py build hull-amber --output /path/to/hull-products
bash tools/mirror-validate.sh --product hull-amber
bash tools/mirror-validate.sh /path/to/hull-products/hull-amber
bash tools/mirror-validate.sh --require-nested --no-live /path/to/hull-products/hull-amber
```

On Windows (PowerShell 5.1 or PowerShell 7), validate a product tree extracted
from a `.zip` or assembled:

```powershell
.\tools\mirror-validate.ps1 -Checkout D:\path\to\hull-amber
.\tools\mirror-validate.ps1 -Checkout D:\path\to\hull-core -RequireNested
.\tools\mirror-validate.ps1 -Checkout D:\path\to\hull-core -NoLive
```

The same product-tree rule applies to the Windows entry validator:

```powershell
.\tools\windows-validate.ps1 -Checkout D:\path\to\hull-amber
```

Use the [Apple Silicon checklist](templates/macos.md.tmpl#verification-checklist) for the
macOS host checks, and read the
[publication privacy rules](propagation.md#publication-privacy) before pushing
tags or records.
