# Publication privacy, toolchain kits and update admission

This guide covers what remains shared across the Hull family: the publication
privacy policy, the toolchain kit release files, and the policy that admits
pinned upstream inputs. Product assembly, releases and host runs are described
in [release cycles](release-cycles.md) and the product definitions under
`products/`.

## Publication privacy

Configure a GitHub-provided noreply address for each clone that creates commits
or annotated tags. Copy it from your GitHub email settings, then check the
effective author and committer.

```bash
git config --local user.email '<your GitHub noreply address>'
python3 -I .github/scripts/privacy.py identity
```

Git accepts per-command and environment overrides. If the check reports an author
or committer violation, review those overrides as well as the repository setting.
Both GitHub user noreply formats are supported. GitHub's web-flow service mailbox
is also permitted for the committer role.

The checker reads original Git metadata for every commit reachable beyond the
repository's fixed public baseline and reads each annotated tagger along the
path to the target commit. For a history error, use a complete clone containing
that baseline. For rejected unpublished objects, correct the identities before
offering them for transfer. A mailmap changes display names and addresses only.

Previously distributed commits, tags, archives, checksums and attestations retain
their original contents. The policy covers new objects past the baseline and
current publication candidates.

Enable local checks explicitly from a reviewed checkout of each pushing clone.
Linked worktrees share the installed copies in the clone's Git directory.
Run `install` again from a reviewed revision to update them.

```bash
python3 -I .github/scripts/privacy.py hooks install
python3 -I .github/scripts/privacy.py hooks status
python3 -I .github/scripts/privacy.py hooks remove
```

If Git has a custom hook path or an existing hook conflicts, keep that setup
and integrate the checks into the existing hook chain. Run `identity` and
`staged` before commits and automatic merges. Pass Git's pre-push input to
`python3 -I /path/to/reviewed/privacy.py hook pre-push` from the existing push
hook. Keep the integrated checker in trusted storage. Removal preserves
files edited since installation.

For manual verification, use each proposed branch and tag ref. Substitute the
ref names you intend to push.

```bash
python3 -I .github/scripts/privacy.py check --ref refs/heads/main
python3 -I .github/scripts/privacy.py check --ref refs/tags/v1.2.3
```

GitHub CI repeats the repository and release checks after checkout. Use the
local checks to catch a disclosure before the objects are transferred.

The documentation check recognizes placeholders and the synthetic or system
profiles `agent`, `alice`, `bob`, `core`, `default`, `example`, `me`, `node`,
`operator`, `podman`, `public`, `root`, `runner`, `sandbox`, `test` and `user`.
Prefer `$HOME`, `%USERPROFILE%`, `<workspace>`, `me` or `operator` in new examples.
Example addresses are synthetic at `example.com`, `example.net` and
`example.org`, below `.example`, `.invalid` and `.test`, and with the bare
local part `user` at any domain, as in `user@github.com`.


## Toolchain kits

The eleven toolchain kit repositories (`go-toolchain`, `node-toolchain`,
`python-toolchain`, `rust-toolchain`, `jvm-toolchain`, `openspec-toolchain`,
`powershell-toolchain`, `al2023-systemd-toolchain`,
`rocky9-systemd-toolchain`, `docgen-toolchain`, `bbrelay-toolchain`) share their release files
with each other, not with the product trees. The source is `toolchain-kit/` in this
checkout:

- `toolchain-kit/.github/workflows/ci.yml`: the kit `verify` job;
- `toolchain-kit/.github/workflows/release.yml`: the tag-triggered release;
- `toolchain-kit/.github/scripts/package_kit.py`: the packager and the smoke
  record check. `tests/test_kit_packaging.py` covers it here.
- `toolchain-kit/.github/scripts/privacy.py`: the checker shared with the
  product workflows and packager.

A kit copies `toolchain-kit/.github/` unchanged into its own `.github/`. Its
`tests/test_reference_copy.py` pins an annotated tag of this repository named
`kit-ref-N`, the tag's commit and the SHA-256 of every copied file, and
compares the copy with the tag in a sibling `hull` checkout (kits pinned
before `kit-ref-9` look for `hull-core`). The
`kit-ref-N` series is independent of product releases. To change a shared kit
file, change it here, tag the result `kit-ref-N+1`, and update each kit's copy
and manifest in the same kit commit. Never edit a kit's copy directly.

