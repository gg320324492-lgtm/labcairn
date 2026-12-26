# Product polish: motion, the top bar, and the header's address — 2026-12-12

> **Amended 2026-12-13 — the web surfaces are photographed.** The
> screenshots item in "What was not verified" is answered for the web
> surfaces by an addendum at the end; the native menu bar and the status
> strip remain uncaptured, as the record says.

Worktree `gracious-lamport-d30231`, branch `claude/gracious-lamport-d30231`, based on
`e759f056`. Not pushed; no pull request; no CI. Every command below was run
locally on this machine.

The owner reviewed the packaged app on 2026-12-12 and named three
product-polish problems:

1. the interaction has almost no motion — screens, buttons and overlays
   appear and disappear with no designed transitions;
2. the top of the window shows the default Electron menu bar
   (文件 / 编辑 / 视图 / 窗口 / 帮助), which reads as an engineering build;
3. the top of the window prints `本地服务：http://127.0.0.1:…` with 已连接,
   which a delivered product must not show.

This record says what was changed for each, what witnesses hold the change,
what was measured and with which commands, and what was not verified.

## 1. The motion system

### 1.1 The tokens (`web/src/styles/tokens.css`)

The scale the ui-spec §6.3 names was already half-declared and one-third
used. This pass made it the whole story:

