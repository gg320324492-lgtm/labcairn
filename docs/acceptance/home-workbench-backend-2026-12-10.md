# The home workbench's backend: the reads and routes the design needs

**Written:** 2026-12-10.
**For:** the owner, and the window that reviews the work.
**Branch:** `claude/practical-jennings-ad7fa2`, based on `ff48ead0`.
**Design it answers:** `docs/design/home-workbench-2026-12-10.md` on
`claude/quirky-shtern-79e125` (commit `7acecb74`). **That document keeps its
own copy of the mapping**; this record is the implementation's side of it and
does not edit the design's branch.
**Status:** implemented locally, witnessed, not committed, not pushed, no
pull request.

This record names ids, counts and timestamps. It repeats no request or
response prose: the conversation's words live in the workspace database,
outside the checkout, and never in a record committed here.

---

## 1. What was added

### 1.1 Project cards -- `GET /projects/cards`

One row per paper project, oldest first. `/projects` is unchanged; a caller
that wants the bare addresses keeps them.

| field | meaning |
|---|---|
| `kind` | `paper` today; the card's slot for a second kind later |
| `project_id`, `workspace_id`, `subject_pseudonym`, `consent_ref`, `created_at` | the project's own address, as `/projects` carries it |
| `title`, `title_source` | the derived title and which answer produced it |
| `latest_round` | the project's newest **permitted** round: `project_id`, `version_id`, `created_at`, or `null` |
| `opinion_count` | opinions in that round |
| `undecided_count` | opinions with no stored verdict, or with verdict `pending` |

The counts are computed through the review desk's own
`read_review_opinions`, so "an opinion" and "undecided" mean on the card
exactly what they mean on the desk. A version the policy denies is not named
as a round; a project with no permitted round is still listed, with
`latest_round` null and zero counts.

### 1.2 Opening a named round -- `GET /review/round?project_id=…&version_id=…`

Without the pair the route answers for the newest permitted round, as before.
With the pair it answers for that exact round: the same material address
(`source_root_id`, `source_key`) and applied state the newest-round form
serves. The pair is all-or-nothing; one id alone is refused with
`arguments_invalid`. A pair the store does not hold or the policy denies is
refused with `source_not_found`, so the three cases cannot be told apart
(ADR-0003 C5).

### 1.3 The agent's configuration -- `GET /agent/configuration`

An explicit shape, never a 404:

| field | meaning |
|---|---|
| `configured` | an entry is readable, a credential resolves, and a destination is known |
| `provider` | the authorisation record's provider, or the first entry in sorted order |
| `protocol` | `anthropic`, `openai` or `openai_compatible` |
| `model` | the entry's model name |
| `destination` | the entry's `base_url`, or the protocol's documented default |
| `credential_present` | whether the configured source resolves to a non-empty value |
| `credential_source` | `environment`, `file` or `null` |

**No secret and no path.** The key's value is never read; the environment
variable's name and the credential file's path are never served. The read
checks presence by `os.environ` and `Path.is_file()` in the layer, so the
providers surface prints no more than it did.

### 1.4 The conversation surface

| route | effect | token |
|---|---|---|
| `GET /conversations` | every conversation, newest first: id, project, title, message count, two timestamps | read |
| `POST /conversations` | open a conversation bound to a project the store holds | **required** |
| `GET /conversations/{id}` | that conversation and its turns, in `seq` order | read |
| `POST /conversations/{id}/messages` | record the reader's turn | **required** |

Storage, revision `0039`:

* `conversations` -- `conversation_id`, `project_id` (cascades with the
  project), optional `title`, `created_at`, `updated_at`;
* `conversation_messages` -- `message_id`, `conversation_id` (cascades),
  per-conversation `seq`, `role` (`reader` | `agent`), `kind`
  (`text` | `proposal`), `text`, `created_at`.

**Ids, counts and timestamps in every listing.** The conversation list is
drawn from the conversation row plus a count and returns no turn field at
all; the turns are the message read's, one conversation at a time. The prose
lives only in the workspace's database, which is outside the checkout, so no
record here repeats it.

## 2. The title decision

The store holds no project title, and this round did not add one. A title
written down at ingest would be a second place to keep a manuscript's name in
step with the file it came from.

**The card's title is the newest permitted version's label**
(`version_label_raw`, the name the author's file carried), falling back to
the ingested file's `display_name` when that label is empty, and `null` when
the project has no permitted round. `title_source` says which of the three
answers produced it: `version_label`, `source_display_name` or `none`.

**The design's own wording is deliberately not used.** The design says the
title is *"the manuscript's own first paragraph"*. Reading each manuscript's
first paragraph for a listing would make every card a material read under the
policy, and the home is a chooser, not a reader. If the owner prefers the
first paragraph, it is a different read with a different cost, and this
record's title decision would change with it.

**Superseded on 2026-12-25.** The owner's pilot feedback settled that
preference: cards showed the author's file names (`v09-en-study`,
`entry-22`, …) instead of what each manuscript is about, so the title rule
now takes the material's own first paragraph first. The read is
`current_texts` over the round's `source_texts` — an indexed store read, not
a file read — and `list_review_rounds` has already asked the policy per
version before a card names a round, so no permission the round did not
already carry is crossed. The version label and then the ingested file's
name remain as fallbacks when the material has no extracted text yet.
`title_source` is now the closed vocabulary `content_first_paragraph`,
`version_label`, `source_display_name`, `none`.

