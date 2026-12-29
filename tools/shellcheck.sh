#!/usr/bin/env bash
# Run ShellCheck on every tracked *.sh file of a checkout, at warning level.
#
# Usage: bash tools/shellcheck.sh <checkout>
#
# Reference-only: this tool lives in hull-core and is never copied.
# It checks the reference or any wrapper checkout the same way, with a pinned
# ShellCheck (0.12.0) in a container without network, and exits with
# ShellCheck's status. The checkout is mounted read-only at its own path.
# When the checkout has tools/assemble.py, the generated agent/launcher.sh of
# every product is checked too, from a private temporary assembly directory.
set -Eeuo pipefail
image=docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514
[[ $# -eq 1 ]] || { printf 'usage: bash tools/shellcheck.sh <checkout>\n' >&2; exit 2; }
command -v git >/dev/null || { printf 'git is required\n' >&2; exit 2; }
command -v podman >/dev/null || { printf 'podman is required\n' >&2; exit 2; }
checkout=$(CDPATH='' cd -- "$1" && pwd -P) || { printf 'not a directory: %s\n' "$1" >&2; exit 2; }
files=()
while IFS= read -r -d '' file; do
    files+=("$file")
done < <(git -C "$checkout" ls-files -z -- '*.sh')
((${#files[@]})) || { printf 'no tracked *.sh files in %s\n' "$checkout" >&2; exit 2; }
generated_root=''
cleanup() {
    [[ -z "$generated_root" ]] || rm -rf "$generated_root"
}
trap cleanup EXIT
mounts=(--volume "$checkout:$checkout:ro")
if [[ -f "$checkout/tools/assemble.py" ]]; then
    command -v python3 >/dev/null || { printf 'python3 is required to assemble products for ShellCheck\n' >&2; exit 2; }
    temp_parent=${checkout%/*}
    if [[ -d "$temp_parent/.scratch" && -w "$temp_parent/.scratch" ]]; then
        temp_parent=$temp_parent/.scratch
    fi
    generated_root=$(mktemp -d "$temp_parent/.hull-shellcheck.XXXXXX")
    chmod 700 "$generated_root"
    python3 -I "$checkout/tools/assemble.py" build all --output "$generated_root/products" >/dev/null
    for file in "$generated_root"/products/*/agent/launcher.sh; do
        [[ -f "$file" ]] || continue
        files+=("$file")
    done
    mounts+=(--volume "$generated_root:$generated_root:ro")
fi
podman run --rm --network=none "${mounts[@]}" --workdir "$checkout" \
    "$image" --severity=warning --format=gcc -- "${files[@]}"
