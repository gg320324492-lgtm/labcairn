# Architecture audit recheck — the dead-code verdicts of 2026-12-05

**Date:** 2026-12-06
**Type:** read-only recheck of `architecture-2026-12-05.md` §3.1. No code, test
or document was changed to produce it; the only files written are this one and
the single pointer line added to the top of the original. No suite was run for
the recheck itself.
**Tree measured:** worktree `eager-khorana-7e494c`, branch
`claude/eager-khorana-7e494c`, at `c13deaec` (two commits above `main`'s
`6206a174`; the one commit in between that touches an audited file,
`dfff76a3`, changes `records.py`/`stages.py` run bookkeeping and adds
`tests/test_task_stage_closure.py` — none of the four audited modules
`consent.py`, `papers.py`, `chain.py`, `events.py` changed since the audit's
`e702efda`, so the recheck reads the same bytes the audit read for them).

**Method.** Every call site below was found with `grep -rn` over `src/`,
`tests/`, `web/src/`, `shell/src/`, or read in full. Absence claims are
backed by the exact command shown. Where the audit named a caller, that line
was read, not grepped around.

---

## 1. The audit's error on `consent.decide`

**Audit's words (§3.1):** `decide`/`evaluate_all` have no caller outside the
module — the decision function `decide` is not wired.

**Command:**

```
grep -rn "consent\.decide\|decide(" src/labcairn/application/stages.py
grep -n "def decide\|def evaluate\|def evaluate_all\|def evaluate_each" \
    src/labcairn/application/consent.py
```

**Result: the verdict is wrong.** `src/labcairn/application/stages.py:204`
calls `consent.decide(...)` inside the function that records a policy denial
before refusing it (`stages.py:185-215`; the docstring at `:194` names
`:func:`labcairn.application.consent.decide`` as the door it deliberately
chooses over the raising `evaluate`). The call is a real call, not a doc
reference: the verdict it returns drives `if verdict.denied:` at `:207`.

**It was wrong when the audit was written, not later drift.** The same line
exists at the audit's own measured commit:

```
git show e702efda:src/labcairn/application/stages.py | grep -n "consent.decide"
# stages.py:194  (docstring) and :204 (the call)
```

**What the audit got right and wrong.** `evaluate_all` genuinely has no
caller in `application/` itself — but it *does* have callers in the domain
layer (`papers/assessments.py:298`, `papers/edits.py:218`,
`papers/responses.py:272`, and `consent.evaluate_each` likewise from
`trajectory.py:394`, `guidance/retrieval.py:158`, `papers/*`), so the
"no caller outside the module" half was true of the application layer only,
and the audit did not say that. For `decide` the claim was simply false.

**Correct reading:** `decide` is wired — by `stages.py`, for the one path
where a policy denial must be recorded as an operation before the refusal is
raised. `evaluate` remains the door for every other caller. The "needs
verification whether `decide` predates `evaluate`" question in §3.1 is
answered: it does not need verification, it needs correcting — `decide` is
the deliberate complement of `evaluate`, chosen precisely because `evaluate`
raises and records nothing.

---

## 2. `application/papers.py` — the version-graph writes and reads

**Audit's words (§3.1):** `record_project`, `record_version`, `record_edge`,
`record_confirmation`, `read_version`, `read_edge`, `list_versions`,
`list_edges`, `list_rejections` — callers only in `application/__init__.py`
re-exports; no surface.

**Commands:**

```
for name in record_project record_version record_edge record_confirmation \
        read_version read_edge list_versions list_edges list_rejections; do
  grep -rn "\b$name\b" src/labcairn/ --include=*.py \
    | grep -v "application/papers.py" | grep -v "application/__init__.py"
done
grep -rn "\b<name>\b" tests/          # per name, see below
grep -rn "<name>" web/src shell/src   # per name — zero hits for all nine
```

**Result: the verdict holds, with two refinements.**

- **No product surface.** `api/routes.py` and `cli/commands.py` import
  nothing from `application.papers` (`grep -n "application.papers\|from
  labcairn.application.papers" src/labcairn/api/routes.py
  src/labcairn/cli/commands.py` → empty). Zero hits in `web/src/` and
  `shell/src/` for every one of the nine names.
