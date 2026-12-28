# Design

## Context

See `proposal.md` for the motivation.

- **Limits today.** `network/mirror.py` has `MAX_INDEX = 4 << 20`,
  `CHUNK = 16 KiB`, `INDEX_TIMEOUT = 20` and `MAX_CONCURRENT_REWRITES = 8`
  (an `asyncio.Semaphore` per `Client`). `index_data()` collects the body in one
  `bytearray` and stops at `MAX_INDEX`. `Client.transfer()` classifies a
  rewritten response (`metadata`: PyPI, npm non-tarball, Cargo `config.json`)
  and rejects `Range` on it. It answers `HEAD` without a body. For `GET` it
  holds a slot only while reading and rewriting: the slot is released before
  `sink()` sends the result, so the results being sent are not bounded at all.
  It then checks `len(data) > MAX_INDEX` and sends one `200` with
  `Content-Length`.
- **Encoding.** `upstream_request()` always sends `Accept-Encoding: identity`,
  and `rewrite_index()` rejects any other `Content-Encoding` with
  `unsupported-mirror-index-encoding`. The rewritten `200` copies only
  `content-type`, `cache-control` and `last-modified`, so it never carries an
  upstream `Content-Encoding`. `READ_HEADERS` does not forward a client
  `Accept-Encoding`.
- **Rewriters.** `mirror_metadata.npm()` and the PyPI JSON path use `json.loads`
  on the whole body. They return `json.dumps(..., separators=(',', ':'),
  allow_nan=False)` with the default `ensure_ascii=True`. The PyPI HTML path
  uses `HTMLParser`. `json.loads` accepts `NaN` and `Infinity`, which the
  `allow_nan=False` dump then rejects as `invalid-mirror-index`. It keeps the
  last duplicate member at the first one's position, and it auto-detects UTF-8
  with a byte order mark, UTF-16 and UTF-32.
- **Proxy.** `network/session.py` starts the proxy with `--memory=256m` when
  the memory controller is delegated, `--read-only`,
  `--read-only-tmpfs=false` and `/logs` as its only writable mount, which holds
  the traffic log. Its image (`network/Containerfile`) has the standard library
  only. `proxy.py` `dependency()` maps a `Rejected` raised before the first
  `sink()` call to `502` with the reason in the traffic log. A failure after
  the first call closes the stream. Mux streams are credit-bounded
  (`WINDOW = 256 KiB`, `MAX_SESSION = 16 MiB` queued). `mux.py` uses
  `asyncio.timeout`, so the proxy runs Python 3.11 or later. `Client.verify()`
  runs on the host under Python 3.9 or later (`setup/mirrors.py`).
- **Python 3.9.** `mirror.py` and `mirror_metadata.py` are imported on the host
  and tested under Python 3.9 (Rocky Linux 9 image `459155a169a0` and
  `localhost/al2023-systemd:1.1.0`, both 3.9.25). `dict | dict`,
  `str.removeprefix`, `zlib.decompressobj().decompress(data, max_length)`,
  `hashlib.blake2b` and `json.JSONDecoder.raw_decode` are all available there.

## Spike (before the change)

- **Question.** How large are real indexes, and what peak heap and time does a
  member-by-member npm rewrite need compared with today's whole-document one?
- **Environment.** The planning session's Linux `aarch64` host with Python
  3.11.2, and the Rocky Linux 9 image `459155a169a0` (Python 3.9.25,
  `--network=none`, scratch mounted read-only). Documents were fetched from
  `registry.npmjs.org` and `pypi.org` on 2026-12-28.
- **Commands.** `curl -s -o /dev/null -w '%{size_download}'` with
  `Accept-Encoding: identity` or `gzip`, and with or without
  `Accept: application/vnd.npm.install-v1+json; q=1.0, application/json; q=0.8, */*`.
  Then a scratch prototype of D3, timed with `time.perf_counter` and measured
  with `tracemalloc` peaks. The input was loaded before tracing. It was
  compared with today's `npm()` and checked for equal parsed and equal byte
  output. Synthetic documents: 36,000 ASCII versions (58.6 MiB), and 19.8 MiB of
  emoji, accented and CJK text, which expands to 47.8 MiB under
  `ensure_ascii`.