Make that update with `python3 -I tools/propagate_kit.py [--apply] <kit-dir> kit-ref-N`,
where `<kit-dir>` is the kit's checkout. Without `--apply` it prints what would
change. With it, the kit's `.github/` becomes the tag's `toolchain-kit/.github/`
tree, and `tests/test_reference_copy.py` is rendered from the tag's
`toolchain-kit/test_reference_copy.py.in` with the tag, its commit and the
SHA-256 of every copied file. The kit tree must be clean.

Each kit keeps two files of its own at its root:

- `release.json`: the archive name, extra `include`/`exclude` paths, the
  `unit` test files CI runs (default: every `tests/test_*.py`), and the
  required offline `smoke` tests. Mirror smoke tests are never required.
- `release-smoke.json`: the operator smoke record. For each of `x86_64` and
  `aarch64` it records the candidate `commit`, `date`, `operator`, `host` and
  a `tests` object that maps each required smoke test to `pass`.

Both packagers keep `AGENTS.md`, `CLAUDE.md`, the validation record and
`release-smoke.json` in the repository. Links to a validation record are
pinned to the source commit and keep valid heading fragments. Kit
`release.json` can include a build helper such as `tools/bundle.py`. The
repository records stay excluded even if an include names a record or its
directory. A build script that needs data from a repository record must move
that input to a file eligible for the payload.

The dry-run checks the actual tar and ZIP members and generates the final
notes in memory. Only the product packager `package_release.py` lets an untagged
build use a development version without a matching changelog section;
`package_kit.py` always requires the changelog section of the kit's `VERSION`.
Tagged releases require complete notes. The smoke check prints the architecture and confirmed commit.

A kit release follows these steps:

1. Run every required smoke test in a Hull session on x86_64 and on aarch64,
   on the candidate commit. For `al2023-systemd` and `rocky9-systemd`, this
   includes the systemd smoke test, which the operator confirms.
2. Record both runs in `release-smoke.json` and commit only that file.
   `python3 -I -B .github/scripts/package_kit.py --check-smoke vX.Y.Z` must
   pass locally. A later change to any other file invalidates the record.
3. Push `main`, and confirm the `verify` job passed on that exact commit. Its
   `--report-smoke` line says whether the record confirms `VERSION`.
4. Create and push the annotated tag `vX.Y.Z`. The release workflow checks
   the tag, the changelog section and the smoke record again before it
   packages, attests and publishes.
5. Download the assets, run `sha256sum -c SHA256SUMS`, and verify the
   attestations with `gh attestation verify <file> --repo <owner>/<kit>`.
   Or run `python3 -I tools/verify-published-release.py --kit vX.Y.Z <kit>...`
   from this checkout: for each kit it requires exactly the `.tar.gz`, `.zip`
   and `SHA256SUMS` assets, downloads them into a new directory, verifies the
   checksums and the build provenance attestations, and compares the two
   archive formats. It needs `gh` with network access and a login, and it exits
   non-zero unless every kit passed.

## Updating pinned upstream inputs

The family pins the third-party software it builds on. A pinned upstream input
is any version, digest, checksum or lock entry by which a Hull product tree or
a kit selects such software:

- the agent CLI of each product definition (`products/<name>/Containerfile.agent`
  or `.version`);
- every base image, and the auxiliary images of the monorepo `hull`: the proxy, the
  guard compiler, the session engine, ShellCheck, PowerShell and the test
  samples;
- the components and base images of each kit's recipes and `Containerfile`;
- locked packages, such as `docgen-toolchain/image/requirements.lock`;
- the GitHub Actions pinned by commit in every workflow.

`tools/update-inputs.json` in the monorepo declares each of these inputs for
the monorepo and the eleven kits. An entry gives the input's group (`products` or
`kits`), its sources, its release line or channel and its support window. It
also lists the locations that hold its pin: one owner and its copies. A change
that adds a pin, moves one to another file or adds a copy updates the
inventory in the same change. `python3 -I tools/update-check.py inventory`
reads every location offline and lists the copies that differ from their
owner. It also scans the tracked files of the checkouts for pin-shaped text
that no location reads, and exits 1 on such a gap or on a location whose
pattern no longer matches. `test_update_check` runs that scan on the monorepo
checkout whenever a file that holds a pin changes.

