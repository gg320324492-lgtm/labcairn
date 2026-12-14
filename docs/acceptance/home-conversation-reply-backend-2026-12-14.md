# The home conversation's reply: the gate path, the recorded turn, the refusals

**Date:** 2026-12-14
**Kind:** backend card of the home workbench (Phase 5.3)
**Branch:** `claude/distracted-borg-6f084e`, from `main` at `d23ee1a6`
**Status:** implemented and witnessed locally; the CI run and the shard-cost
re-measurement are recorded in §6 when they land.
**Defers from:** `docs/acceptance/home-workbench-backend-2026-12-10.md` §1.4,
which recorded the reader's turn and answered `reply_deferred: true` because the
product had no conversation transport.
**Follows:** `model-registry-backend-2026-12-11.md` (the registry and the
honoured choice) and `model-registry-real-service-2026-12-12.md` (one
authorised real request, outside this path).

This record names routes, fields, refusals, ids and counts. It repeats no
reader's or model's prose: a conversation's words live in the workspace's
database, outside the checkout, and never in a record committed here.

---

## 1. What this card is

A turn posted to a home conversation used to be recorded with no answer. It now
gets one when the gates permit one, and a refusal with a reason when they do
not:

1. the reader's turn is recorded first, and it stays recorded whatever follows;
2. the turn's model is resolved — the body's `model_id`, else the model the
   conversation registered last, else the id the thread was opened under — and a
   model this service cannot resolve refuses rather than substitutes;
3. the reply walks the path the repository already has
   (`application/model_request.request_model`): budget preflight, the
   `external_transmit` grant, then the single-use `model.request` approval, and
   only a permitted request reaches a wire;
4. the answer is recorded as the thread's next `seq` with rôle `agent`, and the
   existing read path (`GET /conversations/{id}`) serves it;
5. a service with no transport wired refuses
   `model_suggestion_no_provider`, which is what keeps the real provider path
   wired and **unexercised**.

## 2. What was built

| File | What changed |
|---|---|
| `src/labcairn/application/conversation_reply.py` (new) | The reply path. `conversation_reply_use` is the one derivation of the approval's arguments (the task area, the prompt and the reader's words as the excerpt, purpose `transmit`); `reply_to_conversation` resolves nothing itself — the route hands it the resolved entry — spends the approval through `request_model`, and records the agent turn. `ConversationReplyBackend` carries an optional transport factory and the grants an operator's record supplies. |
| `src/labcairn/application/home.py` | `ConversationTurn` gains `reply_refusal`; `next_conversation_seq` and `register_conversation_model` are the public spellings the reply path shares with the reader's turn, so the sequence rule and the once-per-id registration rule exist once; `conversation_model_choice` answers the id a thread speaks under (latest registration, else the row's opening choice). |
| `src/labcairn/api/routes.py` | `POST /conversations/{id}/messages` records the turn, then answers it; a refusal is reported in the body with `reply_deferred: true` and `reply_refusal`, and the reader's row is kept. New `POST /conversations/{id}/approval-use` answers the `ApprovalUse` fields for one turn, so the approval door and the spend derive the same arguments. |
| `src/labcairn/api/contracts.py` | `ConversationMessageBody.approval_id`; `ConversationApprovalUseBody`. |
| `src/labcairn/api/app.py`, `src/labcairn/hosted/backends.py`, `src/labcairn/cli/commands.py` | `create_app(conversation_reply=…)`, a hosted factory (returns `None` — see §4), and its wiring. |
| `src/labcairn/application/refusal.py` | Two reasons: `conversation_model_unresolved` (a service with no registry for the id the thread speaks under) and `conversation_model_not_chosen` (no body choice and no thread choice). |
| `web/src/api/generated.ts` | Regenerated from the Python models; two additive fields and one new body type. |
| `tests/test_conversation_reply.py` (new) | Nine witnesses (§3). |
| `tests/test_api.py` | The mutating-surface list gains the approval-derivation route. |

