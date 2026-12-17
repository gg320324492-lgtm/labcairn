# Accounts, sign-up and sign-in: the design-only round, 2026-12-10

**Branch:** carried on `claude/youthful-visvesvaraya-71666e` (worktree
`youthful-visvesvaraya-71666e`), cut from a local `main` that the rewrite has
since replaced, until 2026-12-18, when this record and the specification were
archived into `main` and the branch was deleted.
**Two rounds:** the first covered sign-in, the account screen and the top bar;
the second carries the owner's answers of the same day. The branch's own
revisions are not cited here because the branch no longer exists.
**Not pushed. No pull request. No CI run. Nothing merged.**
**Specification:**
[`docs/design/accounts-ui-2026-12-10.md`](../design/accounts-ui-2026-12-10.md).
**Prototype:** `E:/labcairn-local/design-review-20261209/accounts/index.html`,
screenshots in `.../accounts/shots/`.

---

## 1. What was designed

**First round.** The sign-in screen, the account screen and the account
state in the top bar, in the redesign's visual language, with no change to
`web/src` or to the service.

**This revision, after the owner's answers** (organizations, self-serve
sign-up, verification codes by email or phone, idle 2 hours, absolute 30
days, opt-in "stay signed in"):

- **Sign-in screen**, twelve states, with the account as an email
  or phone number, one "stay signed in" checkbox, and the create-account,
  join-organization and forgot-password entries.
- **Sign-up**, three steps in one sheet: account, verification,
  organization. An invite code reorders them. A signed-in account that
  opens an invite code for another organization is refused in a sheet.
- **Verification code**: one field, its states, resend with a cooldown, and
  the channel word from the service.
- **Password recovery**: two steps; a reset ends every session.
- **Account screen**: a fourth tab, the organization, and the rule that an
  account belongs to one organization.
- **Session-expiry warning**: a banner five minutes before the service's
  deadline, in both frames.

The specification states sixty testable conditions, the avatar
decision, the password rules, what the service must answer, and eleven
questions for the owner. The three that blocked the first round are
answered.

---

## 2. What was measured

Tool: `E:/labcairn-local/accounts-20261210/tools/measure.mjs`, headless Edge
over the DevTools protocol, 1240 x 900 CSS px at 2x. Raw result:
`E:/labcairn-local/accounts-20261210/measure.json`. A second script,
`check_docs.py`, compares this document set with the prototype and with the
measurement.

| what | result |
|---|---|
| frames | 64 (12 sign-in, 20 sign-up and join, 6 recovery, 16 account, 8 top bar, 2 expiry) |
| screenshots | 128 frames (each in light and dark) + 2 of the page's top = 130 PNG, 13,315,366 bytes, plus `manifest.json` |
| prototype | 109,295 bytes on disk, 1288 lines; it makes 2 requests, both the document itself |
| contrast | 45 pairs per scheme, computed from the computed styles; all meet their target; lowest 3.60:1 (light) and 3.65:1 (dark), both the edge of a control against 3:1 |
| enumeration | the wrong-password form and the unknown-account form are the same DOM once the account value and the ids are equalised: equal, 2,097 characters |
| forms | 72 forms: 13 sign-in, 3 sign-up account step, 2 recovery request, 11 code step, 9 organization step, 17 change password, 17 display name; none has an `action`, a `method` or a hidden input; no password field is `autocomplete=off` |
| credentials | 54 password fields and 11 code fields, none holding a value; no `value` attribute on either in the source; no media element, no background image, no external script, stylesheet or reference |
| code field | every code field is `one-time-code`, numeric, length 6 |
| account label | every account field is labelled the same way: "email or phone number" |
| focus order | real Tab presses: sign-in `account, password, reveal, forgot password, stay signed in, submit, create account, join organization`; top bar `chip, record, settings`; the gate's six controls with the page behind it `inert` |
| Enter | 10 fields, each fires exactly one submit on its own form |
| tabs | ArrowRight and ArrowLeft move the selection and show the right panel |
| reduced motion | 0 animations under `prefers-reduced-motion: reduce`, 9 by default |
| top bar | chip 34px high at x=977, record at x=1084, settings at x=1164 |
| organization | named in the sidebar head of all 18 home frames and in the organization tab of the 17 that draw the account screen; named in 0 of 9 revision frames, 0 chips and 0 menus |
| organization step | every organization form holds the name field and the invite-code field with exactly one of them visible, and two choice buttons |
| expiry warning | one banner with `role=alert` in each frame, in the frame's banner slot, with "continue" and "sign out" |
| join refusal | an `alertdialog` over an `inert` account screen, carrying the reason `already_in_organization`, with no input and one button |
| avatar rule | a two-character Han name gives both characters; a three-character Han name gives its last two; a Han name followed by a Latin word gives the two Han characters; a two-word Latin name gives two upper-case initials; a one-word Latin name gives one letter; a digits-only name gives its first digit |
| layout | no scroll container overflows in any frame |
| console | no error, no exception |
| copy table | 152 keys, every one used by a frame, none undefined or duplicated; the specification's table lists the same 152 |
| records | the specification and this record carry 0 Han characters and 0 fullwidth punctuation marks |

