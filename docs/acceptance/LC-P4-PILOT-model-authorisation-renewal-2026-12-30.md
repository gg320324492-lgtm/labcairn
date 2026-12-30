# LC-P4-PILOT — real-model authorisation renewal (2026-12-30)

> **Fifth-opinion retry, 2026-12-30.** The owner chose `max_output_tokens`
> 16384 for `fb-7addc6364f24c17a`; the retry is recorded in
> [`LC-P4-PILOT-fifth-opinion-retry-2026-12-30.md`](LC-P4-PILOT-fifth-opinion-retry-2026-12-30.md):
> the real `MiniMax-M3.1-Flash` request answered and the stored suggestion
> now carries author `model:MiniMax-M3.1-Flash`, replacing the
> substitute-labelled suggestion.

**Ticket:** LC-P4-PILOT (pilot execution, runbook step 3 renewal)
**Date:** 2026-12-30.
**Tree:** base `dad29c61b4492cb5ea3f977d0424d4b9ef23f99d` on branch
`chore/card-m-p4-model-authorisation-2026-12-30`, Windows x86_64.
**Status:** local execution evidence only. No push, no pull request, no CI
run, no merge, no hosted change.
**Owner decision:** 2026-12-30 — renew the P4 real-model authorisation using
the local Magpie gateway model and configure the annotated trial workspace's
`providers.json`.
**Old authorisation:** the signed record
[`LC-P4-PILOT-model-authorisation-draft.md`](../plans/LC-P4-PILOT-model-authorisation-draft.md)
(`owner / 2026-11-24`, window 2026-11-24 to 2026-12-24, expired). A dated
pointer at the top of that record links here; its historical body is
unchanged.
**Workspace:** `E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace`,
task `01a2c4ba-cab3-738a-ba54-49bb315c552e`, project
`proj-pilot-paper-002-annotated-2026-12-30`, version
`ver-pilot-paper-002-annotated-2026-12-30`, source root `source:0`, resource
key `pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx`.

**What is claimed here.** The owner's 2026-12-30 decision is recorded as a
renewal for the window `2026-12-30T00:00:00+00:00` to
`2027-01-29T00:00:00+00:00`; the annotated trial workspace's
`providers.json` is configured for the local Magpie gateway; `doctor --json`
and `doctor --probe --json` were run and read; runbook step 3 was run through
ask, grant and spend for the workspace's five opinions within the authorised
budget and stop conditions; the run account and per-opinion outcomes are
recorded below; and the external-path ledger is refreshed for the new named
external paths.

**What is not claimed.** This record does not perform human steps 4, 5 or 12
of the runbook. It makes no hosted change, no push, no pull request and no
merge. It does not claim a capability probe was sent: `doctor --probe --json`
sent no request because no probe approval covers it, and all four
capabilities remain `unverified`. It does not claim a real-model suggestion
for the fifth opinion: that opinion's real request failed with
`provider_output_truncated`, its approval was spent, and its recorded
suggestion is the labelled `substitute-model` fallback, never a real-model
result. It claims no acceptance for any trial step that needs the advisor or
participants.

**The boundary this record obeys.** Ids, digests, counts, dates, paths, model
names and technical outcome codes only. No sentence of the manuscript, no
comment or revision-mark prose, no opinion or suggestion text, and no
credential value was read into, copied into or printed in this record.

## 1. Renewal fields

The old record's §1–§7 fields are carried forward except where this table
records the renewed provider route, window and timeout. The owner decision
names the local Magpie gateway; the workspace's `model_suggestions` record
names the same provider, model and window.

