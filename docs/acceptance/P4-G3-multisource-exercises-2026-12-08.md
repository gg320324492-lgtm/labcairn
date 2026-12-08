# P4-G3 — the multi-source exercises run on the material the library holds

**Ticket:** LC-P4-MS (Phase 4 multi-source learning), the G3-1..G3-4
evidence slots.
**Date:** 2026-12-08, extended later the same day.
**Tree:** `f4788996` (`main`) for §1–§5; `2c712db0` (`main`) for §2.3–§2.5.
Windows 11 Pro, the project's `.venv`.
**Status:** local evidence only. No push, no pull request, no CI run. No
material left the machine; no model request was made.

**What this record is.** The work order
([`LC-P4-MS-work-order.md`](../plans/LC-P4-MS-work-order.md) §5) says which
exercise fills each G3 slot. This record runs them against the material
the library actually holds, and reports what each slot now has and what it
still lacks. It does not rewrite the skeleton's verdicts; it gives each a
dated pointer.

**The extension.** §2.3 first said the library holds no meeting text and
the slot was two of three. The owner pointed at the meeting records another
project on this machine already keeps, one export was desensitised and
ingested, and §2.3–§2.5 now carry the measurement — together with the
ledger gap the exercise turned up (§2.4). §1–§5 are the first pass and are
not rewritten.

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

### 2.3 Meeting text — exercised on a transcript the group already held

**The library holds no meeting text, and the material came from the group's
own meeting system instead.** A search of
`E:/labcairn-local/materials-library/` for meeting, transcript and the
Chinese words for a meeting record returns nothing; its 230 files are 193
`.docx`, 34 `.pdf`, one `.pptx` and data packages. The owner pointed at the
meeting records another project on this machine already keeps, one export
was taken from it, and **that export is the material this section is about**.

**The export is desensitised before it enters anything.** The driver
`E:/labcairn-local/materials-library/meetings/prepare-274.py` maps each
speaker the export names to a role label (three labels, `speaker-a` to
`speaker-c`), replaces eight name-shaped strings wherever they occur in the
text, and writes two containers:

| container | bytes | sha256 | Han characters | real names present |
|---|---:|---|---:|---|
| `meeting-274-desensitised.srt` | 7,851 | `2e0c3880…300b50ae` | 1,523 | **none** |
| `meeting-274-desensitised.md` | 6,408 | `a2bc8058…30656fc6` | 1,523 | **none** |

The cue count is 44 in both, and the speaker labels in both are exactly
`[speaker-a]`, `[speaker-b]`, `[speaker-c]`. The names were checked by
searching the index for all eight of them after the ingest: **eight
queries, zero hits** — the index holds no name to find.

**Both containers were ingested through the product's own route**, into the
re-walk workspace's scratch copy (`E:/labcairn-local/meeting-g3-scratch-20261208`,
a copy of `pilot-g1-rewalk-2026-12-08/ws` made so the walked store is not
written to):

| container | route | status | records | of which | limitations |
|---|---|---|---:|---|---:|
| Markdown | `POST /meeting/ingest` | **201** | 44 | 44 paragraph, 0 entry | 0 |
| SRT | `POST /meeting/ingest` | **201** | 44 | 44 entry, 0 paragraph | 0 |

The Markdown rows carry `record_format: "paragraph"` and
`timestamp_label: null` — a Markdown container has no timestamps to keep,
which is a fact about the container and not about the reader. The SRT rows
carry `record_format: "entry"` and the cue's own timestamp, and **the two
containers are two files**: 88 rows, two source hashes, and a hit says
which one it was read from.

**Search returned hits, and each hit carries its address.** Queries were
three characters or longer because the trigram index has a floor — a
shorter term returns nothing, which is the index refusing rather than
widening:

| query length | hits | of which entry | of which paragraph |
|---|---:|---:|---:|
| three characters (four different terms) | 14, 8, 6, 4 | half each | half each |
| one or two characters | **0** | — | — |

A representative hit, verbatim from the route:

```
record_format   entry
record_index    8
timestamp_label 00:00:43,110
locator_json    {"locator_kind": "meeting", "record_format": "entry",
                 "record_index": 8, "timestamp": "00:00:43,110"}
```

So the record is findable **and** the hit points at the cue it came from —
the same acceptance §2.1 and §2.2 were measured against, now on a
timestamped container as well as an organised one. The `paragraph` hit for
the same words carries the same `record_index` and a null timestamp, which
is what distinguishes the two containers' rows.

