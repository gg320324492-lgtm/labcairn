# P4-G3 — the multi-source exercises run on the material the library holds

**Ticket:** LC-P4-MS (Phase 4 multi-source learning), the G3-1..G3-4
evidence slots.
**Date:** 2026-12-08.
**Tree:** `f4788996` (`main`), Windows 11 Pro, the project's `.venv`.
**Status:** local evidence only. No push, no pull request, no CI run. No
material left the machine; no model request was made.

**What this record is.** The work order
([`LC-P4-MS-work-order.md`](../plans/LC-P4-MS-work-order.md) §5) says which
exercise fills each G3 slot. This record runs them against the material
the library actually holds, and reports what each slot now has and what it
still lacks. It does not rewrite the skeleton's verdicts; it gives each a
dated pointer.

## 1. The two stores, and why there are two

| Store | What it is | Why |
|---|---|---|
| `E:/labcairn-local/pilot-g1-rewalk-2026-12-08/ws/` | the 2026-12-08 re-walk's workspace: one project, one round, 14 opinions | G3-1's trajectory exercise needs a round whose comments are in the chain, and this one is already walked |
| a scratch copy of `E:/labcairn-local/pilot-ws/` | the pilot store, 10 projects, 2,949 trajectory rows, 27 rule rows | G3-2..G3-4 need the rule memory, which lives only here |

**The scratch copy exists so the pilot store is not written to.** Publishing
a rule changes `shared_scope`, and the pilot store is the owner's measured
record. The copy was taken with `cp`, the exercises ran against it, and the
pilot store's own rows were not touched.

## 2. G3-1 — the source kinds are retrievable by source

### 2.1 Paper trajectory — exercised

`POST /trajectory/ingest` on the re-walk project returned **201**:
14 entries indexed, 14 comment entries, 0 edit entries, 1 skipped version
(the version whose material the policy denies, reported rather than
disclosed).

`GET /trajectory/search?q=method&project_id=…` returned **200** with one
hit, and the hit carries its provenance:

| field | value |
|---|---|
| `version_id` | `ver-g11-rewalk-2026-12-08` |
| `source_locator` | `paragraph:15:start:264:end:268` |
| `anchor_paragraph` | present |
| `feedback_id` | present |

Queries `data` and `figure` returned 0 hits. **That is a fact about the
round, not a failure**: the 14 comments are the advisor's words on one
draft, and two of the three probe words do not occur in them.

### 2.2 PPT deck — exercised

The library's one deck (`corpus-2-recycling-4404737/experimental-plan/`,
12,509,531 B) was placed in the workspace through the product's own import
bridge (`shell/src/manuscript-import.mjs`, `importSelectedFiles`), then
ingested:

| measurement | value |
|---|---|
| `POST /ppt/ingest` | **201** |
| source sha256 | `982b4ccf5e84b4bddca7f56afb408311f09627e3d2f053bb05e634c6d45da282` |
| objects indexed | **780** — 696 body, 84 image, 0 title, 0 notes, 0 table |
| limitations recorded | 0 |

Searches returned hits addressed to their own slide and object:

| query | hits | first hit |
|---|---:|---|
| `Ultrasonic` | 1 | slide 398, `body`, position 1 |
| `Lithium` | 1 | slide 176, `body`, position 1 |
| `MXENE` | 3 | slide 2, `body`, position 3 |

Every hit carries the deck's sha256, so the hit points at the file it was
read from.

**What the deck does not carry, and the ingest said so by counting zero.**
No title objects, no speaker notes, no tables — this deck is a figure
library (84 images), not a slide deck with a script. §8.3's four kinds are
therefore exercised for two of four, and the two that are missing are
missing from the material, not from the reader.

### 2.3 Meeting text — not exercised, and the reason is the material

**The library holds no meeting text and no transcript.** A search of
`E:/labcairn-local/materials-library/` for meeting, transcript and the
Chinese words for a meeting record returns nothing; its 230 files are 193
`.docx`, 34 `.pdf`, one `.pptx` and data packages. The work order's §5.3
exercise needs "a transcript or organised-text file", and none exists to
name.

**So G3-1 is two of three.** The two kinds the material supports are
exercised end to end with provenance; the third has no source to exercise.
A slot filled two-thirds is not filled, and this record does not call it
one.

## 3. G3-2 — raw material to guidance rule is traceable

The walk is one join, and the join is the evidence. Take a confirmed rule,
read its source rows, and resolve each `issue_key` against the trajectory
index:

| step | value |
|---|---|
| rule | `rule-62155e133c4b6fed`, state `confirmed` |
| its first source | `iss-v03-copy-chinese-draft-185` |
| resolves to project | `proj-pilot-1` |
| resolves to version | `ver-pilot-v03-copy` |
| resolves to locator | `paragraph:85:start:142:end:229` |
| source sha256 | `dd7e1aaa6f6c1499…` |