| Field | Renewed value | Notes |
|---|---|---|
| Provider name | `magpie` (local Magpie gateway) | Replaces the old record's MiniMax provider entry for this workspace |
| Actual model id | `MiniMax-M3.1-Flash` | Same model as the old signed record; see §2 for the gateway id choice |
| Protocol and endpoint | `openai_compatible`, `http://127.0.0.1:3425/v1` | Loopback gateway root `http://127.0.0.1:3425`; all model requests were sent only to this local endpoint |
| Credential holder and path | Owner; `E:/labcairn-local/secrets/magpie-local-placeholder.txt` | A non-secret local placeholder credential file outside the repository; only its path is recorded, never its content |
| Authorised model versions/aliases | `MiniMax-M3.1-Flash` only; actual id recorded per request | No other alias was called; the run's real entries name `MiniMax-M3.1-Flash` |
| Authorisation window | `2026-12-30T00:00:00+00:00` to `2027-01-29T00:00:00+00:00` | 30 days; matches `model_suggestions.expires_at` in the workspace configuration |
| Grant and scope | `grant-model-suggestions-pilot/LC-P4-PILOT`; scope `pilot/LC-P4-PILOT/desensitised-copy/**`; subject `pilot/LC-P4-PILOT/desensitised-copy` | Carried in `model_suggestions` |
| Purpose | Per-item revision suggestions on the desensitised pilot paper and multi-source rule-distillation candidates; no autonomous apply, no publication text, candidate rules require mentor confirmation | Unchanged from the old record |
| Scope of use | Pilot §9.2 step 3 and the multi-source distillation path only; everything else out of bounds | Unchanged from the old record |
| Permitted input material | Desensitised paper excerpts with advisor comments, trajectory cases and desensitised PPT/meeting excerpts; no names, affiliations or project numbers | Unchanged from the old record; this run used the annotated registered copy named above |
| Prohibited uses | No names/affiliations/project numbers/funding text; no material outside the pilot paper; no model output recorded as the human author of a suggestion | Unchanged from the old record; suggestions are stored separately from human approvals |
| Request content boundary | Only the desensitised passage a suggestion needs, plus the named trajectory/PPT/meeting excerpts as digest-bound excerpt refs; never names, affiliations, project numbers, funding text, acknowledgements or outside material | Unchanged from the old record |
| Pre-send screening and provenance | Excerpts checked against the desensitisation checklist A-item patterns, result in the request record; each excerpt logged by source locator and digest, no content copies in the repository | Unchanged from the old record |
| Budget | Fail-closed fields configured at 100000 requests / 100000000 tokens; no hard token ceiling; no per-request hard cap; tokens counted and recorded per request batch; on exhaustion stop with `budget-exhausted` and wait for the owner | Unchanged from the old record; this step ran with `max_requests` 15, `max_tokens` 100000000, `max_consecutive_failures` 3, `retry_attempts` 2, all within the fail-closed ceiling |
| Request timeout | 300 seconds per request | Renewed from the old signed 60 seconds; rationale in §3 |
| Retryable classes | Network errors, timeouts, 5xx | Unchanged from the old record |
| Non-retryable classes | Refusal (policy decline) and authentication failure, classified at the call boundary | Unchanged from the old record; the observed `provider_output_truncated` failure was classified `retryable: false` by the loop |
| Retry policy | Up to 3 consecutive failures, bounded backoff; stop after 3 | Unchanged from the old record; the step passed `retry_attempts` 2 and made no retry attempt |
| Error record granularity | Failures, refusals and stop reasons recorded per call | Unchanged from the old record |
| Substitute model id | `substitute-model` (existing labelled stand-in) | Unchanged from the old record; used for one opinion in this run and labelled as substitute |
| Substitute switch condition | Retries exhausted, or owner explicit switch instruction mid-run | Unchanged from the old record; the observed switch followed a non-retryable real failure |
| Substitute labelling and budget | Substitute output is labelled substitute, never recorded as the real-model result; runs only as labelled fallback and spends no real-model budget | Unchanged from the old record; observed in the run account below |
| Stop conditions | Budget exhausted, repeated refusal, owner cancellation; no additional pilot-specific stop | Unchanged from the old record; observed `stopped_reason` is `None` |

## 2. Model id choice and the local gateway check

The old signed record's model id is `MiniMax-M3.1-Flash`. The local gateway's
read-only `GET http://127.0.0.1:3425/v1/models` returned 165 models,
including the canonical target `minimax-code/MiniMax-M3.1-Flash` (`owned_by:
minimax-code`) and `auto/minimax-m3.1-flash`. Every one of the 165 gateway
ids contains `/`, while LabCairn's `ModelRequestArgs.model` is a `StableId`
with pattern `^[A-Za-z0-9][A-Za-z0-9._:-]*$`
(`src/labcairn/security/untrusted.py:157`,
`src/labcairn/security/capabilities.py:312`), so a slash id fails validation.

