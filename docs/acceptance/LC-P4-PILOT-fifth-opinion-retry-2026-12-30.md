# LC-P4-PILOT — fifth-opinion retry with the 16384-token ceiling (2026-12-30)

**Ticket:** LC-P4-PILOT (pilot execution, runbook step 3 follow-up)
**Date:** 2026-12-30.
**Tree:** base `aa8e4490` on branch
`chore/card-o-fifth-opinion-retry-2026-12-30`, Windows x86_64.
**Status:** local execution evidence only. No push, no pull request, no CI
run, no merge, no hosted change.
**Owner decision:** the owner replied "continue" and then chose
`max_output_tokens` 16384 for the fifth opinion retry — the fresh decision
the renewal record asked for. This retry covers only opinion
`fb-7addc6364f24c17a`, with the
same provider `magpie`, model `MiniMax-M3.1-Flash`, base URL
`http://127.0.0.1:3425/v1`, authorisation window `2026-12-30` to
`2027-01-29`, and one fresh approval.
**Renewal record:**
[`LC-P4-PILOT-model-authorisation-renewal-2026-12-30.md`](LC-P4-PILOT-model-authorisation-renewal-2026-12-30.md)
(carries the dated pointer to this retry record).
**Workspace:** `E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace`,
task `01a2c4ba-cab3-738a-ba54-49bb315c552e`, project
`proj-pilot-paper-002-annotated-2026-12-30`, version
`ver-pilot-paper-002-annotated-2026-12-30`, source root `source:0`, resource
key `pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx`.

**What is claimed here.** The workspace `providers.json` changed only
`providers.magpie.max_output_tokens` from 6089 to 16384; `doctor --json`
exited 0 and read `max_output_tokens` 16384 with the database at head and
the workspace task unchanged; `GET /review/authorisation` was still
`authorised: true` before spending; one fresh approval was asked for and
granted for `fb-7addc6364f24c17a` through the product's own chain; the
suggestion loop ran in `mode: "real"` with that one-entry `approval_ids`
map, skipped the four opinions without a fresh approval as `unauthorised`
without sending a request, and the real `MiniMax-M3.1-Flash` request for
`fb-7addc6364f24c17a` answered. The stored suggestion for
`fb-7addc6364f24c17a` now carries author `model:MiniMax-M3.1-Flash`,
replacing the previous `substitute-model` suggestion; the workspace still
has five suggestions, one per opinion.

**What is not claimed.** No human runbook steps 4, 5 or 12 were performed.
No capability probe was sent; `doctor --probe` was not run and all four
capabilities remain `unverified`. No hosted change, push, pull request or
merge was made. This record does not claim the trial is complete or that
any opinion's suggestion is accepted; it records the retry run account and
the resulting stored author only. No sentence of the manuscript, comment,
opinion, prompt, answer or suggestion is recorded here.

**The boundary this record obeys.** Ids, digests, counts, dates, paths,
model names and technical outcome codes only. No secret, token, cookie,
credential value or material prose is recorded or printed.

## 1. Configuration change

The workspace provider file is
`E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace/providers.json`.
Only `providers.magpie.max_output_tokens` changed; the parsed file before
and after differs in no other field.

| Reading | Value |
|---|---|
| sha256 before | `5029a45a2065ff519e1466155c2159f187b6a5c1e250024f85d652b01f2e32d7` |
| sha256 after | `87806b7bf474e1cb8d48dcc78ea0cd50886a5059255a1ee03c4b04e99f28bb59` |
| `providers.magpie.max_output_tokens` before | `6089` |
| `providers.magpie.max_output_tokens` after | `16384` |
| Other provider fields | unchanged: `protocol` `openai_compatible`, `model` `MiniMax-M3.1-Flash`, `base_url` `http://127.0.0.1:3425/v1`, `timeout_s` `300`, same `credential_file` path |

## 2. Doctor readings

`doctor --json` was run after the configuration change and exited 0. No
probe was sent.

| Reading | Value |
|---|---|
| Workspace current task | `01a2c4ba-cab3-738a-ba54-49bb315c552e` |
| Database | present, revision `0047`, `at_head: true` |
| Policy digest | `a6ea1c0097f80a6bcb1deaa04b8a0c274a44ed57b82db9d74fadcaca8b558b01` |
| Provider | `magpie`, protocol `openai_compatible`, model `MiniMax-M3.1-Flash` |
| Endpoint fingerprint | `5ec16c6eb0aa1176244c9054818b6162d11de7f5b8a68f45857b002c516ca385` |
| `max_output_tokens` | `16384` |
| `probed` / `probe_source` | `false` / `none` |
| Capabilities | `tool_calls`, `structured_output_native`, `structured_output_prompted`, `usage_reporting`: all `unverified` |
| API session | present; token not recorded or printed |

## 3. Authorisation and fresh approval

Before the approval was created and again immediately before the spend,
`GET /review/authorisation` returned HTTP 200 with `authorised: true`,
provider `magpie`, model `MiniMax-M3.1-Flash`, root `source:0`, resource key
`pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx`,
and `expires_at: 2027-01-29T00:00:00+00:00`. The service's `/health`
reported task `01a2c4ba-cab3-738a-ba54-49bb315c552e` and status `ok`.

One fresh approval was asked for and granted through the product's own
chain (`POST /approvals`, then `POST /approvals/{approval_id}/grant`), with
arguments derived by `suggestion_approval_use` exactly as in the renewal
run: provider `magpie`, model `MiniMax-M3.1-Flash`, root `source:0`,
resource key
`pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx`,
the default Redactor and empty style lines.

