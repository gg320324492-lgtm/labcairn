# LC-P4-PILOT - G1-1 walked by an agent participant

**Ticket:** LC-P4-PILOT (pilot execution, the G1-1 path).
**Date:** 2026-12-07.
**Tree:** `82749ef6f9c4aa0dc268dc8e8beea40f003456eb` (`main`), worktree
`.claude/worktrees/frosty-shamir-d270ef`. Windows 11 Pro, Python 3.12.13
(a worktree-local `.venv` from `uv sync --frozen`).
**Status:** measured, local evidence only. No push, no pull request, no CI
run. **G1-1 is not decided by this run: its last leg, the delivery-centre
export, refused, so the path did not reach the delivery centre.** The
participant was an agent, not a person, so this record measures system
capability and says nothing about real usability.

## 1. What this run is, and what it is not

The owner instructed that the pilot be walked with the agent as the
participant: the agent first wrote advisor comments, then walked the
reader's path through the product. **This is a capability trial, not a
usability trial.** It can show that the machinery carries a paper through
import, opinions, suggestions, preview, apply and the delivery-centre
attempt; it cannot show that a person finds the interface usable, and it
cannot fill G1-2. **G1-2 remains PENDING, and this record must not be read
as evidence about it.**

The registered copy is `pilot-paper-002` (signed 2026-11-25, all items
A-1..A-7, B-1..B-4, C-1..C-4, D-1..D-5 `pass`). Its registered
`comment_count` is **0**: the copy carries tracked changes but no Word
comments, and the review loop reads comments. The trial therefore needed an
annotated derivative.

## 2. The substituted material, stated plainly

Two substitutions were made, both outside the product, both counted in
section 7.

1. **The advisor's comments are agent-authored.** A script copied the
   registered bytes to a new file and added five Word comments at the five
   longest body paragraphs. The script inserted only the comment layer
   (`word/comments.xml` and the range markers in `word/document.xml`); it
   changed no body text and no revision mark. The comment author is the
   role label `advisor`, and the five bodies are generic review remarks in
   the material's language. **No manuscript sentence was read into the
   agent's context or into this repository.**
2. **The annotated copy is a derived, unsigned material.** Its sha256
   differs from the signed copy's, so the owner's D-6 signature does not
   cover it. A derived registration record was written with the product's
   own tool (`create`, checklist result empty) and checked without
   `--require-signed`; the check says the record holds. **The derived
   copy has not been signed by the owner, and this record does not claim
   that it has.**

### The desensitisation re-check on the annotated copy

Run with `scripts/pilot_desensitisation_check.py` against the
pre-desensitisation source registered in `origin_sha256`.

| item | verdict | reading |
|---|---|---|
| A-1 author names | undecided | author and last-modified-by properties empty |
| A-2 affiliations | undecided | 0 address-shaped hits in copy and original |
| A-3 project identifiers | undecided | 0 project-number-shaped hits; a miss is not a verdict |
| A-4 table/figure numbering | undecided | 155 paragraphs in copy and original |
| A-5 headers/footers | pass | 0 header/footer parts |
| A-6 identity metadata | undecided | built-in properties blank; comment authors are role labels |
| A-7 embedded identifiers | pass | the file name carries the material id |
| B-1 advisor annotations | **fail** | copy holds 5 comments, the original holds 0 |
| B-2 revision marks | pass | 96 insertions, 17 deletions, 85 format changes, equal |
| B-3 heading outline | pass | equal visible text |
| B-4 revision positions | undecided | revision marks present |
| C-1 comment text readable | pass | 5 comments, 146 characters |
| C-2 markup authors are role labels | pass | comment and revision authors are role labels |
| C-3 revision text readable | pass | 96 insertions and 17 deletions readable |
| C-4 comment anchors intact | pass | 5 of 5 anchored |

**B-1 fails by construction of this substitution, not by a defect in the
signed copy.** The checklist's B-1 compares the copy's annotation count
with the pre-desensitisation original's; the original holds no Word
comment, and the agent added five. The failure is recorded rather than
explained away: the annotated derivative is not the copy the owner
signed.

## 3. The walk, step by step

The workspace was created fresh for this run under the local run area
(outside the repository; its path is not named here). The material entered
through the product's own import bridge
(`shell/src/manuscript-import.mjs`, `importSelectedFiles`) rather than a
hand copy, and was then ingested by the product's CLI.

