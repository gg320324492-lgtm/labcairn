# Downloading a retired Skill: the owner's decision

**Date:** 2026-12-16.
**Type:** a dated owner-decision record. It sets a policy and changes no
product code, no test and no earlier record; the records that left the
question open keep their wording and gain a dated pointer here.
**Status:** the decision is recorded. The implementation it calls for is a
separate card and has not been opened by this record.

## 1. The question

The Skills download route `GET /skills/{skill_id}/download` landed on
2026-12-14 (PR #297 -> `b994bacb`; record
`docs/acceptance/skills-library-download-backend-2026-12-14.md`). Section 6
of that record, and the handoff entry for the same pull request, left one
product question open: whether a member should be able to download a
retired Skill.

**A retired Skill is one whose status is `archived`.** The store's status
values are `draft`, `active` and `archived` (`src/labcairn/application/skill_library.py`
names `_STATUS_DRAFT`, `_STATUS_ACTIVE`, `_STATUS_ARCHIVED`), and archiving
retires a Skill from selection and from the library list; withdrawing a
mentor consent archives every version distilled under it in the same write
(`src/labcairn/api/skill_routes.py`, the withdrawal route). The word
"retired" in the handoff and this record means that `archived` status, not
a separate fourth state.

## 2. Today's behaviour, with evidence

The two surfaces disagree today, and one witness pins the backend half:

- **The service serves an archived Skill's download.** The route's own
  docstring says so: *"Archiving does not take a skill out of the library's
  downloads: the record and its provenance stay, and the file is what a
  reader came for."* (`src/labcairn/api/skill_routes.py`, the download
  route.) `read_skill_download` reads through `read_skill`, which looks the
  row up by `skill_id` and `organization_id` only and filters on no status
  (`src/labcairn/application/skill_library.py`, `_the_skill`). A witness
  holds it: `test_a_download_of_an_archived_skill_is_still_served`
  (`tests/test_skill_library_api.py`) archives a Skill, downloads it, and
  asserts `200` with `skill.status == "archived"`.
- **The app hides the action.** The Skill sheet's rule is *"An archived
  skill has a banner, no footer actions, and no way to be selected"*
  (`web/src/skills/SkillSheet.tsx`), and the design document says the same:
  an archived Skill has neither footer action while the active footer
  carries Download (`docs/design/skills-library-2026-12-10.md`, the sheet's
  footer paragraph, amended 2026-12-13). `list_skills` lists only active
  rows, so a retired Skill is out of the library list; its detail remains
  readable by id (`read_skill`), with the archived banner and no prompt
  lines drawn.
- **The detail and the download answer the same model**, so the downloaded
  document carries the archived `status` today. The download is not a
  separate view of the Skill.

## 3. The options put to the owner

The owner was asked on 2026-12-16, through a decision dialog, to choose
between three policies:

1. **Active-only download.** Members download only active Skills; the
   download route refuses an archived or draft Skill with a named refusal.
   This matches the app (which already draws no Download on an archived
   Skill), the design document, and the initial-trial scope in which the
   agent consults only active Skills.
2. **Retired download with a visible marker.** Keep the route serving
   archived Skills and extend the sheet so an archived Skill can be
   downloaded under its archived banner, with a visible retired marker.
   Keeps the record reachable, but adds a footer action the design document
   currently rules out.
3. **Operator-only retired access.** Members are refused; only accounts in
   `LABCAIRN_SKILL_OPERATORS` may download an archived version.

**The recommendation was option 1**, on the ground that the initial trial
is deliberately narrow — the owner closed user-facing distillation on
2026-12-13 and a member's part is to pick and download the Skills the
service provides (`docs/acceptance/skills-library-download-2026-12-13.md`,
section 1) — and that an archived Skill is one the agent no longer
consults. Restricting the route to active Skills closes the gap between
the app and the service without adding any surface.

## 4. The owner's decision

**The owner chose option 1: active-only download** (2026-12-16).

Under this policy:

- **Only a Skill whose status is `active` is downloadable.** A download of
  an archived Skill is refused, and so is a download of a draft; refusal
  uses the API's `{reason, detail}` shape and names the status refusal
  rather than answering `skill_not_found` for a Skill the organization
  holds.
- **The archived record stays readable.** `GET /skills/{skill_id}` keeps
  answering an archived Skill with its archived banner, as it does today;
  only the file download is closed. Nothing already downloaded is
  affected — a file a member saved before a Skill was archived is theirs.
- **The app needs no change for the member path.** An archived Skill's
  sheet already draws no Download action; the change is on the service so
  the route and the sheet agree.
- **The operator has no separate retired-download path under this
  decision.** Option 3 was not chosen; if the operator later needs a
  retired version for curation, that is a new decision.

## 5. What this record does not do

- **No product code, test or design document is changed here.** The
  witness `test_a_download_of_an_archived_skill_is_still_served` pins the
  old behaviour and will be replaced when the implementation card lands;
  the route docstring, the design document's download amendment and the
  API contract (`web/src/api/generated.ts`, if a refusal or route note is
  surfaced) follow that card.
- **No implementation card is opened by this record.** The work it calls
  for is small (a status check in the download read, a named refusal and
  its witnesses) and belongs in its own card, separate from this policy
  record.
- **No measurement is claimed.** This is a policy record; no suite, route
  or browser was run for it beyond the documentation checks named in the
  pull request.

## 6. Pointers added

- `docs/handoff/CURRENT.md`: the 2026-12-14 entry's open question gains a
  dated pointer here, and a dated entry for 2026-12-16 records the
  decision.
- `docs/acceptance/skills-library-download-backend-2026-12-14.md` §6:
  the archived-download bullet gains a dated pointer here; its wording is
  unchanged.
