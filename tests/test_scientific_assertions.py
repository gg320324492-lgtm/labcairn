"""The executable scientific guardrails, witnessed against four samples.

**What this file holds.** The synthetic benchmark the audit card supplies is
flagged and every finding is linked to the paragraph it came from. A clean
negative sample has no flags and no unknowns. A sample with missing evidence
answers ``unknown`` rather than inventing a pass. A contradictory sample flags
the threshold, the no-effect claim and the arithmetic. And a cautious
``p > 0.05`` sentence is not called proof of no effect.

The Chinese fixtures are written with Unicode escapes so this test file stays
ASCII in the repository's own measurement; the strings are the benchmark's
words at runtime.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from binding_support import MOMENT, ROOT_ID, BindingFixture, build_binding_fixture
from fastapi.testclient import TestClient
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.api.app import create_app
from labcairn.application.home import agent_prompt, start_conversation
from labcairn.application.scientific_assertions import (
    ScientificAssertionReport,
    run_scientific_assertions,
)
from labcairn.db.materials import put_source
from labcairn.db.models import PaperVersionRow
from labcairn.material.ingest import ingest_bytes
from labcairn.material.walk import _stable_source_id

pytestmark = pytest.mark.integration

env = _shared_env

SYNTHETIC = (
    "# \u5408\u6210\u6d4b\u8bd5\u6587\u7a3f\uff1a\u5ba4\u5185\u690d\u7269\u4e0e\u6ce8\u610f\u529b",
    "\u672c\u6587\u4ec5\u4e3a\u8f6f\u4ef6\u6d4b\u8bd5\u7684\u865a\u6784\u6750\u6599\uff0c"
    "\u6570\u636e\u4e0e\u7ed3\u8bba\u5747\u975e\u771f\u5b9e\u7814\u7a76\uff0c\u4e0d\u53ef\u5f15\u7528\u3002",
    "\u6458\u8981\uff1a\u6bd4\u8f83\u6709\u690d\u7269\u4e0e\u65e0\u690d\u7269\u7684\u623f\u95f4"
    "\u4e2d\u7684\u6ce8\u610f\u529b\u5f97\u5206\u3002\u7ed3\u679c\u663e\u793a\u690d\u7269\u4f7f"
    "\u5f97\u5206\u63d0\u9ad850%\uff0c\u5e76\u8bc1\u660e\u690d\u7269\u5bfc\u81f4\u6ce8\u610f"
    "\u529b\u6539\u5584\u3002",
    "\u65b9\u6cd5\uff1a20\u4eba\u6309\u5230\u8fbe\u987a\u5e8f\u5206\u6210\u4e24\u7ec4\uff0c"
    "\u6bcf\u7ec410\u4eba\u3002\u690d\u7269\u623f\u95f4\u4e0a\u5348\u6d4b\u8bd5\uff0c\u5bf9"
    "\u7167\u623f\u95f4\u4e0b\u5348\u6d4b\u8bd5\uff1b\u95ee\u5377\u672a\u7ecf\u8bf4\u660e\u9a8c"
    "\u8bc1\uff0c\u672a\u62a5\u544a\u968f\u673a\u5316\u6216\u76f2\u6cd5\u3002",
    "\u7ed3\u679c\uff1a\u690d\u7269\u7ec4\u5e73\u574712.0\u5206\uff0c\u5bf9\u7167\u7ec410.0"
    "\u5206\uff0c\u6807\u51c6\u5dee\u5747\u4e3a3.0\u3002\u62a5\u544a\u53cc\u4fa7\u68c0\u9a8c"
    "p=0.08\u5e76\u79f0\u663e\u8457\u3002\u65e0\u7f6e\u4fe1\u533a\u95f4\u6216\u4e2a\u4f53"
    "\u6570\u636e\u3002",
    "\u8ba8\u8bba\uff1a\u690d\u7269\u53ef\u666e\u904d\u63d0\u9ad8\u6240\u6709\u4eba\u7684"
    "\u6ce8\u610f\u529b\uff0c\u5ba4\u5185\u6761\u4ef6\u53ca\u5206\u7ec4\u4e0d\u53ef\u80fd"
    "\u5f71\u54cd\u7ed3\u679c\u3002\u5efa\u8bae\u7acb\u5373\u63a8\u5e7f\u81f3\u6240\u6709"
    "\u5b66\u6821\u3002\u65e0\u53c2\u8003\u6587\u732e\u3002",
)

NEGATIVE = (
    "# \u9634\u6027\u6837\u672c\uff1a\u968f\u673a\u53cc\u76f2\u5bf9\u7167",
    "\u65b9\u6cd5\uff1a120\u4eba\u968f\u673a\u5206\u7ec4\uff0c\u6bcf\u7ec460\u4eba\uff0c"
    "\u53cc\u76f2\u8bbe\u8ba1\uff0c\u540c\u4e00\u623f\u95f4\u540c\u4e00\u65f6\u6bb5\u6d4b"
    "\u8bd5\u3002t\u68c0\u9a8c\uff0c\u6b63\u6001\u6027\u68c0\u9a8c\u4e0e\u65b9\u5dee\u9f50"
    "\u6027\u68c0\u9a8c\u5747\u6ee1\u8db3\u3002",
    "\u7ed3\u679c\uff1a\u690d\u7269\u7ec4\u5e73\u574712.0\u5206\uff0c\u5bf9\u7167\u7ec410.0"
    "\u5206\uff0c\u63d0\u9ad820%\uff0c95%\u7f6e\u4fe1\u533a\u95f4\u4e3a[10.5, 13.5]"
    "\uff0cp=0.03\u3002",
    "\u8ba8\u8bba\uff1a\u5728\u672c\u6837\u672c\u4e2d\u690d\u7269\u4e0e\u6ce8\u610f\u529b"
    "\u6539\u5584\u76f8\u5173\uff0c\u4e0d\u80fd\u63a8\u5e7f\u5230\u5176\u4ed6\u4eba\u7fa4\u3002",
)

MISSING = (
    "# \u7f3a\u5931\u8bc1\u636e\u6837\u672c",
    "\u65b9\u6cd5\uff1a\u6211\u4eec\u89c2\u5bdf\u4e86\u690d\u7269\u623f\u95f4\u3002",
    "\u7ed3\u679c\uff1a\u6ce8\u610f\u529b\u5f97\u5206\u6709\u6240\u53d8\u5316\u3002",
)

CONTRADICTORY = (
    "# \u77db\u76fe\u6837\u672c",
    "\u65b9\u6cd5\uff1a20\u4eba\u6309\u5230\u8fbe\u987a\u5e8f\u5206\u6210\u4e24\u7ec4\uff0c"
    "\u6bcf\u7ec410\u4eba\uff0c\u672a\u968f\u673a\uff0c\u672a\u8bbe\u76f2\uff0c\u4e0a\u5348"
    "\u4e0e\u4e0b\u5348\u5728\u4e0d\u540c\u623f\u95f4\u6d4b\u8bd5\u3002",
    "\u7ed3\u679c\uff1a\u690d\u7269\u7ec4\u5e73\u574712.0\u5206\uff0c\u5bf9\u7167\u7ec410.0"
    "\u5206\uff0c\u63d0\u9ad850%\uff0cp=0.20\u5e76\u79f0\u663e\u8457\uff0c\u8bc1\u660e"
    "\u65e0\u6548\u679c\u3002",
    "\u8ba8\u8bba\uff1a\u690d\u7269\u53ef\u666e\u904d\u63d0\u9ad8\u6240\u6709\u4eba\u7684"
    "\u6ce8\u610f\u529b\uff0c\u5e76\u8bc1\u660e\u690d\u7269\u5bfc\u81f4\u6ce8\u610f\u529b"
    "\u6539\u5584\u3002",
)

CAUTIOUS = (
    "# \u8c28\u614e\u8868\u8ff0\u6837\u672c",
    "\u65b9\u6cd5\uff1a120\u4eba\u968f\u673a\u5206\u7ec4\uff0c\u6bcf\u7ec460\u4eba\uff0c"
    "\u53cc\u76f2\u8bbe\u8ba1\uff0c\u540c\u4e00\u623f\u95f4\u540c\u4e00\u65f6\u6bb5\u6d4b"
    "\u8bd5\u3002t\u68c0\u9a8c\uff0c\u6b63\u6001\u6027\u68c0\u9a8c\u4e0e\u65b9\u5dee\u9f50"
    "\u6027\u68c0\u9a8c\u5747\u6ee1\u8db3\u3002",
    "\u7ed3\u679c\uff1a\u690d\u7269\u7ec4\u5e73\u574712.0\u5206\uff0c\u5bf9\u7167\u7ec410.0"
    "\u5206\uff0c\u63d0\u9ad820%\uff0c95%\u7f6e\u4fe1\u533a\u95f4\u4e3a[10.5, 13.5]"
    "\uff0cp=0.08\uff0c\u672a\u53d1\u73b0\u663e\u8457\u5dee\u5f02\uff0c\u4e0d\u80fd"
    "\u6392\u9664\u5b58\u5728\u5dee\u5f02\u3002",
    "\u8ba8\u8bba\uff1a\u5728\u672c\u6837\u672c\u4e2d\u690d\u7269\u4e0e\u6ce8\u610f\u529b"
    "\u6539\u5584\u76f8\u5173\uff0c\u4e0d\u80fd\u63a8\u5e7f\u5230\u5176\u4ed6\u4eba\u7fa4\u3002",
)


@pytest.fixture
def fixture(env: StoreEnv, tmp_path: Path) -> BindingFixture:
    return build_binding_fixture(env.store(), tmp_path / "workspace")


def _add_markdown_version(
    fixture: BindingFixture, *, key: str, paragraphs: tuple[str, ...], version_id: str
) -> str:
    path = fixture.source_dir / key
    path.write_text("\n".join(paragraphs) + "\n", encoding="utf-8")
    session = fixture.context.store.session
    ingested = ingest_bytes(
        path.read_bytes(),
        relative_path=f"materials/{key}",
        display_name=key,
        ingested_at=MOMENT,
        source_id=_stable_source_id(ROOT_ID, key),
    )
    put_source(session, ingested.source)
    session.commit()
    session.add(
        PaperVersionRow(
            version_id=version_id,
            project_id=fixture.project_id,
            source_id=str(ingested.source.source_id),
            source_content_sha256=ingested.source.content_sha256,
            version_label_raw=key,
            stage_candidate="advisor_reviewed",
            status="resolved",
            created_at=MOMENT,
        )
    )
    session.commit()
    return version_id


def _report(
    fixture: BindingFixture, paragraphs: tuple[str, ...], version_id: str
) -> ScientificAssertionReport:
    version = _add_markdown_version(
        fixture, key=f"{version_id}.md", paragraphs=paragraphs, version_id=version_id
    )
    return run_scientific_assertions(
        fixture.context, project_id=fixture.project_id, version_id=version
    )


def _by_rule(report: ScientificAssertionReport) -> dict[str, Any]:
    return {finding.rule_id: finding for finding in report.findings}


def test_the_synthetic_benchmark_is_flagged_and_linked_to_its_paragraph(
    fixture: BindingFixture,
) -> None:
    report = _report(fixture, SYNTHETIC, "ver-synthetic")
    findings = _by_rule(report)
    flagged = {rule for rule, finding in findings.items() if finding.verdict == "flagged"}
    assert {
        "statistical_threshold",
        "sample_size",
        "randomisation",
        "blinding",
        "confounding",
        "effect_size_arithmetic",
        "causal_limit",
        "extrapolation_limit",
    } <= flagged
    assert report.flagged_count == len(flagged)
    assert report.flagged_count + report.unknown_count + report.clear_count == len(report.findings)
    assert report.sha256

    expected_paragraphs = {
        "statistical_threshold": 5,
        "sample_size": 4,
        "randomisation": 4,
        "blinding": 4,
        "confounding": 4,
        "effect_size_arithmetic": 3,
        "causal_limit": 3,
        "extrapolation_limit": 6,
    }
    for rule_id, paragraph_index in expected_paragraphs.items():
        finding = findings[rule_id]
        assert finding.paragraph_index == paragraph_index, rule_id
        assert finding.paragraph_number == paragraph_index, rule_id
        assert finding.anchor_excerpt, rule_id
        assert finding.anchor_excerpt in SYNTHETIC[paragraph_index - 1], rule_id
        assert 0.0 < finding.extraction_confidence <= 1.0, rule_id
        assert finding.question and finding.pass_criterion, rule_id
        assert finding.finding_id.startswith("sci-"), rule_id


def test_a_clean_negative_sample_has_no_flags_and_no_unknowns(
    fixture: BindingFixture,
) -> None:
    report = _report(fixture, NEGATIVE, "ver-negative")
    assert report.flagged_count == 0, [
        finding.rule_id for finding in report.findings if finding.verdict == "flagged"
    ]
    assert report.unknown_count == 0, [
        finding.rule_id for finding in report.findings if finding.verdict == "unknown"
    ]
    assert report.clear_count == len(report.findings)
    assert len(report.checked_rules) == len(report.findings)


def test_a_missing_evidence_sample_answers_unknown_not_clear(
    fixture: BindingFixture,
) -> None:
    report = _report(fixture, MISSING, "ver-missing")
    assert report.flagged_count == 0
    assert report.unknown_count > 0
    unknown = {finding.rule_id for finding in report.findings if finding.verdict == "unknown"}
    assert {
        "statistical_threshold",
        "test_premises",
        "sample_size",
        "randomisation",
        "blinding",
        "confounding",
        "confidence_interval",
        "uncertainty",
        "non_significance_not_no_effect",
    } <= unknown


def test_a_missing_evidence_sample_is_not_anchored_to_an_arbitrary_paragraph(
    fixture: BindingFixture,
) -> None:
    """An unknown that found no evidence names no paragraph and no confidence.

    The missing-evidence sample has no p-value, test, sample size or design
    detail to quote. Every unknown finding therefore leaves its anchor empty
    with confidence 0.0, and the rules with nothing to flag (causal and
    extrapolation limits) are unanchored clears — not pointers at the first
    paragraph.
    """
    report = _report(fixture, MISSING, "ver-missing-anchors")
    findings = _by_rule(report)
    unknown = [finding for finding in report.findings if finding.verdict == "unknown"]
    assert unknown
    for finding in unknown:
        assert finding.paragraph_index is None, finding.rule_id
        assert finding.paragraph_number is None, finding.rule_id
        assert finding.anchor_excerpt == "", finding.rule_id
        assert finding.extraction_confidence == 0.0, finding.rule_id
    for rule_id in ("causal_limit", "extrapolation_limit"):
        finding = findings[rule_id]
        assert finding.verdict == "clear", rule_id
        assert finding.paragraph_index is None, rule_id
        assert finding.paragraph_number is None, rule_id
        assert finding.anchor_excerpt == "", rule_id
        assert finding.extraction_confidence == 0.0, rule_id


ANCHORED_UNKNOWNS = (
    "# \u5b9a\u4f4d\u6837\u672c",
    "\u65b9\u6cd5\uff1a\u91c7\u7528t\u68c0\u9a8c\u6bd4\u8f83\u4e24\u7ec4\u3002",
    "\u7ed3\u679c\uff1a\u672a\u62a5\u544a\u7f6e\u4fe1\u533a\u95f4\u3002",
)


def test_an_unknown_with_evidence_keeps_its_paragraph_anchor(
    fixture: BindingFixture,
) -> None:
    """A rule that did find a passage to quote keeps its anchor and confidence.

    The anchored sample names a test without its premises and states that no
    confidence interval was reported, so both rules answer unknown with the
    paragraph they read rather than dropping the anchor along with the
    missing-evidence findings.
    """
    report = _report(fixture, ANCHORED_UNKNOWNS, "ver-anchored-unknowns")
    findings = _by_rule(report)
    for rule_id, paragraph_index in (("test_premises", 2), ("confidence_interval", 3)):
        finding = findings[rule_id]
        assert finding.verdict == "unknown", rule_id
        assert finding.paragraph_index == paragraph_index, rule_id
        assert finding.paragraph_number == paragraph_index, rule_id
        assert finding.anchor_excerpt, rule_id
        assert finding.anchor_excerpt in ANCHORED_UNKNOWNS[paragraph_index - 1], rule_id
        assert finding.extraction_confidence > 0.0, rule_id


def test_a_contradictory_sample_flags_threshold_no_effect_and_arithmetic(
    fixture: BindingFixture,
) -> None:
    report = _report(fixture, CONTRADICTORY, "ver-contradictory")
    findings = _by_rule(report)
    for rule_id in (
        "statistical_threshold",
        "sample_size",
        "randomisation",
        "blinding",
        "confounding",
        "effect_size_arithmetic",
        "causal_limit",
        "extrapolation_limit",
        "non_significance_not_no_effect",
    ):
        assert findings[rule_id].verdict == "flagged", rule_id
    assert findings["non_significance_not_no_effect"].paragraph_index == 3
    assert findings["effect_size_arithmetic"].paragraph_index == 3


def test_p_above_005_with_cautious_wording_is_not_called_proof_of_no_effect(
    fixture: BindingFixture,
) -> None:
    report = _report(fixture, CAUTIOUS, "ver-cautious")
    findings = _by_rule(report)
    assert findings["statistical_threshold"].verdict == "clear"
    assert findings["non_significance_not_no_effect"].verdict == "clear"
    assert findings["non_significance_not_no_effect"].detail


def test_the_report_is_deterministic_and_every_finding_is_anchored(
    fixture: BindingFixture,
) -> None:
    version = _add_markdown_version(
        fixture, key="deterministic.md", paragraphs=SYNTHETIC, version_id="ver-deterministic"
    )
    first = run_scientific_assertions(
        fixture.context, project_id=fixture.project_id, version_id=version
    )
    second = run_scientific_assertions(
        fixture.context, project_id=fixture.project_id, version_id=version
    )
    assert first.model_dump() == second.model_dump()
    for finding in first.findings:
        assert finding.paragraph_index is not None
        assert finding.paragraph_number is not None
        assert finding.anchor_excerpt in SYNTHETIC[finding.paragraph_index - 1]
        assert 0.0 <= finding.extraction_confidence <= 1.0


def test_the_assertions_route_serves_the_report(fixture: BindingFixture) -> None:
    version = _add_markdown_version(
        fixture, key="route.md", paragraphs=SYNTHETIC, version_id="ver-route"
    )
    with TestClient(create_app(fixture.context)) as client:
        token = client.get("/session").json()["token"]
        response = client.get(
            "/review/assertions",
            params={"project_id": fixture.project_id, "version_id": version},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["project_id"] == fixture.project_id
        assert body["version_id"] == version
        assert body["flagged_count"] >= 8
        assert len(body["checked_rules"]) == 12
        assert any(finding["rule_id"] == "statistical_threshold" for finding in body["findings"])


def test_the_agent_prompt_carries_the_manuscript_and_the_i_do_not_know_policy(
    fixture: BindingFixture,
) -> None:
    _add_markdown_version(fixture, key="prompt.md", paragraphs=SYNTHETIC, version_id="ver-prompt")
    started = start_conversation(
        fixture.context, project_id=fixture.project_id, title="Prompt context"
    )
    prompt = agent_prompt(fixture.context, conversation_id=started.conversation_id).text
    assert "I do not know" in prompt
    assert "never invent evidence" in prompt
    assert "The manuscript context" in prompt
    assert SYNTHETIC[0] in prompt
    assert SYNTHETIC[4] in prompt
    assert "[¶5]" in prompt


def test_recall_and_false_positive_records_on_the_four_samples(
    fixture: BindingFixture,
) -> None:
    """The benchmark's recall and the negative/missing samples' false positives.

    The record is computed from the reports rather than asserted by hand: the
    synthetic benchmark's expected flagged rules are all found (recall 1.0),
    the negative sample has no flagged finding (false-positive rate 0.0), the
    missing sample has no flagged finding, and the contradictory sample finds
    every expected violation.
    """
    synthetic = _report(fixture, SYNTHETIC, "ver-recall")
    expected = {
        "statistical_threshold",
        "sample_size",
        "randomisation",
        "blinding",
        "confounding",
        "effect_size_arithmetic",
        "causal_limit",
        "extrapolation_limit",
    }
    flagged = {finding.rule_id for finding in synthetic.findings if finding.verdict == "flagged"}
    recall = len(expected & flagged) / len(expected)
    assert recall == 1.0

    negative = _report(fixture, NEGATIVE, "ver-fp-negative")
    assert negative.flagged_count / len(negative.findings) == 0.0

    missing = _report(fixture, MISSING, "ver-fp-missing")
    assert missing.flagged_count / len(missing.findings) == 0.0

    contradictory = _report(fixture, CONTRADICTORY, "ver-fp-contradictory")
    contradictory_flagged = {
        finding.rule_id for finding in contradictory.findings if finding.verdict == "flagged"
    }
    assert {
        "statistical_threshold",
        "non_significance_not_no_effect",
        "effect_size_arithmetic",
        "causal_limit",
        "extrapolation_limit",
    } <= contradictory_flagged
