"""Which gates did this publish run, and which did it not?

**Why this exists.** The incident record
``docs/acceptance/the-published-history-carried-three-defects-2026-12-01.md``
ends section 5 with the shape this tool is about:

> **The tree is not short of rules. It is short of running them against the
> thing that is about to be published.**

The 2026-12-01 publish verified the exposure and the citations -- both true --
and verified neither the tree's own witnesses nor a CI run. A second instance
of the same shape followed on 2026-12-02: a re-measurement tool that measured
the tree it lived in instead of the tree it was named about. In both cases the
rule existed, the measuring tool existed, and **nothing asked the action
whether it had run them**.

So this tool asks that question, once, about one action. It takes the record
the action already produced -- ``scripts/verify_publish.py --json`` writes one --
and the tree the action was about, and says, gate by gate:

* **which demands the tree's own record makes of a publish** (read out of the
  incident record's section 5, not typed here -- a fifth remedy added there is
  a fifth demand here, with no edit to this file),
* **which verdict in that tree's own publish tool measures each demand**
  (read out of ``scripts/verify_publish.py``'s ``judge()``, not typed here --
  a verdict added there is a gate here),
* **whether the action's record carries that verdict's evidence.**

**What it is not.** It is not a gate that every commit runs everything: a
documentation edit owes the tree nothing, and it produces no record, so there
is nothing for this tool to judge. It speaks only about an action that claims
to be a publish measurement -- a record carrying a candidate. **The boundary is
in the tool, not in the reader's discipline.**

**The tree it measures is the one it is named about.** ``--tree`` defaults to
the repository this script lives in, and every demand anchor and every verdict
name is read from *that* tree, never from here. A tool that measures the tree
it happens to be copied into is the 2026-12-02 defect wearing a new name.

    python scripts/publish_gate_ledger.py --record <action-record.json> [--tree <path>]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

#: The incident record whose section 5 is the demand source. Read from the
#: tree being measured, so a corrected record corrects the demands.
DEMAND_SOURCE_NAME: Final[str] = "the-published-history-carried-three-defects-2026-12-01.md"

#: The publish tool whose verdicts measure the demands. Read from the tree
#: being measured, so a verdict added there is a gate here.
MEASURE_SOURCE_NAME: Final[str] = "scripts/verify_publish.py"

#: Which verdict measures which demand. **This table is the judgement, and it
#: is small because it has to be.** Every entry is checked at runtime: the
#: verdict must exist in the named tree's tool, or the demand is reported as
#: having no measuring verdict rather than being silently covered. A rename
#: in the tool turns a covered demand into a loud uncovered one.
#:
#: The verdict names are the tree's own, read out of ``scripts/verify_publish.py``
#: at runtime (``read_verdicts``); a name that drifts is a demand reported as
#: resting on a verdict that no longer exists.
MEASURES: Final[tuple[tuple[str, str], ...]] = (
    # the demand's opening words -> the verdict name it rests on
    (
        "The tree's own witnesses",
        "the tree's own witnesses pass on the tree that would be published",
    ),
    (
        "The witness ledger",
        "the tree's own witnesses pass on the tree that would be published",
    ),
    ("A CI run on the tip", "a successful CI run on the host covers the candidate"),
    # "A pick that is checked for what it carries" rests on no publish-time
    # verdict: the R9 clobber witness watches the tree in CI, and the publish
    # tool measures neither it nor the pick that carries it. Left unmapped on
    # purpose -- the tool reports it as a demand the tree states and nothing
    # watches at publish time, which is the finding, not a hole in the table.
)

#: Section 5's remedy paragraphs open with a bold sentence; that sentence is
#: the demand's name, and it is read, not typed. **A demand opens a
#: paragraph.** The record wraps, so a bold sentence that opens a paragraph
#: can begin a continuation line -- the CI remedy's own warning
#: ("**the window between dropping them and restoring them...**") is bold
#: mid-paragraph, and reading every bold as a demand would invent a fifth
#: remedy nobody wrote. The blank line in front is the discriminator, and it
#: is in the pattern rather than in the reader's discipline.
DEMAND_HEADING: Final[re.Pattern[str]] = re.compile(r"(?<=\n\n)\*\*([^*]+)\*\*")


@dataclass(frozen=True)
class Demand:
    """One thing the tree's own record says a publish must have run."""

    words: str
    anchor: str  # file:line the demand is read from, in the named tree
    measures: str  # the verdict that measures it, or "" when none does


