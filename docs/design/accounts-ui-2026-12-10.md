# Accounts, sign-up and sign-in: the surfaces, their states, and what they must never show

**Written:** 2026-12-10.
**Revised:** 2026-12-10, after the owner's answers on accounts. The answers
are recorded in
[`docs/plans/PHASE_5-hosted-platform-and-skills.md`](../plans/PHASE_5-hosted-platform-and-skills.md)
as it stood on 2026-12-10; the plan has been revised since, so this document
cites the section rather than a revision of it.
**For:** the owner, and the window that reviews the work.
**Scope:** the design of the sign-in screen, sign-up, the invite-join flow,
password recovery, the account screen, the signed-in state in the top bar
and the session-expiry warning, for the hosted LabCairn. This document
changes no code and names no file under `web/` or `src/`. It says what the
surfaces are, what they are made of, what each state says, what they need
from the service, and what they must never show.
**Branch:** carried on `claude/youthful-visvesvaraya-71666e` (worktree
`youthful-visvesvaraya-71666e`) until 2026-12-18, when it was archived into
`main` and that branch was deleted. The branch was cut from a local `main`
that the rewrite has since replaced, so no revision it names is cited here.
**Status:** design only. No `web/src`, no service code, no push, no pull
request, no merge.
**Measured at:** 1191 x 742 CSS px, 2x device pixels, the window size the
design review's screenshots were taken at.

**Inputs, all read:**

- The Phase 5 plan, workstream 5.1, as it stood on 2026-12-10: the owner's answers.
- `E:/labcairn-local/design-review-20261209/design-brief.md` and its 23
  screenshots: the current interface.
- `docs/design/ui-redesign-2026-12-09.md` and
  `docs/design/home-workbench-2026-12-10.md`, both on branch
  `claude/quirky-shtern-79e125`: the visual language this design is drawn in,
  and the frame the account screen lives in. Neither has landed on `main`, so
  neither is a link here -- a link to a file this tree does not hold is a dead
  link, and this document was archived into `main` on 2026-12-18.
- The tree: `web/src/api/session.ts`, `web/src/api/client.ts`,
  `web/src/app/TopBar.tsx`, `web/src/app/RecordSheet.tsx`,
  `web/src/app/strings.ts`, `web/src/styles/tokens.css`,
  `web/src/styles/components.css` and `web/src/styles/views/frame.css`.

**Prototype:**
`E:/labcairn-local/design-review-20261209/accounts/index.html` (Chinese,
64 frames, light and dark), with 130 screenshots in
`.../accounts/shots/`.
**Record:**
[`docs/acceptance/accounts-ui-design-2026-12-10.md`](../acceptance/accounts-ui-design-2026-12-10.md).

**Where the reader's words live.** This document is English and carries no
Han character, so the interface's sentences are not in it. Every sentence
the interface says is in the prototype's `COPY` table, under the keys listed
in section 13.2. The two key sets are compared by a script, and the result
is in the record.

---

## 0. What this document decides

**The owner's answers of 2026-12-10 are fixed here.** In the plan's words:

- the model is **organizations, not a pre-created user list**; no account
  exists before the product runs, and **the first user is any user**;
- a reader creates an account in the frontend and **chooses or creates an
  organization in the same flow**; the organization's people then join by
  **invite code or another explicit channel**;
- for now **one account belongs to exactly one organization**; the model
  must allow several later without a rewrite;
- registration and recovery use **email, phone or another common method with
  a verification code**, so the service needs an **email and/or SMS delivery
  channel**;
- sessions: **idle 2 hours, absolute 30 days**, and an opt-in **"stay signed
  in on this device"** control.

What this document then decides:

1. **Where each surface is drawn** (section 3).
2. **The sign-in screen**: its anatomy, its fields, its twelve states
   (section 4).
3. **Sign-up**: three steps, the organization step, the first user, and what
   happens when a signed-in account holds an invite code (section 5).
4. **The verification code**: one field, its states, resend, and the
   channel (section 6).
5. **Password recovery**: two steps (section 7).
6. **The account screen**: four tabs (section 8).
7. **The account chip and its menu**, and what happens when a session
   expires or the reader signs out (section 9).
8. **The session-expiry warning**: when it appears, what it says, and what
   happens to the screen and to unsaved work (section 10).
9. **The avatar**: a monogram derived from the display name (section 11).
10. **The password rules** the interface states and the ones it leaves to
    the service (section 12).
11. **sixty conditions** the implementation must hold, each
    phrased so that a test can fail when it is broken (section 14).
12. **What the service must answer** before any of this can be built
    (section 15).

It does not decide the delivery provider, whether a session is a cookie or a
token, who issues invite codes, or the wording of terms and privacy. Section
18 lists what is left.

---

## 1. What exists today, measured

Everything in this section was read from the tree.

- **There is no account.** No route, view or string in `web/src` or `src/`
  names a user, a sign-in, a password, an organization or a code.
- **The session is a service token, in memory and nowhere else.**
  `web/src/api/session.ts` holds it in a module variable and says why: React
  state is inspectable, and `localStorage` is readable by any script on the
  origin. The client presents it in the `Authorization` header, never in a
  cookie or a query parameter. A 401 makes the client forget the token, ask
  for a new one and retry once (`web/src/api/client.ts`). The token is minted
  per service start, so it says nothing about a person.
- **The top bar has three regions and nothing else.** Left: the mark and the
  manuscript switcher. Middle: the six-phase rail. Right: the record button
  and the settings button. The brand, the service's address and the session
  guard's verdict are the desktop shell's own strip above the bar
  (`shell/src/preload.cjs`), and the redesign leaves them there.
- **One overlay at a time.** The record sheet and the settings popover are
  mutually exclusive, and Escape closes whichever is open.
- **The interface's words live in one table.** `web/src/app/strings.ts`
  (`TEXT`), and the tree accounts for every Han character it carries
  (`scripts/cjk_ceilings.py`).
- **The kit has what these surfaces need.** `.button`, `.notice` in four
  tones, `.chip`, `.empty`, `.panel`, `.tabs`, the focus ring, the two
  schemes and their contrast targets. No new primitive is required.
- **The home frame is designed and not built.** It has a sidebar, a greeting,
  a composer and project cards; no top bar and no phase rail.

---

## 2. The direction

The redesign's four principles hold unchanged: the page leads, one pencil, a
state is a word and a shape, the machine is honest. What accounts add is
seven sentences.

1. **Identity is quiet.** The only things on screen that carry a person's
   name are the chip and the account screen, and both are drawn in neutral
   ink. The pencil blue is not used for an avatar, a chip or a signed-in
   state.
2. **A session state is a word and a shape.** Signed in: the monogram.
   Expired: a clock and the words. About to expire: a clock and the minutes.
   Signing out: the words.
3. **Nothing is drawn before the session exists.** The sign-in screen shows
   no project, no count, no avatar and no organization, because the page has
   no right to read any of them yet.
4. **A credential is never drawn, echoed or stored by the page.** That now
   includes the verification code and the invite code.
5. **The machine says why.** A refusal carries the service's own reason code
   under the sentence, as the delivery centre already does.
6. **An organization is named in two places only**: the head of the sidebar
   and the account screen's organization tab. The chip says who, not where.
7. **Joining is one flow that today can succeed once.** The interface is
   written as "add a membership", so a second organization later is new data
   and not a new screen.

---

## 3. Frames: where things are drawn

| surface | frame | why |
|---|---|---|
| sign-in, sign-up, recovery | none: they replace the application | before a session there is no account and no workspace to draw |
| account screen, `#/account` | the home frame: sidebar, no top bar | it belongs to no round, and the six-phase rail describes a round |
| account chip | both frames, one component in two sizes | the reader must be able to reach the account from wherever they are |
| the organization name | the head of the home frame's sidebar, and the account screen's organization tab | it says which organization the work is in; a revision frame is inside one project of it |
| expiry gate, join refusal | a sheet over the frame that is open | neither may cost the reader their place |
| expiry warning | each frame's banner slot: under the top bar in the revision frame, at the top of the main area in the home frame | it must not cover the work |