In the monorepo, the node base pin lives in `Containerfile.base`, which the
assembler composes into each product recipe. A node-base pin update edits
`Containerfile.base`, then runs the product checks and packaging.

Each agent CLI input is owned by its product definition under `products/<name>/`:
the image fragment `Containerfile.agent`, `.version` or the policy file. Change
the owner there, run the product tests, and record the evidence in the release
record. The record policy is in [the validation records](validation/README.md).

A pin changes only to a release that the update admission policy admits at an
update check (the `upstream-update-admission` spec). Stability and security
come before novelty. Keeping the current pin is always allowed, except when
the emergency path below or an expired support window forces a move. Runtime
sessions never change a pin.

### Order of the conditions

```
 releases after the current pin
        |
        v
 [stable channel] --no--> excluded (pre-release, faster channel)
        |                         |
        v                         +--> emergency path?
 [not withdrawn] --no--> excluded
        |
        v
 [>= 36 h public] --no--> pending: "candidate at <time>"
        |
        v
 [no younger fix] --no--> excluded: fall back to an earlier
        |                 release free of the defect, or hold
        v
 [review passed] --no--> excluded or held, with the reason
        |
        v
 newest such release = admitted (or hold the pin)

 every check also:  emergency scan  +  support report
```

The mechanical conditions come first, so the review reads only what can still
be admitted. The review still reads every release up to the newest one,
because hotfixes show up in the younger releases.

1. **General availability.** A candidate is a final release of the input's
   declared release line. Exclude anything the version, the registry or the
   vendor marks as not final: semantic-version pre-release identifiers (such as
   `-rc.1` or `-beta.2`), registry pre-release flags (a GitHub release flagged
   as a pre-release), and nightly, canary, alpha, beta, release candidate,
   preview, insiders, next, dev, test, snapshot or experimental builds,
   channels and tags. Never pin a floating tag such as `latest` or `edge`. A
   suffix that a vendor puts on every final build, such as ACLI's
   `1.3.42-stable`, does not exclude a release.
2. **Stability channel first.** When the vendor runs a stability or LTS
   channel, the candidate is the release that this channel designates at the
   check, and the declared release line follows that channel. Examples are
   the `stable` dist-tag of `@anthropic-ai/claude-code`, and the LTS lines of
   Node.js, PowerShell (7.6), Temurin (21) and Ubuntu (24.04). The vendor
   promotes to such a channel only after its own soak, which a check cannot
   rebuild. A faster channel is used only through the emergency path.
3. **Not withdrawn.** Exclude a release that its vendor deprecated (npm
   `deprecated`), unpublished, yanked (PyPI `yanked`), retracted (a Go
   `retract`), removed from its release page or update manifest, or told users
   to skip. A manifest that returns to an earlier version withdraws the newer
   one. When the current pin is withdrawn, handle the input through the
   emergency path.
4. **At least 36 hours public.** Count from the release's publication time on
   its source, as the table below lists. When sources disagree, the later time
   counts, because a re-upload or a late tag move restarts the clock. Record
   the source of each time. A release under 36 hours is pending: the record
   states when it reaches 36 hours.

   **Bounded exemption for bbrelay.** For the `bbrelay` input only, a release
   below `1.0.0` is not pending for its age: the 36-hour wait does not apply,
   every other condition still applies, and the record states that the
   exemption ends at `1.0.0`. From `1.0.0` on the wait applies again without
   another change. `tools/update-inputs.json` declares this with
   `wait_exempt_below`, which the tool honors and the guard test limits to
   `bbrelay`.
5. **No younger fix.** Exclude a candidate when a newer release, public for
   less than 36 hours, fixes a defect that meets three conditions: it affects
   the family's use, the candidate carries it, and it came in after the current
   pin. Exclude it also when the newer release presents itself as a hotfix of
   the candidate. Then fall back to the newest earlier release that is free of
   the defect and meets every condition, or keep the pin until the fix itself
   is admitted. A defect that the current pin already carries does not exclude
   a candidate: moving does not make it worse. A burst of releases is a
   signal: read every release in it as a possible hotfix.
