# The model registry against a running service and one authorised request

**Date:** 2026-12-12
**Kind:** measurement and record, Phase 5.3
**Tree:** `f58a14db779a932dcaa54cb4617e0d6711fe129f`
**Branch:** `claude/reverent-goldstine-d659da`
**Status:** measured locally. No push, no pull request, no CI run.

## 1. Boundary

The walk used scratch workspaces under
`E:/labcairn-local/tmp/registry-walk/`, never the live pilot store. Credentials
remained under `E:/labcairn-local/secrets`; their values were never printed,
recorded or committed. No material entered the repository. The request
workspace was a SQLite backup of the previously authorised desensitised
fixture at `E:/labcairn-local/g2-3-2026-12-08/ws`, with its material copied by
path and checked against the store's digest and size.

Exactly one real model request was made, under the owner's standing
authorisation dated 2026-12-12. The budget was `max_requests=1`,
`retry_attempts=0` and `max_consecutive_failures=1`. The driver writes a
one-shot sentinel before sending and refuses to run a second time. There was
no retry after the provider refusal.

No screenshot was read back as an image. Headless Edge was driven through the
DevTools protocol, and the page was checked through DOM text, accessibility
roles, evaluated properties, request bodies and database rows. Screenshots are
files only. This record contains ids, counts, durations and statuses, never
prompt or response prose.

## 2. Setup and migrations

The prepared workspace at
`E:/labcairn-local/tmp/registry-walk/ws` was a SQLite-backup copy of the pilot
store. Its revision moved from `0035` to `0042`. Its configured `materials`
directory was absent; the first service start refused `workspace_unusable`
with exit 3. Empty scratch source and output directories were created, after
which `labcairn doctor --json` reported `at_head=true` and revision `0042`.

The built workbench was served from the service's own origin at
`http://127.0.0.1:8615`, using `labcairn serve --static-dir`. The copy held no
account or organization, so one scratch account and organization were created
through `AccountsService` with its `CapturingMailer`. No email was sent. The
page was then signed in through its DOM controls.

For the request, a second scratch workspace at
`E:/labcairn-local/tmp/registry-walk/request-ws` was made from the earlier
authorised desensitised fixture. Its revision moved from `0038` to `0042`.
Its one material source matched both the recorded SHA-256 and byte count.
The service ran separately at `http://127.0.0.1:8616` with the original
single-model registry.

## 3. What the live walk verified

### 3.1 The read route and the picker

`GET /models` answered HTTP 200 with the registry's model:

| id | display name | protocol | available |
|---|---|---|---|
| `minimax-m3.1-flash` | `MiniMax M3.1 Flash` | `anthropic` | true |

The response contained exactly `id`, `display_name`, `protocol`, `available`
and `note`. It contained no base URL, provider model id, credential source or
key. The page's registry read was observed in the same-origin network log.
The composer chip showed the display name, and its popover held one checked,
enabled radio with that same name. The page text contained no endpoint,
credential marker, bearer token or workspace path.

To exercise selection, availability and switching without adding repository
code, two test-only entries were appended to the scratch `models.json`:
`minimax-m3.1-flash-secondary` (available) and
`minimax-m3.1-flash-retired` (unavailable, with an explicit note). The
service was restarted and the page reloaded. All three rows appeared in
registry order; the retired row was disabled and carried its unavailability
text. The second available row could be selected and changed the chip.

These two entries existed only in the scratch copy. The original
single-model response was captured before they were added.

### 3.2 The send, registration and current pointer

The page sent three turns in conversation
`01a26610-795e-7476-b161-8d761ccc1006`:

| turn | request body `model_id` | message row |
|---|---|---|
| 1 | `minimax-m3.1-flash` | `01a26610-7ae7-72c2-93e8-d2a8cd8bad6e` |
| 2 | `minimax-m3.1-flash` | `01a26610-7cd3-795e-b1e8-b7a1b805b617` |
| 3 | `minimax-m3.1-flash-secondary` | `01a26610-a082-7b63-a861-aabc5e125b65` |

