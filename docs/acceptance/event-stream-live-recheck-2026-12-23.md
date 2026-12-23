# The event stream on release `e2426184`: N1 re-checked against the live service

**Date:** 2026-12-23 (observations taken 2026-12-24 00:16–00:38 CST).
**Type:** a dated acceptance record — the live witness for the fix recorded in
[`sqlite-lock-event-stream-2026-12-23.md`](sqlite-lock-event-stream-2026-12-23.md),
whose §6 left one item open: *"the fix is in the tree, not on the ECS"*. This
record reads the service **after** that release was deployed, so N1 is judged
on the deployed bytes rather than on a local reproduction.

**Site:** `https://labcairn.mnb-lab.cn`, release `e2426184`, ECS `MNBS`.
**Organization:** `org_33b81fc37be7034a0d3478b3`.
**Method:** headless Edge over CDP, `1200 x 800`, direct connection with
`--no-proxy-server` (the local proxy breaks TLS against this origin; `curl
--noproxy '*'` to `/health` answered `200` in 0.089 s before the walk). Signing
in went through the page's own form so the browser held the `HttpOnly` session
cookie, and the stream was then read from the page context with
`credentials: 'same-origin'`. Every request was a `GET`; nothing was written,
no verdict, no suggestion run, no apply, no upload, no account change and no
sign-out. Credentials were read from a file outside the repository and are not
printed, stored or quoted here. Raw probe output (three CDP scripts and two
JSON reports) lives outside the repository under
`E:/labcairn-local/event-stream-recheck-20261223/`; no event payload text and no
material prose appear in this record.

## 1. Result in one line

**N1's witness holds on the deployed release.** With a signed-in session,
`GET /events/stream?after_seq=0&follow=true` answered `200 text/event-stream`
and delivered **21 frames carrying 10,232 events** over a **12.0 s** window —
4,241,290 bytes of payload, the first frame at 624 ms, the cursor walking
`500, 1000, … 10232` — and the revision frame's events tab read
*"the event stream is live; the last event read is #10232."* with **zero
`database is locked`** lines in the journal since the restart.

## 2. The stream itself

Two readings were taken from the page context in one sign-in, the first before
the second so the second could not warm the first.

| Reading | Status | Frames | Events | First seq | Last seq | Bytes | Window |
|---|---:|---:|---:|---:|---:|---:|---:|
| `GET /events/stream?after_seq=0&follow=false` | 200 | 1 | 500 | 1 | 500 | 201,183 | 91 ms, ended by EOF |
| `GET /events/stream?after_seq=0&follow=true` | 200 | 21 | 10,232 | 1 | 10,232 | 4,241,290 | 12,014 ms, ended by the client's own abort |

The bounded stream is the 500-row page the default `limit` asks for, closed by
the service (`eof`). The followed stream kept producing frames for the whole
window and was stopped by the client, not by the service: `ended` is the abort
the probe scheduled, and its last cursor `10232` equals the task's
`last_event_seq`. The first frame took 624 ms, so the stream is not silent
until the first poll — the previous release's failure was an empty body after
about ten seconds, and that shape does not appear here.

**Event type counts, followed stream** (types only — no payload was kept):

| type | count | | type | count |
|---|---:|---|---|---:|
| `edit_action_recorded` | 2,859 | | `approval_consumed` | 7 |
| `run_started` | 1,206 | | `model_exchanged` | 6 |
| `stage_entered` | 1,206 | | `followup_assessed` | 6 |
| `operation_awaiting_approval` | 1,206 | | `task_revised` | 11 |
| `approval_requested` | 1,206 | | `response_recorded` | 10 |
| `stage_blocked` | 1,206 | | `task_created` | 1 |
| `approval_granted` | 1,205 | | `feedback_recorded` | 90 |
| `operation_intent` | 7 | | | |

`parse_errors` was `0` on both readings: every frame was one JSON page under
the `data:` prefix, which is the shape `sse_frame` writes.

**The JSON page, for comparison.** `GET /events?after_seq=0&limit=5` answered
`200` with 5 events (`next_after_seq` 5, `caught_up` false, last `seq` 5), and
its five types are the first five of the stream's tail — the two endpoints read
the same cursor.

## 3. Read-only peers while the stream was open

Six rounds of `GET /sources`, `GET /tasks` and `GET /review/rounds` ran every
two seconds across the twelve-second window in which the followed stream was
open — 18 requests in all, issued from the same signed-in page.