- **The two `record_version` hits inside `src/` are documentation, not
  calls.** `papers/binding.py:982` and `:1049` say "not through
  :func:`labcairn.application.papers.record_version`" — the binding writes
  the output rows through the store's own writers *because*
  `record_version` asks `source.inventory` about material a published draft
  does not declare. Read in full, both lines explain an avoidance.
- **Test dependencies, by file:** `tests/test_version_store.py` (all nine —
  this file is *the writer's own test*, its docstring says it exists for the
  gap LC-P2-09 T00 left: contracts landed, no way to store them),
  `tests/test_application_refusal_words.py` (the nine writes and reads, as
  refusal-word witnesses), `tests/binding_support.py` (`record_project`,
  used at `:254` to build a project inside a binding test's fixture).

**Judgement: library API, not dead code to delete.** The reasons, in order:

1. **It is the store's write door for a contract the product does hold.**
   The version graph is reachable through `/trajectory/graph` (`read_project_graph`,
   `routes.py:1117`), and `test_version_store.py` is the file that says what
   the writers refuse. A module whose whole behaviour is witnessed by its own
   dedicated test file is not "implemented but unreachable" in the audit's
   sense — it is an internal store API with a witness contract.
2. **The domain layer reaching around it is documented, not accidental.**
   `papers/binding.py` explains in its own docstring why it does *not* use
   `record_version`. When the bypass has a written reason, the bypassed
   door is a seam, not a corpse.
3. **Nothing else in the tree writes those rows.** If `papers.py` were
   deleted, `test_version_store.py` and `test_application_refusal_words.py`
   lose their subject and the version-graph write path would exist only as
   the store's raw writers — losing the refusal vocabulary the application
   layer adds on top.

**Suggestion:** mark the row "library API — the store's write door for the
version graph, exercised by `test_version_store.py`; the domain bypass at
`papers/binding.py` is documented". No surface is missing; nothing is
recommended for deletion.

---

## 3. `application/chain.py` — `read_replies`, `settle_reply`

**Audit's words (§3.1):** zero callers outside `__init__`; `record_feedback`
*is* called — by `papers/binding.py:479`, a domain module.

**Commands:**

```
grep -rn "\bread_replies\b" src/ tests/ --include=*.py
grep -rn "\bsettle_reply\b" src/ tests/ --include=*.py
grep -n "record_feedback" src/labcairn/papers/binding.py
grep -n "record_feedback" src/labcairn/papers/binding.py | head -1
sed -n '90,100p' src/labcairn/papers/binding.py
grep -rn "<name>" web/src shell/src    # zero hits for both names
```

**Result: the verdict holds, and the audit's supporting evidence has a
second error in the same row.**

- **`read_replies` and `settle_reply`: no product surface.** Zero hits in
  `src/` outside `chain.py`/`__init__.py`, zero in `web/src/` and
  `shell/src/`. Their only callers are tests:
  `tests/test_feedback_events.py:1451,1465,1499` (`read_replies`) and
  `:2551` (`settle_reply`), `tests/test_application_layer.py:3951,3961,
  3990,4063-4071` (`settle_reply`, including the comparison against the
  domain's own `papers/replies.settle_reply` at `:3990`).
- **The `record_feedback` evidence is misattributed.** `binding.py:479`
  calls `record_feedback` imported at `binding.py:95` from
  `labcairn.papers.feedback` — a *domain* function with the same name, not
  `application/chain.record_feedback` (`chain.py:1137`). The audit's
  "by `papers/binding.py:479`, a domain module" reads as if the domain
  module called the application-layer door; it called its own twin.
  `application/chain.record_feedback` itself has **no** caller outside
  `chain.py`/`__init__.py` and tests (`tests/test_workbench_real_browser.py:135`).
- **There are two `settle_reply`s.** `papers/replies.py:799` is the domain
  settlement door (the one the API and the domain layers use — see
  `test_application_layer.py:3811` mapping `"settle_reply": "replies.py"`);
  `application/chain.settle_reply` (`chain.py:1282`) is the application-layer
  twin, exercised only by tests. A name appearing twice is exactly how the
  audit's "zero callers" reading can be true of one and false of the other.

**Judgement: library API, keep under observation.** Same reasoning as §2:
the application-layer twins are the seam the tests pin the domain doors
against (`test_application_layer.py` compares the two doors' refusals
side by side), so they are load-bearing for the layering argument even with
no product surface. The honest label is "application-layer twin of a domain
door, witnessed by `test_application_layer.py` and
`test_feedback_events.py`". **The `record_feedback` attribution in the
audit should be corrected** — it currently credits the domain bypass to
the application door.

---

## 4. `application/events.py` — `read_events`

**Audit's words (§3.1, §3.4):** `/events` routes use `StoreEventSource`
rather than `read_events`.

**Commands:**

```
grep -n "StoreEventSource\|/events\|events" src/labcairn/api/routes.py
grep -rn "\bread_events\b" src/ tests/ --include=*.py
sed -n '906,932p' src/labcairn/api/routes.py
sed -n '273,275p' src/labcairn/api/routes.py
grep -rn "StoreEventSource\|event_source" src/labcairn/cli/commands.py
```

**Result: the verdict holds.**

- `GET /events` (`routes.py:906`) and `GET /events/stream` (`routes.py:932`)
  both read through `_event_source(request)` (`routes.py:273`), which
  returns `request.app.state.event_source` — wired at service start to
  `StoreEventSource()` in `cli/commands.py:2913,2923`.
- `read_events` (`events.py:104`) is called by **nothing in `src/`** —
  not by `StoreEventSource`, not by `routes.py`, not by any application
  module. Its only callers are `tests/test_application_layer.py`
  (`:2624`–`:2738`, the full refusal and pagination witness set).
- Note the shape: `read_events` is the *consent-gated* reader (it asks
  `CapabilityId.FS_READ` for the task area before reading), while
  `StoreEventSource.page` reads the store's event log on the caller's own
  session without that gate. The route deliberately uses the ungated port
  implementation; the gated function stands behind the tests.

**Judgement: keep as is.** The audit's reading is correct here —
`read_events` is the layer's consent-gated door, exercised by its own
witness file, while the product surface reads through the port's
implementation. Whether the gated door should also serve the route is a
design question, not a dead-code finding; the audit's "needs verification"
mark on it is the right call and is left standing.

---

## 5. Summary of corrections to the 2026-12-05 audit

| # | Audit claim | Verdict | Correction |
|---|---|---|---|
| 1 | `consent.decide` has no caller outside the module | **Wrong** | `stages.py:204` calls it; the call predates nothing — it existed at the audit's own commit `e702efda`. `decide` is wired for the policy-denial-recording path. The "predates `evaluate`" question is void. |
| 2 | `papers.py` nine operations: no surface | **Holds** | Refine to "library API — the version graph's write door, witnessed by `test_version_store.py`". The two `record_version` mentions in `papers/binding.py` are doc references explaining a documented bypass, not calls. No deletion recommended. |
| 3 | `chain.py` reads unreachable; `record_feedback` called by `papers/binding.py:479` | **Half wrong** | `read_replies`/`settle_reply` unreachable: holds. But `binding.py:479` calls `papers.feedback.record_feedback`, not `application.chain.record_feedback` — the audit's evidence misattributes a domain call to the application door. There are two `settle_reply`s (`chain.py:1282` vs `papers/replies.py:799`); the audit's zero-caller reading is true of the application twin only. |
| 4 | `/events` uses `StoreEventSource`, not `read_events` | **Holds** | Confirmed at `routes.py:273,926,967` and `cli/commands.py:2923`. `read_events` is the consent-gated door, used only by `test_application_layer.py`. |

**What this recheck did not establish.** It did not measure whether any of
the library-API doors should gain a surface — that is the owner's call, and
the audit's "needs verification" marks on `papers/` redundancy and
`read_events` exposure stand as open questions, now with the commands
above attached.

---

## 6. Reproducibility

Every command in this record was run from the worktree root against the
tree at `c13deaec`. The audit's own commit is readable with
`git show e702efda:<path>` for any line quoted from it. No file outside
this record and the pointer line in `architecture-2026-12-05.md` was
written; `src/`, `tests/`, `web/`, `shell/` are untouched.