**The chip in the home frame** sits at the foot of the sidebar, in full
form: a 28px monogram, the display name, and the account under it. Its menu
opens upward. **The chip in the revision frame** sits in the top bar's right
region, in compact form: a 24px monogram and the display name. Its menu
opens downward.

**How the chip coexists with the top bar.** The right region becomes
`account, record, settings`. The chip is leftmost, so the two existing
buttons keep their positions. It is 34px high, like them. The mark stays at
the left; the switcher and the phase rail are untouched. In the packaged
application the shell's strip above the bar still carries the brand, the
service address and the session guard's verdict, and the chip does not
repeat any of them. In a hosted browser build there is no shell strip, so
where the brand and the connection state are drawn is a question for that
build and not for this round. What this round says is one thing: the chip
says who, never whether the service is reachable.

---

## 4. The sign-in screen

### 4.1 Anatomy

- **The desk.** The whole viewport is the canvas. Nothing else is drawn.
- **The sheet.** One sheet of paper, 400px wide, centred, with 30px 32px
  26px of padding and the large radius. It is a `form` with no `action` and
  no `method`, submitted by script.
- **The product's identity** sits at the sheet's top left, above the title:
  the pencil mark the top bar already uses, the wordmark, and a descriptor
  in the third ink.
- **The title** in the screen size, and **one lead sentence** under it.
- **A notice**, when there is one, between the lead and the fields.
- **The fields** (4.2).
- **The submit button**, primary and full width.
- **The footer line** inside the sheet (4.6).
- **The footnote** under the sheet, on the desk, in the third ink: one
  sentence the page can truthfully say about itself, that it talks only to
  its own origin and loads no third-party script or font.
- **The page title** names the screen and the product.

### 4.2 Fields

| field | element | attributes | notes |
|---|---|---|---|
| account | `input type=text` | `name=account`, `autocomplete=username`, `autocapitalize=none`, `spellcheck=false` | the label is "email or phone number"; `type=text` so that both are valid; no format check, no length cap of the page's own |
| password | `input type=password` | `name=password`, `autocomplete=current-password` | uncontrolled: the value is read from the node at submit and is not held in component state |
| reveal | `button` | `aria-pressed`, label switches between show and hide | inside the password field's right edge |
| stay signed in | `input type=checkbox` | `name=stay_signed_in` | unchecked by default; the label carries the service's number of days |
| forgot password | `a` | | at the top right of the password field, after the field in the tab order |
| change account | `a` | | at the top right of the account field, only when an account is remembered |

There is no other input, no hidden input and no placeholder text: the label
is the label. The two links sit visually in the label row and come after
their field in the tab order, so that Tab runs field, reveal, link.

**"Stay signed in" replaces "remember the account".** One control does both:
ticked, the session survives closing the browser for the service's 30 days
and the account name is remembered on this device; not ticked, nothing is
stored and the session ends when the browser closes. A second checkbox for
the name alone was designed in the first round and dropped.

### 4.3 The twelve states

| # | state | what is drawn | focus | what the reader keeps |
|---|---|---|---|---|
| 1 | first visit | both fields empty; lead "first"; the two footer links | account | nothing |
| 2 | returning | account filled from this device, stay signed in ticked, the "change account" link | password | the account |
| 3 | wrong password | refused notice, the service's reason code; password cleared and `aria-invalid`; account kept | password | the account |
| 4 | unknown account | the same DOM as 3. There is no fourth screen | password | the account |
| 5 | not filled in | a message under each empty field; nothing is sent | the first empty field | what was typed |
| 6 | submitting | button disabled and `aria-busy`, its label says what it is doing; fields `readonly`; reveal and checkbox disabled | stays on the button | everything typed |
| 7 | checking the session | the sheet shows the identity and one line, "checking", with a turning icon; no fields | nothing | nothing |
| 8 | rate limited | refused notice, the service's reason code; the button disabled and labelled with the seconds the service's `Retry-After` gives | password | the account |
| 9 | service unreachable | waiting notice; password cleared; account kept | password | the account |
| 10 | session expired, on a fresh arrival | waiting notice; both fields empty | account | nothing |
| 11 | signed out | neutral notice, one sentence; both fields empty | account | nothing |
| 12 | password reset | accepted notice, one sentence; both fields empty | account | nothing |

Rules that hold across the states:

- **A submit that was sent and failed clears the password and focuses it**
  (3, 8, 9). A submit that was not sent keeps what was typed (5).
- **A refusal by the service is the refused tone; a service that did not
  answer is the waiting tone.**
- **The wait of state 8 ends by itself.** When the service's seconds pass,
  the button is enabled again without a reload.
- **The screen names no workspace and no organization** in any state.

### 4.4 After a successful sign-in

- The reader lands on the home, or on the screen they were on when a return
  target is held in memory (9.4).
- **If the account has no organization, they land on the organization step**
  (5.4). That is the only way an account can exist without one: it is created
  before the organization is chosen.
- Focus moves to the main heading of the screen landed on.
- If "stay signed in" was ticked, the account name is written to this
  device: one key in `localStorage`, the name only. If it was not, nothing
  is written.

### 4.5 "Change account"

The link clears the account field, unticks the checkbox, removes the stored
name and puts the focus in the account field.

### 4.6 The footer line

The owner chose self-serve sign-up, so the footer has one form: a question
and the create-account link, then the link for people who hold an invite
code. The three policy variants of the first round are gone.

### 4.7 What the sign-in screen does not have

- **No terms or privacy link.** A hosted product with accounts usually needs
  one; the text is not the owner's yet (question 9).
- **No captcha, no one-time code, no third-party sign-in.**
- **No second checkbox.** "Stay signed in" is the only one.
---

## 5. Creating an account, and joining an organization

### 5.1 The shape of the flow

Sign-up is **three steps in one sheet**: the account, the verification, the
organization. The sheet is the sign-in sheet (section 4.1) with a step rail
under the identity line: three steps, each a word and a shape, the current
one marked, a finished one checked. Each step is one form with its own
fields, so the reader does one thing at a time.

**The order depends on how the reader came in.**

| entry | order |
|---|---|
| "create account" on the sign-in screen | account, verification, organization |
| "have an invite code? join an organization", or a join link | organization (join), account, verification |

The same three steps, in the second order, are what a person holding an
invite code needs: they see which organization the code is for before they
type anything about themselves.

### 5.2 The account step

- **The account field**: the label "email or phone number" (4.2).
- **The password field** with its reveal button, and the same rules
  checklist the account screen uses (section 12). Its autocomplete value is
  `new-password`.
- **"Stay signed in"**, the same checkbox as on the sign-in screen.
- **The button** says "next".

**Submitting this step does not create an account.** It asks the service to
send a verification code. The account exists only after the code is
verified. The step's states are: at rest; not filled in or rule unmet
(nothing is sent); in flight (fields `readonly`, the button says what it is
doing).

### 5.3 The verification step

- **The lead** is one conditional sentence: if this email or phone number is
  not registered yet, a code was sent to the destination, and it is valid
  for the service's number of minutes. The destination is the channel word
  and the service's masked value (6.4).
- **The code field** (6.1), with the resend control at its top right.
- **The button** says "verify and create account"; in flight, "verifying".
- **The footer**: the link back to the account step, to use another email
  or phone number, and the link to sign in.

### 5.4 The organization step

Two choices, side by side: **create an organization**, or **join an
organization**. One is selected; the other's field is not drawn.

**Create.** The organization name, 1 to 60 characters, enforced by the
field. The button says "create and enter".

**Join.** The invite code. The code is checked first: when it is valid the
step shows which organization the reader will join, and the button changes
from "join organization" to "join and enter", so the reader confirms what
they are joining. An invalid or expired code is a refusal under the field,
with the service's reason code; the field is cleared.

| state | what is drawn | focus |
|---|---|---|
| at rest, create | the name field | the name field |
| name empty | the refused message under the field; nothing is sent | the name field |
| name refused by the service | the refused message, the reason code and the service's sentence; the typed name is kept | the name field |
| at rest, join | the invite code field | the invite code field |
| code empty | the refused message under the field; nothing is sent | the invite code field |
| code invalid or expired | the refused message and the reason code; the field is cleared | the invite code field |
| code valid | the line "you will join this organization", in the accepted tone; the button reads "join and enter" | the button |
| in flight | fields `readonly`; the button says what it is doing | the button |

