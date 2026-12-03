# How many shards: the wall clock against the price of a check

**Date:** 2026-12-03.
**Type:** a decision record for the owner. **Nothing in this record was applied.**
No workflow file was changed, no branch protection was touched, nothing was
pushed, no pull request was opened. The numbers are here so the owner can
choose a shard count with the price of each option in front of them.

**Why this study exists.** Three optimisation cards landed, and together they
took about ten percent off the total work — but the wall clock barely moved,
because six shards are perfectly balanced (every Windows shard 802 s) and the
savings landed spread across shards while the slowest shard stayed the slowest
shard. The shard count is the one lever left that moves the wall clock, and
it is also the one lever that changes how many required checks a merge waits
for. That trade is the decision this record prices.

## What is measured and what is estimated

**Measured on the runner** (these are runner numbers):

* The per-file costs in `.github/ci-shards.json` at `e5c7ab0883b38826038cf5e0ca162e935f01284f`
  — 276 files per platform, 4810.5 s total on Windows, 2266.7 s on Ubuntu.
* The per-job fixed overhead, from the steps of run
  [`46878203070`](https://github.com/gg320324492-lgtm/labcairn/actions/runs/46878203070)
  (2026-12-02), jobs `python-quality (windows-latest, shard 0)` and
  `python-quality (ubuntu-latest, shard 0)`:

  | step | Windows | Ubuntu |
  |---|---|---|
  | checkout | 13 s | 3 s |
  | setup-python | 1 s | 1 s |
  | setup-uv | 12 s | 1 s |
  | `uv sync --frozen` | 4 s | 3 s |
  | Playwright driver | 2 s | 1 s |
  | cache | 1 s | 1 s |
  | LGPL archives | 5 s | 3 s |
  | **prefix before pytest** | **38 s** | **13 s** |

  The three steps the shard count multiplies — `uv sync --frozen`, the
  Playwright driver, the LGPL archives — are **11 s per Windows job and
  7 s per Ubuntu job**. Every extra shard pays them again.
* The required-checks count, read from GitHub on 2026-12-03:
  `gh api repos/gg320324492-lgtm/labcairn/branches/main/protection
  --jq '.required_status_checks.contexts | length'` → **17**.

**Estimated, not runner-measured** (labelled as such everywhere below):

* The two landed cards' effects, applied as multipliers to the recorded costs:
  `test_outsider_path.py` and `test_outsider_claim_count.py` at **0.553**,
  `test_cli_workspace_refusals.py`, `test_cli_init_doctor.py` and
  `test_cli_parameters.py` at **0.421**. The coefficients come from the two
  cards' **local** measurements
  ([outsider-walk-run-once-2026-12-03.md](../acceptance/outsider-walk-run-once-2026-12-03.md):
  283.37 s → 126.75 s together; [cli-workspace-built-once-2026-12-03.md](../acceptance/cli-workspace-built-once-2026-12-03.md):
  603.16 s → 348.95 s wall). A development machine's ratios are not a
  runner's, so every table below that uses them is an estimate. Post-card
  totals: **4336 s on Windows, 2067 s on Ubuntu** (estimated).
* The partition for each shard count, rebuilt from those costs with
  `make_ci_shards.balance()` — the same balancing the shard file uses, so
  the arrangement is the one the script would actually write (estimated).

## The wall clock per shard count

Prefix added per shard (measured), plus the slowest shard (estimated for the
post-card costs; the 6-shard baseline row is the recorded partition).

| shards | Windows wall | Ubuntu wall | balance factor (W / U) |
|---|---|---|---|
| 6 (recorded, pre-card) | 840 s (14.0 min) | 391 s (6.5 min) | 1.000 / 1.000 |
| 6 (post-card, estimated) | 761 s (12.7 min) | 358 s (6.0 min) | 1.000 / 1.000 |
| 7 | 658 s (11.0 min) | 308 s (5.1 min) | 1.000 / 1.000 |
| 8 | 580 s (9.7 min) | 271 s (4.5 min) | 1.000 / 1.000 |
| 10 | 472 s (7.9 min) | 220 s (3.7 min) | 1.000 / 1.000 |
| 12 | 399 s (6.7 min) | 185 s (3.1 min) | 1.000 / 1.000 |

Against the **recorded** 6-shard baseline, the estimated post-card figures
save: 7 shards 79 s of Windows wall, 8 shards 181 s, 10 shards 285 s,
12 shards 322 s. The suite stays perfectly balanced at every count — the
cost spread divides evenly — so the factor never buys anything here; the
gain is pure `total / shards` until the fixed prefix starts to bite.

## The price of each tier

**Required checks.** The shard legs are required checks, two platforms each:

| shards | required checks | change from 6 |
|---|---|---|
| 6 | 17 | — |
| 7 | 19 | +2 |
| 8 | 21 | +4 |
| 10 | 25 | +8 |
| 12 | 29 | +12 |

The count was read from GitHub on 2026-12-03 (17); the other five contexts
(`lint`, `lockfile-consistency`, `reference-exclusion`, `secret-scan`,
`web-quality`) do not scale with the matrix. Growing the matrix puts the
shape back that the 2026-11-18 reading found: legs the matrix grew and the
gate has not caught up with — the reading file and the witness
(`tests/test_ci_shard_coverage.py`) are what notice, and adding legs to
branch protection is the owner's setting, not a file's.

**Fixed overhead per extra shard** (measured, from the anchor run):

| extra jobs (per platform) | named steps | full prefix |
|---|---|---|
| +1 (7 shards) | W +11 s, U +7 s | W +38 s, U +13 s |
| +2 (8 shards) | W +22 s, U +14 s | W +76 s, U +26 s |
| +4 (10 shards) | W +44 s, U +28 s | W +152 s, U +52 s |
| +6 (12 shards) | W +66 s, U +42 s | W +228 s, U +78 s |

This is cost the runner spends and nobody waits on — it does not lengthen
the wall clock — but it is real compute paid N times instead of once, and
the cache steps do not make `uv sync` free.

**Collection, repeated per shard.** pytest's collection happens once per
shard job, so it is paid 2N times across the matrix instead of 2 times. It
is **not measured here**: it sits inside the pytest step of the anchor run,
and no per-file cost in the shard file isolates it. It is a small additive
cost per shard — the estimate tables above do not include it, so the true
wall at every tier is slightly worse than printed.

**The failure surface.** A red run means opening one job per shard to find
which file broke. At 12 shards that is 24 shard jobs (plus lint and the
other five checks) to inspect on a bad day; at 8, 16. The shard-cost-drift
witness and the remeasure machinery also get one more file-set to keep
honest per tier.

## The recommendation

**Eight shards, if the wall clock is worth four more required checks.**

* Against the recorded 14.0-minute wall, seven shards buy 3.0 minutes for
  two more checks and eight buy 4.3 minutes for four. Against the estimated
  post-card 12.7-minute wall (the cards' effect is not yet runner-measured),
  seven buy 1.7 and eight buy 3.0. Either way the bigger step is at eight.
* The fixed price is small against the saving: +76 s of prefix per Windows
  runner, +26 s per Ubuntu runner — about a tenth of what the tier saves.
* Twelve shards halve the Windows wall again (6.7 min) but pay +12 checks,
  +228 s of prefix per Windows runner, and leave shards of ~30 files whose
  own fixed overhead is a larger fraction of the job. The marginal minute
  costs three checks each.

**What eight shards does not change.** The matrix in
`.github/workflows/python.yml`, the branch protection on GitHub, and the
shard file itself are three separate settings, and the partition is the
only one this study can prepare:

```
python .github/make_ci_shards.py --shards 8
```

That command rebuilds the partition from the recorded costs and writes it
to `.github/ci-shards.json`; it does not touch the workflow's matrix and
does not name a single leg in branch protection. Running it is safe and
reversible; **it was not run for this study**. Changing the matrix and adding
the legs to protection are the owner's calls, and `tests/test_ci_shard_coverage.py`
will say so in its own words when the matrix and the partition disagree.

**The runner owes one measurement.** The post-card costs are estimates from
local ratios. When the next CI run happens, its `--durations=0` log gives
the runner's own numbers for the five touched files, and
`python .github/remeasure_shards.py <run-id>` writes them into the shard
file. Until then, treat the 6-shard post-card row (761 s / 358 s) as the
estimate it is, and the 8-shard row as one step further from a measurement.

## Reproducing the numbers

The study script lives outside the checkout (shared notes, not committed);
the balance tables reproduce from the repository alone:

```
python -c "
import json, sys
sys.path.insert(0, '.github')
import make_ci_shards as m
from pathlib import Path
d = json.loads(Path('.github/ci-shards.json').read_text(encoding='utf-8'))
files = m.test_files()
for n in (6, 7, 8, 10, 12):
    for p in ('windows-latest', 'ubuntu-latest'):
        c = dict(d['costs'][p])
        for f in ('test_outsider_path.py', 'test_outsider_claim_count.py'):
            c[f] *= 0.553
        for f in ('test_cli_workspace_refusals.py', 'test_cli_init_doctor.py', 'test_cli_parameters.py'):
            c[f] *= 0.421
        loads = m._loads(m.balance(files, c, n, together=d['together']), c)
        print(n, p, round(max(loads)), round(max(loads)/min(loads), 3))
"
```

The anchor run's step times reproduce with:

```
gh api repos/gg320324492-lgtm/labcairn/actions/runs/46878203070/jobs \
  --jq '.jobs[] | select(.name | test("shard 0")) | .id'   # then one job's .steps
```

The required-checks count reproduces with the `gh api` reading above; the
reading file `required-checks-reading.json` carries the previous reading
(17, at `f11fc332278de65c5db8d4d7bb997d10b50e3c75`, 2026-11-18), and this
study's reading (17, 2026-12-03) matches it.
