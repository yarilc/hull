#!/usr/bin/env python3
"""Verify published GitHub Releases of Hull products and toolchain kits.

Usage:
  python3 -I tools/verify-published-release.py [--repo OWNER/NAME] [--dest DIR] TAG
  python3 -I tools/verify-published-release.py --kit [--owner OWNER] [--dest DIR] TAG REPO...

Reference-only, for the operator's host after publication (docs/propagation.md).
For each repository it:
- requires exactly <repo>-<tag>.tar.gz, <repo>-<tag>.zip and SHA256SUMS;
- reports the release URL and the commit the tag peels to;
- downloads the assets into a new directory and verifies the checksums;
- verifies each archive's build provenance attestation for the repository's
  .github/workflows/release.yml;
- then, for a product, runs this checkout's extracted-archive self-check
  (package_release.py --verify-archives), which starts the extracted product
  offline. With --kit it compares the two formats and runs nothing.
Nothing from an archive runs before its checksum and attestation pass.

It needs `gh` with network access (and a login for attestations). The owner
defaults to the owner of this checkout's `origin` remote. Downloads stay under
--dest (default: a new release-verify-<tag>-<time> directory) as evidence.
The exit status is zero only when every repository passed.
Standard library only, Python 3.9 or later.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

REFERENCE = Path(__file__).resolve().parents[1]
PACKAGER = REFERENCE / '.github/scripts/package_release.py'
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*')
TAG = re.compile(r'v[0-9]+\.[0-9]+\.[0-9]+(?:[+-][A-Za-z0-9.-]+)?')
GITHUB_REMOTE = re.compile(r'(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+)/[^/]+')
GITHUB_SLUG_REMOTE = re.compile(r'(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*?)(?:\.git)?/?$')
GH_TIMEOUT = 600


class VerifyError(Exception):
    """A check failed; the message names it."""


def load_packager():
    spec = importlib.util.spec_from_file_location('hull_package_release', PACKAGER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def default_owner(checkout):
    """Return the GitHub owner of the checkout's origin remote."""
    result = subprocess.run(['git', 'remote', 'get-url', 'origin'], cwd=checkout, capture_output=True, text=True)
    match = GITHUB_REMOTE.fullmatch(result.stdout.strip()) if result.returncode == 0 else None
    if not match or not NAME.fullmatch(match[1]):
        raise VerifyError(f'cannot read a GitHub owner from the origin remote of {checkout}; use --owner')
    return match[1]


def origin_slug(checkout):
    """Return OWNER/NAME from the checkout's GitHub origin remote."""
    result = subprocess.run(['git', 'remote', 'get-url', 'origin'], cwd=checkout, capture_output=True, text=True)
    match = GITHUB_SLUG_REMOTE.fullmatch(result.stdout.strip()) if result.returncode == 0 else None
    if not match:
        raise VerifyError(f'cannot read a GitHub repository from the origin remote of {checkout}; use --repo')
    return match[1]


def canonical_slug(github, requested):
    full_name = github.run('repository', 'api', f'repos/{requested}', '--jq', '.full_name').strip()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*', full_name):
        raise VerifyError(f'repository: gh returned an invalid full_name {full_name!r}')
    return full_name


class GitHub:
    def __init__(self, program):
        self.program = program

    def run(self, check, *args):
        try:
            result = subprocess.run([self.program, *args], capture_output=True, text=True, timeout=GH_TIMEOUT)
        except subprocess.TimeoutExpired:
            raise VerifyError(f'{check}: gh {args[0]} gave no answer within {GH_TIMEOUT} seconds') from None
        if result.returncode != 0:
            raise VerifyError(f'{check}: gh {" ".join(args[:2])} failed: {(result.stderr or result.stdout).strip()}')
        return result.stdout

    def json(self, check, *args):
        try:
            return json.loads(self.run(check, *args))
        except json.JSONDecodeError as error:
            raise VerifyError(f'{check}: gh returned invalid JSON: {error}') from None

    def tag_commit(self, slug, tag):
        """Follow the tag ref, through annotated tag objects, to its commit."""
        target = self.json('tag', 'api', f'repos/{slug}/git/ref/tags/{tag}').get('object') or {}
        for _ in range(8):
            if target.get('type') != 'tag':
                break
            target = self.json('tag', 'api', f'repos/{slug}/git/tags/{target.get("sha")}').get('object') or {}
        if target.get('type') != 'commit' or not re.fullmatch(r'[0-9a-f]{40}', str(target.get('sha'))):
            raise VerifyError(f'tag: {tag} does not peel to a commit')
        return target['sha']


