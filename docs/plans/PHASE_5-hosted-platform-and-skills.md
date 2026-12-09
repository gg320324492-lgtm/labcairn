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

### 5.1 Accounts and authentication

**Backend.** A user record (id, display name, avatar, credentials, created at),
sessions (sign-in, sign-out, expiry), and the session boundary extended from the
service token to the user session. Every mutating route authenticates; reads
are scoped to the account's workspaces. Password handling should use a standard
slow hash; no plaintext, no credential in logs.

**Frontend.** The sign-in screen and the account screen — avatar, display name,
password change, sign-out — plus the signed-in state in the top bar. The
owner's word: design the avatar, the name, and the account/password screens.

**Acceptance.** An account can be created, signed in, signed out; a password can
be changed; an unauthenticated mutating request is refused with a witness; the
screens exist in the light and dark themes.

### 5.2 Hosted backend alignment

**Backend.** Multi-account workspaces with tenant isolation; the store per
tenant; the single-task binding revisited for a multi-project home; the
networking configuration applied (domain, TLS, allowed origins); a migration
path from a local workspace.

**Acceptance.** Two accounts cannot read each other's projects or conversations,
with witnesses; the service runs behind the configured domain; every read and
write is tenant-scoped.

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

1. Account creation: open sign-up, invite-only, or administrator-created?
2. Tenancy: one workspace per account, or shared team workspaces?
3. Where the hosted store lives; data residency; backup and retention.
4. Whether a Skill is private to its owner, shared with the account, or public
   in the library; who may select whose style.
5. Consent for distilling a mentor's style from their marked-up papers — the
   material and consent rules still apply to the hosted product.
6. Which models the registry exposes first, and their quotas/pricing.

## 5. What this plan does not claim

- Nothing is implemented; these are workstreams and acceptance criteria.
- The designs referenced (home workbench, networking) live on their own
  branches/PRs until landed.
- The local-first product continues to work while the hosted work proceeds.
