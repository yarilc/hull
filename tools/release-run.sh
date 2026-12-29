#!/usr/bin/env bash
# Run a family release's host verification on one host (docs/validation/README.md).
#
# Usage: bash tools/release-run.sh [--only <name>[,<name>...]] <tag>
#
# Reference-only: run it on WSL or on the macOS Podman Machine, from a clean
# monorepo checkout whose HEAD is the commit of the annotated release tag
# vX.Y.Z (git switch --detach vX.Y.Z when main is ahead). It refuses, with exit
# status 2 and before anything is written, a tag name that is not vX.Y.Z, a tag
# that is not annotated, a tag that does not match VERSION, a HEAD that is not
# the tag's commit, and any modified or untracked file. It then runs the
# entries that `python3 -I tools/select-tests.py --full --checklist` prints, in
# order:
# - preflight: the commit and tag, versions, cgroups, OCI runtime and free
#   space; less than 1 GiB free in the home or temporary directory builds and
#   runs nothing;
# - trees: each product's assembled test tree with product-tests.py --prepare
#   under a private temporary directory;
# - builds: every product's runtime image from its assembled tree with
#   --hull-build under maintenance, the guard toolchain image from
#   network/guard-build.Containerfile and the engine image from the checklist's
#   preparation command, without pulling base images, each with its log and
#   image ID; a failed product build skips only that product's modes, while a
#   failed guard or engine build runs no entry;
# - entries: the unit tests (on the host's Python 3.11 or later, else in the
#   runtime image just built), lint, checks and runner modes, each with its
#   full log, even after an earlier failure; manual steps and workspace checks
#   (which need every sibling checkout) are listed as not run.
# The logs, the checklist, the image lists and a summary go to a new directory
# ~/hull-<tag>-<host>-<time>, packed into <directory>.tar.gz.
# --only runs the preflight, the builds and only the named entries.
# The exit status is zero only when every build and entry passed and no test
# skipped because an image was not prepared; it is 2 for a refused tag or
# argument, and 1 otherwise.
#
# It never commits, switches branches, fetches, pushes, removes images or
# containers, or changes the checkout; besides its logs, archive and private
# temporary directory it only changes the tags of the images it builds.
# The common runner code is in tools/run-common.sh.
#
# Test-only variables: HULL_RELEASE_CHECKOUT (the checkout, instead of this
# file's), HULL_RELEASE_HOST_PYTHON (the Python of the host unit tests) and
# HULL_RELEASE_MIN_FREE_KIB (the free space floor).
set -Euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
# shellcheck source=tools/run-common.sh
source "$here/run-common.sh"
checkout=${HULL_RELEASE_CHECKOUT:-$(cd -- "$here/.." && pwd -P)}
run_min_free_kib=${HULL_RELEASE_MIN_FREE_KIB:-1048576}
run_host_python=${HULL_RELEASE_HOST_PYTHON:-python3}
run_manual_suffix=' (not run)'

usage() {
    printf 'Usage: bash tools/release-run.sh [--only <name>[,<name>...]] <tag>\n' >&2
    printf 'Run it from a clean checkout at the annotated tag vX.Y.Z: git switch --detach <tag>\n' >&2
    exit 2
}

refuse() {
    printf 'release-run: %s\n' "$*" >&2
    exit 2
}

