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