6. **Review passed.** See "Reviewing changelogs and documentation" below.

| Source | Publication time |
| --- | --- |
| npm | `time[<version>]` of `https://registry.npmjs.org/<package>` |
| GitHub release | `published_at` of `https://api.github.com/repos/<owner>/<repo>/releases` |
| PyPI | `upload_time_iso_8601` of `https://pypi.org/pypi/<package>/json`, which also carries `yanked` |
| Direct download or vendor manifest | the artifact's `Last-Modified` header |
| Docker Hub image digest | `tag_last_pushed` of `https://hub.docker.com/v2/repositories/<namespace>/<repo>/tags/<tag>` |
| Quay image digest | `last_modified` of `https://quay.io/api/v1/repository/<namespace>/<repo>/tag/?specificTag=<tag>` |
| Other registries | the push time when the registry reports one, otherwise the image config's `created` |

### The family's use

The family's use is what a product tree or a kit actually runs:

- the agent CLI and its terminal interface in a Linux container, including
  headless runs;
- the toolchain commands of a kit;
- the packages of an image.

It excludes desktop applications, browser extensions, IDE plugins and other
operating systems. A defect or an advisory outside the family's use excludes
nothing and triggers no emergency. The record then states why it does not
apply.

### Reviewing changelogs and documentation

Before a release is admitted, read the vendor's release notes or changelog for
every release after the current pin up to the newest one published, including
releases too young to be candidates. Also read the vendor's upgrade notes,
known issues and security advisories. Note:

- breaking changes;
- new or changed network endpoints;
- runtime requirements, such as `engines.node`;
- state or configuration paths;
- license changes.

The findings feed the obligations each input already has, in the same change
as the pin. Examples are a product definition's endpoint inventory, `tested.cli` and
policy revision, or a kit's `CHANGELOG.md` and smoke record. When the vendor
publishes no notes, record it. Admit the release only after the comparison
that the input's own procedure provides, such as a static endpoint inventory,
or keep the pin.

| Input | Sources |
| --- | --- |
| Agent CLI | GitHub releases or `CHANGELOG.md`, the vendor's docs and known issues, security advisories (GHSA) |
| Image digest of the same tag | the distribution's security notices (Debian DSA/DLA, Ubuntu USN, Amazon Linux ALAS, Rocky RLSA, Alpine secdb) and the image's version labels for the period |
| Language toolchain | the release notes and security page of Go, Rust, Node.js, CPython or python-build-standalone, Temurin, Maven |
| Locked package | the package's changelog and advisories |
| GitHub Action | the release notes, and the `runs.using` runtime of its `action.yml` |
| Session engine, ShellCheck, PowerShell | the release notes and the vendor's security advisories |

### Emergency fixes

Every check looks for releases after the current pin that fix a security
vulnerability or a critical defect: a crash at startup, data loss, broken
authentication or a broken installation. When the defect affects the family's
use of the current pin, the fixing release is always evaluated, even when it
is under 36 hours old, has a younger fix of its own or lies outside the
stability channel. A withdrawn current pin enters the same path.

An emergency release is admitted only when all of these hold:

- it is a general-availability release and is not withdrawn;
- it passed the review;
- a vendor source other than the package registry confirms the fix: a
  security advisory, a CVE record, the vendor's security page or the release
  notes in the vendor's repository. An attacker who takes over a registry
  account can publish a release and its metadata, but rarely a matching
  advisory elsewhere.

The record names the defect, the confirming source and each condition it
waived. It also lists, as a pending follow-up, a recheck once the release is
36 hours old. If the recheck finds the release withdrawn, or superseded by a
fix of its own, a new emergency check runs for the input.

### Support windows

Every check reports, with the date, each pinned input whose release line has
lost security support or loses it within 180 days. Long-term support from the
vendor or the distribution counts as support: Debian 12 is supported until
2028-06-30 through Debian LTS. Take the dates from the vendor's own lifecycle
page. An aggregator such as endoflife.date may serve as an index, but the
record names the vendor page. An input past its end of support moves to a
supported line through its own change, under this policy.