The first two turns left one registration row, with provider `anthropic`,
provider model `MiniMax-M3.1-Flash`, and the first turn as its registering
turn. Switching added exactly one row for the second registry id. The
conversation read then reported
`current_model_id=minimax-m3.1-flash-secondary` and the second display name.
The conversation's original `model_id` column stayed at the first model; the
current pointer is derived from the latest registration, as designed.

The conversation route records turns only. It does not call a model, and no
provider request was made by these three sends.

### 3.3 Refusals through the API and the page

Four live API requests were refused before writing:

| route | supplied id | HTTP | reason |
|---|---|---:|---|
| `POST /conversations` | `unknown-model` | 403 | `registry_model_not_registered` |
| `POST /conversations` | `minimax-m3.1-flash-retired` | 403 | `registry_model_unavailable` |
| `POST /review/suggest` | `unknown-model` | 403 | `registry_model_not_registered` |
| `POST /review/suggest` | `minimax-m3.1-flash-retired` | 403 | `registry_model_unavailable` |

The unavailable picker radio could not be selected. To exercise what the
composer does when a refused id nevertheless reaches its request, a temporary
same-origin fetch wrapper replaced only `model_id` in the outgoing JSON. Both
attempts produced a visible `role=alert` naming the corresponding refusal
reason. Neither added a message nor a registration row. The wrapper was
removed afterwards.

A first CDP `Fetch` interception attempt did not rewrite the body and timed
out waiting for an alert. It recorded one ordinary local conversation turn.
That turn was identified by its message id and removed from the scratch
database; the final evidence holds exactly the three turns above. This was a
driver error, not a product defect or a provider request. The first two
refusal screenshot writes were discarded as stale captures because their
hashes matched another frame; both were recaptured after two animation
frames and then had distinct hashes. The refusal claims rest on the DOM and
database checks, not on reading those images.

## 4. The one real request

The initial candidate project was rejected during preparation because it was
not the material pointer named by the grant. No approval was created for it
and no request was sent. The authorised desensitised fixture was used
instead.

| field | value |
|---|---|
| project | `proj-01a254a7-7634-7cc0-8624-02b841344982` |
| version | `ver-01a254a7-7634-7cc1-834c-e3f6df640351` |
| registry id sent | `minimax-m3.1-flash` |
| provider model on the request entry | `MiniMax-M3.1-Flash` |
| feedback id | `fb-2a4b3c673186b67f` |
| approval | `01a26615-3465-7053-bcd1-ea6959a563db` |
| grant | `grant-model-suggestions-pilot/LC-P4-PILOT` |
| grant subject | `pilot/LC-P4-PILOT/desensitised-copy` |
| grant expiry | 2026-12-24T00:00:00+00:00 |
| HTTP status | 201 |
| run id | `01a26615-97e2-7c72-b68a-a67fed369d96` |
| mode | `real` |
| real requests made | 1 |
| attempts | 1 |
| approval spent | true; final state `consumed` |
| provider outcome | `failed` |
| provider detail | `provider_quota` |
| retryable | false |
| request elapsed | 0.656 s |
| run duration | 0.742979 s |
| run start | 2026-12-11T17:10:20.898417+00:00 |
| run finish | 2026-12-11T17:10:21.641396+00:00 |
| tokens estimated | 160 |
| tokens measured | 0 |
| input tokens | unknown |
| output tokens | unknown |
| suggestions recorded | 0 |
| opinions skipped | 4 |
| stop reason | `consecutive_failures` |

The provider returned a quota refusal before a usable answer existed. The
real attempt therefore made no suggestion, and the loop's designed local
fallback ran. That is why the run-level `model_id` reads
`substitute-model`; the single request entry still names
`MiniMax-M3.1-Flash`, names the consumed approval and records one attempt.
The 160 tokens are the fallback estimate, not a provider measurement. No
input or output usage count was reported, so neither is claimed.

The run was read back through `GET /review/suggest/runs/{run_id}` and matched
the POST response. Its database row has one request entry and no prompt,
response, text, credential or endpoint fields. The sentinel, consumed approval
and absence of a retry path bound the walk to this one outbound attempt.