- **Results.**

  | Input | Decoded | Today: time, peak | Prototype, all pieces held: time, peak | Output |
  | --- | --- | --- | --- | --- |
  | `npm` full | 25.1 MiB | 1.65 s, 203.7 MiB | 1.57 s, 26.1 MiB | Byte-identical |
  | `next` abbreviated | 24.7 MiB | 1.17 s, 152.2 MiB | 1.28 s, 25.6 MiB | Byte-identical |
  | `next` abbreviated, Python 3.9.25 | 24.7 MiB | 0.58 s, 164.2 MiB | 0.65 s, 25.7 MiB | Byte-identical |
  | `vite` full | 37.3 MiB | 0.29 s, 190.9 MiB | 0.33 s, 37.7 MiB | Byte-identical |
  | Synthetic ASCII | 58.6 MiB | 1.35 s, 298.9 MiB | 2.02 s, 65.7 MiB | Byte-identical |
  | Synthetic non-ASCII | 19.8 MiB | 0.26 s, 152.0 MiB | 0.51 s, 48.9 MiB | Byte-identical |

  - **Prototype peak.** It is the held output plus about 1 MiB. With D4's
    second pass, the output is not held.
  - **Largest members and counts.** The largest npm member seen was one
    `vite` version of 270,495 B, and the largest top-level value was
    `contributors` of `npm` (65,531 B). The largest version count was 4,108
    (`next`).
  - **One member at 4 MiB.** Parsing and re-serializing it peaked at 16 MiB
    (4×) for ASCII and 28 MiB (7×) for emoji. At 2 MiB the peaks were 8 MiB and
    14 MiB.
  - **PyPI today.** `pypi()` on `numpy` JSON (2.80 MiB) peaked at 14.3 MiB
    (5.1×) in 0.09 s, and on its HTML (2.33 MiB) at 5.1 MiB (2.2×) in 0.22 s.
    `botocore` JSON was 2.5 MiB, and every PyPI response measured offered `gzip`
    with `Vary: Accept, Accept-Encoding`. Cargo `config.json` is 76 B.
  - **`gzip`.** 100 MiB of zeros compressed to 100 KiB. A bounded decoder
    (D6) rejected it at 64 MiB in 0.03 s with a 70.5 MiB peak, and in 0.06 s on
    Python 3.9.25. With one `max_length` of the whole allowance the peak was
    95.9 MiB, which is why D6 decodes in 256 KiB steps. Truncated input and
    trailing bytes after the `gzip` member were rejected. A bad header raised
    `zlib.error`.
  - **Set of 16-byte digests.** 100,000 of them take 9.7 MiB. A 64 MiB
    `bytearray` built from 16 KiB chunks reports 66.9 MiB.

## Goals / Non-Goals

**Goals:**

- Serve npm metadata up to 64 MiB, and PyPI and Cargo metadata up to 8 MiB,
  inside the proxy's 256 MiB, with a written worst-case bound.
- Keep today's rewritten bytes for every valid document without duplicate
  names, and keep the fixed reason codes.
- Never send `200` before the whole result is validated and sized.

**Non-Goals:**

- Spooling to disk, compressing responses, or streaming PyPI rewrites.
- Changing the proxy's memory budget or the mux limits.

## Decisions

### D1. Limits

