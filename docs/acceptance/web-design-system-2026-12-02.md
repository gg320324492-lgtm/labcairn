# The web design system

**Written:** 2026-12-02.
**For:** the review window and the owner.
**Measured at:** `origin/main` = `7a18a95a` ("Say what the publish needed that the record did not say (#227)").
**Scope:** `web/src/` only. No view's function or information structure changes.
**Branch:** `feature/ui-design-system`, from `origin/main`.

---

## 1. What was there, and how it was measured

Every number in this section was read off the tree by a script, not by
reading the file and estimating. The scripts live outside the repository
at `E:/labcairn-local/tmp/design-measure/` — they are measurement
instruments, not product.
Note: this path was removed in the owner-approved 2026-12-31 cleanup.

| | before | after |
| --- | --- | --- |
| stylesheet files | 1 | 12 (1 manifest + 3 layers + 8 views) |
| longest stylesheet | 924 lines (`src/index.css`) | 439 lines (`styles/views/review-desk.css`) |
| colour tokens | 6 (12 declarations) | 9 (18 declarations) |
| type steps | none — 12 distinct `rem` sizes | 6 |
| spacing steps | none — 23 distinct `rem` lengths | 10 |
| tokens in all | 12 | 52 |
| class selectors defined | 124 | 170 |
| class tokens the markup produces with no rule | **25** | **0** |
| inline `style={{ }}` | 0 | 0 |

### 1.1 The three findings that shaped the work

**The vocabulary was already disciplined; the layering was missing.** The
class names already followed a BEM-ish `family__element--modifier`
convention, and the families already corresponded to real surfaces
(`delivery` 24 classes, `review-desk` 24, `stage-bar` 11, `panel` 7). So
this work did not invent a naming system. It imposed a **layer** on the
naming that already worked, and the layer is enforced.

**Two families were already components, undeclared.** `.record__flag` is
produced by **ten** views with **eleven** status vocabularies;
`.figure-form` is produced by **five** views. Neither had a component
layer, and the measurement found **13 byte-identical declaration blocks**
across two or more rules — `.record__flag` and `.review-desk__flag` were
the same badge, written twice with one value different.

**Twenty-five class names styled nothing.** This was measured, not
suspected: every class token the markup can produce was matched against
every class selector in the stylesheet. The unstyled twenty-five included
the delivery centre's **entire quality report** (its check rows, its
verdicts, its facts and their metadata), the review desk's
`review-desk__pair-side` and its two named columns, the shell's
`workbench__banner--refusal` and `workbench__actions`, and the motion
preference's `motion__state`. A class nobody styles is a class that draws
nothing, and in the delivery centre's case that was a whole report.

---

## 2. The shape

### 2.1 Four layers, separated by permission

```
web/src/index.css              the manifest: which stylesheets, in what order
web/src/styles/tokens.css      the scales — colour, type, space, radius, border, focus
web/src/styles/base.css        what the document is — reset, element defaults, focus ring
web/src/styles/components.css  what a thing is — button, panel, record, badge, form
web/src/styles/views/          what a surface does — one file per surface
```

The separating rule is **permission**, not subject matter:

- A **token** may only be a literal.
- A **base** rule may use tokens and may style elements. It may not name
  a component.
- A **component** rule may use tokens and base rules. It may not name a
  view's family.
- A **view** rule may use tokens, base rules and component classes. It
  may not invent a raw value.

The order also decides who wins: a later layer's rule of the same
specificity wins, so a view may restyle a component it draws without the
component layer knowing about it.

### 2.2 The scales, and how each number was chosen

**Every value is a value the tree already used.** The system consolidates;
it does not invent. Where two existing values were close but not equal,
the scale picked one and the difference is recorded here.

**Type — six steps, from twelve sizes.** The candidate scales were
measured by weighted squared error over the twelve `rem` sizes in use, the
weights being how often each appeared:

| candidate | steps | worst case | rms |
| --- | --- | --- | --- |
| every measured value | 12 | 0.00px | 0.00px |
| **0.72 / 0.8 / 0.9 / 1.05 / 1.7** | **5** | **0.80px** | **0.27px** |
| 0.72 / 0.85 / 0.92 / 1.05 / 1.7 | 5 | 0.96px | 0.41px |
| 0.75 / 0.85 / 0.95 / 1.05 / 1.7 | 5 | 0.80px | 0.56px |

The chosen scale plus `--labcairn-text-base` (`1rem`) gives six steps.

