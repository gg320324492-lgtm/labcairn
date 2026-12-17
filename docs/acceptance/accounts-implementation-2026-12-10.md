# Accounts implemented: the tables, the routes, the sessions and the witnesses

**Written:** 2026-12-10.
**Branch:** `claude/competent-hertz-7ef9c7` (worktree
`competent-hertz-7ef9c7`), from the local `main` head of its day, a commit on
that branch.
**Status:** implementation and local measurement. Not pushed, no pull request,
no merge. The whole suite was not run; the files this work touches were.
**Design it implements:** `docs/design/accounts-ui-2026-12-10.md` and
`docs/acceptance/accounts-ui-design-2026-12-10.md`, both in this tree. They
were carried on branch `claude/youthful-visvesvaraya-71666e` when this record
was written and were archived into `main` on 2026-12-18, before that branch
was deleted.

## 1. What landed

### 1.1 Tables (migration `0040`, down revision `0039`)

| table | what it holds |
|---|---|
| `organizations` | `organization_id`, display name, creation time |
| `accounts` | `account_id`, normalized destination, display name, encoded scrypt hash, password-change time, creation time |
| `organization_members` | organization, account, role (`owner` or `member`), join time; unique per pair |
| `invite_codes` | code, organization, role granted, creator, creation time, expiry, revocation time |
| `invite_redemptions` | which account redeemed which code, and when; unique per pair |
| `verification_codes` | challenge id, destination, purpose (`signup` or `recovery`), per-challenge salt, code hash, creation and expiry, last-sent time, attempt count, resend count, consumption time |
| `account_sessions` | session id, account, token hash, creation and last-seen times, absolute expiry, the stay-signed-in flag, revocation time |

No existing table grew a column. A task keeps its own owner string; folding
accounts into task ownership is a later decision and was not taken here.

### 1.2 Modules

- `src/labcairn/accounts/models.py` -- the seven tables.
- `src/labcairn/accounts/passwords.py` -- scrypt, the encoded form, the
  12-to-128 code-point policy.
- `src/labcairn/accounts/mail.py` -- the `Mailer` protocol, `CapturingMailer`,
  `SmtpMailer`, and the settings reader.
- `src/labcairn/accounts/service.py` -- every rule, over one SQLAlchemy
  session.
- `src/labcairn/api/accounts_routes.py` -- the routes, thin and typed.
- `migrations/versions/0040_accounts.py` -- the schema.

### 1.3 Routes

Public in the account sense (a signed-out reader reaches them; all of them
are POSTs and therefore behind the service token the guard already requires
of every mutation):

| route | answer |
|---|---|
| `GET /accounts/policy` | the numbers the interface reads |
| `POST /accounts/verifications` | a challenge id, masked destination, lifetime and cooldown |
| `POST /accounts/verifications/{challenge_id}/resend` | a fresh code, or `resend_too_soon` |
| `POST /accounts/signup` | a session; creates the account and the organization, or joins the invited one |
| `POST /accounts/signin` | a session, or one `credentials_invalid` for both halves |
| `POST /accounts/recover` | resets the password, no session |
| `GET /accounts/invites/{code}` | the organization and role a join link shows |