| | count |
|---|---:|
| `200` | 18 |
| `401` | 0 |
| `403` | 0 |
| `500` | 0 |
| transport errors | 0 |

So a stream held open does not lock out the rest of the service: the property
the fix was written for is the property the peers show, and it holds for the
whole window rather than for one round.

## 4. What the events tab drew

Opened from the home workbench's `yangci` card, the revision frame's record
sheet was opened on its events tab and sampled eight times at two-second
intervals.

- Status line, all eight samples: *"the event stream is live; the last event
  read is #10232."* — the live branch of the panel's own words, not the
  "connected, no events yet" branch and not the disconnected branch.
- Rows: **200** (`#10033 … #10232`), a full `limit` page ending exactly at the
  task's `last_event_seq`; the panel shows the page it was given and the cursor
  it resumes from.
- Disconnect line (`panel__error`): **absent** in all eight samples, and no
  reconnect button was drawn.

The second observation of the earlier walk — the events tab showing
connected/no-events — is not reproduced here. The panel's list of 200 rows is
what the stream's last page carries, and the status line names the same cursor
the probe's stream ended on.

## 5. The journal

Read over SSH on the ECS, read-only, at 2026-12-24 00:38 CST, against
`journalctl -u labcairn.service --since '2026-12-23 22:22:00'` (the restart at
`2026-12-23 22:21:59 CST` that put `e2426184` in place):

| counter | value |
|---|---:|
| `database is locked` | **0** |
| `Traceback` / `Exception in ASGI` | **0** |
| `events/stream` mentions | 0 |
| journal lines for `2026-12-23 23:50`–`2026-12-24 00:40` | 1 (`-- No entries --`) |

`readlink -f /srv/labcairn/current` read
`/srv/labcairn/releases/e2426184` and `systemctl is-active labcairn.service`
read `active`, so the release read is the release that was measured. The
window covers every probe above; the service logged nothing at all while the
streams and the 18 peer reads were served, which is the reading this fix
wanted — the old failure announced itself 23 times in half an hour.

## 6. Conclusion and what is not verified

**N1 is closed on the deployed release.** The expected shape was "the stream
keeps sending frames, the payload is non-zero, and the store's lock error does
not appear"; all three were measured, and the events tab drew the live branch.
The mechanism the fix names — the stream's own session ending its read
transaction before each frame is sent, so the writer's lock is let go between
polls — is consistent with §3: eighteen concurrent read-only requests answered
`200` while the stream was open, where the earlier walk's `GET /sources` had
answered `500` once under the same contention.

Not verified, and deliberately out of scope for this card:

- **A stream that receives a *new* event while it is open.** The workspace's
  task is quiescent (`last_event_seq` 10232 both before and after), so the
  followed stream's frames were the backlog pages, not fresh arrivals; the
  probe read no event newer than the one the JSON page already named. Producing
  a new event would mean running a step or recording feedback, which is a write
  and belongs to the owner's own walk.
- **Behaviour under more than one simultaneous stream.** This record reads one
  followed stream at a time; two readers sharing the store's writer lock were
  not exercised.
- **The stream's behaviour after a client disconnects mid-frame.** The probe
  aborted at a frame boundary by construction (the abort lands between reads),
  so the `finally: session.close()` path was not stressed from the far side.
- **`limit` larger than the default.** Every reading here used the default 500;
  the fixture's 10,232 events fit in 21 pages and the endpoint's documented
  maximum (5,000) was not asked for.
- **The two `500`s and the `403` the 2026-12-23 walk recorded** are re-checked
  only where they overlap §3: no `500` appeared in eighteen `/sources` reads,
  and `POST /review/preview` was not called here at all, so that `403` is
  neither confirmed nor contradicted.

## 7. Where the raw output is

Outside the repository, under `E:/labcairn-local/event-stream-recheck-20261223/`:
`probe.py` with `probe.json` (the two streams, the JSON page and the 18 peer
requests), `probe2.py`/`probe2.json` and `probe3.py`/`probe3.json` (the
sign-in and panel-finding attempts during this card), `probe4.py` with
`probe4.json` (the events tab's eight samples), and `edge-profile/` (the
browser profile the three runs shared). The scripts read credentials from a
file outside the repository and never write them; the JSON reports carry
counts, status codes and the panel's own status sentence, and no event payload.
