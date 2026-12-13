# The owner's answers, 2026-12-13 — the pilot verdict, the home design, and the hosted policy

**Kind:** a dated decision record. The answers below were given in the
session's decision dialogs on 2026-12-13; each names the policy it settles
and the work it leaves open.

## The pilot gate (LC-P4)

- **Verdict: passed.** The owner signed the 2026-12-09 agent walk as the
  trial evidence for G1-2..G1-4 and now closes the P4-G1 gate as passed,
  with G1-4's student-participant condition recorded as **not met
  literally** — the participant was an agent session, as the trial record
  says. The skeleton's slots keep their measured cells; the verdict is
  recorded as a dated note in `P4-G1-G4-record-skeleton.md`.

## The home workbench's design

- **The ChatGPT design handoff's direction is chosen** over the
  blue-pencil editorial direction. The two readings are in the design
  documents read during the decision
  (`docs/design/home-workbench-2026-12-10.md` and
  `docs/design/ui-redesign-2026-12-09.md`, on the unlanded design branch);
  landing the chosen direction and implementing it front-end first is a
  new card.

## The Skills library

- **Visibility: shared within the organization.** A Skill belongs to its
  organization; members may select each other's styles. Public-library
  visibility is not chosen.
- **Distillation requires the mentor's consent first**, recorded before
  the style is distilled; the material and consent rules apply unchanged.
  Both are policy changes whose implementation (front end first for the
  visibility surface) is open work.
- **Amended the same day: user-facing distillation is closed for the
  initial trial (2026-12-13).** The product is still a design under a small
  trial, and self-service distillation stays closed while it runs; whether
  to reopen it is a future decision for when the trial expands. Until then
  the Skills are curated by the operator and served from the server — the
  operator-side distillation capability remains the intended path — and a
  member's part is to pick one in the library, pick one while revising, and
  download one the server provides. **The consent rule above governs the
  operator's own curation on the service, not a control in the app.** The
  consent-gate frontend (PR #293) was withdrawn unmerged, and the library's
  surfaces now offer no way to create a style. The implementation record is
  `docs/acceptance/skills-library-download-2026-12-13.md`.

## The hosted platform

- **The store stands as built**: one SQLite store per organization under
  `LABCAIRN_HOSTED_ROOT`, with daily backups and a 30-day retention.
- **Invite codes** expire in 7 days, grant the member role on join, and
  are revocable.
- **The first models are service-configured.** The owner's note: the
  official API keys will be used later, and the Magpie gateway will be
  dropped at that point; until then the registry's configuration stands.
- **Deployment and branch protection both proceed.** The owner supplies
  the domain and SMTP parameters and adds the four shard legs to GitHub's
  required checks; the checklist is
  `docs/plans/hosted-deployment-checklist-2026-12-13.md`.

## What this record does not claim

- It does not implement any of the answers. Each open implementation (the
  home design, the organization-shared Skills surface, the operator-side
  consent workflow, the deployment steps) is named above as work, not done
  here.