| Name | Value | Applies to |
| --- | --- | --- |
| `MAX_INDEX` | `64 << 20` | Decoded npm metadata (non-tarball npm routes), and every rewritten result |
| `MAX_WHOLE_INDEX` | `8 << 20` | Decoded body of every other index: PyPI and Cargo metadata, and `verify` probes of RPM, Maven, Go and `sumdb` |
| `SMALL_INDEX` | `4 << 20` | Index data that a rewrite slot may hold without the large-index lock (D5) |
| `mirror_metadata.MAX_MEMBER` | `4 << 20` | One npm member: a name, a top-level value other than `versions`, or one version |
| `mirror_metadata.MAX_MEMBERS` | `100_000` | Members of the top-level object, and of `versions` |
| `mirror_metadata.WINDOW` | `16 << 10` | First decoding window of one npm member, doubled up to `MAX_MEMBER` |
| `INDEX_TIMEOUT` | `60` | Reading and decoding one body, and, separately, waiting for the large-index lock |
| `INDEX_STEP` | `256 << 10` | Most decoded bytes per `decompress()` call |

- **Why 64 MiB.** It holds the largest measured abbreviated packument
  (`next`, 24.7 MiB) 2.6 times over and the largest full one (`vite`,
  37.3 MiB) 1.7 times over. D7 shows that it fits the budget.
- **Why 8 MiB for whole-document indexes.** It is 2.9 times `numpy`'s PyPI
  JSON. Their rewriters parse the whole document, and 8 MiB keeps that
  transient (D7) bounded without a streaming PyPI rewriter.
- **Member limits.** `MAX_MEMBER` is 15 times the largest measured member, and
  `MAX_MEMBERS` 24 times the largest version count. Both bound the transient
  and the duplicate check.
- **Timeout.** 60 s, not 20 s. The time is mostly the transfer, and a 64 MiB
  identity body would need 3.2 MB/s in 20 s. Compressed, the measured
  documents are 2 to 7 MiB, so `gzip` makes the timeout easier to meet, not
  harder.
- **Unchanged.** `MAX_CONCURRENT_REWRITES` stays `8`, so
  `Client().rewrite_limit._value == MAX_CONCURRENT_REWRITES` still holds.

### D2. Which requests are rewritten metadata

A new `rewritten_metadata(destination)` returns the expression that
`transfer()` computes today: not an artifact route and PyPI, or npm and not
`is_npm_tarball()`, or Cargo with suffix `config.json`. Three places use it:

- `transfer()`;
- `upstream_request()`, to choose `Accept-Encoding: gzip, identity` (D6);
- `Client.verify()`, to choose the limit and the rewrite check. Its PyPI, npm
  and Cargo probes are rewritten metadata. RPM, Maven and Go probes are not.

`index_limit(destination)` is `MAX_INDEX` for npm metadata and
`MAX_WHOLE_INDEX` otherwise. A redirect keeps the class, because
`redirect_route()` keeps the upstream and recomputes the suffix, and
`fetch()` builds each attempt's request from its destination.

### D3. Strict member-by-member npm rewriter

`mirror_metadata.npm_pieces(data, link)` is a generator over a `bytes` or
`bytearray` body. It yields the output as `bytes` pieces, and raises
`ValueError` for invalid input or `IndexTooLarge(ValueError)` past a limit.
`npm(data, link)` stays the public contract:
`b''.join(npm_pieces(data, link))`.

- **Structure.** A small hand-written parser handles only the two object
  levels that matter: the root object and the `versions` object. It skips JSON
  whitespace (`[ \t\n\r]*`, as `json` does) and reads `{`, `}`, `,` and `:`.
  Every name and every value is decoded by one `value_at(data, pos)`:
  - it decodes a window of the body as strict UTF-8, starting at `WINDOW`,
    without cutting a multi-byte sequence;
  - it calls `DECODER.raw_decode(text)`, where `DECODER` is a
    `json.JSONDecoder` with `parse_constant` raising `ValueError`;
  - it accepts the result only if the value ends before the window's end, or
    the window reaches the end of the body, so a number cut at the window edge
    is never taken as whole;
  - otherwise it doubles the window up to `MAX_MEMBER`. A value that still
    does not end raises `IndexTooLarge` when the body continues past the
    window, and `ValueError` when the window already reached the end of the
    body;
  - the end offset is converted back to bytes with
    `len(text[:end].encode('utf-8'))`.
