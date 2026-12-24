# Three propositions: how each one will be verified

**Date:** 2026-12-17.
**Type:** a planning record.
**Tree:** `main` at `99b6ced3` plus this record's commit.
**Status:** plan only. This record measures nothing and closes no gate. It
turns three propositions the owner stated into measurable checks, cites the
evidence that already covers part of each, names the missing measurements, and
names the card that would produce each one.

## What counts as verified

The repository's rule applies here first: **a record is not evidence and a
claim is measured, not asserted.** For each proposition, "verified" means a
dated record carrying a number produced by a named instrument, against a
criterion fixed **before** the run, with the command, store and date that the
number came from, and a witness that fails when the measured property breaks.
A demonstration that shows the path is wired is not a measurement of the
proposition; the G5 end-to-end run is such a demonstration for proposition 1,
and this plan does not count it as more than it is.

The plan obeys the boundary the existing records obey: no manuscript text, no
rule statement text, no credential value and no material prose enters the
tree. Numbers, identifiers, counts and digests are quoted; the material stays
in the authorised area.

## Proposition 1 — the product helps a user complete a high-quality revision of a paper

### What "verified" would mean as a measurement

The measurement is a **blind, pre-registered revision trial** with four
quantities, each reported with its own denominator:

1. **Rubric rating.** Before any product output is seen, a written rubric fixes
   the dimensions (for example: whether each reviewer comment is addressed,
   correctness of the changed claims, absence of newly introduced factual or
   citation defects, consistency with the rest of the paper, and traceability
   of each edit to its reason). Two independent reviewers rate the before
   draft and the product-produced revision, blind to which arm each text
   belongs to, with disagreements sent to an arbiter. The reported number is
   the paired per-item rating difference with its sign test or interval, not a
   mean quoted alone.
2. **Comment coverage.** The fraction of the task's reviewer comments that a
   reviewer confirms addressed, measured against the fixed comment list rather
   than against the product's own summary.
3. **Regressions introduced.** The count of new factual, citation or
   consistency defects introduced by the revision, with the definition fixed in
   the rubric before the run. A revision that gains coverage by inventing
   citations fails this criterion.
4. **Cost and effort.** Provider requests, tokens and wall-clock time spent,
   read from the provider's usage report and the service log, and the
   reviewer's time to accept or reject the result.

The acceptance criterion is fixed in the trial's protocol before the run. A
representative form: the product arm's paired rating exceeds the baseline
arm's on the pre-registered primary dimension at the protocol's threshold,
comment coverage is at or above the protocol's floor, and no critical
regression is found. The criterion is part of the measurement, not something
chosen after the numbers are seen.

The trial runs on a real manuscript with real reviewer comments, through the
real model and the deployed service (or a named local release when the
deployment is not the subject), and its outputs stay outside the repository
under the blind-kit arrangement already built for LC-P2-14.

### Existing evidence that covers part of it

- **The evaluation machinery exists and is witnessed.**
  `tests/evaluation/` and `docs/acceptance/LC-P2-14-preparation.md` assemble
  blinded sheets, withhold the unblinding map, check for leaks and compute the
  paired sign tests. `docs/acceptance/LC-P2-14-rating-closeout.md` records that
  the kit is prepared and **no human rating has been collected and no
  evaluation claim is made**; `docs/acceptance/LC-P2-14-unseen-material.md`
  records that the first unseen paper is assembled but no arm has run.
- **The service can produce real-model suggestions on real material.**
  `docs/acceptance/hosted-deployment-g5-closed-2026-12-17.md` §7 records the
  first real-model suggestion run through the deployed service: two requests,
  two suggestions recorded, approvals spent on the pilot organization's
  adopted material. That proves the path works; it measures no revision
  quality and no reviewer rated anything.
- **The pilot material is in the hosted store.**
  `docs/acceptance/hosted-deployment-g6-adopted-2026-12-17.md` records the
  adopted organization with 197 sources, 76,577 `source_texts` and 10 paper
  projects, which is the corpus a trial can draw from.

### What is still missing

- **No measured demonstration at all.** No reviewer has rated a real revision
  the product produced.