**The purpose is the closed vocabulary's `transmit`.** The security layer
admits four permissions and five purposes, and a grant is read against one of
each. What separates a conversation's authorisation from the suggestion desk's
is the **subject** (the task the thread is in) and the **scope** (the task area
the approval addresses) and the **destination** (that model's own endpoint) —
not a purpose name invented for the home.

## 3. What was measured

Nine witnesses in `tests/test_conversation_reply.py`, all green at the tree this
record describes:

| Property | Witness |
|---|---|
| the reply is recorded and the read serves it | `test_a_granted_turn_records_the_reply_and_the_read_serves_it` — an `agent` turn at `seq` 2, the registry id on it, `current_model_id` moved |
| the request is the composed prompt and the reader's words | `test_the_request_is_the_composed_prompt_and_the_reader_words` |
| the approval is spent once | `test_a_spent_approval_is_refused_and_the_reader_turn_survives` — second turn reports `approval_missing`, no second agent row, one wire call |
| the grant must reach the task area | `test_a_grant_for_another_place_does_not_cover_a_conversation` — `consent_scope_not_covered`, no transport built |
| no transport, no reply | `test_a_service_with_no_transport_records_the_turn_and_refuses_the_reply` |
| no chosen model, no reply | `test_a_turn_naming_no_model_is_refused_and_its_words_are_kept` |
| no registry, no resolution | `test_a_conversation_whose_model_the_service_does_not_hold_is_refused` |
| the thread's own choice is resolved, not the first entry | `test_the_conversation_answers_under_the_model_it_chose` (two models offered) |
| the door and the spend derive one use | `test_the_approval_use_route_answers_the_derivation_the_reply_spends` |

**Mutation checks.** Each mutation below was applied to the reply path, the
witnesses run, and the file restored:

| Mutation | Result |
|---|---|
| the route drops the recorded reply | 2 red |
| the purpose becomes a home-specific word | 4 red |
| the subject becomes the root id rather than the task | 4 red |
| the agent turn is written at `seq` 1 | 3 red |
| the registry resolves its first entry instead of the chosen id | 1 red (after the two-model witness was added; 0 before, which is why it was added) |

**Static checks.** `ruff check .`, `ruff format --check .` and
`mypy --strict src/labcairn` all pass at this tree.

**Document anchors.** Two routes moved (the review suggestion read, the events
stream) and `cli/commands.py` and `api/app.py` grew, which invalidated 24
`path:line` anchors in eleven documents. Every one was re-pointed at the line
that now carries the cited words; `tests/test_status_consistency.py` holds
that property and is green.

## 4. What was not verified

- **No real model request was made.** The tests' transport is a scripted
  double. The service's own wiring (`_conversation_reply_backend`) returns
  `None`, so a main-line service refuses every reply with
  `model_suggestion_no_provider`. Deciding which tenant grants a conversation
  may spend, and building a transport from the resolved entry's credential, is
  a host's decision that this card does not take — it is the follow-up §7
  names.
- **The exchange record is the layer's own shape, not the adapter's.** The
  transport seam here is one request in and one answer out; this path writes an
  `ExchangeRecord` whose usage fields are `Unknown(PROVIDER_OMITTED)`, because
  the seam reports no usage. A wiring that wants measured token counts supplies
  a seam that reports them, as the suggestion run's does.
- **The shard costs were not re-measured on this machine.** A new test file
  needs a runner's measurement; §6 records the run it came from.

## 5. The refusals, as a caller reads them

All are HTTP 200 with the reader's turn recorded, `reply_deferred: true`,
`agent_reply: null` and `reply_refusal` naming the reason:

| `reply_refusal` | Meaning |
|---|---|
| `model_suggestion_no_provider` | This service wired no conversation transport. |
| `conversation_model_not_chosen` | The turn named no model and the thread has spoken under none. |
| `conversation_model_unresolved` | The thread's model is not in this service's registry. |
| `approval_missing` | No approval was presented, or the one presented is spent. |
| `consent_scope_not_covered`, `consent_no_grant`, `consent_destination_not_granted` | The grant does not reach this task area, or no grant exists, or it names another endpoint. |
| `model_answer_empty` | The wire carried the request and nothing readable came back. |

## 6. CI

**Run 49229004521** (the merge commit
`0734522d5042913ae2fda85e6ba27f92fd24f762`) settled at 24 pass, 2 fail,
1 skipping. The two red legs were the shard-coverage witnesses, and they were
right: a new test file has no runner-measured cost, so it sat in no shard.

The costs were then re-measured from that run's own `--durations=0` sections:

```
python .github/remeasure_shards.py 49229004521 \
  --measured-at 0734522d5042913ae2fda85e6ba27f92fd24f762
```

Every shard balances at 200.9 s on Ubuntu and 422.0 s on Windows (ratio
1.000), and the figures the three documents print were carried through —
`.github/CI.md`'s offline total is 1607.0 s, `python.yml`'s floor sentence
names `test_outsider_claim_count.py` at 82.8 s, and the evaluation plan's
wall clock reads 422.0 s / 200.9 s over eight shards. The four shard-coverage
witnesses and the status-consistency witness are green at the tree that
carries them, and the next push re-runs them on a runner.

**The merge with `main` kept both features.** `#309` (the operator guard)
landed while this branch was open; its additions moved `cli/commands.py` and
`api/app.py`, so three conflict hunks were anchor line numbers in the threat
model and the shell plan. The code merged cleanly, the anchors were
re-pointed at the merged tree, and `tests/test_skill_library_api.py` (48)
and this card's own witnesses both pass on the merged commit.

## 7. The follow-up

**A frontend card updates the composer's copy.** The home's copy still says the
reply comes later. The service now answers within one request, so the card
changes the copy and reads `reply_refusal` where it used to read only
`reply_deferred`; it also calls `POST /conversations/{id}/approval-use`, posts
the approval, and sends the approved id with the turn. The UI copy is out of
scope here on purpose: this card is the backend, and the copy is a product
decision the frontend card owns.

**And a host card wires the transport**, which is §4's first bullet: which
tenants may grant a conversation's transmit, and the transport built from the
registry entry's own credential.
