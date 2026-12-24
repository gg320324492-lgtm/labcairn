# Uptime observation window — partial observation (Card P3c)

**Date:** 2026-12-24.
**Type:** a partial-observation record for Card P3c of
`docs/acceptance/three-propositions-verification-plan-2026-12-17.md`
("Uptime and failure observation window").
**Status:** **the window is still open and this is not its closing record.** The
probe's transient unit `labcairn-uptime-2026-12-22.service` was still
`active/running` when this record was written, the summary file
`uptime-2026-12-22.summary.json` has not been written yet, and the window's
planned end is `2026-12-29T01:33:26Z`. Every figure below is a reading of the
JSONL log taken mid-window; **no full-window availability, percentile or
failure-interval count is claimed**, and the closing record must be produced
after `2026-12-29T01:33:26Z` from the summary and the complete log.

> **Dated pointer — 2026-12-24.** At the owner's decision the window was
> closed early at `2026-12-24T08:26:35Z`, after 3294 of the 10080 planned
> ticks. The closing record is
> `docs/acceptance/uptime-window-closeout-2026-12-24.md`, computed from the
> complete 3294-line JSONL log with the probe's own `summarize` function. The
> planned `2026-12-29T01:33:26Z` closing procedure above was not run because
> the window did not reach its planned end; the figures in this record remain
> readings of 23.6% of the planned window and are not carried forward.

## 1. The window, and how much of it has elapsed

| item | reading |
|---|---|
| window start (UTC) | `2026-12-22T01:33:26Z` (unit `ActiveEnterTimestamp` 09:33:26 CST; first tick `2026-12-22T01:33:26.697470Z`) |
| planned window end (UTC) | `2026-12-29T01:33:26Z`; 10080 ticks at a 60-second interval |
| probe host | hosted ECS `MNBS`, transient systemd unit, unauthenticated `GET /health` on `https://labcairn.mnb-lab.cn` |
| log read at (UTC) | `2026-12-23T17:14:26Z` (last tick read `2026-12-23T17:14:26.754335Z`) |
| ticks attempted so far | 2382 of 10080 (23.6% of the window) |
| unit state at read time | `ActiveState=active`, `SubState=running`, `Result=success` |
| summary file | **not yet written** — written only when the probe exits |

## 2. Readings taken mid-window (not the window's closing figures)

- **Ticks attempted:** 2382. **Ticks succeeded:** 2381. **Failed ticks:** 1.
- **Partial availability over the observed span:** 2381 / 2382 = **99.958%**
  over roughly 39.7 hours of the planned 168 hours. This is **not** the
  window's availability; it is what the log says so far.
- **Latency over the successful ticks so far (nearest-rank on the observed
  ticks):** p50 **25.712 ms**, p95 **40.96 ms**. These move as ticks are added;
  the closing record quotes the summary's figures.
- **Failure intervals so far:** exactly one, of one tick:
  first failed tick `2026-12-22T04:53:26.754282Z`, last failed tick the same
  tick, tick count 1, HTTP status **502**, elapsed 17.856 ms. The tick falls
  inside the restart drill's outage interval (section 3); the outage itself
  lasted 66.28 s but only one 60-second tick landed inside it, so the log
  records one failed tick, not a minute of failures.
- **Exit status:** not yet applicable — the probe has not exited, so neither
  the exit code nor the summary's `ticks_attempted` / `ticks_succeeded` /
  `availability` / `failure_intervals` fields exist yet. Per the instrument
  record, an all-failed run would exit with status 2; this run is nowhere near
  that.

## 3. Events inside the observed span, and what the log shows of them

- **Restart drill (2026-12-22, Card P3b).** The drill's `systemctl restart`
  outage ran `04:52:40.372Z` to `04:53:46.653Z` (66.28 s, load log's failure
  interval). The probe's tick at `04:53:26.754282Z` was the one tick that fell
  inside that interval; it recorded a 502 and nothing else failed around it.
  The rest of the window's ticks around the drill succeeded.
- **Deployments during the window.** The deployed release moved
  `70d1a47a` (deployed before this window started) to `7f214d2d` on
  2026-12-23 10:23 CST and then to `e2426184` on 2026-12-23 22:21 CST. Each
  deployment restarted `labcairn.service` (journal: stop and start at
  10:23:46 CST on 2026-12-23 for `7f214d2d`; service `ActiveEnterTimestamp`
  22:21:59 CST on 2026-12-23 for `e2426184`). **No failed tick is recorded at
  either deployment** in the ticks observed so far; the probe's 60-second
  cadence is coarser than a restart, so a restart that lasts under a minute
  can fall between two ticks and be invisible to this window. That is a
  property of the sampling, not evidence of no downtime.
- The probe itself never restarted: the journal for the unit shows only the
  original `Started` line, and the unit's `ActiveEnterTimestamp` is still the
  window's start.

## 4. What is not verified, and what the closing record needs

- The window's **full** availability, p50/p95 and failure-interval list —
  pending the probe's exit and its summary.
- Whether any further failures occur in the remaining 7698 ticks.
- Whether any restart shorter than the 60-second interval happened between
  ticks during the observed span (the drill's two deployments are journaled;
  other, shorter events are not ruled out by a 60-second sampler).
- The probe's exit code, and the summary file's fields, once written.

**Closing procedure (from the window-start record's section 4):** after
`2026-12-29T01:33:26Z`, read the summary file and the complete JSONL, and
write the closing record from those readings. **Do not carry the partial
figures in this record forward as the window's figures** — they are readings
of 23.6% of the window, and the bytes they depend on (the rest of the log)
have not been observed yet.
