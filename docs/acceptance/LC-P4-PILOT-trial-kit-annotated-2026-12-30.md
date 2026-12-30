# LC-P4-PILOT — annotated trial kit preparation record

**Ticket:** LC-P4-PILOT (pilot preparation, annotated trial kit)
**Date:** 2026-12-30.
**Tree:** base `04de74eabe8b54e49868a416c8dfdf5ae348d6f9` on branch
`docs/pilot-kit-annotated-2026-12-30`, Windows x86_64.
**Status:** local preparation evidence only. No push, no pull request, no CI
run, no merge. No real-model request was sent.
**Material id:** `pilot-paper-002-annotated-20261208`.
**Workspace:** `E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace`,
task `01a2c4ba-cab3-738a-ba54-49bb315c552e`.

**What is claimed here.** The signed registration holds on the annotated
copy; a fresh trial workspace was initialised, doctored, ingested and bound to
a task; the copy was placed at its registered path under the workspace source
root; the paper project, input version and round were created through the
product's own CLI; `papers feedback-record` read the copy's five comments
into the chain; the registered counts were re-measured on the imported copy
and agree; and read-only service probes returned `opinion_count 5` without
sending a model request. This companion record to
`docs/acceptance/LC-P4-PILOT-trial-kit-prep-2026-12-30.md` (PR #387) supplies
the annotated copy that gives the suggestion loop opinions to ask on.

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

The annotated registered copy was checked with the product's own registration
script in its signed mode:

```
PYTHONPATH=src python scripts/pilot_material_registration.py check \
  docs/pilot/registrations/pilot-paper-002-annotated-20261208.json \
  --copy "E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx" \
  --require-signed
```

Exit code **0**; verdict: *docs/pilot/registrations/pilot-paper-002-annotated-20261208.json:
the record holds*. The record is registered at
`2026-12-09T06:44:10+00:00`; its part D is signed by `owner` on
2026-12-09 with items A-1 through D-5 all `pass`, and its checklist
`applies_to_sha256` is
`73f9311b710a79d66ce4235e3173a79762d512e558c246335e0da86561c9d18a`.

| Reading | Value |
|---|---|
| Registered copy | `E:/trial-material/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx` |
| Bytes | 8,806,015 |
| sha256 | `73f9311b710a79d66ce4235e3173a79762d512e558c246335e0da86561c9d18a` |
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
| Workspace | `E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace` |
| `init --json` exit | 0 |
| Migration revision | `0047` |
| Source dirs | `["materials"]` |
| Policy digest | `a6ea1c0097f80a6bcb1deaa04b8a0c274a44ed57b82db9d74fadcaca8b558b01` |
| `doctor --json` exit | 0 |
| `doctor` providers | `[]` |
| `doctor` policy rules | 9 |

The registered copy was copied into the workspace at its registered
root-relative path,
`materials/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx`.
The source file and the workspace copy both measure 8,806,015 bytes and
sha256 `73f9311b710a79d66ce4235e3173a79762d512e558c246335e0da86561c9d18a`.

Task creation ran through the CLI:

```
labcairn --workspace E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace \
  task create --title "Pilot revision round" \
  --objective "One desensitised paper through the full revision loop." \
  --criterion "Four deliverables bound to one task, input version and output version." \
  --source-dir materials --json
```

Exit code **0**. The task record carries:

| Field | Value |
|---|---|
| Task id | `01a2c4ba-cab3-738a-ba54-49bb315c552e` |
| Title | `Pilot revision round` |
| Bound source ids | `["src-23143ebfa630bcc3"]` |
| Created at | `2026-12-30T02:15:05.651008Z` |
| Updated at | `2026-12-30T02:15:05.677197Z` |

`sources ingest --task 01a2c4ba-cab3-738a-ba54-49bb315c552e --json` exited
**0**: bound source ids `["src-23143ebfa630bcc3"]`, 1 readable file, 0
unreadable, 0 empty, 273 text rows, 0 problem rows, 0 rows written (the task
creation had already ingested the same bytes), no failures and no skipped
files.

`sources inspect` exited **0** and returned the source record:

| Field | Value |
|---|---|
| Source id | `src-23143ebfa630bcc3` |
| Kind | `docx` |
| Workspace-relative path | `materials/pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx` |
| Root-relative key | `pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx` |
| Content sha256 | `73f9311b710a79d66ce4235e3173a79762d512e558c246335e0da86561c9d18a` |
| Size | 8,806,015 bytes |
| Readability | `readable` |
| Ingested at | `2026-12-30T02:15:05.677197Z` |
| Identifiers | `[]` |

## 3. Counts, re-measured on the imported copy

The registration's `metadata` counts were compared with measurements taken
on the imported workspace copy:

| Count | Registered | Measured on imported copy | Note |
|---|---:|---:|---|
| Format | `docx` | `docx` | agree |
| Bytes | 8,806,015 | 8,806,015 | agree |
| Pages | 18 | 18 | agree |
| Words | 11,710 | 11,710 | agree |
| Figures | 7 | 7 | agree; 7 drawing elements and 7 media parts |
| Tables | 1 | 1 | agree |
| Comments | 5 | 5 | agree; `word/comments.xml` present |
| Revision marks | 113 | 113 | agree; 96 insertions and 17 deletions |
| Heading count | 9 | not re-derived | registration only |
| Heading outline sha256 | `6cd62cc49106407f14085bdff7f1fe85ac4078792a24547a40edf47b50922fab` | not re-derived | registration only |

Every count the registration carries and this preparation re-measured agrees,
including the five comments that distinguish this copy from the unannotated
one. The heading outline digest is recorded as unverified here rather than
claimed.

## 4. The round and its opinions

The paper project, input version, round and feedback rows were created
through the product's own CLI as non-human preparation (not as trial results):

| Command | Exit | Result |
|---|---|---|
| `papers grant-add` | 0 | `grant-proj-pilot-paper-002-annotated-2026-12-30`, permission `store_read`, purpose `read`, granted_by `pilot-kit-prep`, granted_at `2026-12-30T02:15:26.322766+00:00`, scope `proj-pilot-paper-002-annotated-2026-12-30/**`, no expiry |
| `papers project-add` | 0 | `proj-pilot-paper-002-annotated-2026-12-30`, workspace `ws-pilot-kit-annotated-2026-12-30`, subject pseudonym `pilot-paper-002-annotated-20261208`, consent_ref `grant-proj-pilot-paper-002-annotated-2026-12-30` |
| `papers version-add` | 0 | `ver-pilot-paper-002-annotated-2026-12-30`, project `proj-pilot-paper-002-annotated-2026-12-30`, raw label `pilot-paper-002-annotated-20261208.docx`, stage_candidate `unknown`, status `unresolved`, source digest `73f9311b…c9d18a` |
| `papers feedback-record` | 0 | comment_count **5**, feedback_ids `["fb-070f1c803da38672", "fb-4271c04ec6cbadfe", "fb-39c3a0529ab39a18", "fb-1eaa247b83a9f249", "fb-7addc6364f24c17a"]` |

The version record therefore names the input version
`ver-pilot-paper-002-annotated-2026-12-30`; its `unknown` stage and
`unresolved` status are the CLI defaults and were not changed by this
preparation. The round was created at
`2026-12-30T02:15:28.342080+00:00`.

## 5. Read-only service probes

A service was started on a free loopback port against the fresh workspace and
read only; it was terminated after the probes. No model request was made.

| Route | Status | Reading |
|---|---|---|
| `GET /health` | 200 | `status: ok`, task_id `01a2c4ba-cab3-738a-ba54-49bb315c552e` |
| `GET /task` | 200 | task `01a2c4ba-cab3-738a-ba54-49bb315c552e`, bound source `src-23143ebfa630bcc3`, revision 1 |
| `GET /sources/src-23143ebfa630bcc3` | 200 | source `docx`, digest `73f9311b…c9d18a`, 8,806,015 bytes, `readable`, root-relative key `pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx` |
| `GET /review/rounds` | 200 | count 1: project `proj-pilot-paper-002-annotated-2026-12-30`, version `ver-pilot-paper-002-annotated-2026-12-30`, created_at `2026-12-30T02:15:28.342080+00:00` |
| `GET /review/opinions?project_id=proj-pilot-paper-002-annotated-2026-12-30&version_id=ver-pilot-paper-002-annotated-2026-12-30` | 200 | opinion_count **5**, 5 opinion rows, feedback ids match the five recorded above |
| `GET /review/opinions` (no query) | 422 | query parameters required by the route |

The annotated copy therefore gives the review round **5 opinions**, matching
its 5 Word comments, instead of the 0 opinions the unannotated copy gave.

## 6. Ready, waiting and unverified

**Ready from this preparation (non-human):**

- The signed registration check passes on the annotated copy; the digest,
  bytes and re-measured counts agree, including 5 comments.
- The fresh workspace is initialised, doctored, ingested and bound; the task,
  source, paper project, input version, round and 5 feedback rows exist and
  read back; the read-only service routes answer with `opinion_count 5`.
- The kit metadata manifest is written outside the repository at
  `E:/labcairn-local/pilot-kit-annotated-2026-12-30/kit-manifest.json`, beside
  the saved CLI JSON outputs and service probe output in the same kit
  directory.

**Waiting for the owner or advisor:**

- Renew or re-sign the model authorisation window that expired 2026-12-24,
  and confirm the workspace's `providers.json` configuration, credential and
  budget for step 3. The fresh workspace has no `providers.json` and
  `doctor` reports `providers []`; the existing
  `E:/labcairn-local/pilot-ws/providers.json` was not copied, and no
  credential field was read or printed.
- Record the advisor's confirmation signature on the feedback form before the
  handout and step 12.

**Waiting for the session (owner/advisor and participants):**

- Steps 4, 5 and 12 need the advisor and two to four students at the desk;
  they were not acted by this preparation.
- Step 3's real-model request was not executed; no substitute suggestion run
  was recorded as a trial result. Steps 6-11 are tool-driven after step 3 and
  were not run in this preparation.

**Unverified here:**

- The registration's `heading_count` (9) and `heading_outline_sha256` were
  not independently re-derived.
- No real-model request, credential use, provider connectivity or substitute
  suggestion run was exercised.
- No participant observation, feedback form response or quality conclusion
  was collected.
- The version's `unknown` stage and `unresolved` status remain the CLI
  defaults, not an advisor-confirmed classification.
- No installer or packaged shell was launched.

## 7. Boundary and files

The workspace and kit metadata live outside the repository under
`E:/labcairn-local/pilot-kit-annotated-2026-12-30`. No material bytes,
manuscript or comment prose, credential or key was copied into the repository.
The existing `E:/labcairn-local/pilot-ws` workspace and the source copy under
`E:/trial-material` were not modified. The only repository file added by this
preparation is this record, and the external-path ledger is refreshed for the
new `E:/labcairn-local` paths it names.