- **No rubric**, no pre-registered acceptance criterion, and no before/after
  pair selected and frozen before the run.
- **No arm comparison** run with real model output, so the LC-P2-14 hypothesis
  has never been tested on real material (the unseen-material record's 60 calls
  were stubs and spent zero money).
- The fixes that a trial would depend on are not all deployed yet: the G5
  record says the usage-adjustment fix lands on the next release, and the G6
  record says its source-root fix is not yet on the server.

### The card that would produce the measurement

**Card P1 — Revision quality trial (measurement card).** It freezes one paper
with reviewer comments, writes the rubric and acceptance criterion, runs the
pre-registered arms with the product through the real model, collects blind
ratings, and publishes one dated record carrying the four quantities above and
the instrument that produced each. Its own witness is that a deliberately
degraded arm (for example, a draft with an invented citation) fails the
regression criterion.

## Proposition 2 — supervisor experience is distilled into reusable rules and reused correctly on new tasks

### What "verified" would mean as a measurement

The measurement is a **rule-reuse ablation on held-out tasks**, with the rule
identified by id, kind and state only (never by its statement):

1. **The rule came from a different task.** Choose one confirmed rule with a
   provenance row naming a source from corpus A. Choose a new task whose
   material and comments come from a different corpus or project B that did
   not contribute to that rule.
2. **The rule changes the output when present.** Run the product on task B
   twice under identical settings except the presence of that rule (memory
   enabled with the rule versus disabled or the rule withheld). Compare the
   outputs on the rule-relevant property using the same blind-rating and
   pre-registered criterion machinery as proposition 1. The measured quantity
   is the paired difference in the property, plus whether the rule's check
   fired on an occurrence the rule should catch.
3. **Correct reuse, not merely use.** Report both directions: true
   application (the rule fired where its condition held and the blind rating
   moved as its standard requires) and false application (the rule fired or
   influenced output where its condition did not hold). Correct reuse requires
   the first to rise and the second to stay at or below the protocol's ceiling.
4. **Provenance is visible in the product's own record.** The suggestion or
   revision record names the rule id it used, so the effect can be read from
   the store rather than inferred from the text.

### Existing evidence that covers part of it

- **Rules exist with provenance rows.**
  `docs/acceptance/rule-memory-and-skills-provenance-2026-12-07.md` measures
  the live store at `E:/labcairn-local/pilot-ws/labcairn.db`: 25 distinct
  rules, all confirmed, 25 of 25 with a source row naming an issue or revision
  key; source families corpus-1 (8), corpus-2 (8) and revision-distilled (9).
  The record carries the re-measurement command, and the count is a reading
  from a named store and day, not a constant.
- **The distillation path has records and witnesses.** The pilot records
  (`docs/acceptance/LC-P2-11-revision-distillation.md`,
  `docs/acceptance/LC-P2-11-pilot-4-distillation.md`) document how rules were
  drawn from tracked changes and comments; the hosted extraction and
  suggestion seams are recorded in `docs/acceptance/hosted-claim-extraction-seam-2026-12-14.md`
  and G5 §7.
- **The memory is loaded for hosted work** through the organization store and
  the request-context seam recorded in `docs/acceptance/hosted-alignment-2026-12-12.md`.

### What is still missing

- **No measured reuse.** Nothing shows a rule distilled from one task
  changing the product's output on a different task. Provenance says where each
  rule came from; it says nothing about whether the rule is applied or applied
  correctly later.
- **No held-out reuse task** is frozen with a pre-registered rule-relevant
  property.
- **No false-application measurement.** The counterexample and check tables
  exist in the schema; no record measures how often a rule fires outside its
  condition on a new task.
- **No record that the product's output cites the rule id it used** in a form
  a measurement can read from the store.

### The card that would produce the measurement

**Card P2 — Rule-reuse ablation (measurement card).** It selects one confirmed
rule, freezes a held-out task from a different corpus, runs the with-rule and
without-rule arms under the blind-rating machinery, measures true application,
false application and the paired rating difference, and records the counts,
the store reading date and the rule id only. Its witness is that withholding
the rule must change the measured property in the expected direction when the
rule truly applies.

