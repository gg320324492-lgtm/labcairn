# Local-mode organization sharing: the decision H-06 asked for

**Written:** 2027-01-01.
**Card:** Card AH (LABC-7), finding H-06 of the 2026-12-31 use-check report.
**Status:** decision recorded; no data-model change. The interface now states the
sharing semantics on the surfaces where an organization is created or inspected.

## 1. The finding

The 2026-12-31 use-check report registered a second organization in local-first
mode. The new account's organization appeared on the account screen, while
`GET /workspaces` still returned the same local workspaces and projects the
first organization saw. The report asked the product to settle whether local
mode is a single-machine, single-user, single-store deployment or whether every
organization should be isolated.

## 2. What the tree already says

The local-first design is one machine, one user, one store, and the
organization row is an account-layer identity rather than a second store.

- `docs/adr/ADR-0003-event-and-permission-model.md` states that Phase 1 is a
  local single-user application and explicitly does not claim multi-writer or
  multi-user support.
- `docs/adr/ADR-0015-dataset-consent-and-access.md` states that Phase 1 is a
  local, single-user application.
- `docs/design/networking-configuration-2026-12-10.md` says that with none of
  the hosted variables set, local-first mode is selected and unchanged.
- `docs/design/multi-project-home-and-workspace-binding-2026-12-14.md` makes
  the organization the tenancy key and the workspace a boundary inside it. It
  records that a local-first workspace has no account and that the current
  single-workspace deployment is the one-workspace case of the model.
- `docs/plans/PHASE_5-hosted-platform-and-skills.md` defines tenant isolation
  as hosted backend alignment: one physical store per organization, with two
  accounts unable to read each other's projects or conversations.
- `src/labcairn/api/request_context.py` says local-first mode keeps the startup
  workspace and forks only the SQL session, while hosted mode authenticates the
  account and opens that organization's physical store.
- `src/labcairn/hosted/stores.py` says the local-first path never constructs
  the hosted per-organization resolver.
- `src/labcairn/application/workspaces.py` writes a local-first workspace row
  with `organization_id = "local"` and reads every row from the context's
  store; organization scoping is by the store file the context holds.
- `docs/acceptance/multi-project-home-workspace-backend-2026-12-15.md` records
  that the store file is the organization boundary and that two organizations
  are two store files.

## 3. Decision

**Local-first mode keeps one shared local workspace store.** Accounts created on
the same local service are identities inside that single store; the
organization name is an account-layer grouping, not a local data partition. The
service does not fork local workspace data by organization and the data model
is not silently changed.

**Hosted mode keeps per-organization isolation.** A hosted deployment opens the
authenticated account's organization store, and the existing hosted isolation
witnesses continue to hold. Local mode is not a promise of cross-organization
privacy on one machine.

**The interface states the semantics.** The organization tab of the account
screen and the organization step of sign-up both carry the same sentence:
members of one organization share that organization's workspaces and projects;
hosted deployments isolate data per organization; local mode has one local
workspace shared by the accounts on this machine. The sentence lives in
`web/src/app/strings.ts` under `accountMore.sharing`.

## 4. What changed and what did not

Changed:

- the organization tab and sign-up organization step render the sharing note;
- a backend witness in `tests/test_accounts_api.py` pins that two local-mode
  accounts in different organizations read the same local workspaces;
- the account screen's organization tab now manages invites through the
  existing organization invite routes, and the session tab shows expiry and
  extends the session through the existing route.

Not changed:

- no migration, no new organization filter on local workspace reads, and no
  second local store;
- hosted store resolution and isolation tests remain as they are;
- the one-organization-per-account rule remains in force.

## 5. Follow-up if the product ever wants local multi-tenant isolation

That is a separate product decision and data-model card: it would require
per-organization stores or organization-scoped rows in local mode, a migration
for existing local workspaces, and a local-mode isolation witness matching the
hosted one. Until then, the interface says what local mode is.
