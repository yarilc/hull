# mirror-validation Specification

## Purpose

Validate the end-to-end dependency mirror behavior for any Hull product tree assembled or extracted from the monorepo across native Linux (Rocky Linux 9), WSL, and Windows Podman Machine without disturbing operator state. The validators read the product's `agent/profile.json`, refuse the monorepo root, and can assemble a product on request; they cover build-context preflight, host mirror library operations, session mirror and provider checks, offline regression, adaptive nested systemd and DNF checks, and structured logs.

## Requirements

### Requirement: Static build-context preflight
Before launching sessions, both validators SHALL inspect the target product tree and fail a dedicated preflight case if `Containerfile` or `.containerignore` omits `network/revisions.py`, or if `network/.containerignore` omits any `mirror*.py` module copied by `network/Containerfile`. Preflight SHALL NOT require bundled `setup/mirror-catalog/` files.

#### Scenario: Missing revisions entry in a wrapper checkout
- **WHEN** a product tree's `Containerfile` or `.containerignore` lacks `network/revisions.py`, as in a tree edited by hand
- **THEN** the build-context preflight case reports `RESULT FAIL` naming the missing entry

#### Scenario: Checkout without bundled mirror catalog passes preflight
- **WHEN** a validator runs against a product tree whose `setup/mirror-catalog/` directory has been removed and whose `Containerfile`, `.containerignore`, and `network/.containerignore` are aligned
- **THEN** the build-context preflight case reports `RESULT PASS`

### Requirement: Host mirror library CLI validation without operator side effects
`tools/mirror-validate.sh` SHALL run `--hull-mirror add`, `list`, `verify`, and `remove` on host Python with an isolated private `0700` `XDG_DATA_HOME` library and temporary workspace, leaving `~/.local/share/hull-mirrors` unchanged. It SHALL generate temporary RPM and multi-ecosystem profile files outside writable mounts, verifying installation, live probing, and refusal of unsafe `/tmp` paths.

#### Scenario: Isolated library on Rocky Linux 9 host Python 3.9
- **WHEN** `tools/mirror-validate.sh` runs on native Rocky Linux 9 with host Python 3.9
- **THEN** `--hull-mirror add` for generated temporary Rocky 9 and AL2023 profile files, `list`, `verify`, `/tmp` refusal, and custom multi-ecosystem profile `add`/`verify`/`remove` execute against the isolated `XDG_DATA_HOME` library and leave `~/.local/share/hull-mirrors` untouched

#### Scenario: Podman Machine automatic namespace entry
- **WHEN** `tools/mirror-validate.sh` runs inside a Podman Machine WSL distribution outside the machine's `systemd` namespaces
- **THEN** it re-executes itself inside the machine's namespaces through `launcher/windows/enter.sh` before running Podman or wrapper commands

### Requirement: Windows entry and Windows-drive profile validation
`tools/mirror-validate.ps1` SHALL run on PowerShell 5.1 and 7 with ASCII-only LF source, invoking `<checkout>\<name>.ps1`. It SHALL generate temporary validation-named RPM and multi-ecosystem profiles on a Windows drive outside writable mounts, verifying drive-path import, overlap refusals, and cleanup of only its own validation profiles and temporary folders without disturbing operator profiles.

#### Scenario: Windows-drive profile import and boundary refusals
- **WHEN** `tools/mirror-validate.ps1` runs against a mirror-capable installation on Windows with Podman Machine
- **THEN** adding generated temporary RPM and custom multi-ecosystem profiles from a Windows drive outside writable mounts succeeds and verifies live, overlapping paths inside the workspace, widened worktree, or entry directory are refused, and previously installed operator profiles (including any operator-installed `rocky9` or `al2023` profile) remain intact after cleanup

### Requirement: Live mirror session validation
Both validators SHALL qualify and launch a `mirror` session verifying `CapEff=0`, `NoNewPrivs=1`, client settings (`PIP_INDEX_URL`, `npm_config_registry`, `GOPROXY`, `/opt/hull-egress/client/*`), direct egress denial, HTTP `403` controls, live `repomd.xml` HTTP `200` reads, clean-cache `npm install`, and adaptive live `go get` with `GOSUMDB=sum.golang.org` against `validate-mirror-langs` (`sumdb` `https://sum.golang.org/`). `--no-live`/`-NoLive` SHALL skip live fetches.

#### Scenario: Live mirror checks pass
- **WHEN** a validator runs against a prepared installation in `mirror` or `provider` mode with network access
- **THEN** mirror hardening, HTTP `403`/`200`, and fresh-cache `npm install` cases report `RESULT PASS`