def verify_repository(github, packager, owner, repo, tag, kit, directory):
    """Verify one published release; return a one-line summary or raise VerifyError."""
    slug = f'{owner}/{repo}'
    expected = {f'{repo}-{tag}.tar.gz', f'{repo}-{tag}.zip', 'SHA256SUMS'}
    release = github.json('release', 'release', 'view', tag, '--repo', slug, '--json', 'url,tagName,assets')
    names = {asset.get('name') for asset in release.get('assets') or []}
    if release.get('tagName') != tag or names != expected:
        missing, extra = sorted(expected - names), sorted(names - expected)
        raise VerifyError(f'assets: missing {", ".join(missing) or "none"}; unexpected {", ".join(extra) or "none"}')
    commit = github.tag_commit(slug, tag)
    directory.mkdir(parents=True)
    github.run('download', 'release', 'download', tag, '--repo', slug, '--dir', str(directory))
    downloaded = {path.name for path in directory.iterdir()}
    if downloaded != expected:
        raise VerifyError(f'download: got {", ".join(sorted(downloaded))}')
    try:
        pairs = packager.read_release_assets(directory)
    except packager.PackagingError as error:
        raise VerifyError(f'checksums: {error}') from None
    if len(pairs) != 1:
        raise VerifyError(f'checksums: SHA256SUMS names {len(pairs)} products, expected one')
    stem, tarball, zipball = pairs[0]
    if stem != f'{repo}-{tag}':
        raise VerifyError(f'checksums: SHA256SUMS names {stem}, expected {repo}-{tag}')
    workflow = f'{slug}/.github/workflows/release.yml'
    for archive in (tarball, zipball):
        github.run(f'attestation of {archive.name}', 'attestation', 'verify', str(archive),
                   '--repo', slug, '--signer-workflow', workflow)
    try:
        results = packager.verify_archives(directory, product=not kit)
    except packager.PackagingError as error:
        raise VerifyError(f'self-check: {error}') from None
    if len(results) != 1:
        raise VerifyError(f'self-check: expected one archive pair, found {len(results)}')
    result = results[0]
    checked = 'formats identical, nothing run' if kit else 'self-check passed'
    return (f'{slug} {tag}: OK ({result["files"]} files, {checked}); tag commit {commit}; '
            f'release {release.get("url")}; assets in {directory}')


