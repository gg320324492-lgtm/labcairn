# The delivery centre says what the service said

**Status:** CLOSED — the three findings are decided, the changes are in the
tree, and each one has a witness that was mutation-checked.
**Date:** 2026-12-02.
**Branch:** `main` at `a29f5f22`, modified in the working tree. Nothing
pushed; no pull request; no CI run started.
**Findings decided:** the three in
`docs/acceptance/web-refusal-surface-inventory-2026-12-01.md` §7, and the
one the measurement this record describes added.

This record says what was decided, what changed, what holds the change, and
what the measurement that decided it found.

## 1. The question, and the decision

The inventory recorded three findings and left them undecided, because
deciding them is a product decision and not an inventory's to take. Two of
them — the preview's swallowed refusal and the apply banner's dropped
reason code — are **the same question asked twice about one layer's
failure**, so they were decided together, and the third was decided with
them.

**The decision.** *When the service refuses, the centre draws the refusal:
its reason code and its message, and no measurement of its own beside it.*

That is not a new rule. It is the rule the workbench already follows
everywhere else it draws a refusal — `GuidanceView` draws `reason — message`,
`IssuesView` draws `reason — message`, and this centre's **own quality
panel** draws `reason — message`. The delivery centre's apply banner was
the one place that kept only the message, and the preview was the one place
that threw the whole refusal away. The tree already had the answer; the
decision was to hold this centre to it.

**Why the preview needed more than the banner.** The banner dropped the
*code* and kept the sentence, so a reader could still read what the service
said. The preview dropped both: `readPreview` caught every failure and
returned the fixture, so the service's sentence never reached the screen at
all and the centre drew the sample's counts beside a note saying the
service had not answered. **The service answered. It declined.** A centre
that cannot tell "the service said no" from "the service said nothing" is a
centre that cannot be believed about the round.

## 2. What the service itself says about this

The service's own code is the strongest argument for the decision, and it is
in `src/labcairn/application/review.py`.

**The preview refuses, and it says why.** `preview_review_apply` raises
`ApplicationRefusedError` when the round holds no review decision — the
apply's own guard, mirrored — and its own docstring says:

> The preview shows the same refusal, because a preview that answered
> "nothing will change, you are clear to apply" about a round the apply
> would refuse would be a preview that lied by omission.

**So the case the fallback swallowed is a case the service really has.** The
preview's refusal is not a hypothetical; it is the answer the service gives
to a round nobody reviewed, and the workbench was replacing that answer
with the sample fixture's numbers.

**And the apply refuses for the same reason.** A round with no approved set
is refused by the apply too, so the two refusals the centre drew were two
views of one fact — and the centre drew one of them (the apply) without its
code, while hiding the other (the preview) entirely.

## 3. What changed

### 3.1 The preview's refusal reaches the screen

`web/src/views/deliveryCenterClient.ts` — `readPreview` no longer catches
everything. **A refusal is re-thrown; only a failure leaves the fixture
standing.** The distinction is the service's own: a refusal means the
service understood the request and declined; a failure means it was not
there.

`web/src/views/DeliveryCenterView.tsx` — the preview is a **state** now
(`PreviewState`), not a value: `measured` (the service counted) or
`refused` (the service declined, and said why). A refused preview draws
the refusal **in the preview's own place**, with the reason code beside the
message, and draws **no counts** — the same treatment this centre's
quality panel has always given a refused report.

The note above the centre gained its own case. It used to say "Fixture
data" for everything that was not live; now a refused preview is named as
a refusal, because the centre is drawing neither the workspace's numbers
nor the sample's, and a note that says "Fixture data" there would answer a
question nobody asked and hide the one that was.

### 3.2 The apply banner keeps the reason code

`web/src/views/DeliveryCenterView.tsx` — the banner's state is an `ApiError`
rather than a bare string, and one helper draws it:

```
refusalText(refusal) → refusal.reason === null
                        ? refusal.message
                        : `${refusal.reason} — ${refusal.message}`
```

The same helper draws the preview's refusal, the apply's refusal and the
cancel's refusal, so the three cannot drift apart. The spelling
(`reason — message`) is the tree's own, not a new vocabulary for one
surface.

**One refusal has no code, and that is right.** A decode failure — the
browser could not read the bytes the service sent — is not the service's
refusal, so there is no reason to draw and the banner carries the message
alone.

### 3.3 The dead switches are gone, and the rule that keeps them gone

See §4.

## 4. The measurement: three dead switches, not two

The inventory named two (`refuseReview`, `refuseQualityWith`). The
measurement behind this change found **three**, and found that one of them
was worse than dead.

