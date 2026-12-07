# LC-P4-MS — multi-source learning work order

**Ticket:** LC-P4-MS (Phase 4, P4-MS multi-source learning)
**Status:** `OPEN — the service surface and its witnesses exist and are
green; the four G3 slots stay PENDING until the pilot-era material is
ingested and the exercises below are run against it. No audio processing
in the first version.`
**Source plan:** [`PHASE_4-execution-plan.md`](PHASE_4-execution-plan.md)
§8 (the multi-source line), §11 (P4-G3's four conditions).
**Evidence slots:** [`../acceptance/P4-G1-G4-record-skeleton.md`](../acceptance/P4-G1-G4-record-skeleton.md)
§P4-G3, rows G3-1 through G3-4.
**Related records:** the 2026-12-06 capability recheck,
`docs/acceptance/P4-G1-G4-system-capability-recheck-2026-12-06.json`,
which read all four G3 rows as UNKNOWN because the measured workspace
held no indexed source, not because a route was missing.

## 1. Why this work order exists

The multi-source service surface and the five learning views already
exist, and their witnesses are green. What was missing was the work
order that says **what fills each G3 slot** and **in which order the
material enters**. The 2026-12-06 recheck found the workspace holding
zero ledger sources and no bound material, so the searches answered with
no hit and the slots could not be filled. That is an evidence gap, not a
code gap; this ticket names the evidence.

**What this ticket does not do.** It does not add routes, change the
permission model, or restate plan §8. It is the sequence, the exercises
and the closing conditions, so a later session runs them rather than
re-discovering them.

## 2. The surface that already exists

### 2.1 Service routes

All routes live in [`../../src/labcairn/api/routes.py`](../../src/labcairn/api/routes.py)
and answer under the existing session-token guard.

| Route | What it does | Evidence it returns |
|---|---|---|
| `POST /trajectory/ingest` | Indexes one paper project's revision trajectory; the body names only `project_id` and `ingested_at`, and the facts come from the review chain through the `source.inventory` gate | Counts indexed, and `skipped_versions` for versions the policy denied |
| `GET /trajectory/search?q=…&project_id=…` | Searches the trajectory index | Hits carrying the source version, the locator within it and the content hash (routes.py:1834) |
| `POST /ppt/ingest` | Indexes one deck; the body names `project_id`, `root_id`, `resource_key`, and the bytes come from the workspace through the `source.read` gate | Slide, object and limitation counts |
| `GET /ppt/search?q=…&project_id=…` | Searches the deck index | Hits carrying the text, the 1-based slide number, the object position and kind, the locator and the source fingerprint (routes.py:1857) |
| `POST /meeting/ingest` | Indexes one meeting-text file; same addressing shape as the deck ingest | Entry counts and `limitations_recorded` |
| `GET /meeting/search?q=…&project_id=…` | Searches the meeting-text index | Hits carrying the text, the record's shape and index, the container timestamp where it has one, the locator and the source fingerprint (routes.py:1905) |
| `GET /guidance/rules`, `GET /guidance/rules/{id}` | Reads rules and their versions, including each rule's named sources | The rule record and its source ids |
| `POST /guidance/rules/{id}/confirm` | The advisor's confirmation | The confirmed rule |
| `POST /guidance/rules/{id}/publish` | Shares a confirmed rule to the group | The published rule; a candidate, a disputed rule, a withdrawn rule and the proposer's own rule are refused |
| `POST /guidance/rules/{id}/retract` | Withdraws the sharing, not the rule | The rule with the sharing withdrawn |
| `GET /guidance/usable?project_id=…` | The rules a card may cite: confirmed, still standing, in scope | Confirmed rules only; a candidate is never served (routes.py:1807) |

**The two addressing shapes are deliberate.** A trajectory's source is
the review chain, so the trajectory ingest takes a project and reads the
chain's own facts; a deck or a meeting text is a supplied file, so those
ingests name a workspace address and read through the permission gate.
A later session should not add a file-upload shape to the trajectory
ingest: the chain is the source.

### 2.2 The five learning views

[`../../web/src/app/router.ts`](../../web/src/app/router.ts) declares
`LEARNING_VIEWS = ['trajectory', 'search', 'guidance', 'issues',
'proposals']` (router.ts:55) and gives each its own address under
`#/learning/`. The multi-source workspace draws them as tabs
(`web/src/app/MultiSourceWorkspace.tsx`). The search view drives the
three search reads together (`web/src/views/MultiSourceSearchView.tsx`),
and the guidance view draws only what `/guidance/usable` answers with
(`web/src/views/GuidanceView.tsx`).

The views are the human face of the same evidence; they do not add a
source kind. A slot closes when the service exercise returns the right
provenance, whether or not the view was opened.

### 2.3 The witnesses that already hold the surface

These are the tests that must stay green while the work is run; they are
the system-capability half of the G3 evidence.

- `tests/test_api.py::test_the_trajectory_route_carries_the_chain_s_own_facts`
  and `test_the_trajectory_route_asks_for_no_key_and_serves_nothing`.
- `tests/test_ppt_deck.py::test_the_ingest_indexes_every_object_with_its_provenance`,
  `test_a_search_hit_points_at_the_correct_slide_and_object`, and
  `test_a_chart_is_a_recorded_limitation_and_no_content`.
- `tests/test_meeting_text.py::test_the_api_indexes_and_searches_meeting_text`,
  `test_a_search_hit_points_at_the_correct_entry`, and
  `test_ingest_refuses_an_extension_it_does_not_read`.
- `tests/test_guidance_rules.py`: the rule record, its required source,
  and the refusal of a rule with no source.
- `tests/test_rule_sharing.py::test_a_published_rule_is_served_to_another_project`,
  `test_a_candidate_is_not_published`, `test_a_retracted_rule_is_not_served_to_another_project_any_more`,
  and `test_the_api_refuses_to_publish_a_candidate`.

A slot that is filled by a running exercise still names the witness that
would go red if the property broke. The exercise says the pilot's data
took the path; the witness says the path is still the one the code
promises.

## 3. The order the material enters (plan §8.1)

The order is fixed by the plan and is not a preference: papers and their
revision trajectories first, decks second, meeting notes third.

1. **Paper and revision trajectory.** This reuses the editing chain that
   P4-G2 already exercises. The chain holds the opinions, the revisions
   and the locators, so the trajectory ingest is the cheapest batch to
   open with and it exercises the provenance shape everything else
   copies.
2. **Presentation decks.** A deck adds argument, figures, notes and
   evidence positions — material the paper chain does not carry. Its
   ingest is an address-based file read, so it also exercises the
   permission gate on a supplied file.
3. **Meeting transcripts or organised text.** These last because they
   add discussion, questions, judgements and follow-ups, and because
   their reader's containers (`srt`, `vtt`, `paragraphs`) are the widest
   input vocabulary of the three.

Each batch is ingested into the pilot project before the next begins, so
a failure names one source kind rather than a mixed batch.

## 4. The two layers, and what a rule must carry

Raw material and processed material enter the index with their source
version and locator (plan §8.2). A reusable experience the advisor has
reviewed, whose scope is explicit, is distilled into a guidance rule;
the rule keeps:

- its name and a short description;
- its scope;
- the source material's fingerprint and locator;
- the reviewing advisor and the review time;
- the rule version and its withdrawal state.

**A rule with no source is refused by the record's own schema**, and a
rule names the material ids it came from. That is the link G3-2 walks:
raw source -> distilled rule -> the rule's record, in one direction and
openable at every step.

**A candidate is not a rule a card may cite.** `/guidance/usable` serves
confirmed rules only, and only after the rule is published is it read
from a second project's context. That is G3-3 and G3-4's shared line.

## 5. The evidence plan, slot by slot

The slot wording is the skeleton's; this section says how the wording is
filled.

### G3-1 — the three source kinds are retrievable by source

**Exercise.** In the pilot project, and in this order:

1. `POST /trajectory/ingest` for the pilot paper, then
   `GET /trajectory/search` for a phrase the paper's own comments or
   revisions carry. The hit must name the version and the locator the
   opinion or revision came from.
2. `POST /ppt/ingest` for a pilot deck addressed by `root_id` and
   `resource_key`, then `GET /ppt/search`. The hit must name the correct
   slide number, the object position and kind, and the source
   fingerprint.
3. `POST /meeting/ingest` for a transcript or organised-text file, then
   `GET /meeting/search`. The hit must name the record's shape and index
   and the source fingerprint.

**What fills the slot.** The three hit sets, each addressed to its own
source, plus the pilot paper's own trajectory resolving. The record
carries the ids, counts and queries; it does not carry the material's
sentences.

**Closing condition.** All three searches return at least one hit from
the pilot's real sources, and each hit's provenance points at the
version/entry the query came from. The system-capability witnesses in
§2.3 stay green.

### G3-2 — raw material to guidance rule is traceable

**Exercise.** Distill one reviewer-approved experience from the ingested
material into a rule, then walk it back: the rule's source ids resolve
to the trajectory, deck or meeting rows that were ingested in G3-1, and
the rule's record names the advisor, the review time and the version.

The candidate is drafted by `propose_rule_candidate` in
`src/labcairn/application/trajectory.py`, from one indexed trajectory
entry. A comment entry binds the rule to the comment's issue key; an
edit entry binds it to the change's revision event; an entry that cannot
name its chain material proposes nothing. That binding is the first half
of the walk, and it is created by the draft rather than supplied by it.

**What fills the slot.** The walked link, written as ids and counts: raw
source id -> rule id -> rule version. The rule's `guidance_rule_sources`
rows are the evidence; a rule whose provenance is only a conversation
does not fill this slot.

**Closing condition.** The link is walkable in both directions in the
same workspace, the rule names its material ids, and the "rule without a
source is refused" witness is green.

### G3-3 — advisor-confirmed rules are callable from another project

**Exercise.** With a second project present, `POST
/guidance/rules/{id}/confirm` on the rule (by the advisor, not its
proposer), then `POST /guidance/rules/{id}/publish`, then `GET
/guidance/usable?project_id=<the second project>`.

**What fills the slot.** The confirmed-and-published rule read from the
second project's context, plus the confirmation and publication records.
A private rule learned in another project must not appear in that
answer.

**Closing condition.** The rule is served to the second project, its
sources still go through the permission layer, and
`test_a_published_rule_is_served_to_another_project` stays green.

### G3-4 — unconfirmed relations cannot become guidance rules

**Exercise, the negative arm.**

1. Take a candidate (unconfirmed) rule and call `POST
   /guidance/rules/{id}/publish`; the request is refused.
2. Call `GET /guidance/usable` and confirm the listing holds only
   confirmed rules — the candidate is not there.
3. Retract a published rule and confirm a fresh `/guidance/usable` read
   no longer serves it.

**What fills the slot.** The refusal, the listing that omits the
candidate, and the listing that drops the retracted rule.

**Closing condition.** The refusal is the service's own refusal (not a
client-side check), the listing holds no candidate, and the retraction
witness is green.

