#!/usr/bin/env bash
# Smoke-test Hull release candidates on Linux and macOS hosts.
#
# Usage:
#   bash tools/smoke-candidate.sh --operator HANDLE --host TEXT \
#       [--product NAME|all|stale] [--archives DIR] [--keep]
#   bash tools/smoke-candidate.sh --package-only --output DIR
set -Eeuo pipefail

root=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
package_release="$root/.github/scripts/package_release.py"
smoke_record="$root/release-smoke.json"

usage() {
    cat <<'EOF'
Usage:
  bash tools/smoke-candidate.sh --operator HANDLE --host TEXT \
      [--product NAME|all|stale] [--archives DIR] [--keep]
  bash tools/smoke-candidate.sh --package-only --output DIR
EOF
}

die() {
    printf 'smoke-candidate: %s\n' "$*" >&2
    exit 1
}

operator=''
host=''
product='stale'
product_set=0
archives=''
keep=0
package_only=0
output=''

while (($#)); do
    case "$1" in
        --operator)
            (($# >= 2)) || die '--operator requires a value'
            operator=$2
            shift 2
            ;;
        --host)
            (($# >= 2)) || die '--host requires a value'
            host=$2
            shift 2
            ;;
        --product)
            (($# >= 2)) || die '--product requires a value'
            product=$2
            product_set=1
            shift 2
            ;;
        --archives)
            (($# >= 2)) || die '--archives requires a directory'
            archives=$2
            shift 2
            ;;
        --keep)
            keep=1
            shift
            ;;
        --package-only)
            package_only=1
            shift
            ;;
        --output)
            (($# >= 2)) || die '--output requires a directory'
            output=$2
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            die "unknown argument: $1"
            ;;
    esac
done

if ((package_only)); then
    [[ -n "$output" ]] || die '--package-only requires --output DIR'
    [[ -z "$operator" && -z "$host" && -z "$archives" ]] \
        || die '--package-only cannot be combined with --operator, --host or --archives'
    ((product_set == 0)) || die '--package-only cannot be combined with --product'
else
    [[ -n "$operator" ]] || die '--operator is required'
    [[ -n "$host" ]] || die '--host is required'
    [[ -t 0 ]] || die 'standard input must be a terminal for the operator smoke checks'
    [[ "$product" == 'stale' || "$product" == 'all' ]] || [[ -n "$product" ]] \
        || die '--product requires a name, all or stale'
fi

tmp_parent=${TMPDIR:-/tmp}
if [[ "$(uname -s)" == Darwin ]]; then
    case "${TMPDIR:-}" in
        "$HOME"/*|/Volumes/*) tmp_parent=${TMPDIR%/} ;;
        *)
            tmp_parent=$HOME/.cache
            if [[ ! -d "$tmp_parent" ]]; then
                mkdir -p -- "$tmp_parent"
                chmod 700 "$tmp_parent"
            fi
            ;;
    esac
fi
work=$(mktemp -d "$tmp_parent/hull-smoke-candidate.XXXXXX")
chmod 700 "$work"
cleanup() {
    if ((keep == 0)); then
        rm -rf -- "$work"
    else
        printf 'smoke-candidate: kept work directory %s\n' "$work"
    fi
}
trap cleanup EXIT

dirty_checkout() {
    local line path
    local -a dirty=()
    while IFS= read -r line; do
        [[ -n "$line" ]] || continue
        path=${line:3}
        if [[ "$path" == *' -> '* ]]; then
            path=${path##* -> }
        fi
        [[ "$path" == 'release-smoke.json' ]] && continue
        dirty+=("$path")
    done < <(git -C "$root" status --porcelain --untracked-files=all)
    if ((${#dirty[@]})); then
        printf 'smoke-candidate: dirty checkout: %s\n' "${dirty[*]}" >&2
        return 1
    fi
}

verify_archives() {
    local directory=$1
    local log=$work/verify.log
    [[ -f "$directory/SHA256SUMS" ]] || die "missing SHA256SUMS in $directory"
    if ! (cd "$directory" && sha256sum -c SHA256SUMS) > "$work/sha256.log" 2>&1; then
        cat "$work/sha256.log" >&2
        die "archive checksum verification failed in $directory"
    fi
    cat "$work/sha256.log"
    if ! python3 -I -B "$package_release" --root "$root" --verify-archives "$directory" > "$log" 2>&1; then
        cat "$log" >&2
        die "archive self-check failed in $directory"
    fi
    cat "$log"
}

write_candidates() {
    local directory=$1
    local commit=$2
    local version=$3
    local verify_log=$4
    local existing=$directory/candidates.json
    python3 -I - "$existing" "$commit" "$version" "$verify_log" <<'PY'
import json
from pathlib import Path
import sys

existing_path = Path(sys.argv[1])
commit, version, log_path = sys.argv[2], sys.argv[3], Path(sys.argv[4])
products = {}
for line in log_path.read_text(encoding='utf-8').splitlines():
    if not line.startswith('Functional digest: '):
        continue
    name, digest = line[len('Functional digest: '):].split(' ', 1)
    products[name.strip()] = digest.strip()
if not products:
    raise SystemExit('smoke-candidate: no functional digests found in archive verification output')
if existing_path.is_file():
    try:
        existing = json.loads(existing_path.read_text(encoding='utf-8'))
    except ValueError:
        existing = {}
    if isinstance(existing, dict):
        if isinstance(existing.get('commit'), str) and existing['commit']:
            commit = existing['commit']
        if isinstance(existing.get('version'), str) and existing['version']:
            version = existing['version']
data = {'commit': commit, 'products': products, 'version': version}
existing_path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
                         encoding='utf-8')
PY
}

package_all() {
    local destination=$1
    local epoch
    mkdir -p -- "$destination"
    epoch=$(git -C "$root" log -1 --format=%ct)
    SOURCE_DATE_EPOCH=$epoch python3 -I -B "$package_release" --root "$root" \
        --product all --output-dir "$destination"
}

if ((package_only)); then
    dirty_checkout || exit 1
    if [[ -e "$output" ]]; then
        [[ -d "$output" ]] || die "--output is not a directory: $output"
        if [[ -n "$(ls -A -- "$output")" ]]; then
            die "--output directory is not empty: $output"
        fi
    fi
    package_all "$output"
    verify_archives "$output"
    commit=$(git -C "$root" rev-parse HEAD)
    version=$(tr -d '\r\n' < "$root/VERSION")
    write_candidates "$output" "$commit" "$version" "$work/verify.log"
    printf 'smoke-candidate: wrote %s\n' "$output/candidates.json"
    exit 0
fi

if [[ -z "$archives" ]]; then
    dirty_checkout || exit 1
    archives="$work/dist"
    package_all "$archives"
else
    [[ -d "$archives" ]] || die "archives directory not found: $archives"
    archives=$(CDPATH='' cd -- "$archives" && pwd -P)
fi
verify_archives "$archives"
commit=$(git -C "$root" rev-parse HEAD 2>/dev/null || true)
version=''
if [[ -f "$root/VERSION" ]]; then
    version=$(tr -d '\r\n' < "$root/VERSION")
fi
write_candidates "$archives" "${commit:-0000000000000000000000000000000000000000}" "$version" "$work/verify.log"
commit=$(python3 -I - "$archives/candidates.json" <<'PYEOF'
import json, sys
print(json.load(open(sys.argv[1], encoding='utf-8'))['commit'])
PYEOF
)

arch=$(uname -m)
case "$arch" in
    x86_64|amd64) arch=x86_64 ;;
    aarch64|arm64) arch=aarch64 ;;
    *) die "unsupported architecture: $arch" ;;
esac

selected=$(python3 -I - "$archives/candidates.json" "$smoke_record" "$product" "$arch" <<'PY'
import json
from pathlib import Path
import sys

candidates = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
record_path = Path(sys.argv[2])
requested, arch = sys.argv[3], sys.argv[4]
products = candidates.get('products', {})
if requested == 'all':
    selected = sorted(products)
elif requested == 'stale':
    try:
        record = json.loads(record_path.read_text(encoding='utf-8')) if record_path.is_file() else {}
    except ValueError:
        record = {}
    if not isinstance(record, dict) or record.get('schema') != 2:
        record = {}
    entries = record.get('products') if isinstance(record.get('products'), dict) else {}
    selected = []
    for name in sorted(products):
        run = entries.get(name, {}).get(arch) if isinstance(entries.get(name), dict) else None
        tests = run.get('tests') if isinstance(run, dict) else None
        passing = (isinstance(run, dict)
                   and run.get('functional_sha256') == products[name]
                   and isinstance(tests, dict)
                   and all(tests.get(check) == 'pass' for check in ('setup', 'version', 'session')))
        if not passing:
            selected.append(name)
else:
    if requested not in products:
        raise SystemExit(f'smoke-candidate: unknown product: {requested}')
    selected = [requested]
print('\n'.join(selected))
PY
) || exit 1

selected_names=()
while IFS= read -r name; do
    [[ -n "$name" ]] && selected_names+=("$name")
done <<< "$selected"

if ((${#selected_names[@]} == 0)); then
    printf 'smoke-candidate: all products already have passing runs for this %s digest\n' "$arch"
    exit 0
fi

failures=0
for name in "${selected_names[@]}"; do
    digest=$(python3 -I - "$archives/candidates.json" "$name" <<'PY'
import json, sys
print(json.load(open(sys.argv[1], encoding='utf-8'))['products'][sys.argv[2]])
PY
)
    if ! run_version=$(python3 -I - "$archives/candidates.json" <<'PY'
import json, sys
print(json.load(open(sys.argv[1], encoding='utf-8'))['version'])
PY
); then
        die 'cannot read candidates version'
    fi
    stem="$name-v$run_version"
    tarball="$archives/$stem.tar.gz"
    [[ -f "$tarball" ]] || die "missing archive: $tarball"
    check_dir="$work/check-$name"
    mkdir -p "$check_dir"
    tar -xzf "$tarball" -C "$check_dir"
    tree="$check_dir/$stem"
    [[ -d "$tree" ]] || die "archive did not contain $stem"

    setup_status='not-run'
    version_status='not-run'
    session_status='not-run'
    if (cd "$tree" && bash "./$name.sh" --hull-setup); then
        setup_status='pass'
    else
        setup_status='fail'
        failures=$((failures + 1))
    fi
    if [[ "$setup_status" == 'pass' ]]; then
        managed="$HOME/.local/bin/$name"
        version_output=''
        if [[ -x "$managed" ]] && version_output=$("$managed" --hull-version 2>/dev/null) \
            && [[ "$version_output" == "$name $run_version" ]]; then
            version_status='pass'
        else
            version_status='fail'
            failures=$((failures + 1))
        fi
        workspace="$work/workspace-$name"
        mkdir -p "$workspace"
        if [[ -x "$managed" ]] && (cd "$workspace" && "$managed" --hull-shell -c true); then
            session_status='pass'
        else
            session_status='fail'
            failures=$((failures + 1))
        fi
    fi

    current_date="${HULL_SMOKE_DATE:-}"
    if [[ -z "$current_date" ]]; then
        current_date=$(date -u +%F)
    fi
    run_file="$work/run-$name.json"
    python3 -I - "$run_file" "$commit" "$current_date" "$digest" "$host" "$operator" \
        "$name" "$run_version" "$setup_status" "$version_status" "$session_status" <<'PY'
import json
from pathlib import Path
import sys

path, commit, date, digest, host, operator, name, version, setup, version_check, session = sys.argv[1:]
data = {
    'commit': commit,
    'date': date,
    'functional_sha256': digest,
    'host': host,
    'operator': operator,
    'tests': {'session': session, 'setup': setup, 'version': version_check},
    'version': version,
}
Path(path).write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
                      encoding='utf-8')
PY
    python3 -I -B "$package_release" --root "$root" --record-smoke "$name" "$arch" "$run_file"
    printf 'smoke-candidate: %s %s: setup=%s version=%s session=%s\n' \
        "$name" "$arch" "$setup_status" "$version_status" "$session_status"
done

if ((failures > 0)); then
    exit 1
fi
exit 0