| step | route or command | result |
|---|---|---|
| signed-copy gate | `pilot_material_registration.py check ... --require-signed` | exit 0, the record holds |
| derived-copy gate | `pilot_material_registration.py create` then `check` | the record holds; the checklist result is empty |
| workspace | `labcairn init`, `labcairn doctor` | schema 0037, workspace ready |
| import | product import bridge, headless | `status: imported`, target `pilot-paper-002-annotated.docx` |
| task create | `labcairn task create --source-dir materials --json` | task `01a24eba-1955-7439-9eec-8dae1c8ca6b3`, one bound source |
| digest check | `labcairn sources inspect --json` | sha256 `839e814161a94a6fca140bc9fa7f49abbc9f46b0cc05bcd3a949ca945322345a`, 8,806,015 bytes |
| round | `GET /review/rounds` | one round: project and version ids match the store |
| opinions | `GET /review/opinions` | 5 opinions, 5 anchored and located |
| suggestions | `POST /review/suggest`, `mode=substitute` | 201; 5 requests, 5 recorded, 0 skipped, 370 estimated tokens, no stop reason |
| decisions | `POST /review/decision` | 4 accepted, 1 rejected |
| preview | `POST /review/preview` | 200; applied 1, pending 0, rejected 1, affected paragraph 7 |
| apply | `POST /review/apply` | 200; output version, edge, two receipts and dossier minted |
| quality | `GET /review/quality` | 200; 6 checks, 5 passed, `edit_scope` failed |
| export | `GET /review/deliverables` | **403 `limits_exceeded`** |

The suggestion run was the local substitute, not the authorised model.
**No material left the machine, and no approval was spent.** The real-mode
path is not re-run here; the earlier record
`LC-P4-PILOT-real-request-2026-11-25.md` is where a real request is
measured, and this record does not claim a second one.

## 4. The evidence, as ids, digests and counts

- **Base signed copy:** sha256 `04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d`, 8,805,237 bytes.
- **Annotated derived copy:** sha256 `839e814161a94a6fca140bc9fa7f49abbc9f46b0cc05bcd3a949ca945322345a`, 8,806,015 bytes; 18 pages, 11,710 words, 7 figures, 1 table, 5 comments, 113 revision marks, 9 headings (the counts the derived record holds).
- **Imported source:** `src-ba1f0cc3d51ded78`; ledger digest equals the derived copy's digest.
- **Project / version:** `proj-01a24eba-749d-79fd-a3be-3e448cf28552`, `ver-01a24eba-749d-79fe-9e57-d7e4765f66d6`.
- **Feedback ids:** `fb-29d3f44798fa53b6`, `fb-d784abc663c8c8d9`, `fb-4dd10f2547485c83`, `fb-62d6cd6330e05fd1`, `fb-abc9b8b0ebc7ee3e`.
- **Suggestion run:** `01a24ebd-a077-7fa4-bc1e-6e5df581992f`, mode `substitute`, model `substitute-model`.
- **Preview and apply agree:** marked draft sha256 `7de4bb5c02f8090c0218dee45d63fc759b26df79767b159ef7fbef3d5d2104e3` (8,806,259 bytes), clean draft sha256 `34a4ac427dd23c8bc6c12790a2528f8d1aeeeba18140b602f6fabd27b14f1780` (8,806,116 bytes). The preview's two digests equal the apply's two, which is the preview's own witness.
- **Apply:** applied 1 (`fb-29d3f44798fa53b6`), handovers 3, unresolved 0. Output version `pv-01a24ebd-b19b-7e`, edge `ve-01a24ebd-b19c-7d`, marked receipt `01a24ebd-ade1-7933-b0ef-07624c7e87a9`, clean receipt `01a24ebd-b009-76ed-9b7d-e6b21f9581b9`, dossier `01a24ebd-b1b1-7c56-8b14-839e2e6cacfb`.
- **Quality:** `opinion_coverage`, `suggestion_correspondence`, `evidence_complete`, `response_table_consistency` and `report_binding` pass; `edit_scope` fails with `expected 8, actual 7` for `fb-29d3f44798fa53b6`.
- **Export refusal:** 403 `limits_exceeded`; the marked artefact is 8,806,259 bytes, over the 1,000,000-byte bound one read may take.

The gate evidence collector (`scripts/pilot_gate_evidence.py`, dry run
against this workspace and service) reads the same fact: **G1-1 FAIL -
"the closed binding refused to export its deliverables, so the path did
not reach the delivery centre"**. Its G2-2 and G2-5 slots fail for the
same export refusal, and its G2-3 slot is `UNKNOWN` because the run's
mode is `substitute`.

## 5. Findings

### Blocker - the delivery-centre export cannot read this paper

`GET /review/deliverables` reads the marked and clean drafts through the
artefact layer, whose `fs.read` bound is 1,000,000 bytes per read. Both
drafts are over 8.8 MB, so the export refuses with `limits_exceeded`
before returning any of the four deliverables. **The G1-1 path therefore
stops at the delivery centre on the pilot paper**, and the four
deliverables were not exported by this run. A reviewer sees the refusal
from the product's own route; nothing was worked around.

### Blocker - no public surface creates the round a human would work on