**The type scale shows the same pattern as the spacing scale.** A scale
fitted to the tree's twelve font sizes fits them better in-sample (SSE
0.0122 against 0.0363) and **generalises worse**: fitted on half the
sizes and scored on the other half, it loses to the shipped scale **132
times out of 200** (mean held-out SSE 0.243 against 0.018). The shipped
scale holds the natural values — `0.8rem`, `0.9rem`, `1rem` — and the
fitted one does not.

**Space — ten steps, from twenty-three lengths.** The stylesheet's
twenty-three distinct `rem` lengths for margin, padding and gap were
fitted to candidate scales the same way:

| candidate | steps | in-sample SSE | worst case | rms |
| --- | --- | --- | --- | --- |
| 0.25 base, 7 steps | 7 | 2.2400 | 8.00px | 1.64px |
| 0.25 base, 8 steps | 8 | 1.2400 | 8.00px | 1.64px |
| **the shipped scale** | **10** | **0.6337** | **4.00px** | **1.17px** |
| grid optimum (a search over a 2px grid) | 10 | 0.3213 | 4.00px | 0.83px |
| dynamic optimum (9 steps, from the values themselves) | 9 | 0.5300 | 4.00px | 1.07px |

**The grid optimum fits the tree better and was not chosen.** Its steps
are `2, 6, 8, 10, 12, 14, 20, 30, 40, 64` pixels — it does not contain
`0.25rem`, `1rem` or `2rem`, so a person reaching for a quarter-rem or a
whole-rem would find nothing on the scale and would write a value that is
not on it. The shipped scale is `2, 4, 6, 8, 12, 16, 24, 32, 40, 64`
pixels: a **2px grid** that contains every natural quarter-rem and
whole-rem value.

**And the held-out test says the shipped scale generalises better.** A
scale fitted to the tree's own lengths can be fitted to the noise in
them. So the script fits a scale on half the occurrences and scores the
other half, 200 times over random halves:

| | in-sample SSE | held-out SSE | halves won |
| --- | --- | --- | --- |
| shipped scale | 0.6337 | **0.3185** | **169 / 200** |
| fitted on half, scored on the other half | 0.4675 (fitted on all) | 2.4171 | 31 / 200 |

The fitted scale is better on the values it was fitted to and **six times
worse** on values it was not. That is the signature of a scale fitted to
the sample rather than to the space, and it is why the shipped scale is
the one that is in the tree.

> **A note on the measurement itself.** The first version of this script
> had a bug: it indexed an unsorted counter while tracing a sorted one,
> which made every fitted scale worse than a hand-chosen one and produced
> a held-out result that was an artefact of the bug. The bug was found
> because the held-out result contradicted the in-sample one by too much
> to be true, and the script was fixed before the numbers above were
> taken. The fixed script is at
> `E:/labcairn-local/tmp/design-measure/scale_picker.py`.
> Note: this path was removed in the owner-approved 2026-12-31 cleanup.

**Colour — six tokens kept, three added.** The six that existed keep
their **exact** values (`#1c1c1e`, `#fbfbfa`, `#5b5b60`, `#d8d8d4`,
`#ffffff`, `#8a4b12`), each with its light and dark pair. This is a
system, not a redesign: the product looks the same. Three semantic
colours were added — `--labcairn-ok`, `--labcairn-danger`,
`--labcairn-info` — and they are named for what they say rather than how
they look.

### 2.3 The component layer

Five components, each of which was **already** used by more than one view
and therefore already had a de-facto contract:

| component | class | used by |
| --- | --- | --- |
| button | `.button` | 12 files, 30 `<button>` elements |
| panel | `.panel` + 7 elements | 20 files |
| record | `.record` + 6 elements | 18 files |
| badge | `.record__flag` + 20 states | 10 files, 11 vocabularies |
| form | `.figure-form` | 5 files |

**The badge is the interesting one.** Ten views draw the same badge and
eleven vocabularies decide what it says. The component layer now names
the *states* once — grouped by what they mean (`--stale`, `--failed`,
`--blocked`, `--denied`, `--disputed`, `--withdrawn`, `--rejected`,
`--needs_evidence`, `--not_addressed`, `--conflicted`, `--unsupported`,
`--expired` are "something went wrong"; `--passed`, `--current`,
`--accepted`, `--verified_by_rule`, `--granted` are "it went through";
`--pending`, `--planned`, `--entered`, `--partly_accepted`,
`--partially_addressed` are "waiting"; `--addressed`, `--completed`,
`--consumed`, `--finished`, `--resolved` are "settled"). Which state a
particular thing is in stays the view's business.