| Token | Value | Used for |
|---|---|---|
| `--labcairn-duration-1` | 120ms | direct feedback: press, hover, a chip, a tab |
| `--labcairn-duration-2` | 220ms | overlays: popover, switcher list, notice; a list row's rise |
| `--labcairn-duration-3` | 280ms | a change of screen; the record sheet's entry |
| `--labcairn-ease` | cubic-bezier(0.2, 0.7, 0.2, 1) | settling: colour changes, the screen |
| `--labcairn-ease-out` | cubic-bezier(0.16, 1, 0.3, 1) | entries: leaves fast, arrives slowly |
| `--labcairn-ease-in` | cubic-bezier(0.4, 0, 1, 1) | exits: gathers before it leaves |
| `--labcairn-press` | 0.97 | how far a pressed control settles |
| `--labcairn-rise` | 8px | how far an entry travels (the design's eight pixels) |

Two things were removed rather than kept:

- `--labcairn-duration: 240ms` and `--labcairn-easing: ease` — the old pair
  that `components.css`'s button used while the desktop frame used the
  scale. One motion vocabulary now, not two.
- `--labcairn-spring` — the old overshoot curve. The ui-spec gives the
  spring to two things (the phase dot growing in, the opinion's number
  popping) that this pass did not touch, and a spring whose users are all
  gone is a token that promises a bounce nothing makes. The paper language
  is quiet; nothing here bounces.

The ui-spec's duration-3 says 360ms for "a progress bar, the connector, the
sheet". This pass sets `--labcairn-duration-3` to **280ms**: it is now the
screen-change and sheet-entry duration, and a screen that takes 360ms to
arrive is a slideshow, not a change of place. The progress bar and the
phase rail's connector were not rebuilt here — they keep their own
animations (`delivery.css`'s `apply-progress`, the rail's own rules) and
their own durations, which the two path rules in `base.css` still collapse
under reduced motion. The spec's table is the design's; the token's value
is the product's reading of it for the one motion the product now has at
that tier. If the connector is rebuilt on the scale, the table and the
token should be reconciled then.

### 1.2 The motion layer (`web/src/styles/motion.css`, new)

A fifth stylesheet layer, between components and views. The manifest
(`index.css`) reads it there, and each rule names the motion it holds:

- **The screen** — `.workbench__screen`, a wrapper `Workbench.tsx` draws
  around the screen element with `key={screen}`. When the hash moves, React
  draws a new element and the browser replays `screen-in`: eight pixels up
  and a fade, over `duration-3`, `--labcairn-ease`. It is a change of
  drawing, not a slide show.
- **The overlays** — the sheet (`duration-3` in, `duration-2` out, along
  the x axis), the settings popover (`duration-2`, from above with a 0.98
  scale), and the switcher's list (`duration-2`, dropping from the name).
  The keyframes moved here from `frame.css`, so every overlay's motion is
  stated once.
- **The controls** — `.button`, `.top-bar__button`, `.switcher__button`,
  `.switcher__item`, `.sheet__tab`, `.skills-chip` carry one transition
  rule (colour plus the press's travel, all at `duration-1`), and the
  pressed state settles at `scale(0.97)`. A hover changes colour and
  nothing else. Links transition their colour and their underline.
- **The lists** — `.stagger` on a list plays `row-in` (the same eight-pixel
  rise) on its children, 45ms apart, up to the eighth member. The delays
  are `:nth-child` rules in the stylesheet, so the markup carries no
  numbers. Applied to the home screen's project grid; the rule is opt-in,
  and no other list took it.
- **Loading** — `.panel__pending` and `.home-projects__hint` (the two
  "正在读取…" states the frame draws) now show a small breathing line of
  the page's own ink beside the words. Under reduced motion the breath is
  gone and the line is steady — a state that read as "in flight" by moving
  reads as "in flight" by being there.

No motion library was added: the existing CSS custom-property vocabulary
expresses all of this, and a library would be a dependency for motion the
product does not have.

### 1.3 The reduced arm (`web/src/styles/base.css`)

The two paths to reduced motion — the `prefers-reduced-motion` media query
and the `[data-motion='reduced']` attribute rule — were rewritten from the
longhand `animation-duration: 0s` form to `animation: none` /
`transition: none`. The longhand form left a hole: a rule that declares the
`animation` **shorthand** (every rule in `motion.css` does) sets its own
duration in the same cascade layer, and the longhand override in an earlier
layer could lose to it. `animation: none` cannot lose. The two rules stay
identical to each other, which is what `app/motionStyles.test.ts` watches.

### 1.4 The exit (`web/src/app/useExit.ts`, new)

React unmounts a conditional overlay the frame its condition goes false,
so an exit needs the component to hold the node. `useOverlayPresence(open,
animateExit)` returns `{ shown, leaving }`: the overlay stays mounted for
220ms after the close with `data-leaving='true'` on it, and the stylesheet
plays the reverse motion. The frame wires it for the record sheet and the
settings popover (`Workbench.tsx`), passing `animateExit: false` for the
other overlay while one is open — the frame's one-overlay rule must not
grow a two-panel frame during the exit.

The state transition happens **during the render** (the adjust-when-a-prop-
changes pattern), not in an effect: the first paint after the close is
already the leaving frame. Only the removal timer is an effect. The lint
rule `react-hooks/set-state-in-effect` was what forced the shape, and the
shape is the better one.

`RecordSheet` and `SettingsPopover` take a `leaving?: boolean` prop and put
it on their roots as `data-leaving`; they change nothing else about what
they draw. Focus handling is untouched: the sheet still returns focus to
the record button when it unmounts — which is now one exit later with
motion on, at once with motion off.

### 1.5 The page applies its own preference (`motionState.ts`)

`startMotionSync()` is called from `main.tsx` beside `startThemeSync()`:
it reads the stored choice and the system's ask and writes `data-motion`
on the document root before the first paint, and re-writes it when either
changes. Before this, the attribute was written only while
`MotionPreference` (the settings popover's control) was mounted — a reader
who never opened the popover would have had no `data-motion` at all, and
every motion would have played for a reader whose system asked for none.
The popover's control still writes the same attribute through the same
`applyMotionState`, and the sync guards against re-writing the value it
already holds so its own MutationObserver cannot report it back to itself.

### 1.6 What was not done

- The phase rail's connector fill and the decision column's staged arrival
  (ui-spec §6.2 rows 2–3) are not rebuilt; the desk's opinions were not
  touched beyond the shared control rules.
- The overlays have no backdrop dim; the design does not draw one.
- The `SkillSheet` and `DistilDialog` overlays keep their own entry
  behaviour; only the sheet, the popover and the switcher list got the
  designed exit.

## 2. The top bar is a product bar

### 2.1 The menu (`shell/src/menu.mjs`, rewritten)

The five-menu Windows scaffold (文件 / 编辑 / 视图 / 窗口 / 帮助, 16 items)
is replaced by a three-menu product bar:

- **LabCairn** — 关于 LabCairn (F1), 退出 (Ctrl+Q);
- **视图** — 重新加载 (Ctrl+R), zoom (Ctrl+0 / Ctrl+= / Ctrl+-), 全屏 (F11);
- **窗口** — 最小化 (Ctrl+M), 关闭窗口 (Ctrl+W).

The 编辑 menu is gone on purpose: cut, copy, paste, undo and redo are
Chromium's own accelerators and work without menu items, so the five
entries were scaffold a reader never needs. 关闭窗口 moved from 文件 to
窗口, where a window command belongs.

**Developer tools are a development-build item.** `buildMenuTemplate`
takes `dev`, and 强制重新加载 (Ctrl+Shift+R) and 开发者工具
(Ctrl+Shift+I) exist only when it is true. `main.mjs` passes `state.dev`
(the same switch that decides the page URL), so a packaged build never
offers the inspector. `menu.test.mjs` asserts both halves: the release
template declares no dev accelerator and draws no `toggleDevTools` item,
and the dev template declares both.

`window.mjs`'s close/minimise/maximise are the OS frame's own — untouched,
and the window stays usable.

### 2.2 The status strip (`shell/src/preload.cjs`)

The strip that printed the address is rebuilt around the owner's rule —
a delivered product does not print its local URL:

- **A product build shows the product-level state only**: 正在启动服务…,
  已连接, 服务已停止, 服务未能启动 — one short word each, and the one
  sentence a reader can act on when the service is gone. The main process
  still sends the address as the status detail; the product strip drops
  it (`detail.hidden = true`).
- **A connected product shows no strip at all.** Once the service is up
  the workbench's own top bar says the state; a second bar over the window
  is the scaffold the owner asked to be removed. The strip shows while the
  page is starting and stays for `failed` / `disconnected` — the two
  states a reader must be told about. In dev the strip is always shown.
- **The guard verdict is a dev-build span.** 会话守卫：… is hidden in a
  product build. The machine-readable state stays: `data-shell-status`,
  `data-shell-guard` and the new `data-shell-dev` are unchanged in shape,
  so the rehearsals read the state, not a sentence.
- **The product styling is the paper's, not the debug band's.** In a
  product build the strip is a small quiet bar at the bottom-left (the
  paper surface's inks, hard-coded here because the preload runs before
  any stylesheet and cannot read the page's tokens); in dev it stays the
  dark full-width engineering band at the top.

The address was the only place it leaked: `grep -rn '127.0.0.1' web/src
shell/src` finds it in `main.mjs`'s detail (now dev-only in display), the
preload's own test fixtures, and `web/src/test/fakeApi.ts`'s fake
host — test data, not UI.

### 2.3 The bridge gains one boolean (`shell/src/preload.cjs`)

`window.labcairnShell` exposes `dev: () => currentDev` — whether this is
the development build — so a future page-side need for the distinction has
a surface that carries no URL. The enumeration witnesses
(`preload-mount.test.mjs`, `native-surface.test.mjs`) were updated to the
four-name surface, and `dev` is asserted to be a boolean.

`main.mjs`'s `sendStatus('connected', 本地服务：…)` line is unchanged — the
detail still travels, and the preload decides who may see it. The log line
on stdout is unchanged too, so the rehearsals and the diagnostic record
keep their evidence.

## 3. Witnesses

### New files

| File | What it holds |
|---|---|
| `web/src/app/TopBar.test.tsx` | the drawn page prints no address, no port, no 本地服务, no 已连接 in the bar; the switcher, the sheet and the popover still work from it; the bridge surface is `status` / `guard` / `dev` with no URL |
| `web/src/app/useExit.test.ts` | the exit holds the overlay for 220ms marked leaving; re-opening cancels the removal; **motion reduced removes it on the same render** |
| (new cases in) `web/src/app/motionState.test.ts` | `startMotionSync()` writes the attribute at start from the stored choice, and an absent choice reads as full motion |

### Changed witnesses

- `shell/test/menu.test.mjs` — the bar is LabCairn / 视图 / 窗口 and no
  editing scaffold; 文件 / 编辑 / 帮助 / 剪切 / 粘贴 are asserted absent;
  the desktop-user shortcuts (Ctrl+Q, Ctrl+R, F1, Ctrl+W) are declared and
  unique; the dev-only pair is in the dev template and not the release one.
- `shell/test/preload-mount.test.mjs` — the connected label is now
  已连接 (the LabCairn — prefix went with the debug band); four new cases
  hold the product/dev split: a product build prints no address and no
  guard verdict, a connected product shows no strip, a stopped service says
  so in one quiet bar, a dev build keeps the address and the guard and
  says so (`data-shell-dev='true'`).
- `shell/test/native-surface.test.mjs` — the surface enumeration gained
  `dev`, still all-nullary, with the import action last.
- `tests/test_no_reference_leakage.py`, `tests/test_chinese_totals_pin.py`,
  `tests/cjk_run_classes.json` — re-pinned for the four shell files whose
  Chinese moved (menu.mjs 58→54, preload.cjs 41→36, menu.test.mjs 10→24,
  preload-mount.test.mjs 25→45; the longest run of preload-mount.test.mjs
  went 4→5). Every run in the four files stays `product-vocabulary`. The
  measurement is from `scripts/cjk_ceilings.py` on this tree at this
  commit; the pins say the number and the re-measure command stands behind
  them.

## 4. Commands and exit statuses

All run in `web/` unless said otherwise; `pnpm` is 9.15.9.

| Command | Exit | Result |
|---|---|---|
| `pnpm install --frozen-lockfile --prefer-offline` (web, then shell) | 0 | fresh worktree trees |
| `pnpm typecheck` (`tsc -b --force`) | 0 | — |
| `pnpm lint` (`eslint .`) | 1 then 0 | one error in the first `useExit` shape (setState in effect), fixed by the render-time adjustment; now 0 errors, 12 pre-existing `react-refresh` warnings in unchanged files |
| `pnpm format:check` (`prettier --check .`) | 0 | after `prettier --write` on the touched files |
| `pnpm test` (`vitest run`) | 0 | **65 files, 699 tests, all pass** |
| `pnpm build` (`tsc -b && vite build && notices --check dist`) | 0 | built in 203ms; THIRD-PARTY-NOTICES in order |
| `pnpm test` (in `shell/`, `node --test test/*.test.mjs`) | 0 | all shell files pass, including the two updated enumerations and the four new strip cases |
| `E:/LabCairn/.venv/Scripts/python.exe -m pytest tests/test_chinese_totals_pin.py tests/test_no_reference_leakage.py` | 0 | 118 passed in 14.50s |

## 5. What was not verified

- **The window's real menu bar was not launched.** `shell/package.json`'s
  `start` runs Electron with a display; the witness for the menu is the
  template test, which is displayless by design. The menu's *shape* is
  measured; its *appearance* in the running window is not, on this pass.
- **No packaged build and no installer.** The card's scope is web/src and
  shell/; the installer measurement is the separate delivery-centre card.
  What a packaged run shows (no strip when connected, no dev items in the
  menu) is held by the template and preload witnesses, not by a launch.
- **Screenshots in both themes were not taken.** The task asked for them
  outside the repository; the headless-Edge path the side-session notes
  describe was not exercised here, so the record carries the DOM and
  computed-style witnesses instead. The motion is observable only as
  animation state; a still image would not carry it anyway.
- **The rehearsals were not run** (`shell/scripts/rehearse-loop.mjs` and
  friends launch real Electron windows). They read `data-shell-status` and
  the strip's label — the label text they match
  (`拒绝：服务未能启动`, the connected state) is preserved for the states
  they assert, but the connected-state label changed shape
  (LabCairn — 已连接 → 已连接, and the strip hides when connected), so a
  rehearsal that asserts the connected strip's *visibility* would need a
  look before the next packaged run. `rehearse-lifecycle.mjs` asserts the
  failed state, whose label keeps its wording.
- **The redesign prototype's exact easing numbers were not sampled** — the
  prototype (E:/labcairn-local/design-review-20261209/redesign/index.html)
  declares no transitions at all, so the easings here are the ui-spec's
  rule (quiet, no bounce) applied with standard curves, not measurements
  from a prototype.

## 6. The external-path ledger

No `E:/labcairn-local` path is newly named by a tracked file in this
change: the redesign prototype is named in this record only as prose, and
`docs/ci/external-paths.json` was not touched. If a later record quotes
the prototype path, add it to the ledger then
(`tests/test_external_path_references.py` is the witness that would redden).

## Addendum, 2026-12-13 — the web surfaces, photographed

The record's "What was not verified" said screenshots in both themes were
not taken. The web surfaces were photographed the next day from the build
of `main` at `6110a9b5` (the polish landed as #284), served by the local
service over the scratch workspace
`E:/labcairn-local/tmp/packaged-walk-20261212/ws` and signed in as the
scratch account, at a 1200 × 800 viewport scaled to fit the preview pane:

- **What was captured.** Three screenshots: the home/workbench in dark,
  the same screen in light (after writing `data-theme` on the document
  root; dark was the app's default), and the settings overlay in light.
- **Where they are.** `E:/labcairn-local/tmp/polish-shots/home-dark.jpg` —
  **that copy is not on disk** as of the 2026-12-26 external-path audit —
  `home-light.jpg` and `settings-light.jpg` — three 640 × 426 JPEGs outside
  the repository.
- **What they show.** The token palette in both themes (surfaces, ink, the
  project cards and style rows), the home grid and the composer, and the
  settings overlay's rows — theme, the motion preference, the bilingual
  captions, the registry and the vocabulary sheet.
- **What they do not show.** The window's native menu bar and the shell's
  status strip are Electron and preload surfaces and do not exist in a
  browser render, so their appearance in a real window remains unverified,
  as the record says. Motion is animation state and a still cannot carry
  it. Nothing here is a shot of the packaged app — those belong to the
  `packaged-ui-*` records.
- **Status.** Measured, local evidence only: captured on 2026-12-13 from
  the merged `main` build; no packaged build and no CI run are claimed for
  the capture. The external-path ledger gains the paths the addendum
  names.

## 7. A correction to section 6's ledger note

The paragraph above said no `E:/labcairn-local` path was newly named and
the ledger was not touched. That was true of the original change; this
addendum names the three screenshots, so `docs/ci/external-paths.json`
gains them and the sentence stands as the original change's own record.