The live configuration uses the same provider model and destination in the
registry and the authorisation backend. Consequently this run alone cannot
distinguish which branch supplied those identical settings. The distinct
settings case is covered by
`tests/test_model_registry_api.py::test_the_transport_is_built_from_the_resolved_model`;
the live run does verify that the registry id was accepted, resolved and
carried into the real suggestion path.

## 5. What was not verified

- **A successful provider answer.** The one permitted request received
  `provider_quota`. No second request was authorised or made.
- **Provider usage counts.** The refusal supplied no input or output usage.
  The recorded 160 is an estimate, and the measured count is zero.
- **A live transport whose registry settings differ from the backend.** The
  scratch entries deliberately shared the configured model and destination;
  the distinct-settings property remains a test-level witness.
- **Visual appearance from screenshots.** Screenshots were saved but never
  read back as images. DOM structure, radio state, chip text and alert text
  were checked instead.
- **The live pilot store.** Only scratch copies were migrated and written.
- **Full-suite or CI evidence.** The targeted witnesses below were run
  locally; there was no CI run.

## 6. Commands and exit statuses

Commands ran from the worktree unless a path says otherwise. Temporary test
directories and `TMP`, `TEMP` and `MPLCONFIGDIR` were outside the repository.

| command | exit | result |
|---|---:|---|
| `git status --short` | 0 | clean before recording |
| `uv sync --frozen` | 0 | worktree Python environment ready |
| `pnpm --dir web install --frozen-lockfile --prefer-offline && pnpm --dir web run build` | 0 | built workbench ready |
| `labcairn --workspace E:/labcairn-local/tmp/registry-walk/ws serve --host 127.0.0.1 --port 8615 --static-dir E:/LabCairn/.claude/worktrees/reverent-goldstine-d659da/web/dist` | 3 | refused the missing scratch source directory |
| `mkdir -p .../ws/materials .../ws/output` | 0 | scratch directories created |
| `labcairn --workspace .../ws doctor --json` | 0 | revision `0042`, `at_head=true` |
| programmatic `current_revision` / `upgrade_to_head` / `head_revision` on the pilot copy | 0 | `0035` -> `0042` |
| the same service command after the directories existed | running | served the built page and API on one origin |
| live `GET /models` | 200 | five-field registry answer |
| live `GET /conversations/{id}` | 200 | current model and display name matched the switch |
| four refusal POSTs in section 3.3 | 403 each | expected registry refusal reasons |
| `python E:/labcairn-local/tmp/registry-walk/prepare_workspace.py` | 0 | material digest and size matched; `0038` -> `0042` |
| `python E:/labcairn-local/tmp/registry-walk/prepare_request.py` | 0 | one approval created and granted after preflight |
| `python E:/labcairn-local/tmp/registry-walk/run_request.py` | 0 | one request sent, HTTP 201, quota refusal recorded |
| live `GET /review/suggest/runs/01a26615-97e2-7c72-b68a-a67fed369d96` | 200 | matched the POST accounting |
| `pytest -q tests/test_service_model_wiring.py::test_the_route_spends_an_approval_whose_subject_is_not_the_project_id --basetemp ...` | 0 | 1 passed |
| `pytest -q tests/test_model_registry_api.py tests/test_service_model_wiring.py --basetemp ...` | 0 | 36 passed, 2 dependency deprecation warnings |
| `pytest -q tests/test_external_path_references.py tests/test_no_reference_leakage.py --basetemp ...` | 0 | 121 passed |
| `python scripts/build_external_path_ledger.py --read-at 2026-12-12` | 0 | ledger up to date |
| `python scripts/check_external_paths.py` | 0 | every check passed |

The build and test commands used `uv run`, `pnpm --dir web`, and a unique
`--basetemp` under `E:/labcairn-local/tmp/registry-walk/pytest-final/` or
`pytest-subject/`. The request driver exited 0 because it successfully
recorded the provider's application-level refusal; that exit is not a claim
that the provider answered successfully.

## 7. Evidence paths

All paths below are outside the repository and are entered in
`docs/ci/external-paths.json`:

