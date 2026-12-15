# The home workbench, landed: the ChatGPT direction, and what it changed

**Written:** 2026-12-13.
**For:** the owner, and the window that reviews the work.
**Scope:** the home screen (`#/`) and the palette every surface is drawn in.
No route changed, no service route changed, no view's function changed.
**Owner's decision it carries:** the ChatGPT design handoff's direction is
chosen over the blue-pencil editorial direction, recorded in
`docs/acceptance/owner-decisions-2026-12-13.md` ("The home workbench's
design"). This document is the landing of that direction in the tree.
**Read in full, and weighed, before writing this:**
`docs/design/home-workbench-2026-12-10.md` on `claude/quirky-shtern-79e125`
(the screen's specification) and `docs/design/ui-redesign-2026-12-09.md` on
the same branch (the blue-pencil visual language). Both were read from the
branch with `git show claude/quirky-shtern-79e125:docs/design/...`; neither
is in the tree, so neither is linked from here, and only the parts this
record needs are carried forward.
**Companions:** [`docs/design/ui-spec-2026-12-05.md`](ui-spec-2026-12-05.md)
(the living interface specification, updated the same day);
[`docs/acceptance/home-workbench-frontend-2026-12-13.md`](../acceptance/home-workbench-frontend-2026-12-13.md)
(what was measured, and what was not).

---

## 0. What this document decides

1. **The screen's shape** is the 2026-12-10 specification's, unchanged: a
   sidebar of projects, styles and conversations, a main column with a
   greeting, a composer, quick prompts and the project cards. That
   specification was written in the blue-pencil language and describes the
   same layout; the layout survives the direction's change.
2. **The palette is the ChatGPT handoff's.** The handoff's values are in
   §3, with the measurements that deepened four text colours.
3. **The palette is the whole product's, not the home's.** The home sits on
   the same token layer as every other surface, and the owner chose the
   direction for the product's surfaces. A home drawn in one palette and a
   review desk in another would be two products in one window.
4. **The front end is all that is wired here.** The backend the 2026-12-10
   record describes (`GET /projects/cards`, `GET /agent/configuration`, the
   four `/conversations` routes) already exists; this work changed no route
   and no Python.

## 1. What the two documents conflict on, and which reading was taken

The two design readings agree on the screen's structure — sidebar, greeting,
composer, prompts, cards — and disagree on the visual language:

| | blue pencil (2026-12-09) | ChatGPT handoff (2026-12-09) |
|---|---|---|
| ground | warm desk `#f1efe9`, warm sheet `#fffefa` | cool canvas `#F4F6FA`, white sheet |
| accent | one pencil `#2a55c4` | indigo `#5264D8` |
| type | serif reading face beside a sans UI | system sans throughout the UI |
| card radius | 10px, 1px line, small shadow | 14px, 1px line, one soft shadow |
| status | word + glyph + tone | word + chip, coloured tone |

**The owner chose the handoff's direction on 2026-12-13.** This tree took
the handoff's palette; the blue-pencil palette is gone from the token layer,
not carried beside it. The blue-pencil document remains on its branch as
the reading it was, and is not a second palette to look for.

**Where the handoff and the product disagree, the product wins.** The
handoff's screens draw a top bar with a connection chip, a service address
and a raw session verdict; the product's top bar has none of them (it was
corrected on 2026-12-12, PR #284), and the handoff's own text says those
should read as "本地运行" and human sentences. The tree keeps the corrected
bar. The handoff's `manuscripts.png` screen is not the home and is not
this card.

## 2. The screen

The layout is the 2026-12-10 specification's §2, and the tree draws it:

```
+------------+-------------------------------------------------------------+
| sidebar    |  greeting: 你好。今天写哪一篇？                              |
| 15rem      |  +-------------------------------------------------------+  |
|            |  | composer: the agent, about the frame's project        |  |
| [new]      |  | context chip · style · model · send                   |  |
| PROJECTS   |  | the line that says what the conversation is           |  |
| CONVERSA-  |  +-------------------------------------------------------+  |
| TIONS      |  quick prompts: three sentences                            |
| STYLES     |  your projects                               [filter]       |
|            |  a card per project; or, when there are none, the          |
| learning   |  empty state with its one way in                          |
| settings   |                                                            |
+------------+-------------------------------------------------------------+
```

**What changed in the tree on 2026-12-13**, each measured against the
screenshots taken the same day (§4 of the acceptance record):

- **The greeting and the prompts are the prototype's words.** The greeting
  was 你好。 and is now 你好。今天写哪一篇？; the three prompts are the
  prototype's (总结这篇的批注 · 还有哪些意见没处理 · 帮我起草第 8 段的改写).
  They are the sentences a reader starts a question from, and the
  prototype's are the ones the design review read.
- **The empty workspace has its own state.** A workspace with no paper
  project draws a sheet: the file mark, 这个工作区还没有论文项目。, the
  sentence that says what would make one, and 导入第一篇文稿, which opens the
  import screen. Before this, an empty workspace and a filter that hid every
  card drew the same sentence; they are different facts and now draw
  differently (witnessed in `app/HomeProjects.test.tsx`).

**What did not change, on purpose.** The rail, the composer, the cards and
their reads are the tree's, from the 2026-12-11 and 2026-12-12 landings:
the rail's projects come from `GET /projects/cards`, its conversations from
`GET /conversations` narrowed to the frame's project; the composer's model
chip reads the registry; the cards' counts are the service's own. The home
still draws inside the revision frame's top bar, because every address
except `#/learning` does, and moving it out is a routing change that is not
this card's.

## 3. The palette

### 3.1 The roles

Declared once per scheme in `web/src/styles/tokens.css`, light first, and
the dark scheme twice — under the media query and under the page's
`data-theme` — because a media query cannot be lifted out
(`app/themeStyles.test.ts` holds the two identical). The `--accounts-*`
names, which the signed-out sheets, the home's rail and the skills surfaces
draw against, carry the same values: the home and the sheets are one
surface.

| role | light | dark |
|---|---|---|
| canvas | `#f4f6fa` | `#101722` |
| surface (a sheet) | `#ffffff` | `#182230` |
| fill (an inset) | `#f8f9fc` | `#1e2a3a` |
| fill-2 (an inset under a pointer) | `#eef0f5` | `#253244` |
| line | `#e3e8f0` | `#2a394d` |
| line-2 | `#d4dce8` | `#34445a` |
| ink | `#172238` | `#edf2fb` |
| ink-2 | `#3e4b63` | `#c7d1e0` |
| ink-3 | `#5f6d84` | `#9aa9bc` |
| accent | `#5264d8` | `#8b9aff` |
| accent-ink | `#4453c4` | `#a9b4ff` |
| accent-wash | `#eef0ff` | `#293354` |
| accent-line | `#c3cbf6` | `#3d4a78` |
| on-accent | `#ffffff` | `#101722` |
| ok | `#1e7654` | `#70c79a` |
| warn | `#8f5a0e` | `#e0b36c` |
| danger | `#b8444b` | `#f08b92` |
| control (a pressable edge) | `#7a869b` | `#6f7c92` |

The washes and lines beside each status hue follow it (ok-wash `#e4f4ec` /
`#173226`, warn-wash `#fbf0de` / `#332716`, danger-wash `#fbe9ea` /
`#3a1d22`), so a chip is a family rather than a colour.

### 3.2 What was measured, and the four colours that were deepened

The handoff's values were measured with the WCAG contrast formula against
every ground a text colour is drawn on (canvas, surface, fill, fill-2), and
against the wash a status chip is drawn on. **Four of the handoff's light
values did not reach 4.5:1** on at least one of those grounds, so each was
deepened along its own hue to the first value that does:

| role | handoff | this tree | lowest contrast, this tree |
|---|---|---|---|
| muted | `#718097` | `#5f6d84` | 4.60:1 (on fill-2) |
| ok | `#23845F` | `#1e7654` | 4.88:1 (on fill-2), 4.89:1 (on its wash) |
| warn | `#B97B28` | `#8f5a0e` | 4.69:1 (on fill-2), 5.12:1 (on its wash) |
| danger | `#C6535A` | `#b8444b` | 4.64:1 (on fill-2), 4.52:1 (on its wash) |

Every other light role reaches 4.5:1 on every ground it is drawn on, and so
does every dark role (the lowest dark reading is 5.04:1). White on the light
accent is 5.03:1; the dark ground on the dark accent is 6.99:1, so the dark
accent's label is the canvas ink and not white.

**The measurement is a script, not a reading.** The numbers above come from
the WCAG relative-luminance formula applied to the values in §3.1; the
acceptance record says how the script was run and which grounds it covered.

### 3.3 What the token names mean now

Every token kept its name. A stylesheet written against `--labcairn-ink` or
`--accounts-surface` draws in the new palette without being edited, which
is why this change touched `tokens.css` and two witnesses and no view's
stylesheet. The six legacy names (`--labcairn-fg`, `-bg`, `-muted`,
`-rule`, `-panel`, `-info`) took the values of the roles they stand for.

## 4. What watches this

- `web/src/accounts/designTokens.test.ts` holds every `--accounts-*` value
  to the table in §3.1, in both schemes and in both places the dark scheme
  is stated.
- `web/src/app/themeStyles.test.ts` holds the dark scheme's canvas to
  `#101722` and the two dark blocks identical.
- `web/src/app/designSystem.test.ts` holds the rules it always held: no
  inline styles, no literal colour outside the token layer, spacing and type
  on the scale.
- `web/src/app/HomeProjects.test.tsx` holds the empty state: drawn for an
  empty list with its one way in, not drawn for a filter that hid every
  card, and not drawn in place of a failed read's message.
- `web/src/app/strings.test.ts` and the Han accounting hold the words.

## 5. What this document does not decide

- ~~It does not move the home out of the revision frame's top bar. That is a
  routing change with its own witnesses, and the 2026-12-10 specification's
  §2 frame note still stands as the target.~~ **Done on 2026-12-14, on the
  owner's request.** `#/` is now a screen of its own in `SCREENS` and
  `SCREEN_HASHES`, and `Workbench.tsx` draws it in its own frame — the
  sidebar and the work area, no top bar, no six-phase rail, no record sheet.
  The revision frame keeps the screens a project is entered into, and
  `#/manuscripts` still draws the home's body under it for the top bar's
  manuscript switcher. The witnesses are `web/src/app/homeFrame.test.tsx`
  (the pair: the home has no bar, the review desk still has one) and the
  first-launch fallback in `router.test.tsx`; ui-spec §3 and §4.5 carry the
  frame as it now is.
- It does not decide a serif reading face. The handoff's UI is sans
  throughout; the manuscript body's serif treatment is the review desk's
  question and is not touched here.
- It does not wire any backend. The conversation's turns are recorded and
  the reply is deferred, exactly as the 2026-12-10 backend record says.
  **Answered on 2026-12-14.** The reply is no longer deferred: the backend
  card records the turn and answers it through the registry and the gates
  (PR #308 -> `51abb4cc`,
  `docs/acceptance/home-conversation-reply-backend-2026-12-14.md`), and the
  composer draws the answer and a refused turn's reason (PR #312 ->
  `89c5a6c9`,
  `docs/acceptance/home-conversation-reply-frontend-2026-12-14.md`). The
  sentence above is kept as the design's own scope statement.
