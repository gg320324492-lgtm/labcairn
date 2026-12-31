# G5 closed: DeepSeek wired into the hosted deployment

**Date:** 2026-12-17.
**Type:** a dated acceptance record. Every server reading below was measured on
2026-12-17 against the deployment `labcairn.mnb-lab.cn` (ECS `MNBS`).
**Status:** G5's configuration leg is closed. No credential value appears in
this record or in the repository.

## 1. What the owner supplied

| Item | Decision |
|---|---|
| provider | DeepSeek, official, pay-as-you-go |
| model tier | lightweight (`deepseek-chat`) |
| key delivery | written locally, uploaded by the operator |
| live spend | authorised for normal use |
| feature authorisation | both the suggestion loop and claim extraction |

## 2. What was configured

- `/srv/labcairn/secrets/deepseek.key` — the provider key, `root:labcairn`,
  mode `0640`. The value was never printed, echoed, or committed.
- `/srv/labcairn/hosted/models.json` — one registry entry:

  | field | value |
  |---|---|
  | `id` | `deepseek-chat` |
  | `display_name` | `DeepSeek 轻量` |
  | `protocol` | `openai_compatible` |
  | `model_id` | `deepseek-chat` |
  | `base_url` | `https://api.deepseek.com/v1` |
  | `timeout_s` / `max_output_tokens` | `120` / `8192` |
  | `credential_file` | `/srv/labcairn/secrets/deepseek.key` |

- `/srv/labcairn/hosted/org_33b81fc37be7034a0d3478b3/workspace/providers.json`
  — one provider entry plus two authorisation records, `model_suggestions` and
  `claim_extraction`, each naming the same destination and subject, `granted_by
  owner`, and a fixed `granted_at`. Both records parse.

## 3. One live request, then the capability probe

A single minimal request through the provider key (server-side, key read from
the file, never on a command line):

```
elapsed_ms=734  model=deepseek-flash  content='ok'
usage={'prompt_tokens': 11, 'completion_tokens': 1, 'total_tokens': 12}
```

The provider routes the `deepseek-chat` alias to its flash tier; the registry
keeps the stable alias.

The owner then authorised a capability probe. One probe was run against the
configured endpoint and stored in the organization's store:

| capability | outcome |
|---|---|
| `tool_calls` | `ok` |
| `structured_output_native` | `ok` |
| `structured_output_prompted` | `ok` |
| `usage_reporting` | `ok` |

Stored under the key `(endpoint fingerprint, deepseek-chat,
openai_compatible)`, observed at `2026-12-17T06:29:22Z`. The provider entry's
`probed: false` override was removed in the same step, so the gate reads the
record.

## 4. A production-blocking defect found and fixed on the way

With the probe stored, building the extraction backend raised:

```
TypeError: 'ProviderCapabilities' object is not callable
  hosted/extraction.py:281  self._adapter.capabilities()
```

The seam called the adapter's `capabilities` as a method; the adapter answers
it as a property. Every real hosted extraction would have failed. The fixture
transport had the same wrong shape, which is why no witness caught it.

Fixed in PR #341 (`7a254a3e`), with a witness built over a property-shaped
adapter and a mutation check that turns exactly that witness red. The fixture
is a property now too. Record:
`docs/acceptance/hosted-extraction-capabilities-fix-2026-12-17.md`.

## 5. Deployment of the fix

Release `7a254a3e` installed beside the previous one:

- `git archive 7a254a3e` extracted to `/srv/labcairn/releases/7a254a3e`;
- the web artifact from run `49995037948` (web sources are unchanged between
  `27bc17b7` and `7a254a3e`);
- `uv sync --frozen --no-dev` built the release's own `.venv`;
- `current` re-pointed atomically; the service restarted.

Readings after the switch:

| reading | value |
|---|---|
| `systemctl is-active labcairn` | `active` |
| `GET /health` (loopback) | `200` |
| `GET /models` (loopback and through the domain) | the `deepseek-chat` entry |
| `extraction_backend_for` on the tenant's real files | built |
| its capabilities | all four `ok` |
| its grants | `grant-claim-extraction-hosted-20261217` |

The previous release `e985a8d7` remains on disk; `current` can be pointed back
at it.

## 6. What remains unverified

- **No authenticated extraction or suggestion request has been sent through
  the service.** What is measured is the wiring: the registry, the records, the
  probe, the backend and its grants. A first real user request through the
  signed-in UI is the remaining end-to-end check.
- The conversation reply path still refuses `model_suggestion_no_provider`:
  the host declares no `conversation` transmit grants, which is a separate
  card.
- The probe cost is not recorded; Phase 1 has no price table, and the probe
  reports usage reporting as `ok` rather than money.

## 7. The end-to-end real-model run (2026-12-17, later the same day)

The run this section records is the first real-model suggestion run through
the deployed service: a driver script (kept outside the repository, at
`E:/labcairn-local/tmp/g5_e2e.py`) against the live store, real mode, the
DeepSeek registry entry, one approval per opinion minted and granted by the
loop's own derivation.
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