`record_project`, `record_version` and `record_feedback` have no CLI
command and no API route; `access_grants` has no writer either. The
review desk reads `/review/rounds`, but nothing a participant can reach
creates that round. This run opened the round with the application layer
(the same functions the product's tests use), which is a manual
out-of-band step a human participant could not perform. A human-run pilot
would stop here.

### Blocker - the default workspace policy does not permit the round

`labcairn init` writes a policy with no `source.read` rule and no write or
read rule for `revisions/**` under the output root. Recording comments
refused with `source.read`; applying refused with `fs.write`, then
`artifact.write`; the export then refused with `fs.read`. Three
successive rules were added to the workspace's own policy before the
apply ran: `source.read` on the material, and `fs.write`, `artifact.write`,
`artifact.read` and `fs.read` on `revisions/**` in the `output` root. The
runbook does not mention this preparation. **A participant following the
runbook as written cannot close a round.**

**Correction, 2026-12-08.** One rule in that list is inert. The registry
registers no capability id `artifact.read`, so an allow rule for it can
never match and the export's operative refusal was `fs.read`. The round
needs **four** rules, not five: `source.read` on the material, and
`fs.write`, `artifact.write` and `fs.read` on the output root's
`revisions/**` key. The list above is left as the walk measured it;
a participant copying it should drop `artifact.read`. The read-only review
of this gap
([`LC-P4-PILOT-runbook-policy-gap-review-2026-12-07.md`](LC-P4-PILOT-runbook-policy-gap-review-2026-12-07.md))
§3 measured the registry, and the runbook's step 1 now carries the four
rules as the Step 0 preparation.

### Serious - the quality report's edit-scope check disagrees with the anchor

`edit_scope` fails: the applied edit lands at paragraph 7 while the
opinion's anchor expects paragraph 8. The other five checks pass. The
anchor's paragraph number and the seam's paragraph number are not the same
coordinate, and this is measured, not inferred.

### Serious - the seam cannot rewrite most of this paper's paragraphs

Three of the four accepted suggestions were handed over by the rewrite
seam: two as `text_not_located` (no plain run in paragraphs 73 and 102
carries the whole text the edit names) and one as
`paragraph_holds_no_plain_run` (paragraph 82). The paper carries 113
revision marks, so many paragraphs are not a single plain run. This is the
seam's stated refusal, and it is recorded because it means a reviewer on
this paper sees one applied change and three handovers from four
acceptances.

### Recorded, not fixed - the annotated derivative fails checklist B-1

As section 2 says, B-1 compares annotation counts to the original, and the
agent's five comments are the difference. The signed copy itself is
unchanged and still passes its own registration check.

## 6. What G1-1 now says

The condition asks that a task entry carry the paper through to the
delivery centre in one workspace. **This run reaches the apply and stops
at the export.** G1-1 is therefore **not PASS**: the delivery-centre leg
is refused by the product, on the pilot paper, for a size bound that the
pilot paper exceeds. The gate remains PENDING until the export reads the
pilot's drafts or the bound is raised by an owner decision.

**What the run does show, on system capability:** the import path,
digest comparison, round listing, opinion reading, substitute suggestion
loop, per-opinion decisions, preview, apply, output version, edge,
receipts and dossier all worked, and the preview's digests equal the
apply's. **What it does not show:** real-model suggestions on this
derivative (mode `substitute`), a human's usability judgement (G1-2), or
a successful delivery-centre export. **The participant was an agent, and
G1-2 remains PENDING.**

**The verdict stands as written; the three findings under it were fixed
the same day.** The paragraph above is a snapshot of the tree this walk
ran on, and it is not rewritten. A reader planning the next walk needs to
know what has moved since:

| Finding (§5) | Fixed by | What it means for a re-walk |
|---|---|---|
| the export cannot read this paper | `3fb7042c` — the export passes `MAX_EXPORT_ARTEFACT_BYTES` (64,000,000) on all three reads instead of the capability's 1,000,000-byte default | the delivery-centre leg no longer refuses on size; the four deliverables are reachable |
| no public surface creates the round | `bfa82d3f` — a `papers` command group (`grant-add`, `project-add`, `version-add`, `feedback-record`) | §7 step 3 is no longer a manual out-of-band step |
| the default policy does not permit the round | the runbook's Step 0, and the policy-gap review §3 | §7 step 4 becomes a documented preparation rather than a discovery |
| `edit_scope` disagrees with the anchor | `f0272aa0` — the 0-based reader index is converted at every boundary that needs the seam's 1-based ordinal | the check should pass where it failed at paragraph 7 vs 8 |
| the seam rewrites one paragraph in four | `bad6657d` — an edit now names an unbroken sequence of plain runs | the two `text_not_located` handovers should locate; `paragraph_holds_no_plain_run` may still refuse, and that is the seam's stated limit |

**None of the five makes G1-1 PASS by itself.** The gate asks for a walked
path on real material, and the walk that would answer it is the one this
table unblocks, not this table.

## 7. Manual out-of-band steps

Counted here because the runbook's trial measures include "the count of
manual out-of-band steps".

1. The five advisor comments were written into a derived copy by an agent
   script rather than by a person in Word.
2. The derived copy was registered and checked unsigned; the owner's
   signature covers the base copy only.
3. The project, version, access grant and review round were written
   through the application layer; no public surface offers them.
4. The workspace policy was extended with four capabilities the default
   policy lacks.

## 8. How to re-run

The run is reproducible from the registered base copy and the steps
above. The scratch drivers, the registration record, the check reports
and the HTTP responses live in the run's own directory under the local
run area, outside the repository. The material itself stays under the
authorised storage root. The repository holds this record's ids, digests,
counts and paths only.
