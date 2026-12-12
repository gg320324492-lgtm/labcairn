# The top bar's last button is the light/dark switch — acceptance record, 2026-12-13

**Tree:** `main` at `6110a9b5`; branch `claude/theme-toggle-20261213`. Local
evidence only; the record is written before the pull request.

On 2026-12-13 the owner reported that the top bar's last button and the home
rail's 设置 row both open the settings popover, and that the top bar's button
reads as a light/dark control. The cause is an icon/behaviour mismatch, not a
wiring defect: the button was the settings entry (ui-spec §3.1), drawn with a
cog whose circle-and-rays shape reads as a sun. The owner's decision: **the
top bar's last button becomes the light/dark switch, and settings stay on the
home rail's bottom-left row.**

## What changed

- `web/src/app/TopBar.tsx` — the settings button is replaced by a theme
  toggle. It reads `useThemeState()`; the icon is the sun while the page is
  dark and a moon while it is light; a press calls
  `setChoice(theme === 'dark' ? 'light' : 'dark')`, the same stored
  preference the settings popover's 主题 row writes. The `settingsOpen` and
  `onToggleSettings` props are gone; the accessible name is 主题
  (`TEXT.settings.theme.label`).
- `web/src/app/Workbench.tsx` — the two props stop being passed. The settings
  popover and its state stay, opened by the home rail's row.
- `docs/design/ui-spec-2026-12-05.md` — §3.1 now says the bar's two buttons
  are 记录 and a theme toggle, and that the settings popover opens from the
  home rail; the migration table's 设置 row and the 设置 paragraph say the
  same, and the sketch's gear glyph becomes ◐.
- `docs/THREAT-MODEL.md` and the ui-spec's Workbench anchors — the two
  Workbench citations moved (383 → 377, 461 → 455) and the workbench test
  citation moved (53 → 43) because lines were removed; each was repaired
  from the witness's own reading.

## What this decides

Settings is now reachable from the home rail's bottom-left row only. The rail
is drawn on the home screen; the workbench screens do not draw it, so the
settings popover is not reachable from those screens. This is the owner's
decision of 2026-12-13, recorded so the narrowing is not silent; adding an
entry to the other screens would be a new decision. The popover itself is
unchanged, including its 主题 row (跟随系统 / 浅色 / 深色).

## Witnesses

- `web/src/app/TopBar.test.tsx` — the bar's last control flips
  `document.documentElement.dataset.theme` between the two schemes, and the
  settings popover opens from the home rail's row and closes on Escape.
- `web/src/app/workbench.test.tsx` — the one-overlay-at-a-time tests open
  settings from the home rail's row.
- The HomeRail and SettingsPopover tests are unchanged.

## Commands and exit statuses

| command | exit | result |
|---|---:|---|
| `pnpm --dir web test` | 0 | 65 files, 705 tests, all pass |
| `pnpm --dir web typecheck` | 0 | clean |
| `pnpm --dir web lint` | 0 | clean (12 pre-existing fast-refresh warnings) |
| `pnpm --dir web format:check` | 0 | clean |
| `pnpm --dir web build` | 0 | built; THIRD-PARTY-NOTICES in order |
| `pytest tests/test_status_consistency.py tests/test_chinese_totals_pin.py tests/test_no_reference_leakage.py` | 0 | 1012 passed |

## What was not verified

- No packaged build and no real Electron window were run for this change; the
  toggle is a web control and its measurement is the suite.
- No screenshots of the toggle were taken; the two schemes are exercised by
  the test that flips the attribute.