**What this section does not claim.** The transcript is one meeting of the
group's, desensitised by a hand-written map of the three speakers and eight
names — a map that raises `KeyError` on a speaker it does not know, so an
unmapped speaker is a failure and not a silent leak, but a name the map
does not list would not be caught by it. The count of names the export
carried is the count the map was written from.

### 2.4 The ledger cannot hold these two kinds, and the ingest says so

**A second path over the same files fails, and the failure is two walls
deep.** `sources ingest` reads everything under the workspace's source
roots into the evidence ledger; run over a workspace holding the SRT and
the deck, it reports both as failed:

```
failed  meeting-274-desensitised.srt: TypeError: no row shape for MeetingTextLocator
failed  <the deck>.pptx: TypeError: no row shape for PptxLocator
```

The first wall is `to_text_row` (`src/labcairn/material/ingest.py:316`): it
dispatches on the concrete locator type and has branches for `pdf`, `text`,
`csv`, `xlsx` and `docx` only. The two locator kinds P4-MS added —
`pptx` and `meeting` — are read by their own adapters and indexed by their
own indexes, and neither reaches the ledger.

The second wall is the schema, and it would stop a fix at the first wall:
the ledger's vocabularies were never widened. Read from a workspace
initialised at schema `0037`:

```
sources.kind            IN ('pdf','markdown','text','csv','xlsx','docx','other')
source_texts.locator_kind IN ('pdf','text','csv','xlsx','docx')
```

`meeting_text` and `pptx` are absent from the first, and `pptx` and
`meeting` from the second — the last widening was `0009_docx_locator.py`,
which added `docx` and the five DOCX columns and widened the four shape
checks to say the DOCX columns are NULL. Nothing since has touched either
vocabulary. **So the gap is not a missing branch; it is a missing branch
and a migration**, and the command's own report names the first wall while
the second is invisible until the first is crossed.

**This is recorded, not repaired.** It is a code change with a schema
migration behind it, and it is outside a card about running exercises. What
it costs the exercises is nothing: the meeting and deck routes read through
the `source.read` gate and their own indexes, so §2.2 and §2.3 were
exercised without the ledger. What it costs the product is that material
in either kind **cannot be bound to a task**, and `task create` refuses on
exactly that: over the SRT alone it exits **3** with
`refused (material_incomplete): 1 file(s) of the supplied material could not
be read … meeting-274-desensitised.srt (TypeError: no row shape for
MeetingTextLocator)`, while `sources ingest` over the same file exits **0**
with `failed 1` in its report. Two commands, one file, two exit statuses.

**And the third wall was a sniff, which the repair found.** The
registry-facing adapter decided a file's container from its **first line**
(`src/labcairn/material/meetingtext.py`, `MeetingTextAdapter.extract`). An
SRT cue opens with its ordinal on a line of its own, so the real transcript
— whose first line is `1` — fell through to `paragraphs`, and the same file
the application layer had indexed as 44 timestamped entries came back from
the adapter as 44 paragraphs with **no time**. The ledger would then have
held a transcript with every timestamp dropped, which is a silent loss of
the one thing a transcript's address is for. The adapter now walks the
first few non-empty lines past an ordinal and stops at the first line that
is neither blank, nor an ordinal, nor a timing line; prose that mentions an
arrow further down stays organised text.

### 2.4a The gap repaired, and measured on both sides

The owner's decision was to repair it now. Revision
`0038_multisource_locators_in_the_ledger.py` adds the six typed columns
(`pptx_slide`, `pptx_position`, `pptx_object_kind`, `meeting_record_format`,
`meeting_record_index`, `meeting_timestamp`), widens both vocabularies, and
widens the five existing shape checks so a row cannot claim two kinds at
once. `to_text_row` gained the two branches, and the adapter's sniff was
fixed as §2.4 records.

Measured on a store this test owns, at `0037` and then at `0038`:

| step | `0037` | `0038` |
|---|---|---|
| a `pptx` row | **refused** — `no column named pptx_slide` | accepted |
| a `meeting` entry row with its time | **refused** — no such column | accepted |
| `sources.kind = 'meeting_text'` | **refused** — `source_kind_vocabulary` | accepted |
| a `pptx` row carrying a PDF `page` | — | **refused** — `source_texts_pptx_shape` |
| a `meeting` entry row with no time | — | **refused** — `source_texts_meeting_shape` |

