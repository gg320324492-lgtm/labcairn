# Phase 5 — the hosted platform, accounts, central models, and the Skills library

**Status:** draft plan, from the owner's statement of 2026-12-10. Nothing here is
implemented; the local-first records remain authoritative until the hosted work
lands.
**Owner's statement (2026-12-10, paraphrased):** the application will be served
from a domain with its own backend and a user system. External models are
configured centrally by the developer — a user only picks a model, as one picks
one in MiniMax Code or another agent — and never enters a URL or an API key. A
**Skills library** sits on the left of the main interface: the revision styles
learned from marked-up papers, so that when a paper is uploaded and a model is
chosen, the user can pick a Skill (whose style it is) and the agent consults it
while revising.

## 1. What changes from the local-first design

| today (local-first) | hosted |
|---|---|
| one operator per machine | accounts, sign-in, sessions |
| the local store at `%APPDATA%\@labcairn` | a hosted store per account/workspace |
| the service at `127.0.0.1:<port>` | the domain, TLS and origin checks (see `docs/design/networking-configuration-2026-12-10.md`) |
| `providers.json` per workspace | a developer-managed model registry |
| guidance rules distilled in the pilot | the Skills library, selectable per round |

The standing rules do not change: no material in the repository, no key or
credential in the tree or a record, claims are measured, pilot records carry no
Han characters.

## 2. Workstreams, one card at a time

### 5.1 Accounts and authentication (organization-based, owner's answers 2026-12-10)

**The model: organizations, not a pre-created user list.** No account exists
before the product runs; **the first user is any user** — they create an account
in the frontend and choose (or create) their organization in the same flow.
The organization's people then join by **invite code or another explicit
channel**. For now **one account belongs to exactly one organization**; the
model should allow multiple organizations per account later without a rewrite.
Registration and recovery use **email, phone, or another common method with a
verification code**, so the service needs an **email and/or SMS delivery
channel** (the provider choice is open; see section 4).

