"""Executable scientific guardrails over a manuscript's visible paragraphs.

**What this module is.** The guidance memory holds checks as a question and a
pass criterion, but a check that nobody runs is a checklist item waiting for a
reader. This module is the deterministic executor for the scientific
assertions the audit card names: statistical thresholds and test premises,
sample size, randomisation, blinding, confounding, effect-size arithmetic,
causal and extrapolation limits, confidence intervals and uncertainty, and the
rule that a non-significant result is not proof of no effect.

**Every finding is anchored and says how sure the extraction is.** A finding
names the paragraph it came from in both coordinates the desk uses (the
canonical ``index`` and the visible ``number``), quotes the sentence it read,
and carries an ``extraction_confidence``. A rule that cannot find the evidence
it needs answers ``unknown`` rather than inventing a pass or a failure.

**The executor is deterministic and local.** It reads the manuscript through
the review layer's own door (so the material permission and the hash check are
the same ones the desk uses), matches patterns, and returns data. It calls no
model, writes no row, and changes no manuscript.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Final, Literal

from labcairn.application.context import ApplicationContext
from labcairn.application.models import Result
from labcairn.application.review import ReviewManuscript, read_review_manuscript

__all__ = [
    "ScientificAssertionReport",
    "ScientificFinding",
    "run_scientific_assertions",
]

Verdict = Literal["flagged", "clear", "unknown"]
Severity = Literal["high", "medium", "low"]

#: The sentence boundary set: Chinese and ASCII terminal punctuation, plus a
#: line break. A sentence is the unit an excerpt quotes.
_SENTENCE_BREAK: Final[re.Pattern[str]] = re.compile(r"(?<=[\u3002\uff01\uff1f!?;\uff1b\n])")

#: Words that negate a claim when they sit immediately before it.
_NEGATION_PREFIX: Final[re.Pattern[str]] = re.compile(
    r"(?:\u4e0d|\u672a|\u65e0|\u975e|\u6ca1\u6709|\u672a\u8fbe|\u4e0d\u80fd|\u65e0\u6cd5|"
    r"not\s+|no\s+|non[- ]?|without\s+|never\s+)",
    re.IGNORECASE,
)

#: A p-value with its comparison operator. ``p = 0.08``, ``P<0.05`` and
#: ``p > 0.05`` are all read; the operator decides which side of 0.05 it is.
_P_VALUE: Final[re.Pattern[str]] = re.compile(r"(?i)(?<![A-Za-z])p\s*(<=|>=|[=<>≤≥])\s*(0?\.\d+)")

#: A significance claim, in the two languages the product reads.
_SIGNIFICANT: Final[re.Pattern[str]] = re.compile(r"(?i)(?:\u663e\u8457|\bsignificant(?:ly)?\b)")

#: A statistical test by name, or the generic word for one.
_TEST_MENTION: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\bt\s*[- ]?test\b|\banova\b|\bchi[- ]?square\b|\bmann[- ]?whitney\b|"
    r"\bwilcoxon\b|\bregression\b|\u68c0\u9a8c|\u65b9\u5dee\u5206\u6790|"
    r"\u5361\u65b9\u68c0\u9a8c|\u56de\u5f52\u5206\u6790)"
)

#: The premises a test rests on.
_TEST_PREMISES: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u6b63\u6001|\u65b9\u5dee\u9f50|\u72ec\u7acb|\u524d\u63d0|\u5047\u8bbe|"
    r"normality|equal\s+variance|homogeneity|independence|assumption|premise)"
)

#: Per-group sample size, in the shapes a methods paragraph writes it.
_PER_GROUP: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u6bcf\u7ec4|per\s+group|each\s+group|each\s+arm)\s*(?:n\s*=\s*)?(\d+)"
)
_PER_GROUP_AFTER: Final[re.Pattern[str]] = re.compile(
    r"(?i)(\d+)\s*(?:participants|subjects|patients|students|people)\s*"
    r"(?:per\s+group|in\s+each\s+group)"
)
_TOTAL_SAMPLE: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:(\d+)\s*(?:\u4eba|\u540d|\u4f8b|participants|subjects|patients|students|people)|"
    r"\b[Nn]\s*=\s*(\d+))"
)
_TWO_GROUPS: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u4e24\u7ec4|two\s+groups|2\s+groups|both\s+groups)"
)

#: Randomisation, positively and negatively stated.
_NON_RANDOM: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u6309\u5230\u8fbe\u987a\u5e8f|\u5230\u8fbe\u987a\u5e8f|\u672a\u62a5\u544a\u968f\u673a|"
    r"\u672a\u968f\u673a|\u975e\u968f\u673a|\u6ca1\u6709\u968f\u673a|\u672a\u8bf4\u660e\u968f\u673a|"
    r"not\s+random|no\s+random|non[- ]?random|arrival\s+order|convenience\s+sample)"
)
_RANDOM: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u968f\u673a\u5206\u7ec4|\u968f\u673a\u5206\u914d|\u968f\u673a\u5316|\u968f\u673a|"
    r"randomly\s+assigned|randomi[sz]ed|random\s+assignment|random\s+sequence)"
)

#: Blinding, positively and negatively stated. The negative form allows a
#: short clause between "not reported" and "blinding" because a methods
#: sentence often lists randomisation and blinding together.
_NON_BLIND: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u672a\u62a5\u544a[^\u3002\uff1b;]{0,16}\u76f2|\u672a\u8bbe\u76f2|\u672a\u76f2|"
    r"\u975e\u76f2|\u6ca1\u6709\u76f2|\u672a\u4f7f\u7528\u76f2|not\s+blind|no\s+blind|"
    r"unblind|open[- ]label)"
)
_BLIND: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u53cc\u76f2|\u5355\u76f2|\u76f2\u6cd5|\u76f2|double[- ]blind|single[- ]blind|"
    r"blinded|masked)"
)

#: Confounding: a comparison whose groups differ by time or setting.
_DIFFERENT_CONDITION: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u4e0a\u5348[^\u3002\uff1b;]{0,20}\u4e0b\u5348|"
    r"\u4e0b\u5348[^\u3002\uff1b;]{0,20}\u4e0a\u5348|\u4e0d\u540c\u623f\u95f4|"
    r"\u4e0d\u540c\u65f6\u95f4|\u4e0d\u540c\u5730\u70b9|\u4e0d\u540c\u65e5\u671f|"
    r"morning[^.;]{0,20}afternoon|afternoon[^.;]{0,20}morning|"
    r"different\s+room|different\s+time|different\s+day|separate\s+rooms?)"
)
_SAME_CONDITION: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u540c\u4e00\u65f6\u95f4|\u540c\u65f6\u6bb5|\u76f8\u540c\u623f\u95f4|"
    r"\u540c\u4e00\u623f\u95f4|\u540c\u65f6\u8fdb\u884c|same\s+room|same\s+time|"
    r"same\s+period|same\s+day)"
)

#: Reported means and reported percentage changes.
_MEAN: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u5e73\u5747\s*(?:\u4e3a|\u662f|\u5f97\u5206)?\s*(\d+(?:\.\d+)?)\s*\u5206?|"
    r"(\d+(?:\.\d+)?)\s*\u5206|mean\s*(?:of|=|was)?\s*(\d+(?:\.\d+)?)|"
    r"(\d+(?:\.\d+)?)\s*points?)"
)
_PERCENT_CHANGE: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u63d0\u9ad8|\u589e\u52a0|\u63d0\u5347|\u589e\u957f|\u964d\u4f4e|\u51cf\u5c11|"
    r"\u4e0b\u964d|increase|decrease|improve|reduce|higher|lower)"
    r"[^\d%]{0,16}(\d+(?:\.\d+)?)\s*%"
)

#: Causal language and universal claims.
_CAUSAL: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u5bfc\u81f4|\u81f4\u4f7f|\u5f15\u8d77|\u9020\u6210|"
    r"\u8bc1\u660e[^\u3002\uff1b;]{0,20}(?:\u5bfc\u81f4|\u5f15\u8d77|\u6539\u5584|\u63d0\u9ad8|\u964d\u4f4e)|"
    r"\u4f7f\u5f97[^\u3002\uff1b;]{0,12}(?:\u63d0\u9ad8|\u6539\u5584|\u589e\u52a0|\u964d\u4f4e)|"
    r"causes?|caused|leads?\s+to|results?\s+in|proves?|demonstrates?\s+that)"
)
_UNIVERSAL: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u6240\u6709\u4eba|\u6240\u6709\u5b66\u6821|\u6240\u6709\u4eba\u7fa4|"
    r"\u6240\u6709\u60a3\u8005|\u6240\u6709\u5b66\u751f|\u4e00\u5207\u4eba|\u666e\u904d|"
    r"universally|everyone|all\s+people|all\s+schools|all\s+students|all\s+patients|always)"
)
_QUALIFIER: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u4e0d\u80fd|\u65e0\u6cd5|\u5e76\u975e|\u4e0d\u662f|\u4e0d|\u672a|\u4ec5|\u53ea|"
    r"\u5c40\u9650|\u9650\u4e8e|\u672c\u6837\u672c|\u5728\u672c\u7814\u7a76|"
    r"in\s+this\s+sample|only|cannot|can't|not\s+generaliz|limited\s+to|does\s+not)"
)

#: Confidence intervals and uncertainty.
_CONFIDENCE_INTERVAL: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u7f6e\u4fe1\u533a\u95f4|confidence\s+interval|\bCI\b|95%\s*CI)"
)
_NO_CONFIDENCE_INTERVAL: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u65e0\u7f6e\u4fe1\u533a\u95f4|\u672a\u62a5\u544a\u7f6e\u4fe1\u533a\u95f4|"
    r"\u6ca1\u6709\u7f6e\u4fe1\u533a\u95f4|no\s+confidence\s+interval|without\s+confidence)"
)
_UNCERTAINTY: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u6807\u51c6\u5dee|\u6807\u51c6\u8bef|\u7f6e\u4fe1\u533a\u95f4|\u4e2a\u4f53\u6570\u636e|"
    r"\u539f\u59cb\u6570\u636e|standard\s+deviation|standard\s+error|confidence\s+interval|"
    r"\bSD\b|\bSE\b|\bCI\b|individual\s+data|raw\s+data)"
)

#: Claims that a non-significant result proves no effect.
_NO_EFFECT: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u65e0\u6548\u679c|\u6ca1\u6709\u6548\u679c|\u65e0\u5f71\u54cd|\u6ca1\u6709\u5f71\u54cd|"
    r"\u65e0\u5dee\u5f02|\u6ca1\u6709\u5dee\u5f02|\u8bc1\u660e\u65e0|\u4e0d\u5b58\u5728\u5dee\u5f02|"
    r"no\s+effect|no\s+difference|no\s+impact|proves?\s+no|demonstrates?\s+no|"
    r"absence\s+of\s+(?:effect|difference))"
)
_CAUTIOUS_NO_EFFECT: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:\u672a\u53d1\u73b0\u663e\u8457\u5dee\u5f02|\u4e0d\u80fd\u6392\u9664|\u5c1a\u4e0d\u80fd|"
    r"\u4e0d\u8db3\u4ee5|\u65e0\u663e\u8457\u5dee\u5f02|no\s+significant\s+difference|"
    r"did\s+not\s+find|cannot\s+rule\s+out|not\s+enough)"
)


class ScientificFinding(Result):
    """One rule's answer about one manuscript, anchored to its paragraph."""

    finding_id: str
    rule_id: str
    question: str
    pass_criterion: str
    category: str
    verdict: Verdict
    severity: Severity
    paragraph_index: int | None
    paragraph_number: int | None
    anchor_excerpt: str
    extraction_confidence: float
    detail: str
    evidence: tuple[str, ...] = ()


