# Skills library wiring, 2026-12-10

The frontend wiring card for Phase 5.4. The backend sits on
`claude/elastic-kepler-be048e` at `c120ba7a`; this work sits on the same
commit on `claude/determined-zhukovsky-57a7b3`. The backend, the migration and
every Python witness are unchanged.

## 1. What was regenerated

`web/src/api/generated.ts` was produced by the repository's generator:

```
uv run python -m labcairn.api.typescript web/src/api/generated.ts
```

The file changed by 81 added lines and no removals, and it stays LF. The
generator's own header asks for exactly that command. The new contract names
and the additions to existing shapes:

| where | what |
|---|---|
| new types | `AgentPrompt`, `DistilSkillBody`, `RoundSkillBody`, `RoundSkillSelection`, `SkillCount`, `SkillDetail`, `SkillProvenance`, `SkillSummary` |
| `ConversationTurn` | gains `agent_prompt: AgentPrompt` |
| `ReviewRoundCurrent` | gains `skill_id: string | null` |
| `ReviewRoundListed` | gains `skill_id: string | null` |

The six skill routes and the round and conversation shapes are the backend's;
this card mirrors them and adds no behaviour of its own.

## 2. What the fixtures had to learn

`ReviewRoundListed` and `ReviewRoundCurrent` gained a required `skill_id`
field, so the typed fixtures in `web/src/test/fakeApi.ts` and the two inline
rounds in `web/src/app/useReviewRound.test.tsx` stopped compiling. They now
carry `skill_id: null`, which is the backend's value when no skill is
selected for the round, and is the state every existing web test describes.

Nothing else in the fake API needed a change: `ConversationTurn` is not built
as a typed literal anywhere in the web tests, and the skill routes are not
exercised by the web suite yet.

## 3. What was measured

Run from `web/` in this worktree:

| command | exit | reading |
|---|---|---|
| `pnpm install --frozen-lockfile --prefer-offline` | 0 | dependencies from the lockfile |
| `pnpm typecheck` (`tsc -b --force`) | 0 | clean after the fixture change |
| `pnpm lint` (`eslint .`) | 0 | 0 errors, 12 pre-existing fast-refresh warnings |
| `pnpm test` (`vitest run`) | 0 | 59 files, 644 tests passed |
| `ruff check .` | 0 | no Python changed, checked anyway |
| `ruff format --check .` | 0 | 666 files already formatted |

The Python witness that this card exists to close:

```
.venv/Scripts/python.exe -m pytest tests/test_api.py -q \
  --basetemp=<a directory outside the repository> -p no:cacheprovider
```

It passes: 106 passed, 1 skipped (the POSIX permission-bits test). The
checked-in TypeScript is now byte-for-byte what the Python models produce.

**Not run, and said plainly.** The whole Python suite was not run on this
card; only `tests/test_api.py` was, because no Python file changed. The
seventeen CI checks were not run and no run was started. No branch was
pushed and no pull request was opened.

## 4. What is left for the UI card

The contract is wired; the interface is not. The Skills library's screens,
its distillation flow and its selection control are the next card, and the
home redesign stays with the owner until it is decided. This card added no
screens, no copy and no Chinese strings.
