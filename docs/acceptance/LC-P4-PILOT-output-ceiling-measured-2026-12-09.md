# LC-P4-PILOT - the output ceiling, measured with real requests

**Ticket:** LC-P4-PILOT (G2-3, the provider's output ceiling).
**Date:** 2026-12-09.
**Tree:** `63c9f3b0` (`main`).
**Workspace:** `E:/labcairn-local/g2-3-2026-12-08/ws/` - outside the
repository.
**Status:** measured; **three real requests left the machine**, under the
owner's authorisation and on the owner's paid credential, given on
2026-12-09. No other request did.

**Why this exists.** The G2-3 record's §11 item 1 set `max_output_tokens:
6089` from the precedent's round A and said what it did not claim: *no
request has been sent under the new ceiling, so whether 6,089 is enough
for this endpoint is still the precedent's reading rather than a
measurement of this one.* This record is that measurement.

## What was done

Three paid attempts were made, one per configuration, over the same
opinion (`fb-2a4b3c673186b67f`) of the same version
(`ver-01a254a7-7634-7cc1-834c-e3f6df640351`), each with `max_requests=1`,
`retry_attempts=0`. Every attempt mints and grants its own approval; the
ledger holds **3 consumed approvals** for the three paid attempts (and
four more granted and unspent, minted by the diagnostics described below).

| attempt | run id | ceiling | read timeout | requests | outcome | duration | tokens |
|---|---|---|---:|---:|---|---:|---|
| A (instrument check) | `01a25965-e97a-7afa-9636-7486eaecd303` | 6,089 | 60 s | **0** | refused before sending (`approval_refused` / `task_scope_mismatch`) | 0.15 s | none |
| B | `01a25968-43e2-75e8-b69b-5da38203a6b5` | 6,089 | 60 s | 2 (1 real, 1 substitute) | real entry `failed` / `timeout` | 60.1 s | estimate 301 |
| C | `01a25969-e4a6-7986-8ee8-f1067ce88b5e` | 6,089 | 180 s | 2 (1 real, 1 substitute) | real entry `failed` / `provider_output_truncated` | 58.0 s | **measured 6,558**; run 6,699 |
| D | `01a2596b-5bb6-73f6-bb97-7328e9901629` | **16,384** | 300 s | **1 real** | **`answered`**, suggestion recorded | 87.5 s | estimate 356 (provider reported none) |

## What the attempts measured

- **6,089 is not enough for this endpoint and this opinion.** At 6,089
  the provider cut the answer (`finish_reason` length): attempt C recorded
  `provider_output_truncated`, and the spend that call cost — **6,558
  measured tokens** — is on its failed entry. That is the G2-3 §4 fix
  working on a paid call: the same refusal recorded `tokens_measured: 0`
  on 2026-12-08.
- **At 16,384 the same opinion completes.** Attempt D answered in 87.5 s
  and the loop recorded a real-model suggestion, the first one the pilot
  holds.
- **The read timeout is a ceiling of its own.** Attempt B spent a request
  and got no answer because the client stopped at 60 s — shorter than
  this endpoint's generation time at the raised ceiling. The timeout was
  raised to 180 s (attempt C) and 300 s (attempt D).
- **A successful call's usage is not always reported.** Attempt D's entry
  carries `tokens_measured: 0` and the run's figure is LabCairn's
  356-token estimate; the provider reported nothing on that response.
  That is the honest reading, and it is why the estimate and the measured
  part are named apart.

## The instrument defect attempt A found

Attempt A made **zero requests** and spent nothing: the driver passed the
task id as a plain `str`, and the ledger compares it with the row's
`TaskId`, which the model restores as a `UUID` — so the gate read
`task_scope_mismatch` and refused before anything left the machine. **The
same class of defect the G2-3 record §6 measured twice** on 2026-12-08 (a
`str` approval id, then a `str` task id). The driver now passes
`TaskId(UUID(...))`; attempt B is the first request that left.

## What the workspace now carries, and what changed

`providers.json` in the G2-3 workspace now carries
`"max_output_tokens": 16384` (was `6089`) and `"timeout_s": 300`
(was `60`). Both values are measurements of this run, not readings
carried forward: 16,384 is the smallest value tried that completed, and
300 s is the largest bound the attempts used.

## What this does not claim

- **Not that 16,384 is enough for every opinion.** One opinion was asked;
  the other four were skipped by the request budget.
- **Not that another endpoint needs the same number.** The ceiling is a
  property of this provider, this model and this prompt shape.
- **Not a measured cost for attempt D.** Its provider report carried no
  usage; the 356-token figure is LabCairn's estimate.
- **No request or answer prose is recorded here.** Ids, counts and
  durations only.