#### Scenario: Adaptive live Go verification when Go is available
- **WHEN** a validator runs with live checks enabled and `go` is available on the session `PATH` (for example through the default `go` toolchain)
- **THEN** the session runs `go get golang.org/x/text@v0.21.0` with `GOSUMDB=sum.golang.org` against the narrow `golang.org/x/text` prefix and `https://sum.golang.org/` `sumdb`, confirming checksum-verified resolution and `RESULT PASS`
- **AND** when `go` is absent from the session `PATH`, the check reports `RESULT SKIP` cleanly

#### Scenario: Offline-only invocation skips live network checks
- **WHEN** the operator passes `--no-live` (or `-NoLive` on PowerShell)
- **THEN** live upstream verification, `repomd.xml` fetch, `npm install`, live `go get`, and nested DNF downloads report `RESULT SKIP` with an explicit reason while local preflight, boundary, hardening, HTTP `403`, and `offline` checks still run

### Requirement: Offline regression and provider coexistence
Both validators SHALL verify an `offline` regression (`--hull-qualify` and a session with no listener on `127.0.0.1:18081`). When an agent wrapper's saved mode is `provider`, validators SHALL also verify that `provider` mode serves `/mirror/` and blocks unauthorized routes without credentials or live provider API requests.

#### Scenario: Offline regression and provider mirror coexistence
- **WHEN** a validator runs against a wrapper installation with saved `provider` mode
- **THEN** the `offline` session confirms `127.0.0.1:18081` is unreachable and the `provider` session confirms `/mirror/` serves approved routes while rejecting write/traversal requests with HTTP `403`

### Requirement: Adaptive nested systemd and DNF validation
Both validators SHALL inspect the session container engine for Rocky Linux 9 and Amazon Linux 2023 target images and, when present (and live checks are enabled), verify nested `systemd` + DNF `gpgcheck=1` installation, `--network=none` isolation, and nested `podman build --pull=never --network=host`. When target images are absent, nested cases SHALL report `RESULT SKIP` by default and `RESULT FAIL` when `--require-nested` / `-RequireNested` is specified.

#### Scenario: Target images absent by default
- **WHEN** the session engine holds no Rocky Linux 9 or Amazon Linux 2023 target image and `--require-nested` is not passed
- **THEN** the nested DNF cases report `RESULT SKIP` stating the missing image and do not fail the run

#### Scenario: Target images absent with strict flag
- **WHEN** `--require-nested` (or `-RequireNested` on PowerShell) is passed and a required target image is absent
- **THEN** the nested DNF case reports `RESULT FAIL` and the validator exits nonzero

### Requirement: Structured logs, summary, and exit status
Both validators SHALL print one `RESULT PASS|FAIL|SKIP <case>: <detail>` line per check, save full command logs and a summary report in a dedicated temporary or per-run log directory, and exit `0` only when zero cases report `FAIL`.

#### Scenario: Failing check in the middle
- **WHEN** one case fails while earlier and later checks can still execute
- **THEN** the remaining independent cases still run, the summary lists every `RESULT` line with totals, and the validator exits nonzero

### Requirement: Profile-driven delta validation of every product
`tools/mirror-validate.sh` and `tools/mirror-validate.ps1` SHALL take a product tree, assembled or extracted from a release archive, read its `agent/profile.json` and run the dependency mirror delta matrix against it. When `native.command` is not `bash`, session commands SHALL pass `--hull-shell` before `-c`. Given the monorepo checkout, they SHALL refuse it and name the command that assembles a product.

#### Scenario: Reference product tree
- **WHEN** the operator runs either validator against an assembled or extracted `hull-core` tree
- **THEN** the validator derives the product name, environment prefix, and direct shell invocation without `--hull-shell`

#### Scenario: Agent product tree
- **WHEN** the operator runs either validator against an assembled or extracted `hull-amber` or `hull-jade` tree
- **THEN** the validator uses that product's name, environment prefix, and `--hull-shell` before `-c`, and enables the `provider` and `/mirror/` coexistence checks when the product declares authentication methods

#### Scenario: Monorepo checkout given
- **WHEN** the operator gives the monorepo checkout as the target
- **THEN** the validator exits nonzero before any session and names `python3 -I tools/assemble.py build <name> --output <dir>`

#### Scenario: Product assembled on request
- **WHEN** the operator runs `bash tools/mirror-validate.sh --product hull-amber` from the monorepo
- **THEN** the validator assembles `hull-amber` into a private directory and validates that tree
