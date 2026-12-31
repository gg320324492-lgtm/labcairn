# LC-P4-PILOT — where the runbook's `approval_ids` come from

**Ticket:** LC-P4-PILOT (pilot execution)
**Date:** 2026-12-02.
**Tree:** based on `main` @ `bd5573f2` ("Re-measure the purge request against
the host's refs, and ask for the pull refs"), Windows 11 Pro, Python 3.12.10.
**Status:** local evidence only. No push, no pull request, no CI run, no
merge.
**Files touched:** `docs/plans/LC-P4-PILOT-runbook.md` (step 3),
`tests/test_pilot_runbook.py` (three witnesses), and this record.

**What is claimed here.** The pilot's runbook named `approval_ids` in its
step 3 and said what happens to an opinion that has none — it is recorded
as unauthorised and **skipped, not asked** — but it never said **who
mints them**, what the operator gets back, or **how an approval is matched
to the opinion it answers**. The gap was recorded in the tree's own
handoff page (`docs/handoff/CURRENT.md`, the note that also says the
suggestion's evidence has nowhere to live), and it still held when this
record was written: the runbook's step 3 named a body field and no step
that produced it.

**This record says what the chain actually is, what was measured about
the change, and what the change does not fix.**

---

## 1. The gap, measured

Read at `bd5573f2`, before this change:

| What the runbook's step 3 said | Where |
|---|---|
| `approval_ids: {feedback_id: approval_id, ...}` — the body's own spelling | `docs/plans/LC-P4-PILOT-runbook.md:250` |
| "the caller presents `approval_ids`, one per opinion consent covers, and an opinion without one is recorded as unauthorised and **skipped, not asked**" | `docs/plans/LC-P4-PILOT-runbook.md:255-258` |
| who the caller is | **nothing** |
| where an approval id comes from | **nothing** |
| how an approval is matched to an opinion | **nothing** |

The tree's own surfaces that could have supplied the missing step existed
and were not named: `POST /approvals` and
`POST /approvals/{approval_id}/grant` (`src/labcairn/api/routes.py:727`,
`:754`) and the CLI's `task approval-request` / `task approval-grant`
(`src/labcairn/cli/commands.py:1897`, `:1985`).

**The handoff's claim re-checked:** the note said the runbook "never names
them". It was true at `bd5573f2`, and it is the gap this change closes.

---

## 2. The chain, as the code has it

Nothing here is new. The chain is the tree's own, and each link was read
from the source.

### 2.1 Ask → 2.2 Grant → 2.3 Spend

**The ask.** `POST /approvals` and `labcairn task approval-request` both
call `application.approvals.request_approval` (`src/labcairn/application/approvals.py:150`). It
plans the operation and mints the approval in state `PENDING`, in one
transaction. It answers with the **approval id** — a UUIDv7
(`src/labcairn/runtime/operation.py:202`) — which the CLI prints:

> `<id>` — pending, lapsing at `<expiry>`. It covers `<capability>` on
> `<resource-key>` in `<root>`. Answer it with `labcairn task approval-grant
> <id>`. (`src/labcairn/cli/commands.py:1977-1981`)

**Asking spends nothing.** It leaves the question pending.

**The grant.** `POST /approvals/{approval_id}/grant` and `labcairn task
approval-grant <approval-id>` both call `grant_approval`
(`src/labcairn/application/approvals.py:224`). **The grant takes no arguments about what is being
approved** — the command's own words:

> This command is the consent, which is why it takes no arguments about
> what is being approved: the question was written down by
> `approval-request`, and an answer that could restate the request would be
> a second place for the scope of a consent to be written.
> (`src/labcairn/cli/commands.py:1994-1998`)

It grants the approval as recorded, or refuses naming why. The id must be
UUIDv7 or the CLI refuses with `invalid arguments`.

**The spend.** `SuggestionLoop._spend_approval`
(`src/labcairn/application/model_suggestions.py:1151`) spends one approval per opinion.
It looks the id up by the opinion's **`feedback_id`**:

```python
approval_id = self._approvals.get(event.feedback_id)
```

(`src/labcairn/application/model_suggestions.py:1167`)

### 2.3 The pairing key is `feedback_id`, and it is on a surface

`approval_ids` is `dict[str, str]` on `ReviewSuggestBody`
(`src/labcairn/api/contracts.py:613`), and the contract says so itself: *"`approval_ids`
maps the chain's `feedback_id` to the approval the caller holds for it"*.

**The keys are machine-readable.** `GET /review/opinions` returns the
round's opinions, and each carries its `feedback_id`
(`src/labcairn/application/review.py:158`, wired at `src/labcairn/api/routes.py:1269`). So an
operator can read the map's keys off a surface.

**The values are not.** Nothing on the CLI, the API or the web surface
mints an approval for a *review opinion*. The derivation that the ask must
match — `suggestion_approval_use`
(`src/labcairn/application/model_suggestions.py:837`) — is used in exactly **one** production
place: the loop's own spend (`src/labcairn/application/model_suggestions.py:1174`). It is **not**
exported from `labcairn.application` (only `claim_extraction_use` is), and
no route or command calls it to *ask*. Measured:

| Question | Answer, and where |
|---|---|
| Which production files name `suggestion_approval_use`? | one: `application/model_suggestions.py` (`__all__`, the definition, and the spend) |
| Does any route or CLI command ask with it? | no |
| Is it exported from `labcairn.application`? | no — `claim_extraction_use` is, `suggestion_approval_use` is not |
| Who calls it to ask? | the tests (`tests/test_apply_cancel_recover.py:687`, `tests/test_model_suggestions.py:282`, `tests/test_service_model_wiring.py:257`) |

### 2.4 The digest is what makes the ask exact

An approval is bound to a digest over
`(schema_version, task_id, capability, resource_key, args, depends_on)`
(`src/labcairn/runtime/operation.py:119-147`), and that digest is **recomputed at the
moment of use** and compared (`src/labcairn/application/consent.py:305-348`). The
CLI says what that means:

> The consent is bound to a digest of these arguments, so the answer that
> comes back authorises this request and not a later one that happens to
> name the same file. … an approval asked for with a different spelling of
> the same intent is a different approval, and the run refuses it rather
> than squinting at it. (`src/labcairn/cli/commands.py:1926-1930`)

For one opinion the request is derived by `suggestion_approval_use`:
the capability `model.request`, the version's material as the resource, and
the arguments `{provider, model, path, excerpts, purpose="transmit"}` —
the excerpt being the opinion's desensitised prompt, built from the
comment and its anchored passage and scrubbed by the `Redactor`
(`src/labcairn/application/model_suggestions.py:193-218`).

**Every input of that digest is readable**, and none of them is on one
surface: the provider, the model, the destination, the subject and the
grant scope come from the workspace's own authorisation record
(`model_suggestions` in `providers.json`, read at
`src/labcairn/cli/commands.py:2988`); the material's key comes from the version's
source (`src/labcairn/papers/chain.py:296`); the prompt's two texts come from the
opinion.

### 2.5 The two ways an approval fails to cover an opinion

This is the distinction the runbook did not draw, and it is the one the
operator needs.

| Case | What the loop records | Where |
|---|---|---|
| **No entry** for that `feedback_id` in `approval_ids` | **`unauthorised`**, opinion **skipped**, `opinions_skipped` incremented, **no request sent** | `src/labcairn/application/model_suggestions.py:1168-1173` |
| **An entry that does not cover the request** — digest mismatch, expired, already spent, another task | **`refused`**, the refusal's reason attached, counted as a failure towards `max_consecutive_failures` | `src/labcairn/application/model_suggestions.py:1192-1202` |

**The second case's order matters.** `transmit_request`
(`src/labcairn/application/model_transmit.py:140`) runs the **transmit check before the
approval is spent**, so a refusal for want of a grant leaves the approval
**unspent** — asking is not spending.

### 2.6 The pairing is not recorded anywhere

An approval row carries the capability, the resource, the digest, the
state and the expiry — and **not** the `feedback_id` it was asked for
(`src/labcairn/db/models.py:445-472`). Measured: `feedback_id` does not occur in the
`ApprovalRow` body. So **which opinion an approval belongs to is kept by
the operator**, in the map passed to `/review/suggest` and in the trial's
own notes.

---

## 3. What the runbook now says

Step 3 gained three subsections, after the existing "authorisation gate"
paragraph:

- **"Where the `approval_ids` come from."** The chain, numbered: **ask**
  (`labcairn task approval-request` / `POST /approvals`) → the approval
  id is a UUIDv7 the command prints, pending, nothing spent; **grant**
  (`labcairn task approval-grant <approval-id>` /
  `POST /approvals/{approval_id}/grant`), and the grant takes no scope
  arguments of its own; **spend**, paired by **`feedback_id`**, read from
  `GET /review/opinions`.
- **"The approval must cover the exact request, and 'exact' is a
  digest."** The digest's parts, and what one opinion's request is.
- **"The difference between a missing approval and a wrong one."**
  **unauthorised and skipped** versus **refused with a reason and counted
  as a failure**. The existing sentence about the unauthorised opinion is
  **kept** — it is the runbook's own and it was right.
- **"Two things the trial has to know before it starts."** The honest
  limitations: **no surface prints the ask for a review opinion today**
  (the CLI prints the exact ask for the provider *probe* —
  `src/labcairn/cli/commands.py:971` — and the review desk has no equivalent), and
  **the pairing is not recorded anywhere**, so the operator keeps it.

---

## 4. The witnesses

Four witnesses were added to **`tests/test_pilot_runbook.py`**, which
already watches this document — so no new test file, no manifest
registration, and no shard-list edit.

**Why that file.** The house precedent for a document witness is the file
named after the thing being watched (`test_threat_model.py` watches the
threat model, `test_review_dossier.py` the dossier). `test_pilot_runbook.py`
already reads `docs/plans/LC-P4-PILOT-runbook.md` and already watches its
steps' evidence and failure paths. A new file would have needed a
`FILE_ASSIGNMENTS` line and a `.github/ci-shards.json` entry, and the
shard file is off-limits to this window.

**The four properties.**

1. `test_step_three_names_the_chain_that_mints_the_approval_ids` — the
   step names the ask route, the grant route, the ask command, the grant
   command and the pairing key; **and the routes and commands it names are
   the tree's own**, read by parsing `api/routes.py` and
   `cli/commands.py` for their declarations, and the pairing is checked
   against the loop's own lookup.
2. `test_step_three_distinguishes_a_missing_approval_from_a_wrong_one` —
   the step keeps "unauthorised" and "skipped", and says "refused"; and
   those two words are the loop's own vocabulary, read from the source.
3. `test_step_three_says_that_no_surface_prints_the_ask_and_says_it_while_it_is_true`
   — the step **states** the limitation that no surface prints the ask for
   a review opinion, **and the tree is searched to confirm it still
   holds**. This is the one claim in the new text that is a negative
   about the tree, and a negative nobody watches goes stale the day a
   route is added. The search parses every module under `src/labcairn`
   and counts the call sites of the derivation; the loop's own spend is
   the one that is allowed, because a spend is not an ask. **When the
   tree grows the surface, this witness is what says the runbook must be
   corrected** — the intended outcome, not a failure to avoid.
4. `test_the_runbook_reader_is_seen_to_fail_for_the_approval_chain` — the
   demonstration.

**The claims are read from the source, not duplicated.** A duplicated
literal would agree with itself instead of with the code, and the runbook
would then be a record of the witness rather than of the tree.

### 4.1 The demonstration, and what it found

The demonstration copies step 3 **in memory**, applies four mutations, and
asserts the checker reports each one. **It found a real hole in the
witness, which is why it is worth having.**

The first version of the checker looked for `feedback_id` anywhere in the
section. Mutating the prose's key — every `` `feedback_id` `` in the
prose changed to `` `comment_id` `` — left the witness **green**, because
the fenced block still carried `approval_ids: {feedback_id: approval_id,
...}` and that illustration satisfied the check.

**The fix follows the tree's own precedent**
(`tests/test_status_consistency.py`, `_fenced_lines`): *a document that
quotes this format inside a fence is illustrating it*. So the prose and
the fenced block are now read apart, and **each** has to carry the
pairing key — the prose in the code span `` `feedback_id` ``, and the body
spec by parsing the key out of `approval_ids: {<key>:` and comparing it.

**Measured, after the fix — every mutation turns the witness red:**

| Mutation | Result |
|---|---|
| `` `POST /approvals` `` → `` `POST /nope` `` | **red** — "the route that asks for consent" |
| `labcairn task approval-grant` → `labcairn task grant-approval` | **red** — "the CLI's own grant" |
| prose `` `feedback_id` `` → `` `comment_id` `` | **red** — "the pairing key, in the prose that tells the operator" |
| body spec `approval_ids: {feedback_id:` → `{comment_id:` | **red** — "the pairing key, in the body spec the operator copies" |
| the limitation sentence ("no surface prints the ask…") replaced | **red** — witness 3, on its own |

The last row is the fourth witness's own demonstration, run against the
document rather than in memory: the sentence was replaced in the runbook
and the witness went red with *"step 3 must say that no surface prints the
ask for a review opinion"*.

The two route claims are also read as **code spans**, not as bare
substrings: `POST /approvals` is a prefix of `POST /approvals/{approval_id}/grant`,
so a plain substring test for the ask would be satisfied by the grant's
mention and the ask's mutation would leave the witness green.

**Each mutation is checked to change bytes before it is credited with
anything** — a needle that matches nothing produces a "mutant" identical
to the original, and the test would then credit a mutation that never
happened.

### 4.2 The shard costs, measured

Editing a file under `tests/` is not free: `tests/test_ci_shard_coverage.py`
watches the recorded costs against the commit they were measured at. The
slack was computed rather than assumed:

| Platform | Shard loads | Slack | `test_pilot_runbook.py` costs |
|---|---|---|---|
| `ubuntu-latest` | 357.6 s each | **214.6 s** | 44.3 s |
| `windows-latest` | 870.4 s each | **522.2 s** | 45.45 s |

The file's cost is well under the slack on both platforms, so the edit
does not unbalance the partition and needs no re-measurement.

**A note on the tree's state, not on this change.** The shard file's
`measured_at` anchor (`f7e899af`) is **not an ancestor of `HEAD`** — the
history was rewritten on 2026-12-02 — and `tests/test_ci_shard_coverage.py`
is **red on this tree** (three failures: the cost anchor printed by
`.github/CI.md`, the cost narration above the shard matrix, and the floor
the narration names). Those failures are **not this change's**: a parallel
window is rewriting `.github/ci-shards.json` and
`tests/evaluation/manifest.py` in the working tree at the same time, and
both files are off-limits here. The runbook witness itself is green.

---

## 5. What is not claimed

- **That the pilot can now obtain the approval ids without deriving the
  arguments.** It cannot. The runbook says so, in the step itself: no
  surface prints the ask for a review opinion. The derivation
  (`suggestion_approval_use`) is the loop's own, and the operator must
  reproduce it — the digest is what says whether the two agree. **A
  surface that printed the ask would be the next piece of work**, and it
  would belong in `cli/` or `api/`, which are not this window's files.
- **That the pairing is recorded anywhere.** It is not (§2.6), and the
  runbook says so.
- **That a real request was made.** No model request was sent; the
  desensitisation checklist is unsigned and the trial material is not this
  window's to send.
- **That the evidence slot is filled.** Step 3's evidence slot is still
  `PENDING`, as the whole runbook's slots are.

---

## 6. Commands run

```bash
uv run pytest tests/test_pilot_runbook.py -q \
    --basetemp=E:/labcairn-local/tmp/bt-runbook-w10
# 45 passed
```
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

The neighbouring document witnesses, and the harness that files the test
files:

```bash
uv run pytest tests/test_pilot_runbook.py tests/test_pilot_decisions.py \
    tests/test_pilot_records_carry_no_names.py tests/test_no_reference_leakage.py -q \
    --basetemp=E:/labcairn-local/tmp/bt-final-1
# 696 passed

uv run pytest tests/test_evaluation_harness.py tests/test_scaffolding.py -q \
    --basetemp=E:/labcairn-local/tmp/bt-final-2
# 93 passed

uv run pytest tests/test_record_citations.py -q \
    --basetemp=E:/labcairn-local/tmp/bt-cites
# 17 passed
```

Five mutation runs against the runbook, each with its own base temp
directory, each restored afterwards:

```bash
# each of: the ask route, the grant command, the prose key, the body-spec
# key, and the limitation sentence
uv run pytest tests/test_pilot_runbook.py -q --basetemp=E:/labcairn-local/tmp/bt-runbook-m<N>
# 2 failed, 42 passed  (the last: 1 failed, 44 passed)
```

Lint, format and types on the changed test file:

```bash
uv run ruff check tests/test_pilot_runbook.py
# All checks passed!
uv run ruff format --check tests/test_pilot_runbook.py
# 1 file already formatted
uv run mypy --strict tests/test_pilot_runbook.py
# Success: no issues found in 1 source file
```

**The base temp directory is outside the repository** (`E:/labcairn-local/tmp`),
and no two runs shared one — pytest clears it on the way in, and two runs
sharing one destroy each other's test tree.
