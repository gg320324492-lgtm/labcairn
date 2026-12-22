# Hosted workbench reads carry the same-origin session cookie — acceptance record, 2026-12-22

**Tree:** `main` at `70d1a47a`; branch `claude/xenodochial-banach-b6c042`.
Local evidence only; no CI run and no pull request.

This closes defect **D1** of
[`ui-authenticated-walk-2026-12-22.md`](ui-authenticated-walk-2026-12-22.md)
(carried on `batch-2026-12-22`). The walk found that, signed in as an
organization's owner on the hosted origin, the home workbench and account
surfaces rendered, but every revision-frame read (`/tasks`, `/task`, `/plan`,
`/steps`, `/sources`, `/artifacts`, `/review/*`, `/records`,
`/events/stream`) returned `401 session_missing` and the page fell back to
the sample round. The same routes answered `200` when requested directly
with the account cookie, so the service was sound and the page was not
sending the credential the hosted service requires.

## Root cause

The hosted service resolves the account session for every route through
`src/labcairn/api/request_context.py`: in hosted mode `context()` calls
`authenticate()` with the token from the `X-Labcairn-Session` header or the
`labcairn_session` cookie, and answers `401 session_missing` when neither
arrives. The cookie is set `HttpOnly` and `SameSite=Strict`, so the page's
scripts cannot read it and a header cannot carry it; only the browser can
attach it to a same-origin request.

`web/src/api/client.ts`'s `send()` asked for `credentials: 'omit'` on every
workbench request, so the browser attached no cookie on reads, on the event
stream, or on changes. The account client and
`web/src/accounts/client.ts` already used `credentials: 'same-origin'`; the
workbench client was the one place that opted out. The `Authorization:
Bearer` header was present only on `POST`, which the hosted service does
still require beside the session, so the missing cookie was the defect for
both reads and changes.

## What changed

- `web/src/api/client.ts` — `send()` now uses
  `credentials: 'same-origin'`, matching the account client. The
  relative-path guard still runs before every request, so no other origin
  can receive this origin's cookie, and a local service sets no account
  cookie, so local mode sends the same thing as before. The `Authorization`
  header on `POST` and the token's header-only rule are unchanged. The
  module docstring states the two credentials and their two carriers.
- `web/src/skills/api.ts` — its docstring said the workbench client presents
  "no cookie, on purpose"; that is no longer true, so the sentence now says
  only that the Skills routes act for a signed-in person and use the account
  client's two credentials.
- `web/src/api/client.test.ts` — the old test that asserted `'omit'` now
  asserts `'same-origin'`; a new `hosted authentication` block is the
  witness.

## Witness and mutation check

The stub in `hostedFetch` models the one part of the hosted service a
stubbed `fetch` can observe: a request that did not ask for same-origin
credentials arrives without the `HttpOnly` cookie and is answered `401`
with `{reason: 'session_missing', detail: ...}`, while `/session` stays
open. The two tests assert that `GET /tasks` resolves with the fake's data
and that the event stream and a `POST` carry `same-origin` (the `POST` with
its bearer token as well).

Measured on 2026-12-22 with `pnpm exec vitest run src/api/client.test.ts`:

- With the fix: **16 passed** (the file's original 14 plus the 2 hosted
  tests; the reworded `'omit'` test replaces one of the 14).
- With the mutation that sets `client.ts`'s `credentials` back to `'omit'`,
  filtered with `-t "hosted authentication"`: **2 failed, 14 skipped** —
  `GET /tasks` failed on the 401 answer and the stream assertion read `401`
  where it expected `200`. Restoring `'same-origin'` returned the suite to
  green.

## Other checks run locally

- `pnpm test` in `web/`: **68 files, 744 tests passed**.
- `pnpm typecheck`, `eslint` and `prettier --check` on the three changed
  web files: passed.
- `pytest tests/test_chinese_totals_pin.py tests/test_chinese_run_classes.py
  tests/test_status_consistency.py`: **1021 passed**. No Chinese UI string
  was added or changed, so no Han registry was re-pinned.
- `web/src/api/generated.ts` and the OpenAPI document were not touched, so
  no regeneration or ui-spec line anchor change was needed.

## What was not verified

- **No live browser walk against the hosted origin.** The defect was
  diagnosed from the walk record and the code; this session did not access
  `https://labcairn.mnb-lab.cn` or change any data there. The real
  `HttpOnly` cookie round trip in a browser is the remaining check and
  belongs to the authenticated walk that closes D1.
- **No real hosted-service integration test was added.** A stubbed `fetch`
  cannot see an actual cookie; it sees the `credentials` setting the
  browser acts on, which is why the witness asserts that setting and the
  resulting refusal under the mutation.
- No CI run was started and no pull request was opened; the local numbers
  above are the evidence.
