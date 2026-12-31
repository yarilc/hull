# Claude Notes

## Provider mode and Claude's own traffic

- In provider mode, the `api` method forwards a host `ANTHROPIC_API_KEY` by
  name only with the `anthropic-api` profile. Offline, mirror, audited and
  unrestricted sessions forward no key by default; in those modes,
  `HULL_AMBER_ENV_VARS=ANTHROPIC_API_KEY` explicitly forwards it by name.
  Provider `anthropic-account` sessions never receive it, even when listed in
  `HULL_AMBER_ENV_VARS`. No key is copied into the image or the policy.
- Account sign-in (`hull-amber auth login --claudeai`) needs no API key.
  Its host browser steps are outside container enforcement. SSO and
  third-party clouds or gateways need separately reviewed profiles.
- Provider startup turns off nonessential traffic, the updater, telemetry and
  error reporting, account MCP connectors and artifacts. Documentation lookups
  and runtime plugin downloads stay blocked unless a feature profile allows
  them. Changing Claude's writable settings cannot add network destinations.

## Approval bypass

`HULL_AMBER_YOLO=1` adds `--dangerously-skip-permissions` to that session, in
either state mode. It accepts `1/true/yes` and `0/false/no` in any case; empty
means disabled, and an invalid value stops the launch before image operations.
Shell mode never adds the flag. Disabling YOLO does not neutralize native flags
or saved permission settings. Use it only when the container and its mounts are
a trusted environment: `HULL_AMBER_NETWORK` still sets the network
boundary, which YOLO and Claude's settings cannot widen.

## Toolchains and Claude

The wrapper never edits memory files or installs skills. To have Claude use
the toolchain library, add one line to the project's or your global
`CLAUDE.md`:

```markdown
Read /toolchains/toolchains.md before using or looking for build tools.
```

Recipes cannot set Claude's own variables: `HULL_AMBER_*`,
`CLAUDE_CONFIG_DIR`, every `CLAUDE_CODE_` and `ANTHROPIC_` variable (for
example `ANTHROPIC_BASE_URL`), `DISABLE_TELEMETRY`, `DISABLE_AUTOUPDATER`,
`DISABLE_ERROR_REPORTING` and `ENABLE_CLAUDEAI_MCP_SERVERS`. A toolchain
installed by another wrapper that sets one keeps working here without that
variable, with a warning.

## Image

The image pins Claude Code (the policy's `tested.cli`) and sets
`DISABLE_AUTOUPDATER=1`; `tests/test_image_pins.py` enforces both. `nano` is the
editor, so `/memory` works inside the container.

## Updating pinned image inputs

Move a pin only to a release that the family update admission policy admits
(`hull` `docs/propagation.md`, "Updating pinned upstream inputs").

1. In the monorepo, record a new `CLAUDE_CODE_VERSION` in
   `products/hull-amber/Containerfile.agent` or a new base digest in
   `Containerfile.base`, as applicable. The digest comes from
   `podman pull docker.io/library/node:24-bookworm-slim` and
   `podman image inspect --format '{{.Digest}}'`.
2. For a new Claude Code version, update `tested.cli` to the same version;
   `tests/test_image_pins.py` checks it. Remeasure the Anthropic hosts, and
   raise the policy revision when they change.
3. From the monorepo root, run
   `python3 -I tools/product-tests.py --product hull-amber`.
4. From an assembled product tree, rebuild with
   `HULL_AMBER_NETWORK=unrestricted HULL_AMBER_MAINTENANCE=1 ./hull-amber.sh --hull-build`.
   On a TLS-intercepting network, set `HULL_AMBER_TRUST_HOST_CA=1`, with
   `HULL_AMBER_CA_BUNDLE` when needed: the bundle reaches apt and npm only as
   the `build-ca` secret. Check `claude --version` in the image, and that
   `openspec` is absent.
5. Rerun `--hull-setup`, because the runtime image identity changes.
6. Record the tested version, digest and results in the applicable release
   record under `docs/validation/`, or state change verification in the
   change's `verification.md` or maintenance verification in the commit message
   as directed by `docs/validation/README.md`.

Sessions never update these inputs: the root filesystem is read-only and the
image disables the Claude Code auto-updater.

## Network profile

A managed launch selects `provider` by default because the profile declares
authentication methods; offline sessions cannot reach the Claude API. Provider
sessions forward `ANTHROPIC_API_KEY` by name only with the `anthropic-api`
profile.

### Approved provider hosts

Base profile hosts (policy revision `anthropic-2026-11-08-v2`):

| Profile | Allowed hosts (443) |
| --- | --- |
| `anthropic-api` | `api.anthropic.com` |
| `anthropic-account` | `api.anthropic.com`, `platform.claude.com` |

`claude.ai` and `claude.com` were removed from `anthropic-account` after a
static endpoint inventory of CLI 2.1.316 (OAuth code exchange and refresh at
`platform.claude.com`, account calls at `api.anthropic.com`, authorization pages
in the host browser); sessions now receive policy denials for them. A separately
named operator profile is required to re-add them.
The 2026-11-18 endpoint inventory of CLI 2.1.325 confirmed the same required
hosts for both base profiles. The 2026-12-06 endpoint inventory of CLI 2.1.335
confirmed the same 18 Anthropic and Claude hostnames and the same required hosts
for both base profiles. The 2026-12-20 static inventory of CLI 2.1.352 found the
same 18 hostnames. The dated evidence is in the validation record.

### Claude migration examples

Managed installations use the command printed by setup and qualify the
current boot and effective settings as needed. The examples below use a
manually prepared, protected installation. Use the installed wrapper path in
place of `./hull-amber.sh` when the checkout is agent-writable.

```bash
# Qualify the offline mode without model requests.
HULL_AMBER_NETWORK=offline ./hull-amber.sh --hull-qualify

# Offline shell with the prepared runtime image.
HULL_AMBER_NETWORK=offline ./hull-amber.sh --hull-shell

# Restricted API session with an operator-installed policy.
HULL_AMBER_NETWORK=provider \
HULL_AMBER_NETWORK_PROFILE=anthropic-api \
HULL_AMBER_NETWORK_POLICY="$HOME/.local/lib/hull-amber/current/agent/policies/default.json" \
HULL_AMBER_NETWORK_RUNTIME_DIR="$HOME/.local/state/hull-amber-egress" \
HULL_AMBER_EGRESS_IMAGE="$egress_image" \
./hull-amber.sh

# Select anthropic-account (api.anthropic.com, platform.claude.com) for account login/reuse/refresh.
# Prepare service/image/runtime per README; see validation/README.md for evidence limits.
# Explicit broad-network compatibility.
HULL_AMBER_NETWORK=unrestricted ./hull-amber.sh

# Operator-controlled preparation; runtime mode does not filter build traffic.
HULL_AMBER_NETWORK=unrestricted HULL_AMBER_MAINTENANCE=1 \
./hull-amber.sh --hull-build
```

Changing profiles or adding endpoints requires an operator policy revision and
revalidation. An agent-writable launcher cannot protect its own future launches;
install launcher/helpers/policies outside every writable workspace/state tree.