**How far the link reaches across the memory.** 63 distinct issue keys are
named by rule sources; **32 of them appear in the trajectory index**, so
those rules can be walked from the rule back to the sentence that taught
them. The other 31 are `rv-*` keys minted from revision acts, which the
trajectory index does not carry as comment entries — a limit of the index,
recorded here rather than papered over.

## 4. G3-3 — advisor-confirmed rules are callable by other projects

A rule was published to the group and then read from **each** project's
context:

| project | usable rules | published rule present |
|---|---:|---|
| `proj-pilot-1` | 2 | **yes** |
| `proj-pilot-2` | 1 | **yes** |
| `proj-pilot-3` | 2 | **yes** |
| `proj-pilot-4` | 8 | **yes** |

The published rule is `rule-1fcc9d1a2573d7b0`, `shared_scope = group`,
`published_by = pilot-mentor`.

### 4.1 A publication that succeeds and does not serve, and why that is right

The first rule this exercise published was `rule-62155e133c4b6fed`. The
write returned **200** and moved `shared_scope` to `group` — and the rule
then appeared in **no** project's usable list.

That is the layer's documented behaviour, not a defect:
`serving_sources` (`src/labcairn/guidance/retrieval.py:339`) serves a
confirmed rule only on sources that carry a judgement saying the change
answered the comment, and this rule's three sources carry none. Publishing
shares a rule that stands; it does not make one stand
(`src/labcairn/application/guidance.py:346`).

**Recorded because it is the kind of result that reads like a bug.** A
later reader who publishes a rule and sees nothing served should check the
sources' judgements before suspecting the sharing.

## 5. G3-4 — an unconfirmed rule cannot be published

**Witnessed, and witnessed only in the test suite.** Three cases hold the
refusal by name:

| case | what it refuses |
|---|---|
| `tests/test_rule_sharing.py:328` | a candidate |
| `tests/test_rule_sharing.py:350` | a disputed rule |
| `tests/test_rule_sharing.py:366` | a withdrawn rule |

Each asserts `ApplicationRefusal.GUIDANCE_PUBLISH_NOT_CONFIRMED`.

**The live store could not show it.** Its 27 rule rows are 25 confirmed
and 2 disputed, and **both disputed rows are version 1 of rules whose
latest version is confirmed** — so the newest version of every rule in the
store is confirmed, and there is no rule to aim a refusal at. The
published-rule read in §4 is the same fact seen from the other side: the
rule I first took for disputed (`rule-1fcc9d1a2573d7b0`) publishes,
because its version 2 is confirmed and the door reads the latest version.

**No surface proposes a rule.** `propose_rule` is called from one place
(`src/labcairn/application/trajectory.py:735`), and the CLI's `guidance`
group offers `rule-confirm` only; the API has confirm, publish and retract
and no propose. So a candidate cannot be created through the product to
aim the refusal at, which is why the live arm is missing.

## 6. What each slot now says

| slot | before | now | what is missing |
|---|---|---|---|
| G3-1 | UNKNOWN — no indexed source | **two of three kinds exercised** with provenance | meeting text: the library holds none |
| G3-2 | UNKNOWN | **walked** on one rule; 32 of 63 source keys resolve into the index | the 31 `rv-*` keys the index does not carry |
| G3-3 | UNKNOWN | **walked** — the published rule is served to all four projects | — |
| G3-4 | UNKNOWN | **witnessed in the suite**; not measurable live | a store holding a candidate, and a surface that makes one |

**G3-1 does not close, and the reason is not the product.** The route, the
index, the ingest and the provenance all work; one of the three source
kinds has no material to be read from. A slot that needs three sources and
has two is two-thirds measured, and calling it filled would be the record
lying about the measurement.

## 7. How to re-run

Read-only except for the scratch copy:

```
# the trajectory exercise, on the re-walk workspace
labcairn --workspace E:/labcairn-local/pilot-g1-rewalk-2026-12-08/ws serve --port 8032
POST /trajectory/ingest  {"project_id": "proj-g11-rewalk-2026-12-08"}
GET  /trajectory/search?q=method&project_id=proj-g11-rewalk-2026-12-08

# the deck exercise, after the bridge places the file
node <driver> shell/src/manuscript-import.mjs <workspace> <deck path>
POST /ppt/ingest  {"project_id": "...", "root_id": "source:0", "resource_key": "<deck name>"}
GET  /ppt/search?q=Ultrasonic&project_id=...

# the rule exercises, on a copy of the pilot store
cp E:/labcairn-local/pilot-ws/labcairn.db <scratch>/labcairn.db
POST /guidance/rules/<id>/publish  {"user_id": "pilot-mentor"}
GET  /guidance/usable?project_id=proj-pilot-2&limit=200
```

The scratch drivers and the HTTP responses live under the local run area,
outside the repository. This record carries ids, digests, counts and
locators — no material sentence and no rule statement.

**What this record does not do.** It does not ingest meeting material
(there is none), does not create a candidate (no surface makes one), and
does not re-measure the rule memory's counts, which the inventory
`rule-memory-and-skills-provenance-2026-12-07.md` owns.