The review desk's own badge (`.review-desk__flag`) was **not** merged into
the record badge: it is a different component with its own vocabulary
(`accepted`, `partly_accepted`, `rejected`, `pending`, `unplaced`, `open`,
`unreviewed`), and merging the two would have changed what the desk says.
It is now written from the same tokens, so the two look alike and mean
their own things.

---

## 3. The guard

One witness, `web/src/app/designSystem.test.ts`, holding five properties:

1. **No inline styles** — `style={{` appears nowhere in `web/src`.
2. **No raw colours** — every colour outside `styles/tokens.css` is a
   `var()` of a token. The token layer is the only exemption, and it is
   the only file exempt.
3. **Every class is registered** — every class token the markup can
   produce has a rule, and every rule in the stylesheet is produced by
   markup.
4. **Spacing is on the scale** — `padding`, `margin`, `gap` and their
   longhands take only the spacing scale's values.
5. **Type is on the scale** — `font-size` takes only the type scale's
   values.

Plus two more the guard found necessary while it was being written:

6. **Every token referred to is declared** — a `var(--labcairn-nothing)`
   is a failing test, not a silently-ignored declaration.

### 3.1 The guard was checked by mutation

**A guard that has never been seen to fail is not known to work.** Each
of the five properties was broken on purpose and the witness was watched
to go red:

| mutation | witness |
| --- | --- |
| `color: #ff0000` in a view stylesheet | **red** — "writes no colour as a literal" |
| `padding: 0.37rem` (off the scale) | **red** — "spaces only on the scale" |
| `font-size: 0.88rem` (off the scale) | **red** — "sizes type only on the scale" |
| `style={{ color: "red" }}` in a `.tsx` | **red** — "draws no style inline" |
| `className="record__detail never-styled-thing"` | **red** — "styles every class the markup produces" |

The witness also carries **its own positive controls** — a scanner that
finds nothing is a scanner that is off, and the tree has been burned by
that before (the witness ledger once reported "LOST -- none" over a tree
that had lost a witness). The last describe block asserts that the
scanner's patterns match samples that violate each property.

### 3.2 Two defects the guard found in the work itself

The guard was not only a check on the finished work; it found two things
while the work was being done:

- Two `color-mix()` calls sat outside the token layer
  (`stage-bar.css`, `delivery.css`). They became
  `--labcairn-wash-stage` and `--labcairn-wash-danger`.
- Three class names the markup produced had no rule:
  `.delivery`, `.review-desk` and `.review-desk__opinion`.

And it caught **three false positives of its own**, which were fixed in
the scanner rather than worked around: a variant literal inside an
interpolated expression (`'unknown'` in `record__flag--${x ?? 'unknown'}`)
is a *state*, not a class; a `.css` in an `@import` line is a file
extension, not a selector; and a colour literal in the token layer is
where a colour belongs.

---

## 4. What else changed, and why

### 4.1 One existing witness was changed

`web/src/app/motionStyles.test.ts` read `src/index.css` directly and
asserted that the `prefers-reduced-motion` media query and the
`[data-motion='reduced']` attribute rule cover the same selectors with the
same declarations. The split moved both rules into `styles/base.css`, and
the witness — reading only the manifest — reported that the product had
**no reduced-motion path at all**.

**The witness was changed, not the property.** The property is about the
stylesheet the browser reads, not about the file the rules happen to live
in, so the witness now reads the manifest and every stylesheet it
imports, in the manifest's order. It asserts exactly what it asserted
before, and it passes.

### 4.2 The twenty-five unstyled classes were styled

Each was styled in the view that owns it, with a comment saying that it
had been unstyled and what the class was for. Three of them carried
information the reader was missing:

- `workbench__banner--refusal` — a refusal was drawn exactly like an
  ordinary banner. It now carries the danger colour.
- `motion__state` — the state the reader had just chosen was drawn in
  the same muted grey as the label beside it.
- `delivery__quality-check--failed` — a failed quality check now says so
  in colour **and** in the word, never in colour alone.

### 4.3 The reduced-motion pair stayed together

The two reduced-motion rules are in `styles/base.css`, adjacent and
identical, because `motionStyles.test.ts` asserts that they stay the same
and because a rule whose twin is in another file is a rule whose twin
will drift.

### 4.4 What did not change

- **No view's function or information structure.** The DOM of a view
  changed only where a class had to be attached to a component. **No
  `.tsx` file under `web/src/views/` is in the diff at all** — the only
  `.tsx` changed is the witness itself.