class ScientificAssertionReport(Result):
    """Every scientific assertion's finding for one manuscript version."""

    project_id: str
    version_id: str
    sha256: str
    findings: tuple[ScientificFinding, ...]
    checked_rules: tuple[str, ...]
    flagged_count: int
    unknown_count: int
    clear_count: int


@dataclass(frozen=True)
class _Block:
    index: int
    number: int
    text: str


@dataclass(frozen=True)
class _Outcome:
    verdict: Verdict
    anchor: _Block | None
    excerpt: str
    confidence: float
    detail: str
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class _RuleSpec:
    rule_id: str
    question: str
    pass_criterion: str
    category: str
    severity: Severity
    evaluator: object


def _blocks_from_manuscript(manuscript: ReviewManuscript) -> tuple[_Block, ...]:
    blocks: list[_Block] = []
    for block in manuscript.blocks:
        if block.block_kind == "paragraph":
            paragraph = block.paragraph
            blocks.append(_Block(paragraph.index, paragraph.number, paragraph.text))
            continue
        table = block.table
        cells = [cell.text.strip() for row in table.rows for cell in row.cells if cell.text.strip()]
        if cells:
            blocks.append(_Block(table.index, table.number, " | ".join(cells)))
    return tuple(blocks)


def _sentences(text: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in _SENTENCE_BREAK.split(text) if part.strip())


