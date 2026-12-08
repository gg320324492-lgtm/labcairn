# LC-P4-PILOT - G1-1 re-walked on the repaired tree

**Ticket:** LC-P4-PILOT (pilot execution, the G1-1 path, re-walk).
**Date:** 2026-12-08.
**Tree:** `a777ca848ee9153b7b69d00f437d5016fa8a0245` (`main`), the main
checkout. Windows 11 Pro, Python 3.12.13 (the checkout's `.venv`).
**Status:** measured, local evidence only. No push, no pull request, no CI
run. The participant is still an agent and the suggestion run is still the
local substitute, so this record measures **system capability**, not real
usability, and it does not fill G1-2..G1-4. **On this tree the walked path
reaches the delivery centre: the export returns all four deliverables.**

## 1. What this run is, and what changed since 2026-12-07

The earlier walk
([LC-P4-PILOT-G1-1-agent-participant-2026-12-07.md](LC-P4-PILOT-G1-1-agent-participant-2026-12-07.md))
stopped at the delivery centre: `GET /review/deliverables` refused with
`403 limits_exceeded`. Its §5 named five findings, and §6 recorded a
dated fix table for each. This run re-walks the same path on the tree that
carries those fixes, and measures the four places that failed before:

| finding (2026-12-07) | commit | what this run measured |
|---|---|---|
| export refused over 1,000,000 bytes | `3fb7042c` | `GET /review/deliverables` **200**, four deliverables, largest 12,433,751 B |
| `quality` `edit_scope` failed (7 vs 8) | `f0272aa0` | `edit_scope` **passed**; all six checks passed |
| seam handed back 3 of 4 accepted paragraphs | `bad6657d` | **2 of 4** accepted edits applied, **2** handed over |
| round opened only through the application layer | `bfa82d3f` | round opened with `labcairn papers grant-add / project-add / version-add / feedback-record` |

The material is different from the 2026-12-07 walk, on purpose: this run
used a real commented draft from the material library rather than a
derived, agent-annotated copy. The library is the owner's own corpus
(`E:/labcairn-local/materials-library/`), and the product's import bridge
copied it into the workspace's first source root. **The advisor comments
are the library's own**; no comment layer was authored for this run. The
per-item verdicts are still the agent's, which is what "agent
participant" means and is counted in section 6.

## 2. The material

- File: `corpus-1-mn-bubbles/versions-chinese/v08-chinese-draft.docx`
  (the corpus the pilot read, per the library's `README.md`).
- Bytes: 12,437,576; sha256
  `bc41e3c21a085bb0b87a3a4b25a32e2e442da28d5dedce0f9036b5a335480e52`.
- Word comments: 14; every one was read into the round.
- Entered through the product's own import bridge
  (`shell/src/manuscript-import.mjs`, `importSelectedFiles`) and the
  product's CLI (`task create`), never by a hand copy. The ingest's
  `content_sha256` equals the file's digest above.

## 3. The walk, step by step

| step | route or command | result |
|---|---|---|
| init | `labcairn --workspace <ws> init --json` | workspace, store revision `0037`, policy digest `49a71194...` |
| doctor | `labcairn --workspace <ws> doctor --json` | workspace initialised, db at head, 7 default rules |
| Step 0 policy | four allow rules appended to `<ws>/.labcairn/policy.json` | doctor prints 11 rules; digest `82f9c9b7...` |
| import | import bridge, headless | `status: imported`, `v08-chinese-draft.docx`, not renamed |
| task create | `labcairn task create ... --source-dir materials --json` | task `01a2518f-5739-7d40-b4ae-649c54e01980`, one bound source |
| digest check | `labcairn sources inspect --source src-919c7c69423282ad --json` | sha256 matches section 2, 12,437,576 B, readable |
| grant | `labcairn papers grant-add --project-id proj-g11-rewalk-2026-12-08 --granted-by pilot-advisor --json` | `grant-proj-g11-rewalk-2026-12-08`, `store_read`, `read` |
| project | `labcairn papers project-add --consent-ref grant-... --json` | `proj-g11-rewalk-2026-12-08`, consent_ref holds |
| version | `labcairn papers version-add --version-id ver-g11-rewalk-2026-12-08 --source-id src-... --json` | version row, `source_content_sha256` equals the ingest digest |
| feedback | `labcairn papers feedback-record --json` | **14 comments**, 14 feedback ids |
| rounds | `GET /review/rounds` | **200**, one round |
| opinions | `GET /review/opinions?project_id=...&version_id=...` | **200**, 14 opinions, 14/14 `location_state=located`, 14/14 `anchor_status=resolved` |
| suggest | `POST /review/suggest`, `mode=substitute` | **201**; 14 requests, 14 recorded, 0 skipped, 1,929 est. tokens, no stop reason, 0.061 s |
| decisions | `POST /review/decision` | 14 calls, all **200**; 4 accepted, 10 rejected |
| preview | `POST /review/preview` | **200**; applied 2, pending 0, rejected 10, paragraphs 8 and 11 |
| apply | `POST /review/apply` | **200**; 2 applied, 2 handovers, 0 unresolved; output version and dossier minted |
| quality | `GET /review/quality?...&dossier_artifact_id=...` | **200**; six checks, six passed |
| export | `GET /review/deliverables?project_id=...&dossier_artifact_id=...` | **200**; four deliverables |

The four public `papers` commands are `bfa82d3f`'s surface
(`src/labcairn/cli/commands.py`; witnesses in `tests/test_cli.py`). The
round they write is the same round `GET /review/rounds` and
`GET /review/opinions` read back, which is what fixes the second blocker
of the earlier record.

## 4. The evidence, as ids, digests and counts

- **Task:** `01a2518f-5739-7d40-b4ae-649c54e01980`; source
  `src-919c7c69423282ad`, 12,437,576 B.
- **Project / version:** `proj-g11-rewalk-2026-12-08`,
  `ver-g11-rewalk-2026-12-08`.
- **Suggestion run:** `01a25190-b172-72e3-8b8e-18461fd3652f`,
  `substitute-model`, 14 requests, 14 suggestions, 1,929 tokens.
- **Decisions:** 14 recorded; 4 `accepted`, 10 `rejected`.
- **Preview:** applied 2, pending 0, rejected 10, affected paragraphs
  `[8, 11]`; original sha256 `bc41e3c2...`; marked `24b273c6...`,
  12,433,751 B; clean `6943b98e...`, 12,433,157 B.
- **Apply:** yes to `fb-17b5388546fb432d` (paragraph 8) and
  `fb-27fc73d322dcbf08` (paragraph 11); output version
  `pv-01a25190-bd2c-73`; edge `ve-01a25190-bd2d-7c`; receipts
  `01a25190-bbd7-7a5f-a86d-1b04175e470e` (marked) and
  `01a25190-bc9c-71ce-9509-00a40582b78f` (clean); dossier
  `01a25190-bd42-7292-88a7-1345fee17728`. The apply's marked and clean
  digests equal the preview's.
- **Handovers:** 2 — `fb-3dae2eaa614d83ca` and
  `fb-43cb3b16140b6081`, both `text_not_located`, both paragraph 8:
  *"no unbroken sequence of plain runs in paragraph 8 carries the whole
  text the edit names: the seam replaces whole runs, never part of one"*.
- **Quality:** `opinion_coverage`, `suggestion_correspondence`,
  `edit_scope`, `evidence_complete`, `response_table_consistency`,
  `report_binding` — all `true`.
- **Export:** 200; four deliverables, each sha256 computed from the
  exported bytes and equal to the byte-for-byte file the export names:

| kind | bytes | sha256 |
|---|---|---|
| marked | 12,433,751 | `24b273c661f9244810114bb84a8e0a908be71561ab648a0cb818ed8a2f3d05b5` |
| clean | 12,433,157 | `6943b98e679cfe6239ca9dee3a4f774e77d23f0275e403fe5a266a5c8546427c` |
| response_table | 2,930 | `9ac947b5da8129cf123f9db166ef9dcf8262a26ba2159b3296203c2ccdf86392` |
| quality_report | 2,526 | `667f657ec3b336d0e220d9af54b9c01d87e1bf36b698d430967f0a46b374ec0b` |

## 5. Comparison, finding by finding

1. **Export.** Not refused. `MAX_EXPORT_ARTEFACT_BYTES = 64_000_000`
   (`src/labcairn/application/review.py:94`) reads the 12.4 MB drafts
   under the export's own artefact bound, which `3fb7042c` separated from
   the 1,000,000-byte per-read ceiling; the witnesses are in
   `tests/test_apply_cancel_recover.py` and
   `tests/test_workspace_boundaries.py`. **The delivery-centre leg now
   completes.**
2. **`edit_scope`.** Passed. `f0272aa0` converts the reader's paragraph
   index at every seam boundary (`src/labcairn/application/review.py`,
   `src/labcairn/application/model_suggestions.py`,
   `src/labcairn/editing/drafts.py`, `src/labcairn/papers/binding.py`,
   `src/labcairn/reports/response_table.py`; witnesses in
   `tests/test_review_api.py`, `tests/test_binding_loop.py`,
   `tests/test_model_suggestions.py`). The earlier 7-vs-8 disagreement
   did not recur.
3. **Seam.** Improved but not complete: 2 of 4 accepted edits applied
   (was 1 of 4), 2 handed over (was 3). `bad6657d` lets the seam write
   across a sequence of plain runs (`src/labcairn/editing/drafts.py`;
   witness `tests/test_docx_edit_fidelity.py`). The remaining two
   refusals are the boundary rule still refusing, not a lost edit: the
   apply reports them as handovers with a next action, and `unresolved`
   is empty. **A reviewer still would not get every accepted edit
   applied on this paragraph; the round says so rather than dropping
   them.**
4. **The round's public surface.** `bfa82d3f` removed the application-layer
   step. The 14 opinions were written by `papers feedback-record`, and
   the project, version and grant by their own commands. The round the
   desk reads is the round those commands wrote.
5. **Policy.** The default policy still does not carry the round's four
   capabilities. The runbook's Step 0 now documents the four allow rules,
   and `doctor` is the check that they load; this run needed exactly
   those four, not the five the 2026-12-07 walk discovered (the fifth,
   `artifact.read`, names no registered capability and is inert).

## 6. Manual and substituted steps

The earlier record counted four out-of-band steps. Against that list:

1. **Advisor comments authored by an agent script** — **removed**. The
   comments are the library draft's own 14 Word comments.
2. **Derived copy registered unsigned** — **removed**. No derived copy
   was made; the library draft was imported as it is. The checklist's
   registration gate for `pilot-paper-002` is not exercised by this run.
3. **Round written through the application layer** — **removed**.
   `papers grant-add/project-add/version-add/feedback-record` did it.
4. **Workspace policy extended** — **remains, and is documented**. Four
   allow rules were appended to the workspace's own policy (Step 0 of
   the runbook). It is an operator preparation with a stated reason, not
   a discovery made mid-walk.

Two substitutions remain and are stated plainly: **the per-item verdicts
are the agent's**, and **the suggestion run is the local substitute
model**; no material left the machine and no approval was spent. The
manual out-of-band count is therefore **one**, down from four.

## 7. What this run does not verify

- **A real model.** The suggestion run was `substitute`. A real request is
  measured elsewhere and is not claimed here.
- **Human usability.** G1-2..G1-4 need a person at the workbench. An agent
  walking the routes cannot fill them.
- **The packaged build.** This ran from the checkout's `.venv`, not from
  an installer.
- **The registered pilot copy.** The material was the library's own
  draft, not `pilot-paper-002`; the signed registration gate was not
  exercised.
- **The two handed-over edits.** They were not applied; the seam refused
  them by its boundary rule.

## 8. What G1-1 now says

G1-1's condition is *task entry through to the delivery centre, in one
workspace*, and its coverage kind is *system capability, confirmed on
real data by the trial*. On this tree that path was walked end to end:
task selected and bound, 14 opinions read and located, the suggestion
loop run, 14 decisions recorded, preview and apply completed with a
matching dossier, all six quality checks passed, and **all four
deliverables exported and digest-checked against the published drafts**.
The leg that refused on 2026-12-07 no longer refuses. **G1-1's
system-capability condition is met on this tree.**

What that sentence does not say: it does not say the seam applies every
accepted edit (it applies 2 of 4 here and hands the rest to a person with
a reason), it does not say a person finds the workbench usable, and it
does not fill G1-2..G1-4. The gate as a whole stays PENDING until those
are measured by a human trial.

## 9. How to re-run

The run is reproducible from the library draft and section 3's commands.
The scratch drivers and the HTTP responses live in the run's own
directory under the local run area, outside the repository
(`E:/labcairn-local/pilot-g1-rewalk-2026-12-08/`); the workspace lives
there too. The repository holds this record's ids, digests and counts
only, never the material's bytes.