## 6. Explicitly out of scope

**Audio processing.** The first version does not decode audio, does not
run automatic speech recognition and does not add a transcription
dependency. Meeting material enters as an existing transcript (`srt` or
`vtt`) or as organised text (`paragraphs`). Plan §8.4 makes automatic
transcription a later integration, and when it comes it must add
timestamps, speaker uncertainty, terminology checks and a human
correction record. **A missing transcript blocks that one meeting's
ingest and nothing else**; it is not a reason to widen this ticket.

**Other non-goals.**

- No new permission model. Every supplied file is read through the
  existing `source.read` gate, and the trajectory through
  `source.inventory`; a denied file is refused and writes nothing.
- No conclusion from an unreadable figure. A chart that cannot be parsed
  is a recorded limitation, not a generated claim
  (`test_a_chart_is_a_recorded_limitation_and_no_content`).
- No widening of a rule's reach by publishing. A shared rule's sources
  still pass the permission layer, and a source the reader may not reach
  is dropped, never widened.
- No CI change and no pull request. The work is measured locally and
  reported; the run belongs to the owner's gate, not to this ticket.

## 7. Verification of this ticket

This ticket is a document, so its own witnesses are the document-class
ones:

```powershell
python -m pytest tests/test_external_path_references.py tests/test_status_consistency.py tests/test_chinese_totals_pin.py -q --basetemp=<fresh directory outside the repository>
```

The runtime temp lives outside the repository (`CLAUDE.md`), and each run
gets its own directory. The concrete path is left out of this document on
purpose: the external-path ledger judges every path a record names, and a
document does not need to name the directory a later run will choose.

- **External paths.** This document names no external path, so the
  ledger needs no new entry.
- **Status consistency.** The document does not touch a work-order
  board's status row; the G3 slots stay PENDING in the skeleton until
  the exercises fill them.
- **The Han pins.** The document is English; it adds no Han character
  to the tree's totals and no new longest run.

The capability witnesses in §2.3 are re-run when the exercises are run,
not for this document.

## 8. What a filled slot records

When an exercise fills a slot, the row in
[`../acceptance/P4-G1-G4-record-skeleton.md`](../acceptance/P4-G1-G4-record-skeleton.md)
moves from PENDING to FILLED with the evidence named in the row: the
query, the source ids, the counts and the witness that stays green. The
record carries metadata only — ids, digests, counts and paths — never a
sentence of the material.

**A slot that fails is an issue with severity and an owner, not a silent
carry.** That is the skeleton's own gate rule and it applies here
unchanged.