### Examples from 2026-12-18

- **Claude Code.** Under an age-only rule, 2.1.351 was the newest release
  older than 36 hours. 2.1.352, 23 hours old, fixed regressions introduced in
  2.1.348 and 2.1.349, so the age-only choice was a release with known
  regressions. Under this policy the stability channel decides: the `stable`
  dist-tag designated 2.1.345.
- **OpenCode.** 2.6.0 reached 36 hours that evening, after 2.6.1, 2.6.3 and
  2.6.4 had shipped within 27 hours of it. Most of their fixes concern the
  desktop application and the Web UI, outside the family's use. But 2.6.4
  also fixes a core defect in the context limits that 2.6.0 added, so 2.6.0
  to 2.6.3 are excluded, and 2.5.1 stays the candidate until 2.6.4 is
  admitted.
- **Too young.** Codex 0.179.0 and Antigravity 1.6.0 were published on
  2026-12-17 and became candidates 36 hours later, on 2026-12-19.
- **No notes.** ACLI 1.3.43-stable was 36 hours old at the check, but
  Atlassian published no notes for it, so it waits for the comparison of
  `hull-opal`'s own procedure.
- **Support.** The guard compiler's Alpine 3.20 has been out of support since
  2026-04-01. Node.js 22 loses support on 2027-04-30, inside the 180-day
  window.

### Recording a check

Record each check in the release record `docs/validation/vX.Y.md` (see
[the record policy](validation/README.md)), which holds the update-check
admission tables. The archived product records under `docs/validation/archive/`
are history and receive no check. Start the record from the
draft that `tools/update-check.py check` prints (see "Running a check").
Each record holds the check time in UTC, the SHA-256 of
`tools/update-inputs.json` and the monorepo commit that the draft names,
and one table per input group:

| Input | Current pin | Releases after the pin (publication time, source) | Excluded (condition, source read) | Decision | Pending (candidate at) |
| --- | --- | --- | --- | --- | --- |
| `<input>` | `<version or digest>` | `<version> (<UTC time>, <source>)`, ... | `<version>`: `<condition>`, `<notes read>` | admit `<version>`, or hold | `<version>` at `<UTC time>` |

The draft fills the pins, the releases with their times and sources, the
exclusions by conditions 1 to 4 and the pending times. Its "Decision" cell
holds the tool's reading: `review: candidate <id>`, `keep: nothing newer`,
`keep: no candidate yet` or `unavailable: <reason>`. After the review, the
agent completes "Excluded" with the notes read and the younger fixes found,
and replaces each "Decision" cell with its decision: admit, or hold with the
reason. The record keeps the agent's decisions, never the draft's readings.

Below the tables, the record lists:

- the support windows that are past or within 180 days, with their dates and
  vendor pages;
- each emergency, with its defect, its confirming source, the waived
  conditions and its recheck;
- the follow-up work that the check calls for.

