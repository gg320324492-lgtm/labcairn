# LC-P4-PILOT — the grounded answer, measured against the real model

**Ticket:** LC-P4-PILOT. This record answers the four questions
`docs/acceptance/suggestion-loop-account-three-gaps-2026-12-07.md` §"Real-model
verification is outstanding" left open, and it reports a product defect the
measurement found.
**Date:** 2026-12-07.
**Tree:** `d364df91` (`main` after PR #251's last commit), Windows 11 Pro,
Python 3.12.13, the project's own `.venv`.
**Authorisation:** `docs/plans/LC-P4-PILOT-model-authorisation-draft.md`,
signed by the owner on 2026-11-24, `expires_at 2026-12-24` — read from
`E:/labcairn-local/pilot-ws/providers.json` before the run. The owner
authorised this measurement in this session.
**Status:** local evidence only. No push, no pull request, no CI run. **Two
real requests were spent** — one successful, one deliberately failed — plus
one dry run against a local fake endpoint that spent nothing.

## 1. What was measured, and what was not

The question is narrow: does the merged suggestion loop's prompt change
survive contact with the authorised model? The prompt now asks for two
labelled lines (`GROUNDS:` / `REPLACEMENT:`) instead of one instruction to
"reply with the replacement text"; the loop parses the answer by those labels
and stores a reason beside the replacement.

**The material is synthetic, and that is not a shortcut.** The authorisation
permits the desensitised pilot copy, but the desensitisation checklist
(`docs/plans/LC-P4-PILOT-desensitisation-checklist.md`) is still unsigned, so
no registered excerpt exists to send. The LC-P3-06 precedent's rule —
synthetic samples first — applies unchanged, and the two sentences sent are
the same synthetic pair the 2026-11-25 run used: general scientific prose,
no corpus sentence, no name, no affiliation, no project number.

**What is therefore not claimed:** that a real manuscript excerpt produces a
usable suggestion, that the pilot's step 3 has run, or that the spend is
priced. What is claimed is exactly what was sent and what came back.

## 2. The four questions, answered

| # | Question (from the loop record §3) | Answer | Evidence |
|---|---|---|---|
| 1 | Does the real model answer in the `GROUNDS:` / `REPLACEMENT:` shape at all, and does the loop store only the replacement without labels? | **Yes** | Both labels present; the product's own parser stripped both; `replacement` carries neither label |
| 2 | Is the grounds a reason rather than a restatement, and does the desk show it under the right suggestion? | **Yes, a reason** | The grounds names *what the revision does* (identifies the basis, defines the reported value); it is 184 chars, distinct from the 380-char replacement; the desk draws it under the rewrite (`ReviewDeskView.tsx`) |
| 3 | On a real provider failure, does `classify_exception` produce the `user_action` the desk draws, on the same entry as `retryable`? | **Yes — after a fix** | See §4: the first run returned `retry` for a 401, which was wrong; the corrected code returns `settings`, `retryable=False` |
| 4 | Is the substitute's template in the interface's language what a reader sees on fallback? | **Yes** | `new_text` ends with the product's Chinese rewrite template and the grounds with its Chinese grounds prefix, both read from `model_suggestions.py`; the old English instruction sentence is absent |

## 3. The successful request

Measured from `E:/labcairn-local/phase4-pilot-evidence/LC-P4-PILOT-grounded-answer-2026-12-07/real/run-record.json`:

| Field | Value |
|---|---|
| Model | `MiniMax-M3.1-Flash` (protocol `anthropic`) |
| Endpoint | the authorised one, fingerprint in the record |
| Outcome | `success`, one attempt |
| Duration | 22,282 ms |
| Tokens | in 317, out 2,705 (provider-reported, not estimated) |
| Answer | 587 chars; both labels present |
| Parsed grounds | 184 chars, digest `93c85c81…` |
| Parsed replacement | 380 chars, digest `2916e7c0…`; neither label survives in it |
| Replacement equals the anchor | no |
| Edit produced | yes, author `model:MiniMax-M3.1-Flash`, `grounds` present |

**The answer body is not in this repository.** It sits in the evidence
directory outside the tree, for a person to read, as the authorisation's §8
boundary requires. What the tree keeps is the shape: lengths, digests,
counts and booleans.

## 4. The defect the measurement found

**A 401 was classified as retryable.** The deliberate-failure probe sent an
invalid placeholder credential. The first run, before any change, returned:

```
kind=provider_transient  retryable=true  user_action=retry
```

That is wrong in the way that matters: the desk would have told a reader to
**retry** a request whose credential the provider had just rejected, and the
loop would have retried it up to its attempt ceiling.

**The cause.** `src/labcairn/providers/errors.py::_status_of` read the HTTP
status from `exc.response.status_code`, which is the shape
`httpx.HTTPStatusError` has. The product's real transport is `pydantic_ai`,
whose `ModelHTTPError` carries `status_code` on the **instance** and has no
`response` attribute. So every real status read `None`, fell through to the
class-name fallback, and landed on the transient default.

**The fix.** `_status_of` reads `exc.status_code` first, then
`exc.response.status_code`. Both shapes are held by
`tests/test_provider_redaction.py::test_a_status_on_the_exception_is_read_where_pydantic_ai_puts_it`,
which is mutation-checked: restoring the old body makes it red.

**The re-measured result, after the fix**, on the same real endpoint:

```
kind=provider_auth  retryable=false  user_action=settings
```

A local 401 on the same transport reproduced the shape and confirmed the
exception type, so the fix is checked against the real path and a controlled
one.

## 5. The grounds' quality, on the owner's quality model

The MiniMax request above established the *contract* — the model answers in
the two labels, the parser strips them, the desk draws the reason. It did not
establish the reason's *quality*, and MiniMax-M3.1-Flash is a free fallback
tier in the owner's own provider table. On the owner's instruction the same
question was asked, on the same synthetic pair and the same product prompt
and parser, of the table's recommended main force through the Magpie
gateway at `127.0.0.1:3425` — a different transport, outside the pilot's
authorisation, sent as a quality probe and not as a pilot run.

| Model | Latency | Tokens | Grounds | Replacement | Verdict |
|---|---|---|---|---|---|
| `workbuddy/deepseek-v4.1-flash` | 8.7 s | 154 in / 1,589 out (1,492 reasoning) | 213 chars | 296 chars | **a reason**: names what the revision does — the setpoint sets the dose, the value is the end-of-contact residual |
| `ai/Xing4.1-Preview` | 4.3 s | 129 in / 421 out (305 reasoning) | 188 chars | 318 chars | **a reason**, and the tighter one: one sentence, the same two facts, no restatement |

**What this settles.** The labelled shape is not a MiniMax quirk: both
quality models answer in it, both keep the replacement free of the labels,
and both give a grounds that is a *reason for the revision* rather than a
paraphrase of the passage. The 2026-11-25 run's observation that a stronger
model gives a usable reason is now measured on the table's own picks.

**What it does not settle.** The deepseek run shows the prompt's one real
cost: 1,492 of its 1,589 output tokens were reasoning, and at the first
budget (1,200 tokens) the answer was **cut off mid-sentence** — the
replacement had no full stop and stopped at "start of". A loop that sized
its output budget to the answer's length would truncate a reasoning model's
answer; the budget has to cover the reasoning. That is a product
observation, not a defect in the prompt, and it is recorded for whoever
sets the loop's ceilings.

## 6. What is still open

- **A real manuscript excerpt has never been sent.** The desensitisation
  checklist is unsigned, so no registered excerpt exists. This record sends
  synthetic material, exactly as its predecessor did. The first real pilot
  run is what answers whether the grounds is useful on real prose.
- **The spend is not priced.** Token counts are measured; the cost is not.
- **The gateway probe is not a pilot run.** It bypasses the product's
  provider layer because that layer speaks the authorised provider's
  protocol and gates on an authorised credential; it tests the prompt and
  the parser, which are the product's own, and nothing else.
- **`classify_exception`'s message** is not carried to the wire, and that is
  deliberate: it is a fixed LabCairn template, and `classify_exception` drops
  the upstream text after hashing it (`errors.py:359-361`). The remedy a
  reader acts on is the class name, and that now arrives correctly.

## 6. The driver

The two driver scripts live outside the repository, in the evidence
directory, for the same reason the 2026-11-25 driver does: the tree carries
the record, never the route. `grounded_request.py` sends one request and
records the parse; `probe_auth.py` sends one with a wrong credential and
records the classification. Both read `providers.json` with the product's own
reader and build the transport through `_suggestion_transport`, so the
adapter's five gates are the ones that run.
