# LC-P4-PILOT — the round replayed once more, now that the remedy can be carried out

**Ticket:** LC-P4-PILOT (the pilot's real-world acceptance, replayed against
the tree that has gained the claim relocation, and measured against the
pilot's own material).
**Date:** 2026-11-29.
**Tree:** `07394d26ab818792589cfb9e259de5e60251cea6`, the commit this work
sits on; the change is the commit that carries this record. Worktree
`.claude/worktrees/mystifying-heisenberg-655120`, branch
`claude/mystifying-heisenberg-655120`. Windows 11 Pro (10.0.26300 x64,
AMD64), Python 3.12.10 (a worktree-local `.venv`, created by
`uv sync --frozen`).
**Status:** local evidence only. No push, no pull request, no CI run, no
merge. **This window changed nothing under `src/` and nothing under
`tests/`** — it measured and recorded.

**The tree the round ran against.** The `.venv` in this worktree was created
by `uv sync --frozen` and its editable install names this worktree's own
`src/` (`E:\LabCairn\.claude\worktrees\mystifying-heisenberg-655120\src`);
every command below was run through this worktree's own console script
(`.venv/Scripts/labcairn.exe`), not the main checkout's. The main checkout's
`.venv` names `E:\LabCairn\src`, so a bare `pytest` there would have
imported and migrated the **main** tree; this round never used it.

**Workspace:** the pilot's own workspace `E:/labcairn-local/pilot-ws`,
**copied** into a round's own workspace under `E:/labcairn-local/tmp` before
anything ran, so the pilot's own workspace keeps the state it had. (The
copy's own path is not named here: the external-path ledger requires an entry
of its own for every external path a record names, and this window does not
own that ledger.) **Before the round** the copy was at revision `0034`, held
`10,401` events, and its current task was
`01a212be-ddd1-7c9a-aaad-c1db083b8bc1` ("Pilot revision round 2
(desensitised copy pilot-paper-002)"). The migration to the tree's head
`0035` was applied explicitly and changed no event row.
**Material:** the same source row, `src-0ac499ea4d3a7d82`,
`pilot-paper-002.docx`, sha256
`04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d`,
8,805,237 bytes, `readable`, resource key
`pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx`.

**What is claimed here.** The round's own steps ran on this tree against the
pilot's own material, and **a task whose material moved produced a report
again**. The commands, the ids, the digests, the counts, the statuses and the
exit codes below were measured on this tree; where a step stopped, the record
says where and why.

**What is not claimed.** That a real model request was made — **none was**;
the round's own rule is that a real request costs the owner money and leaves
the machine, so the project's own fakes serve. That the consent gate was
driven — it was not. That the material under `E:/trial-material/` was read —
**it was not**; the product reads it, the window does not.

**The boundary this record obeys.** Ids, digests, counts, lengths, statuses
and paths. No sentence of the manuscript, no extracted text, no picture, and
no key. The claims the round recorded are **statements about** the passages
they are anchored to, written by this round in English; none of them quotes
the material, and the report describes them by their digests and lengths
only. **A name that carries a person is material too**: the workspace's own
issue keys for the second corpus are not reproduced here.

---

## 1. The answer, in one paragraph

**The gap the previous round found is closed on real material, and the
measurement is a report that was written over a moved file.** The previous
round (§6 of the 2026-11-28 record) found that the report's own refusal
named a remedy — *"Ingest the material again, then re-verify or re-attest
the claims it carries"* — and that **no surface could carry out the second
half**: `verified_by_rule → verified_by_rule` and `user_attested →
user_attested` are both refused by ADR-0004 Contract 2, the only state a
rule's pass or a person's word can be written from is `extracted`, and
nothing wrote `extracted` as a transition. So a task whose material moved
could not produce a report again.

The tree has since gained the relocation — `task claim-relocate` and
`POST /records/{id}/relocate` — which re-binds a drifted record to the
material's current bytes and returns it to `extracted`. **This round ran
that remedy on the pilot's own material, four times over, and the report
came back every time**: refusal at the moved file, ingest, relocation,
re-verification or re-attestation, and then a report written, with the claim
cited, at a receipt whose staleness says `current`.

**The gate's part is measured too, and it is the part that carries the
weight.** After a relocation the record is `extracted`, which is **not
citable**, so the report written at that moment states the claim *with its
status beside it* rather than as established — the product's own designed
shape. And where the record's log holds a verdict that the gate's re-run
contradicts, the gate refuses the report with **one drift finding** that
names the check, the verdict the log records and the verdict the re-run
reaches.

## 2. The round's own steps, and what each one produced

The drift was made the way the previous round made it: **one byte**, the last
byte of the file, so the size is unchanged and the digest alone moves. The
round moved the material **four times**, each time to a different digest, so
the remedy was exercised repeatedly rather than once.

| # | Command | What it produced | Exit |
|---|---|---|---|
| 0 | `doctor --json` | the round's copy: initialised, revision `0035`, `at_head: true`, policy digest `2f0d7827d44c4fa81577e871f856ceadf33f12443c718e8727d4292c993d4da6`, provider `minimax` over `anthropic`, model `MiniMax-M3.1-Flash`, four capabilities `unverified` | 0 |
| 1 | `task report --path report --json` | receipt `…-r3-document`, `report.json` sha256 `86312192d2e984b1…`, 1,465 bytes, revision 3, `staleness: current`; gate `passed: true`, `findings: []`, `considered: ['01a217a3-…']` | 0 |
| 2 | `task report --path report --json` (after the material moved) | **refused**, `report_evidence_refused` — the file now hashes to `9129cfc9…63467`, the ledger holds `04cc31be…a6172d` | 3 |
| 3 | `sources ingest --json` | the ledger's source row moves to `9129cfc9…63467` | 0 |
| 4 | `task claim-relocate 01a217a3-… --json` | `user_attested` → **`extracted`**, re-bound to `9129cfc9…63467`; the log gains a **C1 `not_checked`** entry naming the new bytes | 0 |
| 5 | `task report --path report --json` | **written**, receipt `…-r4-document`, revision 4, `staleness: current` — but `considered: []` and `unjudged_records: ['01a217a3-…']`: the claim is printed **with `(extracted)` beside it**, not stated as established | 0 |
| 6 | `task claim-attest 01a217a3-… --user local-user --note … --json` | `extracted` → **`user_attested`** on the new bytes; the log gains a second C4 entry | 0 |
| 7 | `task report --path report --json` | **written**, receipt `…-r5-document`, revision 5, `staleness: current`, `staleness_reason: null`; gate `passed: true`, `findings: []`, `considered: ['01a217a3-…']`, `unjudged_records: []` | 0 |

**The claim is cited in the report, with its footnote.** In `v5/report.json`
the claim carries `footnote_ids: ['fn-01a217a3-5844-772e-a92a-a1da3faf30bf']`,
the footnote carries `source_id: 'src-0ac499ea4d3a7d82'` and
`content_sha256: 9129cfc9…63467`, and `unresolved_records` is empty. The
Markdown form prints the claim with `(user_attested)` beside it and the
provenance line naming the same digest.

**And the receipt's staleness says `current`, with no reason.** The report
was made *after* the move, over bytes the ledger had been told about, so it
is current on its own terms — the receipt's `staleness_reason` is `null`,
and the tree's own rule (`src/labcairn/reports/receipt.py`) forbids a reason
on a current receipt. **A report made while a source had moved is refused,
not marked stale**; that is the previous round's measurement and this tree
has not changed it.

### 2.1 The rule-verified leg, on real material

The previous round's gap covered **two** kinds of record, and the pilot's
own copy held only one of them (`user_attested`). The round therefore
recorded a second claim on the same material and ran the same cycle on it.

| # | Command | What it produced | Exit |
|---|---|---|---|
| 8 | `task claim --source src-0ac499ea4d3a7d82 --address <p[4]> --kind claim --text <statement> --json` | evidence `01a22629-7d53-7f43-8799-c27516c7b7d0`, anchor `01a22629-7d52-7f60-94d4-59733a245d4f`, status `extracted`, bound to the source's current hash | 0 |
| 9 | `task claim-verify 01a22629-… --check c1 --json` | `extracted` → **`verified_by_rule`**; the log gains one entry: `c1`, checker `c1.source_exists`, outcome `pass` | 0 |
| 10 | `task report --path report --json` | receipt `…-r6-document`, revision 6, `staleness: current`; gate `considered` **both** records, `findings: []` | 0 |
| 11 | the material moved a second time, then `sources ingest --json` | the ledger's row moves to `12803869…fd27`; **both** records are now drifted | 0 |
| 12 | `task claim-relocate 01a22629-… --json` | `verified_by_rule` → **`extracted`**; the log's **C1 `pass` is abandoned** and a **C1 `not_checked`** entry is written naming `12803869…fd27` | 0 |
| 13 | `task claim-verify 01a22629-… --check c1 --json` | `extracted` → **`verified_by_rule`** again; the log gains a **second** C1 `pass` | 0 |
| 14 | `task claim-attest 01a217a3-… --user local-user --note … --json` | the other record → `user_attested` again | 0 |
| 15 | `task report --path report --json` | receipt `…-r7-document`, revision 7, sha256 `184e2b56a663016b…`, 2,526 bytes, `staleness: current`; gate `passed: true`, `findings: []`, `considered` **both**, `unjudged_records: []` | 0 |

**The abandoned verdict is the part worth reading closely.** The record's
log after step 12 reads, in order: `c1 → pass` (earned against the old
bytes), `c1 → not_checked` (*"the record was re-bound to the source's current
bytes (12803869…) and returned to 'extracted'. The verdict it held before
this move was earned against the bytes the source no longer holds, and C1
has not run against the new bytes yet"*). **The old verdict stays in the log**
— it is the history of what was true of the old bytes — and it stops
counting, because the log's latest entry for each check is the one the
ledger reads.

**The whole cycle repeated twice more**, with the material moved to two
further digests (`a2a0397d…64368`, then `ff2cabc6…44a22`), and each time
the same sequence produced a report. The final report is `…-r8-document`,
revision 8, sha256 `42288942d79d1f3b…`, 2,526 bytes, `staleness: current`,
both claims cited, `unjudged_records: []`.

## 3. What the gate does with a relocated claim

**Measured on the round's own copy**, through the tree's own gate
(`evaluate_task` and `evaluate_records` over a read-only engine on the
copy's database). Three cases, and each is a different answer.

### 3.1 A relocated record that has been re-verified or re-attested: the gate passes

After step 15, the whole-task gate and the subset gate over the record both
say:

- `passed: True`
- `findings: []`
- `considered: ['01a217a3-…', '01a22629-…']`
- `citable: ['01a217a3-…', '01a22629-…']`

**So the gate takes the log as it stands, for the record it re-verified.**
The gate's own rule is that it re-runs the checks the log records and
compares, and the re-run **agrees** with the log here: the record was
re-verified against the bytes the source holds now, and the source still
holds them.

### 3.2 A relocated record that has *not* been re-verified: the record is not citable

The gate run after step 12 — the relocation, before the re-verification —
says `passed: False` with **two** findings, and the two are of different
kinds:

- on the rule-verified record: kind **`status`** — *"the record is
  'extracted', which is not a state a report may cite. A claim is citable
  once a rule has verified it or a person has attested to it; this one is
  neither"*;
- on the attested record: kind **`drift`** — the source behind its anchor
  changed after the anchor was made, so C1 concludes `fail`.

**This is the shape §6.1 of the previous round predicted**: a record that
was citable and is now `extracted` is **not citable**, so the report's gate
refuses the task until the record is verified again, and a task that moved
its material needs **two** passes over its claims — one to make them
claimable again, and one to make them citable. **That prediction is
measured, not argued.**

### 3.3 What a disagreement refuses

The disagreement case was produced deliberately: the material was moved a
third time, `sources ingest` told the ledger about it, and the report was
asked for. **The ledger now matches the file, so the render's own door
passes** — and the gate's door is what refuses. Exit **3**,
`report_evidence_refused`:

> the evidence gate refused the report before anything was written: 2
> objection(s) over the 2 record(s) the report states as established.
> `01a217a3-…` (drift): the record is stated as established and its log
> records no C1 verdict, so the gate asked the source itself: C1 concludes
> 'fail' … the source behind anchor '…' changed after the anchor was made
> (bound to 12803869…, now a2a0397d…). The address still resolves, but not
> at the bytes the record was written against; it is invalidated, not
> refreshed. …; `01a22629-…` (drift): **the record's log says c1 concluded
> 'pass', but re-running it now concludes 'fail'. The verification recorded
> against this record no longer holds, and the source it was taken from has
> most likely changed.** Nothing was written: a report may not state a record
> the ledger and the source no longer support, and **the gate refuses the set
> rather than the record**.

**Nothing was written: checked, not assumed.** The task's report directory
holds `v1`–`v7` — **no `v8`** — and the refusal came before the revision.

**The two findings are two different shapes of the same fact, and the
record's own kind decides which one it gets.** The rule-verified record's
log holds a C1 verdict, so the gate has something to disagree with, and the
finding is the **disagreement**: it names the check (`c1`), the verdict the
log records (`pass`), and the verdict the re-run reaches (`fail`). The
attested record's log holds C4 alone, whose only verdict is `not_checked`
and which the gate leaves out of the comparison, so there is nothing to
disagree with, and the gate asks the source itself — the same fact, reported
as `drift` on the other grounds.

**This is the tree's own behaviour, unchanged by the relocation**: the gate
re-verifies and does not take the log as it stands, and a disagreement is
one drift finding that refuses the report.

## 4. The relocation's own refusals, on real material

The relocation refuses four ways, and all four were measured on the round's
own records. **Every one of them wrote nothing.**

| the request | the reason | the refusal | Exit |
|---|---|---|---|
| a record that is already `extracted` | `arguments_invalid` | *"the record '…' is already 'extracted', so it is already claimable: re-verify it or attest it, which is what the doors for those are for. A relocation of a record that is already claimable would write a move that says nothing."* | 3 |
| a record that is **not drifted** | `relocation_not_drifted` | *"…its anchor is bound to a2a0397d… and its own extracted hash is a2a0397d…, and the ledger's source row holds a2a0397d…. Nothing has moved, so there is nothing to re-bind. Ingest the material again first -- the ledger only learns that a file moved when it reads the file again -- and then relocate the claim. Nothing was written."* | 3 |
| a record of **another task** | `evidence_not_found` | *"the ledger holds no record with the id '…' for this task."* | 3 |
| an id that is not a claim id | `invalid_arguments` | *"'not-an-id' is not a claim id: claim ids are UUIDv7."* | 3 |

**The second refusal is the one the remedy's order depends on**, and it
names the order in its own words: the relocation binds to **the bytes the
ledger holds**, and the ledger only learns that a file moved when it reads
the file again. **So `sources ingest` must come first**, and the refusal
says so.

## 5. Both surfaces, on the same material

The relocation has two surfaces, and the round drove both against the same
drifted record.

| the surface | what it did | the result |
|---|---|---|
| `labcairn task claim-relocate <claim-id>` | the console command | `user_attested` → `extracted`, re-bound to `ff2cabc6…44a22`, log gains the C1 `not_checked` entry naming those bytes — exit 0 |
| `POST /records/{evidence_id}/relocate` | the API route, driven through the service's own `TestClient` with the session token | **HTTP 200**, the same `ClaimRelocated` body: `status: extracted`, `source_content_hash: ff2cabc6…`, the same C1 `not_checked` entry |
| the same route, called again on the record it had just moved | — | **HTTP 403**, `arguments_invalid`, the "already 'extracted'" refusal — **the same refusal the console command gives**, from the same layer |

**The two surfaces move the same record the same way**, which is what the
layer's own design says: the route calls the layer's `relocate_claim` and
returns the layer's own `ClaimRelocated`.

## 6. What the previous round found, and whether it is closed

**The gap, as §6 of the 2026-11-28 record states it:** *"a task whose
material moved cannot produce a report again. The material's own bytes
moved, the records that rest on them are drifted, and the two doors that
could clear them — the verify door and the attestation door — are closed by
the state machine, and the state machine has no surface that opens them."*

**It is closed on real material, and the measurement is the report at
revision 8.** Not closed in the sense that a test asserts it, and not closed
in the sense that the code looks right: closed in the sense that **the
sequence was run on the pilot's own material, four times, and the report
came back every time** — written, cited, and `current`.

**What is closed:**

- The refusal's remedy can be carried out, step for step, on real material.
- The record's **binding** moves with its status, so the claim resolves at
  the bytes the source holds now.
- The **old verdicts stop counting** and the log says so.
- A task whose material moved produces **a report again**.

**What the measurement also says, and the owner is not obliged to like:**

- **The remedy is two passes, not one.** The relocation makes a record
  *claimable*; only the verify door or the attestation door makes it
  *citable*. A task that moved its material needs both. The report written
  between the two passes says the claim's status beside it — `(extracted)`
  — rather than stating it as established, and the gate's `unjudged_records`
  names it. **That is the tree's designed shape, and it is visible in the
  report a reader gets.**
- **The relocation does not re-verify and does not re-attest.** It returns
  the record to `extracted` and writes an honest `not_checked`. The old
  bytes' verdict stays in the log as history.
- **A relocation is refused on a record that has not drifted**, and it says
  in its own words that the ingestion must come first.

## 7. What the round could not measure, and why

- **No real model request was made.** The round's own rule, and the owner's
  money. The consent gate was therefore not driven: the copy reaches its
  abstention before the wire. The round therefore did not measure the
  consent gate's own behaviour, which the 2026-11-27 replay measured and
  this tree has not changed.
- **The material under `E:/trial-material/` was not read.** The product
  reads it; the window does not.
- **The pilot's own workspace was not modified.** The round ran on a copy.
  **Checked afterwards, by digest:** the pilot's `labcairn.db` still hashes
  to `b16a8fcf525a17ecfc36cd5382bd43d8f256849ba39bd09c0ca2301724899fac`,
  its `pilot-paper-002.docx` still hashes to
  `04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d` at
  8,805,237 bytes, and its report directory still holds `v1 v2` — the two
  revisions it had before the round.
- **The drift was made by a one-byte change, not by a real edit.** That is
  enough to move the digest and is what the drift door is about, but it is
  not a re-save of the manuscript by an editor.
- **The whole-suite test run was not done here.** This window adds one
  document and no test file, so the shard costs do not move; the run is the
  integrating session's.
- **The round's own scratch lives outside the repository**, under
  `E:/labcairn-local`, and is not named here: the external-path ledger
  (`docs/ci/external-paths.json`) requires every external path a record names
  to have **an entry of its own**, and this window does not own that ledger.
  The paths this record does name — `E:/labcairn-local/pilot-ws` and
  `E:/labcairn-local/tmp` — are both ledgered.
- **One thing the round found and did not chase.** The gate's own refusal
  for a record whose log holds no C1 verdict names the *anchor's* binding as
  the thing that moved, and the report's own door names the *source row's*
  digest. Both are the same fact read at two links of one chain, and the
  tree already says so in the refusal's own words ("the gate asks the record
  against the ledger, and this asks the ledger against the file"). The round
  did not look for a third link.

## 8. Where each number came

| the number | where it was read |
|---|---|
| the commit the round ran at | `git rev-parse HEAD` in this worktree, before the round |
| the tree the round ran against | the `.pth` file in this worktree's `.venv/Lib/site-packages/`, which names this worktree's `src/` |
| the digests | `sha256sum` on the copy's files, and the `sources inspect` / `sources ingest` output |
| the event count, the revision, the log, the bindings | read out of the round copy's database with `sqlite3` in read-only mode (`file:…?mode=ro`) |
| the gate's verdicts | the tree's own `evaluate_task` and `evaluate_records`, over a read-only SQLAlchemy engine on that same database |
| the report's contents and receipts | the `task report --json` output and the `report.json` files the round itself wrote |
| the exit codes | the commands' own status, read from the command |

## 9. The witnesses, and what this round did not add

**This round added none, and that is stated rather than implied.** The
relocation's own witnesses are named in §6.1 of the 2026-11-28 record —
`tests/test_claim_relocation.py` and
`tests/test_claim_relocation_surfaces.py` — and the gate's behaviour on a
rule-verified record is witnessed by
`tests/test_evidence_rule_verified_gate.py`. **This round measured what
those witnesses are about on real material; it did not add a property, and
it changed no test file.** Whether a new witness is wanted for *the round's
own finding* — that the remedy needs two passes, and that the report written
between them names the record as unjudged — is the owner's call, and the
round does not argue for it.

## 10. The commands, and their real results

Every command ran through this worktree's own console script,
`.venv/Scripts/labcairn.exe`, against the round's own copy under
`E:/labcairn-local/tmp`. The commands' **own** exit status is what the
tables above report; no status was read from a pipe.

| the command | exit | the result |
|---|---|---|
| `uv sync --frozen` (in this worktree) | 0 | the worktree-local `.venv`, whose `.pth` names this worktree's `src/` |
| `labcairn -w <copy> doctor --json` | 0 | revision `0035`, `at_head: true` |
| `labcairn -w <copy> task report --path report --json` | 0 | the baseline report, revision 3, `staleness: current` |
| `labcairn -w <copy> task report --path report --json` (material moved) | **3** | `report_evidence_refused` |
| `labcairn -w <copy> sources ingest --json` | 0 | the ledger's source row moves |
| `labcairn -w <copy> task claim-relocate <id> --json` | 0 | the record returns to `extracted`, re-bound |
| `labcairn -w <copy> task claim-verify <id> --check c1 --json` | 0 | `verified_by_rule`, C1 `pass` |
| `labcairn -w <copy> task claim-attest <id> --user local-user --note … --json` | 0 | `user_attested` |
| `labcairn -w <copy> task report --path report --json` | 0 | the report, written and cited |
| `labcairn -w <copy> task claim-relocate <other-task-id> --json` | **3** | `evidence_not_found` |
| `labcairn -w <copy> task claim-relocate not-an-id --json` | **3** | `invalid_arguments` |
| `POST /records/{id}/relocate` through the service | **200** | the same move, from the same layer |
| the same route, called twice | **403** | `arguments_invalid` |

**The encoding every one of those commands decoded.** The console commands
emit JSON, and the round read it as **UTF-8** — the material under the
pilot's source root is a Chinese-language manuscript, and its extracted text
is UTF-8 in the store. **Two of the round's own reads were wrong before
they were right**: a first attempt decoded a JSON file with the console's
own GBK code page and raised `UnicodeDecodeError: 'gbk' codec can't decode
byte 0xa7`, and the shell's redirection captured stdout in that same code
page, so a file that was written by `>` could not be read back as UTF-8.
**The fix was to have the probe write its own file in UTF-8**, with the
encoding named in the code that writes it, and every file the round's probes
wrote is UTF-8 by construction.

## 11. The round's own tree

- **`src/`: unchanged.** The relocation and the gate's behaviour were
  measured, not altered.
- **`tests/`: unchanged.** This round added a document and no test file, so
  the shard costs do not move.
- **The batch reviews and `docs/handoff/CURRENT.md`: untouched.**
- **The pilot's own workspace: untouched**, checked by digest in §7.