Two defects were found and cleared on the way; both are recorded here because
the measurement is what the record exists for.

### 7.1 `task_scope_mismatch` on every opinion

The first run refused both opinions with `approval_missing`, then
`approval_refused: task_scope_mismatch` once the ids were parsed. The cause
was in the **driver**, not the service: it passed the task id to
`Workspace.bind` as `TaskId("<uuid string>")`, and `TaskId` is a `NewType` --
no runtime conversion -- so the context's task id was a `str` while the
approval rows the store read back carry UUIDs. The production entrances
(`cli/workspace.py:611`, `hosted/stores.py:149`) both use
`parse_task_id`, which is exactly the failure `core/ids.py`'s docstring
describes. No product change; the driver was fixed to `parse_task_id`.

### 7.2 `token_origin: estimated` while the probe said `usage_reporting: ok`

With the gate passing, the run answered: 2 requests made, 2 suggestions
recorded, both approvals spent. But the account read `tokens_measured: 0`,
`token_origin: estimated` -- contradicting the probe record, which reports
usage reporting as `ok`. **The probe and the loop measured different seams.**
The probe asks the adapter; the loop asks the transport, through
`UsageReportingTransport`'s `last_usage`. `PydanticAiModelProvider` had no
`last_usage` to present, and `_ProviderTransport` -- the class both the CLI
and the API route hand to the loop -- did not implement the protocol either,
so `isinstance` was false for every real transport and every real run was
recorded as an estimate.

Fixed in commit `19fda3d8`: `PydanticAiModelProvider.last_usage()` presents
the capture's reading (`None` when the body carried no usable report), and
`_ProviderTransport.last_usage()` hands it on. Three witnesses in
`tests/test_provider_ceiling.py`; the adapter witness goes red under a
`last_usage` that returns `None`, the transport witness under a transport
that drops the method. Witness ledger `ed346264 -> 19fda3d8`: 3 added, LOST
none.

### 7.3 The account, as measured

| reading | value |
|---|---|
| mode | `real` |
| model | `deepseek-chat` |
| requests_made | 2 |
| suggestions_recorded | 2 |
| opinions answered | `fb-01002413bb1ea678` (933 ms), `fb-35231271fa4a4bfa` (854 ms) |
| approvals spent | 2 of 2 |
| stopped_reason | `request_budget` (the driver's `max_requests=2`) |
| duration_seconds | 3.237 |

The run above was measured before the `19fda3d8` fix reached the server; its
token account is an estimate by the defect §7.2 records. **The re-run on the
next release that carries the fix (§8) is the one this record quotes as
measured.** The two suggestions the run recorded are real model output
against real (desensitised) material, on the authorisation records §3 wires.

## 8. The fix deployed, and the re-run with a measured token account (2026-12-18, CST)

Release `16e00fd7` (squash of PR #344, which includes `19fda3d8`, this record
and the three-propositions verification plan) installed beside `ed346264`.
`pyproject.toml` and `uv.lock` were byte-identical between the two releases,
so the slow rebuild was abandoned and the existing `.venv` was reused: copied
from `releases/ed346264/.venv`, its editable pointer moved to
`releases/16e00fd7/src` and the `bin/` shebangs rewritten. The release carried
no built workbench, so `web/dist` was copied from `ed346264` (the front end is
unchanged between the two). `current` was re-pointed and the service
restarted.

Readings after the switch:

| reading | value |
|---|---|
| `systemctl is-active labcairn` | `active` |
| startup log `workbench` | `/srv/labcairn/releases/16e00fd7/web/dist` |
| `GET /health` (loopback) | `200` |
| `GET /models` (loopback) | the `deepseek-chat` entry, `available: true` |

The previous release `ed346264` remains on disk as the rollback target.

### 8.1 The measured account

The same driver (`E:/labcairn-local/tmp/g5_e2e.py`, already present on the
server; removed in the owner-approved 2026-12-31 cleanup), run as the service
user against the live store on the new release:

| reading | value |
|---|---|
| mode | `real` |
| model_id | `deepseek-chat` |
| token_origin | `measured` |
| tokens_measured | 433 |
| tokens_estimated | 433 |
| requests_made | 2 |
| suggestions_recorded | 2 |
| opinions | 4 (2 approvals minted) |
| opinions_skipped | 1 |
| stopped_reason | `request_budget` |
| duration_seconds | 3.8 |

| request | outcome | attempts | elapsed | approval_spent |
|---|---|---|---|---|
| `fb-01002413bb1ea678` | `answered` | 1 | 1.694 s | true |
| `fb-35231271fa4a4bfa` | `answered` | 1 | 0.568 s | true |

The capability line the driver printed still reads all four `ok`, and the
transport was built. With `token_origin: measured`, the token account is no
longer derived from a character estimate: defect §7.2 is closed on the
deployed service. Both answered opinions spent their approval; one opinion
was skipped before transmission.

The run is in-process against the live store, as was the run in §7; it is
not an HTTP request through the signed-in UI, which §6 still lists as open.
