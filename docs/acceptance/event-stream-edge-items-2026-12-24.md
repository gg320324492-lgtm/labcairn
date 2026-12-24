# Event-stream edge items on the live service, 2026-12-24

**Date:** 2026-12-24 (observations taken 15:39-15:42 CST).
**Type:** a dated acceptance record. It covers the four event-stream edge cases
left open by
[`event-stream-live-recheck-2026-12-23.md`](event-stream-live-recheck-2026-12-23.md):
an event arriving while a stream is open, two concurrent streams, a client
disconnecting mid-frame, and a non-default `limit`. The previous record
measured the default (`limit=500`) stream on release `e2426184`; this one
measures the remaining parameters read-only on the same deployment.

**Site:** `https://labcairn.mnb-lab.cn`, release `e2426184`, ECS `MNBS`.
**Organization:** `org_33b81fc37be7034a0d3478b3`.
**Deployment reading:** `GET /health` answered `200` with
`{"status":"ok","host":"127.0.0.1","port":8100,...}` and carries no revision
field. The `/` index answered `Last-Modified: Wed, 23 Dec 2026 14:21:23 GMT`,
the same header value the 2026-12-23 record anchored to release `e2426184`.
**Tree:** worktree `E:/labcairn-local/wt-event-stream-edge-20261224` — **that
directory is not on disk as of 2026-12-24; the worktree was removed when its
work landed** — branch `scratch/event-stream-edge-20261224`, started at
`5ca0c861` and fast-forwarded to `86694c37` (local `main`) before the local
witness run.
**Method:** headless Edge over CDP, `1200 x 800`, direct connection with
`--no-proxy-server`. Signing in went through the page's own form so the
browser held the `HttpOnly` session cookie; every fetch ran in the page
context with `credentials: 'same-origin'`. Every request was a `GET`; nothing
was written, no verdict, no suggestion run, no apply, no upload, no account
change and no sign-out. Credentials were read from
`E:/labcairn-local/secrets/labcairn-p3a-account-a.txt` and are not printed,
stored or quoted here. Raw probe scripts and JSON output (summary counters and
sequence cursors only, no event payload text) live outside the repository
under `E:/labcairn-local/event-stream-edge-20261224/`.
**Status:** local evidence only. No push, no pull request and no CI run.

## 1. Result in one line

- **New event during an open stream: not verified without writes.** No event
  was written by this probe. A passive 30 s tail watch at cursor `10232`
  delivered 0 frames, and a read-only catch-up stream at `limit=17` delivered
  the existing 10,232 events as 602 contiguous frames with 0 gaps and 0
  duplicates.
- **Two concurrent streams: verified.** Two followed streams ran for 12.8 s
  with disjoint cursors and complete event sets (`1..10232` and
  `5001..10232`) while 60 peer `GET`s all answered `200`, with zero errors and
  zero `database is locked` text.
- **Mid-frame disconnect: client-side recovery verified; server log not
  verified.** Aborting after 85,918 bytes and before any complete frame was
  followed immediately by a `200` JSON page and a new `200` stream whose
  first frame arrived in 59 ms. Server journal lines are not reachable from
  this external probe.
- **Non-default `limit`: verified.** `limit` 1, 5, 17 and 5000 each produced
  one frame with exactly that many events, matching `GET /events`; `limit` 0
  and 5001 were refused with `422`, and the `limit=7` cursor advanced
  `7`, `14`, `21` without a gap.

## 2. Read-only limits and pagination

Each limit was read twice from the page: a bounded stream
(`follow=false`) and the equivalent JSON page. The bounded stream always sent
one frame and ended by `eof`; the JSON page's `next_after_seq` equalled the
last event's `seq`.

| `limit` | Stream status | Frames | Events | First seq | Last seq | Bytes | JSON events | JSON `next_after_seq` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 200 | 1 | 1 | 1 | 1 | 400 | 1 | 1 |
| 5 | 200 | 1 | 5 | 1 | 5 | 1,909 | 5 | 5 |
| 17 | 200 | 1 | 17 | 1 | 17 | 6,690 | 17 | 17 |
| 5000 | 200 | 1 | 5,000 | 1 | 5,000 | 2,106,021 | 5,000 | 5,000 |