Authenticated (the person's session, and every write is organization-scoped
through the caller's membership):

| route | answer |
|---|---|
| `GET /accounts/me` | the account, its organization, its role, the session's two deadlines |
| `PATCH /accounts/me` | the display name, saved explicitly |
| `POST /accounts/me/password` | changes the password and revokes every other session |
| `POST /accounts/me/session/extend` | moves the idle window; answers with the new deadline |
| `POST /accounts/me/join` | redeems an invite as a signed-in account; refused today by the one-organization rule |
| `POST /accounts/signout` | revokes this session and clears the cookie |
| `GET /organizations/invites` | the organization's invites, owner only |
| `POST /organizations/invites` | mints an invite, owner only |
| `DELETE /organizations/invites/{code}` | revokes one, owner only |

### 1.4 Two credentials, two headers

The local service's start-up token stays in `Authorization`, and the guard
still requires it on every mutating request. The person's session is a
different secret with a different lifetime and travels in
`X-Labcairn-Session` for a non-browser client, or in the
`labcairn_session` cookie for a browser. A browser request (one that carries
`Origin`) is answered with the cookie and **no token in the body**; a
non-browser request is answered with the token in the body. That split is
what lets the tests drive the routes without the page ever holding a
readable credential.

## 2. The session values, as implemented

| value | implemented |
|---|---|
| idle timeout | 120 minutes, measured from the last authenticated request; each authenticated request moves it |
| absolute lifetime | 30 days from session creation; no request moves it |
| stay signed in | opt-in; it widens the idle window to the absolute lifetime. It does not extend the absolute lifetime |
| cookie | `HttpOnly`, `SameSite=Strict`, `Path=/`, `Secure` off only because the service is loopback; a persistent `Max-Age` of 30 days when stay-signed-in was ticked, a session cookie otherwise |
| token at rest | SHA-256 only, in `account_sessions.token_hash`; the plaintext is returned once |
| password change | revokes every other session of the account |
| sign-out | revokes exactly this session |

The interface reads `idle_expires_at` and `absolute_expires_at` from
`GET /accounts/me` and warns five minutes before the earlier one. It does
not keep a clock of its own: the warning is recomputed from the service's
deadline, and again when the tab becomes visible.

## 3. Verification codes and mail

- Six digits, ten minutes, single use, five wrong attempts per challenge,
  and a 60-second resend cooldown enforced by `last_sent_at`.
- Stored as SHA-256 over a per-challenge salt and the digits; the plaintext
  exists only in the mail body of the request that minted it. The first
  draft hashed one code and mailed another; the witness that reads the mail
  body caught it, and the mutation check in section 7 holds it.
- The response to `POST /accounts/verifications` is the same whether or not
  an account exists. What differs is what is mailed: a code, or an
  out-of-band notice that the account already exists / does not exist. A
  sign-up for a registered destination mails the notice and no code; a
  recovery for an unknown destination mails nothing.
- `Mailer` is the boundary. `SmtpMailer` sends over SMTP; `CapturingMailer`
  keeps messages in memory and sends nothing. `mailer_from_environment()`
  reads the settings path from `LABCAIRN_SMTP_CONFIG` and defaults to
  `E:/labcairn-local/secrets/smtp.json` (outside the repository; it is
  **not on disk** in this checkout, a deployment file). The file's
  fields are `host`, `port`, `from_address`, `username`, `password` and
  `use_tls`. **Without a readable file the service gets a capturing mailer**,
  so a run with no secrets cannot send mail by accident. No field is logged,
  printed or put into an error message.
- Tests use `CapturingMailer` only. No test sends an email.

## 4. Organizations and invitations

- Sign-up creates the account and the organization in one transaction; the
  first user is any user and is the organization's `owner`.
- An invite names one organization and the role granted on join, expires
  between 1 hour and 7 days, can be revoked, and can be redeemed by more
  than one person until it expires. Each redemption is recorded in
  `invite_redemptions`.
- **One organization per account today.** The check is in
  `AccountsService.join_organization` and in the sign-up path, not in a
  unique index. The membership table already allows several rows per
  account, so a later release removes the check without a migration.

## 5. Passwords

- scrypt with n=16384, r=8, p=1, a 16-byte salt and a 32-byte digest,
  encoded as `scrypt$n$r$p$salt$digest`. The encoding is self-describing, so
  the cost can be raised without a migration.
- The policy is 12 to 128 code points; no composition rule; spaces allowed;
  length counted in code points so one Han character is one character.
- The current password is required to change the password, and the new
  password must differ from it. No plaintext and no reversible form is
  stored anywhere.

## 6. The interface

**Superseded on this branch, 2026-12-10.** The interface this section
describes is the first pass. Branch `claude/elated-galileo-789544` replaces
it with the redo recorded in
`docs/acceptance/accounts-ui-redo-2026-12-10.md`; the table below is what
the first pass shipped, and `strings.ts` is the one file of it the redo
removed.

Implemented under `web/src/accounts/`:

| file | surface |
|---|---|
| `AccountsRoot.tsx` | the gate, the boot read, the expiry listener and warning, the account route |
| `AuthSheets.tsx` | sign-in, sign-up (account, code, organization), recovery, invite join |
| `AccountScreen.tsx` | identity, organization, password and session tabs |
| `Chip.tsx` | the account chip and its two-item menu in the top bar |
| `Avatar.tsx` | the monogram rule |
| `client.ts` | the account routes; the person's session is a cookie, never a readable store |
| `strings.ts` | the Chinese copy, refusal sentences keyed by reason code |
| `styles/views/accounts.css` | the surfaces, in the workbench's tokens |

Properties held in the markup and stylesheet:

- Chinese-primary copy; a refusal draws the interface's sentence and the
  service's reason code beneath it in the mono face.
- Both themes, because every colour is a token and the stylesheet adds no
  literal.
- Keyboard focus: native controls, the focus-ring token on the new custom
  controls, Escape closes the chip menu.
- Reduced motion: the only transition-bearing rules are disabled under
  `prefers-reduced-motion`.
- No inline style, no class without a rule, no rule without a class: the
  design system's scanner passes.

The workbench now mounts behind the gate. `App` renders `AccountsRoot`, and
the top bar carries the chip. Existing web tests that render `App` were
changed to wait for the gate's first read; no behaviour of theirs changed.

Screenshots, both themes, ten PNGs:
`E:/labcairn-local/design-review-20261209/accounts-impl/shots/` --
`signed-out-{light,dark}`, `sign-up-{light,dark}`, `invite-join-{light,dark}`,
`account-{light,dark}`, `expired-{light,dark}`. They are rendered from the
built `web/dist` against a fixture account API (a screenshot harness outside
the repository, `accounts-impl/serve.py` and `accounts-impl/shots.py`), at
1191 x 742 CSS px and 2x device pixels.

## 7. The witnesses, and their mutation checks

`tests/test_accounts_api.py` holds twenty witnesses. The rules the brief
named, each with the test that fails when it is broken:

| rule | witness |
|---|---|
| sign-up creates an account and an organization | `test_the_first_user_creates_an_account_and_an_organization` |
| a second account joins by invite | `test_a_second_account_joins_by_invite_and_a_second_organization_is_refused` |
| a second organization is refused today | same test, `already_member` |
| an invite is previewed before typing | `test_an_invite_is_previewed_before_typing_anything` |
| an expired invite is refused | `test_an_expired_invite_is_refused` |
| a code is delivered through the capturing mailer | `test_a_code_is_delivered_through_the_capturing_mailer` |
| a code expires | `test_an_expired_code_is_refused` |
| a code cannot be reused | `test_a_code_cannot_be_reused` |
| five wrong attempts void the code | `test_a_code_stops_after_five_wrong_attempts` |
| resend is rate-limited | `test_resend_is_rate_limited` |
| sign-up does not confirm an existing account | `test_sign_up_does_not_confirm_an_existing_account` |
| recovery resets the password | `test_recovery_resets_the_password` |
| an unauthenticated mutating request is refused | `test_an_unauthenticated_mutating_request_is_refused` |
| an idle session is refused | `test_an_idle_session_is_refused_after_two_hours` |
| stay-signed-in widens only the idle window | `test_stay_signed_in_widens_the_idle_window_but_not_the_absolute_one` |
| sign-out revokes the session | `test_signing_out_revokes_the_session` |
| a password change requires the current password | `test_a_password_change_requires_the_current_password` |
| the two halves of a credential get one refusal | `test_sign_in_does_not_say_which_half_was_wrong` |
| a browser gets an HttpOnly cookie and no body token | `test_a_browser_gets_the_session_in_an_http_only_cookie` |
| reads are scoped to the caller's organization | `test_every_read_is_scoped_to_the_callers_organization` |
| no plaintext credential is stored | `test_no_plaintext_credential_is_stored` |

The table names the rules. The join and the second-organization refusal
share one test, so twenty tests hold the rules above; the plaintext witness
was added after the mutation pass and has no mutation of its own.

Mutation checks, each run by editing one rule and running its witness; every
one of them went red, and the file was restored before the next:

| mutation | witness | result |
|---|---|---|
| the one-organization check becomes `if False` | second-organization witness | caught |
| the consumed-code check becomes `if False` | reuse witness | caught |
| the idle expiry returns the absolute deadline | idle witness | caught |
| the current-password check becomes `if False` | password-change witness | caught |
| the mailed code hashes a different value | first-user witness | caught |
| the authenticated dependency returns nobody | unauthenticated witness | caught |

The web side has `Avatar.test.ts` (the monogram rule), `strings.test.ts`
(every string Chinese, every service reason has a sentence) and
`AccountsRoot.test.tsx` (the signed-out gate, one refusal for both halves,
and the page mounting after a sign-in). The design system's scanner and the
two Chinese-accounting pins were re-measured and updated for the new files.

## 8. Measured

- `uv run pytest tests/test_accounts_api.py` -- 20 passed.
- `uv run pytest tests/test_api.py tests/test_no_reference_leakage.py
  tests/test_chinese_totals_pin.py tests/test_chinese_run_classes.py
  tests/test_store_migrations.py tests/test_ci_shard_coverage.py` -- green
  after the mutating-surface list, the expected-table set, the Chinese
  ceilings, the generated contract and the shard partition were updated.
- `uv run ruff check` and `uv run ruff format --check` on every touched Python
  file; `uv run mypy --strict` on the two new API-side modules -- clean.
- `pnpm --dir web exec vitest run` -- the whole web suite, green.
- `pnpm --dir web exec tsc -b --force` -- clean.
- `pnpm --dir web run build` -- the production build and the third-party
  notice check, green.

**Not run:** the whole Python suite (the brief says not to), and no CI run.
The shard table has the new test file registered with a **local** cost of
6.0 seconds, the partition was regenerated from the table with
`.github/make_ci_shards.py`, and the workflow's narration now prints the
partition's own Windows figure (297.1 s). That figure is the table's, not a
runner's: the cost must be re-measured with
`.github/remeasure_shards.py <run-id>` on the next run, exactly as the
project's rule requires. Until then the shard costs' measured-at witness
will say the tree changed since they were measured.

## 9. Deliberately deferred

- **SMS.** The owner's answer allows it later; this release is email only,
  and the mail boundary is the seam a second channel slots behind.
- **Several organizations per account.** The tables allow it; the service
  check is the only thing that refuses it.
- **Avatar upload.** The design chose a generated monogram and no image of
  any kind, and that is what is built; there is no upload route.
- **Per-address send throttling beyond the challenge's own cooldown.** The
  cooldown is per destination and purpose today; a hostile caller rotating
  destinations is not rate-limited at the service level, which belongs to
  the hosted deployment's edge.
- **A breached-password list.** Section 12 of the design leaves it to the
  service; no list is consulted here.
- **Terms and privacy wording.** The sign-in footer states the organization's
  terms in one sentence; the real text is the owner's.
- **The account screen's "change account" prefill.** The service answers
  with a masked destination, so the gate cannot prefill the full address.
- **A release build of the account screens' screenshots against the real
  service.** The screenshots came from the built page against a fixture API;
  the fixture mirrors the response models, not the store.

## 10. For the owner to judge

- **The SMTP provider and its settings.** The code reads
  `E:/labcairn-local/secrets/smtp.json` (not on disk in this checkout; or the
  path in `LABCAIRN_SMTP_CONFIG`); the fields are listed in section 3. Which provider,
  which From address and whether TLS is implicit (`SMTP_SSL`, the current
  branch) or starttls (`use_tls` false) are decisions this session did not
  make.
- **The cookie's `Secure` flag.** It is off because the service is loopback
  and speaks plain HTTP. A hosted deployment must turn it on.
- **Whether a signed-in account should be able to redeem a second invite**
  by being moved to another organization, or only refused as it is today.