## Proposition 3 — the product works stably and securely in a real multi-user cloud environment

### What "verified" would mean as a measurement

Two measurements, kept separate because a secure system can be unstable and a
stable one insecure:

1. **Security under multi-tenancy.** A **second organization** on the live
   deployment with its own material and its own policy, and a cross-tenant
   probe set that attempts reads, writes, policy changes, task selection and
   artifact access across the boundary from both directions. The reported
   numbers are the count of probes refused as designed and the count that
   crossed the boundary; the latter must be zero. The threat model's claimed
   boundaries are re-checked against the deployed release, not against an older
   tree.
2. **Stability under real concurrent use and recovery.** A **fixed load
   window** with named concurrent signed-in users across the two organizations,
   including suggestion and extraction requests and a restart of the service
   during the window. The reported numbers are: request success rate and error
   breakdown, p50/p95 latency, restart downtime until `/health` is 200 again,
   post-restart data integrity (`integrity_check` and row counts against the
   pre-restart snapshot), whether any in-flight request was silently lost or
   corrupted, and measured uptime over the window from the probe log rather
   than from an operator's recollection. A separate recovery drill under load
   measures restore time from the latest daily backup and the data loss window
   between backup and failure.

Security evidence and stability evidence are both needed; neither number is
allowed to stand in for the other.

### Existing evidence that covers part of it

- **Deployment exists and was executed with owner authorisation.**
  `docs/acceptance/hosted-deployment-stage-0-to-6-2026-12-16.md` records the
  live service on the shared ECS: domain, TLS, systemd service, health check,
  side-by-side release directories and a rollback pointer.
  `docs/acceptance/hosted-deployment-g5-closed-2026-12-17.md` records the model
  registry, authorised provider grants, a stored capability probe and one
  real-model suggestion run (2 requests, 2 suggestions).
  `docs/acceptance/hosted-deployment-g6-adopted-2026-12-17.md` records the
  pilot organization's adopted store (197 sources, 76,577 `source_texts`,
  10 paper projects) and a defect fixed on the way.
- **Tenancy separation has witnesses in the tree.**
  `tests/test_hosted_isolation.py`, `tests/test_hosted_stores.py`,
  `tests/test_hosted_migration.py` and `tests/test_threat_model.py` watch the
  document-level boundary drawn in `docs/THREAT-MODEL.md` — per-organization
  store resolution, request context, no organization id from request
  parameters, and capability-gated reads. The per-organization policy defect
  found on the live deployment is recorded and fixed in
  `docs/acceptance/hosted-policy-per-organization-2026-12-17.md`, and the
  source-root defect in `docs/acceptance/hosted-deployment-g6-adopted-2026-12-17.md`
  §4.
- **Backup and restore have a dated drill.**
  `docs/acceptance/hosted-backup-restore-drill-2026-12-16.md` records the daily
  backup corrected, private, integrity-checked and restore-drilled to a
  temporary directory with table counts and digests compared.
  `docs/acceptance/hosted-same-host-backup-decision-2026-12-17.md` records the
  owner's acceptance of same-host redundancy for the initial trial and names
  the risk; `docs/acceptance/hosted-deployment-g3-offsite-2026-12-17.md`
  records that the offsite copy remains blocked on an owner-supplied target.

### What is still missing

- **No second organization.** The deployment has one organization (`pilot`);
  no cross-tenant probe has been run against the live service because there
  is no second tenant to probe from.
- **No concurrent users.** Every run recorded so far is a single driver or
  operator session; no load window with simultaneous signed-in users exists.
- **No restart or recovery drill under load.** The restore drill ran against
  a quiescent snapshot, not while requests were in flight, and no record
  measures restart downtime or in-flight request outcome.
- **No measured uptime.** No probe log, error rate or latency series exists;
  availability is asserted by the deployment record, not measured over time.
- **The latest fixes are not yet deployed.** The G6 record says the source-root
  fix is not on the server, and the G5 record says the usage fix waits for the
  next release; a measurement against the live service must name the release
  it ran on.