The refusals at both bounds were the same on the stream and the JSON route:
`limit=0` and `limit=5001` answered `422` with 0 stream frames and 0 events.
Three consecutive JSON requests with `limit=7` returned seq `1..7`,
`8..14` and `15..21`, with cursors `7`, `14` and `21`, so the cursor resumes
exactly after the last delivered event.

## 3. Two concurrent streams

Two followed streams were opened in one page at the same time, one from
`after_seq=0` and one from `after_seq=5000`, each with `limit=500` and
`poll_seconds` left at its default. In parallel, a peer loop issued `GET`s
to five read-only paths every 500 ms for 12 rounds (60 requests total):
`/health`, `/sources`, `/tasks`, `/review/rounds` and
`/events?after_seq=0&limit=5`.

| Stream | Status | Frames | Events | First seq | Last seq | Gaps | Duplicates | Bytes | First frame | Aborted at |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `after_seq=0` | 200 | 21 | 10,232 | 1 | 10,232 | 0 | 0 | 4,241,290 | 69 ms | 12,865 ms |
| `after_seq=5000` | 200 | 11 | 5,232 | 5,001 | 10,232 | 0 | 0 | 2,134,118 | 97 ms | 12,865 ms |

The two streams were independent: the first walked the backlog in 500-event
frames and the last frame of each was short (232 events), the second started
at seq `5001` and ended at the same `10232`. All 60 peer requests answered
`200`, with 0 errors and 0 response bodies or frames containing
`database is locked`.

## 4. A client disconnect inside a frame

The probe requested `GET /events/stream?after_seq=0&limit=5000&follow=true`,
read the first chunk, and fired the `AbortController` before the chunk held a
frame terminator. The client recorded 85,918 bytes, 0 complete frames and
`ended: aborted-mid-frame` after 380 ms. Immediately afterwards, without
pausing, the same page issued a JSON page (`GET /events?after_seq=0&limit=1`)
and a new followed stream (`limit=5`). The JSON page answered `200` with one
event, and the new stream answered `200` with its first frame in 59 ms and
delivered 10,060 events in 2,012 frames over 3,430 ms before the probe's own
abort. Neither response contained `database is locked`.

This verifies that the service releases its read path promptly after a
mid-frame client abort. It does **not** verify the server's own log lines:
the journal on the ECS was not readable through this read-only HTTP probe, so
the cleanup claim rests on the immediate successor requests rather than on
log inspection.

## 5. An event arriving while the stream is open

**Not verified without writes.** Causing a new event requires a write to the
hosted store (a verdict, a suggestion run, an apply, or another recorded
action), and this card forbids writing to the live service.

Two read-only observations were made instead:

1. **Passive tail.** The probe paged `/events` to find the newest cursor
   (`10232`, 10,232 events total) and then held
   `GET /events/stream?after_seq=10232&limit=500&follow=true` open for 30 s.
   It delivered 0 frames and 0 events; the client aborted at 30,015 ms. This
   shows the tail was quiet in that window, not that a future arrival would
   be pushed correctly.
2. **Incremental catch-up.** With the existing backlog,
   `GET /events/stream?after_seq=0&limit=17&follow=true` delivered 10,232
   events as 602 frames in 4,001 ms (601 frames of 17 events and one of 15),
   with seq `1..10232`, 0 gaps and 0 duplicates. The first frame arrived in
   61 ms. This exercises the same page-and-cursor loop a newly arrived event
   would use, but every event it carried already existed when the stream
   opened.

## 6. Raw outputs and probes

Raw probe scripts and reports are outside the repository under
`E:/labcairn-local/event-stream-edge-20261224/`: `probe.py`, `probe.json`,
`probe_tail.py` and `probe_tail.json`. None of them contains event payload
text, material prose or credentials.

## 7. Local witnesses

`python -m pytest tests/test_external_path_references.py
tests/test_material_walk_paths.py` run with the repository virtualenv and a
fresh `--basetemp` under `E:/labcairn-local/tmp/esw-run-20261224-1547`:
**20 passed** in 61.26 s. The external-path ledger was refreshed with
`python scripts/build_external_path_ledger.py --write` for the new paths this
record names.
