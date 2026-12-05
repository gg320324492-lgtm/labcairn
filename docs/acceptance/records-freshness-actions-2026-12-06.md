# Records-freshness action record — closing A-1 through A-8 and A-11 (2026-12-06)

**Type:** correction record. Every action below was re-verified against the
tree *before* it was applied — the audit is a reading of one moment, and a
file can move between the reading and the fix.

**Actions taken:** A-1, A-2, A-3, A-4, A-5, A-6, A-7, A-8, A-11 — nine
edits across nineteen documents. A-9 and A-10 were marked *needs human
judgment* in the audit and are untouched; A-12 was marked *keep as
written* and is untouched.

**Tree this record was written in:** this worktree, whose `main` is at
`c13deaec` (the audit's tree was `e702efdad6de4c680e4eb29f371fb8db25a3866c`).
No business code was touched: the diff is `docs/` only.

**Witness:** `pytest tests/test_status_consistency.py` run after every edit
group. Baseline before any edit: 784 passed, 2 failed — both failures are
`docs/design/ui-spec-2026-12-05.md` citing `web/src/test/fakeApi.ts:1614` when
the words it quotes sit on line 1612, a file owned by the desktop-interface
work that post-dates this task and is not touched here. The standard applied
throughout was *no new failure*: the run after the last edit group is
784 passed, 2 failed — the same two, unchanged.

---

## A-1 — G4-acceptance.md, the licence passage

**Audit's words:** "Update — add a dated amendment: root `LICENSE` (MIT)
landed 2026-11-06 at `94ffe70e`; `LICENSE.PENDING.md` deleted" (§2.1).

**Re-verified:** the passage was still verbatim at ~3661 — *"the repository
says so on its own face in `LICENSE.PENDING.md`"* — and `git cat-file -e
HEAD:LICENSE.PENDING.md` exits 128 while root `LICENSE` exists (MIT,
`Copyright (c) 2026 Tonghe Du`).

**Changed:** appended a dated amendment paragraph *after* the original
bullet, leaving the original text intact — the carried item is what G4
measured, and the amendment is what closed it.

## A-2 — G5-acceptance.md, the licence passage

**Audit's words:** "Update — same amendment" (§2.1).

**Re-verified:** the passage was still verbatim at ~471 — *"`LICENSE.PENDING.md`
says in its first line that it is not a licence, and **nothing in this
repository is licensed to anyone**"*.

**Changed:** appended the same dated amendment after the original
paragraph, including the 2026-11-05 owner ruling the closeout carried into
the tree.

## A-3 — the eleven further `LICENSE.PENDING.md` citations

**Audit's words:** "Update or annotate — one-line 'deleted 2026-11-06, see
root LICENSE' note each" (§2.1).

**Re-verified:** every citation still present. Where the surrounding sentence
was itself a *statement of fact* (not a record of a past measurement), a
dated note was appended at the citation or at the sentence; where the
sentence was a historical narrative of the deletion itself
(`docs/acceptance/LC-P2-14-phase2-exit-gate.md:135` — *"the root `LICENSE`
was added, `LICENSE.PENDING.md` deleted"*), the text is correct as written
and was **not** annotated, because a note there would annotate a true
statement. `docs/changelog/phase-2.md` names the file only as history and was
left alone for the same reason.

**Changed, eleven files:** `docs/PHASE_1_WORKORDERS.md` (2 notes — the
§1.4.1 ruling row and the LC-P1-01 build clause), `docs/REVIEW-DOSSIER.md`
(item 4), `docs/acceptance/LC-P1-13-fixtures.md` (2), `docs/acceptance/
LC-P1-14-font-licence-audit.md` (3), `docs/acceptance/LC-P1-14-release-
contents.md` (3 — the sdist root list, the wheel member list, and §9's
licence row), `docs/plans/LC-P1-01-approved-amendments.md` (gate 4),
`docs/plans/LC-P1-01-task-breakdown.md` (3 — the decision block, the
placeholder-form recommendation, and wave-1.7's exit checkpoint),
`docs/plans/LC-P1-13-14-task-breakdown.md` (§1.4.1), `docs/plans/
PHASE_2-work-orders-draft.md` (the not-tickets entry), and
`docs/adr/ADR-0013-report-export-libraries.md` (the fpdf2 and borb rows).
Each note carries the deletion date, the commit, and a pointer to the root
`LICENSE`.

## A-4 — LC-P3-05-shell-skeleton-2026-11-10.md:530

**Audit's words:** "`scripts/` → `shell/scripts/`" (§4.1).

**Re-verified:** `shell/scripts/rehearse-live-guard.mjs` exists; no
`scripts/rehearse-live-guard.mjs` does.

**Changed:** the path in the witness sentence now reads
`shell/scripts/rehearse-live-guard.mjs`.

## A-5 — LC-P3-05-install-drill-2026-11-14.md:78

**Audit's words:** "`src/` → `shell/src/`" (§4.1).

**Re-verified:** `shell/src/config.mjs` and `shell/src/main.mjs` exist.

**Changed:** both installed-file paths now read `shell/src/…`.

## A-6 — LC-P4-PILOT-attest-refuses-dangling-source-2026-11-27.md:127

**Audit's words:** "`report/` → `reports/`" (§4.1).

**Re-verified:** `src/labcairn/reports/build.py` exists; the cited
`src/labcairn/report/build.py` does not.

**Changed:** the C1 re-verification path now reads
`src/labcairn/reports/build.py`.

## A-7 — three pointers to acceptance records that were never created

**Audit's words:** "the named acceptance records were never created; point
to the records that do exist or mark the slot as retired" (§4.2).

**Re-verified, and the target of each pointer found:**

- `docs/plans/LC-P1-13-14-task-breakdown.md:442` names
  `docs/acceptance/LC-P1-14-real-provider.md`. Never created. The smoke it
  names *was* run — twice, on a credential the owner supplied — and its
  measured results live in `docs/acceptance/G5-acceptance.md`'s protocol
  gate-class row 5 and in `docs/acceptance/LC-P2-26-ci-provider-secret.md`.
  Both T04's task row and the "T04 waits" paragraph now carry a dated
  correction pointing there. (The T04 row's original claim — *"T04 waits on
  the owner's answer"* — is also corrected, since the answer did come.)
- `docs/plans/LC-P2-14-ablation-protocol.md:142` names
  `docs/acceptance/LC-P2-14-acceptance.md`. Never created. The results
  landed in `docs/acceptance/LC-P2-14-phase2-exit-gate.md` (the exit gate's
  measured answer), with the machinery's record in
  `LC-P2-14-rating-closeout.md` and the run's own record in
  `LC-P2-14-unseen-material.md`. §7 now carries a dated correction naming
  all three.
- `docs/plans/PHASE_2-mentor-trajectory-work-orders.md:256` names the same
  never-created record and says so on its own face (*"and that record does
  not exist"*). A dated correction now points at the exit gate, which closed
  the phase.

## A-8 — G1-G2-human-review-checklist.md:329

**Audit's words:** "`G1-G2-human-review.md` was never created; the
checklist and `G1-G2-owner-review.md` are what exist" (§4.2).

**Re-verified:** no `G1-G2-human-review.md` exists; both siblings do. The
checklist's own header already records that its review *was* run and
confirmed by the owner on 2026-11-05, in
`G1-G2-owner-review.md`.

**Changed:** step 1 of §7 Write-back now carries a dated correction: no
record was ever created under that name, the run's record is
`G1-G2-owner-review.md`, and — because that record states the run is *not*
an independent review in the checklist's sense — the board's independence
rule for G1 and G2 stays unmet and steps 2–4 were never discharged.

## A-11 — docs/EVALUATION.md header date

**Audit's words:** "header date predates the file's own last commit
(2026-11-06)" (§1).

**Re-verified:** header read `Updated: 2026-10-15`; the file's last commit
is 2026-11-06.

**Changed:** header now reads `Updated: 2026-11-06`.

## Not done, and why

- **A-9** (three named tests/scripts that may have been renamed or never
  existed): needs human judgment, per the audit. Untouched.
- **A-10** (POSIX-witness claims C-2, C-3): needs human judgment. Untouched.
- **A-12** (`batch-19-review-2026-11-28.md:187`): the record itself flags
  its dangling reference. Kept as written, per the audit.

---

*Written 2026-12-06 against `main` at `c13deaec`. No business code, no
`src/`, `tests/`, `web/` or `shell/` file was modified.*
