# P4-G2 — the re-walk round's trace, walked by id

**Ticket:** LC-P4-PILOT, the G2-1 and G2-2 evidence slots.
**Date:** 2026-12-08.
**Tree:** `f4788996` (`main`), Windows 11 Pro, the project's `.venv`.
**Round:** the 2026-12-08 re-walk's workspace,
`E:/labcairn-local/pilot-g1-rewalk-2026-12-08/ws/`, project
`proj-g11-rewalk-2026-12-08`.
**Status:** local evidence only. No push, no pull request, no CI run. No
material left the machine; the suggestion run was the local substitute.

**What this record is.** The runbook's step 11 asks for a trace walk: from
the input version to the output version, through the opinions and
decisions, to the four deliverables — every link resolved by id, and a
gap named rather than papered over. The re-walk record
([`LC-P4-PILOT-G1-1-rewalk-2026-12-08.md`](LC-P4-PILOT-G1-1-rewalk-2026-12-08.md))
measured the path but did not walk the trace. This record does.

## 1. How the walk was made

Read-only, against the round's own store and the files the round wrote:

```
sqlite3 (read-only)  E:/labcairn-local/pilot-g1-rewalk-2026-12-08/ws/labcairn.db
json                 …/ws/output/<task>/revisions/<receipt>/binding-dossier.json
json                 …/checks/deliverables.json
```

Fourteen links were asked. Each is a question with one right answer, and
the answer is an id, a digest or a count — never a sentence.

## 2. The links, and what each answered

| # | link | answer |
|---:|---|---|
| 1 | project → input version | `ver-g11-rewalk-2026-12-08` |
| 2 | project → output version | `pv-01a25190-bd2c-73` |
| 3 | input → output edge, accepted | `ve-01a25190-bd2d-7c`, accepted by `pilot-student-operator` |
| 4 | every opinion has a decision | **14 opinions, 14 decisions** |
| 5 | every suggestion names a real opinion | **14 suggestions, 0 orphans** |
| 6 | dossier binds the task | `01a2518f-5739-7d40-b4ae-649c54e01980` |
| 7 | dossier binds the input version | `ver-g11-rewalk-2026-12-08` |
| 8 | dossier binds the output version | `pv-01a25190-bd2c-73` |
| 9 | dossier binds the edge | `ve-01a25190-bd2d-7c` |
| 10 | marked receipt → digest | `01a25190-bbd7-7a5f-a86d-1b04175e470e`, `24b273c661f92448…` |
| 11 | clean receipt → digest | `01a25190-bc9c-71ce-9509-00a40582b78f`, `6943b98e679cfe62…` |
| 12 | dossier artifact is registered | `01a25190-bd42-7292-88a7-1345fee17728` |
| 13 | the export names four kinds | `marked`, `clean`, `response_table`, `quality_report` |
| 14 | every applied edit has a response link | **2 responses** |

**Gaps: 0 of 14.**

## 3. The four deliverables, and how each is bound

The dossier binds the task, both versions and the edge. The two drafts are
bound twice over: the dossier carries their receipt ids and their
digests, and each receipt's artifact row carries the same digest.

| kind | bytes | sha256 | how it is bound |
|---|---:|---|---|
| marked | 12,433,751 | `24b273c661f9244810114bb84a8e0a908be71561ab648a0cb818ed8a2f3d05b5` | dossier `marked_receipt_id` + `marked_sha256`, equal to the receipt's artifact row |
| clean | 12,433,157 | `6943b98e679cfe6239ca9dee3a4f774e77d23f0275e403fe5a266a5c8546427c` | dossier `clean_receipt_id` + `clean_sha256`, equal to the receipt's artifact row |
| response_table | 2,930 | `9ac947b5da8129cf123f9db166ef9dcf8262a26ba2159b3296203c2ccdf86392` | the export's own answer; recomputed from the exported bytes |
| quality_report | 2,526 | `667f657ec3b336d0e220d9af54b9c01d87e1bf36b698d430967f0a46b374ec0b` | the export's own answer; recomputed from the exported bytes |

The marked and clean digests also equal the preview's, which is the apply
gate's own check.

## 4. What the walk does not cover, and what that costs

**The issue record is empty.** `pilot_issues` holds **0 rows** for this
round, and the runbook's step 11 lists "and every issue" among the things
the trace resolves. An empty table is not a gap in the trace — nothing was
reported, so nothing is unlinked — but it means **the issue leg of G2-1 is
not exercised**. A round that hits no issue cannot show that an issue
would bind to its step, version and feedback.

**Two of four accepted edits were handed over, not applied.** The trace
resolves the two that landed; the two handovers carry a reason
(`text_not_located`) and a person's next step, and they are in the
dossier's `handovers` list rather than in the response links. That is the
seam's stated boundary, recorded in the re-walk record, and it does not
break a link — but a reader counting "applied" will see 2 where 4 were
accepted.

**The suggestion run was the substitute.** G2-3 asks for a real model's
run, and this round's `author` is `substitute-model`. The trace is
complete either way; what it cannot say is what a real model's suggestions
would have looked like.

## 5. What each slot now says

| slot | condition | now |
|---|---|---|
| G2-1 | the runbook's steps 1–10 completed on the pilot paper, ids recorded, step 11's trace resolves every link | **the trace resolves 14 of 14**; the round's paper is the corpus-1 draft, not the signed pilot copy (§6); the issue leg is unexercised because no issue was reported |
| G2-2 | four deliverables with digests equal to the manifest's binding, and the dossier's task/input/output ids | **met** — four kinds, both drafts digest-bound twice over, the dossier binding the task and both versions |

**G2-2 is met on this round.** G2-1's trace is met, and its remaining
doubt is about *which paper* — the round read
`corpus-1-mn-bubbles/versions-chinese/v08-chinese-draft.docx`, while the
signed desensitised copy is a different file with a different digest
(§6).

## 6. The material question, stated exactly

The re-walk imported the corpus-1 draft at
`bc41e3c21a085bb0b87a3a4b25a32e2e442da28d5dedce0f9036b5a335480e52`
(12,437,576 B). The signed desensitisation checklist applies to
`04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d`
(8,805,237 B), and the registered derivative beside the pilot run
(`E:/labcairn-local/pilot-g1-2026-12-07/`) is
`839e814161a94a6fca140bc9fa7f49abbc9f46b0cc05bcd3a949ca945322345a`
(8,806,015 B).

**Three digests, three files, and the signature covers the first.**
So the trace above is a trace of *a real paper the owner supplied*, and
not of *the signed copy*. Whether that distinction blocks G2-1 is a
judgement the skeleton's wording asks for — "a real desensitised paper" —
and this record does not make it. What it does is name the three digests
so that whoever makes the judgement has them.

## 7. How to re-run

```
.venv/Scripts/labcairn.exe --workspace E:/labcairn-local/pilot-g1-rewalk-2026-12-08/ws serve --port 8032
# then read the store and the dossier as §1 lists; the walk prints one line per link
```

The walk's driver and the store are under the local run area, outside the
repository. This record carries ids, digests and counts only.

**What this record does not do.** It does not claim G2-1 PASS on the
signed copy, does not exercise the issue leg, and does not re-run the
round.