- **No colour changed.** The six existing tokens keep their exact values.
- **No remote asset was added.** The font stack is still the system's own.
- **The twelve Python-side CSS selectors still match.** `tests/test_workbench_real_browser.py`
  depends on `h1.workbench__title`, `.workbench__goal`, `section.panel`,
  `li.record`, `.record__flag`, `.record__name`, `.version__form` and
  `p.panel__status, p.panel__error`. All eight are still defined, and
  the browser tests that use them pass.

---

## 5. What was measured, and what it says

### 5.1 The web suite

```
Test Files  31 passed (31)
     Tests  291 passed (291)
```

Before: 30 files, 280 tests. The new file is the guard; its 11 tests are
the ones above.

`pnpm typecheck`, `pnpm lint` and `pnpm format:check` pass, and
`pnpm build` produces a bundle.

### 5.2 The real browser

The Python browser test was run against the built workbench with Edge,
because it is the one test in the repository that reads the CSS a browser
actually gets.

**Nine of eleven pass.** The two that fail — `test_the_page_makes_every_read_the_workbench_declares`
and `test_the_events_panel_says_the_stream_was_refused_on_a_service_that_has_none`
— **fail identically on the untouched `origin/main`**. The second one's
failure is that the service's `/events/stream` answers 200 where the
witness expects a 403; that is a statement about the service, not about
the stylesheet. **This work introduces no browser regression**, and the
pre-existing failure is not this work's to fix.

### 5.3 The bundle

The built CSS grew from 12.80 kB to 23.46 kB (gzip 2.76 kB → 3.83 kB).
The growth is the nine new tokens, the token *names* that replace the raw
values they stood for, and the twenty-five classes that now have rules.
A CSS bundle that names its colours is larger than one that repeats them,
and the difference is 1.1 kB gzipped.

---

## 6. The merge

`web/src/index.css` and five other files are **PR #228's**. That PR was
**open and blocked** when this work started, and it changes
`web/src/index.css` by **+11 lines** (one rule,
`.delivery__preview--refused`).

This work therefore:

- starts from `origin/main` (`7a18a95a`), not from the PR's branch;
- does not touch `web/src/test/fakeApi.ts`,
  `web/src/test/fakeApiSwitches.test.ts`,
  `web/src/views/DeliveryCenterView.tsx`,
  `web/src/views/DeliveryCenterView.test.tsx` or
  `web/src/views/deliveryCenterClient.ts`;
- **keeps** `.delivery__preview--refused` — the rule is in
  `styles/views/delivery.css` in this branch, so when PR #228 lands its
  rule is already where it belongs.

**When PR #228 merges**, the conflict is one file: `web/src/index.css`.
PR #228 adds eleven lines to a 924-line file; this branch replaces that
file with a 42-line manifest. The resolution is to take this branch's
manifest and PR #228's `.delivery__preview--refused` rule — which is
already in `styles/views/delivery.css` here, so the resolution is to take
this branch's version of both and drop PR #228's copy of the rule.

**The merge was simulated, and the simulation found a defect.** Merging
`origin/docs/purge-request-remeasured` into this branch produces
**exactly one** conflict — `web/src/index.css` — and resolving it by
taking this branch's manifest would have **dropped**
`.delivery__preview--refused`: PR #228 adds that rule to `index.css` and
its markup uses the class, so the class would have been left with no rule
at all. The rule was therefore copied into
`styles/views/delivery.css` before the merge was abandoned, and the
merged tree was verified green: **32 files, 299 tests** pass with PR
#228 in it, and `pnpm typecheck`, `pnpm lint` and `pnpm format:check`
pass.

**Nothing has been pushed and no pull request has been opened.** That is
the owner's decision, and the local run is the evidence until a runner
says otherwise.

---

## 7. What a reviewer should check

1. **The scales.** The ten spacing steps and six type steps are the
   measured consolidation; §2.2 gives the candidates that were compared.
   A reviewer who disagrees with a step can see what it costs.
2. **The layer boundary.** `styles/components.css` holds the classes
   more than one view uses; `styles/views/` holds the rest. The guard
   checks that a class used by two views is a component, but it does not
   check that a component is *worth* being one.
3. **The twenty-five new rules.** Each is in the view that owns it, with
   a comment saying it had been unstyled. The three that carry
   information — `workbench__banner--refusal`, `motion__state`,
   `delivery__quality-check--failed` — change what a reader sees, and
   the other twenty-two only give shape to markup that had none.
4. **The badge's state vocabulary.** The states the component layer names
   are the states the product's contracts produce. A state nobody has
   drawn yet is a state the system can name — and one nobody has styled
   is a state that will draw as the muted default.