## 3. The conversation security model, and what is deferred

**Read-only and propose-only, by construction.** Nothing in the conversation
surface records a review decision, applies an edit, exports, changes a
setting, or reaches the approval ledger. A conversation has no field for a
verdict. A draft for a comment is a `proposal` turn; sending it to the review
desk is the existing suggestion route, where the per-item approval decides.
The route is not built yet because the agent's transport is not.

**The send is a write and presents the session token** like every other
mutating route; the token guard refuses a send without it, and a foreign
origin is refused before the token is read.

**What is deliberately deferred, and why.**

* **The agent's transport.** The design says plainly (section 3.1) that what
  a conversation may send, under what consent and against what ceiling is a
  design of its own. There is no conversation transport today. So
  `POST /conversations/{id}/messages` keeps the reader's turn and answers
  `reply_deferred: true` with `agent_reply: null`. A send that invented a
  reply would be the product claiming a model answered when nothing was
  asked.
* **The agent's read loop over the service's read tools.** It follows the
  transport; without one there is no loop to run.
* **Progressive delivery, a stop control, and the per-turn "what was sent"
  line.** All three are properties of a request that leaves the machine, and
  nothing leaves it yet.
* **The ceiling and the spend** the design lists beside the agent's
  configuration (section 6). The configuration entry carries an output
  ceiling and the provider layer keeps a token ledger, but a conversation has
  no transport and therefore no spend to report. Reporting a ceiling with no
  way to spend it, or a spend of zero as if it were a measurement, would be
  an answer to a question nobody asked.
* **The proposal's route to the desk.** It is the existing suggestion route
  plus the existing per-item approval; wiring it waits for a proposal to
  exist.

## 4. Witnesses

`tests/test_home_api.py` (new) watches each row through the service app on
the chain's own fixture:

* the card carries the derived title, the newest round and both counts, and
  a recorded verdict moves the undecided count;
* a project with no permitted round is still a card, with no round and zero
  counts;
* the pair opens the older round while the pairless form still opens the
  newest; half a pair and an unknown pair are refused;
* the agent's configuration reports the entry's protocol, destination, model
  and credential presence, and the response text carries neither the key nor
  the credential file's path;
* an absent `providers.json` is an explicit unconfigured answer;
* the conversation round trip -- new, list, read, send -- keeps the reader's
  turn and says the reply is deferred; the list carries counts and no prose;
* starting and sending without the token are refused, and a foreign origin is
  refused;
* a conversation about an unknown project, and a send to an unknown
  conversation, are refused.

`tests/test_store_migrations.py` now names the two new tables and keeps its
parity test between the migration and the ORM models.

Measured on this worktree, with `TEMP`/`TMP` under `E:/labcairn-local/tmp`
and `--basetemp` outside the checkout:

* `tests/test_home_api.py` -- all tests pass;
* `tests/test_store_migrations.py` -- all tests pass;
* `ruff check`, `ruff format --check` and `mypy --strict` on every touched
  source and test file -- clean.

**Not measured:** the shard costs. A change under `src/` and `tests/` makes
the shard-cost witness fail until `.github/remeasure_shards.py` reads a new
CI run; that run is the owner's to start, and no pull request is opened here.

## 5. Mapping to the design's section 6

| design row | what it asked for | this build |
|---|---|---|
| the project list | a listing with the title and the newest round's summary | `GET /projects/cards` |
| a project's facts | per-project opinion and undecided counts | the same route's `opinion_count`, `undecided_count` |
| opening a project | a named `(project_id, version_id)` address and applied state | `GET /review/round` with the pair |
| the agent's configuration | provider, model, credential presence, ceiling, spend | `GET /agent/configuration`; ceiling and spend deferred (section 3) |
| a conversation | list, create, read, send; loop, delivery, what-was-sent | list / create / read / send built; the rest deferred (section 3) |
| a write | a sent message presents the session token | the token guard covers the two writes, and a witness says so |

The design document on `claude/quirky-shtern-79e125` keeps its own copy of
this mapping; this record does not edit that branch.

## 6. What the owner must decide

1. **The title's source.** This build derives it from the newest version's
   label (falling back to the file's name). The design's own sentence says
   the first paragraph; choosing that changes the read and its cost.
2. **When the conversation transport is designed.** The send route is an
   honest record today; it becomes a conversation when the transport's
   authorisation, consent and ceiling are decided.
3. **Starting a CI run.** The shard costs must be re-measured from a runner
   before the required checks can be green; no push and no pull request were
   made here.