only=''
case "${1:-}" in
    --only) (( $# >= 2 )) || usage; only=$2; shift 2 ;;
    --only=*) only=${1#--only=}; shift ;;
    -h|--help) usage ;;
esac
(( $# == 1 )) || usage
tag=$1

# Tag gate: nothing is written before it passes.
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || refuse "$tag is not a release tag name (vX.Y.Z)"
[[ "$(git -C "$checkout" cat-file -t "refs/tags/$tag" 2>/dev/null)" == tag ]] \
    || refuse "$tag is not an annotated tag of $checkout"
version=$(tr -d '\r\n' < "$checkout/VERSION" 2>/dev/null) || refuse "cannot read VERSION in $checkout"
[[ "$tag" == "v$version" ]] || refuse "$tag does not match VERSION ($version)"
head=$(git -C "$checkout" rev-parse HEAD) || refuse "cannot read HEAD in $checkout"
commit=$(git -C "$checkout" rev-parse "$tag^{commit}") || refuse "cannot read the commit of $tag"
[[ "$head" == "$commit" ]] \
    || refuse "HEAD is $head, not $commit of $tag; run git switch --detach $tag first"
changes=$(git -C "$checkout" status --porcelain) || refuse "cannot read the status of $checkout"
[[ -z "$changes" ]] || refuse "the checkout has modified or untracked files:"$'\n'"$changes"

checklist=$(cd -- "$checkout" && python3 -I -B tools/select-tests.py --full --checklist) || exit 1
run_read_checklist "$checklist"
run_select_only release-run "$only"
runtime=$(image_of runtime)
toolchain=$(image_of toolchain)
if [[ -z "$runtime" || -z "$toolchain" ]]; then
    printf 'release-run: the full checklist names no runtime or toolchain image\n' >&2
    exit 1
fi
run_open_logs "hull-$tag" "$checklist"

run_tmp=''
cleanup_tmp() {
    [[ -z "$run_tmp" ]] || rm -rf -- "$run_tmp"
}
trap cleanup_tmp EXIT

# run_command <kind> <command> <log>, called by run_entries: the checkout's own
# command, through Bash because a command may quote $PWD.
run_command() {
    (cd -- "$checkout" && bash -c "$2") > "$3" 2>&1
}

# build <directory> <name> <image> <command...>: one build with its log and
# image ID; returns the build status.
build() {
    local directory=$1 name=$2 image=$3 status
    shift 3
    (cd -- "$directory" && "$@") > "$logs/build-$name.log" 2>&1
    status=$?
    if (( status == 0 )); then
        note "build $name exit=0"
        note "image $name: $(podman image inspect --format '{{.Id}}' "$image" 2>&1)"
    else
        note "build $name exit=$status, see build-$name.log"
    fi
    return "$status"
}

# Preflight.
if ! run_preflight "$checkout" "tag: $tag; only: ${only:-all}"; then
    note 'preflight failed: nothing built or run'
    finish failed
fi

# Private temporary directory with each product's prepared test tree.
run_tmp=$(mktemp -d "$HOME/.hull-release-XXXXXX") || { note 'cannot create private temporary directory'; finish failed; }
mkdir -p -- "$run_tmp/product-tests"
trees="$run_tmp/trees"
if ! (cd -- "$checkout" && python3 -I -B tools/product-tests.py --product all --prepare "$trees") \
        > "$logs/prepare.log" 2>&1; then
    note 'prepare failed, see prepare.log'
    finish failed
fi

product_table=$(cd -- "$checkout" && python3 -I -B - <<'PY'
import importlib.util
import json
import pathlib

root = pathlib.Path.cwd()
spec = importlib.util.spec_from_file_location('release_assemble', root / 'tools/assemble.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
reference = module.REFERENCE_PRODUCT
for name in module.list_products(root):
    profile = json.loads((root / 'products' / name / 'agent/profile.json').read_text(encoding='utf-8'))
    image_name = 'runtime' if name == reference else name
    print('\t'.join((name, profile['env_prefix'], image_name)))
PY
) || { note 'cannot read product definitions'; finish failed; }

# Builds, in checklist order: the images then the preparation entries.
core_builds=passed
failed_products=()
for i in "${!kinds[@]}"; do
    [[ "${kinds[$i]}" == image ]] || continue
    build_name=${names[$i]}
    image=${commands[$i]}
    if [[ "$build_name" == toolchain ]]; then
        if ! build "$checkout" toolchain "$image" podman build --pull=never --tag "$image" \
                --file network/guard-build.Containerfile network; then
            core_builds=failed
        fi
        continue
    fi
    matched=0
    while IFS=$'\t' read -r pname pprefix pimage; do
        [[ -n "$pname" && "$pimage" == "$build_name" ]] || continue
        matched=1
        if [[ ! -d "$trees/$pname" ]]; then
            note "build $build_name exit=1, see build-$build_name.log"
            failed_products+=("$pname")
            continue
        fi
        if ! build "$trees/$pname" "$build_name" "$image" \
                env "${pprefix}_NETWORK=unrestricted" "${pprefix}_MAINTENANCE=1" "./$pname.sh" --hull-build; then
            failed_products+=("$pname")
        fi
    done <<< "$product_table"
    if [[ "$matched" == 0 ]]; then
        note "build $build_name exit=1, no product definition matches it"
        core_builds=failed
    fi
done
for i in "${!kinds[@]}"; do
    [[ "${kinds[$i]}" == prepare ]] || continue
    prepare_name=${names[$i]}
    image=''
    [[ ! "${commands[$i]}" =~ --tag\ ([^ ]+) ]] || image=${BASH_REMATCH[1]}
    if [[ -z "$image" ]]; then
        note "build $prepare_name exit=1, no image tag in preparation command"
        core_builds=failed
        continue
    fi
    if ! build "$checkout" "$prepare_name" "$image" bash -c "${commands[$i]}"; then
        core_builds=failed
    fi
done
if [[ "$core_builds" != passed ]]; then
    note 'builds failed: no entry run'
    finish failed
fi

# A failed product build skips only that product's modes.
run_skip_entries=()
if (( ${#failed_products[@]} > 0 )); then
    run_skip_reason='product image build failed'
    for i in "${!kinds[@]}"; do
        [[ "${kinds[$i]}" == mode ]] || continue
        for pname in "${failed_products[@]}"; do
            if [[ " ${commands[$i]} " == *" --product $pname "* ]]; then
                run_skip_entries+=("${names[$i]}")
            fi
        done
    done
fi

# Entries.
export HULL_TEST_TMPDIR="$run_tmp/product-tests"
result=passed
run_entries "$checkout" || result=failed
if (( ${#failed_products[@]} > 0 )); then
    result=failed
fi
finish "$result"