- `E:/labcairn-local/tmp/registry-walk/models-response.json`
- `E:/labcairn-local/tmp/registry-walk/picker-dom.json`
- `E:/labcairn-local/tmp/registry-walk/api-refusals.json`
- `E:/labcairn-local/tmp/registry-walk/refusal-dom.json`
- `E:/labcairn-local/tmp/registry-walk/network.jsonl`
- `E:/labcairn-local/tmp/registry-walk/conversation-requests.json`
- `E:/labcairn-local/tmp/registry-walk/conversation-database.json`
- `E:/labcairn-local/tmp/registry-walk/request-prepared.json`
- `E:/labcairn-local/tmp/registry-walk/one-request-started.json`
- `E:/labcairn-local/tmp/registry-walk/request-result.json`
- `E:/labcairn-local/tmp/registry-walk/request-readback.json`
- `E:/labcairn-local/tmp/registry-walk/request-database.json`
- `E:/labcairn-local/tmp/registry-walk/shots/picker.png`
- `E:/labcairn-local/tmp/registry-walk/shots/picker-multi.png`
- `E:/labcairn-local/tmp/registry-walk/shots/picker-final.png`
- `E:/labcairn-local/tmp/registry-walk/shots/conversation-models.png`
- `E:/labcairn-local/tmp/registry-walk/shots/refusal-unknown.png`
- `E:/labcairn-local/tmp/registry-walk/shots/refusal-unavailable.png`
- `E:/labcairn-local/tmp/registry-walk/shots/composer-after-refusals.png`

The drivers are:

- `E:/labcairn-local/tmp/registry-walk/create_account.py`
- `E:/labcairn-local/tmp/registry-walk/browser.mjs`
- `E:/labcairn-local/tmp/registry-walk/prepare_workspace.py`
- `E:/labcairn-local/tmp/registry-walk/prepare_request.py`
- `E:/labcairn-local/tmp/registry-walk/run_request.py`

## 8. Repository effect

No product source, test, workflow or shard-cost anchor changed. The shard
costs therefore remain anchored to the revision they were measured at. The
only repository changes are this English acceptance record and the external
path ledger it requires.

## 9. The second attempt, 2026-12-12

**Kind:** measurement and record, the re-test the owner asked for after the
two windows that went off task. The first attempt's authorisation was
spent, so this attempt minted its own approval. Exactly one real request
was sent, again with `max_requests=1`, `retry_attempts=0` and
`max_consecutive_failures=1`, and again through the same registry-driven
route: the request body carried the registry id `minimax-m3.1-flash`,
which the service resolved to the provider model
`MiniMax-M3.1-Flash`, its own endpoint, its own credential source and
its own timeout. The one-shot sentinel was written before the send, and
the driver has no second path.

### 9.1 Outcome

The provider refused again, with the same detail as the first attempt:

| field | value |
|---|---|
| project | `proj-01a254a7-7634-7cc0-8624-02b841344982` |
| version | `ver-01a254a7-7634-7cc1-834c-e3f6df640351` |
| registry id sent | `minimax-m3.1-flash` |
| provider model on the request entry | `MiniMax-M3.1-Flash` |
| feedback id | `fb-2a4b3c673186b67f` |
| approval | `01a269db-5268-7fe2-b645-7ceed4f8d1ae` |
| grant | `grant-model-suggestions-pilot/LC-P4-PILOT` |
| grant subject | `pilot/LC-P4-PILOT/desensitised-copy` |
| HTTP status | 201 |
| run id | `01a269db-b2c1-73eb-8131-7ee98c9dbdbb` |
| mode | `real` |
| real requests made | 1 |
| attempts | 1 |
| approval spent | true; final state `consumed` |
| provider outcome | `failed` |
| provider detail | `provider_quota` |
| retryable | false |
| request elapsed | 0.359 s |
| run duration | 0.533708 s |
| run start | 2026-12-12T10:45:35.553035+00:00 |
| run finish | 2026-12-12T10:45:36.086743+00:00 |
| tokens estimated | 160 |
| tokens measured | 0 |
| input tokens | unknown |
| output tokens | unknown |
| suggestions recorded | 0 |
| opinions skipped | 4 |
| stop reason | `consecutive_failures` |

