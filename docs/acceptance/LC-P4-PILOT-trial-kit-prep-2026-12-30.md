# LC-P4-PILOT — trial kit preparation record

**Ticket:** LC-P4-PILOT (pilot preparation, trial kit)
**Date:** 2026-12-30.
**Tree:** base `190959e102e0857ae63d2393ca75823cf0221c6f` on branch
`docs/pilot-kit-prep-2026-12-30`, Windows x86_64.
**Status:** local preparation evidence only. No push, no pull request, no CI
run, no merge. No real-model request was sent.
**Material id:** `pilot-paper-002`.
**Workspace:** `E:/labcairn-local/pilot-kit-2026-12-30/workspace`, task
`01a2c4a5-8dce-7ced-8f26-074b4a61e82d`.

**What is claimed here.** The signed registration holds on the registered
copy; a fresh trial workspace was initialised and doctored; the copy was
placed at its registered path under the workspace source root; task, source,
paper project, version and round records were created through the product's
own CLI and read back; the registered counts were re-measured on the imported
copy and agree; and read-only service probes answered without sending a model
request. The preparation also fixes what is ready for the trial and what waits
for the owner, the advisor or the participants.

**What is not claimed.** This record is not the trial run and does not fill
any runbook evidence slot. No real-model request was made (runbook step 3),
no substitute suggestion run was recorded as a trial result, no participant
observed the stage or read an opinion (steps 4 and 5), and no feedback form
was handed out or signed (step 12). No installer was launched and no
participant session was held.

**The boundary this record obeys.** Ids, digests, counts, dates, paths and
model names only. No sentence of the manuscript, no comment or revision-mark
prose, and no credential, key or provider secret was read, copied or printed.

## 1. The registration gate

The registered copy was checked with the product's own registration script
in its signed mode:

```
PYTHONPATH=src python scripts/pilot_material_registration.py check \
  docs/pilot/registrations/pilot-paper-002.json \
  --copy "E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx" \
  --require-signed
```

Exit code **0**; verdict: *docs/pilot/registrations/pilot-paper-002.json: the
record holds*. The record's part D is signed by `owner` on 2026-11-25, and
its checklist `applies_to_sha256` is
`04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d`.

| Reading | Value |
|---|---|
| Registered copy | `E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx` |
| Bytes | 8,805,237 |
| sha256 | `04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d` |
| Format | `docx` |
| Registration `authorisation.expires_at` | `2026-12-24T00:00:00+00:00` |
| Registration grant | `grant-model-suggestions-pilot/LC-P4-PILOT` over `pilot/LC-P4-PILOT/desensitised-copy/**` |

The registration check was run before any workspace action, as runbook step
1 requires. No registration failure was bypassed.

## 2. The fresh workspace and step 1

The workspace was created outside the repository with the product's own
`init` and checked with `doctor`:

| Reading | Value |
|---|---|
| Workspace | `E:/labcairn-local/pilot-kit-2026-12-30/workspace` |
| `init --json` exit | 0 |
| Migration revision | `0047` |
| Source dirs | `["materials"]` |
| Policy digest | `a6ea1c0097f80a6bcb1deaa04b8a0c274a44ed57b82db9d74fadcaca8b558b01` |
| `doctor` exit | 0 |
| `doctor` providers | `none configured` |
| `doctor` rules | 9 |

The registered copy was copied into the workspace at its registered
root-relative path, `materials/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx`.
The source file and the workspace copy both measure 8,805,237 bytes and
sha256 `04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d`.

Task creation ran through the CLI:

```
labcairn --workspace E:/labcairn-local/pilot-kit-2026-12-30/workspace \
  task create --title "Pilot revision round" \
  --objective "One desensitised paper through the full revision loop." \
  --criterion "Four deliverables bound to one task, input version and output version." \
  --source-dir materials --json
```

Exit code **0**. The task record carries:

| Field | Value |
|---|---|
| Task id | `01a2c4a5-8dce-7ced-8f26-074b4a61e82d` |
| Title | `Pilot revision round` |
| Bound source ids | `["src-0ac499ea4d3a7d82"]` |
| Created at | `2026-12-30T01:51:53.806340Z` |
| Updated at | `2026-12-30T01:51:53.839342Z` |