- **Backup coverage is same-host by decision**, so a host loss is not covered
  by the current arrangement; the stability claim therefore covers process and
  data recovery on the host, not host failure, until an offsite target exists.

### The cards that would produce the measurements

**Card P3a — Second-organization isolation probe (measurement card).** It
creates a second organization with synthetic material and its own policy,
deploys the pending fixes as a named release, runs the cross-tenant probe set
in both directions, and records the refusal and crossing counts together with
the release and date. Its witness is a probe that must cross a boundary when
the tenant binding is deliberately weakened.

**Card P3b — Concurrent load and restart drill (measurement card).** It runs
a fixed multi-user load window across both organizations with a service
restart and in-flight requests, then a backup restore under load, and records
success rate, latency, downtime, post-restart integrity, restore time and the
measured uptime over the window from the probe log.

**Card P3c — Uptime and failure observation window (measurement card).** It
runs a scheduled health and error probe across a named window (for example
seven days) and publishes the measured availability, error breakdown and any
incident with its start and end times, replacing any assertion of stability
with a reading. It can begin before P3b and run through it.

## Summary

| Proposition | Measured quantity | Existing coverage | Missing | Card |
|---|---|---|---|---|
| 1. Helps complete a high-quality revision | Pre-registered blind rubric difference, comment coverage, introduced regressions, cost and time | Blind-rating machinery; real-model suggestion run; adopted material | No reviewer rating, no rubric, no criterion, no real arm run | P1 |
| 2. Distils and correctly reuses rules | Paired with-rule versus without-rule difference on a held-out task; true and false application counts | 25 confirmed rules with 25 provenance rows in a named store; distillation records | No measured reuse on a different task; no held-out task; no false-application count | P2 |
| 3. Stable and secure multi-user cloud service | Cross-tenant boundary crossings (must be zero); success rate, latency, downtime, post-restart integrity, restore time and measured uptime | Deployment, single real-model run, tenancy witnesses, policy and source-root fixes, restore drill | No second organization, no concurrency, no restart under load, no uptime series, pending fixes undeployed | P3a, P3b, P3c |

No proposition is verified by this record. Each row's card produces the
measurement; the measurement's dated record is what closes the proposition.

## Dated pointer — 2026-12-21

The table above is the reading of 2026-12-17 and is kept as written. Four of its
claims have since been overtaken by measurement, and this section says which
moved. Nothing here closes a proposition.

**Row 1, "no rubric, no criterion" — overtaken.** The P1 protocol was written and
frozen before any product output exists: `p1-revision-trial-protocol-2026-12-18.md`
names the five rubric dimensions with comment coverage as the pre-registered
primary, the three-part acceptance criterion, the degraded-arm witness and the
four void conditions. What row 1 still correctly calls missing is the reviewer
rating and the arm run.

**Row 1, the trial's first product run — measured, and it found a seam defect.**
The run on 2026-12-18 handed off both accepted suggestions rather than applying
them, and `p1-revision-trial-page-break-defect-2026-12-18.md` records the cause:
`run_is_plain` rejected any run carrying Word's `w:lastRenderedPageBreak`, so a
paginated real manuscript was largely uneditable. Re-measured after the fix on the
same bytes, paragraph 16 assembles 508 characters against the accepted view's 508,
and the count of paragraphs whose seam text differs from the accepted view falls
from 19 to 4 — the remaining four hold `w:tab`, which the seam does not emit.
The fix is not yet on the server, so the arm has not been re-run.

**Row 2, "25 provenance rows" — a count this record compressed wrongly.** Measured
read-only on 2026-12-21 against `E:/labcairn-local/pilot-ws/labcairn.db`: the
`guidance_rules` table holds **27** rows across **25** distinct rule ids (25 rules
confirmed at their latest version, 2 older rows disputed), and
`guidance_rule_sources` holds **67** rows covering all 25 ids. The 2026-12-07
provenance record said "25 of 25 rules have a source row", which is a count of
*rules covered*; this document re-wrote that as "25 provenance rows", which is a
count of *rows* and is wrong by 42. The rule holds; the number in the table did not.

