# Connected strip verification supplement: computed display in the refusal arm and a screen readback

**Date:** 2026-12-14.
**Type:** a dated acceptance supplement. Every number below was measured on
this machine on 2026-12-14 with the command beside it.
**Tree:** branch `claude/unruffled-newton-c8217a`, rebased over `36bf9abd`
(current `origin/main` after the strip fix landed as #305).
**Status:** measured locally. No CI run was started by this card. It changes
one shell rehearsal and adds this record; the product code and the other strip
witnesses landed with #305 and are not changed here.

## 1. What is already on main

The 2026-12-14 finding in `docs/acceptance/real-window-2026-12-14.md` §4 is
fixed by #305. Its fix note is §9 of that same record: `renderStrip()` now
writes `display:none` when the product strip is hidden and `display:flex` when
it is shown, while the dev strip stays visible while connected. The shared
CDP reader, `rehearse-loop.mjs`, `rehearse-dev-vite.mjs` and the preload unit
witness already assert computed display on main. This supplement does not
restate that work as new.

## 2. The added witness

`rehearse-lifecycle.mjs`'s refusal arm reads the strip on the `about:blank`
diagnostic page after a failed service start. It already asserted the
machine-readable `hidden` property; it now also asserts the computed
`display` is not `"none"`, so the visible diagnostic cannot be defeated by an
inline declaration the way the connected chip was.

```
assert.equal(state.stripHidden, false, 'the refusal strip is not marked visible')
assert.notEqual(state.stripDisplay, 'none', ...)
```

This is the fourth rehearsal that reads the strip; the other three were
updated by #305.

## 3. What was measured

Commands ran from `shell/` with the installed Electron and the worktree's
prebuilt web bundle linked into the worktree (the worktree itself has no
`web/dist` or `web/node_modules`):

```
shell$ pnpm test
  exit 0; 205 tests, 0 failed (40.7 s)

shell$ node scripts/rehearse-lifecycle.mjs
  exit 0; 3 arms held (refusal, crash, second-instance)

shell$ node scripts/rehearse-loop.mjs
  exit 0; connected: hidden=true, display="none", label=<the connected label>;
  disconnected: hidden=false, display="flex", label=<the stopped label>

shell$ node scripts/rehearse-dev-vite.mjs
  exit 0; dev connected: hidden=false, display="flex";
  dev disconnected: display="flex"; packaged-shaped connected:
  hidden=true, display="none"

shell$ node scripts/rehearse-live-guard.mjs
  exit 0; connected: hidden=true, display="none";
  refusal verdict still printed and displayed
```

All five rehearsals and the shell suite were run against the fixed product
code now on main. The Chinese UI strings are paraphrased here so this file
holds no Han character.

## 4. Mutation check

During this card's earlier, pre-#305 measurement, restoring the old
unconditional inline `display:flex` in `renderStrip()` reddened the new unit
witness:

```
shell$ node --test test/preload-mount.test.mjs
  fail: connected product computed display was "flex", expected "none"
```

The fixed file was restored before the final runs above. The equivalent
witness now lives on main in `shell/test/preload-mount.test.mjs`; the result
is recorded here as the reason the computed-style assertions are the ones
that pin this property.

## 5. Screenshot

A product-shaped shell was launched with the fixed `src/preload.cjs` and the
project's prebuilt web bundle. The connected state was read over CDP as
`{"hidden":true,"display":"none","label":<the connected label>}` and the
window was captured via `Page.captureScreenshot`. The PNG was then read back
as an image: it shows the sign-in screen with no status chip in the
bottom-left corner, which is where the earlier card's screenshots showed the
visible chip.

| file | what it shows |
|---|---|
| `E:/labcairn-local/acceptance-shots-20261214/04-connected-strip-hidden.png` | the product-shaped connected window: no chip at the bottom left |

The screenshot is external evidence, not a tracked file; the repository stays
free of generated images.

## 6. What this supplement does not claim

It does not re-run the packaged installer or the Python suite; the shell
rehearsals are not in the Python shard costs. It does not change the dev
strip's design, the Chinese interface strings, or the finding's original
record. No `web/src` file changed.