The actual model id written to the workspace configuration and used for the
real requests is therefore the unprefixed `MiniMax-M3.1-Flash`: it is the
same model as the old signed authorisation, it passes the `StableId` rule,
and the gateway routes it. A read-only, body-less local
`POST http://127.0.0.1:3425/v1/chat/completions` naming
`MiniMax-M3.1-Flash` reached upstream MiniMax Code and returned HTTP 400
for empty messages — an invalid-parameters answer, not an unknown-model
answer. `GET http://127.0.0.1:3425/v1/models/MiniMax-M3.1-Flash` returned
404 metadata. The real run then produced four answered responses and one
truncated response under this id (table in §5), which is the routing evidence
the run itself records.

## 3. Workspace configuration, timeout and doctor readings

The provider configuration lives outside the repository at
`E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace/providers.json`,
sha256
`5029a45a2065ff519e1466155c2159f187b6a5c1e250024f85d652b01f2e32d7`.

| Configuration field | Value |
|---|---|
| `providers.magpie.protocol` | `openai_compatible` |
| `providers.magpie.model` | `MiniMax-M3.1-Flash` |
| `providers.magpie.base_url` | `http://127.0.0.1:3425/v1` |
| `providers.magpie.credential_file` | `E:/labcairn-local/secrets/magpie-local-placeholder.txt` (path only; non-secret placeholder) |
| `providers.magpie.timeout_s` | `300` |
| `providers.magpie.max_output_tokens` | `6089` |
| `model_suggestions.provider` | `magpie` |
| `model_suggestions.destination` | `http://127.0.0.1:3425/v1` |
| `model_suggestions.subject_ref` | `pilot/LC-P4-PILOT/desensitised-copy` |
| `model_suggestions.granted_by` | `owner` |
| `model_suggestions.granted_at` | `2026-12-30T00:00:00+00:00` |
| `model_suggestions.expires_at` | `2027-01-29T00:00:00+00:00` |
| `model_suggestions.scope` | `pilot/LC-P4-PILOT/desensitised-copy/**` |
| `model_suggestions.grant_id` | `grant-model-suggestions-pilot/LC-P4-PILOT` |

**Timeout choice.** The old signed record set 60 seconds per request. This
renewal sets `timeout_s` to 300 seconds for the local Magpie gateway,
following the local-gateway precedent in
[`model-registry-real-service-2026-12-12.md`](model-registry-real-service-2026-12-12.md),
which used gateway `http://127.0.0.1:3425` with timeout 300 seconds and
measured one request at 65.359 seconds. The old 60-second limit would cut
that precedent short; 300 seconds leaves headroom for local gateway
latency. In this run the longest real request took 53.734 seconds (the
truncated one) and the longest answered one took 51.578 seconds, both under
the 300-second ceiling. The other §5 fields (retryable classes,
non-retryable classes, retry policy, error-record granularity) are carried
forward unchanged.

**`doctor --json`** exited 0. Read at
`E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace`:

| Reading | Value |
|---|---|
| Workspace current task | `01a2c4ba-cab3-738a-ba54-49bb315c552e` |
| Database | present, revision `0047`, `at_head: true` |
| Policy digest | `a6ea1c0097f80a6bcb1deaa04b8a0c274a44ed57b82db9d74fadcaca8b558b01` |
| Provider | `magpie`, protocol `openai_compatible`, model `MiniMax-M3.1-Flash` |
| Endpoint fingerprint | `5ec16c6eb0aa1176244c9054818b6162d11de7f5b8a68f45857b002c516ca385` |
| `probed` / `probe_source` / `observed_at` | `false` / `none` / `null` |
| Capabilities | `tool_calls`, `structured_output_native`, `structured_output_prompted`, `usage_reporting`: all `unverified`, `assumed: false`, `usable: false`, reason `no probe record for this endpoint, model and protocol` |
| `max_output_tokens` | `6089` |
| API session | present; token not recorded or printed |

**`doctor --probe --json`** exited 0 with `probed: false` and no request
sent. Its `probe_error` reported that no approval covers the `tool_calls`
probe of `magpie:MiniMax-M3.1-Flash`; no probe approval was requested or
granted, and the capability table therefore stays all `unverified`. The
suggestion path itself sends plain-text prompts and reads plain-text
answers, as recorded in
[`LC-P4-PILOT-providers-config.md`](LC-P4-PILOT-providers-config.md) §8, so
the probe is not a gate on this step.