- **Strictness.**
  - The root must be an object starting at the first non-whitespace byte, so
    a byte order mark is rejected. Only UTF-8 is accepted: RFC 8259 section 8.1
    requires it for exchanged JSON.
  - Only JSON whitespace may follow the root, and member names must be
    strings.
  - `json`'s own scanner rejects invalid escapes, control characters,
    unclosed containers and a bad number. Strict UTF-8 decoding rejects invalid
    sequences, encoded surrogates included. Excessive nesting raises
    `RecursionError`, which `rewrite_index()` already maps to
    `invalid-mirror-index`. A number that overflows to infinity fails in
    `allow_nan=False`, as today.
  - A missing or non-object `versions` and a non-object root are invalid.
- **Duplicates.** A second member with the same decoded name, at the top
  level or in `versions`, is invalid. Each object keeps a set of 16-byte
  `hashlib.blake2b` digests of the UTF-8 names. More than `MAX_MEMBERS` members
  in one object raises `IndexTooLarge`.
  - Why reject: today's last-wins rule needs the whole document in memory, or
    a lookahead to place the last value at the first position. Registries do
    not send duplicates, and rejecting them leaves no doubt about which
    tarball a client would see.
- **Rewrite.** Each top-level member other than `versions` is re-serialized
  with today's `json.dumps` settings. Inside `versions`, each value is decoded
  and kept as today. A non-object item, a non-object `dist`, or a tarball that
  `link()` refuses drops the version. Otherwise the version is emitted as
  `item | {'dist': dist | {'tarball': mapped[0]}}`. Pieces follow the
  document's order with the same separators, so the output is byte-identical
  to today's output (spike). The emptied `versions` object is emitted as
  `{}`.

### D4. Two passes, then the header

For npm metadata, `transfer()` first runs `npm_pieces()` to the end, summing
piece lengths and raising `mirror-index-too-large` past `MAX_INDEX`. Nothing
is kept but the total. Then it sends the head with that `Content-Length`. Then
it runs `npm_pieces()` again over the same held body and sends the pieces:

- it joins them into buffers of up to 64 KiB before each `sink()` call;
- the send is bounded by `BODY_TIMEOUT`;
- the sent total must equal the first total. On a mismatch it raises
  `Rejected('mirror-index-rewrite-mismatch')` and the proxy closes the stream.
  This cannot happen while `link()` is pure, and a test covers the guard.

The `200` therefore follows the reading, decoding, validation, rewriting and
size check. Peak memory is the held body plus one member, not body plus
result. The second pass doubles the CPU time: for `next` that is about 1.3 s
on the measured host under Python 3.9. When the request holds the large-index
lock, the first pass gives control back to the event loop
(`await asyncio.sleep(0)`) after every 1 MiB of output, between members. The
second pass gives it back at each `sink()`. Other streams and tunnels
therefore keep moving during a large rewrite. A request without the lock runs
its first pass in one step, because its body is at most 4 MiB.

PyPI and Cargo keep their whole-document rewriters and one `bytes` result. A
result over `SMALL_INDEX` from a request without the lock is discarded. The
request then takes the lock and rewrites again (D5). `rewrite_index()` keeps
returning `bytes`, for `verify()` and the existing tests. It loses its
`Content-Encoding` check, which moves to `index_data()` (D6), and it maps
`IndexTooLarge` to `mirror-index-too-large` before its existing
`ValueError` and `RecursionError` mapping. `rewrite_pieces(data, destination)`
returns the npm generator with the same `link` closure.

### D5. Slots and the large-index lock

`Client` gains `self.large_index = asyncio.Lock()` next to `rewrite_limit`. In
`transfer()`:

1. Take a slot (`rewrite_limit`), as today, but keep it until the response
   has been sent or the request has failed.