@dataclass(frozen=True)
class Outcome:
    """One gate's verdict over one action."""

    demand: Demand
    ran: bool  # the record carries the measuring verdict's evidence
    detail: str


def read_demands(tree: Path) -> tuple[Demand, ...]:
    """The demands, read out of the named tree's incident record.

    **The anchors are verified, not asserted.** Each demand's heading is
    looked up in the record and the line it sits on is the anchor; a record
    whose section 5 stops carrying a heading is a record this tool cannot
    measure, and it says so rather than guessing.
    """
    record = tree / "docs" / "acceptance" / DEMAND_SOURCE_NAME
    if not record.is_file():
        raise MeasurementError(f"the demand source {record} is not in the tree")
    text = record.read_text(encoding="utf-8")
    section = _section_five(text)
    demands: list[Demand] = []
    section_start = text.index(section)
    for words in DEMAND_HEADING.findall(section):
        # the anchor is file-absolute: newlines before the section, plus
        # newlines before the demand inside it, plus one
        line = text[:section_start].count("\n") + section[: section.index(words)].count("\n") + 1
        anchor = f"{DEMAND_SOURCE_NAME}:{line}"
        measures = ""
        for opening, verdict in MEASURES:
            if words.startswith(opening):
                measures = verdict
                break
        demands.append(Demand(words=words, anchor=anchor, measures=measures))
    if not demands:
        raise MeasurementError(f"{DEMAND_SOURCE_NAME} section 5 carries no remedy headings")
    return tuple(demands)


#: The functions whose return values are verdicts. ``judge()`` appends most
#: of them directly; two rest on helpers (``_judge_witnesses``,
#: ``_judge_coverage``) that return the tuple themselves. **Read from the
#: tool, not from a list**: a verdict added to any of these is a gate here.
#:
#: **Each entry is a pair** -- the function's name and the shape its verdicts
#: take -- so the table is a tuple of pairs and not a flat tuple of strings.
VERDICT_JUDGES: Final[tuple[tuple[str, str], ...]] = (
    # function name -> the shape its verdicts take
    ("judge", r'verdicts\.append\(\s*\(\s*"((?:[^"\\]|\\.)*)"'),
    ("_judge_witnesses", r'return\s*\(\s*"((?:[^"\\]|\\.)*)"'),
    ("_judge_coverage", r'return\s*\(\s*"((?:[^"\\]|\\.)*)"'),
)


def read_verdicts(tree: Path) -> set[str]:
    """Every verdict name the named tree's publish tool judges."""
    tool = tree / MEASURE_SOURCE_NAME
    if not tool.is_file():
        raise MeasurementError(f"the measure source {tool} is not in the tree")
    source = tool.read_text(encoding="utf-8")
    names: set[str] = set()
    for function, pattern in VERDICT_JUDGES:
        body = _function_body(source, function)
        if body is None:
            raise MeasurementError(f"{MEASURE_SOURCE_NAME} carries no {function}() to read")
        names.update(match.group(1) for match in re.finditer(pattern, body))
    if not names:
        raise MeasurementError(f"{MEASURE_SOURCE_NAME} judges no verdicts; nothing to measure")
    return names