**How the measurement was taken.** Every field of `FakeApi` that *gates a
branch* of the fake's own answering code was extracted from the fake's
source — `if (this.x)`, `if (!this.x)`, `this.x !== …`, `switch (this.x)` —
and each was checked against every test file in the tree for an assignment.
A field that is only counted, only stored, or only read into a copy gates
nothing; it is a counter or an answer, not a switch. The result on this
tree, before the change:

| switch | gates a branch | set by a test |
|---|---|---|
| `refuseReview` | yes | **no** |
| `refuseQualityWith` | yes | **no** |
| `applyInFlight` | yes | **no** |

Every other switch in the fake — `refuseGrants`, `refuseReport`,
`refuseAnalysis`, `refuseIssueRecord`, `refuseIssueMove`,
`refuseRulePublish`, `refuseRuleRetract`, `refuseWithArguments`,
`refuseWithSchema`, `refuseSearch`, `refusePptIngest`,
`refuseMeetingIngest`, `suggestionOutcome`, `serveLooseEdits` — is set by
some test.

**The third one was not merely dead: it was wrong.** `applyInFlight` made
the fake's cancel route refuse when no round was in flight. The real
service does the opposite. `src/labcairn/api/routes.py` says:

> A cancel that arrives while no round is in flight is still accepted — the
> flag stands for the project until the next apply reaches its first
> checkpoint, which it stops at — because a page that asks to cancel *means*
> the next round it is watching to stop, and a flag that vanished before
> that round started would be a cancel that silently did nothing.

So the fake's cancel answered the opposite of the service's, on a branch
**no test ever entered** — so the difference was invisible to the suite.
It is removed, and the fake now answers the way the service does.

**What the switches became.** `refuseReview` and `refuseQualityWith` are
deleted outright: the surfaces they stood for are covered by the delivery
centre's own fetch stub, and a switch nobody sets answers nothing. The
quality report's refusal is now `qualityRefusal`, a field a test can set
(it was `refuseQualityWith` before, with the same dead shape). The apply's
cancellation flag is now `applyCancelled`, and it is **armed by the fake's
own cancel handler** — the flag the fake plants because a request asked for
it, which is how the service's flag works.

**The rule that holds it.** `web/src/test/fakeApiSwitches.test.ts` (new)
reads the fake's source, finds every field that gates a branch, and fails
if any of them can never be armed. A switch added to the fake and never
used fails **on the day it is added**, rather than sitting unnoticed until
a reader counts the fake's refusals and finds one too many.

## 5. The witnesses, and their mutation checks

A property that is stated and not watched is not held. Every change above
has a witness, and every witness was checked by breaking the property it
holds and confirming that it — and only it — went red.

### 5.1 The witnesses

| witness | holds |
|---|---|
| `DeliveryCenterView.test.tsx` — *draws the service's refusal when the preview is refused* | the preview's refusal reaches the screen, with its reason code |
| `DeliveryCenterView.test.tsx` — *draws no measurement beside a refused preview* | no counts beside a refusal, and the note does not claim the fixture |
| `DeliveryCenterView.test.tsx` — *still falls back to the sample when the service does not answer at all* | a failure is an absence, and only an absence leaves the fixture standing |
| `DeliveryCenterView.test.tsx` — *draws the apply refusal's reason code beside its message* | the banner draws `reason — message` |
| `DeliveryCenterView.test.tsx` — *draws the refusal's reason code when the cancel is refused* | the same for the cancel's refusal |
| `fakeApiSwitches.test.ts` — *can all be armed* | no dead switch in the fake |
| `fakeApiSwitches.test.ts` — *answers the delivery centre's cancel the way the service does* | the fake's cancel semantics match the service's |
| `fakeApiSwitches.test.ts` — *answers the quality report's refusals in the route's own vocabulary* | the quality refusals are reachable and named |

**One witness was replaced, because it held the defect.** The old test
*falls back to the fixture when the preview is declined, and says so*
asserted the sample's counts beside a refused preview — it watched the
behaviour this record removes, and its own comment said so (*"The preview's
refusal is swallowed by the fallback (see the record: `readPreview` catches
and returns the fixture)"*). It was replaced by the three preview witnesses
above. **A witness that holds the defect is not a witness of the product;
it is a witness of the defect.**

**One witness's comment recorded the gap and was corrected.** The apply
refusal's witness said *"(The reason code is not drawn here — see the
record: the quality panel draws it, this banner does not, and the difference
is watched where it is.)"* That sentence is no longer true, and the
witness now asserts the code is drawn.

### 5.2 The mutation checks

Each mutation breaks one property. The column *red* names the witnesses
that failed; every other witness in the file stayed green, which is what
makes the red ones witnesses of their property rather than of the change.

