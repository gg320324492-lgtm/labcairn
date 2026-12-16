# The Skills download route, served

**Date:** 2026-12-14.
**Type:** a dated acceptance record. Every number below was measured on this
machine on 2026-12-14 with the command quoted beside it, unless it is marked
as a runner's number.
**Tree:** branch `claude/elegant-swirles-dd003f`, a worktree over `2bf9335f`.
**Status:** measured locally; the delivery run that follows is recorded in the
pull request.

## 1. What the card serves

The frontend half landed on `main` as PR #294 (`4e476cc4`). Its contract —
`web/src/skills/download.ts` and `docs/acceptance/skills-library-download-2026-12-13.md`
— names a route the service had to grow:

```
GET /skills/{skill_id}/download
```

signed in, scoped to the session's organization exactly as `GET /skills/{skill_id}`
is. `200` answers `Content-Type: application/json; charset=utf-8`,
`Content-Disposition: attachment; filename="<role>-v<version>.skill.json"` and one
JSON document `{format, exported_at, skill}` where `format` is the literal
`labcairn.skill/1`, `exported_at` is ISO 8601 UTC, and `skill` is the value
`GET /skills/{skill_id}` serves. Refusals keep the API's `{reason, detail}`
shape: `session_missing` / `session_invalid` for an unusable session,
`session_required` when the local service's own token is absent on a mutating
route, and `skill_not_found` for an id this organization does not hold.

## 2. What changed

| File | Change |
|------|--------|
| `src/labcairn/application/skill_library.py` | `SKILL_EXPORT_FORMAT`, `SkillDownload`, and `read_skill_download`, which calls `read_skill` — the `skill` member **is** the detail's value, not a copy of its shape |
| `src/labcairn/api/skill_routes.py` | the route; a plain `Response` carrying the document and the attachment header, declaring its model on the 200 |
| `web/src/api/generated.ts` | regenerated — `SkillDownload` (6 lines), plus `format` as a `string`, so the `labcairn.skill/1` literal still lives alone in `download.ts` |
| `tests/test_skill_library_api.py` | five download witnesses; the organization-boundary witness grew a download leg |
| `tests/test_hosted_isolation.py` | a hosted-tenant witness: the same id inside and outside its organization |
| `tests/test_api.py` | the contract witness names `SkillSummary`, `SkillDetail`, `SkillDownload` |

**Why the route answers bytes and not a `JSONResponse`.** The document is
declared as the route's response model, so `generated.ts` still carries its
shape; the answer itself is built from `model_dump_json()` so the exact byte
the model produces is the byte on the wire. The content type is
`application/json; charset=utf-8` literally, which is the string the
contract names.

## 3. What was measured

### 3.1 The witnesses, and that they fail for their property

```
.venv/Scripts/python -m pytest -q tests/test_skill_library_api.py \
  tests/test_hosted_isolation.py tests/test_api.py
```

172 passed, 1 skipped (POSIX permission bits), 95.63 s.

Three mutations were run against the tree and reverted:

| Mutation | Witness that went red |
|----------|----------------------|
| `_the_skill` drops the `organization_id` predicate | `test_another_organizations_skill_is_answered_as_one_that_is_not_there` and the hosted witness |
| `read_skill_download` reads the row by id alone, bypassing `read_skill` | the hosted witness — the other tenant's skill was served |
| the `Content-Disposition` name becomes the skill id | `test_a_download_is_the_detail_as_one_named_json_document` and the hosted witness |

**What the first mutation does not prove.** The download's own isolation is
exercised through `read_skill`, so a mutation on the shared read fails the
detail route's assertion first and the download leg behind it. The second
mutation is the one that isolates the download: it leaves `read_skill`
correct and makes only the download's organization-blind, and the hosted
witness is the one that catches it.

### 3.2 The success document is the detail route's own answer

The witness compares two HTTP answers — `document["skill"] == read.json()` —
so a route that narrowed the detail into a "download-shaped" view fails. It
also reads the export moment out of the document and holds it between two
`datetime.now(UTC)` readings, and checks its offset is zero.