**Read-only service probes before the run.** `GET /health` returned status
`ok` with the workspace task `01a2c4ba-cab3-738a-ba54-49bb315c552e`.
`GET /review/authorisation` returned `authorised: true`, provider `magpie`,
model `MiniMax-M3.1-Flash`, root `source:0`, resource key
`pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx`,
and `expires_at: 2027-01-29T00:00:00+00:00`. `GET /review/opinions` returned
5 opinions: `fb-070f1c803da38672`, `fb-1eaa247b83a9f249`,
`fb-39c3a0529ab39a18`, `fb-4271c04ec6cbadfe`, `fb-7addc6364f24c17a`.

## 4. Approval chain: ask, grant, spend

One approval was asked for and granted for each of the five opinions before
the run, using the product's own chain (`POST /approvals`, then
`POST /approvals/{approval_id}/grant`). Each approval's arguments were
derived with the product's `suggestion_approval_use` for provider `magpie`,
model `MiniMax-M3.1-Flash`, root `source:0`, resource key
`pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx`,
the default Redactor and empty style lines. The approval digests matched the
loop's derivation and all five approvals are in state `consumed` in the
workspace database, with capability `model.request` and expiry
`2026-12-30T05:37:42.269429+00:00`.

| Opinion `feedback_id` | Approval id | `args_digest` | Approval state | Approval spent in run entry |
|---|---|---|---|---|
| `fb-070f1c803da38672` | `01a2c53d-5b14-73d9-9c19-bfa704be0843` | `ceae2e53e43686c05893805b21dc9986a58255c4a480663576ed1aa8f024f19f` | `consumed` | `true` |
| `fb-1eaa247b83a9f249` | `01a2c53d-5b40-7790-96b5-54f2498044e4` | `21a6cad451500fd791db9a82d469b25ef62052823019d38dcaa5b6767a7b5c2d` | `consumed` | `true` |
| `fb-39c3a0529ab39a18` | `01a2c53d-5b62-7e3f-8554-1986fe62cd47` | `a5568d807164cf14dbd914423b841a06db18a0a37d7b4ba11a463ae4400c4a5b` | `consumed` | `true` |
| `fb-4271c04ec6cbadfe` | `01a2c53d-5b7e-792c-b228-491b7e3a817f` | `553f23c8f1564995e949559b6dc498146e6d8c99f2b937430875131ef3c35935` | `consumed` | `true` |
| `fb-7addc6364f24c17a` | `01a2c53d-5b9c-73c5-9daf-58a4a0e9ac90` | `1d36f32ba7d2fca8ec04f83a06fbe10cd0f8b0043539129753df58904f76e695` | `consumed` | `true` |

The spend body used `mode: "real"`, `max_requests: 15`,
`max_tokens: 100000000`, `max_consecutive_failures: 3`, `retry_attempts: 2`,
and the five-entry `approval_ids` map above. All five approvals were spent:
none of the opinions was recorded `unauthorised` and none was `refused`.

## 5. Run account and per-opinion outcomes

The run row in the workspace database (`model_suggestion_runs`) and the
driver's run account agree:

| Run field | Value |
|---|---|
| `run_id` | `01a2c53d-73b6-77b3-b542-57cab9a8defd` |
| `project_id` / `version_id` | `proj-pilot-paper-002-annotated-2026-12-30` / `ver-pilot-paper-002-annotated-2026-12-30` |
| `mode` | `real` |
| Run-level `model_id` | `substitute-model` (the fallback label; see the per-entry real model below) |
| `requests_made` | `6` (5 real attempts + 1 substitute fallback) |
| `tokens_estimated` | `18422` (real measured 18281 + substitute estimate 141) |
| `stopped_reason` | `None` |
| `suggestions_recorded` | `5` |
| `opinions_skipped` | `0` |
| `started_at` / `finished_at` | `2026-12-30T04:37:48.598314+00:00` / `2026-12-30T04:40:12.852394+00:00` |
| `duration_seconds` | `144.25408` |
| Failures / refusals / unauthorised | `1` real failure (`provider_output_truncated`) / `0` / `0` |
| Cost | No cost field was recorded in the run account; no priced cost is claimed |

Per-opinion outcomes, in the order the run recorded them:

| `feedback_id` | Source | Outcome | Attempts | Elapsed (s) | Tokens est. / measured | Detail | Approval id / spent | Stored suggestion author |
|---|---|---|---|---|---|---|---|---|
| `fb-070f1c803da38672` | `MiniMax-M3.1-Flash` | `answered` | 1 | 51.578 | 5284 / 5284 | — | `01a2c53d-5b14-73d9-9c19-bfa704be0843` / `true` | `model:MiniMax-M3.1-Flash` |
| `fb-1eaa247b83a9f249` | `MiniMax-M3.1-Flash` | `answered` | 1 | 10.218 | 1760 / 1760 | — | `01a2c53d-5b40-7790-96b5-54f2498044e4` / `true` | `model:MiniMax-M3.1-Flash` |
| `fb-39c3a0529ab39a18` | `MiniMax-M3.1-Flash` | `answered` | 1 | 14.406 | 2797 / 2797 | — | `01a2c53d-5b62-7e3f-8554-1986fe62cd47` / `true` | `model:MiniMax-M3.1-Flash` |
| `fb-4271c04ec6cbadfe` | `MiniMax-M3.1-Flash` | `answered` | 1 | 14.141 | 1882 / 1882 | — | `01a2c53d-5b7e-792c-b228-491b7e3a817f` / `true` | `model:MiniMax-M3.1-Flash` |
| `fb-7addc6364f24c17a` | `MiniMax-M3.1-Flash` | `failed` | 1 | 53.734 | 6558 / 6558 | `provider_output_truncated`, `retryable: false`, `user_action: settings` | `01a2c53d-5b9c-73c5-9daf-58a4a0e9ac90` / `true` | — |
| `fb-7addc6364f24c17a` | `substitute-model` | `answered` | 1 | 0.0 | 141 / 0 | — | none / `false` | `substitute-model` |

**The fifth opinion, stated plainly.** Its real request to
`MiniMax-M3.1-Flash` failed with `provider_output_truncated` after 6558
measured tokens (the configured output ceiling is 6089; the request's total
measured tokens are 6558). The loop classified the failure
`retryable: false`, so it made no retry; the approval had already been
spent and remains `consumed`. The loop then recorded a `substitute-model`
answer for the same opinion (141 estimated tokens, 0 measured, no approval
id, `approval_spent: false`), and the stored suggestion's author is
`substitute-model`. That suggestion is a labelled substitute, **not** a
real-model result. The four other stored suggestions have author
`model:MiniMax-M3.1-Flash` (4 real-model suggestions and 1 substitute
suggestion in total). The run did not hit a stop condition: `stopped_reason`
is `None`.

## 6. What remains open

- **Fifth opinion.** It has only a labelled `substitute-model` suggestion
  from this run. A real suggestion for it would need a fresh decision and a
  fresh approval (for example with a higher `max_output_tokens` or a rerun
  instruction); this card did not rerun it and does not record the
  substitute as a real-model result.
- **Capability probe.** Not sent; all four capabilities remain `unverified`.
  No probe approval was asked for. The suggestion path ran without it.
- **Human trial steps.** Steps 4, 5 and 12 were not performed; they wait for
  the advisor and participants.
- **Registration note.** This renewal records the workspace
  `model_suggestions` authorisation window; the signed material registration
  record's own `authorisation.expires_at` field was not edited by this card.
- **Repository boundary.** This card adds only the dated renewal record and
  the old-record pointer, and refreshes the external-path ledger for the new
  named paths. No product source was changed.

## 7. Evidence and files

| What | Where |
|---|---|
| Provider configuration (outside repository) | `E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace/providers.json` |
| Placeholder credential file (outside repository; non-secret; path only) | `E:/labcairn-local/secrets/magpie-local-placeholder.txt` |
| Workspace database (approvals, `model_suggestion_runs`, `review_suggestions`) | `E:/labcairn-local/pilot-kit-annotated-2026-12-30/workspace/labcairn.db` |
| Renewal record (this file) | `docs/acceptance/LC-P4-PILOT-model-authorisation-renewal-2026-12-30.md` |
| Old authorisation record with dated pointer | `docs/plans/LC-P4-PILOT-model-authorisation-draft.md` |
| External-path ledger | `docs/ci/external-paths.json` |

No material bytes, manuscript or comment prose, credential value or
request/response prose was copied into the repository.
