#!/usr/bin/env python3
"""Check and copy the family workspace block across the monorepo and toolchain kits.

Usage:
  python3 -I tools/parity.py [--workspace DIR] check [block]
  python3 -I tools/parity.py [--workspace DIR] sync

The source is the monorepo checkout that holds this tool, whatever its
directory is named: the "Family workspace" block of its AGENTS.md, between
the start and end markers, and its CLAUDE.md, which must hold exactly
@AGENTS.md. The copies are the AGENTS.md of the eleven toolchain kits beside
it (in --workspace when given) and of the workspace root. The tool also checks
the CLAUDE.md of the monorepo, each kit and the workspace root.

check prints one line per differing copy and one line per invalid CLAUDE.md,
then a summary line for block and claude; it exits 0 when aligned and 1 when
anything differs. sync writes the source block into each differing copy in the
working tree only, never writes a CLAUDE.md, never stages or commits, and
exits 0. Both read every required input first: a missing kit checkout or root
AGENTS.md, or an AGENTS.md without exactly one pair of block markers, exits 2
and writes nothing. Only the item `block` is recognized; other item names exit
2 without writing.
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
# The kits named in docs/propagation.md, "Toolchain kits"; tests/test_parity.py keeps the two equal.
KITS = ('go-toolchain', 'node-toolchain', 'python-toolchain', 'rust-toolchain', 'jvm-toolchain',
        'openspec-toolchain', 'powershell-toolchain', 'al2023-systemd-toolchain', 'rocky9-systemd-toolchain',
        'docgen-toolchain', 'bbrelay-toolchain')
ITEMS = ('block',)
START = '<!-- family-workspace:start -->'
END = '<!-- family-workspace:end -->'
AGENTS = 'AGENTS.md'
CLAUDE = 'CLAUDE.md'
CLAUDE_TEXT = '@AGENTS.md\n'


class Refused(Exception):
    """An input the tool cannot parse: nothing is written."""


def read(path, rel):
    try:
        return Path(path).read_bytes().decode('utf-8')
    except FileNotFoundError:
        raise Refused(f'{rel} is missing') from None
    except (OSError, UnicodeDecodeError) as error:
        raise Refused(f'cannot read {rel}: {error}') from None


def block_span(text, rel):
    starts, ends = text.count(START), text.count(END)
    if starts != 1 or ends != 1:
        raise Refused(f'{rel}: expected one {START} and one {END}, found {starts} and {ends}')
    start, end = text.index(START), text.index(END) + len(END)
    if end < start:
        raise Refused(f'{rel}: {END} comes before {START}')
    return start, end


class Family:
    """Read every file the tool covers before anything is compared or written."""

    def __init__(self, workspace):
        self.root = ROOT.resolve()
        self.workspace = Path(workspace).resolve()
        self.source_label = self.root.name
        source_agents = self.root / AGENTS
        self.source_text = read(source_agents, f'{self.root.name}/{AGENTS}')
        self.source_span = block_span(self.source_text, f'{self.root.name}/{AGENTS}')
        self.copies = []
        for kit in KITS:
            checkout = self.workspace / kit
            if not checkout.is_dir():
                raise Refused(f'{kit}: no checkout in {self.workspace}')
            rel = f'{kit}/{AGENTS}'
            self.copies.append((rel, read(checkout / AGENTS, rel)))
        root_rel = AGENTS
        self.copies.append((root_rel, read(self.workspace / AGENTS, root_rel)))
        self.blocks = {rel: block_span(text, rel) for rel, text in self.copies}
        self.claude = {}
        claude_paths = [(f'{self.root.name}/{CLAUDE}', self.root / CLAUDE)]
        claude_paths += [(f'{kit}/{CLAUDE}', self.workspace / kit / CLAUDE) for kit in KITS]
        claude_paths.append((CLAUDE, self.workspace / CLAUDE))
        for rel, path in claude_paths:
            self.claude[rel] = path.read_bytes().decode('utf-8', 'replace') if path.is_file() else None

    def source_block(self):
        start, end = self.source_span
        return self.source_text[start:end]

    def block_differences(self):
        block = self.source_block()
        found = []
        for rel, text in self.copies:
            start, end = self.blocks[rel]
            if text[start:end] != block:
                found.append((rel, (start, end), f'block: {rel} differs from {self.source_label}'))
        return found

    def claude_differences(self):
        found = []
        for rel, text in self.claude.items():
            if text == CLAUDE_TEXT:
                continue
            reason = 'is missing' if text is None else f'does not hold only {CLAUDE_TEXT.strip()}'
            found.append(f'claude: {rel} {reason}')
        return found


def check(family):
    block_diffs = family.block_differences()
    claude_diffs = family.claude_differences()
    for _, _, message in block_diffs:
        print(message)
    for line in claude_diffs:
        print(line)
    copies = len({rel for rel, _, _ in block_diffs})
    print('block: aligned' if not copies else
          f'block: {copies} ' + ('copy differs' if copies == 1 else 'copies differ'))
    print('claude: aligned' if not claude_diffs else
          f'claude: {len(claude_diffs)} ' + ('copy differs' if len(claude_diffs) == 1 else 'copies differ'))
    return 1 if block_diffs or claude_diffs else 0


def sync(family):
    written = []
    for rel, span, _ in family.block_differences():
        text = dict(family.copies)[rel]
        start, end = span
        content = text[:start] + family.source_block() + text[end:]
        (family.workspace / rel).write_bytes(content.encode('utf-8'))
        written.append(rel)
        print(f'wrote {rel} (block)')
    for line in family.claude_differences():
        print(line + ' (not written)')
    if written:
        print(f'wrote {len(written)} file' + ('' if len(written) == 1 else 's'))
    else:
        print('nothing to write')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--workspace', type=Path, default=ROOT.parent,
                        help='directory holding the kits and the workspace root files (default: parent of this checkout)')
    commands = parser.add_subparsers(dest='command', required=True)
    checker = commands.add_parser('check', help='report copies that differ from the source block')
    checker.add_argument('items', nargs='*', metavar='item', help='only block is accepted (default: block)')
    commands.add_parser('sync', help='write the source block into differing copies')
    args = parser.parse_args(argv)
    try:
        if args.command == 'check':
            unknown = [item for item in args.items if item not in ITEMS]
            if unknown:
                print(f'parity: unknown item {unknown[0]!r}; the only item is block', file=sys.stderr)
                return 2
        family = Family(args.workspace)
        if args.command == 'check':
            return check(family)
        return sync(family)
    except Refused as error:
        print(f'parity: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