**Row 2, whether an ablation is possible at all — settled, and narrower than
assumed.** `rule-reuse-ablation-mechanism-2026-12-21.md` finds that a rule's
statement does reach a model's prompt, through the role loop's `rule_id`, so the
ablation needs no mechanism built first. But that record's open question — whether
the *record* names the rule — was measured closed the same day and the answer is
no: on a successful role run no store row carries the rule id. `_asked_for_request`
does put it in its mapping, but its only caller is the refusal recorder, and the
approval row stores a 64-character digest of the arguments rather than the
arguments. So this plan's fourth requirement for proposition 2, that the effect be
"read from the store rather than inferred from the text", is **not met today**, and
proposition 2 needs a persistence card before its ablation can report what it
requires.

**Row 3, "pending fixes undeployed" — partly overtaken.** The deployment was read
on 2026-12-21: the service runs release `6a98990e` and answers 200 on `/health`.
That release carries the source-root binding, the per-organization policy file and
the usage-reporting fix, so those three are no longer pending. What remains
undeployed is the seam fix above and the two default-policy capabilities
(`source.read` for the import, `artifact.write` for the publication), neither of
which has been merged.

Keep the two halves of that separate, because they are different facts. The
pilot organization's own `policy.json` was read on 2026-12-21 and already carries
`source.read` and a `revisions/**` allowance for `artifact.write` and `fs.read` —
those were written into that one organization's file by hand. So the round works on
the deployed service while the product's default still refuses it: the gap is not
a live outage, it is that a *second* workspace created from the default would
still hit it, which is precisely what proposition 3's second-organization probe is
meant to exercise. Row 3's other gaps stand unchanged: no second organization, no
concurrency, no restart under load, no uptime series.

## Dated pointer - 2026-12-24

The table above and the 2026-12-21 pointer are kept as written. All three
cards have now run; each outcome is a dated record, and proposition 1 and
proposition 2 were **not accepted**. Nothing here rewrites the earlier table.

- **Proposition 1 - not accepted.** `p1-blind-ratings-closeout-2026-12-24.md`
  reports the five blind sheets of kit `p1-kit-2026-12-22`: the degraded-arm
  witness held, criteria 2 and 3 held, but criterion 1 failed (four ordinal
  dimensions 2-0 toward product, not significant at `MIN_PAIRS=10`).
- **Proposition 2 - not accepted.** `p2-rule-reuse-ablation-rerun-2026-12-24.md`
  reports the settled v2 rerun of 56 cards (v1 was void at its W2 witness,
  recorded in `p2-rule-reuse-ablation-run-2026-12-23.md`): all three witnesses
  passed, C1 failed (28/28 ties), C2 held (0 vs 0), C3 held (9/9), C4 failed
  (13/14 out-of-condition misapplications). The rule block makes cards follow
  the rule but does not gate it on condition.
- **Proposition 3 - measured, with the uptime window closed early.** The
  cross-tenant probe (`tenant-probe-live-run-2026-12-22.md`) ran 14 of 16
  planned probes with 14 refusals, 0 crossings and 0 unexpected outcomes; the
  load and restart drill (`load-restart-drill-2026-12-22.md`) measured
  0.7636 success over 300 s, p50 67.253 ms, p95 253.833 ms and a 66.28 s
  restart outage traced to a `TIME_WAIT` bind refusal, fixed and witnessed in
  `src/labcairn/cli/commands.py`. The event stream's SQLite write-lock
  failure found in the authenticated re-walk was fixed and re-checked on the
  deployed release (`event-stream-live-recheck-2026-12-23.md` and
  `event-stream-edge-items-2026-12-24.md`). At the owner's decision on
  2026-12-24, the seven-day uptime window was stopped early at
  `2026-12-24T08:26:35Z` after 3294 of 10080 ticks; the log-derived closeout
  (`uptime-window-closeout-2026-12-24.md`) reports 3293/3294 successful ticks
  (99.970%), p50 26.231 ms, p95 40.339 ms and one failed tick (the 502 inside
  the P3b restart drill). **No seven-day availability is claimed.** The backup
  arrangement is a dedicated same-host partition, not offsite
  (`hosted-backup-dedicated-partition-2026-12-24.md`), so host loss remains
  uncovered.