### 3.3 The other checks

```
.venv/Scripts/python -m ruff check .            # All checks passed
.venv/Scripts/python -m ruff format --check .   # 684 files already formatted
.venv/Scripts/python -m mypy --strict src/      # Success: no issues in 252 source files
```

```
cd web && pnpm vitest run src/api/paths.test.ts   # 8 passed
cd web && pnpm typecheck                          # exit 0
cd web && pnpm lint                               # 0 errors, 12 warnings (all pre-existing)
cd web && pnpm format:check                       # all files use Prettier style
```

```
.venv/Scripts/python -m pytest -q tests/test_chinese_totals_pin.py \
  tests/test_no_reference_leakage.py              # 118 passed
```

The Han totals were untouched: no new Chinese string was added to the tree.

## 4. The shard anchor main was already red on

The first local run of `tests/test_ci_shard_coverage.py` failed with

> the shard file's measured_at is `4342f84d…`, and it is in this checkout but
> HEAD did not grow out of it

**This is not this card's change.** `4342f84d` is the pre-squash head of PR
#295; the squash rewrote it as `2bf9335f`, and the shard file carried the
branch's revision forward. The same two failures are on `main` at `2bf9335f`
in CI run `49137140193` — `python-quality (windows-latest, shard 1)` and
`python-quality (ubuntu-latest, shard 5)` — reproduced from the runner's log
with

```
gh run view 49137140193 --repo gg320324492-lgtm/labcairn --log-failed
```

and re-measured from that run's own `--durations=0` sections with

```
python .github/remeasure_shards.py 49137140193 --repo gg320324492-lgtm/labcairn
```

The re-measured anchor and every shifted figure are described in §5.

**A second measurement was needed, and the first pull request showed why.**
Measuring at `2bf9335f` put the anchor on `main`, which is right for `main`,
but this card changes `tests/test_hosted_isolation.py` — and the drift
witness refuses any file under `src/` or `tests/` changed since the anchor
whose cost exceeds the partition's slack. On Windows that file costs
294.71 s against a slack of 253 s, so the pull request's first run
(`49196913558`) was red on `python-quality (windows-latest, shard 6)` and
`python-quality (ubuntu-latest, shard 2)`, both on:

> the anchor `2bf9335f` could be compared against HEAD, but on windows-latest
> these files changed since the costs were measured, and each costs more than
> the partition's slack (253s): `['tests/test_hosted_isolation.py']`

So the costs the branch carries are read from **that run's own logs**, where
the changed file's cost is current:

```
python .github/remeasure_shards.py 49196913558 --repo gg320324492-lgtm/labcairn
```

The anchor is now `5474bb34`, this card's own commit. **The consequence is
recorded rather than hidden:** the squash that lands this work replaces
`5474bb34` with a new commit on `main`, so `main` needs one follow-up
re-measurement at the merged revision — exactly what PR #279 did after #278 —
or the drift witness's anchor test goes red there. The figures below carry
that re-measurement's numbers.

**Pointer (2026-12-14, after the merge).** The work landed as `b994bacb`.
`git diff --stat 616dc87b b994bacb -- src/ tests/` is empty, so the squash
kept the measured tree byte for byte; the anchor was re-pinned to
`b994bacb` in `.github/ci-shards.json`, `.github/CI.md`,
`.github/workflows/python.yml` and `docs/plans/LC-P1-13-evaluation-ci.md`,
and every figure was left as measured. The paragraphs above are the state
as measured and are not rewritten.

## 5. What the shard re-measurement moved

| Figure | `4342f84d` (pre-squash) | `2bf9335f` (merged `main`) | `5474bb34` (this branch) |
|--------|-------------------------|----------------------------|--------------------------|
| five-class total, Ubuntu | 1701.7 s | 1589.5 s | **1654.7 s** |
| five-class total, Windows | 2986.3 s | 3367.4 s | **3564.7 s** |
| slowest shard, Ubuntu | 212.7 s | 198.7 s | **206.9 s** |
| slowest shard, Windows | 373.3 s | 420.9 s | **445.6 s** |
| `tests/test_cli.py`, Ubuntu | 49.41 s | 58.76 s | 51.05 s |
| `tests/test_cli.py`, Windows | 101.02 s | 120.80 s | 123.28 s |
| heaviest Ubuntu file | `test_outsider_claim_count.py`, 90.3 s | 94.8 s | **116.6 s** |
| `tests/test_hosted_isolation.py`, Windows | — | 294.71 s | 329.54 s |