**After this step the reader is in.** The home is drawn. The organization
the reader created or joined is named at the head of the sidebar.

**An account without an organization is drawn by this step.** That is the
state of a reader who created an account and closed the tab before choosing
an organization, and it is the "empty workspace" the first round named: the
home has no projects to show because there is no organization to hold them,
so the step is drawn instead of the home. It is also where a successful
sign-in lands when the account has no organization (4.4).

### 5.5 The first user

**The first user is not special.** On a deployment with no accounts the
sign-in screen is the same screen, and its footer leads to sign-up like any
other. There is no bootstrap screen, no first-run token and no "create the
first administrator" page.

What follows from that is a deployment rule, not a screen: whoever reaches
a fresh deployment first can create its first account and its first
organization, and the owner's own account is not privileged by the product.
**A fresh deployment must not be reachable by anyone but its owner until the
owner has created the first account.** Whether the service narrows this
further, for example by accepting sign-up only from the server's own address
until the first organization exists, is the service's decision (question 1).

### 5.6 A signed-in account with an invite code

A reader who is already signed in and opens a join link, or follows "have an
invite code" from the sign-in screen, sees a sheet over the account screen:

- the title "join organization", and the organization the code is for;
- a refused notice: an account can belong to only one organization; you are
  already in this organization and cannot join another; the service's reason
  code `already_in_organization`;
- one button, "got it", with the focus.

Nothing changes. The account stays in its organization and the code is not
consumed. Section 8.3 says where the same rule is stated for a reader who
looks for it.

### 5.7 What the flow does not confirm

**Neither sign-up nor recovery confirms that an identifier is registered.**
The leads are conditional (5.3, 7.1), and a wrong code, an expired code and
an exceeded attempt count are the same three sentences whatever the
identifier was. An existing account is told out of band, by the service.

The cost is real: a reader who mistypes an address waits for a code that
never comes. The alternative, "this account already exists", lets anyone
test whether a given email or phone number has an account. The designed
wording keeps the first round's rule, and question 3 asks the owner to
confirm it.

---

## 6. The verification code

### 6.1 The field

**One input, not six boxes.** Six boxes are hard to paste into, hard for a
platform to fill, and read as six values to a screen reader.

| attribute | value |
|---|---|
| `name` | `code` |
| `type` | `text` |
| `inputmode` | `numeric` when the service's alphabet is digits; `text` otherwise |
| `autocomplete` | `one-time-code`, so that the platform can fill a code from a message or an email |
| `maxlength` | the service's code length |

The prototype draws 6 digits, 10 minutes and a 60-second resend cooldown
because those are the recommended values; the interface reads the policy and
holds no number of its own.

### 6.2 The states

| state | what is drawn | focus |
|---|---|---|
| waiting for the code | the lead with the destination and the minutes; the field empty; the resend control disabled, with the seconds left; the link to use another address | the code field |
| not filled in | the refused message under the field; nothing is sent | the code field |
| verifying | the field `readonly`; the button disabled, `aria-busy`, label "verifying" | the button |
| wrong code | refused notice with the reason code; the field cleared and `aria-invalid` | the code field |
| expired code | refused notice with the reason code; the field cleared | the code field |
| attempts exceeded | refused notice; the code is void; the resend control is enabled | the code field |
| resent | neutral notice: a new code was sent, the previous one is no longer valid; the cooldown restarts | the code field |
| too many sends | refused notice with the service's seconds; the resend control stays disabled | the code field |
| service unreachable | waiting notice; the typed code is cleared, because the submit was sent | the code field |

A wrong code and an expired code are two reasons with two sentences. Neither
says anything about whether an account exists.

### 6.3 Resend

The control sits at the top right of the code field and comes after the
field in the tab order. During the service's cooldown it is disabled and
says the seconds left; when the cooldown passes it is enabled by itself.
**A resend voids the previous code**, and the notice says so, so that a
reader who kept the first message knows why it no longer works.

### 6.4 The channel

The service decides the channel and answers with it and with a masked
destination. The interface prints the service's masked value with the
channel's word: "email l***@example.com", or "phone 138****1234". It never
prints the identifier from its own memory.

**No sentence assumes email.** The account field is labelled "email or
phone number", its `type` is `text` so that both are valid, and the channel
word comes from the service. The provider that delivers the code (email,
SMS, or both) is the service's choice (question 2).

---

## 7. Password recovery

### 7.1 Two steps

**Step one, the account.** The title "recover password", a lead that says
what will happen, the account field, the button "get a code". The same
conditional wording applies: the next step's lead is "if the account exists,
a code was sent to the destination".

**Step two, the reset.** The code field with its resend control, the new
password with its reveal button and the rules checklist, and the button
"reset password". The password field's autocomplete value is `new-password`.

### 7.2 The states

| state | what is drawn | focus |
|---|---|---|
| at rest, step one | the account field | the account field |
| in flight, step one | the field `readonly`; the button says what it is doing | the button |
| at rest, step two | the code field and the new password field | the code field |
| rule unmet | the unmet row in the refused shape; the new password `aria-invalid` | the new password |
| wrong code | refused notice with the reason code; both fields cleared | the code field |
| in flight, step two | both fields `readonly`; the button says what it is doing | the button |

The code states are the ones in 6.2.

### 7.3 After a reset

The service ends **every** session, on every device: a reset is how a
reader regains an account they may have lost control of. The sign-in
screen is drawn with the accepted notice "the password was reset; sign in"
and the focus in the account field. The reader signs in with the new
password.
---

## 8. The account screen

### 8.1 Anatomy

The account screen is drawn inside the home frame: the sidebar stays, there
is no top bar. The main column is at most 720px wide.

- **The page head**: an eyebrow, the title, one lead sentence, and, when the
  reader came from inside a project, a "back to project" link.
- **The tab bar**: identity, organization, password, session. It is a
  `tablist` with a roving tabindex; the arrow keys move the selection; the
  open tab is in the URL hash, so a reload and the back button keep it.
- **One panel** at a time. The other three are `hidden`.

**Why tabs, and not stacked panels.** The first round's first measurement
put three stacked panels at 1,355px in a 742px window. That number included
a fault in the prototype, where the document's own heading styles leaked into
the frames; the fault is fixed. The stacked height after the fix was not
measured, because the design changed at that point: with tabs, the longest
tab fits the 742px window without scrolling, and the measurement finds no
scroll container overflowing in any frame. Tabs also give one thing to do at
a time, which is what the rest of the product does.

### 8.2 The identity tab

- **The avatar**, 64px, and the caption that says what it is: the display
  name's initials, generated by the system.
- **The display name form**: label, input (`autocomplete=nickname`,
  `maxlength=40`), save button, and a help line.
- **The facts**: the account, read-only, with the note that it cannot be
  changed here; the creation date; the date the password was last changed,
  if the service answers it.

Rules: the name is trimmed and must be 1 to 40 characters, enforced by the
field; saving is explicit (the button or Enter; Escape reverts); on success
the monogram and the display name change everywhere they are drawn in the
same render, and a status in the accepted tone is written under the field.

| state | what is drawn | focus |
|---|---|---|
| at rest | the saved name; help line | nothing |
| editing | the field with the focus ring | the field |
| saving | field `readonly`; button disabled, `aria-busy`, label "saving" | the button |
| saved | accepted status under the field; new monogram and name everywhere | nothing |
| empty | the refused message under the field; nothing is sent | the field |
| refused by the service | the refused message, then the service's reason code and its own sentence; the typed value is kept | the field |
| service unreachable | waiting notice above the form; the typed value is kept, because a name is not a credential | the field |

### 8.3 The organization tab

Three facts and one rule:

- **The organization name**, as the service has it.
- **Your role**: the account that created the organization, or a member who
  joined by invite. The word is the service's.
- **Joined on**, if the service answers it.
- **The rule**, as a note under a dividing line: an account can belong to
  only one organization.

There is no field on this tab. A reader who wants to join another
organization finds the rule here; a reader who holds a code and tries to use
it meets the refusal of 5.6.