| Field | Value |
|---|---|
| Opinion `feedback_id` | `fb-7addc6364f24c17a` |
| Fresh approval id | `01a2c57f-c288-7d47-ae23-f34aa8b93b23` |
| Capability | `model.request` |
| `args_digest` | `1d36f32ba7d2fca8ec04f83a06fbe10cd0f8b0043539129753df58904f76e695` |
| State at grant | `granted` |
| State after spend | `consumed` |
| Approval expiry | `2026-12-30T06:50:14.123318+00:00` |
| Task id | `01a2c4ba-cab3-738a-ba54-49bb315c552e` |

The fresh approval is separate from the five approvals consumed by the
renewal run; the previous approval for this opinion
(`01a2c53d-5b9c-73c5-9daf-58a4a0e9ac90`) remains consumed.

## 4. Spend body and run account

The suggestion loop was called through the product's API with:

```json
{
  "project_id": "proj-pilot-paper-002-annotated-2026-12-30",
  "version_id": "ver-pilot-paper-002-annotated-2026-12-30",
  "mode": "real",
  "approval_ids": {
    "fb-7addc6364f24c17a": "01a2c57f-c288-7d47-ae23-f34aa8b93b23"
  },
  "max_requests": 1,
  "max_tokens": 100000000,
  "max_consecutive_failures": 3,
  "retry_attempts": 2
}
```

The loop walks all five locatable opinions. The four opinions without a
fresh approval entry were recorded `unauthorised` and skipped without a
request; that is the expected result of the one-entry `approval_ids` map
and is recorded in the per-entry table below.

| Run field | Value |
|---|---|
| `run_id` | `01a2c57f-de13-7c79-9fa3-4e3490745cca` |
| `project_id` / `version_id` | `proj-pilot-paper-002-annotated-2026-12-30` / `ver-pilot-paper-002-annotated-2026-12-30` |
| `mode` | `real` |
| `model_id` | `MiniMax-M3.1-Flash` |
| `requests_made` | `1` (the one real request for `fb-7addc6364f24c17a`) |
| `tokens_estimated` | `6671` (the real entry's measured tokens are also `6671`) |
| `stopped_reason` | `None` |
| `suggestions_recorded` | `1` |
| `opinions_skipped` | `4` (the four `unauthorised` opinions) |
| `started_at` / `finished_at` | `2026-12-30T05:50:21.203915+00:00` / `2026-12-30T05:51:10.644445+00:00` |
| `duration_seconds` | `49.44053` |
| Failures / refusals / stop conditions | `0` / `0` / none |

Per-entry outcomes, in the order the run recorded them:

| `feedback_id` | Source | Outcome | Attempts | Elapsed (s) | Tokens est. / measured | Approval id / spent |
|---|---|---|---|---|---|---|
| `fb-070f1c803da38672` | `MiniMax-M3.1-Flash` | `unauthorised` | 0 | 0.0 | 0 / 0 | none / `false` |
| `fb-1eaa247b83a9f249` | `MiniMax-M3.1-Flash` | `unauthorised` | 0 | 0.0 | 0 / 0 | none / `false` |
| `fb-39c3a0529ab39a18` | `MiniMax-M3.1-Flash` | `unauthorised` | 0 | 0.0 | 0 / 0 | none / `false` |
| `fb-4271c04ec6cbadfe` | `MiniMax-M3.1-Flash` | `unauthorised` | 0 | 0.0 | 0 / 0 | none / `false` |
| `fb-7addc6364f24c17a` | `MiniMax-M3.1-Flash` | `answered` | 1 | 49.297 | 6671 / 6671 | `01a2c57f-c288-7d47-ae23-f34aa8b93b23` / `true` |

The real request for `fb-7addc6364f24c17a` answered on its first attempt.
No substitute fallback ran in this retry, and the run row carries the real
model id `MiniMax-M3.1-Flash`.

## 5. Stored suggestion after the retry

Before this retry the stored suggestion for `fb-7addc6364f24c17a` had
author `substitute-model` (the labelled fallback from the renewal run).
After this retry the stored suggestion for `fb-7addc6364f24c17a` has author
`model:MiniMax-M3.1-Flash`; the previous substitute suggestion was replaced
(the workspace still has five suggestion rows, one per opinion). The five
stored suggestion authors are now:

| `feedback_id` | Stored suggestion author |
|---|---|
| `fb-070f1c803da38672` | `model:MiniMax-M3.1-Flash` |
| `fb-1eaa247b83a9f249` | `model:MiniMax-M3.1-Flash` |
| `fb-39c3a0529ab39a18` | `model:MiniMax-M3.1-Flash` |
| `fb-4271c04ec6cbadfe` | `model:MiniMax-M3.1-Flash` |
| `fb-7addc6364f24c17a` | `model:MiniMax-M3.1-Flash` |

No suggestion text is recorded here; only the author labels and counts.

## 6. What remains open

- Human runbook steps 4, 5 and 12 still wait on the owner, advisor and
  participants; this retry did not perform them.
- The capability probe was not sent; all four capabilities remain
  `unverified`. The suggestion path ran without it.
- The renewal record's other limits remain as recorded there (including the
  signed material registration's embedded `authorisation.expires_at` field,
  which was not edited).
- No product source or web file was changed by this card.

## 7. Evidence and files

| What | Where |
|---|---|
| Provider configuration (outside repository) | `E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace/providers.json` |
| Workspace database (`approvals`, `model_suggestion_runs`, `review_suggestions`) | `E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace/labcairn.db` |
| Retry record (this file) | `docs/acceptance/LC-P4-PILOT-fifth-opinion-retry-2026-12-30.md` |
| Renewal record with dated pointer | `docs/acceptance/LC-P4-PILOT-model-authorisation-renewal-2026-12-30.md` |

No material bytes, manuscript or comment prose, credential value or
request/response/suggestion prose was copied into the repository.