2. Read the body with `index_data(..., limit=index_limit(destination),
   on_large=...)`. When the decoded size would pass `SMALL_INDEX`,
   `index_data()` awaits `on_large()` before it keeps more bytes. That call
   takes the lock, waiting at most `INDEX_TIMEOUT`, and raises
   `Rejected('mirror-index-busy')` on timeout. The read deadline does not run
   during that wait.
3. Rewrite and send as D4 describes, then release the lock (if taken) and the
   slot, in reverse order, through `async with` blocks. The release happens on
   success, failure and cancellation alike.

- **No deadlock.** The lock holder never waits for a slot or for the lock.
  Waiters hold a slot and at most 4 MiB, and a timeout bounds every wait.
- **Keeping the lock while sending.** That bounds the largest result: two
  large results at once would break D7. A stalled client can keep the lock for
  up to `BODY_TIMEOUT`. Others then fail with `mirror-index-busy` after 60 s,
  and clients retry.
- **The wait itself.** It runs in a task awaited with `asyncio.wait(...,
  timeout=...)`. A timed-out wait cancels that task, and if the task had
  already taken the lock it releases it. This avoids the Python 3.9
  `wait_for` race that can leave a lock taken after a timeout.
- **`verify()`** passes no `on_large`. It runs one probe at a time on the
  host, outside the proxy budget.

### D6. Bounded `gzip`

- `upstream_request()` sends `Accept-Encoding: gzip, identity` when
  `rewritten_metadata(destination)` is true, and `Accept-Encoding: identity`
  otherwise. Artifacts, RPM, Maven, Go, `sumdb` and ACL requests therefore
  send what they send today, and the cache key and `Vary` handling do not
  change.
- `index_data(reader, response, *, limit=MAX_WHOLE_INDEX, on_large=None)`
  reads `content-encoding` before the body. Absent or `identity` means raw
  bytes and `gzip` means decoded bytes, both case-insensitive after stripping.
  Any other value, a list included, raises
  `unsupported-mirror-index-encoding` without reading. A `Content-Length` over
  `limit` raises `mirror-index-too-large` without reading. That is exact for
  `identity`, and for `gzip` a valid body is never larger than its output
  limit plus a few bytes.
- **`gzip` decoding.** It uses `zlib.decompressobj(16 + zlib.MAX_WBITS)`, a
  `gzip` wrapper only. For each received chunk it calls
  `decompress(data, min(INDEX_STEP, limit - size + 1))`. It raises
  `mirror-index-too-large` as soon as the size would pass `limit`, and
  continues with `unconsumed_tail`. After `eof` it raises
  `invalid-mirror-index` for any remaining input, `unused_data` or later
  chunk: one `gzip` member only. At the end of the body, a decoder without
  `eof` raises `invalid-mirror-index`. A `zlib.error` maps to
  `invalid-mirror-index`. `flush()` is never called on an unfinished stream.
  Compressed bytes are never kept, so the decoder holds its 32 KiB window and
  at most one step of output.
- **Response.** The rewritten response still copies only `content-type`,
  `cache-control` and `last-modified`. It never carries `Content-Encoding`,
  and its `Content-Length` is the rewritten size. A test pins this.

### D7. Worst-case memory of index data in the proxy

Between `await` points the proxy runs one coroutine at a time, so at most one
in-step parse transient exists at once. That is one npm member (D3), or one
whole PyPI or Cargo rewrite. A `bytearray` is counted at 1.125 times its limit:
the spike measured 66.9 MiB for 64 MiB. The cases use pathological non-ASCII
content.

