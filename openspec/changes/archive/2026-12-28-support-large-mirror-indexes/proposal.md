# Proposal

## Why

The trusted mirror rejects every rewritten index whose body exceeds
`MAX_INDEX = 4 MiB` with HTTP `502` and `mirror-index-too-large`, and it
requests `Accept-Encoding: identity` only. Many npm packuments are larger. On
2026-12-28 `registry.npmjs.org` returned these sizes, uncompressed:

| Package | Full document | Abbreviated (`application/vnd.npm.install-v1+json`) | Abbreviated, `gzip` |
| --- | --- | --- | --- |
| `npm` | 26,340,237 B | 2,496,538 B | — |
| `next` | 31,768,507 B | 25,873,605 B | 2,061,088 B |
| `vite` | 39,089,973 B | 2,394,605 B | 405,225 B |
| `typescript` | 16,080,931 B | 8,843,886 B | — |
| `@types/node` | 11,240,756 B | 2,345,949 B | — |

So `npm install next` and `npm install typescript` fail through the mirror.
`--hull-mirror verify` fails for an upstream on `registry.npmjs.org` that sets no
`probe_path`, because the default probe reads the full `npm` packument
(`INDEX_PATHS['npm']`). Raising the limit alone is
not enough. `mirror_metadata.npm()` parses the whole document with
`json.loads`, and the measured peak heap of that path is 152 to 204 MiB for
these 25 to 37 MiB documents. That is close to the egress proxy's
`--memory=256m` budget for one request, and up to eight rewrites
(`MAX_CONCURRENT_REWRITES`) can hold their bodies at once. PyPI simple pages
reach 2.3 to 2.9 MiB today (`numpy`, `botocore`), and every measured upstream
offers `gzip`, which the mirror refuses.

## What Changes

- Raise the npm metadata limit to `MAX_INDEX = 64 MiB` for both the decoded body
  and the rewritten result. PyPI and Cargo metadata, and the RPM, Maven and Go
  indexes that `--hull-mirror verify` parses, get an 8 MiB decoded limit
  (`MAX_WHOLE_INDEX`), twice the old one.
- Replace the whole-document npm rewrite with a strict, member-by-member
  rewriter (Python 3.9+ standard library only). Its output is byte-identical
  to today's for every document that today's code accepts and that has no
  duplicate member names. It rejects duplicate names, non-finite numbers,
  invalid UTF-8, a byte order mark, trailing data and any single member over
  4 MiB.
- Stream rewritten npm metadata in two passes over the held body. The first
  pass validates and sizes the result. The second sends it. The mirror never
  holds a second copy of a large document, and the `200` header is sent only
  after the first pass succeeds.
- Bound the memory that indexes take inside the proxy. Each of the eight
  rewrite slots holds at most 4 MiB of index data. One index larger than that
  at a time takes a large-index lock. Slot and lock are kept until the response
  has been sent. A request that cannot get the lock in time fails with
  `mirror-index-busy`.
- Offer `Accept-Encoding: gzip, identity` only when fetching metadata that the
  mirror rewrites (PyPI, npm packuments, Cargo `config.json`, including their
  `verify` probes). Decode `gzip` incrementally inside the limit, reject other
  codings with `unsupported-mirror-index-encoding`, and keep
  `Accept-Encoding: identity` on every other request. Responses to clients
  stay uncompressed.
- Raise `INDEX_TIMEOUT` from 20 s to 60 s, for reading and decoding one index
  body.
- Document the limits in `docs/templates/mirrors.md.tmpl` (rendered into
  `docs/mirrors.md`) and `docs/network-contract.md`, and record the fix in
  `CHANGELOG.md` and `docs/validation.md`.

### Non-goals

- No disk spooling: the proxy root is `--read-only` and `/logs` holds the
  traffic log, not index data. `Client.verify()` on the host has neither
  location.
- No streaming rewrite of PyPI HTML or JSON and no change to its output.
- No change to artifact streaming, the cache, ACL routes, the proxy's
  `--memory=256m`, the mux limits or `MAX_CONCURRENT_REWRITES = 8`.
- No compression of mirror responses to clients, and no `br`, `deflate` or
  `zstd` support.
- No change to the mirror profile schema or to any wrapper. The wrappers take
  the shared files at their next adoption.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `dependency-mirror`: three added requirements. They cover large npm
  metadata inside the proxy's memory budget, strict validation of rewritten npm
  metadata, and compressed metadata from upstreams. The existing requirement
  "Bounded metadata rewrite concurrency and strict route/header parsing" keeps
  its text: the semaphore of eight stays.

## Impact

- **Code.** `network/mirror.py` (limits, `upstream_request`, `index_data`,
  `Client.transfer`, `rewrite_index`) and `network/mirror_metadata.py`
  (`npm`, a new piece generator). Both are shared files that wrappers copy, and
  both are inputs of the egress proxy image and of the qualification identity
  (`SHARED_CODE`). Installations therefore rebuild the proxy image through
  setup and requalify once, as for any shared network change.
- **Tests.** `tests/test_dependency_mirror.py` gains differential, strictness,
  `gzip`, concurrency and memory-bound cases. Existing cases keep their
  expectations: `Accept-Encoding: identity` for RPM and ACL requests, and
  `Client().rewrite_limit._value == MAX_CONCURRENT_REWRITES`.
- **Documentation.** `docs/templates/mirrors.md.tmpl` and the rendered
  `docs/mirrors.md`, `docs/network-contract.md`, `CHANGELOG.md` and
  `docs/validation.md`.
- **Wrappers.** No wrapper change in this change. The six wrappers adopt the
  shared files and the rendered `docs/mirrors.md` with the next reference tag.