The authorisation is spent and the successful-answer leg of this walk
remains unverified. There was no retry, and there will be no third
request under this record: the owner's authorisation covered one
request per attempt, and the provider has now refused twice with the
same quota detail. The run-level `model_id` reads `substitute-model`
for the same reason as the first attempt — the loop's designed local
fallback ran after the real request failed — and the single request
entry still names `MiniMax-M3.1-Flash`, the consumed approval and one
attempt. The 160 tokens are the fallback estimate, not a provider
measurement, and no input or output usage count was reported.

The run was read back from the database: the row in `model_suggestion_runs`
and its `requests_json` match the POST response above. The approval row
reads `consumed`.

### 9.2 How the attempt was made

The workspace was the one this record's section 2 built,
`E:/labcairn-local/tmp/registry-walk/request-ws`; it was still on disk
and still at revision `0042`, so nothing was rebuilt. The service was
started on `http://127.0.0.1:8616` from the same workspace with the
installed console script:

```
labcairn --workspace <workspace> serve --port 8616 --json
```

The approval was minted by a driver of the same shape as
`prepare_request.py`, resolving the model from the workspace's registry
and minting through `suggestion_approval_use` with the resolved provider
and model. The request was sent by a driver of the same shape as
`run_request.py`, with its own one-shot sentinel, and the service was
stopped after the run. Exit statuses: the service start printed its
report and ran until it was stopped; the mint driver exited 0; the
request driver exited 0.

The drivers for this attempt are:

- `E:/labcairn-local/tmp/registry-walk/prepare_request_2nd.py`
- `E:/labcairn-local/tmp/registry-walk/run_request_2nd.py`
- `E:/labcairn-local/tmp/registry-walk/request-prepared-2nd.json`
- `E:/labcairn-local/tmp/registry-walk/request-result-2nd.json`
- `E:/labcairn-local/tmp/registry-walk/one-request-started-2nd.json`
- `E:/labcairn-local/tmp/registry-walk/serve-2nd.json`


## 10. The third attempt, 2026-12-12 - answered

**Why a third attempt.** The MiniMax provider refused twice with `provider_quota`. The owner authorised using a model from the local Magpie gateway instead of waiting for that quota to recover.

**The registration.** The gateway is the desktop application's local model proxy (`http://127.0.0.1:3425`, Anthropic protocol, no key required on localhost). It was registered in the walk's request workspace as one more registry model: id `magpie-gateway`, display name `Magpie Gateway`, model `mythos-magpie-9615671794`, timeout 300 s, output ceiling 16384; its credential file sits outside the repository, as every key does. The authorisation record and the stored transmit grant were pointed at the same gateway destination.

**The first send was refused, and nothing left the machine.** `consent_destination_not_granted`, 0 requests: the service had been started before the stored grant's destination was moved to the gateway, so its in-memory grants still named the old destination. The approval was left unspent. The service was restarted, which re-read the grant, and the same approval was then spent exactly once.

**The answered run.**

| figure | value |
|---|---|
| run id | `01a26a1f-12c5-7a2a-80fe-eddc8b32761f` |
| mode / model | `real` / `mythos-magpie-9615671794` |
| requests made | 1 |
| outcome | `answered` on the first attempt |
| request duration | 65.359 s |
| tokens | 294 estimated; the gateway reported no usage (`tokens_measured` 0) |
| stop reason | `request_budget` (one request, as authorised) |
| suggestions recorded | 1 (4 opinions skipped) |
| approval | `01a26a1e-4ba1-7813-ba5f-e14adda8bac5`, consumed |
| stored suggestion | feedback `fb-2a4b3c673186b67f`, author `model:mythos-magpie-9615671794`, proposed at `2026-12-12T12:00:16.483005+00:00`, 462 characters, sha256 `2e8da308d14639e27bcd721514468ce33d7d30d649e9f01e02948b57feae6de0` |

**What this proves.** The registry model resolution, the per-model transport, the approval gate and the suggestion store work end to end with a real answer: a configured model was chosen from the registry, one digest-bound approval was spent, the provider answered, and the answer was stored with its author and its proposal moment.

**What it does not prove.** The MiniMax provider path itself - its quota is still exhausted, and the `provider_quota` refusals of sections 8 and 9 stand as recorded. Nor does it prove a production gateway: the endpoint used here is the desktop application's local proxy, not a hosted provider.