| Case | Large-index holder | Running step | Other slots | Total |
| --- | --- | --- | --- | --- |
| A. npm large, one member step | Body 72 + digest sets 20 | Member 7 × 4 = 28 | 7 × 4.5 = 31.5 | 151.5 MiB |
| B. npm large between steps, while a small rewrite runs | Body 72 + digest sets 20 | Small npm: body 4.5 + digest sets 20 + member 28 = 52.5 (a small PyPI rewrite takes 4.5 + result 12 + parse 32 = 48.5) | 6 × 4.5 = 27 | 171.5 MiB |
| C. PyPI large rewrite | Body 9 + result 24 + parse 8 × 8 = 64 | (the holder) | 7 × 4.5 = 31.5 | 128.5 MiB |
| D. npm large sending | Body 72 + one 64 KiB buffer | As in B, at most 52.5 | 6 × 4.5 = 27 | 151.6 MiB |

The cases rest on these factors:

- a result is at most 3 times its input under `ensure_ascii` (12 bytes for one
  4-byte UTF-8 character);
- a parse peak is at most 8 times its input: measured 5.1 times for PyPI JSON,
  and 7 times for the npm member;
- the digest sets hold at most 2 × 100,000 digests;
- a request without the lock holds at most 4 MiB at an `await`. A small whole
  rewrite whose result passes 4 MiB discards it before it waits for the lock
  (D4).

The worst case, B, keeps index data at about 172 MiB. That leaves at least
84 MiB of the 256 MiB for the interpreter and modules, the mux's queued
inbound data (`MAX_SESSION`, at most 16 MiB), TLS state of up to 48 upstream
connections and allocator overhead. The realistic case is far lower: one
`next` packument holds its 24.7 MiB body and well under 1 MiB more. The tasks
check the bound in a unit test with scaled constants and in a real-size heap
test.

### D8. Documentation

- `docs/templates/mirrors.md.tmpl`: after the ecosystems table, an "Index
  limits" paragraph:
  - 64 MiB for npm metadata;
  - 8 MiB for PyPI, Cargo and verified indexes;
  - `gzip` accepted from upstreams for rewritten metadata;
  - HTTP `502` with `mirror-index-too-large`, `invalid-mirror-index`,
    `unsupported-mirror-index-encoding` or `mirror-index-busy` in the traffic
    log.

  `python3 -I tools/render_docs.py` re-renders `docs/mirrors.md`. The six
  wrappers get it at adoption.
- `docs/network-contract.md`, "Dependency mirror": the same limits, the strict
  npm parsing and the memory bound in two sentences.
- `CHANGELOG.md`, `## [Unreleased]`, `### Fixed`: large npm metadata and the
  npm `verify` probe.

## Risks / Trade-offs

- **[A registry sends duplicate names, a BOM, UTF-16 or trailing data]** →
  Such documents now fail with `invalid-mirror-index`, where today some of
  them passed. The measured registries send none of these. The reason code
  names the cause in the traffic log.
- **[Twice the CPU for npm metadata, and event-loop slices up to one member]**
  → About 1.3 s for the largest measured packument on Python 3.9. The loop
  regains control between members.
- **[A stalled client holds the large-index lock]** → It is bounded by
  `BODY_TIMEOUT`. Others fail with `mirror-index-busy` and retry. Small
  indexes keep their own seven slots.
- **[An upstream closes a connection paused while it waits for the lock]** →
  The request fails with the upstream error and the client retries. TCP flow
  control pauses the sender meanwhile.
- **[Kernel socket buffers of paused connections]** → They are bounded by TCP
  autotuning, as for every streamed artifact today. Unchanged here.
- **[A pathological document right at every limit]** → D7 bounds it below the
  budget with at least 84 MiB to spare. A real-size heap test and a
  scaled-constant concurrency test guard the bound.
- **[A wrapper on an older reference]** → It keeps the 4 MiB limit until it
  adopts the next tag. No wrapper file changes here.

## Migration Plan

1. Merge to `main`. The next reference tag carries the shared files, and the
   wrappers adopt them.
2. Setup rebuilds the egress proxy image from the changed `network/` inputs,
   and installations requalify once, as for any shared network change.
3. Rollback: revert the change and rerun setup. No state or profile format
   changes.

## Open Questions

None. The proxy's idle resident memory is measured in the tasks where an image
can be built; it only confirms the margin of D7.