| # | mutation | red |
|---|---|---|
| 1 | the client swallows the refusal again (`readPreview` catches everything) | *draws the service's refusal when the preview is refused*; *draws no measurement beside a refused preview* |
| 2 | the banner drops the reason code (`refusalText` returns the message alone) | *draws the apply refusal's reason code beside its message*; *draws the refusal's reason code when the cancel is refused*; *draws the service's refusal when the preview is refused* |
| 3 | the counts are drawn beside a refused preview | *draws no measurement beside a refused preview* |
| 4 | the note stops naming the refusal | *draws no measurement beside a refused preview* |
| 5 | a dead switch is re-introduced into the fake | *can all be armed* |
| 6 | a switch that is only ever **reset**, never armed — the `applyInFlight` shape | *can all be armed* |

Mutation 6 is the one that proves the rule catches the shape it was written
for: `applyInFlight` was never set by anything, only *read* and *reset* by
the branch it gated, and a rule that counted "assigned anywhere in the fake"
would have called it armed. It is not.

Mutation 2 is the one worth reading twice: the *no measurement* witness
stayed green under it, because dropping the code is a different property
from drawing the counts. A witness that went red for every mutation would
be watching the change, not the property.

**The tree's own rule applied.** A test that fails because of the
project's lint, or because of an unrelated encoding or line-length matter,
is not a witness of that property. Every mutation above was checked for
*which* witness went red, and the answer is always the property.

## 6. What was measured, and what was not

**Measured on this tree, locally:**

- `pnpm run typecheck` — clean.
- `pnpm run lint` — clean.
- `pnpm run format:check` — clean.
- `pnpm run test` — **31 files, 288 tests, all passing** (30 files and 280
  tests before this change: one file added, eight tests added, one test
  replaced by three).
- `pnpm run build` — succeeds; the third-party notices check passes.

These are the five commands the `web` workflow's job runs, run locally.
**No CI run was started and no pull request was opened** — that is the
owner's call, and this record says which of the two it is: the local run is
the evidence until a runner says otherwise.

**Not measured:**

- **The built bundle's behaviour.** The witnesses run against the source
  through jsdom. The built bytes were built, not exercised.
- **The browser channel.** `tests/test_workbench_real_browser.py` is the
  browser channel and skips where Playwright is absent; the delivery
  centre's refusal was not watched there.
- **The service's own answer.** The refusals the centre draws were produced
  by the workbench's own fetch stub, in the service's refusal shape. The
  service's real `arguments_invalid` message for a round with no review
  decision was read from `src/labcairn/application/review.py` and quoted in
  §2, not captured from a running service.

## 7. What this change may have missed

- **The desk's reads have the same shape.** `readOpinions` and
  `readManuscript` in `web/src/views/reviewClient.ts` catch everything and
  fall back to the fixture, exactly as `readPreview` did. The desk's reads
  are not refusals of a round — they are reads of the round's material —
  and the desk's fixture is the *same round's* fixture rather than the
  sample's, so the lie this change removed is not there in the same form.
  **But the shape is the same, and nobody has measured whether the desk
  hides a refusal.** The measurement is a reading of the source, not a
  finding; the finding would be a witness.
- **`readDeliverables` has the same shape too.** It falls back to the
  fixture on any failure, in the same file, and the centre's deliverables
  panel is drawn from it.
- **The other views' fallbacks were not inventoried.** This record covers
  the delivery centre because that is what the three findings named. The
  workbench has other reads that fall back — the review desk's, and
  `rounds.ts`'s — and this change says nothing about them.
- **The fake's unreachable routes.** The measurement found that the fake's
  `/review/apply` and `/review/apply/cancel` handlers were reached by no
  test at all — the delivery centre's own stub answers those routes
  instead. The handlers are now correct (the cancel matches the service),
  and `fakeApiSwitches.test.ts` watches the cancel's semantics directly, so
  the fake's own routes are exercised for the first time. Whether the
  *centre's* stub should be replaced by the fake is a separate question
  and is not decided here.

## 8. The citations this record replaces

The inventory's §7 recorded the three findings as *recorded, not changed*,
and its §4 ranked the apply refusal's missing reason code as a gap. Both
are now acted on, and the inventory's text is left as it was written — a
record says what was decided at the time it was decided, and this record
says what was decided now.

- `docs/acceptance/web-refusal-surface-inventory-2026-12-01.md` §7.1 (the
  preview's swallowed refusal) — **acted on**, by §3.1 here.
- the same §7.2 (the apply banner's dropped reason code) — **acted on**,
  by §3.2 here.
- the same §7.3 (two dead switches) — **acted on**, and the count was
  wrong: three, by §4 here.
- `docs/handoff/batch-22-open-items-2026-12-01.md` §6 (the owner's
  decision, still open) — the decision this record makes, for the owner to
  confirm.
