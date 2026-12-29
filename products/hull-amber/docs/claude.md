# Claude Notes

## Provider mode and Claude's own traffic

- The `api` method forwards a host `ANTHROPIC_API_KEY` by name with the
  `anthropic-api` profile only, never with `anthropic-account`. Offline and
  unrestricted sessions get no key unless `HULL_AMBER_ENV_VARS` lists it
  in unrestricted mode. No key is copied into the image or the policy.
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
(`hull-core` `docs/propagation.md`, "Updating pinned upstream inputs").

1. Record `CLAUDE_CODE_VERSION`, or a new base digest, in `Containerfile`. The
   digest comes from `podman pull docker.io/library/node:24-bookworm-slim` and
   `podman image inspect --format '{{.Digest}}'`.
2. For a new Claude Code version, update `tested.cli` to the same version;
   `tests/test_image_pins.py` checks it. Remeasure the Anthropic hosts, and
   raise the policy revision when they change.
3. Rerun `tests/test_image_pins.py` and `tests/test_wrapper.py`.
4. Rebuild with
   `HULL_AMBER_NETWORK=unrestricted HULL_AMBER_MAINTENANCE=1 ./hull-amber.sh --hull-build`.
   On a TLS-intercepting network, set `HULL_AMBER_TRUST_HOST_CA=1`, with
   `HULL_AMBER_CA_BUNDLE` when needed: the bundle reaches apt and npm only as
   the `build-ca` secret. Check `claude --version` in the image, and that
   `openspec` is absent.
5. Rerun `--hull-setup`, because the runtime image identity changes.
6. Record the tested version, digest and results with the date in
   `docs/validation.md`.

Sessions never update these inputs: the root filesystem is read-only and the
image disables the Claude Code auto-updater.
