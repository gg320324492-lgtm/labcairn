# Hosted claim extraction: the provider seam

**Card.** The hosted alignment's deferred item (`docs/acceptance/
hosted-alignment-2026-12-12.md` §5, second bullet): *"Hosted claim extraction
remains unwired and refuses with `claim_extraction_no_provider`; this card
does not invent a provider the owner has not supplied."* This card takes the
item up as its own: it builds the **interface** and the **configuration
point** for a provider, wires the existing refusal to the unconfigured case
unchanged, and adds a fixture-backed provider **for tests only**. **It invents
no provider and makes no provider request.**

## 1. The interface

One callable, one input, one output — the same shape the in-process assembly
already used (`ClaimExtractionBackend.send`), so nothing about the extraction
layer changed.

| | |
| --- | --- |
| **Input** | one prompt string. The extraction layer composes the instruction and the address's text into it (`labcairn/application/extraction.py`, `_PROMPT`), and sends it only after the approval is spent and the transmit gate permits. |
| **Output** | `labcairn.application.model_request.ModelInvocation`: `answer` (the model's text), `provider` and `model` (the two halves the layer joins into `created_by_id = "<provider>:<model>"`), `exchanges` (the provider layer's wire records — digests and counts, never text), `credential_fingerprint` (never the value), and `structured` (the model's answer as a JSON object, or `None`). |
| **Judged by the layer, not the seam** | the layer decodes `structured` against `ExtractedClaimModel` (`text`, `quote`) and refuses `claim_extraction_not_grounded` when the quotation is not in the stored material. The seam never decides that a model's words are grounded. |

The seam is `labcairn/hosted/extraction.py`:
`extraction_backend_for(context)` returns a `ClaimExtractionBackend` or
`None`; `build_extraction_transport` builds the gated pydantic-ai adapter
behind it. **It lives in `labcairn.hosted`, not in `labcairn.providers`**:
ADR-0006 keeps the provider namespace free of the permission layer (the
decision crosses that boundary as a caller-supplied object, never as an
import), and the seam builds and reads `Grant` values, so it belongs to the
hosted assembly. `tests/test_capability_namespaces.py` is what holds that —
the first draft of this card put the seam in `providers/` and that witness
caught it. The hosted assembly's factory
(`labcairn/cli/commands.py::_claim_extraction_backend`) calls it, so the
route `POST /claims/extract` resolves a backend per request over the
caller's tenant context.

**The transport is configuration, not a new protocol.** It is the same
`PydanticAiModelProvider` the suggestion loop and the role loop use, through
the same `build_model` factory, so the credential reaches a provider SDK in
the one expression (`pydantic_models.py`) every real call uses. The probe
record is read from the store under `(endpoint, model, protocol)`: the
extraction asks for a schema, so an unprobed provider is refused
`model_schema_unprobed` rather than assumed to do structured output.

## 2. The configuration

One workspace file — `providers.json`, next to `providers` and
`model_suggestions`, read by the same reader
(`labcairn/providers/authorisation.py`):

```json
{
  "providers": {
    "<provider-name>": {
      "protocol": "openai" | "anthropic" | "openai-compatible",
      "model": "<model name>",
      "base_url": "<only for openai-compatible>",
      "credential_env": "<NAME OF AN ENVIRONMENT VARIABLE>"
    }
  },
  "claim_extraction": {
    "provider": "<provider-name>",
    "destination": "<the hostname or URL the material may go to>",
    "subject_ref": "<the project whose material may be sent>",
    "granted_by": "<who authorised it>",
    "granted_at": "<ISO-8601 timestamp>",
    "scope": "<material key or prefix; optional, defaults to the project>",
    "expires_at": "<ISO-8601 timestamp; optional>",
    "grant_id": "<optional>"
  }
}
```

* **Credentials never enter the repository.** `providers.json` holds the
  *name* of the environment variable (`credential_env`) or a path
  (`credential_file`); the value lives in the deployment's environment or a
  file outside the checkout. Nothing in this repository records a key.
* **The record is the grant.** `labcairn.application.approvals.
  transmit_grant_from_record` turns it into the `external_transmit` /
  `transmit` grant row the permission layer reads, with the id prefix
  `grant-claim-extraction` so an extraction grant never collides with the
  suggestion loop's for the same subject. The reader in `providers/` returns
  the record only; the grant is built in the layer that owns consent.
* **Opt-in by field, not by flag.** Absence is the off switch: no file, no
  `claim_extraction` record, or a required field still carrying
  `TBD by owner` leaves the service up and the route refusing.

## 3. Both paths, and what watches them

| Path | What happens |
| --- | --- |
| **Unconfigured** — no `providers.json`, no record, a draft record, a provider name the file does not configure, a credential the environment does not hold, a file that is not JSON | `extraction_backend_for` returns `None`; `POST /claims/extract` answers **403 `claim_extraction_no_provider`** and writes nothing. **The refusal's reason and words are unchanged from before this card.** |
| **Configured** — a filled record pointing at a configured provider with a readable credential | the backend reaches the route; an extraction the caller holds an approval for runs the layer's approval → transmit → schema → grounding gates and records a `model_proposal` with `created_by_id="<provider>:<model>"`. |

Before this card the configured path did not exist on the hosted service;
the only witnesses of it were the in-process `send=` injection in
`tests/test_api.py`. The witness of the *wiring* is now
`tests/test_hosted_extraction.py` (9 tests), over real `providers.json` files
and the fixture transport in `tests/extraction_fixtures.py` — **tests only**,
no socket, no key spent.

The fixture replaces `labcairn.hosted.extraction.build_extraction_transport`; the
record reader, provider lookup, credential load and grant build run
unchanged, so a green witness exercises every step that decides *whether* to
ask.

## 4. Measurements (2026-12-14, this worktree's `uv sync --frozen` venv)

`--basetemp` was outside the repository on the E drive, a different directory
per run.

| Command | Exit | Result |
| --- | --- | --- |
| `pytest -q tests/test_hosted_extraction.py` | 0 | 9 passed |
| `pytest -q tests/test_provider_redaction.py` | 0 | 28 passed |
| `pytest -q tests/test_api.py tests/test_api_refusal_words.py` | 0 | 114 passed, 1 skipped (POSIX permission bits) |
| `pytest -q tests/test_service_model_wiring.py tests/test_cli_suggest.py tests/test_provider_ceiling.py tests/test_model_registry_api.py tests/test_hosted_cli.py tests/test_hosted_isolation.py tests/test_service_launch.py tests/test_cli_serve_seam.py` | 0 | 128 passed |
| `pytest -q tests/test_ci_shard_coverage.py tests/test_evaluation_harness.py` | 0 | 141 passed |
| `ruff check .` | 0 | clean |
| `ruff format --check .` | 0 | 690 files formatted |
| `mypy --strict` | 0 | no issues in 693 source files |

**Mutation checks** — each mutation was applied to the source in place, the
seam witnesses were run, and the original bytes were restored and compared
byte-for-byte (the harness lives outside the repository):

| Mutation | Witness | Result |
| --- | --- | --- |
| `_claim_extraction_backend` returns `None` again (the route wires nothing) | `test_a_filled_record_wires_a_backend_and_the_extraction_lands` | red |
| `read_claim_extraction_record` reads `model_suggestions` instead | 3 witnesses | red |
| `extraction_invocation` drops `structured` | `test_a_filled_record_wires_a_backend_and_the_extraction_lands` | red |
| the backend forgets `capabilities=transport.capabilities()` | 2 witnesses | red |

**Two CI failures the first push found, and what they changed.** The `lint`
job refused the partition because the new test file sat in shards 6–7, which
are not yet in branch protection's required set (`pending_protection_addi-
tions` in `docs/ci/required-checks-reading.json`); it was moved into protected
shards 4 (Ubuntu) and 5 (Windows). `tests/test_capability_namespaces.py`
refused the seam's original home in `labcairn.providers` — the ADR-0006
boundary — so the seam moved to `labcairn.hosted.extraction` and the grant
builder moved to `labcairn.application.approvals`. After the move the
`test_reveal_call_sites_are_exhaustive` witness is **unchanged**: the seam's
scrubber is no longer in `providers/`, so the one provider-factory site the
witness names is again the only one. Both failures are witnesses doing their
job, not obstacles.

## 5. What the owner must supply for the real provider

1. **The provider entry** in the deployment's `providers.json`: protocol,
   model name, and `base_url` if the protocol is `openai-compatible`.
2. **The credential source**: the name of an environment variable (or a
   path to a file outside the checkout) that holds the API key. The key
   itself is the owner's and is never recorded here.
3. **The authorisation record** under `claim_extraction`: which provider,
   which **destination host**, which **project** (`subject_ref`) and the
   scope of material that may be sent, who granted it and when, and an
   expiry if there is one.
4. **A probe of that provider** — the extraction asks for structured output,
   and an unprobed provider is refused `model_schema_unprobed`. The probe
   machinery already exists (`labcairn.cli.commands`' probe command).

## 6. What remains unverified

* **No real provider request was made.** The interface's wire shape is the
  proven shape pydantic-ai already uses on the suggestion and role paths, but
  no vendor was asked and no vendor's structured-output behaviour was
  measured for this route.
* **No hosted deployment was started.** The hosted assembly's tenant
  context (`account_context`) reaches `extraction_backend_for` over the
  tenant's own workspace root; that was not driven end to end against a
  running hosted service.
* **The shard costs for `tests/test_hosted_extraction.py` were unmeasured
  when the file first landed** (`0.0`, placed in the longest shard as a
  guess), and **were re-measured from this card's own CI run** (run
  `49308730062`) on the same day: 1.44 s on Ubuntu, 0.92 s on Windows, with
  the rest of the table re-anchored. The new figures and the anchor they
  were measured at are in `.github/ci-shards.json`; the documents that
  print the offline cost totals were corrected with them.
* **The owner's record content** — destination, subject, scope, window — is
  the owner's decision; this card only defines where it goes and what it
  means.

## 7. Files

* `src/labcairn/hosted/extraction.py` — new: the interface, the
  configuration point, the transport and the invocation builder.
* `src/labcairn/providers/authorisation.py` — `CLAIM_EXTRACTION_KEY` and
  `read_claim_extraction_record`; the reader still returns a record and
  nothing from the permission layer.
* `src/labcairn/application/approvals.py` — `transmit_grant_from_record`,
  the shared grant builder both features use (the CLI's `_suggestion_grant`
  delegates to it, same behaviour).
* `src/labcairn/cli/commands.py` — `_claim_extraction_backend` reads the
  seam instead of returning `None`.
* `tests/extraction_fixtures.py` — the fixture provider, tests only.
* `tests/test_hosted_extraction.py` — the configured and unconfigured
  witnesses.
* **Not changed:** `tests/test_provider_redaction.py`. With the seam outside
  `providers/`, the reveal-site witness is back to its original one site.
* `tests/evaluation/manifest.py`, `.github/ci-shards.json` — the new test
  file is partitioned on both platforms; its cost is the runner's own
  measurement after this card's first run.