The movement from one measurement to the next is in **both directions and on
files the tree never touched**, which is the runner's shape rather than any
card's: the same suite, two different runner days. The one figure this card
does move is `test_hosted_isolation.py`'s, by the download witness it gained.

**Two things the re-measurement itself needed fixing for, and both are now
witnessed.**

1. **The generator split the `together` group.** `repair_protected_legs`
   swaps a file outside every required leg for a near-cost neighbour inside
   one, and the nearest neighbour it found was `test_outsider_path.py` — a
   member of the `together` group. It was swapped out of Ubuntu shard 0 and
   the group came out split across shards 0 and 7, which
   `test_the_files_that_share_a_run_are_in_one_shard` refused. The repair now
   knows the groups (both as the file being placed and as a partner), and
   `test_the_repair_does_not_split_a_file_that_shares_a_run` is the witness:
   the mutation that drops the partner check makes it print *"the repair split
   the together group across legs 3 and 0"*.
2. **The group set never matched.** The first fix compared the group's bare
   file names with the shard lists' `tests/…` paths, so nothing was filtered
   and the split survived; a unit test of the repair could not see it because
   the fixture passed paths both ways. The fixture now uses the shapes the
   generator is really handed — `tests/…` in the shards, bare names in the
   costs — which is what makes the mutation meaningful.

The three documents that print the five-class total carry the new anchor and
figures: `.github/CI.md`, `.github/workflows/python.yml` and
`docs/plans/LC-P1-13-evaluation-ci.md`. `tests/test_ci_shard_coverage.py`
(57 tests) and `tests/test_shard_cost_drift.py` are green.

## 6. What was not verified

- **No browser check.** The route is bytes; the page's download path
  (`downloadSkill` in `web/src/skills/api.ts`) is unchanged and still calls the
  contract's path directly. A screenshot would show the page it already showed.
- **The `session_required` refusal is not reachable on this route.** It is the
  local service's token guard, and downloads — like every read — do not
  present it. The contract lists the three session reasons a client may have
  to quote; on this route the reachable ones are `session_missing` and
  `session_invalid`, and the witness says so rather than inventing a path.
  Faster to note here than to leave a reader looking for a start-order.
- **Archived skills download.** The detail route answers an archived skill,
  and the download serves it; the witness holds that. Whether a member should
  be able to download a retired skill is a product question nobody has asked,
  and this card does not decide it. **Answered 2026-12-16:** the owner chose
  active-only download — only an `active` Skill is downloadable and the route
  will refuse an archived or draft one, with the archived detail still
  readable; the implementation is a separate card. See
  `docs/acceptance/skills-retired-download-policy-2026-12-16.md`.

## 7. The frontend follow-up (owned by a later card)

`download.ts` still defines `skillDownloadPath` locally, and its docstring
says why: `paths.test.ts` compares `API_PATHS` with the routes the service
declares, and a path the service did not serve would be a 404 that looks
like an empty workspace. **The service now declares the route**, so the
follow-up is mechanical and belongs on the web side:

1. move the path into `web/src/api/paths.ts` beside `skillDetailPath` and use
   it from `download.ts` / `api.ts`;
2. have `generated.ts`'s `SkillDownload.format` name the literal
   `'labcairn.skill/1'` if the generator learns to emit literals — until
   then `download.ts`'s `SKILL_DOWNLOAD_FORMAT` stays the one spelling;
3. drop the "the service has no download route yet" paragraphs from
   `download.ts` and `api.ts`.

None of it changes a behaviour; it removes a hand-written mirror of a path
the service already serves.
