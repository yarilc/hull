# Spec Delta

## MODIFIED Requirements

### Requirement: Host data directory handoff on macOS
The macOS entry SHALL verify `~/.config/hull` is caller-owned, non-symlink, and `0700`, forwarding it to the guest. The guest SHALL verify it lies on writable `virtiofs`, admit writable state mounts only inside wrapper/shared subtrees (excluding `shared/acl`, `shared/local` and `shared/.agents`) with `0700`, admit `shared/.agents` strictly read-only under `<P>_AGENTS_DIR=1`, and require native guest storage for guest project cache, trusted mirror cache, and scratch roots.

#### Scenario: Host sandbox root forwarded and verified on virtiofs
- **WHEN** the macOS entry runs `--hull-setup`, `--hull-advanced-setup`, or an ordinary launch
- **THEN** it verifies `~/.config/hull` on the Mac and forwards its absolute path to the guest in the private launch payload
- **AND** the guest launcher verifies the path resides on a writable `virtiofs` share before admitting host-backed wrapper state mounts

#### Scenario: Unsafe host sandbox root permissions refused on macOS
- **WHEN** `~/.config/hull` on the Mac is a symlink, belongs to another user, or grants group/other permissions
- **THEN** the macOS entry stops before contacting the guest with a path-specific error and does not modify existing permissions

#### Scenario: Cross-wrapper or control path overlap under ~/.config/hull refused
- **WHEN** a macOS launch or setup attempts to mount `~/.config/hull`, `~/.config/hull/machine.json`, `shared/mirrors/`, `shared/toolchains/`, `shared/acl/`, `shared/local/`, `shared/.agents`, `preferences.json`, or another wrapper's directory as writable state
- **THEN** the guest launcher refuses the launch before container creation

#### Scenario: Read-only global skills admitted under ~/.config/hull
- **WHEN** `<P>_AGENTS_DIR=1` is forwarded on macOS and `~/.config/hull/shared/.agents` exists and is accessible
- **THEN** the guest launcher mounts `~/.config/hull/shared/.agents` read-only at `/hull-home/.agents`

#### Scenario: Guest cache or scratch redirected onto virtiofs refused
- **WHEN** `XDG_CACHE_HOME` or `XDG_STATE_HOME` inside the guest points `~/.cache/hull/projects`, `~/.cache/hull/mirror`, or `~/.local/state/hull/scratch` onto a `virtiofs` host share
- **THEN** the guest launcher refuses the launch before container creation naming the non-native storage path