**Where the organization is named.** Two places: the head of the home
frame's sidebar, under the product's name, where it says which organization
the work is in; and this tab. The chip, its menu and the revision frame's
top bar do not name it.

**When a second organization is allowed.** The rule is the service's, and
the interface is written so that lifting it is not a rewrite: the
organization label is one component that is given the account's memberships
and draws the first; the join flow adds a membership rather than setting
one. The sidebar head then becomes the switcher, and this tab lists the
memberships instead of one name. Nothing else moves.

### 8.4 The password tab

- **The lead**: what happens to other sessions.
- **Current password**, then **new password**. Both are `type=password` with
  a reveal button; their autocomplete values are `current-password` and
  `new-password`, in that DOM order.
- **A help line**, and **the rules checklist**: one row per rule the
  service's policy states, each with a shape (a ring while pending, a check
  when met, a cross when it is the reason a submit was refused).
- **The submit button.**

Rules: there is no confirm field; the numbers in the checklist are the
service's; pressing submit with an unmet rule turns that row to the refused
shape and focuses the new password; a submit that was sent and failed clears
both fields and focuses the field the service's reason names; on success an
accepted notice states the effect on other sessions, the fields are cleared
and the checklist is reset. If the service also ends the current session,
the expiry gate opens with the revoked notice.

| state | what is drawn | focus |
|---|---|---|
| at rest | two empty fields; both rules pending | nothing |
| not filled in | a message under each empty field; nothing is sent | the current password |
| rule unmet | the unmet row in the refused shape; the field `aria-invalid` | the new password |
| submitting | both fields `readonly`; button disabled, `aria-busy` | the button |
| wrong current password | refused notice with the reason code; both fields cleared | the current password |
| same as the current password | refused notice with the reason code; both fields cleared | the new password |
| saved | accepted notice; fields cleared; rules reset | nothing |

### 8.5 The session tab

The current sign-in, with its time if the service answers it, and the
sign-out button. Listing other sessions, or signing out everywhere, is not
designed in this round.

---

## 9. The account chip and its menu

### 9.1 The chip in the revision frame's top bar

It is the leftmost of the three right-region controls, 34px high. It carries
a 24px monogram, the display name, and a chevron. The name is truncated with
an ellipsis at 9em. Below a viewport width of 1100px the name is hidden and
the chip is the monogram alone; its accessible name is still the display
name followed by "account menu".

| state | the chip | the menu |
|---|---|---|
| at rest | monogram, name, chevron; `aria-haspopup=menu`, `aria-expanded=false` | closed |
| menu open | `aria-expanded=true` | open below the chip |
| sign-out confirmation | as menu open | the sign-out item is replaced by the question and two buttons |
| expired | a clock and the words "session expired", in the waiting tone; no monogram | none; pressing the chip reopens the gate |
| signing out | disabled, `aria-busy`, label "signing out" | closed |

### 9.2 The chip in the home frame's sidebar

The same component at the foot of the sidebar: a 44px row with a 28px
monogram, the display name and the account. Its menu opens upward. Its
states are the same five.

### 9.3 The menu

- **The header**: a 40px monogram, the display name, the account.
- **Two items**: account settings, and sign out.
- It is a `menu`. Escape closes it and returns the focus to the chip;
  clicking outside closes it; opening it closes the record sheet and the
  settings popover, because the frame opens one overlay at a time.
- "Account settings" goes to `#/account` in the home frame. The project the
  reader was in is left, and the account page offers "back to project".
- **Sign out is immediate when the page holds no unsent draft.** When it
  does, the item is replaced in place by the question and two buttons, and
  the default focus is on "cancel".

### 9.4 Session expiry

- **The trigger** is any request that answers 401 with a session reason.
- **Nothing navigates.** The gate opens over the page: a scrim, and the
  sign-in sheet, which is the same component as the screen. The account
  field is filled, and a notice says why: expired, or revoked because the
  password was changed.
- **The page under the gate is `inert`.** The focus is in the password
  field, and Tab stays inside the gate.
- **"Later" dismisses the gate.** A banner appears in the frame's banner
  slot in the waiting tone, with one sentence and a "sign in again" button;
  the chip takes the expired state; every control that writes is disabled.
  Any further 401 reopens the gate.
- **Signing in with the same account** lifts the gate; the page re-reads;
  the route and what the reader had typed are still there.
- **Signing in with a different account** replaces the page with that
  account's home and drops what was typed. The old route would be refused
  by the service anyway, because reads are scoped to the account.
- **The return target is a module variable.** It is never written to the
  URL, and it is dropped when a different account signs in.

### 9.5 Sign-out

The service ends the session. The page forgets everything it held in
memory: reads, the return target, drafts. The remembered account name is
removed unless "stay signed in" was ticked. The sign-in screen is drawn
with the "signed out" notice and the focus in the account field.

The browser's back button must not show the previous account's screens.
The page's reads are gone, and a `pageshow` event with `persisted` re-reads
the session and draws the sign-in screen when there is none.

---

## 10. The session-expiry warning

The owner set an idle limit of two hours. A reader who reads a manuscript
for two hours without acting is doing the product's main job, so the
session must not end without warning.

### 10.1 When it appears

- **Five minutes before the service's deadline**, the deadline being
  whichever comes first of the idle limit and the absolute 30 days.
- The warning is computed from **the deadline the service states**, not
  from a clock the page keeps, and it is recomputed when the tab becomes
  visible again, so a sleeping laptop does not turn a five-minute warning
  into none.
- It appears once per deadline. It does not repeat while the reader is
  looking at it.

### 10.2 What it says

A banner in the frame's banner slot, in the accent tone, with `role=alert`:

- a clock, and the sentence "the session expires in N minutes", N from the
  service's deadline;
- a second sentence: after signing in again, this page and what was not
  sent are kept;
- two buttons: **continue** (the primary one) and **sign out**.

"Continue" sends one request that extends the session, and the banner
leaves. The reader does not have to press anything to keep working for the
remaining minutes; the warning is there so that the end is not a surprise.

### 10.3 The screen, and unsaved work

- **The warning changes nothing on the page.** It does not move the focus,
  does not blur a field, does not scroll, and does not navigate. A reader
  who is typing keeps typing.
- **The page's own requests extend the session** as a side effect, so a
  reader who is working never sees the warning.
- **If the reader does nothing, the session expires and the gate opens over
  the same screen** (9.4). What was typed is still in the fields. Signing in
  again with the same account resumes there.
- **Nothing is written to browser storage at any point.** A draft stays in
  the page's memory. The second sentence of the banner says what is kept,
  and it is true only for as long as the tab is open: closing the tab loses
  an unsent draft. This is the same rule the product holds for its material
  (nothing a reader writes is stored where a script on the origin could
  read it), and it is stated here because the warning is the moment a reader
  is most likely to ask.

### 10.4 "Stay signed in"

The control is on the sign-in screen, the sign-up account step and the
gate (4.2). Ticked, the session survives closing the browser, up to the
absolute 30 days. Not ticked, it ends when the browser closes, as well as
at the idle limit. This design reads the owner's answer as: the 2-hour idle
limit and the 30-day absolute limit apply to every session, and the control
decides whether the session cookie outlives the browser. Question 2 asks
the owner to confirm that reading.

---

## 11. The avatar

**The decision: a monogram, derived from the display name, generated by the
system. No image of any kind.**

The rule, in order:

1. If the display name contains Han characters, the monogram is its last
   two Han characters, or the one if there is only one.
2. Otherwise it is the first letters of the first and last words,
   upper-cased. One word gives its first letter. Digits count.
3. If the display name yields nothing, the account is tried with the same
   rule.
4. If that yields nothing either, the avatar is the pencil mark.

It is drawn as text in a circle: the second fill as ground, the second line
as edge, the second ink for the letters. Never the accent. Four sizes:
24px in the top bar, 28px in the sidebar, 40px in the menu header, 64px on
the account page. It is hidden from assistive technology; the name beside
it is the accessible name.

**The trade-off.** A monogram is two characters. It identifies a reader
well in a product where one person signs in at a time, and poorly in a list
of many people. With organizations this matters sooner: a reader will see
the monograms of the people they share an organization with, when that is
drawn.

**What was rejected, and why:**