---

## 3. What the measurement changed

The first round:

1. **The document's styles leaked into the frames.** The first
   measurement put the account page at 1,355px in a 742px window. The cause
   was the prototype's own heading rule reaching the panel titles, not the
   design. Fixed, and the account screen became tabs.
2. **A secondary button's edge failed its contrast target** (1.69:1 against
   3:1). The button used the second line colour instead of the control line
   colour. Fixed; it now measures 3.60:1.
3. **The enumeration check first reported a difference** that was only the
   two forms' element ids. The comparison now equalises ids as well as the
   account value.
4. **The Enter test for the new-password field first ran against a hidden
   tab panel**, so the key went to whatever was focused before. It now runs
   against the frame whose password tab is open.
5. **Five copy keys were written but never used.** Four gained a frame or a
   sentence; the fifth (a "name too long" message) was removed, because the
   field's `maxlength` makes it unreachable.

This revision:

6. **The recovery reset sheet with a refusal notice was 60px taller than
   the window.** The resend control moved into the code field's top right
   and the password help line was dropped from that step. No scroll
   container overflows now.
7. **The "forgot password" and "change account" links came before their
   fields in the tab order**, because they sat in the label row. They now
   come after the field, and the focus order is measured.
8. **The two gate forms shared one element id.** Gate ids are now per
   frame.
9. **Seven copy keys were written but never used**: three gained a frame,
   one gained the join refusal, two are built from a prefix the first scan
   could not see, and one was removed.
10. **One contrast pair looked at a frame with no finished step** and found
    nothing. It now looks at a frame that has one.
11. **The copy scan's pattern was loosened until it matched every
    literal.** A key has at least one dot; the scan says so.

---

## 4. What was not implemented

- **Nothing in `web/src`, nothing in `src/`.** No component, no route, no
  style, no string, no test.
- **No service.** No sign-in, sign-out, session, sign-up, code, invite,
  organization, rename or password route exists; the prototype submits
  nothing and stores nothing.
- **No issuing of invite codes, no session list, no pre-expiry dialog, no
  terms or privacy links, no leaving an organization.** The specification
  says so.
- **The sixty conditions are not witnessed.** They are stated
  and, where a static prototype can, measured. A condition marked "stated"
  in the specification needs the service and has not been exercised.
- **The home frame and the redesign are not on `main`.** The account screen
  is drawn in a frame that exists only as a specification on branch
  `claude/quirky-shtern-79e125`.

---

## 5. What is not verified

- The prototype was checked in headless Edge only. No other browser, no
  screen reader, no touch input.
- The Chinese copy has not been read by the owner.
- The contrast table covers the pairs the specification names, not every
  pair a real screen will draw.
- The tool scripts live outside the repository and have no tests of their
  own.

---

## 6. What this round did not do

No push, no pull request, no merge, no CI run, no change outside the two
documents named above and the files under
`E:/labcairn-local/design-review-20261209/accounts/` and
`E:/labcairn-local/accounts-20261210/`.