def _sentence_at(text: str, start: int, end: int) -> str:
    for sentence in _sentences(text):
        if sentence in text:
            position = text.find(sentence)
            if position <= start < position + len(sentence):
                return sentence
    return text[max(0, start - 40) : min(len(text), end + 40)].strip()


def _excerpt(text: str, start: int, end: int, *, limit: int = 160) -> str:
    sentence = _sentence_at(text, start, end)
    if len(sentence) <= limit:
        return sentence
    return sentence[: limit - 1].rstrip() + "\u2026"


def _first_block(blocks: tuple[_Block, ...]) -> _Block | None:
    return blocks[0] if blocks else None


def _find_block(blocks: tuple[_Block, ...], pattern: re.Pattern[str]) -> _Block | None:
    for block in blocks:
        if pattern.search(block.text):
            return block
    return None


def _anchor_for_missing(blocks: tuple[_Block, ...]) -> _Block | None:
    methods = re.compile(
        r"(?i)(?:\u65b9\u6cd5|\u6750\u6599|\u4e0e\u65b9\u6cd5|methods?|materials?)"
    )
    results = re.compile(r"(?i)(?:\u7ed3\u679c|results?)")
    return _find_block(blocks, methods) or _find_block(blocks, results) or _first_block(blocks)


def _anchor_for_results(blocks: tuple[_Block, ...]) -> _Block | None:
    results = re.compile(r"(?i)(?:\u7ed3\u679c|results?)")
    return _find_block(blocks, results) or _anchor_for_missing(blocks)