def verify_family_release(github, packager, slug, tag, directory):
    """Verify one published family release; return the summary line or raise VerifyError."""
    try:
        assembler = packager.load_assembler(REFERENCE)
        names = assembler.list_products(REFERENCE)
    except (packager.PackagingError, OSError) as error:
        raise VerifyError(f'products: {error}') from None
    if not names:
        raise VerifyError('products: no product definitions found')
    expected = {'SHA256SUMS'}
    for name in names:
        expected.add(f'{name}-{tag}.tar.gz')
        expected.add(f'{name}-{tag}.zip')
    release = github.json('release', 'release', 'view', tag, '--repo', slug, '--json', 'url,tagName,assets')
    actual = {asset.get('name') for asset in release.get('assets') or []}
    if release.get('tagName') != tag or actual != expected:
        missing, extra = sorted(expected - actual), sorted(actual - expected)
        raise VerifyError(f'assets: missing {", ".join(missing) or "none"}; unexpected {", ".join(extra) or "none"}')
    commit = github.tag_commit(slug, tag)
    directory.mkdir(parents=True, exist_ok=True)
    github.run('download', 'release', 'download', tag, '--repo', slug, '--dir', str(directory))
    downloaded = {path.name for path in directory.iterdir()}
    if downloaded != expected:
        raise VerifyError(f'download: got {", ".join(sorted(downloaded))}')
    try:
        pairs = packager.read_release_assets(directory)
    except packager.PackagingError as error:
        raise VerifyError(f'checksums: {error}') from None
    expected_stems = {f'{name}-{tag}' for name in names}
    stems = {pair[0] for pair in pairs}
    if stems != expected_stems or len(pairs) != len(names):
        missing = sorted(expected_stems - stems)
        extra = sorted(stems - expected_stems)
        raise VerifyError(f'checksums: missing {", ".join(missing) or "none"}; '
                          f'unexpected {", ".join(extra) or "none"}')
    workflow = f'{slug}/.github/workflows/release.yml'
    for stem, tarball, zipball in pairs:
        for archive in (tarball, zipball):
            github.run(f'attestation of {archive.name}', 'attestation', 'verify', str(archive),
                       '--repo', slug, '--signer-workflow', workflow)
    try:
        results = packager.verify_archives(directory)
    except packager.PackagingError as error:
        raise VerifyError(f'self-check: {error}') from None
    if len(results) != len(names):
        raise VerifyError(f'self-check: expected {len(names)} archive pairs, found {len(results)}')
    return (f'{slug} {tag}: OK ({len(results)} products, self-check passed); tag commit {commit}; '
            f'release {release.get("url")}; assets in {directory}')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Verify published GitHub Releases of Hull products and kits.')
    parser.add_argument('--repo', help='repository OWNER/NAME for a family release (default: origin)')
    parser.add_argument('--owner', help="GitHub owner for a kit release (default: origin's owner)")
    parser.add_argument('--kit', action='store_true', help='kit release mode: run nothing from the archives')
    parser.add_argument('--dest', help='new directory for the downloads (default: ./release-verify-<tag>-<time>)')
    parser.add_argument('tag', help='release tag, vX.Y.Z')
    parser.add_argument('repos', nargs='*', metavar='REPO', help='kit repository names in --kit mode')
    args = parser.parse_args(argv)
    try:
        if not TAG.fullmatch(args.tag):
            raise VerifyError(f'invalid tag {args.tag!r}; expected vX.Y.Z')
        if args.kit:
            if args.repo:
                raise VerifyError('--repo cannot be combined with --kit')
            if not args.repos:
                raise VerifyError('--kit requires at least one repository name')
        else:
            if args.repos:
                raise VerifyError('family mode takes no repository names; use --kit for individual repositories')
            if args.owner:
                raise VerifyError('--owner is only for --kit; use --repo for a family release')
        for repo in args.repos:
            if not NAME.fullmatch(repo):
                raise VerifyError(f'invalid repository name {repo!r}')
        if args.repo and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*', args.repo):
            raise VerifyError(f'invalid repository {args.repo!r}; expected OWNER/NAME')
        requested = args.repo if not args.kit else None
        if args.kit:
            owner = args.owner or default_owner(REFERENCE)
            if not NAME.fullmatch(owner):
                raise VerifyError(f'invalid owner {owner!r}')
        else:
            requested = requested or origin_slug(REFERENCE)
        program = shutil.which('gh')
        if not program:
            raise VerifyError('gh is required to download releases and verify attestations; install it and log in')
        dest = Path(args.dest or f'release-verify-{args.tag}-{time.strftime("%Y%m%d-%H%M%S")}').resolve()
        dest.mkdir(parents=True, exist_ok=False)
    except (VerifyError, FileExistsError) as error:
        print(f'verify-published-release: {error}', file=sys.stderr)
        return 2
    github = GitHub(program)
    packager = load_packager()
    if not args.kit:
        try:
            slug = canonical_slug(github, requested)
            print(f'Resolved repository: {slug}', flush=True)
            print(verify_family_release(github, packager, slug, args.tag, dest), flush=True)
            return 0
        except VerifyError as error:
            print(f'{requested} {args.tag}: FAILED {error}', flush=True)
            print(f'FAILED: {requested}', file=sys.stderr)
            return 1
    failed = []
    for repo in args.repos:
        try:
            print(verify_repository(github, packager, owner, repo, args.tag, True, dest / repo), flush=True)
        except VerifyError as error:
            failed.append(repo)
            print(f'{owner}/{repo} {args.tag}: FAILED {error}', flush=True)
    if failed:
        print(f'FAILED: {", ".join(failed)}', file=sys.stderr)
        return 1
    print(f'All {len(args.repos)} releases verified; downloads in {dest}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