And on the real material, on a fresh workspace holding one SRT: before the
repair `sources ingest` exited **0** with `failed 1` and `bound (nothing)`;
after it, exited **0** with `ingested 1`, `failed 0`, and the source bound
to the task. On the meeting scratch store the same command ingested **four**
files — the draft, the transcript, the deck and one unparseable binary —
with `failed 0`, and the ledger holds 44 `meeting` rows and 780 `pptx` rows
beside the 336 `docx` and 87 `text` ones.

**What the repair does not do.** It does not change the two commands'
disagreement about exit status: `task create` still exits **3** on material
it could not read and `sources ingest` still exits **0** with a count. That
is a separate question about what a partial ingest means to a caller, and
it is not answered here.

### 2.4b The third wall, found by asking whether the repair was whole

`0038` widened the anchor registry's key vocabulary to `pptx` and `meeting`
and left `locator_from_key` at five kinds. **The schema accepted an anchor
the loader refused**, which is worse than the original gap in one specific
way: the original refused at write time, where a caller sees it, and this
one writes a row and fails every later read. Measured on a store migrated
to head, with one anchor per kind:

| step | `pptx` | `meeting` |
|---|---|---|
| `INSERT INTO source_anchors` | accepted | accepted |
| `load_anchor` | **`LocatorKeyError`** — kind not one the parser rebuilds | **`LocatorKeyError`** |

`locator_from_key` now rebuilds both, with the closed vocabularies the
locators themselves enforce: `k2` must be one of the five deck object
kinds, `f` one of `entry`/`paragraph`, and a `paragraph` carrying a `t`
component is refused rather than read — `0028`'s rule, restated by the
ledger's own CHECK. The component table and the kind's dispatch gained the
two rows; `tests/test_evidence_anchor_registry.py` gained four round-trip
shapes, five malformed keys, and two completeness witnesses:
`test_the_parser_knows_every_kind_the_ledger_can_hold` compares the
parser's table against `LocatorKind` minus `computation`, and
`test_the_parser_refuses_every_object_kind_the_locator_does_not_have`
compares the deck vocabulary against `PptxObjectKind` itself.

**The deck vocabulary is read out of the type, not restated.** It was
already written twice (`sources/locators.py` and `material/pptx.py`); a
third copy in the parser would be the same grammar spelled a third way, and
it would drift the first time the reader learned a sixth kind.
`_PPTX_OBJECT_KINDS` is `frozenset(get_args(PptxObjectKind))`, so the
parser cannot fall behind the type.

Three mutations, each turning exactly the intended witnesses red: disabling
both new branches (14 failed), dropping `pptx` from the component table
(7 failed), and removing the paragraph-with-a-time rule (1 failed).

**What this does not do.** It does not make `computation` addressable in
the ledger, which is correct: a derived number has no extracted text and no
`locator_key` in `source_texts`, and the parser's table excludes it for
that reason rather than by omission.

### 2.4c Two more walls the full suite found, and one assertion that was never holdable

