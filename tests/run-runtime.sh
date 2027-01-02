#!/usr/bin/env bash
# Run tests without host Python, using disposable native Linux state.
set -Eeuo pipefail
project_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
if [[ ! -f "$project_root/agent/profile.json" ]]; then
    mode='runtime'
    case "${1:-}" in
        --*) mode=${1#--} ;;
    esac
    printf 'run-runtime: %s has no agent/profile.json; run: python3 -I tools/product-tests.py --product hull-core --mode %s\n' \
        "$project_root" "$mode" >&2
    exit 2
fi
profile_values=$(python3 -I - "$project_root/agent/profile.json" <<'PROFILE'
import json, sys
profile = json.load(open(sys.argv[1], encoding='utf-8'))
print(profile['env_prefix'], profile['images']['agent'], profile['images']['toolchain'])
PROFILE
)
read -r env_prefix image_name toolchain_name <<< "$profile_values"
image_var=${env_prefix}_IMAGE
image=${!image_var:-${image_name}:latest}
guard_toolchain_default=${toolchain_name}:development
rootless=$(podman info --format '{{.Host.Security.Rootless}}')
[[ "$rootless" == true ]] || { printf 'A rootless engine is required.\n' >&2; exit 1; }
# Inside a session, CONTAINER_HOST names the session container engine over
# loopback TCP. The engine also serves its API on its user's Unix socket, which
# the test containers bind (launcher/engine/entrypoint.sh).
if [[ "${CONTAINER_HOST:-}" == tcp://127.0.0.1:2375 ]]; then
    socket=/run/user/1000/podman/podman.sock
else
    socket=$(podman info --format '{{.Host.RemoteSocket.Path}}')
    socket=${socket#unix://}
fi
[[ "$socket" == /* ]] || { printf 'Start the rootless Unix Podman service first.\n' >&2; exit 1; }
# The runner needs the engine socket. Containers it starts keep their labels.
selinux=$(podman info --format '{{.Host.Security.SELinuxEnabled}}')
runner_security=()
[[ "$selinux" != true ]] || runner_security+=(--security-opt label=disable)
sample_environment=()
for name in HULL_TEST_ENGINE_SAMPLE HULL_TEST_SYSTEMD_SAMPLE; do
    [[ -z "${!name:-}" ]] || sample_environment+=(--env "$name=${!name}")
done
image_environment=()
engine_var=${env_prefix}_ENGINE_IMAGE
[[ -z "${!engine_var:-}" ]] || image_environment+=(--env "$engine_var=${!engine_var}")
mode=runtime
pattern='test_runtime*.py'
guard_environment=()
if [[ "${1:-}" == --wrapper ]]; then
    # The shared launcher tests and the product's own wrapper tests.
    mode=wrapper
    pattern='test_[lw][ar][au]*.py'
    shift
elif [[ "${1:-}" == --setup ]]; then
    mode=setup
    pattern=test_setup.py
    shift
elif [[ "${1:-}" == --setup-runtime ]]; then
    mode=setup-runtime
    pattern='test_setup_runtime*.py'
    shift
elif [[ "${1:-}" == --qualification ]]; then
    mode=qualification
    pattern=test_qualification.py
    shift
elif [[ "${1:-}" == --network-feasibility ]]; then
    mode=network-feasibility
    pattern=test_network_feasibility.py
    shift
elif [[ "${1:-}" == --network ]]; then
    mode=network
    pattern='test_network_runtime*.py'
    shift
elif [[ "${1:-}" == --network-policy ]]; then
    mode=network-policy
    pattern=test_network_policy.py
    shift
elif [[ "${1:-}" == --mux ]]; then
    mode=mux
    pattern=test_mux.py
    shift
elif [[ "${1:-}" == --guard || "${1:-}" == --guard-idle ]]; then
    mode=${1#--}
    pattern=test_guard.py
    guard_toolchain=$(podman image inspect --format '{{.Id}}' "${HULL_GUARD_TOOLCHAIN:-$guard_toolchain_default}")
    guard_environment=(--env HULL_GUARD_TESTS=1 --env "HULL_GUARD_TOOLCHAIN=$guard_toolchain")
    if [[ "$1" == --guard-idle ]]; then
        guard_environment+=(--env HULL_IDLE_TESTS=1)
        set -- "$1" -k test_guarded_multiplex_idle_resume "${@:2}"
    fi
    shift
fi
case "$mode" in
    runtime|qualification|network)
        image_environment+=(--env "HULL_GUARD_TOOLCHAIN=${HULL_GUARD_TOOLCHAIN:-$guard_toolchain_default}") ;;
esac
# Wrapper fixtures need private, executable temporary storage: the image's
# /tmp is world-writable, and the toolchain library refuses such ancestors.
volume=''
copy_volume=''
cleanup() {
    local status=$? cleanup_failed=0
    trap - EXIT
    [[ -z "$volume" ]] || podman volume rm --force "$volume" >/dev/null || cleanup_failed=1
    [[ -z "$copy_volume" ]] || podman volume rm --force "$copy_volume" >/dev/null || cleanup_failed=1
    if ((status == 0 && cleanup_failed != 0)); then
        status=1
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
# Volume mountpoints are engine paths, which may not exist on this client.
# Reject invalid or reserved destinations before binding them into the runner.
check_native_mountpoint() {
    case "$1" in
        /|/var|/tmp|/tmp/*|/run|/run/*|/var/tmp|/var/tmp/*)
            printf 'run-runtime: engine volume overlaps a reserved guest mount: %s\n' "$1" >&2
            return 1 ;;
        /*) ;;
        *) printf 'run-runtime: invalid engine volume mountpoint: %s\n' "$1" >&2; return 1 ;;
    esac
}
volume=$(podman volume create)
native_state=$(podman volume inspect --format '{{.Mountpoint}}' "$volume")
check_native_mountpoint "$native_state"
# The assembled tree can live under a reserved guest IPC mount, have unsafe
# ancestors, or lack a shared SELinux context. Copy only test-owned files into
# engine-native storage; never relabel the original checkout or socket.
checkout=$project_root
shared_label=''
[[ "$selinux" != true ]] || shared_label=',z'
stage=$(python3 -I - "$project_root" <<'CHECKOUT'
import os, stat, sys
from pathlib import Path
path = Path(sys.argv[1]).resolve(strict=True)
reserved = (Path('/tmp'), Path('/run'), Path('/var/tmp'))
unsafe = any(path == p or p in path.parents or path in p.parents for p in reserved)
for parent in (path, *path.parents):
    info = parent.stat()
    unsafe |= info.st_uid not in (0, os.getuid()) or bool(stat.S_IMODE(info.st_mode) & 0o022)
print('yes' if unsafe else 'no')
CHECKOUT
)
if [[ "$selinux" == true || "$stage" == yes ]]; then
    copy_volume=$(podman volume create)
    checkout=$(podman volume inspect --format '{{.Mountpoint}}' "$copy_volume")
    check_native_mountpoint "$checkout"
    tar -C "$project_root" --exclude=./.test-state -cf - . \
        | podman run --rm --interactive --network=none --userns=keep-id --user "$(id -u):$(id -g)" \
            --volume "$checkout:$checkout:rw$shared_label" \
            --volume "$native_state:$native_state:rw$shared_label" --entrypoint /bin/bash "$image" \
            -e -c 'tar -C "$1" -xf - && chmod 700 "$1" "$2"' bash "$checkout" "$native_state"
fi
podman run --rm --interactive --userns=keep-id --user "$(id -u):$(id -g)" \
    "${runner_security[@]}" \
    --volume "$checkout:$checkout:rw" \
    --volume "$native_state:$native_state:rw$shared_label" \
    --volume "$socket:/run/podman/podman.sock:rw" \
    --mount type=tmpfs,destination=/hull-test-tmp,tmpfs-mode=0700,U=true,tmpfs-size=1g \
    --env HULL_TEST_TMPDIR=/hull-test-tmp \
    --workdir "$checkout" \
    --env CONTAINER_HOST=unix:///run/podman/podman.sock \
    --env HULL_RUNTIME_TESTS=1 \
    --env "${image_var}=$image" \
    --env "HULL_TEST_STATE_ROOT=$native_state" \
    "${guard_environment[@]}" "${sample_environment[@]}" "${image_environment[@]}" \
    --entrypoint python3 "$image" \
    -m unittest discover -s tests -p "$pattern" -v "$@"
