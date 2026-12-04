# The three web findings, re-checked against the tree

**Status:** CLOSED — all three findings of the 2026-12-01 inventory are closed
on `main`, and this record re-measures each one against the tree rather than
carrying the earlier record forward.
**Date:** 2026-12-05.
**Tree:** `main` at `c68e177c` (the batch-33 merge), worktree
`happy-lehmann-49102f`. Nothing pushed; no pull request; no CI run started.
**Method:** each finding was re-checked by reading the current code and
running its witness, and each witness was mutation-checked — the fix was
reverted to the finding's own shape and the witness went red for the
property. A green witness alone is not a measurement; the red one under the
mutation is.

## 1. The preview's refusal reaches the screen — CLOSED

**The finding.** `readPreview` caught every failure and returned the
fixture, so the service's refusal never reached the screen.

**The tree.** `web/src/views/deliveryCenterClient.ts` re-throws an
`ApiRefusal` and only a non-refusal failure leaves the fixture standing
(`web/src/views/deliveryCenterClient.ts:88-95`). The view holds the preview
as a state — `measured` or `refused` — and a refused preview draws the
refusal with the reason code beside the message and draws **no counts**
(`web/src/views/DeliveryCenterView.tsx:89-98, 271-281`), and the note above
the centre names the refusal instead of saying "Fixture data"
(`web/src/views/DeliveryCenterView.tsx:361-376`).

**The witness.** `web/src/views/DeliveryCenterView.test.tsx` — "draws the
service's refusal when the preview is refused" and "draws no measurement
beside a refused preview".

**The mutation.** The re-throw was replaced with the old catch-everything
shape; both witnesses failed — the screen showed no refusal where the
service had answered and declined. The fix was restored, the witnesses
went green.

## 2. The apply banner keeps the reason code — CLOSED

**The finding.** The apply banner drew the message alone, while the
quality panel drew `reason — message`.

**The tree.** One helper draws every refusal in the centre —
`refusalText` (`web/src/views/DeliveryCenterView.tsx:222-224`), spelled
`reason — message`, the tree's own shape — and it draws the apply's
refusal, the cancel's refusal and the preview's refusal, so the three
cannot drift apart. A decode failure carries no reason and the banner
carries the message alone, which is right: it is not the service's
refusal.

**The witness.** `web/src/views/DeliveryCenterView.test.tsx` — "draws the
apply refusal's reason code beside its message", "draws the refusal's
reason code when the cancel is refused", and the preview's own case.

**The mutation.** `refusalText` was reduced to the message alone; three
witnesses failed — the banner showed a sentence a reader could not tell
from any other refusal. The fix was restored, the witnesses went green.

## 3. The dead switches are gone, and the rule holds — CLOSED

**The finding.** `refuseReview` and `refuseQualityWith` in
`fakeApi.ts` were never set by a test.

**The tree.** Neither name exists in `fakeApi.ts` any more. The quality
route's refusal is answered by `qualityRefusal`, a switch **with a
shape** — one of the three reasons the report's own routes refuse with —
and tests set it; the measurement that removed the two switches found a
third dead one (`applyInFlight`) and removed that too, because it made
the fake answer the cancel route the opposite of the way the service
answers it.

**The witness.** `web/src/test/fakeApiSwitches.test.ts` reads the fake's
source, extracts every field that gates a branch of its own answering,
and requires each to be armable — set by a test, or planted by the fake's
own handling of a request.

**The mutation.** Both dead switches were re-added, each gating a branch
of the fake's answering; the witness failed, naming both:
`the fake carries switches that no test and no request can arm:
refuseReview, refuseQualityWith`. The mutation was reverted, the witness
went green.

## 4. What this measurement did not do

It re-checked three findings; it did not re-take the inventory. The
workbench's other refusals are watched by the witnesses the 2026-12-01
inventory added, and this run's full web suite (33 files, 309 tests) is
the reading of that watching on this tree. A new surface added since
would need its own inventory, not a wider reading of this one.

## 5. The measurements

| check | reading |
|---|---|
| `pnpm test` (web, whole suite) | 33 files, 309 tests, all green |
| `pnpm typecheck` | green |
| `pnpm lint` | green |
| `pnpm format:check` | green |

The three witnesses and their mutations were run on this tree at
`c68e177c`; the mutation files were reverted with `git checkout` and the
tree was clean before the full suite ran.