`sources inspect` exited **0** and returned the source record:

| Field | Value |
|---|---|
| Source id | `src-0ac499ea4d3a7d82` |
| Kind | `docx` |
| Workspace-relative path | `materials/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx` |
| Root-relative key | `pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002.docx` |
| Content sha256 | `04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d` |
| Size | 8,805,237 bytes |
| Readability | `readable` |
| Ingested at | `2026-12-30T01:51:53.839342Z` |
| Identifiers | `[]` |

## 3. Step 2 checks and the round record

`task status --json` exited **0**: stages 0, runs 0, artifacts 0, approvals 0,
last_event_seq 2.

To give the later steps the input version and round record they name, the
paper commands were run as non-human preparation (not as trial results):

| Command | Exit | Result |
|---|---|---|
| `papers grant-add` | 0 | `grant-proj-pilot-paper-002-2026-12-30`, permission `store_read`, purpose `read`, granted_by `pilot-kit-prep`, granted_at `2026-12-30T01:53:13.054829+00:00`, scope `proj-pilot-paper-002-2026-12-30/**`, no expiry |
| `papers project-add` | 0 | `proj-pilot-paper-002-2026-12-30`, workspace `ws-pilot-kit-2026-12-30`, subject pseudonym `pilot-paper-002`, consent_ref `grant-proj-pilot-paper-002-2026-12-30` |
| `papers version-add` | 0 | `ver-pilot-paper-002-2026-12-30`, project `proj-pilot-paper-002-2026-12-30`, raw label `pilot-paper-002.docx`, stage_candidate `unknown`, status `unresolved`, source digest `04cc31be…a6172d` |
| `papers feedback-record` | 0 | comment_count **0**, feedback_ids `[]` |

The version record therefore names the input version
`ver-pilot-paper-002-2026-12-30`; its `unknown` stage and `unresolved`
status are the CLI defaults and were not changed by this preparation.

## 4. Counts, re-measured on the imported copy

The registration's `metadata` counts were compared with measurements taken
on the imported workspace copy:

| Count | Registered | Measured on imported copy | Note |
|---|---:|---:|---|
| Format | `docx` | `docx` | agree |
| Bytes | 8,805,237 | 8,805,237 | agree |
| Pages | 18 | 18 | agree |
| Words | 11,710 | 11,710 | agree |
| Figures | 7 | 7 | agree |
| Tables | 1 | 1 | agree |
| Comments | 0 | 0 | agree |
| Revision marks | 113 | 113 | agree; 96 insertions and 17 deletions |
| Heading count | 9 | not re-derived | registration only |
| Heading outline sha256 | `6cd62cc49106407f14085bdff7f1fe85ac4078792a24547a40edf47b50922fab` | not re-derived | registration only |

Every count the registration carries and this preparation re-measured agrees.
The heading outline digest is recorded as unverified here rather than claimed.

## 5. Read-only service probes

A service was started on a free loopback port against the fresh workspace and
read only; it was terminated after the probes. No model request was made.

| Route | Status | Reading |
|---|---|---|
| `GET /health` | 200 | task_id `01a2c4a5-8dce-7ced-8f26-074b4a61e82d` |
| `GET /task` | 200 | task `01a2c4a5-8dce-7ced-8f26-074b4a61e82d`, bound source `src-0ac499ea4d3a7d82`, revision 1 |
| `GET /sources/src-0ac499ea4d3a7d82` | 200 | source metadata for the imported copy |
| `GET /review/rounds` | 200 | count 1: project `proj-pilot-paper-002-2026-12-30`, version `ver-pilot-paper-002-2026-12-30`, created_at `2026-12-30T01:53:20.464900+00:00` |
| `GET /review/opinions` | 200 | opinion_count **0** |

## 6. Authorisation, configuration and the copy's comment shape