**Sessions.** Idle timeout **2 hours**, absolute lifetime **30 days**, and an
opt-in "stay signed in on this device" control (owner's answer 2026-12-10).

**Backend.** Organizations (id, display name, created at), accounts (id, display
name, avatar, credentials, organization membership), invitations (code, expiry,
role), verification codes and their delivery channel, sessions (sign-in,
sign-out, expiry), and the session boundary extended from the service token to
the user session. Every mutating route authenticates; reads are scoped to the
account's organization. Password handling uses a standard slow hash; no
plaintext, no credential in logs.

**Frontend.** Sign-in and sign-up (first user: account + organization), the
invite-join flow, and the account screen — avatar, display name, password
change, sign-out — plus the signed-in state in the top bar. The owner's word:
design the avatar, the name, and the account/password screens.

**Acceptance.** The first user can create an account and an organization; a
second person joins that organization by invite code; an account in two
organizations is refused while the one-organization rule holds; verification
codes are delivered and consumed; the session values above hold; an
unauthenticated mutating request is refused with a witness; the screens exist in
the light and dark themes.

### 5.2 Hosted backend alignment

**Backend.** Multi-account workspaces with tenant isolation; the store per
tenant; the single-task binding revisited for a multi-project home; the
networking configuration applied (domain, TLS, allowed origins); a migration
path from a local workspace.

**Acceptance.** Two accounts cannot read each other's projects or conversations,
with witnesses; the service runs behind the configured domain; every read and
write is tenant-scoped.

**The multi-project design (2026-12-14).** *"The single-task binding revisited
for a multi-project home"* now has its own design:
`docs/design/multi-project-home-and-workspace-binding-2026-12-14.md`. It makes
the organization the tenancy key and the **workspace** a boundary inside it — a
row in the organization's store plus a directory — with a project's
`workspace_id` becoming a foreign key to that row. It proposes the API
(workspace-scoped reads, the workspace id resolved from the store rather than
treated as a path), the home's workspace group, an additive and reversible
migration in which every current deployment is the one-workspace case, and the
six owner decisions (workspace visibility, creation entry, transfer, project
moves, residency, the filter's shape) the implementation waits on. Nothing in
it is implemented; the design is a card of its own, and the acceptance above is
unchanged by it.

### 5.3 Central model configuration

**Backend.** A registry the developer maintains: per model a display name,
protocol (`anthropic` / `openai` / `openai_compatible`), base_url, model id,
timeout, output ceiling, availability; the key stays in a service-side
credential file. The registry decides what the UI offers; a user cannot add or
edit an endpoint.

**Frontend.** A model picker in the home workbench's conversation surface and in
the suggestion settings, showing the registry's models by display name — the
"pick a model like any agent" experience — with availability states. No URL or
API-key fields for users.

**Acceptance.** The UI lists exactly the registry's available models; selecting
one drives the conversation; no user-facing route accepts a URL or a key; the
registry's keys never leave the service.

### 5.4 The Skills library

**Concept.** A Skill is a revision *style* distilled from papers a mentor
marked up — the kinds of edits they make, their phrasing moves, their decision
patterns — not a person's raw material. A paper uploaded later can select a
Skill, and the agent's suggestions consult it.

**Backend.** A skill record (id, owner, display name, source provenance ids,
style summary, version), a distillation pipeline from feedback chains and
revisions, consent and provenance rules, and selection per round. The selected
skill is part of the prompt and is named in the round's record.

**Frontend.** The Skills list on the left of the home workbench, beside the
projects, showing whose styles exist and their counts; at upload/model-selection
time a Skill is chosen; the round's review desk shows the selected Skill.

**Acceptance.** A Skill distilled from the pilot's marked-up papers exists with
provenance; a round selects it; the agent's suggestion names it; the UI lists
the Skills and shows the selection; the material rules hold throughout.

## 3. Dependencies and sequencing

`5.1` first (accounts are the tenant key), then `5.2` (hosting), then `5.3`
(registry), then `5.4` (Skills). Skills' backend can start once 5.1's account
model is agreed; its UI waits for 5.1 and the home design. The owner decides the
order; each workstream is one card.

## 4. Open questions for the owner

1. ~~Account creation~~ **Answered 2026-12-10:** self-serve; the first user
   creates an account and their organization; others join by invite code;
   one organization per account for now, multiple later; email/phone/other
   with verification codes.
2. ~~Account name and recovery~~ **Answered 2026-12-10:** an email address,
   a phone number, or another common method, with verification codes; the
   service needs a delivery channel.
3. ~~Session lifetime~~ **Answered 2026-12-10:** idle 2 hours, absolute 30
   days, opt-in "stay signed in on this device".
4. ~~Which channel first~~ **Answered 2026-12-10:** email over SMTP first;
   SMS is added later. The SMTP credentials live service-side, outside the
   repository, like every other key. **The real SMTP wiring waits for the
   hosted deployment** (owner's answer, 2026-12-10): until the provider,
   From address and TLS mode are given, the service runs on its capturing
   mailer and no mail leaves the machine.
5. ~~Where the hosted store lives; data residency; backup and retention.~~
   **Answered 2026-12-13:** the per-organization SQLite store under
   `LABCAIRN_HOSTED_ROOT` stands; daily backups; 30-day retention.
6. ~~Invite-code semantics: expiry, role granted on join, revocation.~~
   **Answered 2026-12-13:** codes expire in 7 days, grant the member role on
   join, and are revocable.
7. ~~Whether a Skill is private to its owner, shared with the organization,
   or public in the library; who may select whose style.~~ **Answered
   2026-12-13:** shared within the organization; members may select each
   other's styles; the public library is not chosen.
8. ~~Consent for distilling a mentor's style from their marked-up papers~~
   **Answered 2026-12-13:** the mentor's consent is required and recorded
   before the style is distilled; the material and consent rules apply.
9. ~~Which models the registry exposes first, and their quotas/pricing.~~
   **Answered 2026-12-13:** the service-side registry configuration stands;
   production will use the official API keys and drop the Magpie gateway
   then.

The answers above are recorded with the owner's other decisions of the day
in `docs/acceptance/owner-decisions-2026-12-13.md`. Deployment and branch
protection both proceed; the checklist is
`docs/plans/hosted-deployment-checklist-2026-12-13.md`.

## 5. What this plan does not claim

- ~~Nothing is implemented; these are workstreams and acceptance criteria.~~
  **Scope note, 2026-12-15.** That was true when the plan was written and it
  is not true today. Accounts and sessions, the hosted alignment, the
  service-side model registry, Skills (list, detail, archive, the frontend
  version history and the download route `GET /skills/{skill_id}/download`),
  the home workbench's conversation reply, workspaces and the
  workspace-scoped reads, and the curation runbook's O1–O6 have all landed
  in dated pieces. Each piece carries its own acceptance record under
  `docs/acceptance/`, and `docs/handoff/CURRENT.md` dates them. The
  measurements in this plan are unchanged; this note says only which of the
  workstreams have since been crossed.
- ~~The designs referenced (home workbench, networking) live on their own
  branches/PRs until landed.~~ **Both are on `main` as of 2026-12-15:**
  `docs/design/home-workbench-2026-12-13.md` (implemented in dated pieces,
  including #315/#319/#325 for the multi-project home) and
  `docs/design/networking-configuration-2026-12-10.md`. What is still not
  done is the owner's deployment step, which
  `docs/acceptance/hosted-alignment-2026-12-12.md` §5 keeps open.
- The local-first product continues to work while the hosted work proceeds.
