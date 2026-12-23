# The event stream held the store's write lock: `database is locked` in `frames`, and the one `500` on `GET /sources`

**Line numbers.** The `file:line` pointers in this record name the lines as they
stood on 2026-12-23; the tree moves. Follow the sentence, not the number.

| what | value |
|---|---|
| branch | `claude/focused-euler-744f6a` |
| base commit (the release measured on the ECS) | `7f214d2d` |
| `main` at the time of writing | `7f214d2d` |
| fix commit | the commit that carries this record (the worktree's own) |
| fastapi / starlette / sqlalchemy / Python | 0.151.0 / 1.8.0 / 2.1.4 / 3.12 (worktree `uv sync`) |
| platform | Windows 11 Pro worktree; the production reading is the ECS below |

**What this record is.** The 2026-12-23 authenticated UI re-walk
(`docs/acceptance/ui-authenticated-rewalk-2026-12-23.md`, branch
`claude/confident-lalande-2fa91e`, not merged) found two new observations on the
live release: the event stream answered `200 text/event-stream` and delivered no
events (**N1**), and one `GET /sources` answered `500` (**N2**). This record
names the mechanism behind both, fixes it, and witnesses the fix. **Nothing here
was verified against the live service after the fix** — the fix is in the tree,
not on the ECS; §6 says what is left.

## 1. What was observed

Production: ECS `60.205.93.8`, systemd `labcairn.service`, release
`/srv/labcairn/releases/7f214d2d`, hosted root `/srv/labcairn/hosted`,
organization `org_33b81fc37be7034a0d3478b3`. Read from the journal on
2026-12-23, read-only:

- **`frames`, 23 occurrences** in 15:20–15:50 on 12-23, and **2 occurrences**
  on 12-22 at 13:05–13:06 on release `70d1a47a`. Every one is an ASGI exception
  whose innermost product frame is `src/labcairn/api/routes.py`, line 1166, in
  `frames`.
- **`ensure_organization`, 16 occurrences** in the same window, innermost product
  frame `src/labcairn/hosted/stores.py`, line 108 (the `BEGIN IMMEDIATE` the
  engine raises before its first statement), reached from
  `src/labcairn/api/request_context.py`, line 95.
- **62 lines carrying `database is locked`** in 15:20–15:50, and every one of
  them is the same statement: `[SQL: BEGIN IMMEDIATE]`. The first two in the
  window are **the same second, 15:26:18** — one from `frames`, one from
  `context`'s `ensure_organization`.
- The response line the browser saw is the one the re-walk recorded: `200`
  `text/event-stream`, an empty chunked body, the panel showing connected and
  no events.

The server starts with `uvicorn`, one process, no `--workers`
(`systemctl cat labcairn.service`). The organization file is on the local disk
of the ECS, in WAL mode (`hosted/stores.py` builds its engine with
`create_db_engine`, whose `connect` hook sets `journal_mode=WAL` and a
10 000 ms busy timeout).

## 2. The mechanism

**A hosted request's context left a `BEGIN IMMEDIATE` transaction open on its
own session until the response ended, and a server-sent stream's response ends
when the client disconnects.**

1. `labcairn/api/request_context.py`'s `context` dependency opens the
   organization store (`stores.store(...)`) and calls, in order,
   `ensure_organization` (`hosted/stores.py`), `workspace_root`, `write_hosted_policy`,
   `current_task`, then `yield`s the resolved context.
2. Every statement on that engine is preceded by `BEGIN IMMEDIATE`
   (`db/session.py`, the engine's `begin` event — ADR-0003 C3). So the first
   `SELECT` in `ensure_organization` takes SQLite's **write** lock and holds it
   until the transaction ends. `ensure_organization` commits only when it
   inserts; when the row already exists it is a read and the transaction stays
   open. `current_task` is a read on the same session and does not end it either.
3. A FastAPI generator dependency's `finally` runs **after** the response is
   sent. For a normal route that is microseconds; for `GET /events/stream` with
   the streaming response the route returns, the response body is the `frames()`
   generator, and the dependency's `finally` — `forked.session.close()`, which
   would end the transaction — runs only when the stream ends.
4. `frames()` (`routes.py`) opens a **second** connection on the same
   organization file (`context.store.fork().session`) and its first poll executes
   `BEGIN IMMEDIATE`. That connection is asking for the write lock its own
   request is holding. With WAL this is not a read-does-not-block-write case:
   both are write transactions, and the second waits.
5. It waits `DEFAULT_BUSY_TIMEOUT_MS` (10 000 ms), gets
   `sqlite3.OperationalError: database is locked`, and the generator raises. The
   `200` and `text/event-stream` headers were already sent (the route is
   deliberately written that way — see the route's own docstring about the O6
   stall), so the client sees an open stream with no frame, and the ASGI
   application logs the traceback.
6. While the same window is open, **any other hosted request** that needs the
   same organization file — in particular `GET /sources`, whose context calls
   `ensure_organization` — is the loser at the same lock and answers `500`
   after the same 10 s. That is **N2**, and the two findings share one
   mechanism: one request's unfinished `BEGIN IMMEDIATE`, not two defects.

This also explains the shape of the numbers: the write lock is held for a few
milliseconds on every ordinary request, so 248 sequential requests answered; the
stream holds it for the client's whole connection, so a stream cannot deliver a
single frame, and any request arriving during those ten seconds fails.

### The reproduction, outside the repository

Two scripts under `E:/labcairn-local/sqlite-lock-repro/` (not in the tree):

- `dangling.py` builds a real hosted store, opens a request-shaped session with
  `ensure_organization` + `current_task`, leaves its transaction open, and polls
  the event page on a second session every 250 ms. With the open transaction:
  `other_request=OperationalError: database is locked [SQL: BEGIN IMMEDIATE]`,
  and the poller fails the same way. With the transaction ended before the
  "stream" starts: `other_request=ok`, no poll error.
- `hold.py` shows the primitive on one file: a connection inside `BEGIN
  IMMEDIATE` refuses a second writer's `BEGIN IMMEDIATE` with `database is
  locked` after its timeout, WAL notwithstanding.

## 3. The fix

`src/labcairn/api/request_context.py`, the hosted branch: after the
context's own reads finish and before the context is yielded, **end the
transaction** (`forked.session.rollback()`), with a comment naming why. The two
calls are `ensure_organization` (which commits when it inserts) and
`current_task` (read-only), so ending the transaction preserves every write the
context made and releases the lock the response no longer needs. The request's
session remains the one the routes use for the rest of the request; it simply
is not inside a transaction while the response is being produced.

This is deliberately **not** a timeout change. A longer `busy_timeout` would
only make the stream wait longer for a lock its own request never releases; the
defect is the lock's lifetime, not the wait's length.

**What was considered and not chosen.** Giving the stream its own
`readonly=True` engine (`create_db_engine(..., readonly=True)`) would also let
its reads proceed with deferred transactions, but it would leave every other
hosted request holding the write lock from its context until its response ends
— the N2 shape would remain, and a second stream on another organization file
would still serialize the two. Ending the context's transaction fixes both
findings at once and costs one statement.

## 4. The witnesses

Both are in `tests/test_hosted_isolation.py`; `tests/hosted_support.py`'s hosted
fixture now wires `StoreEventSource()` the way `labcairn serve` does, so the
stream under test is the product's own.

Both tests serve the same hosted app on a **real loopback socket** (uvicorn, a
port the kernel chose). The in-process `TestClient` buffers the whole response
before its caller sees anything, so a stream that never ends cannot be observed
while it is open — and the open stream is exactly what the defect is about.

- `test_the_event_stream_holds_no_store_transaction_while_it_is_open` — opens
  the stream on a thread, waits for the response head, then a plain `sqlite3`
  connection on the organization file asks for `BEGIN IMMEDIATE` with a 1 s
  timeout. It must succeed, and the success must come before the timeout; then
  the stream must still deliver a frame.
- `test_a_read_and_a_write_answer_while_the_event_stream_is_open` — with the
  stream open, `GET /sources` must answer `200` (N2's path) and
  `POST /conversations` must answer `201`; the stream must deliver a frame.

### The mutation check

Restoring the defect — deleting the `forked.session.rollback()` line and
nothing else — makes both witnesses red, for the property:

```
test_the_event_stream_holds_no_store_transaction_while_it_is_open
    AssertionError: the open stream's request context left a BEGIN IMMEDIATE on
    the organization store: database is locked
test_a_read_and_a_write_answer_while_the_event_stream_is_open
    AssertionError: the stream sent no frame within five seconds; an open stream
    that is silent is the defect this test exists for
```

Both were green on the fixed tree in the same run
(`2 passed, 26 deselected`, 30.94 s, `--basetemp` outside the repository).

## 5. What the fix does not claim

- **No live verification.** The fix is in the worktree, not on the ECS. Whether
  `frames` disappears from the journal and the panel receives events on
  `https://labcairn.mnb-lab.cn` is **left to a re-measurement after deployment** (§6).
- **The write lock still exists, by design.** Every hosted transaction still
  begins `BEGIN IMMEDIATE` (ADR-0003 C3); the fix shortens the context's
  lifetime, it does not change the transaction boundary. Two simultaneous
  writers on one organization file still serialize.
- **One 500 in 250 responses is one datum.** The single `GET /sources` `500` in
  the re-walk was not reproduced by 36 sequential and 14 concurrent calls (2/4/8)
  in that walk. This record's mechanism explains the shape it took — it needs a
  stream's window open at the moment — but it does not claim to have reproduced
  that one request; it does claim the lock that caused it is gone.
- **Shard costs are not re-measured here.** `tests/` changed; the shard costs
  are anchored at `f3792e65`, and the main session re-measures them from a CI
  run after the work lands.
- **The new tests take ~30 s locally.** They are two tests in an existing file;
  the real-socket setup is what costs. If a shard cost says they are too
  expensive, the mechanism witness alone is the smaller half.

## 6. What is left

After deployment of the fix: open the events panel on the live service, confirm
frames arrive, and read the journal for a window that previously carried
`frames` / `ensure_organization` `database is locked` entries — `journalctl -u
labcairn --since <deploy time> | grep -c "database is locked"` should be `0`.
That reading, not this record, is the closure. The record will be given a dated
pointer when it exists.