def _negated(text: str, start: int, *, window: int = 8) -> bool:
    prefix = text[max(0, start - window) : start]
    return bool(_NEGATION_PREFIX.search(prefix))


def _p_values(text: str) -> tuple[tuple[float, bool, int, int], ...]:
    """Every p-value as ``(value, at_or_above_0_05, start, end)``."""
    found: list[tuple[float, bool, int, int]] = []
    for match in _P_VALUE.finditer(text):
        operator = match.group(1)
        value = float(match.group(2))
        if operator in (">", ">=", "\u2265"):
            above = value >= 0.05
        elif operator in ("<", "<=", "\u2264"):
            above = False
        else:
            above = value >= 0.05
        found.append((value, above, match.start(), match.end()))
    return tuple(found)


def _positive_significance(text: str) -> tuple[re.Match[str], ...]:
    return tuple(
        match
        for match in _SIGNIFICANT.finditer(text)
        if not _negated(text, match.start(), window=6)
    )


def _outcome(
    verdict: Verdict,
    anchor: _Block | None,
    excerpt: str,
    confidence: float,
    detail: str,
    evidence: tuple[str, ...] = (),
) -> _Outcome:
    return _Outcome(
        verdict=verdict,
        anchor=anchor,
        excerpt=excerpt,
        confidence=confidence,
        detail=detail,
        evidence=evidence,
    )


def _unknown(blocks: tuple[_Block, ...], detail: str, *, anchor: _Block | None = None) -> _Outcome:
    chosen = anchor or _anchor_for_missing(blocks)
    excerpt = chosen.text[:160] if chosen is not None else ""
    return _outcome("unknown", chosen, excerpt, 0.6 if chosen is not None else 0.0, detail)


def _evaluate_statistical_threshold(blocks: tuple[_Block, ...]) -> _Outcome:
    for block in blocks:
        p_values = _p_values(block.text)
        if not p_values:
            continue
        above = [item for item in p_values if item[1]]
        if not above:
            continue
        for sentence in _sentences(block.text):
            sentence_p = _p_values(sentence)
            if not any(item[1] for item in sentence_p):
                continue
            claims = _positive_significance(sentence)
            if claims:
                first = sentence_p[0]
                return _outcome(
                    "flagged",
                    block,
                    _excerpt(block.text, first[2], first[3]),
                    0.92,
                    "A p-value at or above 0.05 is reported as significant.",
                    (sentence,),
                )
        if len(p_values) == 1 and _positive_significance(block.text):
            first = p_values[0]
            return _outcome(
                "flagged",
                block,
                _excerpt(block.text, first[2], first[3]),
                0.88,
                "The paragraph reports p >= 0.05 and calls the result significant.",
                (block.text[:160],),
            )
    any_p = next((block for block in blocks if _p_values(block.text)), None)
    if any_p is None:
        return _unknown(blocks, "No p-value was reported, so the threshold cannot be checked.")
    return _outcome(
        "clear",
        any_p,
        any_p.text[:160],
        0.85,
        "Reported p-values are not paired with a significance claim at or above 0.05.",
    )