**Signed model authorisation.** `docs/plans/LC-P4-PILOT-model-authorisation-draft.md`
reads `AUTHORISED`, signed by `owner` on 2026-11-24: provider MiniMax,
model `MiniMax-M3.1-Flash`, protocol `anthropic`, endpoint
`https://api.minimax.cn/anthropic`. Its authorisation window is
**2026-11-24 to 2026-12-24**. On this record's date, 2026-12-30, that window
has expired; the registration's own `authorisation.expires_at` is also
`2026-12-24T00:00:00+00:00`. Step 3's real-model request is therefore not
run here and must wait for the owner to renew or re-sign the authorisation;
no provider was contacted.

**Provider configuration.** The fresh workspace has no `providers.json`, and
`doctor` reports `providers none configured`. The existing pilot workspace
config at `E:/labcairn-local/pilot-ws/providers.json` exists and carries
top-level `providers` and `model_suggestions` with provider key `minimax`,
model `MiniMax-M3.1-Flash` and protocol `anthropic`. It was not copied into
the fresh workspace; no credential field was read or printed, and the
existing pilot workspace was left untouched. Step 3 waits for the trial
workspace's own authorisation configuration and the owner's credential and
budget decision.

**Zero comments, zero opinions.** The registered copy carries **0 Word
comments** and 113 revision marks; the round records `comment_count 0` and
`GET /review/opinions` returns `opinion_count 0`. The comment-driven
suggestion loop therefore has no opinion to ask on this copy as registered.
This is a material-shape wait, not a tool failure: the owner or advisor must
decide whether a copy with advisor comments is registered and signed as a new
record bound to its digest (a changed copy restarts the checklist, per
runbook step 2) or how step 3 should otherwise proceed with zero opinions.

**Feedback form and release record.** `docs/plans/LC-P4-PILOT-feedback-form-template.md`
is structurally complete and reads `READY FOR THE TRIAL`, but the advisor's
confirmation signature is absent; the handout is closed and step 12 waits for
that signature. `docs/releases/phase-4-baseline-record-2026-12-06.md` is
present, dated 2026-12-06, and carries the seven installer identities
including the 0.1.0 native-surface and version-aligned installers; its
identities were not re-measured in this preparation and no installer was
launched.

## 7. Ready, waiting and unverified

**Ready from this preparation (non-human):**

- The signed registration check passes on the registered copy; the digest,
  bytes and re-measured counts agree.
- The fresh workspace is initialised and doctored; the task, bound source,
  paper project, input version and review round exist and read back; the
  read-only service routes answer.
- The kit metadata manifest is written outside the repository at
  `E:/labcairn-local/pilot-kit-2026-12-30/kit-manifest.json`, beside the
  saved CLI JSON outputs and service probe logs in the same kit directory.

**Waiting for the owner or advisor:**

- Renew or re-sign the model authorisation window that expired 2026-12-24,
  and confirm the workspace's `providers.json` configuration, credential and
  budget for step 3.
- Decide how step 3 proceeds given the registered copy's 0 comments and the
  round's 0 opinions.
- Record the advisor's confirmation signature on the feedback form before the
  handout and step 12.

**Waiting for the session (owner/advisor and participants):**

- Steps 4, 5 and 12 need the advisor and two to four students at the desk;
  they were not acted by this preparation.
- Steps 6-11 are tool-driven after step 3 and were not run in this
  preparation.

**Unverified here:**

- The registration's `heading_count` (9) and `heading_outline_sha256` were
  not independently re-derived.
- The release record's installer identities were not re-measured; no
  packaged shell or installer was launched.
- No real-model request, credential use, provider connectivity or substitute
  suggestion run was exercised.
- No participant observation, feedback form response or quality conclusion
  was collected.
- The version's `unknown` stage and `unresolved` status remain the CLI
  defaults, not an advisor-confirmed classification.

## 8. Boundary and files

The workspace and kit metadata live outside the repository under
`E:/labcairn-local/pilot-kit-2026-12-30`. No material bytes, manuscript or
comment prose, credential or key was copied into the repository. The existing
`E:/labcairn-local/pilot-ws` workspace and the source copy under
`E:/trial-material` were not modified. The only repository file added by this
preparation is this record, and the external-path ledger is refreshed for the
new `E:/labcairn-local` paths it names.
