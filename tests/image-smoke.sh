#!/usr/bin/env bash
# Generic image smoke checks, run through wrapper shell mode with synthetic state.
# Product-specific checks are sourced from an optional image-smoke-agent.sh.
set -Eeuo pipefail
[[ $(id -u) != 0 ]]
for tool in bash git python3 bwrap podman rg nano curl jq \
    tar bzip2 zip unzip file ps find patch diff awk xz sed grep less; do
    command -v "$tool" >/dev/null
done
# OpenSpec comes from the operator toolchain library, never from the image.
if command -v openspec >/dev/null; then
    printf 'Unexpected tool in the image: openspec\n' >&2
    exit 1
fi
python3 --version
bwrap --version
nano --version >/dev/null
[[ "$EDITOR" == nano && "$VISUAL" == nano ]]
# The profile supplies the application's configuration directory environment.
# Accept the writable configuration directory the launcher exports under HOME.
config_dir=''
while IFS= read -r variable; do
    value=${!variable:-}
    if [[ -n "$value" && "$value" == "$HOME/"* && -d "$value" && -w "$value" ]]; then
        config_dir=$value
        break
    fi
done < <(compgen -e)
[[ -n "$config_dir" ]] || {
    printf 'No writable configuration directory environment under HOME.\n' >&2
    exit 1
}
if [[ -n "${HISTFILE:-}" ]]; then
    [[ "$HISTFILE" == "$HOME/"* && -w "$(dirname -- "$HISTFILE")" ]]
fi
[[ -w "$HOME" && -w /tmp && ! -w /usr ]]
root_options=$(findmnt --noheadings --output OPTIONS --target /)
grep -Eq '(^|,)ro(,|$)' <<< "$root_options"
for path in /tmp /run /var/tmp; do
    options=$(findmnt --noheadings --output OPTIONS --target "$path")
    for flag in nosuid nodev; do
        [[ ",$options," == *",$flag,"* ]]
    done
done
for path in /run /var/tmp; do
    options=$(findmnt --noheadings --output OPTIONS --target "$path")
    [[ ",$options," == *",noexec,"* ]]
done
# Debian package sources stay on verified HTTPS; the build-time trust bootstrap is gone.
sources=/etc/apt/sources.list.d/debian.sources
uris=$(grep -E '^URIs:' "$sources")
[[ -n "$uris" ]]
if grep -Ev '^URIs:([[:space:]]+https://[^[:space:]]+)+[[:space:]]*$' <<< "$uris"; then
    printf 'Debian package source is not HTTPS.\n' >&2
    exit 1
fi
[[ ! -e /tmp/apt-bootstrap-ca.pem ]]
[[ -s /etc/ssl/certs/ca-certificates.crt ]]

# Product-specific checks, when the product test tree supplies them.
smoke_agent=${HULL_IMAGE_SMOKE_AGENT:-}
if [[ -z "$smoke_agent" ]]; then
    script_dir=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd -P || true)
    for candidate in \
        "${script_dir:-}/image-smoke-agent.sh" \
        "$PWD/image-smoke-agent.sh" \
        "$PWD/tests/image-smoke-agent.sh" \
        "$PWD/tests/products/"*"/image-smoke-agent.sh"; do
        if [[ -f "$candidate" ]]; then
            smoke_agent=$candidate
            break
        fi
    done
fi
if [[ -n "$smoke_agent" && -f "$smoke_agent" ]]; then
    # shellcheck source=/dev/null
    source "$smoke_agent"
fi
touch /tmp/hull-image-smoke
printf 'Image smoke checks passed.\n'