def _evaluate_test_premises(blocks: tuple[_Block, ...]) -> _Outcome:
    test_block = _find_block(blocks, _TEST_MENTION)
    if test_block is None:
        return _unknown(blocks, "No statistical test was named, so its premises cannot be checked.")
    if _TEST_PREMISES.search(test_block.text):
        match = _TEST_PREMISES.search(test_block.text)
        assert match is not None
        return _outcome(
            "clear",
            test_block,
            _excerpt(test_block.text, match.start(), match.end()),
            0.86,
            "The reported test names its premises.",
        )
    match = _TEST_MENTION.search(test_block.text)
    assert match is not None
    return _outcome(
        "unknown",
        test_block,
        _excerpt(test_block.text, match.start(), match.end()),
        0.62,
        "A statistical test is reported without its premises (normality, equal "
        "variance, independence).",
    )


def _sample_sizes(text: str) -> tuple[int | None, int | None]:
    per_group: list[int] = []
    for match in _PER_GROUP.finditer(text):
        per_group.append(int(match.group(1)))
    for match in _PER_GROUP_AFTER.finditer(text):
        per_group.append(int(match.group(1)))
    total: list[int] = []
    for match in _TOTAL_SAMPLE.finditer(text):
        value = match.group(1) or match.group(2)
        if value is not None:
            total.append(int(value))
    return (min(per_group) if per_group else None, min(total) if total else None)


def _evaluate_sample_size(blocks: tuple[_Block, ...]) -> _Outcome:
    for block in blocks:
        per_group, total = _sample_sizes(block.text)
        if per_group is not None:
            match = _PER_GROUP.search(block.text) or _PER_GROUP_AFTER.search(block.text)
            assert match is not None
            if per_group < 30:
                return _outcome(
                    "flagged",
                    block,
                    _excerpt(block.text, match.start(), match.end()),
                    0.9,
                    f"A group holds {per_group} participants, below the 30-participant threshold.",
                    (match.group(0),),
                )
            return _outcome(
                "clear",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.86,
                f"The smallest reported group holds {per_group} participants.",
            )
        if total is not None:
            match = _TOTAL_SAMPLE.search(block.text)
            assert match is not None
            effective = total // 2 if _TWO_GROUPS.search(block.text) else total
            if effective < 30:
                return _outcome(
                    "flagged",
                    block,
                    _excerpt(block.text, match.start(), match.end()),
                    0.84,
                    f"The reported sample is {total} participants ({effective} per group), "
                    "below 30 per group.",
                    (match.group(0),),
                )
            return _outcome(
                "clear",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.82,
                f"The reported sample is {total} participants.",
            )
    return _unknown(blocks, "No sample size was reported.")


def _evaluate_randomisation(blocks: tuple[_Block, ...]) -> _Outcome:
    for block in blocks:
        match = _NON_RANDOM.search(block.text)
        if match is not None:
            return _outcome(
                "flagged",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.9,
                "The comparison is not randomly allocated (arrival order or "
                "randomisation not reported).",
                (match.group(0),),
            )
    for block in blocks:
        match = _RANDOM.search(block.text)
        if match is not None and not _negated(block.text, match.start(), window=6):
            return _outcome(
                "clear",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.86,
                "Random allocation is reported.",
            )
    return _unknown(blocks, "Randomisation is not reported.")


def _evaluate_blinding(blocks: tuple[_Block, ...]) -> _Outcome:
    for block in blocks:
        match = _NON_BLIND.search(block.text)
        if match is not None:
            return _outcome(
                "flagged",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.9,
                "Blinding is not reported or is explicitly absent.",
                (match.group(0),),
            )
    for block in blocks:
        match = _BLIND.search(block.text)
        if match is not None and not _negated(block.text, match.start(), window=6):
            return _outcome(
                "clear",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.86,
                "Blinding is reported.",
            )
    return _unknown(blocks, "Blinding is not reported.")