Each repository applies the admitted pins from the check on one branch with
one maintenance record. Name the held candidates and their recheck times
alongside the pins that moved. See [pin batches](release-cycles.md#pin-batches).

### Applying a pin

Batch admitted pins on one branch and in one record. When a new pin changes
behavior stated by a requirement, apply it through a planned change. For
updates that keep that behavior, edit any pinned or measured version named by
the requirement in the main spec in place and identify the edited lines in
the record. Use the maintenance procedure of the `runtime-image` spec for
image pins:

1. Admit the new version or digest under this policy, and record the check.
2. Edit the admitted pins. Capture a base digest with
   `podman pull <image>:<tag>` followed by
   `podman image inspect --format '{{index .RepoDigests 0}}' <image>:<tag>`,
   and check it against the registry index.
3. Run `python3 -m unittest discover -s tests -p test_image_pins.py`.
4. Assemble the reference product and rebuild it with the exact maintenance
   opt-in:
   `python3 -I tools/assemble.py build hull-core --output <dir>` then
   `(cd <dir>/hull-core && HULL_CORE_NETWORK=unrestricted HULL_CORE_MAINTENANCE=1 ./hull-core.sh --hull-build)`.
   On a TLS-intercepting network, also set `HULL_CORE_TRUST_HOST_CA=1`,
   with `HULL_CORE_CA_BUNDLE` when needed, so that the bundle reaches the
   build as the `build-ca` secret.
5. Rerun `--hull-setup`, or `--hull-qualify` for a manually prepared
   installation, because the runtime image identity changes.
6. Add one entry per input under `## [Unreleased]` in `CHANGELOG.md`, naming
   the old and new pins. Add the dated check with the versions, digests and
   results to the release record under `docs/validation/`.

Each product applies its pin under `products/<name>/` with its own procedure;
a kit applies a pin through its "Updating pinned image inputs" section or the
kit release steps above.

### Running a check

Start every check from the tool's draft. Run it in the monorepo checkout, with the
kit checkouts beside it, and keep its output under `.scratch/<topic>/` in the
workspace root:

```bash
python3 -I tools/update-check.py check --group products > ../.scratch/<topic>/products.md
python3 -I tools/update-check.py check --group kits > ../.scratch/<topic>/kits.md
```

`--repo`, `--group` and `--input` narrow a run, and `--json` prints the same
results as JSON. The tool first scans the checkouts in scope, as `inventory`
does. Then it queries the sources of each input and applies conditions 1 to
4 in order. It also marks the signals for the review: the releases after the
candidate, bursts of general-availability releases, OSV advisories against
the current pins, a withdrawn pin, a manifest rollback, and the candidate's
`runs.using` for an Action. The "no younger fix" condition and the review stay
with the agent, and the tool admits nothing. It exits 0 when every input in
scope is answered and covered, and 1 on an inventory gap, a stale location or
an unavailable input, each named in the draft. It exits 2 on an invalid
inventory or scope, a missing checkout or a missing Git.

The tool sends a generic user agent and reaches only the hosts that the
inventory declares for each source kind. It sends `GITHUB_TOKEN`, when set,
only to `api.github.com`. A query that fails makes its input unavailable,
with the reason, and the draft lists it under "Follow-up": the tool never
guesses an answer. Make that query by hand, with a script under
`.scratch/<topic>/`, and say so in the record. Distribution security feeds
(Debian, Alpine, Rocky Linux, Amazon Linux, Ubuntu) are read by the agent.

A check needs direct HTTPS access to the registries and the vendors' sites.
In an offline or mirror session it is unavailable. The dependency mirror
also refuses rewritten npm metadata larger than its 64 MiB index limit and any
other index larger than 8 MiB. The unauthenticated GitHub API allows 60
requests an hour, and one run of each group takes about a dozen. Retry a
refused query later instead of guessing its answer. Remove the scratch
directory once the check is recorded.

## Family alignment

The family workspace block in `AGENTS.md`, from
`<!-- family-workspace:start -->` to `<!-- family-workspace:end -->`, has the
same text in the monorepo, the eleven kits listed under
[Toolchain kits](#toolchain-kits) and the workspace root. With the block, every
`CLAUDE.md` of those repositories must hold exactly `@AGENTS.md`.
`tools/parity.py` checks those copies against the monorepo's own `AGENTS.md`,
whatever its checkout directory is named, and writes the block into copies
that differ.

```bash
python3 -I tools/parity.py check block    # report differing block copies and CLAUDE.md files
python3 -I tools/parity.py sync           # write the block into copies that differ
```

The kits are found beside the monorepo checkout or under `--workspace`. `check`
prints one line per differing copy and per invalid `CLAUDE.md`, then a summary
line for `block` and `claude`; it exits 1 when anything differs. `sync` writes
only the working tree, never a `CLAUDE.md`, stages nothing and commits nothing,
and exits 0. Both read every required input first; a missing kit checkout or
root `AGENTS.md`, or an `AGENTS.md` without exactly one pair of block markers,
exits 2 and writes nothing. Item names other than `block` exit 2.

To change the block, edit it in the monorepo's `AGENTS.md`, run `sync`, and
commit the same edit in every repository that it wrote, in the same change.
After a block edit, `check block` reports every copy until `sync` runs. A
new kit joins the list in [Toolchain kits](#toolchain-kits) and `KITS` in
`tools/parity.py` in the same change; `tests/test_parity.py` checks that the
two lists match.