- **A generated identicon.** It is a multi-coloured pattern, and every
  colour in this product means something: green is accepted, amber is
  waiting, red is refused, blue is the pencil. An avatar that happens to be
  green or red is read as a state. At 24px the pattern is not recognisable
  either.
- **A hue derived from a hash of the account.** The same objection, and it
  would put the avatar's colour outside the token layer.
- **An uploaded image stored locally.** In a hosted product the image has
  to be stored per account and served from the product's own origin, which
  brings cropping, size, EXIF, moderation and a set of new failure states;
  and it would be the only photograph in a paper-first interface. It is a
  reasonable later step and is question 6.
- **A remote avatar service.** The product loads no remote asset, and an
  avatar service would be told who signs in and when.

**What would reopen this.** A list of an organization's members, where
several monograms appear together.

---

## 12. Password rules

**What the interface states**, read from the service's policy at load: the
minimum length, and the maximum length.

**The recommended policy**, which the prototype draws: at least 12
characters, at most 128, counted in Unicode code points so that one Han
character or one emoji is one character. No composition rule (no required
digit, symbol or case), no periodic rotation, no password history. Spaces,
paste and the reveal button are allowed, so a whole sentence is a good
password.

**What only the service can judge**, and the interface only quotes: the new
password differs from the current one; the new password is not in a
breached-password list, if the service has one.

**Where the same component is used.** The account screen's password tab, the
sign-up account step and the recovery reset step draw the same field, the
same reveal button and the same checklist. A rule that changes in one place
changes in all three.

**What is not designed**: a strength meter, hints, recovery questions.

**The reason for twelve.** The service should store a slow hash
(Phase 5, 5.1), and length is the only rule that reliably helps a reader
who is not using a password manager. A Chinese sentence of twelve
characters is easy to type and easy to remember.

---

## 13. States and copy

### 13.1 Copy rules

1. Say what happened and what to do, in one sentence each. No blame, no
   exclamation mark, no apology.
2. Never say which half of the credentials was wrong, and never say whether
   an account exists.
3. A refusal quotes the service: its reason code, under the sentence, in
   the mono face.