def _evaluate_confounding(blocks: tuple[_Block, ...]) -> _Outcome:
    for block in blocks:
        match = _DIFFERENT_CONDITION.search(block.text)
        if match is not None:
            return _outcome(
                "flagged",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.9,
                "Compared groups differ by time or setting, confounding condition with context.",
                (match.group(0),),
            )
    for block in blocks:
        match = _SAME_CONDITION.search(block.text)
        if match is not None:
            return _outcome(
                "clear",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.84,
                "Compared groups share the same time and setting.",
            )
    return _unknown(blocks, "The groups' time and setting are not reported.")


def _means(text: str) -> tuple[float, ...]:
    values: list[float] = []
    for match in _MEAN.finditer(text):
        raw = next((group for group in match.groups() if group is not None), None)
        if raw is not None:
            values.append(float(raw))
    return tuple(values)


def _evaluate_effect_size_arithmetic(blocks: tuple[_Block, ...]) -> _Outcome:
    all_means: list[float] = []
    mean_block: _Block | None = None
    percent_block: _Block | None = None
    percent_match: re.Match[str] | None = None
    for block in blocks:
        found = _means(block.text)
        if found:
            all_means.extend(found)
            mean_block = mean_block or block
        match = _PERCENT_CHANGE.search(block.text)
        if match is not None and percent_block is None:
            percent_block = block
            percent_match = match
    if percent_block is None:
        if mean_block is not None:
            return _outcome(
                "clear",
                mean_block,
                mean_block.text[:160],
                0.8,
                "No percentage change is claimed, so there is no arithmetic to contradict.",
            )
        return _unknown(blocks, "No reported means or percentage change were found.")
    assert percent_match is not None
    reported = float(percent_match.group(1))
    distinct = sorted(set(all_means))
    if len(distinct) < 2:
        return _outcome(
            "unknown",
            percent_block,
            _excerpt(percent_block.text, percent_match.start(), percent_match.end()),
            0.62,
            "A percentage change is reported without two means to check it against.",
        )
    changes = {
        abs(high - low) / low * 100.0
        for i, low in enumerate(distinct)
        for high in distinct[i + 1 :]
        if low > 0
    }
    if any(abs(reported - change) <= 1.0 for change in changes):
        return _outcome(
            "clear",
            percent_block,
            _excerpt(percent_block.text, percent_match.start(), percent_match.end()),
            0.9,
            f"The reported {reported:g}% change matches the reported means.",
        )
    expected = ", ".join(f"{change:g}%" for change in sorted(changes))
    return _outcome(
        "flagged",
        percent_block,
        _excerpt(percent_block.text, percent_match.start(), percent_match.end()),
        0.92,
        f"The reported {reported:g}% change does not match the reported means "
        f"(expected {expected}).",
        (percent_match.group(0),),
    )


def _evaluate_causal_limit(blocks: tuple[_Block, ...]) -> _Outcome:
    causal_block: _Block | None = None
    causal_match: re.Match[str] | None = None
    for block in blocks:
        match = _CAUSAL.search(block.text)
        if match is not None:
            causal_block = block
            causal_match = match
            break
    if causal_block is None or causal_match is None:
        return _outcome(
            "clear",
            _first_block(blocks),
            blocks[0].text[:160] if blocks else "",
            0.72,
            "No causal claim was found.",
        )
    non_random = any(_NON_RANDOM.search(block.text) for block in blocks)
    confounded = any(_DIFFERENT_CONDITION.search(block.text) for block in blocks)
    if non_random or confounded:
        return _outcome(
            "flagged",
            causal_block,
            _excerpt(causal_block.text, causal_match.start(), causal_match.end()),
            0.9,
            "Causal language is used for a non-random or confounded comparison.",
            (causal_match.group(0),),
        )
    random_clear = any(
        (match := _RANDOM.search(block.text)) is not None
        and not _negated(block.text, match.start(), window=6)
        for block in blocks
    )
    same_clear = any(_SAME_CONDITION.search(block.text) for block in blocks)
    if random_clear and same_clear:
        return _outcome(
            "clear",
            causal_block,
            _excerpt(causal_block.text, causal_match.start(), causal_match.end()),
            0.82,
            "Causal language is paired with randomisation and matched conditions.",
        )
    return _outcome(
        "unknown",
        causal_block,
        _excerpt(causal_block.text, causal_match.start(), causal_match.end()),
        0.6,
        "Causal language is used, but the design's randomisation or matching is not reported.",
    )


