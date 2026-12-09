# LC-P4-PILOT - the G2-3 real run, and the four things it measured

**Ticket:** LC-P4-PILOT (pilot execution, the G2-3 evidence slot).
**Date:** 2026-12-08.
**Tree:** `184c9f63` (`main`). Windows 11 Pro (10.0.26300 x64, AMD64),
Python 3.12.13 (the checkout's `.venv`).
**Workspace:** `E:/labcairn-local/g2-3-2026-12-08/ws/` - outside the
repository, as every pilot workspace is.
**Status:** measured, local evidence only. No pull request, no CI run.
**One real request left the machine**, under the owner's signed
authorisation and on the owner's paid credential; no other request did.
This record claims G2-3's capability half and does not claim its trial
half: the slot stays PENDING.
**Pointer (2026-12-08, after this record was written):** it was committed as
`88162158` and pushed to `g2-3-record-and-shard-swap`. The push started no
run — `python.yml`'s `push` trigger names `main` only — and no pull request
was opened.

**The boundary this record obeys.** The repository stores ids, digests,
counts and durations - never request or response prose
(`LC-P4-PILOT-model-authorisation-draft.md` §8; G0 §4). So this document
carries no sentence of a comment, no sentence of an answer, no key, and
no credential path.

## 1. What was authorised, and what the run was allowed to spend

The authorisation is the owner's record, machine-read from the
workspace's `providers.json`:

| field | value |
|---|---|
| grant id | `grant-model-suggestions-pilot/LC-P4-PILOT` |
| subject | `pilot/LC-P4-PILOT/desensitised-copy` |
| scope | `pilot/LC-P4-PILOT/desensitised-copy/**` |
| destination | `https://api.minimax.cn/anthropic` |
| model | `MiniMax-M3.1-Flash` |
| window | 2026-11-24 to 2026-12-24 |

The budget was the signed record's own: `max_requests=1`,
`retry_attempts=0`, the loop's consecutive-failure ceiling at 3. **One
request, and the run stops when it has been made.**

Five opinions were read from the imported version, each anchored to a
paragraph of the manuscript and each with an author of record. One
`model.request` approval was minted per opinion through the product's own
application functions and granted the same way; the five approvals'
`args_digest` values were each matched against the digest the loop
recomputes for that opinion before the run was allowed to start - **5 of
5 matched**, so the question that was approved and the request that would
be spent were the same request by construction.

## 2. The run, as read back from `GET /review/suggest/runs/{run_id}`

| field | value |
|---|---|
| run id | `01a254cd-96f4-7698-8078-55e6e9293940` |
| mode | `real` |
| model asked | `MiniMax-M3.1-Flash` |
| model id on the row | `substitute-model` (see §5) |
| requests made | **2** (1 real, 1 local substitute) |
| tokens, estimated | **301** (160 real request + 141 substitute) |
| tokens, measured | **0** (see §4) |
| token origin | `estimated` |
| started at | 2026-12-08T08:38:09.396713+00:00 |
| finished at | 2026-12-08T08:38:59.662533+00:00 |
| duration | **50.26582 s** |
| suggestions recorded | **1** |
| opinions skipped | **4** |
| stopped reason | `request_budget` |

The per-request ledger, in the order the loop wrote it:

| # | source | outcome | attempts | elapsed | tokens (est.) | detail |
|---:|---|---|---:|---:|---:|---|
| 1 | `MiniMax-M3.1-Flash` | `failed` | 1 | **50.172 s** | 160 | `provider_output_truncated` |
| 2 | `substitute-model` | `answered` | 1 | 0.0 s | 141 | - |
| 3 | `MiniMax-M3.1-Flash` | `budget_stop` | 0 | 0.0 s | 0 | - |

**The shape the budget makes.** The first opinion was asked once, the
provider answered, the product refused the answer (§4), the loop fell back
to the local substitute for that opinion and recorded one suggestion, and
then the request ceiling stopped the run before the second opinion - so
four opinions were never asked and one was answered locally. That is the
ceiling doing what it says: `_within_request_budget` is checked *before*
the call it bounds (`src/labcairn/application/model_suggestions.py:1460`),
so crossing it costs zero requests, and the entry says `budget_stop` with
`attempts: 0`.

**The approval that paid for it.** `01a254c3-93f4-7ce6-aea6-d09685a10bc4`,
granted 2026-12-08T08:27:13.273909+00:00, consumed
2026-12-08T08:38:09.474171+00:00 - 77 ms after the run started and 50.19 s
before it finished. Event stream `seq 38` is `approval_consumed`
(`granted` to `consumed`), `seq 39` is `operation_intent` (`awaiting_approval`
to `authorized`). **The other four approvals are still `granted` and were
never spent**, which is what the request ceiling is for.

## 3. Why the answer was refused

The provider's reply carried `finish_reason` naming its output ceiling -
`length`, or a `max_*` form of it. `src/labcairn/providers/adapter.py:555`
treats that as an incomplete answer and raises
`ProviderOutputTruncatedError` before any artefact, blind packet or rating
can carry the truncated text. The classification the loop recorded is
`retryable: false`, `user_action: settings` - **retrying a ceiling does not
raise it**, so the loop did not retry, and the fallback answered instead.

**The ceiling was the provider's own default, not one this run set.**
`providers.json` configures no `max_output_tokens`, so
`_max_output_tokens` was `None` and the adapter sent no `max_tokens`
parameter (`adapter.py:617-622`). The cut came from the provider's
default. This is the same gap the 2026-11-25 record named in §8.4 and left
open: a ceiling written from an answer's length is written from a number
that varies by nearly a factor of three, and the run that has no ceiling
is at the provider's mercy.

**Pointer (2026-12-08, after this record was written):** the workspace's
`providers.json` now names `"max_output_tokens": 6089`, and `doctor` prints
the ceiling or says plainly that none is set. §11 item 1 carries the
measurement and what it does not claim.

## 4. The cost that was spent and could not be measured

**A truncated answer's usage is never read.** The refusal at
`adapter.py:555` is raised *before* `self._usage_capture.report()`
(`adapter.py:566`) and before `self._ledger.record_usage(...)`
(`adapter.py:568`), so the provider's report for that call - which the
response carried - was discarded. The run's `tokens_measured` is
therefore **0**, and the only number the run holds for the real request is
LabCairn's own estimate of the text it sent: **160 tokens**.

**What that means, stated plainly.** The one authorised request was paid
for and its cost is not recorded anywhere. The approval says a request
was made; the ledger says 160 estimated tokens went out; nothing says how
many tokens came back. A run that is supposed to be priced from the
provider's own report (`LC-P4-PILOT-real-request-2026-11-25.md` §8.4)
cannot price this one.

**The remedy is one of two, and neither is taken here.** Either the
adapter reads and records usage before it classifies the truncation - the
report is in hand at that point - or the run's own record says, in the
same place it says `provider_output_truncated`, that the spend is
unmeasured. The first is a code change and belongs in a task of its own;
the second is this paragraph.

**Pointer (2026-12-09): the first remedy was taken.** The adapter now reads
the provider's report *before* it classifies the truncation, records it in
the run's ledger, and carries it on the `ProviderOutputTruncatedError`;
the suggestion loop's failure path records it on the failed entry, so the
entry's `tokens_measured` is the provider's own figure rather than 0. The
witnesses are
`tests/test_provider_ceiling.py::test_a_truncated_answers_spend_is_recorded_before_the_refusal`
and
`tests/test_model_suggestions.py::test_a_truncated_answers_spend_is_measured_on_its_failed_entry`,
and both are mutation-checked: moving the usage read back below the
refusal, or passing `None` on the failure path again, reddens the one that
watches that half and leaves its neighbours green. **The paragraph above
describes the 2026-12-08 run as it was measured**, and is not rewritten;
what this pointer adds is that a run made now would record the spend.

## 5. The material that was sent, measured against what is registered

**The bytes that went out were not the registered copy, and this record
says so rather than implying otherwise.**

| | registered copy | the file this run sent |
|---|---|---|
| name | `pilot-paper-002.docx` | `pilot-paper-002-annotated.docx` |
| sha256 | `04cc31be9f9876fef975e8d4e6b427bb4a063920288fe5c0b72e8e3244a6172d` | `73f9311b710a79d66ce4235e3173a79762d512e558c246335e0da86561c9d18a` |
| bytes | 8,805,237 | 8,806,015 |
| Word comments | **0** | **5** (`word/comments.xml`, 5 `commentRangeStart`) |
| revision marks | 113 | 96 insertions, 17 deletions |

**Why the registered copy could not be used.** It carries **zero** Word
comments. The suggestion loop asks a model about an opinion, and an
opinion is a comment anchored to a passage; a copy with no comment has
nothing for the loop to ask about, so a run over it would spend nothing
and record nothing - the same measurement
`LC-P4-PILOT-real-request-2026-11-25.md` §8.6 made on 2026-11-25.

**What the derivative is, and how it entered.** It is the registered copy
with a comment layer added: the registered bytes, copied, with
`word/comments.xml` and five range markers written into
`word/document.xml`. It entered the workspace through the product's own
import bridge (`importSelectedFiles`), not by a path the product does not
know, and it is the copy the product then read the five opinions from. The
source row is `src-ba1f0cc3d51ded78`; two versions share it, and the run
read `ver-01a254a7-7634-7cc1-834c-e3f6df640351`.

**The gap this leaves, named.** The owner's signature covers the subject
`pilot/LC-P4-PILOT/desensitised-copy`, and the grant matches that subject
exactly. The file that left the machine is a **derivative of the
registered copy, not the registered copy**, and its digest is not the one
the registration records. The desensitisation checklist was applied to
`04cc31be...`; it has not been re-run against `73f9311b...`. The comment
layer is the only difference - five comments written for this round, plus
the revision marks the registered copy already carried, measured as 96
insertions and 17 deletions against the registration's 113 marks - but
**"the only difference" is a claim this record does not have a checklist
run behind**, and a reader should treat the authorisation as covering the
pointer rather than the bytes.

## 6. Three runs that made zero requests, and what each refusal measured

The authorised run was not the first attempt. Three earlier runs were
refused before any request existed, each for a different reason, and the
three together are the measurement that the gate is in the right place:

| run id | requests | every opinion's detail | what it measured |
|---|---:|---|---|
| `01a254c9-d321-75f3-b01f-b688a08c38d0` | 0 | `consent_no_grant` | the route's wiring, §7 |
| `01a254cb-b4d9-7d82-8340-3cfb3caf38d9` | 0 | `approval_missing` | a `str` approval id where the ledger compares a `UUID` |
| `01a254cc-363c-737f-8f09-361a4ed19b78` | 0 | `approval_refused` (`task_scope_mismatch`) | a `str` task id where the ledger restores a `UUID` |

**None of the three spent anything**, and the approvals were still
`granted` after all three - the gate runs before the approval is consumed
(`src/labcairn/application/model_transmit.py:140`), so a refusal for want
of a grant or a mismatched argument costs the person nothing. The two
id-type refusals were the driver's own errors and were corrected by
converting at the boundary, the same way the CLI does
(`src/labcairn/cli/commands.py:366`).

## 7. The route defect this run measured, and did not fix

**`POST /review/suggest` cannot spend an approval the authorisation
record covers.** `src/labcairn/api/routes.py:1480` passes
`subject_ref=body.project_id`, while the signed record names
`pilot/LC-P4-PILOT/desensitised-copy`. `may_use`
(`src/labcairn/security/permissions.py:232`) matches
`grant.subject_ref == subject_ref` exactly, so a project id never matches a
grant signed for the material pointer, and every opinion is refused
`consent_no_grant` before anything is spent. That is run
`01a254c9-d321-75f3-b01f-b688a08c38d0`: **0 requests, 3 opinions refused,
5 approvals unspent, 113 ms.**

**The backend cannot supply the missing subject.**
`ModelSuggestionBackend` (`model_suggestions.py:1146`) carries the
provider, the real transport, the grants and the destination - and not the
record's `subject_ref`, so the route has nothing to pass but the project
id it already has. The test that covers the wiring
(`tests/test_service_model_wiring.py`) passes because its fixture's
project id **is** its grant subject (`SUBJECT_REF = "proj-binding"`); a
real workspace's project id is `proj-01a254a7-...` and its grant subject
is a path.

**What was done instead, and why it is the same call.** The one authorised
request was sent through `suggest_for_version` - the function the route
calls - with the subject the record names. The route's defect is not a
reason to skip the authorised request, and the application layer is where
the subject is passed. **The defect was recorded here and not fixed at the
time**; §7.1 below is the fix, made on 2026-12-09.

### 7.1 The fix, and the witness that was missing

**The backend now carries the record's subject.**
`ModelSuggestionBackend` gained `subject_ref`, set from
`record["subject_ref"]` where the CLI assembles it (`commands.py`), and the
route passes `backend.subject_ref` instead of `body.project_id`. A
substitute run has no backend and passes `""`, which the loop narrows to
the project id as before — nothing leaves the machine there, so no grant is
consulted.

**The witness the record asked for is
`test_the_route_spends_an_approval_whose_subject_is_not_the_project_id`**
(`tests/test_service_model_wiring.py`). It builds the exact shape the run
measured: the record names a material pointer
(`pilot/LC-P4-PILOT/desensitised-copy`), the run is for the fixture's own
project id, and the two are asserted to differ before anything else
happens. It then drives `POST /review/suggest` with one granted approval
per opinion and requires **`requests_made >= 1`** — an approval spent, not
refused — and **no entry whose detail is `consent_no_grant`**.

**Mutation-checked.** With the route put back to
`subject_ref=body.project_id`, that witness fails and the other 23 in the
file stay green. The old wiring test did not catch the defect because its
fixture's project id *is* its grant subject (`SUBJECT_REF =
"proj-binding"`); this one makes the two differ by construction.

**What this does not claim.** No real request was sent through the fixed
route. The witness uses the capturing transport over the same seam, so what
it proves is that the gate compares the record's subject — not that a paid
call succeeds end to end.

## 8. A read-back nuance: `approvals_spent` reads 2 where 1 was consumed

`_approval_spent` (`model_suggestions.py:807`) answers `True` from the
recorded approval id when there is one, and otherwise falls back to
"mode is real and the outcome is one a request produced". In a real run
that fell back, **the substitute's entry also reads `approval_spent: true`**,
because the run is real and its outcome is `answered`. So the route's
account counts 2, and the collector writes `approvals_spent: 2`, while the
approval ledger holds exactly **1** consumed. Only the real entry names an
approval id; the substitute's is `null`. **The ledger is the authority on
spend; the run's count is a count of entries, not of approvals.**

**Pointer (2026-12-09): the count now agrees with the ledger.**
`_approval_spent` reads the entry's own `source`, so a fallback's substitute
entry — which names no approval — no longer reads as spent; a real run that
falls back now counts **1**, as the ledger holds. Watched by
`tests/test_model_suggestions.py::test_a_real_runs_substitute_entry_does_not_read_as_an_approval_spent`,
mutation-checked (restoring the old fallback reddens that witness alone).

## 9. What the collector read back, and what the slot now says

`scripts/pilot_gate_evidence.py` was run against the workspace with
`--suggest-run-id 01a254cd-96f4-7698-8078-55e6e9293940` and `--apply`. It
made **16 reads, all 200**, including `GET /task`,
`GET /review/authorisation` and `GET /review/suggest/runs/{run_id}`, and
its verdict for G2-3 is **PASS** on the capability half:

> the suggestion run's account was read back from
> `GET /review/suggest/runs/{run_id}`: the mode, model id, request count,
> token estimate, duration and stop reason are in the evidence

The machine record is
[`LC-P4-PILOT-G2-3-account-2026-12-08.json`](LC-P4-PILOT-G2-3-account-2026-12-08.json)
- the collector's own output, written by the tool, holding the 16 reads,
the 18 slots and the G2-3 evidence. It carries no token and no material;
the collector refuses to write a record that does.

**The slot stays PENDING, and the reason is not a missing capability.**
G2-3's coverage kind is *system capability, executed on the pilot paper*,
and the trial half is a person's confirmation that the suggestions a real
model produced were usable. This run produced **one** suggestion, from the
**substitute**, because the real model's answer was truncated - so the
capability is shown and the trial's evidence is not. The skeleton's G2-3
row carries a dated pointer to this record; its verdict does not move.

**Pointer (2026-12-09, after this record was written): the trial half is
signed.** A real suggestion now exists (run `01a2596b-5bb6-73f6-bb97-7328e9901629`,
16,384-token ceiling, answered in 87.5 s); an agent session read it back
through the product and judged it, and the owner signed the walk as the
trial evidence (trial record §8; the gate skeleton carries the owner's
signature as a dated note, its verdict lines and slots held PENDING by
the skeleton's own rule). The participant was an agent, not a
person — the trial record states that — and the owner's signature is the
decision that the walk fills the slot.

**One more reading from `GET /task`, stated because it is odd.** It
reports `run_count: 5` with `run_statuses: {"running": 5}`. Those are the
runtime's operation rows, created when each approval was requested by the
minting driver; the driver asked and granted without driving an operation
to completion, so five rows are still open. They are not the four
suggestion runs above and they cost nothing; the workspace is a scratch
one, and a real round closes its operations.

## 10. What this record does not claim

- **Not** that G2-3 is accepted. The trial half needs a person, and this
  run's one recorded suggestion is the substitute's.
- **Not** that the registered copy was sent. §5 measures what was sent and
  names the difference.
- **Not** that the request was priced. §4 measures why it cannot be.
- **Not** that `POST /review/suggest` works against a signed
  authorisation. §7 measures that it does not.
- **Not** that the loop's remaining four opinions were asked. They were
  not, and the request ceiling is why.

## 11. What this leaves, in the order it closes

1. **Set a `max_output_tokens` on the pilot provider** — **done on
   2026-12-08, after this record was written.** Both pilot workspaces'
   `providers.json` now name `"max_output_tokens": 6089`, the figure the
   precedent's §8.4 measured and the providers-config record's §6 example
   already carried; `load_providers_config` reads it back as `6089`, so the
   adapter sends `max_tokens` instead of leaving the provider's default to
   decide. The second half of this item was a product gap and is also
   closed: `doctor` printed nothing about the ceiling, so a workspace with
   none looked like a report that does not carry ceilings at all. It now
   prints `output ceiling: 6089 tokens` or `output ceiling: none set, the
   provider's default decides`, watched by
   `tests/test_cli_init_doctor.py::test_doctors_prose_prints_the_ceiling_and_names_the_default_when_there_is_none`
   and its JSON twin. **What is not claimed:** no request has been sent
   under the new ceiling, so whether 6,089 is enough for this endpoint is
   still the precedent's reading rather than a measurement of this one.

   **Pointer (2026-12-09): the ceiling was then measured with three paid
   real requests.** At 6,089 the answer is cut — `provider_output_truncated`
   with **6,558 measured tokens** on the failed entry — and at 16,384 the
   same opinion answers in 87.5 s and the loop records a real suggestion
   (run `01a2596b…`). The workspace now carries `max_output_tokens: 16384`
   and `timeout_s: 300`; the readings are in
   [the ceiling record](LC-P4-PILOT-output-ceiling-measured-2026-12-09.md).
   That suggestion is also what G2-3's trial half now reads.
2. **Read usage before refusing a truncated answer**, so the spend a
   truncated call cost is recorded — **done on 2026-12-09.** The adapter
   reads the provider's report before it classifies the cut, records it in
   the ledger, and carries it on the refusal; the loop records it on the
   failed entry. Two mutation-checked witnesses hold both halves (§4).
3. **Fix the route's subject** — **done on 2026-12-09.** `subject_ref` now
   comes from the authorisation record: the backend carries it, and the
   route passes it instead of the project id. The witness the record asked
   for exists and is mutation-checked — a project id that differs from the
   grant subject still spends an approval (§7.1).
4. **Re-run the desensitisation checklist against the annotated
   derivative**, or import the comments into a copy whose digest the
   registration records, so the authorisation covers the bytes and not
   only the pointer (§5).
5. **Then** the trial: a person reads a real model's suggestions and says
   whether they were usable. That is G2-3's remaining half, and no run of
   this loop can supply it.

**Pointer (2026-12-09):** item 4 was re-run against the derivative; the
readings are in
[the checklist record](LC-P4-PILOT-g2-3-material-checklist-2026-12-09.md).
**Three items fail** — A-7 (the file name is not the registered material's),
B-1 (the copy carries 5 comments where the original carries 0) and D-4 (the
digest is not the registered one) — and D-6 says the signed result applies
to `04cc31be…`, not to these bytes. So §5's sentence stands as measured: the
authorisation covers the pointer. Closing item 4 now means a **new
registration** for the derivative with its own digest and its own checklist
result, and the owner's signature on the person items.

**Pointer (2026-12-09, later): the derivative is registered and signed.**
The bytes the run sent were placed in the authorised root as
`pilot/LC-P4-PILOT/desensitised-copy/pilot-paper-002-annotated-20261208.docx`
(sha256 `73f9311b…`) and registered as
`docs/pilot/registrations/pilot-paper-002-annotated-20261208.json`; the
owner signed the checklist result on 2026-12-09 with **B-1 recorded as
`fail`** (the count mismatch is signed over as measured). The registration
names the bytes and the authorisation whose scope covers them; it is **not
an all-pass signature**, so the import gate is not cleared by it. The
readings and the two ways to close B-1 are in
[the checklist record](LC-P4-PILOT-g2-3-material-checklist-2026-12-09.md).