4. A tone is a meaning: refused (the service said no), waiting (it did not
   answer, or the session needs something), accepted (it did it), neutral
   (the reader's own action, confirmed).
5. No input is echoed back in a message.
6. A number the service owns is never written into a sentence: the minimum
   length, the seconds to wait, the minutes a code is valid, the days a
   session lasts, the time of a sign-in. The sentence has a slot.
7. A consequence the reader will meet later is stated now: other sessions
   end when the password changes; a new code voids the previous one; the
   page keeps what was not sent.
8. No sentence assumes email where the service may have used a text
   message.
9. Chinese punctuation, no emoji, digits for numbers, and times as
   `YYYY-MM-DD HH:MM`.

### 13.2 The copy table

152 keys. The Chinese sentence for each is in the prototype's `COPY`
table.

| `app.name` | the product's name |
| `app.descriptor` | what the product is, in four words |
| `signin.title` | the sign-in screen's title |
| `signin.title.reauth` | the gate's title: sign in again |
| `signin.lead.first` | what signing in leads to |
| `signin.lead.returning` | this device remembers the account; enter the password to continue |
| `signin.lead.reauth` | after signing in again the reader continues where they were |
| `signin.field.account` | the account field's label: email or phone number |
| `signin.field.password` | the password field's label |
| `signin.action.show_password` | the reveal button's label, off |
| `signin.action.hide_password` | the reveal button's label, on |
| `signin.field.stay_signed_in` | the checkbox: stay signed in on this device, with the service's number of days |
| `signin.action.change_account` | the link that clears the remembered account |
| `signin.action.forgot_password` | the link to password recovery |
| `signin.action.submit` | the submit button, and the sign-in link on the other flows |
| `signin.action.submitting` | the submit button while in flight |
| `signin.action.retry_in` | the submit button during a rate-limit wait, with the seconds left |
| `signin.action.checking` | the line shown while the session is being checked |
| `signin.error.account_required` | the account field is empty |
| `signin.error.password_required` | the password field is empty |
| `signin.error.credentials.title` | the account or the password is not correct |
| `signin.error.credentials.body` | check them and try again |
| `signin.error.rate_limited.title` | too many attempts |
| `signin.error.rate_limited.body` | to protect the account, no further attempts for a short while |
| `signin.error.unreachable.title` | the service could not be reached |
| `signin.error.unreachable.body` | the service did not answer; try again later |
| `signin.notice.expired.title` | the session has expired |
| `signin.notice.expired.body` | sign in again to continue |
| `signin.notice.signed_out` | you have signed out |
| `signin.notice.revoked` | the password was changed, so this session is no longer valid |
| `signin.notice.password_reset` | the password was reset; sign in |
| `signin.footer.open_signup` | no account yet? |
| `signin.action.create_account` | the create-account link |
| `signin.action.join_with_code` | the link for people who hold an invite code |
| `signin.footer.have_account` | already have an account? |
| `signin.footnote` | this page talks only to its own domain and loads no third-party script or font |
| `gate.action.later` | dismiss the gate for now |
| `banner.expired` | the session has expired; the content is read-only for now |
| `banner.action.signin` | the banner's button: sign in again |
| `chip.expired` | the chip's expired state |
| `chip.signing_out` | the chip while signing out |
| `expiry.warning.title` | the session expires in so many minutes, with the number from the service |
| `expiry.warning.body` | after signing in again, this page and what was not sent are kept |
| `expiry.action.continue` | the warning's button that extends the session |
| `menu.aria` | the menu's accessible name |
| `menu.account_settings` | the account settings item |
| `menu.sign_out` | the sign-out item |
| `menu.sign_out_confirm` | there is unsent content; sign out anyway? |
| `menu.action.sign_out_confirm` | the confirming button |
| `menu.action.cancel` | the cancelling button |
| `account.eyebrow` | the page head's eyebrow |
| `account.title` | the account screen's title |
| `account.lead` | what this screen holds: name, avatar, organization, password |
| `account.action.back_to_project` | the link back to the project the reader came from |
| `account.tab.identity` | the identity tab |
| `account.tab.organization` | the organization tab |
| `account.tab.password` | the password tab |
| `account.tab.session` | the session tab |
| `account.avatar.caption` | the avatar is the display name's initials, generated by the system |
| `account.field.display_name` | the display name field's label |
| `account.field.display_name.help` | what the name is for, and its 1 to 40 characters |
| `account.action.save_name` | the save button |
| `account.action.saving_name` | the save button while in flight |
| `account.status.name_saved` | the display name was saved |
| `account.error.name_required` | the display name is empty |
| `account.error.name_refused.title` | the display name was not saved |
| `account.field.account_name` | the account label on the facts list: email or phone number |
| `account.field.account_name.note` | the account cannot be changed here |
| `account.field.created_at` | created on |
| `account.field.password_changed_at` | password changed on |
| `account.organization.name` | the organization name label |
| `account.organization.role` | your role |
| `account.organization.role.owner` | the role of the account that created the organization |
| `account.organization.role.member` | the role of an account that joined by invite |
| `account.organization.joined_at` | joined on |
| `account.organization.rule` | an account can belong to only one organization |
| `account.field.current_password` | the current password field's label |
| `account.field.new_password` | the new password field's label |
| `account.password.lead` | what happens to the other sessions: they end, this device stays signed in |
| `account.password.help` | a whole sentence works |
| `account.password.rule.min` | the minimum-length rule, with the service's number |
| `account.password.rule.max` | the maximum-length rule, with the service's number |
| `account.action.change_password` | the change-password button |
| `account.action.changing_password` | the button while in flight |
| `account.status.password_changed` | the password was changed; the other devices' sessions have ended |
| `account.error.current_password_required` | the current password is empty |
| `account.error.new_password_required` | the new password is empty |
| `account.error.current_password_wrong.title` | the current password is not correct |
| `account.error.current_password_wrong.body` | enter the current password again |
| `account.error.password_same.title` | the new password cannot be the same as the current one |
| `account.error.password_same.body` | choose another |
| `account.error.unreachable.title` | the service could not be reached |
| `account.error.unreachable.body` | the service did not answer; try again later |
| `account.session.current` | the current sign-in |
| `account.session.signed_in_at` | signed in at, with the service's time |
| `account.action.sign_out` | the sign-out button, in the session tab and in the expiry warning |
| `signup.step.account` | the account step, in the step rail |
| `signup.step.verify` | the verification step, in the step rail |
| `signup.step.organization` | the organization step, in the step rail |
| `signup.title.account` | the title of the account step |
| `signup.lead.account` | register with an email or phone number, and set a password |
| `signup.action.next` | the account step's button |
| `signup.action.sending` | the button while a code is being sent |
| `signup.error.account_required` | the account field is empty |
| `signup.title.verify` | the title of the verification step |
| `signup.lead.verify` | if this email or phone number is not registered yet, a code was sent to the destination; it is valid for the service's minutes |
| `signup.action.change_account` | the link back to the account step, to use another email or phone number |
| `signup.action.verify` | the button that verifies the code and creates the account |
| `signup.action.verifying` | the button while the code is being verified |
| `signup.title.organization` | the title of the organization step |
| `signup.lead.organization` | create an organization, or join an existing one with an invite code |
| `signup.choice.create` | the choice: create an organization |
| `signup.choice.join` | the choice: join an organization |
| `signup.field.organization_name` | the organization name field's label |
| `signup.field.organization_name.help` | 1 to 60 characters |
| `signup.error.organization_name_required` | the organization name is empty |
| `signup.field.invite_code` | the invite code field's label |
| `signup.error.invite_code_required` | the invite code is empty |
| `signup.action.create_organization` | the button that creates the organization and enters |
| `signup.action.join_organization` | the button that checks the invite code |
| `signup.action.join_confirm` | the button that joins the named organization and enters |
| `signup.action.entering` | the button while the organization step is in flight |
| `signup.join.resolved` | you will join this organization |
| `signup.error.invite_code_invalid.title` | the invite code is not valid or has expired |
| `signup.error.organization_name_refused.title` | the organization was not created |
| `code.field` | the verification code field's label |
| `code.channel.email` | the channel word when the service sent the code by email |
| `code.channel.sms` | the channel word when the service sent the code by text message |
| `code.action.resend` | the button that sends a new code |
| `code.action.resend_in` | the same button during the cooldown, with the seconds left |
| `code.notice.resent` | a new code was sent; the previous one is no longer valid |
| `code.error.required` | the verification code is empty |
| `code.error.invalid.title` | the verification code is not correct |
| `code.error.invalid.body` | check it and try again |
| `code.error.expired.title` | the verification code has expired |
| `code.error.expired.body` | get a new code |
| `code.error.attempts.title` | too many attempts |
| `code.error.attempts.body` | this code is no longer valid; get a new one |
| `recover.step.request` | the first recovery step, in the step rail |
| `recover.step.reset` | the second recovery step, in the step rail |
| `recover.title.request` | the title of the first recovery step |
| `recover.lead.request` | enter the email or phone number the account was registered with; a code will be sent |
| `recover.action.send` | the button that asks for the code |
| `recover.title.reset` | the title of the second recovery step |
| `recover.lead.reset` | if the account exists, a code was sent to the destination; it is valid for the service's minutes |
| `recover.action.reset` | the button that resets the password |
| `recover.action.resetting` | the button while the password is being reset |
| `join.title` | the title of the sheet a signed-in account sees when it opens an invite code |
| `join.lead` | this invite code belongs to this organization |
| `join.refused.title` | an account can belong to only one organization |
| `join.refused.body` | you are already in this organization and cannot join another |
| `join.action.ok` | the button that closes the refusal |
---

## 14. Security posture: the conditions

sixty conditions. Each is written so that a test can fail when
the property is broken. The last column says what the prototype did about
it: **measured** (the measurement script checked it, and the result is in the
record), **drawn** (a frame shows it, and a static frame cannot prove
behaviour), or **stated** (it needs the service or the application, and the
prototype cannot show it).

### 14.1 The sign-in screen

| id | condition | how it is checked | prototype |
|---|---|---|---|
| SI-1 | The form has one account field, one password field and one checkbox. Nothing else, and no hidden input | query the form's inputs | measured: all 13 sign-in forms are `text:account, password:password, checkbox:stay_signed_in` |
| SI-2 | The page holds no credential. No password input has a value after a submit; no node's text or attribute, no storage the page can read, and no part of the URL carries a password, a code or a session token | read every password input's value, the DOM, `localStorage`, `sessionStorage`, `document.cookie` and `location` | measured in part: 0 of the 54 password fields hold a value and the source carries no `value` attribute on a password input; the rest is stated |
| SI-3 | Autofill is helped, not trapped. The account field is `username`, the password field is `current-password`; no password field is `autocomplete=off`; the form has no `action` and no `method`; a submit puts nothing in the URL; nothing submits on input | read the attributes; submit and read the URL | measured in part: all 72 forms have neither `action` nor `method`, none has a hidden input, no password field is `off`, and the sign-in forms are `username, current-password`; the URL after a submit is stated |
| SI-4 | The screen does not tell an attacker whether an account exists. The wrong-password form and the unknown-account form are the same DOM | compare the two forms' outer HTML once the account value and the element ids are equalised | measured: equal, 2,097 characters |
| SI-5 | Enter submits from either field | dispatch Enter in each and count the submit events | measured: one submit each, on the right form |
| SI-6 | On load the focus is in the account field, or in the password field when an account is remembered | read `document.activeElement` after load | drawn |
| SI-7 | A submit that was sent and failed clears the password and focuses it; the account stays | read the field values and the focus after a refused submit | drawn |
| SI-8 | A submit that was not sent keeps what was typed, marks each offending field `aria-invalid`, describes it with `aria-describedby`, and focuses the first one | read the fields and the focus | drawn |
| SI-9 | One submit at a time. In flight the button is disabled and `aria-busy`, the fields are `readonly`, and a second Enter does nothing | read the attributes; dispatch Enter twice | drawn |
| SI-10 | A refusal is the refused tone; a service that did not answer is the waiting tone | read the notice's class for each state | drawn |
| SI-11 | The sign-in screen names no workspace and no organization. Before a session exists the page makes no request other than the session check and the policy read | read the network log before sign-in | stated |
| SI-12 | The page talks to its own origin only. No request to another origin, no `img`, no external script or stylesheet, no `background-image: url()` | read the network log and the DOM | measured: 2 requests, both the document itself; 0 media elements, 0 external scripts, 0 stylesheets, 0 background images |
| SI-13 | With reduced motion nothing moves, and the control still says what it is doing | emulate `prefers-reduced-motion: reduce` and read `document.getAnimations()` | measured: 0 animations, against 9 by default |
| SI-14 | Both schemes meet the contrast targets: 7:1 for body text, 4.5:1 for other text, 3:1 for a control's edge and for the focus ring | compute every pair from the computed styles | measured: 45 pairs in each scheme, the lowest 3.60:1 light and 3.65:1 dark |
| SI-15 | The rate-limit wait is the service's, the button is enabled again when it passes without a reload, and no state locks an account for good | a refused sign-in followed by a clock advance | stated |
| SI-16 | The reveal control is a button with `aria-pressed`; the field is `type=password` until it is pressed, and again after | press it and read the type | drawn |

### 14.2 The account screen

| id | condition | how it is checked | prototype |
|---|---|---|---|
| AC-1 | The avatar is derived from the display name, and a saved rename changes every avatar and name on screen in the same render | evaluate the rule on the listed names; save a new name and read every avatar | measured in part: the rule gives the six results the record lists; the rename is drawn |
| AC-2 | The avatar is not an image | count `img`, `canvas`, `svg image` and `background-image: url()` | measured: 0 of each |
| AC-3 | The display name is trimmed, 1 to 40 characters, enforced by the field's `maxlength`; it is saved only by the button or Enter; Escape reverts | type, press keys, read the field | drawn |
| AC-4 | While saving, the field is `readonly` and the button is disabled and `aria-busy` | read the attributes | drawn |
| AC-5 | The password form has exactly two password inputs, `current-password` then `new-password`, and no confirm field | query the form | measured: all 17 password forms are `current-password, new-password` |
| AC-6 | The checklist shows the service's numbers, each row is a word and a shape, a submit with an unmet rule turns that row to the refused shape and focuses the new password, and no second sentence is added | read the rows before and after a submit | drawn |
| AC-7 | A password submit that was sent and failed clears both fields and focuses the field the service's reason names | read the fields and the focus | drawn |
| AC-8 | A success notice quotes no password and states what happens to other sessions | read the notice | drawn |
| AC-9 | Only facts the service answers are drawn; an unanswered fact is omitted, not shown as a dash | compare the rows with the service's answer | stated |
| AC-10 | The account is read-only on this screen | query for an input named account inside the screen | measured: the 17 name forms hold one input each, the display name |
| AC-11 | The tabs are a `tablist` with a roving tabindex; the arrow keys move the selection and show the right panel | press the arrow keys and read the selection and the panels' `hidden` | measured |

### 14.3 The chip, the menu and the session

| id | condition | how it is checked | prototype |
|---|---|---|---|
| TB-1 | The chip is the leftmost of the three right-region controls, 34px high, and the record and settings buttons keep their positions | read the boxes | measured: chip 34px, left of record, record left of settings |
| TB-2 | The chip carries the monogram and the display name, truncated at 9em; below 1100px the name is hidden and the accessible name still carries it | read the chip at two widths | drawn |
| TB-3 | The menu is a `menu`; `aria-expanded` flips; Escape closes it and returns the focus to the chip; opening it closes the record sheet and the settings popover | press, read the focus and the open overlays | stated |
| TB-4 | Expiry does not navigate. After a 401 the route is unchanged, the page under the gate is `inert`, the focus is in the gate's password field, and Tab does not leave the gate | read the route, the attribute and the focus after Tab presses | measured in part: `inert` is set, and five Tab presses from the account field walk the gate's six controls without leaving it; the route is stated |
| TB-5 | "Later" leaves a stated state: the banner with `role=status`, the chip in the expired state, every writing control disabled, and a further 401 reopens the gate | dismiss the gate and read the page | drawn |
| TB-6 | The same account resumes where it was, with what was typed; a different account starts at that account's home, and what was typed is gone | sign in twice and read the route and the draft | stated |
| TB-7 | The return target is never in the URL. After the gate's sign-in the URL carries no account id, organization id, project id or token | read the URL | stated |
| TB-8 | Sign-out clears: the reads held in memory, the stored account name unless stay-signed-in was ticked, and the drafts; the notice is shown; a `pageshow` with `persisted` re-reads the session | sign out and inspect the page and the storage; dispatch `pageshow` | stated |
| TB-9 | With an unsent draft, sign-out asks once, in place, with the default focus on cancel; without one it is immediate | sign out from a page with and without a draft | drawn |
| TB-10 | The chip and its menu never carry the internal user id, a session id or token, a password or its hash, the organization, another account, or a rate-limit counter | read the chip's and the menu's text and attributes | measured: the chip's accessible name is the display name and "account menu", and the menu header holds the monogram, the display name and the account, and nothing else |

### 14.4 Sign-up

| id | condition | how it is checked | prototype |
|---|---|---|---|
| SU-1 | Sign-up is three steps, one form per step, and the order is the entry's: account, verification, organization for "create account"; organization, account, verification for an invite code | read each step's form and the step rail | measured in part: 3 account-step forms, 11 code-step forms and 9 organization-step forms, each with its own fields; the two orders are drawn |
| SU-2 | The account step holds the account, the password and the stay-signed-in checkbox, and the password rules are the same component as the account screen's | query the form | measured: all 3 are `text:account, password:password, checkbox:stay_signed_in` with `username, new-password` |
| SU-3 | No account exists before the code is verified: the account step only asks for a code, and the verification step creates the account | read the service's calls | stated |
| SU-4 | An organization is needed to reach the home: an account without one is drawn by the organization step | sign up, stop before the organization step, reload | stated |
| SU-5 | The first user is not special: on a deployment with no accounts the sign-in screen is the same screen, with no bootstrap field and no first-run token | load the sign-in screen against an empty service and read the form | measured in part: the first-visit form has the same shape as every other sign-in form |
| SU-6 | The flow never confirms that an identifier is registered: the same sentence is shown for every identifier, and a wrong code, an expired code and an exceeded attempt count say the same three things | run the flow with a registered and an unregistered identifier and compare the text | drawn |
| SU-7 | The organization step offers exactly two choices, one field is drawn at a time, and the join choice names the organization before the reader confirms | query the step in both choices | measured in part: each organization form holds the name field and the invite-code field, one of them hidden; the named organization is drawn |

### 14.5 The verification code

| id | condition | how it is checked | prototype |
|---|---|---|---|
| VC-1 | The code is one input, `autocomplete=one-time-code`, `inputmode` from the service's alphabet, `maxlength` from the service's length | query the field | measured: all 11 code fields are `one-time-code`, numeric, length 6 |
| VC-2 | The code is a credential: never echoed in a message, never stored, cleared after a failed submit | read the DOM, the storage and the field after a refusal | measured in part: 0 code fields hold a value; the rest is drawn |
| VC-3 | Resend is the service's cooldown: the control is disabled for its seconds and says them, and a resend voids the previous code | read the control; send a second code and use the first | drawn |
| VC-4 | The destination is the service's masked value with the service's channel; the page never prints the identifier from its own memory | read the lead against the service's answer | drawn |
| VC-5 | A wrong code, an expired code and an exceeded attempt count are three reasons with three sentences, and none says whether an account exists | read the notices | drawn |
| VC-6 | No sentence assumes email: the account field is labelled for email or phone, and the channel word comes from the service | read the labels and the leads | measured in part: every account field's label is the same "email or phone number" |

### 14.6 The organization

| id | condition | how it is checked | prototype |
|---|---|---|---|
| OR-1 | The organization is named in exactly two places: the head of the home frame's sidebar and the account screen's organization tab. The chip, its menu and the revision frame do not name it | search every frame's text for the organization's name | measured: the name is in the sidebar head of every home frame and in the organization tab of every home frame that draws the account screen, and in no revision frame, chip or menu |
| OR-2 | The organization tab states the one-organization rule | read the tab | drawn |
| OR-3 | A signed-in account's join attempt is refused with the service's reason, names the organization the account is already in, and changes nothing | open a join link while signed in; read the sheet and the account | measured in part: the sheet is an `alertdialog` over an `inert` account screen and carries the reason `already_in_organization`; "changes nothing" is stated |
| OR-4 | The organization label is one component given the account's memberships and drawing the first, and the join flow adds a membership rather than setting one | read the component's input and the join request | stated |
| OR-5 | An organization name is trimmed, 1 to 60 characters, enforced by the field; creating is explicit; the role shown is the service's | type, submit, read the tab | drawn |

### 14.7 The session-expiry warning

| id | condition | how it is checked | prototype |
|---|---|---|---|
| EX-1 | The warning appears five minutes before the service's deadline, computed from that deadline and recomputed when the tab becomes visible again | advance the service's clock; hide and show the tab | stated |
| EX-2 | It is a banner with `role=alert` in the frame's banner slot, and it names the minutes left from the service's deadline | read the banner's role, parent and text | measured in part: one banner with `role=alert` in each frame, in the frame's banner slot |
| EX-3 | "Continue" makes exactly one request to extend the session, the banner leaves, and nothing else changes | press it and read the network log and the page | stated |
| EX-4 | The warning does not touch the screen: the route, the focus, the scroll position and what is typed are the same before and after it appears, and nothing is written to storage | read the page around the warning's appearance | stated |
| EX-5 | Ignoring it ends in the gate over the same screen, with what was typed still in the fields; signing in again with the same account resumes there | let the deadline pass and read the page | stated |

### 14.8 What the interface must never show

- the password itself, unless the reader has pressed the reveal control;
- a verification code or an invite code;
- a session token or a cookie's value;
- a password hash or its parameters;
- an account's internal id;
- whether an account exists, to anyone not signed in as that account;
- another account's data, in any state, including after sign-out and in the
  browser's back-button cache;
- the service's internal address, a stack trace or a file path;
- a rate-limit counter that would reveal other people's activity.

### 14.9 What the interface must never do

- put a password, a code or a token in the URL, in `localStorage`, in
  `sessionStorage`, in a log line or in an attribute;
- echo what was typed into a message;
- use a hidden field to capture what a password manager filled in;
- submit a form by itself;
- load a script, font or image from another origin.

---

## 15. What the service must answer

The design is honest about this: none of it can be built against today's
routes. The shapes below are what the interface needs, not a contract; the
service owns the names.

| need | shape | refusals the interface must be able to draw |
|---|---|---|
| the current session | a read that answers the signed-in account (id, account, display name, creation time), its memberships, the current organization's name and the reader's role in it, the session's start time and its deadline, or 401 | 401 with a session reason: expired, or revoked |
| sign in | account, password, stay signed in; the service sets the session cookie | 401 `invalid_credentials`, the same for an unknown account; 429 `rate_limited` with `Retry-After` |
| sign up, step one | account, password, stay signed in; asks for a code | 429 `code_send_rate_limited` with the seconds |
| send a code | the service picks the channel and answers with the channel and a masked destination, the code's length and alphabet, its lifetime and the resend cooldown | |
| verify a code | the code; creates the account and the session | 400 `code_invalid`, `code_expired`, `code_attempts_exceeded` |
| create an organization | the name; the creator's membership | 400 `organization_name_invalid` |
| check an invite code | the code; answers the organization it is for | 404 `invite_code_invalid` |
| join an organization | the code; adds a membership | 404 `invite_code_invalid`; 409 `already_in_organization` |
| recover, step one | the account; asks for a code, with the same answer for every account | 429 `code_send_rate_limited` |
| recover, step two | the code, the new password; ends every session | 400 `code_invalid`, `code_expired`, `code_attempts_exceeded` |
| sign out | ends the session and clears the cookie | |
| extend a session | one request that moves the idle deadline | |
| the account's facts | account, creation time, password-changed time | |
| rename | the new display name | 400 `display_name_invalid` with the service's sentence |
| change password | current password, new password; ends the other sessions | 400 `current_password_mismatch`, `password_reused`, `password_too_short`, `password_too_long`, `password_breached` |
| the policy | password minimum and maximum length, code length and alphabet, code lifetime, resend cooldown, stay-signed-in days, warning lead | |
| the 401 of every other route | the same session reasons | |

**Where the credential lives.** What the interface needs is one thing: the
page never holds a credential where a script can read it. An HttpOnly
cookie set by the service is the recommended way to get that in a hosted
browser session, and it would leave the existing module variable empty. The
service decides; the conditions above are the same either way.

**What changes for the existing client.** Today's 401 means "the service
token is stale: forget it and retry once". With user sessions it means "the
session is gone": no retry, and the gate opens.

---

## 16. How this is watched

**What the prototype measured** (the script is
`E:/labcairn-local/accounts-20261210/tools/measure.mjs`, headless Edge over
the DevTools protocol, 1240 x 900 at 2x):

- 64 frames, each screenshotted in both schemes: 128
  frame screenshots and 2 of the page's top, 130 files, with a
  manifest that records each frame's node count and Han count;
- 45 contrast pairs in each scheme, computed from the computed
  styles, all above their target;
- the enumeration check, the forms' shapes, the password and code fields'
  values, the media and background images, the network log, the focus order
  under real Tab presses, Enter in 10 fields, the tab keys,
  reduced motion, the monogram rule's six examples, the top bar's geometry,
  the gate's `inert` background, the expiry banner's role and place, and
  where the organization's name appears;
- the copy table: 152 keys, every one used by a frame, and no
  key-shaped literal that is not defined.

**The key parity.** A second script compares the keys in section 13.2 with
the keys in the prototype's `COPY` table; the result is in the record.

**The witnesses the implementation would need.** Each condition in section
14 becomes a test under `web/src`, and each must go red under a mutation
that breaks its property, as the redesign's witnesses do. Three kinds:

- *Structure*: the forms' shapes, the autocomplete values, the absence of
  hidden inputs and of `action` (SI-1, SI-3, AC-5, AC-10, SU-1, SU-2,
  VC-1, OR-1).
- *Behaviour*: focus, submission, the gate, sign-out, the return target,
  the expiry warning (SI-5 to SI-9, TB-3 to TB-9, EX-1 to EX-5).
- *The tree's own rules*: the contrast targets, the design-system scanner,
  the icon set, and "no screen ships an English sentence in its own markup"
  are already watched; the new copy goes into `web/src/app/strings.ts`, and
  the tree's Chinese accounting has to be re-measured when it lands.

**What is not watched.** Everything in section 15. Nothing in this round
talks to a service, so no condition about a refusal, a rate limit, a
session, a code or an organization has been exercised.

---

## 17. Decisions, and the alternatives rejected

**The first round's decisions stand**: the sign-in screen in no frame; the
account screen in the home frame; three tabs rather than stacked panels; a
monogram avatar; two password fields and a reveal button; no strength
meter; no permanent lockout; every failed submit clears the password; amber
for a service that did not answer; the expiry gate in place; the chip
leftmost of the three right-region controls.

**What the owner's answers added or changed:**

- **Self-serve sign-up, with the first user as any user**, rather than the
  first round's three footer variants for a policy not yet chosen. There is
  no bootstrap screen.
- **Three steps: account, verification, organization**, rather than one long
  form. Rejected: account and organization on one page, which would create
  an organization before the account that owns it.
- **The account is created before the organization is chosen**, rather than
  after. An abandoned sign-up then leaves an account with no organization,
  which the organization step draws; the other order leaves an organization
  with no members.
- **An invite code is resolved before the reader confirms**, rather than
  joining on the code alone. A reader sees the organization's name first.
- **One code input, not six boxes.** Paste, platform autofill and screen
  readers all work on one field.
- **A conditional lead in sign-up and recovery**, rather than "this account
  already exists". It costs a mistyped reader a wait; it denies everyone an
  account probe. Question 3.
- **One checkbox, "stay signed in"**, rather than "remember the account"
  plus "stay signed in". Two checkboxes on a sign-in sheet is a form to
  read; one is a decision.
- **The organization is named in two places**, rather than on the chip. The
  chip says who. A second organization later turns the sidebar head into a
  switcher; nothing else moves.
- **A second organization is refused in a sheet that names the
  organization the reader is already in**, rather than silently ignoring the
  code.
- **The expiry warning is a banner**, rather than a dialog. A dialog would
  take the focus from a reader who is typing. The banner states what is
  kept, which is true only while the tab is open, and says so.

---

## 18. Open questions for the owner

The three that blocked the first round are answered: accounts are
self-serve, the account is an email or phone number with a verification
code for sign-up and recovery, and the session lives two idle hours and
thirty days with an opt-in "stay signed in".

What is left:

1. **The first account of a fresh deployment.** The first user is any user,
   as the owner decided. Does the service narrow it, for example by
   accepting sign-up only from the server's own address until the first
   organization exists? Until then, a fresh deployment must not be
   reachable by anyone but its owner. *Recommendation: the service refuses
   sign-up from anywhere but the server's own address until the first
   organization exists.*
2. **"Stay signed in" and the idle limit.** This design reads the answer as
   "the 2-hour idle limit and the 30-day absolute limit apply to every
   session; the control decides whether the session outlives the browser".
   Is that right?
3. **Sign-up and recovery wording.** The design never confirms that an
   identifier is registered (5.7). Keep it, or say "this account already
   exists" for usability?
4. **The delivery channel for codes.** Email, SMS, or both, and which
   provider. The interface is written for either.
5. **Invite codes.** Who issues and revokes them, and where? Not designed
   in this round. *Recommendation: the organization's creator issues them
   from the organization tab.*
6. **The avatar**: the monogram as designed, or allow an uploaded image
   later (section 11).
7. **Leaving an organization, and deleting one.** Not designed. With one
   organization per account, a reader who needs to move cannot.
8. **The password policy**: 12 and 128 as recommended, and whether the
   service has a breached-password list.
9. **Terms and privacy**: does the sign-in screen carry links to them?
10. **Other sessions**: should the session tab list them and offer "sign
    out everywhere"?
11. **Several organizations per account**: when does the one-organization
    rule lift?