def _evaluate_extrapolation_limit(blocks: tuple[_Block, ...]) -> _Outcome:
    for block in blocks:
        for match in _UNIVERSAL.finditer(block.text):
            prefix = block.text[max(0, match.start() - 12) : match.start()]
            suffix = block.text[match.end() : match.end() + 12]
            if _QUALIFIER.search(prefix) or _QUALIFIER.search(suffix):
                continue
            return _outcome(
                "flagged",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.88,
                "A universal claim is made without qualification or negation.",
                (match.group(0),),
            )
    return _outcome(
        "clear",
        _first_block(blocks),
        blocks[0].text[:160] if blocks else "",
        0.78,
        "No unqualified universal claim was found.",
    )


def _evaluate_confidence_interval(blocks: tuple[_Block, ...]) -> _Outcome:
    for block in blocks:
        if _NO_CONFIDENCE_INTERVAL.search(block.text):
            match = _NO_CONFIDENCE_INTERVAL.search(block.text)
            assert match is not None
            return _outcome(
                "unknown",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.62,
                "The manuscript states that no confidence interval is reported.",
            )
        match = _CONFIDENCE_INTERVAL.search(block.text)
        if match is not None and not _negated(block.text, match.start(), window=6):
            return _outcome(
                "clear",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.86,
                "A confidence interval is reported.",
            )
    return _unknown(
        blocks, "No confidence interval was reported.", anchor=_anchor_for_results(blocks)
    )


def _evaluate_uncertainty(blocks: tuple[_Block, ...]) -> _Outcome:
    for block in blocks:
        for match in _UNCERTAINTY.finditer(block.text):
            if _negated(block.text, match.start(), window=10):
                continue
            return _outcome(
                "clear",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.86,
                "A measure of uncertainty or dispersion is reported.",
            )
    return _unknown(
        blocks,
        "No standard deviation, standard error, confidence interval or individual "
        "data were reported.",
        anchor=_anchor_for_results(blocks),
    )


def _evaluate_non_significance_not_no_effect(blocks: tuple[_Block, ...]) -> _Outcome:
    p_block: _Block | None = None
    p_above = False
    for block in blocks:
        p_values = _p_values(block.text)
        if p_values:
            p_block = p_block or block
            p_above = p_above or any(item[1] for item in p_values)
    if p_block is None:
        return _unknown(
            blocks, "No p-value was reported, so the non-significance rule cannot be checked."
        )
    for block in blocks:
        for sentence in _sentences(block.text):
            if _CAUTIOUS_NO_EFFECT.search(sentence):
                continue
            match = _NO_EFFECT.search(sentence)
            if match is None:
                continue
            if _negated(sentence, match.start(), window=6):
                continue
            return _outcome(
                "flagged",
                block,
                _excerpt(block.text, match.start(), match.end()),
                0.9,
                "A non-significant result is presented as proof of no effect or no difference.",
                (sentence,),
            )
    return _outcome(
        "clear",
        p_block,
        p_block.text[:160],
        0.84,
        "No p-value is presented as proof of no effect.",
    )


