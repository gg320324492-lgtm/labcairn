# P4-G1–G4 capability recheck — 2026-12-06

**What this is.** A second machine reading of the Phase 4 exit-gate
capability slots, taken on 2026-12-06 against the tree at `main`
`c13deaec`, and read beside the first one
([`P4-G1-G4-system-capability-record.json`](P4-G1-G4-system-capability-record.json),
collected 2026-11-25). It exists because the first reading carried a
clause that later work had overtaken, and the project's rule is that a
reading is re-taken rather than carried forward. **The first record is
not edited and not replaced.** It is the historical reading; this file
and its companion JSON are today's reading; the two coexist.

**Why the recheck was due.** The first record's G1-1 slot said, in its
own words, *"the service refused the read of `GET /events` with
`not_implemented` (403), so what it carries was not measured"*, and its
route list recorded `GET /events` as `refused/403`. The event stream was
wired to the store's own log in commit
`79f3a592dfc79d22bc0c279ba1251d1d87842243` ("Name the round, read the
run's account, and wire the stream"), committed **2026-11-25 12:49:50
+0800 = 04:49:50Z**. The first record was collected at
**2026-11-25T04:40:06Z** — nine minutes and forty-four seconds *before*
that commit. So the "not wired" reading was taken against a service that
predated the wiring, and the question this recheck answers is whether it
still holds. It does not.

## The two readings

| | First reading | This recheck |
|---|---|---|
| Record | [`P4-G1-G4-system-capability-record.json`](P4-G1-G4-system-capability-record.json) | [`P4-G1-G4-system-capability-recheck-2026-12-06.json`](P4-G1-G4-system-capability-recheck-2026-12-06.json) |
| Collected at | 2026-11-25T04:40:06Z | 2026-12-05T17:01:26Z (= 2026-12-06 01:01:26 +0800) |
| Tree | the tree at collection time (pre-`79f3a592`) | `main` `c13deaec` |
| Service | `http://127.0.0.1:51048` | `http://127.0.0.1:51050` |
| Workspace | a synthetic task-only workspace | a synthetic task-only workspace |
| Schema | `labcairn.pilot-gate-evidence/1` | `labcairn.pilot-gate-evidence/1` |

## How the reading was taken

The collector ([`scripts/pilot_gate_evidence.py`](../../scripts/pilot_gate_evidence.py))
was run exactly as the first record's own `command` field shows, against a
fresh **synthetic** workspace built outside the repository, with no real
material and no real model request:

```
# 1. a synthetic workspace outside the repo, a task and nothing else
labcairn -w E:/labcairn-local/tmp/p4-recheck-2026-12-06/fixture-workspace init
labcairn -w E:/labcairn-local/tmp/p4-recheck-2026-12-06/fixture-workspace task create \
  --title "Recheck fixture" --objective "..." --criterion "..."
# Note: this path was removed in the owner-approved 2026-12-31 cleanup.

# 2. the local service, loopback only, on its own port
labcairn -w <workspace> serve --host 127.0.0.1 --port 51050

# 3. the collector: dry-run first, then apply to a NEW record path
python scripts/pilot_gate_evidence.py --workspace <workspace> \
  --base-url http://127.0.0.1:51050 --dry-run --query 'paper' --note "<synthetic>"
python scripts/pilot_gate_evidence.py --workspace <workspace> \
  --base-url http://127.0.0.1:51050 --apply \
  --record docs/acceptance/P4-G1-G4-system-capability-recheck-2026-12-06.json \
  --skeleton <a throwaway copy> --query 'paper' --note "<synthetic>"
```

`--apply` writes the record **and** rewrites the `--skeleton` file's status
column, so the recheck pointed `--skeleton` at a throwaway copy under the
temp directory. The committed skeleton was not touched by the tool; its
G1-1 note was added by hand afterwards (see below). No `--source-dir` was
given, so the task holds no material; no closed binding, no applied round
and no published deliverable exist in the workspace, exactly as in the
first reading.

## What changed

**One route changed, and one slot's reason changed with it. Nothing else
moved.**

### Route reads (14 reads in both records)

`GET /events` is the only route whose outcome differs:

| Route | First reading | This recheck |
|---|---|---|
| `GET /events` | `refused/403` | `ok/200` |
| the other 13 reads (`/health`, `/task`, `/plan`, `/steps`, `/artifacts`, the three searches, `/tasks`, `/sources`, the two `/guidance` reads, `POST /task/select`) | `ok/200` | `ok/200` (identical) |

### Slot verdicts (18 slots in both records)

**G1-1 is the only slot whose reason changed.** Its `unreadable_routes`
went from `["GET /events"]` to `[]`, and the clause *"the service refused
the read of `GET /events` with `not_implemented` (403), so what it carries
was not measured"* is gone. The reason now ends at *"...there were no
opinions to read and no deliverables to export"*. The verdict is
`UNKNOWN` in both, and the status is `PENDING` in both — the slot still
asks for the trial's confirmation on the pilot paper, which no tool can
supply.

**The other 17 slots did not change in substance.** For every one of them
the `reason` text is byte-for-byte identical to the first reading, the
`verdict` is identical, and the `PENDING` status is identical. The only
difference is the self-referential pointer inside the status cell — the
record's own file name, `(record: P4-G1-G4-system-capability-record.json)`
in the first reading versus
`(record: P4-G1-G4-system-capability-recheck-2026-12-06.json)` here. That
is the collector naming the file it wrote, not a change in any condition.

A machine diff of the two records makes the shape plain: 18 slots before
and after; 1 slot (G1-1) with a changed reason; 17 slots with an identical
reason; 0 slots whose verdict flipped; 0 slots that moved off `PENDING`.

## Why it changed

The API's `/events` routes read through a port
(`src/labcairn/api/routes.py`, `_event_source`). A service started with no
source behind that port answers `GET /events` with `not_implemented`
(403) — that is `UnwiredEventSource`, the default in
`src/labcairn/api/app.py` when `event_source` is `None`. Commit `79f3a592`
made the `serve` command supply `StoreEventSource()`
(`src/labcairn/cli/commands.py`, the `_build_app` helper), so the same
service now reads the store's own event log and answers `GET /events`
with 200. The first reading was taken nine minutes forty-four seconds
before that commit existed; the behaviour it recorded was true when it was
recorded and is not true now.

## What is still PENDING, and only a real trial can fill

Nothing in this recheck closes a gate. Every gate verdict in the skeleton
stays `PENDING`, for two distinct reasons the record keeps apart:

- **Slots no tool can decide** — the coverage kind is *real trial only*:
  G1-2, G1-3, G1-4 (workbench usability on the pilot paper) and G4-1,
  G4-3, G4-4, G4-5 (the trial's own observations). The collector leaves
  these `NOT_ADDRESSED` / `PENDING` and records that a person's
  observation is the evidence.
- **Capability slots the empty workspace could not exercise** — the
  machinery exists, but the slot needs a closed binding, an applied round,
  published deliverables or a bound task that a task-only workspace does
  not hold: G1-1, G2-1 through G2-5, G3-1 through G3-4, G4-2. These read
  `PENDING — <what the collector found>`; a condition not exercised is not
  a condition that failed, and the trial on the pilot paper is what
  exercises them.

The one thing this recheck does establish is narrow and machine-checkable:
**`GET /events` is now readable on the service the runbook starts**, so
the stage timeline the runbook asks for can be read, and the first
record's "not_implemented (403)" clause no longer holds. The gate verdicts
wait on the real trial, unchanged.

## The skeleton's G1-1 note

The committed
[`P4-G1-G4-record-skeleton.md`](P4-G1-G4-record-skeleton.md) keeps its
G1-1 status `PENDING`; a sentence was added to that cell pointing here,
recording that the `not_implemented` clause is superseded by this recheck.
The status is not changed — the gate's conclusion still waits on the real
trial.

## Correction, later the same day: the G2-3 reason was stale, not the read

**The recheck itself carried a second stale clause, and this section is
the record of its correction.** The recheck's G2-3 slot said, in its own
words, *"no read-only route publishes a suggestion run's account -- the
mode, model id, request count, token estimate, duration and stop reason
are returned by POST /review/suggest and held in the model_suggestion_runs
row, and nothing reads them back"*. That sentence was written by the
collector in commit `239696a9` (2026-11-25 10:02:54 +0800), and the read
route it says is missing landed in commit `79f3a592` — the same commit that
wired the event stream, **2 hours 47 minutes later the same day**
(`src/labcairn/api/routes.py:1457`, `GET /review/suggest/runs/{run_id}`,
answered by `read_suggestion_run`). The recheck reproduced the sentence
because it re-ran the collector, not because the sentence was true.

**What the correction changed.** The collector's `check_g2_3` now reads
the authorisation route the slot's own evidence cell has always named
(`GET /review/authorisation`), and — when the operator passes
`--suggest-run-id`, the id the runbook's step 3 mints and its answer
carries — reads the run's account itself and puts the mode, the model id,
the request count, the token estimate, the duration and the stop reason
into the slot's evidence. **No read-only route lists the runs**: the id is
minted by the run's caller and carried only by `POST /review/suggest`'s
answer, which is a write, so a collector without the id says exactly what
is missing — a workspace with no applied round now reads *"the workspace
holds no suggestion run, so there was nothing to read"*, and never the
stale sentence about a read that exists.

**A listing route now exists, and the id is no longer the operator's to
carry.** The correction above said *"no read-only route lists the runs"*,
and that was true of the tree it was taken on; it no longer is.
`GET /review/suggest/runs` lists the runs the workspace holds, most recent
first, narrowed by an optional `project_id`, and its summaries carry the
run's ids, mode, model, counts and timestamps — never the per-request
entries. The collector's `check_g2_3` now asks the listing with the
dossier's project when the workspace has closed a binding, names the most
recent run itself, and reads that run's account through the keyed route;
`--suggest-run-id` remains an override for an operator who wants one
particular run named. A listing the service refuses is a refused route,
not an empty workspace, and the slot says which it was.

**The recheck's own record is not edited.** Like the first reading, this
record is the historical reading of the tree it was taken on; the
correction lives in the collector, its witnesses
(`tests/test_pilot_runbook.py`: the account is read and projected when an
id is carried; the no-id reason names the missing run and not a missing
route; a refused id is named as refused), and in the skeleton's G2-3 cell.
The slot stays `PENDING` — the gate's conclusion still waits on the real
trial.