def judge(
    record: dict[str, Any], demands: tuple[Demand, ...], verdicts: set[str]
) -> tuple[Outcome, ...]:
    """Whether the action's record carried each demand's evidence.

    **A demand with no measuring verdict is not covered.** The tree's own
    rule is that a property stated and not watched is not held, and a
    demand nobody measures is a rule the tree believes it holds and does
    not. That is reported as ``ran=False`` with the reason, because it is
    the finding this tool exists to make.
    """
    reported = {
        entry["name"]
        for entry in record.get("verdicts", [])
        if isinstance(entry, dict) and entry.get("name")
    }
    outcomes: list[Outcome] = []
    for demand in demands:
        if not demand.measures:
            outcomes.append(
                Outcome(
                    demand=demand,
                    ran=False,
                    detail=(
                        f"no verdict in {MEASURE_SOURCE_NAME} measures this demand; "
                        "the tree states it and nothing watches it"
                    ),
                )
            )
            continue
        if demand.measures not in verdicts:
            outcomes.append(
                Outcome(
                    demand=demand,
                    ran=False,
                    detail=(
                        f"the verdict it rests on "
                        f"({demand.measures!r}) is not in {MEASURE_SOURCE_NAME}; "
                        "renamed or removed since the demand was made"
                    ),
                )
            )
            continue
        if demand.measures in reported:
            outcomes.append(
                Outcome(demand=demand, ran=True, detail="the record carries the verdict")
            )
        else:
            outcomes.append(
                Outcome(
                    demand=demand,
                    ran=False,
                    detail=(
                        f"the record carries no verdict {demand.measures!r}; "
                        f"run {MEASURE_SOURCE_NAME} --json against the candidate"
                    ),
                )
            )
    return tuple(outcomes)


class MeasurementError(Exception):
    """The named tree cannot be measured; the tool says so and stops."""


def _section_five(text: str) -> str:
    """Section 5 of the incident record, the demand source."""
    start = text.index("## 5.")
    end = text.find("\n## ", start + 1)
    return text[start:] if end < 0 else text[start:end]


def _function_body(source: str, name: str) -> str | None:
    """The body of the top-level ``def name(...)`` in *source*."""
    marker = f"def {name}("
    index = source.find(marker)
    if index < 0:
        return None
    body = source[index:]
    end = body.find("\ndef ")
    return body[:end] if end > 0 else body


def main(argv: list[str] | None = None) -> int:
    """The command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--record",
        required=True,
        type=Path,
        help="the action's record: verify_publish.py --json wrote one",
    )
    parser.add_argument(
        "--tree",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help=(
            "the tree the demands and verdicts are read from (default: the "
            "tree this script lives in)"
        ),
    )
    args = parser.parse_args(argv)

    tree = args.tree.resolve()
    try:
        demands = read_demands(tree)
        verdicts = read_verdicts(tree)
        record = json.loads(args.record.read_text(encoding="utf-8"))
    except (MeasurementError, OSError, json.JSONDecodeError) as error:
        print(f"CANNOT MEASURE -- {error}")
        return 2

    if not record.get("candidate"):
        print(
            "NOT A PUBLISH -- the record carries no candidate; "
            "an action that publishes nothing owes the tree no gate"
        )
        return 0

    outcomes = judge(record, demands, verdicts)
    missed = [o for o in outcomes if not o.ran]
    print(f"demands read from {DEMAND_SOURCE_NAME} section 5: {len(outcomes)}")
    print(f"verdicts read from {MEASURE_SOURCE_NAME}: {len(verdicts)}")
    print()
    for outcome in outcomes:
        mark = "ran" if outcome.ran else "NOT RUN"
        print(f"[{mark}] {outcome.demand.words}")
        print(f"       demand: {outcome.demand.anchor}")
        print(f"       says:   {outcome.detail}")
    print()
    if missed:
        print(
            f"{len(missed)} of {len(outcomes)} demands this tree makes of a "
            "publish were not run by this action"
        )
        return 1
    print(f"all {len(outcomes)} demands were run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