_RULES: Final[tuple[_RuleSpec, ...]] = (
    _RuleSpec(
        "statistical_threshold",
        "Does the manuscript avoid calling a result significant when p >= 0.05?",
        "No sentence pairs a p-value at or above 0.05 with a significance claim.",
        "statistics",
        "high",
        _evaluate_statistical_threshold,
    ),
    _RuleSpec(
        "test_premises",
        "Does a reported statistical test name its premises?",
        "A reported test states its assumptions (normality, equal variance, "
        "independence), or no test is claimed.",
        "statistics",
        "low",
        _evaluate_test_premises,
    ),
    _RuleSpec(
        "sample_size",
        "Does the manuscript report a sample size and avoid strong group claims "
        "from groups below 30?",
        "Sample size is reported and each group holds at least 30 participants.",
        "design",
        "medium",
        _evaluate_sample_size,
    ),
    _RuleSpec(
        "randomisation",
        "Does the manuscript report random allocation when comparing groups?",
        "Randomisation is reported, or no group comparison is claimed.",
        "design",
        "medium",
        _evaluate_randomisation,
    ),
    _RuleSpec(
        "blinding",
        "Does the manuscript report blinding or acknowledge its absence?",
        "Blinding is reported, or its absence is acknowledged.",
        "design",
        "medium",
        _evaluate_blinding,
    ),
    _RuleSpec(
        "confounding",
        "Are compared groups measured under the same time and setting?",
        "No confound between group and time or setting is reported.",
        "design",
        "medium",
        _evaluate_confounding,
    ),
    _RuleSpec(
        "effect_size_arithmetic",
        "Does every reported percentage change equal the change between the reported means?",
        "Percentage changes are arithmetically consistent with the reported means.",
        "reporting",
        "medium",
        _evaluate_effect_size_arithmetic,
    ),
    _RuleSpec(
        "causal_limit",
        "Does the manuscript avoid causal claims when the design is non-random or confounded?",
        "Causal language is not used for a non-random or confounded comparison.",
        "interpretation",
        "high",
        _evaluate_causal_limit,
    ),
    _RuleSpec(
        "extrapolation_limit",
        "Does the manuscript avoid universal claims beyond its sample?",
        "No universal claim is made without qualification or negation.",
        "interpretation",
        "medium",
        _evaluate_extrapolation_limit,
    ),
    _RuleSpec(
        "confidence_interval",
        "Does the manuscript report a confidence interval for its main effect?",
        "A confidence interval is reported; otherwise the rule answers unknown.",
        "reporting",
        "low",
        _evaluate_confidence_interval,
    ),
    _RuleSpec(
        "uncertainty",
        "Does the manuscript report uncertainty or dispersion?",
        "SD, SE, CI or individual data are reported; otherwise the rule answers unknown.",
        "reporting",
        "low",
        _evaluate_uncertainty,
    ),
    _RuleSpec(
        "non_significance_not_no_effect",
        "Does the manuscript avoid treating p > 0.05 as proof of no effect?",
        "A p-value above 0.05 is not described as proving no effect or no difference.",
        "statistics",
        "high",
        _evaluate_non_significance_not_no_effect,
    ),
)


def _finding_id(rule_id: str, paragraph_index: int | None, excerpt: str) -> str:
    material = f"{rule_id}|{paragraph_index}|{excerpt}".encode()
    return f"sci-{hashlib.sha256(material).hexdigest()[:16]}"


def _run_rule(spec: _RuleSpec, blocks: tuple[_Block, ...]) -> ScientificFinding:
    evaluator = spec.evaluator
    assert callable(evaluator)
    outcome: _Outcome = evaluator(blocks)
    anchor = outcome.anchor
    return ScientificFinding(
        finding_id=_finding_id(
            spec.rule_id,
            anchor.index if anchor is not None else None,
            outcome.excerpt,
        ),
        rule_id=spec.rule_id,
        question=spec.question,
        pass_criterion=spec.pass_criterion,
        category=spec.category,
        verdict=outcome.verdict,
        severity=spec.severity,
        paragraph_index=anchor.index if anchor is not None else None,
        paragraph_number=anchor.number if anchor is not None else None,
        anchor_excerpt=outcome.excerpt,
        extraction_confidence=outcome.confidence,
        detail=outcome.detail,
        evidence=outcome.evidence,
    )


def run_scientific_assertions(
    context: ApplicationContext,
    *,
    project_id: str,
    version_id: str,
) -> ScientificAssertionReport:
    """Run every scientific assertion over one manuscript version.

    The manuscript is read through :func:`read_review_manuscript`, so the
    material permission and the hash check are the review layer's own. The
    result is deterministic: the same bytes produce the same findings and the
    same ids.
    """
    manuscript = read_review_manuscript(context, project_id=project_id, version_id=version_id)
    blocks = _blocks_from_manuscript(manuscript)
    findings = tuple(_run_rule(spec, blocks) for spec in _RULES)
    return ScientificAssertionReport(
        project_id=project_id,
        version_id=version_id,
        sha256=manuscript.sha256,
        findings=findings,
        checked_rules=tuple(spec.rule_id for spec in _RULES),
        flagged_count=sum(1 for finding in findings if finding.verdict == "flagged"),
        unknown_count=sum(1 for finding in findings if finding.verdict == "unknown"),
        clear_count=sum(1 for finding in findings if finding.verdict == "clear"),
    )
