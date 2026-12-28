## ADDED Requirements

### Requirement: Large npm metadata within the proxy memory budget
The mirror SHALL rewrite npm package metadata up to 64 MiB after decoding, and other rewritten or verified indexes up to 8 MiB. It SHALL reject a larger body, a rewritten result over 64 MiB, or an npm member over 4 MiB with HTTP 502 and `mirror-index-too-large`. Each of its eight rewrite slots SHALL hold at most 4 MiB of index data, except one slot at a time that holds one larger index, so that concurrent rewrites stay inside the egress proxy's 256 MiB memory budget.

#### Scenario: Large abbreviated packument
- **WHEN** npm requests metadata whose decoded body is 25 MiB, such as the abbreviated `next` packument
- **THEN** the client receives HTTP 200 with every approved tarball rewritten to a local route and every integrity value unchanged

#### Scenario: Oversized metadata
- **WHEN** an upstream returns npm metadata over 64 MiB after decoding, or PyPI metadata over 8 MiB
- **THEN** the client receives HTTP 502, the traffic log records `mirror-index-too-large`, and no part of a 200 response was sent

#### Scenario: Concurrent large indexes
- **WHEN** several sessions request metadata over 4 MiB at the same time
- **THEN** the mirror holds one of them at a time, keeps it until its response has been sent, and the others wait for it

#### Scenario: Large index wait expires
- **WHEN** a request for an index over 4 MiB cannot start within the index timeout because another large index is held
- **THEN** the client receives HTTP 502 and the traffic log records `mirror-index-busy`

### Requirement: Strict validation of rewritten npm metadata
The mirror SHALL accept npm metadata only as one strict JSON object in UTF-8 with an object `versions`. It SHALL reject a byte order mark, invalid UTF-8, trailing data, non-finite numbers, duplicate member names at the top level or in `versions`, and more than 100,000 members in either, with `invalid-mirror-index` or `mirror-index-too-large`. It SHALL keep every other field, drop versions without an approved tarball, and send the response header only after validation and sizing.

#### Scenario: Rewrite keeps the document
- **WHEN** valid npm metadata with approved and unapproved tarballs passes through the mirror
- **THEN** the client receives the same members in the same order, the approved versions with local tarball URLs and unchanged integrity values, and no unapproved version

#### Scenario: Malformed metadata
- **WHEN** npm metadata has trailing data, `NaN` or `Infinity`, an invalid escape or UTF-8 sequence, an unclosed object, a duplicate version or top-level name, a non-object root or a missing or non-object `versions`
- **THEN** the client receives HTTP 502, the traffic log records `invalid-mirror-index`, and no part of a 200 response was sent

### Requirement: Compressed metadata from upstreams
For the PyPI, npm and Cargo metadata that it rewrites, and for their verification probes, the mirror SHALL send `Accept-Encoding: gzip, identity`, SHALL decode a `gzip` or `identity` body incrementally within the index limit, and SHALL reject any other content coding with `unsupported-mirror-index-encoding`. It SHALL send `Accept-Encoding: identity` on every other request, and SHALL send rewritten metadata to the client without a content coding.

#### Scenario: Compressed packument
- **WHEN** an npm upstream answers a packument request with `Content-Encoding: gzip`
- **THEN** the mirror decodes, validates and rewrites it, and the client receives it without `Content-Encoding`

#### Scenario: Decompression bomb
- **WHEN** a small `gzip` body would expand beyond the index limit
- **THEN** the mirror stops decoding at the limit, and the client receives HTTP 502 with `mirror-index-too-large` recorded

#### Scenario: Corrupt or unsupported coding
- **WHEN** a metadata body is truncated or corrupt `gzip`, or uses `br`, `deflate`, `zstd` or a list of codings
- **THEN** the client receives HTTP 502 with `invalid-mirror-index` or `unsupported-mirror-index-encoding` recorded

#### Scenario: Other requests stay uncompressed
- **WHEN** the mirror fetches an artifact, an RPM, Maven or Go route, or an ACL route
- **THEN** the upstream request carries `Accept-Encoding: identity`
