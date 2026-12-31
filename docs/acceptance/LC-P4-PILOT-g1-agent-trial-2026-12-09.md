# LC-P4-PILOT — the workbench walked by an agent participant, and the G2-3 real suggestion read back

**Ticket:** LC-P4-PILOT (pilot execution, G1-2..G1-4 and G2-3's trial half).
**Date:** 2026-12-09.
**Tree:** `4a154ecb` (`main`), clean at the start of the walk
(`git status --short` printed nothing). Windows 11 Pro 10.0.26300, Python
3.12.13 (the checkout's `.venv`), Node 24.16.0, headless Edge over CDP.
**Workspace:** `E:/labcairn-local/pilot-agent-trial-2026-12-09/ws` — a copy,
made with `cp -a`, of the G1-1 rewalk's workspace
(`E:/labcairn-local/pilot-g1-rewalk-2026-12-08/ws`), `PRAGMA
integrity_check` = `ok`. The copy carried the earlier round's 14 feedback
rows, 4 accepted / 10 rejected decisions and 14 suggestions; the walk
opened a new round on the same source.
**Status:** measured, local evidence only. No commit, no push, no pull
request, no CI run, no external model request.

**The participant is an agent session, at the owner's direction.** The
owner decided on 2026-12-09 that an agent walk may stand in for the human
trial. This record is the agent's walk. It is **not** a person's usability
judgement, and nothing here says a person judged usability. The owner
decides which slot it fills.

## 1. What was walked, and how

The interface was driven the way it ships its page: the product's own
service served the built workbench (`web/dist`) from its own origin, which
is how the packaged app loads it (`packaged-ui-2026-12-08.md` section 5:
`loaded http://127.0.0.1:55873/`). The packaged app itself was not
re-launched; its measured items are that record's and are not re-claimed
here.

```
.venv/Scripts/labcairn.exe --workspace E:/labcairn-local/pilot-agent-trial-2026-12-09/ws \
  serve --host 127.0.0.1 --port 8031 --static-dir E:/LabCairn/web/dist
msedge.exe --headless=new --remote-debugging-port=9333 \
  --user-data-dir=E:/labcairn-local/tmp/agent-trial-2026-12-09/edge-profile \
  --window-size=1440,900 http://127.0.0.1:8031/#/manuscripts
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

`GET /health` returned 200 with origins `http://127.0.0.1:5173`,
`http://127.0.0.1:8031`, `http://localhost:5173`. The page was driven
through CDP with a small driver kept outside the repository
(`E:/labcairn-local/tmp/agent-trial-2026-12-09/cdp.mjs`); screenshots of
the import, review and apply screens are beside it
(`import-screen.png`, `review-desk.png`, `apply-screen.png`). No material
prose is quoted in this record.
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

The round was opened with the product's public commands, because the
interface has no screen that opens one:

```
labcairn papers grant-add     --project-id proj-agent-trial-2026-12-09 --granted-by pilot-owner
labcairn papers project-add   --project-id proj-agent-trial-2026-12-09 \
  --workspace-id ws-agent-trial-2026-12-09 --subject-pseudonym agent-trial-2026-12-09 \
  --consent-ref grant-proj-agent-trial-2026-12-09
labcairn papers version-add   --version-id ver-agent-trial-2026-12-09 \
  --project-id proj-agent-trial-2026-12-09 --source-id src-919c7c69423282ad \
  --version-label v08 --stage advisor_reviewed
labcairn papers feedback-record --project-id proj-agent-trial-2026-12-09 \
  --version-id ver-agent-trial-2026-12-09
```

`feedback-record` read 14 comments from the version's manuscript
(`comment_count` 14, feedback ids `fb-2fc39452a05865a4` ...
`fb-83d9024e746f909c`). The material is the same library draft the rewalk
used: 12,437,576 bytes, sha256
`bc41e3c21a085bb0b87a3a4b25a32e2e442da28d5dedce0f9036b5a335480e52`.
It entered the copy by being already in the workspace's source root; no
material was read from `E:/trial-material/`.

## 2. G1-2 — three columns and opinion location, on real data

All measurements at 1440x900, review desk (`#/review`), current round
`proj-agent-trial-2026-12-09 / ver-agent-trial-2026-12-09`.

| what was attempted | result |
|---|---|
| open the desk from the manuscript list (the "continue processing opinions" action on the manuscript card) | one hash change to `#/review`, desk drew |
| three-column layout | `.review-desk__left` 280 px, `.review-desk__manuscript` 540 px, `.review-desk__decision` 380 px; outline + 14 opinions in the left column, manuscript in the middle, decision in the right |
| click opinion 3 (anchor label `¶11`) | manuscript pane scrolled 0 -> 2470 px; opinion 3 became the active row; exactly **1** highlight (`mark`) in the manuscript |
| scroll the manuscript to paragraph index 78/79 | active opinion moved to opinion 9 (label `¶79`); still exactly **1** highlight |
| opinion list after the walk | 14 rows, each showing its anchor `¶N`, a verdict after decision, and a "process" trigger |

The three observations G1-2 asks for held: the click located the anchor,
the scroll switched the current opinion, and only the current opinion's
text was highlighted. No label had to be guessed: the outline, manuscript,
opinions, `¶N` anchor, "process" trigger, and the "all" / "pending"
filters all named what they did.

## 3. G1-3 — stage feedback, per transition

The stages were walked in order: task selected (the top-bar switcher),
manuscript list, review desk, suggestion loop, decisions, apply screen.

| stage | what the interface showed | measured |
|---|---|---|
| task entry | top bar names the task; manuscripts screen lists it with "14 opinions pending", then "14 opinions, all processed" and an "apply and export" action after the decisions | the count moved with the round's state |
| suggestion | loop panel: substitute is the default; the "generate suggestions" button ran | run record: mode `substitute`, model `substitute-model`, requests **14**, estimated tokens **1,929**, recorded **14**, skipped **0**, stop reason "none -- every pending opinion was processed"; 14 per-request entries |
| decisions | four verdicts per opinion ("accept", "reject", "partly accept", "mark as needing evidence") | 14 taken: 4 accepted / 10 rejected; the desk's pending count went 14 -> 0 |
| apply | heading "apply and export"; summary said 3 edits across 3 paragraphs, plus 1 opinion pending and 1 rejected | **the summary is the sample's, not the round's**: the correct-address preview of this round says applied 3, pending 0, rejected 10, affected paragraphs [8, 9, 11] |
| delivery | "four deliverables will be generated after applying" and the sample note | sample data standing even after the round had been applied (see section 5) |

**The phase rail did not describe the current round.** At every point of
this walk it read:

```
import: completed | locate: completed | generate: waiting | review: completed | apply: completed | deliver: completed
current stage: delivery (completed)
```

`GET /plan` agreed on the contradiction: `import` completed, `suggest`
**pending**, `apply` completed, `export` completed -- although 14
suggestions had been recorded in this round, and this round had not been
applied until section 5. The rail's "completed" on apply/deliver came from
the copy's earlier round; the task's plan is cumulative across rounds, so
a first-time reader sees a round that has generated nothing and applied
nothing, beside two stages marked done. This is the G1-3 finding: the
stage feedback is not the current round's.

## 4. G1-4 — approval, preview, failure and retry

| state | what was attempted | result |
|---|---|---|
| approval | selecting the external model in the loop | the radio is **disabled**; the panel says the external model is unavailable because the workspace's authorisation record (the provider and model the external model would use) was not supplied to the page, and without a provider's approval request there is nothing to ask. The substitute is the default. This workspace has no provider record, so the per-opinion consent walk was not exercised. |
| preview | opening `#/apply` | the screen's own preview request failed and the sample stood in; the note said so: the panels the service had not answered were taken from sample round `proj-lc-p4-cap / ver-baseline-04`, and a file exported by clicking there would be the sample's bytes. |
| preview, addressed correctly | `POST /review/preview` with the round's real material (`source_root_id` `source:0`, the docx key) | **200**: applied 3, pending 0, rejected 10, affected paragraphs [8, 9, 11] |
| failure | pressing the "apply the changes and generate the deliverables" button | refusal drawn in place: "The service refused this apply: path_refused -- application refused (path_refused): the workspace binds no root 'sources': no root 'sources' is bound to this workspace" |
| retry | none was produced | the substitute loop answered on its first attempt; the retry / switch-to-substitute controls exist in the loop panel but no failed run was reached in this walk |

The refusal's root is the finding: the apply screen sends the **sample
fixture's** material address (`sourceRootId: 'sources'`, `sourceKey:
'binding-sample.docx'` -- `web/src/views/deliveryRound.ts:32-39` merged
with the round's project and version in `DeliveryCenterView.tsx`) rather
than the round's own. The service log carries the same reason for the
screen's preview and apply attempts: `no root 'sources' is bound to this
workspace`. A first-time user is refused by the name of a root they never
chose, and cannot preview, apply or export a real round from the
interface.

## 5. The delivery centre, end to end

Because the interface cannot address a real round's material, the apply
and the deliverables read were driven through the product's own routes in
the page's session -- the same routes the screen calls, with the round's
real address:

- `POST /review/apply` -> **200**: 3 applied, 1 handover, 0 unresolved;
  output version `pv-01a25970-ed0d-76`, dossier
  `01a25970-ed2d-7cb0-b71d-245ac8680fb1`.
- `GET /review/deliverables?project_id=proj-agent-trial-2026-12-09&dossier_artifact_id=01a25970-ed2d-7cb0-b71d-245ac8680fb1`
  -> **200**, four deliverables: marked 12,433,957 B, clean 12,433,248 B,
  response_table 2,573 B, quality_report 1,993 B.
- Reloading `#/apply` afterwards still drew the sample: "four deliverables
  will be generated after applying", the sample paragraphs, and the
  sample note. The screen reads deliverables only for an apply committed
  in the same page session (`DeliveryCenterView.tsx:519`); a returned
  reader is not shown the round's own four files even when they exist.

So the path completes **through the product's routes** -- import (already
in the workspace), 14 opinions, 14 suggestions, 14 decisions, preview,
apply, four deliverables -- and the **interface** stops at the delivery
centre on this workspace: sample counts before the apply, a `path_refused`
refusal on the apply, sample data after it. The import screen is also the
shell's: in a plain browser its "choose a file..." button is disabled and
the page says why -- the page is not connected to the application shell,
so it cannot open the file chooser, and import must be opened in the
LabCairn desktop app. The packaged app carries the bridge; its OS file
dialog is not automatable by this agent and was not exercised.

## 6. G2-3's trial half -- the real suggestion, read back

The suggestion the earlier record left PENDING is now real. It was read
with the product's own read against the workspace's running service
(`http://127.0.0.1:8011`, task
`01a254a7-06d8-7fcb-af35-99c61e3be2a4`, matching the G2-3 workspace):

`GET /review/suggest/runs/01a2596b-5bb6-73f6-bb97-7328e9901629`

| field | value |
|---|---|
| mode | `real` |
| model id on the row | `MiniMax-M3.1-Flash` |
| requests made | **1** |
| tokens, estimated | **356** (**no measured usage in this run's provider report**) |
| approval | `01a2596b-5bac-71e3-9e2a-a038203ac60f`, `approval_spent: true` |
| suggestions recorded | **1** |
| opinions skipped | **4** |
| stopped reason | `request_budget` |
| started / finished | 2026-12-09T06:08:57.782063+00:00 / 06:10:25.294123+00:00 |
| duration | **87.51206 s** (the request entry: 87.39 s, 1 attempt) |

The suggestion row for opinion `fb-2a4b3c673186b67f`, read with
`GET /review/opinions?project_id=proj-01a254a7-7634-7cc0-8624-02b841344982&version_id=ver-01a254a7-7634-7cc1-834c-e3f6df640351`:

| field | value |
|---|---|
| author | `model:MiniMax-M3.1-Flash` |
| paragraph | 103 |
| old_text / anchor_text | 761 / 463 characters; the anchor is contained in old_text but is not its head |
| new_text | 817 characters |
| evidence_refs | **empty** |
| grounds | present; it states it names the cited work's own reported data, completes the second citation's title/volume/pages/DOI, and points the TEM claim at the manuscript's own figure |

**The judgement, stated by an agent participant.** The opinion asks for
the specific source of a citation to be supplied so a reader can verify
it. The suggestion does that and more: both cited works gain fuller
bibliographic detail (one with a DOI), the TEM statement is pointed at
the manuscript's own figure, and the grounds say what was changed and
why. It is readable, relevant and reviewable item-by-item (accept /
reject / partly accept). Two limits are recorded honestly: its
`evidence_refs` are empty, so the desk's citation trail says the
suggestion cites no materials, and the citations can be checked only by
reading the text; and the rewrite is 56 characters **longer** than the
span it replaces, so a reader who wanted the passage condensed still has
work to do. As a participant I would accept it after checking the two
citations, or accept it in part. That is an agent's judgement, not a
person's.

Two facts travel with the run, from the session that made it: the answer
completed only after the workspace's ceiling was raised to **16,384**
tokens -- at 6,089 the provider cut the answer and the loop fell back to
the substitute (the earlier truncated attempt recorded **6,558** measured
tokens) -- and **this run's provider report carried no measured usage**, so
the row's 356-token figure is LabCairn's own estimate.

## 7. What this walk did not do, and what it does not claim

- **The participant was an agent session, at the owner's direction,
  2026-12-09.** An agent's walk is not a person's usability judgement.
  The owner decides whether and how this fills G1-2..G1-4 and G2-3's
  trial half.
- The packaged app was not re-launched; its measured items remain
  `packaged-ui-2026-12-08.md`'s. The page walked is the same built
  workbench the installer loads, served from the service's own origin.
- Import was not clicked: the browser has no shell bridge (the screen
  says so), and the packaged app's OS file dialog is not automatable
  here. The documents were already in the workspace through the product's
  earlier import path.
- The interface could not complete preview/apply/export on this
  workspace because its apply body carries the sample fixture's material
  address; those three steps were completed through the product's own
  routes and are recorded as route evidence, not as interface evidence.
- The retry state was not exercised: the substitute run answered first
  time, and this walk made no external model request. The G2-3 real run
  is the authorising session's, read back only.
- No material prose, no request/response prose and no credential appears
  in this record. Counts, ids, routes, UI paraphrases and durations only.

## 8. The owner's signature (2026-12-09)

**The owner signed this record on 2026-12-09** as the trial evidence for
G1-2..G1-4 and for G2-3's trial half, at the owner's direction of the same
day. The signature accepts the walk as evidence; it records three things
with it:

- **The participant was an agent session.** The signature does not turn
  the walk into a person's usability judgement, and nothing in this record
  may be read that way.
- **The two interface gaps are signed as recorded findings, not as
  passed steps.** The phase rail did not describe the current round
  (G1-3), and the apply screen sent the sample fixture's material address
  so the interface could not complete preview, apply or export on a real
  round (G1-4). They remain open product defects.
- **The G2-3 trial half was read through the product**, from the real
  suggestion of run `01a2596b-5bb6-73f6-bb97-7328e9901629`; the walk made
  no external model request of its own.

Signed: owner, 2026-12-09. Operator of record: the parent session, at the
owner's direction; the participant statement above is unchanged.