**The read path had the write path's defect.** `put_source_texts` was fixed
to name only the columns a row carries (§2.4a's tail), but the three ORM
**reads** -- `texts_for`, `current_texts`, `text_at` -- still selected every
mapped column. On the pilot's workspace at revision `0037`, `sources
addresses` exited non-zero with `no such column: source_texts.pptx_slide`,
on a workspace that had never held a deck. Opening a workspace does not
migrate it, so a store at any older revision must remain readable for what
it holds. `_columns_a_store_holds` asks the live schema which columns
exist and `load_only` narrows the SELECT to them; a column the store lacks
comes back as the mapped default, `None`, exactly as a stored NULL would.
Measured: `tests/test_pilot_round_witness.py` went from 6 failed to 9
passed against the real `0037` workspace.

**Three things that fix got wrong on the way, each caught by measurement.**

1. **It deadlocked every writer.** `inspect(engine)` takes a connection out
   of the pool to ask SQLite's `PRAGMA table_info`; the callers run inside
   `BEGIN IMMEDIATE`, so the session already holds the write lock and the
   second connection waits for a lock its own caller will never release.
   **121 tests across the suite** turned into `database is locked`. The
   reflection now goes through `session.connection()`, which is the
   connection the session is already using.
2. **`load_only` alone was not enough.** An excluded column is *deferred*,
   not absent: reading the attribute issues a second SELECT naming the very
   column the store lacks -- the original `no such column` one attribute
   access later, and `DetachedInstanceError` once the row is detached. The
   absent attributes are filled with `attributes.set_committed_value(row,
   name, None)`, so no read ever names a column the store does not have.
3. **The fix had no CI witness.** Both witnesses for it live where the pilot
   workspace does, and `tests/test_pilot_round_witness.py` **skips when the
   pilot is not on the machine** -- which is every runner. So a change that
   restored the plain `select(SourceTextRow)` would have passed the gate
   while breaking every user with an older store.
   `tests/test_store_migrations.py::test_a_store_at_0037_can_still_be_read_for_the_text_it_holds`
   builds a store at `0037`, writes a docx row by raw connection, and reads
   it back through `current_texts`. **Mutation:** removing the narrowing
   turns it red with `no such column: source_texts.pptx_slide`, which is the
   defect it exists for.

**The migration rehearsal's byte-for-byte assertion was never holdable.**
`0034 -> head -> 0034` reproduced every table's DDL text exactly through
`0035`, `0036` and `0037` -- and stopped at `0038`, which is the first
revision in the chain to rebuild `source_texts`, `source_anchors` and
`sources`. The cause is not the rebuild: SQLite emits a table's clauses in
the order SQLAlchemy's constraint collection iterated them, and **that order
moves with `PYTHONHASHSEED`**. Measured on this tree: two builds of revision
`0034` in one process already differ in **five** tables' DDL text, and the
same build under three different seeds differs in clause order. So the
assertion passed only because `0035` rebuilds nothing but `events`, whose
clause order `0035` fixes by listing it in an explicit `op.create_table`.
It was comparing two strings that were never guaranteed equal, and it
passed or failed by luck of the seed.

The test now compares what a reader can act on: each table's **columns in
order, constraint set, and indexes**. Two mutations hold it -- a downgrade
that leaves `meeting_timestamp` behind (fails), and one that narrows the
columns but not the kind vocabulary (fails) -- and neither of them is a
difference the old byte-for-byte assertion would have caught any more
reliably than the new one.

**The `0038` constraint texts are now byte-identical to `db/models.py`'s.**
Two of them were not: `_text_shape` and `_docx_shape` carried an extra space
before the appended clause, so the rebuilt table's CHECK text differed from
the model's by one byte. That is a real defect independent of clause order,
and it is fixed.

### 2.4d The outsider walk's `disk I/O error`, reproduced and repaired

**The failure the suite kept showing was not this branch's, and it is now
named.** `scripts/outsider_path.py` failed on this machine, every run, with
`sqlite3.OperationalError: disk I/O error` on the first file-touching
statement of the `application_context` open that section 9 takes right after
`stop_the_service`. All 55 of the walk's claims had passed; the failure was
the reopen, and it landed on `session.py:188`, `PRAGMA journal_mode=WAL`.

**The control.** The same probe, run against the store a failed run left
behind and under the **pre-change `0ecc3166`** clone — whose
`materials.py` has no `_columns_a_store_holds`, checked by counting it —
fails identically. So the read-path change in §2.4c is not the cause.

**The mechanism, statement by statement.** With a bare `sqlite3` connection
in the window:

| after `terminate()`, immediately | answer |
|---|---|
| `sqlite3.connect` | succeeds |
| `PRAGMA busy_timeout=10000` | succeeds |
| `PRAGMA journal_mode` (read) | **`disk I/O error`** |
| `select count(*) from source_texts` | **`disk I/O error`** |
| `PRAGMA journal_mode=WAL` | **`disk I/O error`** |
| the same open, 62 ms later | succeeds |

**The trigger is a `/task` read, and only that one.** A run that reads
nothing, or `/health`, `/session` or `/artifacts`, reopens the store
immediately without trouble; a run that reads `/task` fails every time.
`terminate()` is `TerminateProcess` on Windows, so the kernel tears the WAL
shared-memory file down after the process object reports exit, and the walk
was asking to read inside that teardown. The window is short (62 ms) but the
walk takes it immediately, so it took it every run.

**The repair.** `stop_the_service` now waits for the store to answer before
it returns: after the process exits, a bare `sqlite3` connection polls
`PRAGMA journal_mode` (the mode **read**, which writes no header and loads
none of the package under test) every 20 ms for up to 10 s, and a store
still unreadable then is an `AssertionError`, not a warning. The claim that
follows — the CLI reads the store the service wrote — needs the service to
have let go first.

**Measured after the repair**, `--mode witness` on `6d136b11` plus the
change: exit 0, **108 checks**, no failure.

**This closes the review's R23, which said "not reproduced".** That reading
was taken with `TMPDIR` unset and no concurrent build, and the walk was not
run twice in a row there; the window is 62 ms and a single green run says
nothing about it, which is exactly the shape the original record warned
about. The record is corrected by pointer rather than rewritten:
[G5-acceptance §R23](G5-acceptance.md) and
[g5-review-records §R23](g5-review-records.md) keep their text and gain the
dated pointer to this section.

### 2.5 G3-1 closes on the material, not on the ledger

**All three source kinds are now exercised end to end with provenance**:
the trajectory index (§2.1), the deck index (§2.2) and the meeting index
(§2.3). The route, the reader, the index and the provenance work for each.

The ledger gap of §2.4 is a separate property — *material can be bound to a
task* — and it holds for the three kinds the ledger admits and fails for the
two P4-MS added. G3-1 asks whether the source kinds are retrievable by
source, and they are.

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
| G3-1 | UNKNOWN — no indexed source | **all three kinds exercised** with provenance (§2.1, §2.2, §2.3), and all three bind to a task through the ledger since `0038` (§2.4a), and an anchor of either new kind can be loaded back (§2.4b) | — |
| G3-2 | UNKNOWN | **walked** on one rule; 32 of 63 source keys resolve into the index | the 31 `rv-*` keys the index does not carry |
| G3-3 | UNKNOWN | **walked** — the published rule is served to all four projects | — |
| G3-4 | UNKNOWN | **witnessed in the suite**; not measurable live | a store holding a candidate, and a surface that makes one |

**G3-1 closes on the retrieval, and the ledger gap is a separate
property.** Each of the three source kinds was ingested and searched on
real material, and every hit carried its own address — a paragraph locator,
a slide-and-object address, a cue with its timestamp. The property that
does not hold is *material can be bound to a task* for the two kinds P4-MS
added, and §2.4 records it with the two walls that stop it.

## 7. How to re-run

Read-only except for the scratch copies:

```
# the trajectory exercise, on the re-walk workspace
labcairn --workspace E:/labcairn-local/pilot-g1-rewalk-2026-12-08/ws serve --port 8032
POST /trajectory/ingest  {"project_id": "proj-g11-rewalk-2026-12-08"}
GET  /trajectory/search?q=method&project_id=proj-g11-rewalk-2026-12-08

# the deck exercise, after the bridge places the file
node <driver> shell/src/manuscript-import.mjs <workspace> <deck path>
POST /ppt/ingest  {"project_id": "...", "root_id": "source:0", "resource_key": "<deck name>"}
GET  /ppt/search?q=Ultrasonic&project_id=...

# the meeting exercise, on the scratch copy of the re-walk store
E:/labcairn-local/materials-library/meetings/prepare-274.py      # writes the two containers
labcairn --workspace E:/labcairn-local/meeting-g3-scratch-20261208 serve --port 8010
POST /meeting/ingest  {"project_id": "...", "root_id": "source:0",
                       "resource_key": "<the transcript's file name>"}
GET  /meeting/search?q=<three characters>&project_id=...

# the ledger gap, on a fresh workspace holding one SRT
labcairn init  (in the empty directory)
labcairn task create ...            # exits 3, material_incomplete
labcairn sources ingest             # exits 0, with "failed 1" in its report

# the rule exercises, on a copy of the pilot store
cp E:/labcairn-local/pilot-ws/labcairn.db <scratch>/labcairn.db
POST /guidance/rules/<id>/publish  {"user_id": "pilot-mentor"}
GET  /guidance/usable?project_id=proj-pilot-2&limit=200
```

The scratch drivers and the HTTP responses live under the local run area,
outside the repository. This record carries ids, digests, counts and
locators — no material sentence and no rule statement.

**What this record does not do.** It does not create a candidate (no
surface makes one), does not settle what a partial ingest means to a
caller (§2.4a's last paragraph), and does not re-measure the rule memory's
counts, which the inventory
`rule-memory-and-skills-provenance-2026-12-07.md` owns.
