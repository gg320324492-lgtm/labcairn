"""The real-model suggestion loop, witnessed end to end.

**What is under test.** Phase 4 §7.2's loop, over the binding's own
three-case sample: the opinions the chain holds, a transport that answers,
and the suggestions that land in the workbench's own read. The witnesses
ask the questions the loop exists to answer:

* **End to end** — an opinion becomes a desensitised request, the request
  becomes a stored suggestion, and the stored suggestion is what
  ``GET /review/opinions`` reads back.
* **The budget stops the run and names itself** — a ceiling that fires
  mid-walk leaves the rest of the opinions unasked, and the run row says
  which stop fired.
* **A non-retryable failure is not retried** — the transport is asked
  once for the opinion, and the run falls back rather than asking again.
* **Spent retries fall back to the substitute, labelled** — the run row's
  model id and the suggestion rows' author both say ``substitute-model``.
* **An empty answer is an honest empty set** — recorded as no suggestion,
  never as a failure.
* **The request is desensitised** — the captured request body carries no
  author name, even though every fixture comment names one.
* **The desk's ask and the loop's spend** — the workbench spells its own
  approval body (``suggestionApprovalBody``), and these witnesses measure
  whether its bytes and the loop's ``suggestion_approval_use`` are one
  digest: they are for plain text and split for a credential-shaped one,
  which is the recorded gap in
  ``docs/acceptance/the-desk-ask-and-the-loop-spend-2026-12-03.md``.

The transport is a capturing stub: the same seam a real adapter satisfies,
with the requests it received kept for the witnesses to assert against.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
import sqlite3
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from binding_support import (
    EDITABLE_TEXT,
    MOMENT,
    PARAGRAPH_TEXT,
    SECOND_PARAGRAPH_TEXT,
    BindingFixture,
    build_binding_fixture,
)
from fastapi.testclient import TestClient
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.api.app import create_app
from labcairn.application.approvals import (
    ApprovalRequest,
    ApprovalUse,
    consume_approval,
    grant_approval,
    request_approval,
)
from labcairn.application.context import ApplicationContext
from labcairn.application.model_suggestions import (
    MODEL_SUGGESTION_MODE_REAL,
    MODEL_SUGGESTION_MODE_SUBSTITUTE,
    MODEL_SUGGESTION_PURPOSE,
    SUBSTITUTE_AUTHOR,
    ProviderSuggestionSource,
    SubstituteSuggestionSource,
    SubstituteTransport,
    SuggestionLoopConfig,
    _entry_from_record,
    desensitised_prompt,
    parse_grounded_answer,
    read_suggestion_run,
    suggest_for_version,
    suggestion_approval_use,
)
from labcairn.application.refusal import ApplicationRefusedError
from labcairn.core.ids import ApprovalId
from labcairn.core.providers.protocol import ModelRequest, UsageReport
from labcairn.core.providers.usage import Known, Unknown, UnknownReason
from labcairn.papers.feedback import FeedbackEvent, list_feedback_events, record_feedback
from labcairn.providers.errors import ProviderOutputTruncatedError
from labcairn.providers.redaction import _SHAPES, PLACEHOLDER, Redactor
from labcairn.runtime.operation import ApprovalState, compute_args_digest
from labcairn.security.capabilities import (
    CapabilityId,
    ModelRequestArgs,
    parse_args,
)
from labcairn.security.permissions import Grant

pytestmark = pytest.mark.integration

env = _shared_env

#: The destination the real run's transmit grant names. The grant covers
#: this destination and no other, which is what makes a destination
#: mismatch a refusal rather than a silent send.
DESTINATION = "api.test-provider.example"

#: The provider name the real run's approvals and requests share. The
#: digest the approval is bound to covers it, so a run that asked under one
#: provider and sent under another would be refused — which is the point.
PROVIDER = "test-provider"


class CapturingTransport:
    """A transport that answers every request and keeps what it was sent.

    The stub the witnesses drive instead of a provider: same seam, no
    credential, and a record of every request body so the desensitisation
    witness can assert against what actually left. ``answers`` are handed
    out one per call, the last one repeating when the run asks more than
    the script holds.
    """

    def __init__(
        self,
        *,
        model_id: str = "gpt-test-model",
        answers: list[str] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.model_id = model_id
        self._answers = list(answers) if answers is not None else None
        self._error = error
        self.requests: list[ModelRequest] = []
        self.calls = 0

    def send(self, request: ModelRequest) -> str:
        """Record the request, then answer or raise, as the script says."""
        self.requests.append(request)
        self.calls += 1
        if self._error is not None:
            raise self._error
        if self._answers is None:
            return "The method estimates the parameter theta."
        index = min(self.calls - 1, len(self._answers) - 1)
        return self._answers[index]


class _ReportingTransport(CapturingTransport):
    """A transport that also reports what the provider spent.

    The seam a real adapter presents: the answer, and the provider's own
    usage report for the call it just made. ``usage`` is what the provider
    reports on every call, and leaving it ``None`` makes the transport
    report nothing at all — the case the fallback estimate exists for.
    """

    def __init__(
        self,
        *,
        usage: UsageReport | None = None,
        model_id: str = "gpt-test-model",
        answers: list[str] | None = None,
    ) -> None:
        super().__init__(model_id=model_id, answers=answers)
        self._usage = usage

    def last_usage(self) -> UsageReport | None:
        """The provider's own report for the call just made."""
        return self._usage


class _HTTPStatusError(Exception):
    """A third-party-shaped exception: an HTTP status, duck-typed the way
    ``httpx.HTTPStatusError`` and ``pydantic_ai.ModelHTTPError`` both carry one.

    The loop's classification reads the status off the exception — 401 is
    an auth refusal and not retried; 500 is transient and retried — which
    is the same path a real provider error takes through
    :func:`classify_exception`.
    """

    def __init__(self, status_code: int) -> None:
        super().__init__(f"HTTP {status_code}")
        self.response = _ResponseStatus(status_code)


class _ResponseStatus:
    """The ``response.status_code`` the classifier duck-types on."""

    def __init__(self, status_code: int) -> None:
        self.status_code = status_code


def _failure(*, retryable: bool) -> Exception:
    """A transport failure of the retryability the caller asks for.

    A 500 is transient and retried; a 401 is an auth rejection and is not
    — the same request would be refused again, so retrying it would spend
    the budget on a foregone conclusion. The classification is the
    provider layer's own, read off the status the way a real error
    arrives.
    """
    return _HTTPStatusError(500 if retryable else 401)


def _grant_for(project_id: str, destination: str = DESTINATION) -> Grant:
    """The material-purpose transmit grant a real run is judged against.

    The same shape the model-call path's own witnesses hold, scoped to the
    fixture's project and to one destination.
    """
    return Grant(
        grant_id=f"grant-suggest-{project_id}",
        subject_ref=project_id,
        permission="external_transmit",
        purpose="transmit",
        scope=f"{project_id}/**",
        destination=destination,
        granted_by="Prof. Lin",
        granted_at=MOMENT,
        expires_at=None,
        state="active",
        withdrawn_at=None,
        withdrawn_by=None,
        withdrawal_reason=None,
    )


@pytest.fixture
def fixture(env: StoreEnv, tmp_path: Path) -> BindingFixture:
    """The binding's three-case sample: one workspace, one commented manuscript."""
    return build_binding_fixture(env.store(), tmp_path / "workspace")


@pytest.fixture
def commented(fixture: BindingFixture) -> BindingFixture:
    """The fixture with its comments recorded, so the chain holds opinions.

    The loop reads the opinions the chain holds; without this read the
    walk has nothing to walk, and a green run would mean nothing.
    """
    record_feedback(
        fixture.context,
        project_id=fixture.project_id,
        version_id=fixture.version_id,
        now=MOMENT,
    )
    fixture.context.store.session.commit()
    return fixture


@pytest.fixture
def client(commented: BindingFixture) -> Iterator[tuple[TestClient, str]]:
    """A client for the service, with the fixture's context behind it.

    The service carries no real-model backend — the substitute run needs
    none, and a real run against this service is refused by name, which is
    its own witness below.
    """
    context: ApplicationContext = commented.context
    app = create_app(context, event_source=_NoEvents())
    with TestClient(app) as wired:
        session = wired.get("/session")
        assert session.status_code == 200
        token = str(session.json()["token"])
        yield wired, token


class _NoEvents:
    """An event source that serves nothing: these witnesses call no stream.

    It satisfies the ``EventSource`` protocol's shape, and it is never
    reached - the suggestion-loop witnesses call no stream route.
    """

    def page(self, session: Any, request: Any) -> Any:
        raise NotImplementedError("these witnesses call no stream route")


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _opinions(client: TestClient, token: str, fixture: BindingFixture) -> list[dict[str, Any]]:
    """The workbench's own read, over the fixture's project and version."""
    response = client.get(
        "/review/opinions",
        params={"project_id": fixture.project_id, "version_id": fixture.version_id},
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    return list(response.json()["opinions"])


def _approvals_for(
    fixture: BindingFixture,
    model_id: str,
    *,
    style_lines: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Ask, grant, and return one approval per locatable opinion.

    The approvals are derived through the one derivation the loop spends
    against — the same ``suggestion_approval_use`` — so the question the
    fixture answered and the request the loop makes are the same request,
    digest and all.
    """
    approvals: dict[str, Any] = {}
    events = list_feedback_events(
        fixture.context, project_id=fixture.project_id, version_id=fixture.version_id
    )
    for event in events:
        if not event.comment_text.strip():
            continue
        if event.anchor_text is None or not event.anchor_text.strip():
            continue
        asked = request_approval(
            fixture.context,
            ApprovalRequest(
                use=suggestion_approval_use(
                    fixture.context,
                    event,
                    provider=PROVIDER,
                    model=model_id,
                    style_lines=style_lines,
                ),
                expires_at=MOMENT.replace(year=2027),
            ),
        )
        grant_approval(fixture.context, asked.approval.approval_id, now=MOMENT)
        approvals[event.feedback_id] = asked.approval.approval_id
    fixture.context.store.session.commit()
    return approvals


def _run_real(
    fixture: BindingFixture,
    transport: CapturingTransport,
    *,
    run_id: str,
    config: SuggestionLoopConfig | None = None,
) -> Any:
    """A real run over the fixture's opinions, with one approval per opinion."""
    return suggest_for_version(
        fixture.context,
        run_id=run_id,
        project_id=fixture.project_id,
        version_id=fixture.version_id,
        mode=MODEL_SUGGESTION_MODE_REAL,
        provider=PROVIDER,
        transport=transport,
        approvals=_approvals_for(fixture, transport.model_id),
        grants=[_grant_for(fixture.project_id)],
        destination=DESTINATION,
        config=config,
    )


# --------------------------------------------------------------------------- #
# end to end: opinion → request → suggestion → read back
# --------------------------------------------------------------------------- #


def test_a_slow_suggestion_transport_does_not_hold_the_write_lock(
    commented: BindingFixture, client: tuple[TestClient, str], env: StoreEnv
) -> None:
    """A suggestion run releases the write lock before its transport blocks."""
    wired, _token = client
    warm = wired.get("/task")
    assert warm.status_code == 200, warm.text

    entered = threading.Event()
    release = threading.Event()

    class SlowTransport(CapturingTransport):
        def send(self, request: ModelRequest) -> str:
            entered.set()
            release.wait(10.0)
            return super().send(request)

    transport = SlowTransport()
    outcome: dict[str, object] = {}

    def run() -> None:
        try:
            outcome["run"] = _run_real(commented, transport, run_id="run-slow-lock")
        except BaseException as error:
            outcome["error"] = f"{type(error).__name__}: {error}"

    thread = threading.Thread(target=run)
    thread.start()
    try:
        assert entered.wait(10.0), "the suggestion transport was not reached"
        probe = sqlite3.connect(str(env.db_path), timeout=0.25, isolation_level=None)
        try:
            probe.execute("BEGIN IMMEDIATE")
            probe.rollback()
        finally:
            probe.close()
        started = time.perf_counter()
        response = wired.get("/task")
        elapsed_ms = (time.perf_counter() - started) * 1000
        assert response.status_code == 200, response.text
        assert elapsed_ms < 100.0, (
            f"GET /task waited {elapsed_ms:.1f} ms while a suggestion transport was "
            "blocked; the write lock must be released before the transport is called"
        )
    finally:
        release.set()
        thread.join(timeout=15.0)
    assert "error" not in outcome, outcome.get("error")
    assert outcome.get("run") is not None


def test_a_substitute_run_records_suggestions_the_workbench_reads(
    commented: BindingFixture, client: tuple[TestClient, str]
) -> None:
    """The loop's whole path: opinion in, stored suggestion out, workbench shows it.

    The substitute source answers both locatable opinions; the unplaceable
    third has no passage to rewrite, is left out of the walk and is counted
    as skipped rather than pretended handled or silently dropped. What the
    loop records is what ``GET /review/opinions`` reads — one store, two
    surfaces, the same bytes.
    """
    wired, token = client
    run = suggest_for_version(
        commented.context,
        run_id="run-sub-1",
        project_id=commented.project_id,
        version_id=commented.version_id,
        mode=MODEL_SUGGESTION_MODE_SUBSTITUTE,
    )
    assert run.mode == MODEL_SUGGESTION_MODE_SUBSTITUTE
    assert run.model_id == SUBSTITUTE_AUTHOR
    assert run.suggestions_recorded == 2, (
        "the sample holds two locatable opinions, and the substitute answers both"
    )
    assert run.stopped_reason is None, "a walk that runs out of opinions stops for no reason"
    assert run.opinions_skipped == 1, "the unplaceable opinion is counted as skipped, not lost"
    assert run.requests_made == 2

    opinions = _opinions(wired, token, commented)
    with_suggestions = [o for o in opinions if o["suggestion"] is not None]
    assert len(with_suggestions) == 2
    for opinion in with_suggestions:
        assert opinion["suggestion"]["author"] == SUBSTITUTE_AUTHOR
        # The seam's unit is the whole paragraph: the stored old_text is
        # the paragraph the anchor sits in, not the anchor's substring.
        assert opinion["suggestion"]["old_text"] in (PARAGRAPH_TEXT, SECOND_PARAGRAPH_TEXT)
        # **The stand-in writes in the interface's language.** This text
        # lands in a Chinese manuscript, so an English instruction sentence
        # is a sentence no model would have written and no reader asked for;
        # D-4 recorded that cost and this is it removed.
        assert "依据审稿意见改写：" in opinion["suggestion"]["new_text"]  # noqa: RUF001
        assert "revised to address the comment" not in opinion["suggestion"]["new_text"]


def test_a_pending_decision_without_needs_evidence_is_still_undecided(
    commented: BindingFixture,
) -> None:
    """The desk's *pending* choice is not a standing decision, so the loop asks.

    A decision stands unless it is ``pending`` without ``needs_evidence``;
    that one is still open, matching the desk's :func:`standingVerdict`.
    """
    from labcairn.application.review import record_review_decision

    events = [
        event
        for event in list_feedback_events(
            commented.context,
            project_id=commented.project_id,
            version_id=commented.version_id,
        )
        if event.comment_text.strip()
        and event.anchor_text is not None
        and event.anchor_text.strip()
    ]
    assert len(events) == 2, "the sample holds two locatable opinions"
    record_review_decision(
        commented.context,
        project_id=commented.project_id,
        feedback_id=events[0].feedback_id,
        verdict="pending",
        operator="Dr. Chen",
        needs_evidence=False,
    )

    run = suggest_for_version(
        commented.context,
        run_id="run-undecided-pending",
        project_id=commented.project_id,
        version_id=commented.version_id,
        mode=MODEL_SUGGESTION_MODE_SUBSTITUTE,
    )
    assert run.suggestions_recorded == 2
    assert run.requests_made == 2
    assert run.opinions_skipped == 1, "only the unplaceable opinion is skipped"


def test_a_suggestion_run_skips_opinions_that_already_stand_decided(
    commented: BindingFixture, client: tuple[TestClient, str]
) -> None:
    """A decided opinion is not asked about again, and is counted as skipped.

    Regenerating a suggestion for a rejected opinion, or for one marked
    needs-evidence, would overwrite the reviewer's standing decision. The
    loop skips those opinions before spending any request, and the run row
    records them in ``opinions_skipped`` rather than silently dropping them.
    """
    from labcairn.application.review import record_review_decision

    wired, token = client
    events = [
        event
        for event in list_feedback_events(
            commented.context,
            project_id=commented.project_id,
            version_id=commented.version_id,
        )
        if event.comment_text.strip()
        and event.anchor_text is not None
        and event.anchor_text.strip()
    ]
    assert len(events) == 2, "the sample holds two locatable opinions"
    record_review_decision(
        commented.context,
        project_id=commented.project_id,
        feedback_id=events[0].feedback_id,
        verdict="rejected",
        operator="Dr. Chen",
    )
    record_review_decision(
        commented.context,
        project_id=commented.project_id,
        feedback_id=events[1].feedback_id,
        verdict="pending",
        operator="Dr. Chen",
        needs_evidence=True,
    )

    run = suggest_for_version(
        commented.context,
        run_id="run-decided-skip",
        project_id=commented.project_id,
        version_id=commented.version_id,
        mode=MODEL_SUGGESTION_MODE_SUBSTITUTE,
    )
    assert run.suggestions_recorded == 0
    assert run.requests_made == 0
    assert run.opinions_skipped == 3, "the two decided opinions and the unplaceable one"
    assert run.stopped_reason is None
    opinions = _opinions(wired, token, commented)
    assert all(opinion["suggestion"] is None for opinion in opinions)


def test_a_source_lands_the_edit_on_the_paragraph_the_anchor_names() -> None:
    """An anchor past paragraph 0 is converted, not handed over verbatim.

    **The two coordinates are different and the source is where they
    meet.** The chain stores the reader's 0-based index into ``w:p``;
    :class:`~labcairn.editing.drafts.ApprovedEdit` names the seam's 1-based
    ordinal. An anchor at 0-based 3 is the manuscript's fourth paragraph,
    and both sources must say so — and take ``old_text`` from that same
    fourth paragraph, or the seam would splice a self-consistent edit into
    the wrong place.

    **What makes this red:** either source handing the raw anchor number
    through (the pilot's ``expected 8, actual 7``). The fixture anchors at
    0 in every end-to-end witness, where ``anchor or 1`` and ``0 + 1``
    agree; this witness is deliberately anchored past it.
    """
    paragraphs = (
        "The first paragraph.",
        "The second paragraph.",
        "The third paragraph.",
        "The paragraph the advisor commented on.",
    )
    event = _template_event("Please cite the source of this value.", "the advisor commented on")
    event = dataclasses.replace(event, anchor_paragraph=3)

    substitute = SubstituteSuggestionSource()
    substitute.bind_paragraphs(paragraphs)
    edit = substitute(event)
    assert edit is not None
    assert edit.paragraph == 4, "the seam's ordinal for the reader's index 3"
    assert edit.old_text == paragraphs[3], "the text comes from the anchored paragraph"

    provider = ProviderSuggestionSource(
        CapturingTransport(answers=["The paragraph the advisor commented on, revised."])
    )
    provider.bind_paragraphs(paragraphs)
    proposed = provider(event)
    assert proposed is not None
    assert proposed.paragraph == 4
    assert proposed.old_text == paragraphs[3]


def test_the_substitute_transport_answers_in_the_interfaces_language() -> None:
    """The stand-in's template is Chinese, and carries only the request's comment.

    The transport is handed the desensitised request — the bytes the real
    model would have received — and answers deterministically. The answer's
    words are Chinese, and what it names is the comment parsed out of that
    request: no author, no passage it was not given, nothing invented.
    """
    comment = "请补充数据来源。"
    event = _template_event(comment, EDITABLE_TEXT)
    prompt = desensitised_prompt(event, redactor=Redactor())
    answer = SubstituteTransport().send(ModelRequest(prompt=prompt))
    assert answer.startswith("请依据审稿意见改写所锚定的段落。")
    assert comment in answer
    assert "Rewrite the anchored passage" not in answer
    assert "Prof. Lin" not in answer


def test_a_real_run_spends_one_approval_per_opinion_and_records_the_answer(
    commented: BindingFixture, client: tuple[TestClient, str]
) -> None:
    """A real run asks the wired transport and stores what it said, as ``model:<id>``.

    One digest-bound approval per opinion — the consent the caller presents
    is the consent the loop spends — and the stored suggestion's author
    names the model that answered, not the substitute.
    """
    wired, token = client
    transport = CapturingTransport()
    run = _run_real(commented, transport, run_id="run-real-1")
    assert run.mode == MODEL_SUGGESTION_MODE_REAL
    assert run.model_id == transport.model_id
    assert run.suggestions_recorded == 2
    assert len(transport.requests) == 2, "one desensitised request per locatable opinion"
    assert run.stopped_reason is None

    opinions = _opinions(wired, token, commented)
    answered = [o for o in opinions if o["suggestion"] is not None]
    assert len(answered) == 2
    for opinion in answered:
        assert opinion["suggestion"]["author"] == f"model:{transport.model_id}"
        assert "theta" in opinion["suggestion"]["new_text"]


def test_a_labelled_answer_keeps_its_grounds_and_drops_the_labels(
    commented: BindingFixture, client: tuple[TestClient, str]
) -> None:
    """The prompt asks for grounds; the answer's reason is stored and served.

    The transport answers in the shape the prompt asks for — a ``GROUNDS:``
    line and a ``REPLACEMENT:`` line. The stored replacement is the passage
    without either label, and the store keeps the model's own reason beside
    it. The wire serves that reason on the suggestion, so the desk can draw
    it under the rewrite it belongs to.
    """
    wired, token = client
    reply = "GROUNDS: 补充一处引文即可回答这条意见。\nREPLACEMENT: 修改后的整段文字，补上了引文。"  # noqa: RUF001
    transport = CapturingTransport(answers=[reply, reply])
    _run_real(commented, transport, run_id="run-grounds-1")
    assert "GROUNDS:" in transport.requests[0].prompt, (
        "the request asks for the labelled answer the loop parses"
    )
    opinions = _opinions(wired, token, commented)
    answered = [o["suggestion"] for o in opinions if o["suggestion"] is not None]
    assert len(answered) == 2
    for suggestion in answered:
        assert suggestion["new_text"] == "修改后的整段文字，补上了引文。"  # noqa: RUF001
        assert suggestion["grounds"] == "补充一处引文即可回答这条意见。"


def test_an_answer_without_the_labels_degrades_to_no_grounds(
    commented: BindingFixture, client: tuple[TestClient, str]
) -> None:
    """A model that ignores the instruction is not repaired, and not refused.

    Its whole answer is the replacement, and the grounds are ``None`` — an
    honest absence. The witness exists because an invented grounds is worse
    than none: the desk draws nothing, rather than a reason the model never
    gave.
    """
    wired, token = client
    plain = "这是一段直接给出的改写，没有标注。"  # noqa: RUF001
    transport = CapturingTransport(answers=[plain, plain])
    _run_real(commented, transport, run_id="run-grounds-2")
    opinions = _opinions(wired, token, commented)
    answered = [o["suggestion"] for o in opinions if o["suggestion"] is not None]
    assert len(answered) == 2
    for suggestion in answered:
        assert suggestion["new_text"] == plain
        assert suggestion["grounds"] is None


def test_the_grounds_parser_keeps_what_it_cannot_read_as_the_replacement() -> None:
    """Malformed answers are kept whole with no reason, never half-parsed.

    A ``GROUNDS:`` label after the replacement is not a reason, and a
    missing ``REPLACEMENT:`` means the shape was never answered. Both are
    the same honest outcome: the answer stands as text and no claim is made
    about why.
    """
    assert parse_grounded_answer("整段文字") == (None, "整段文字")
    assert parse_grounded_answer("REPLACEMENT: 新段\n第二行") == (None, "新段\n第二行")
    assert parse_grounded_answer("REPLACEMENT: 新段\nGROUNDS: 迟到的理由") == (
        None,
        "新段\nGROUNDS: 迟到的理由",
    )
    assert parse_grounded_answer("GROUNDS: \nREPLACEMENT: 新段") == (None, "新段")


# --------------------------------------------------------------------------- #
# the budget stops the run, and names itself
# --------------------------------------------------------------------------- #


def test_the_request_budget_stops_the_walk_and_names_the_stop(
    commented: BindingFixture,
) -> None:
    """A one-request ceiling answers the first opinion and skips the rest.

    The ceiling is checked before each call, so the overshoot is zero
    requests: the source is asked once, the second opinion is recorded as
    skipped, the unplaceable third is counted as skipped too, and the run
    row says ``request_budget``.
    """
    run = suggest_for_version(
        commented.context,
        run_id="run-budget-1",
        project_id=commented.project_id,
        version_id=commented.version_id,
        mode=MODEL_SUGGESTION_MODE_SUBSTITUTE,
        config=SuggestionLoopConfig(max_requests=1),
    )
    assert run.stopped_reason == "request_budget"
    assert run.suggestions_recorded == 1
    assert run.opinions_skipped == 2
    assert run.requests_made == 1, "the overshoot is zero requests, not one"


def test_the_token_budget_stops_the_walk_and_names_the_stop(
    commented: BindingFixture,
) -> None:
    """A token ceiling the first answer crosses stops the walk under ``token_budget``.

    The estimate is the figure the ceiling is checked against — the seam
    returns text, not usage — and the row records the estimate as an
    estimate, never as a measured count. The second locatable opinion is
    stopped by the ceiling and the unplaceable third is counted as skipped.
    """
    run = suggest_for_version(
        commented.context,
        run_id="run-budget-2",
        project_id=commented.project_id,
        version_id=commented.version_id,
        mode=MODEL_SUGGESTION_MODE_SUBSTITUTE,
        config=SuggestionLoopConfig(max_tokens=10),
    )
    assert run.stopped_reason == "token_budget"
    assert run.tokens_estimated > 10
    assert run.suggestions_recorded == 1
    assert run.opinions_skipped == 2


# --------------------------------------------------------------------------- #
# what the provider reported, and what was counted
# --------------------------------------------------------------------------- #


def test_the_token_ceiling_is_checked_against_the_provider_s_own_report(
    commented: BindingFixture,
) -> None:
    """A ceiling the provider's report crosses stops the walk; the estimate would not.

    The pilot measured the gap this closes. A 1,666-character answer was
    reported as 6,089 output tokens — 3.65 tokens per character — and the
    factor moved between 1.25 and 6.75 across the round's own calls
    (``docs/acceptance/LC-P4-PILOT-real-request-2026-11-25.md`` §8.4), so a
    ceiling written from characters is written from a number that moves by
    nearly a factor of three. A ceiling of 1,000 tokens is crossed by the
    provider's report and not by the character count.

    **What makes this red:** a loop that counts the estimate instead of the
    report. The transport reports 6,089 output tokens, the character count
    for the same answer is a few hundred, and the run must stop on the
    report. The second locatable opinion is stopped by the ceiling and the
    unplaceable third is counted as skipped.
    """
    transport = _ReportingTransport(
        usage=UsageReport(input_tokens=Known(506), output_tokens=Known(6089))
    )
    run = _run_real(
        commented,
        transport,
        run_id="run-usage-report",
        config=SuggestionLoopConfig(max_tokens=1000),
    )
    assert run.stopped_reason == "token_budget"
    assert run.suggestions_recorded == 1
    assert run.opinions_skipped == 2
    assert run.tokens_measured == 6595
    assert run.tokens_estimated == 6595, "the run's token figure is the provider's report"
    assert run.token_origin == "measured"


def test_a_truncated_answers_spend_is_measured_on_its_failed_entry(
    commented: BindingFixture,
) -> None:
    """A refusal that carries the provider's report records the spend, not a zero.

    **Why this is watched.** The adapter refuses a length-limited answer, and
    it reads the provider's usage before it does — 2026-12-08 measured the
    opposite: the spend of the one authorised request was recorded as 0
    because the report was read after the refusal
    (``LC-P4-PILOT-G2-3-real-run-2026-12-08.md`` §4). The failed entry is
    where a reader looks for what an opinion cost, and it says *estimated 160*
    for a call the provider priced at 6,595.

    **What is asserted.** The entry for the refused opinion reports the
    provider's own counts as measured, and its `detail` still names the
    truncation — the spend is recorded *beside* the refusal, not instead of it.

    Red when: ``_refused_usage`` stops reading the error's report, or the
    adapter stops carrying it.
    """
    usage = UsageReport(input_tokens=Known(506), output_tokens=Known(6089))
    transport = CapturingTransport(
        error=ProviderOutputTruncatedError(
            max_output_tokens=6089,
            finish_reason="length",
            usage=usage,
        )
    )
    run = _run_real(commented, transport, run_id="run-truncated-usage")

    failed = [entry for entry in run.requests if entry.outcome == "failed"]
    assert failed, "the refusal is recorded as a failure, not papered over"
    assert failed[0].detail == "provider_output_truncated"
    assert failed[0].tokens_measured == 6595, (
        "the provider reported this call's usage and the entry must carry it"
    )
    assert run.tokens_measured >= 6595, "the run's account holds what the call cost"


def test_a_real_runs_substitute_entry_does_not_read_as_an_approval_spent(
    commented: BindingFixture,
) -> None:
    """The fallback's entry spent nothing, and the run's count says one.

    **Why this is watched.** A real run that falls back records two entries
    for one opinion: the real request that failed, and the local substitute
    that answered. The substitute's entry names no approval because no
    approval paid for it — the ledger holds exactly one consumed approval
    for the run. Reading the run's *mode* instead of the entry's own
    *source* made the route's account read 2 where the ledger held 1
    (``LC-P4-PILOT-G2-3-real-run-2026-12-08.md`` §8).

    Red when: ``_approval_spent`` falls back to the run's mode for an entry
    whose source is the substitute.
    """
    usage = UsageReport(input_tokens=Known(506), output_tokens=Known(6089))
    transport = CapturingTransport(
        error=ProviderOutputTruncatedError(
            max_output_tokens=6089,
            finish_reason="length",
            usage=usage,
        )
    )
    run = _run_real(commented, transport, run_id="run-fallback-not-spent")

    substitutes = [entry for entry in run.requests if entry.source == SUBSTITUTE_AUTHOR]
    assert substitutes, "the truncated answer falls back to the local substitute"
    assert substitutes[0].approval_id is None
    assert substitutes[0].approval_spent is False, (
        "the substitute asked nobody: no approval paid for its entry"
    )
    spent = [entry for entry in run.requests if entry.approval_spent]
    assert len(spent) == 1, (
        "the run made one real request and the ledger holds one consumed "
        "approval; the account must say one, not one per entry"
    )


def test_a_run_whose_provider_reported_nothing_is_recorded_as_an_estimate(
    commented: BindingFixture,
) -> None:
    """A transport that reports nothing leaves the run's tokens an estimate.

    **What makes this red:** a run that called its estimate a measurement.
    The origin would read ``measured`` for tokens nobody measured, and a
    reader would take the figure for a report.
    """
    transport = CapturingTransport()
    run = _run_real(commented, transport, run_id="run-usage-estimated")
    assert run.tokens_measured == 0
    assert run.tokens_estimated > 0
    assert run.token_origin == "estimated"


def test_the_run_records_the_provider_s_report_and_not_the_estimate(
    commented: BindingFixture,
) -> None:
    """The estimate is a fallback: it is not added on top of a measurement.

    **What makes this red:** a spend that counted the estimate for a side
    the provider had already reported. The total would be the report and
    the estimate added together, and the run would be charged twice for
    one call.
    """
    transport = _ReportingTransport(
        usage=UsageReport(input_tokens=Known(506), output_tokens=Known(6089))
    )
    run = _run_real(commented, transport, run_id="run-usage-measured")
    assert run.requests_made == len(transport.requests)
    assert run.tokens_measured == 6595 * run.requests_made
    assert run.tokens_estimated == run.tokens_measured, (
        "the estimate was not used: the provider reported every side"
    )
    assert run.token_origin == "measured"


def test_a_half_reported_response_is_recorded_as_mixed(
    commented: BindingFixture,
) -> None:
    """The provider reported the input and not the output: the run is mixed.

    **What makes this red:** a spend that dropped the unreported side
    instead of falling back to the estimate for it, or one that called the
    whole run ``measured`` when half of it was counted by LabCairn.
    """
    transport = _ReportingTransport(
        usage=UsageReport(
            input_tokens=Known(506),
            output_tokens=Unknown(UnknownReason.PROVIDER_OMITTED),
        )
    )
    run = _run_real(commented, transport, run_id="run-usage-mixed")
    assert run.token_origin == "mixed"
    assert run.tokens_measured == 506 * run.requests_made
    assert run.tokens_estimated > run.tokens_measured, (
        "the estimated part is counted beside the measured one"
    )


def test_each_request_entry_says_which_of_its_tokens_were_measured(
    commented: BindingFixture,
) -> None:
    """The entries carry the split, not only the run.

    **What makes this red:** an entry that recorded the total alone. A
    reader of one request would see a figure and could not tell whether
    the provider reported it.
    """
    transport = _ReportingTransport(
        usage=UsageReport(input_tokens=Known(506), output_tokens=Known(6089))
    )
    run = _run_real(commented, transport, run_id="run-usage-entries")
    assert run.requests
    for entry in run.requests:
        assert entry.tokens_measured == 6595
        assert entry.tokens_estimated == 6595


def test_the_row_keeps_the_split_between_what_was_measured_and_what_was_counted(
    commented: BindingFixture,
) -> None:
    """The persisted entry carries the split, so a read-back can rebuild it.

    **What makes this red:** an entry written without the measured part.
    The read-back would rebuild the run as an estimate, and a run the
    provider had measured would be recorded as a count of characters.
    """
    transport = _ReportingTransport(
        usage=UsageReport(input_tokens=Known(506), output_tokens=Known(6089))
    )
    _run_real(commented, transport, run_id="run-usage-row")

    from labcairn.db.models import ModelSuggestionRunRow

    row = commented.context.store.session.get(ModelSuggestionRunRow, "run-usage-row")
    assert row is not None
    assert row.requests_json
    for record in row.requests_json:
        assert record["tokens_measured"] == 6595
        assert record["tokens_estimated"] == 6595


def test_a_run_read_back_says_what_was_measured(commented: BindingFixture) -> None:
    """The read-back run carries the split it was written with.

    **What makes this red:** a read-back that dropped the measured part.
    The record would read as an estimate after the fact, and the run's own
    account would differ from the one the reader is shown.
    """
    transport = _ReportingTransport(
        usage=UsageReport(input_tokens=Known(506), output_tokens=Known(6089))
    )
    run = _run_real(commented, transport, run_id="run-usage-readback")
    read = read_suggestion_run(commented.context, "run-usage-readback")
    assert read.tokens_measured == run.tokens_measured
    assert read.tokens_estimated == run.tokens_estimated
    assert read.token_origin == run.token_origin


# --------------------------------------------------------------------------- #
# failure classification, retry and fallback
# --------------------------------------------------------------------------- #


def test_a_non_retryable_failure_is_not_retried_and_falls_back(
    commented: BindingFixture,
) -> None:
    """An auth refusal is asked once and never again — the same request would refuse again.

    The transport's call count is the witness: one request, not three and
    not one per opinion. The first opinion's auth refusal spends the real
    model's chance — the run falls back to the substitute and stays there,
    so the second opinion is answered locally without asking a model whose
    credential was just rejected. The substitute answers under its own
    name; the real model's failure is recorded, not papered over.
    """
    transport = CapturingTransport(error=_failure(retryable=False))
    run = _run_real(commented, transport, run_id="run-auth-1")
    assert len(transport.requests) == 1, (
        "one attempt: a non-retryable failure is not retried, and the run "
        "does not ask the rejected credential again"
    )
    assert run.model_id == SUBSTITUTE_AUTHOR, "the run row names the model that answered"
    assert run.suggestions_recorded == 2, "the substitute answered both opinions"
    assert run.stopped_reason is None
    # **The classification's remedy travels with the retryability.** A 401 is
    # not retryable, and retrying is not what the reader should do about it:
    # the credential or the endpoint has to change first. The stored entry
    # carries the class name, not a sentence, and it survives the row — a
    # reader who asks the run afterwards is told what to do, not only that
    # the failure was final.
    failed = [entry for entry in run.requests if entry.outcome == "failed"]
    assert failed, "the real model's refusal is recorded, not papered over"
    assert failed[0].retryable is False
    assert failed[0].user_action == "settings", (
        "an auth rejection's remedy is a settings change, and the entry carries it"
    )
    stored_failed = [
        entry
        for entry in read_suggestion_run(commented.context, "run-auth-1").requests
        if entry.outcome == "failed"
    ]
    assert stored_failed[0].user_action == "settings", (
        "the remedy is read back from the stored request record"
    )


def test_spent_retries_fall_back_to_a_labelled_substitute(
    commented: BindingFixture, client: tuple[TestClient, str]
) -> None:
    """After the retry budget is spent, the substitute answers, and says so twice.

    The run row's model id becomes the substitute's, and every suggestion
    the fallback recorded carries the substitute author. **A substitute
    output that could be read as the real model's answer is the defect
    this witness exists to make impossible.**
    """
    wired, token = client
    transport = CapturingTransport(error=_failure(retryable=True))
    run = _run_real(
        commented,
        transport,
        run_id="run-fallback-1",
        config=SuggestionLoopConfig(retry_attempts=2),
    )
    assert len(transport.requests) == 3, (
        "the first opinion spent its three attempts; the run then fell back "
        "and stayed fallen back, so the second opinion was never asked"
    )
    assert run.model_id == SUBSTITUTE_AUTHOR, "the run row names the model that answered"
    assert run.suggestions_recorded == 2

    opinions = _opinions(wired, token, commented)
    answered = [o for o in opinions if o["suggestion"] is not None]
    assert len(answered) == 2
    for opinion in answered:
        assert opinion["suggestion"]["author"] == SUBSTITUTE_AUTHOR


def test_consecutive_failures_stop_the_run_and_name_the_stop(
    commented: BindingFixture,
) -> None:
    """The failure ceiling fires after the opinion that exhausted it; the rest are skipped.

    The sample holds two locatable opinions and the ceiling is one: the
    first exhausted opinion fires the stop, the second is recorded as
    skipped rather than asked, and the unplaceable third is counted as
    skipped too.
    """
    transport = CapturingTransport(error=_failure(retryable=True))
    run = _run_real(
        commented,
        transport,
        run_id="run-stop-1",
        config=SuggestionLoopConfig(max_consecutive_failures=1, retry_attempts=0),
    )
    assert run.stopped_reason == "consecutive_failures"
    assert run.opinions_skipped == 2
    assert run.suggestions_recorded == 0


# --------------------------------------------------------------------------- #
# the honest empty set
# --------------------------------------------------------------------------- #


def test_an_empty_answer_is_recorded_as_no_suggestion(
    commented: BindingFixture, client: tuple[TestClient, str]
) -> None:
    """An answer that changes nothing is the model's honest no, not a failure.

    The transport answers with one passage verbatim and then with the empty
    string; the loop records no suggestion and no failure, and the run
    finishes with the reason it finished: the opinions ran out. The two
    locatable opinions were asked, and neither produced an edit.
    """
    wired, token = client
    transport = CapturingTransport(answers=[PARAGRAPH_TEXT, ""])
    run = _run_real(commented, transport, run_id="run-empty-1")
    assert run.stopped_reason is None
    assert run.suggestions_recorded == 0
    assert len(transport.requests) == 2, "both locatable opinions were asked"
    opinions = _opinions(wired, token, commented)
    assert all(o["suggestion"] is None for o in opinions), "no suggestion was invented"


# --------------------------------------------------------------------------- #
# desensitisation
# --------------------------------------------------------------------------- #


def test_the_request_carries_no_author_name(commented: BindingFixture) -> None:
    """Every captured request body is free of the comment author's name.

    The fixture's comments are all signed ``Prof. Lin``; the requests the
    loop built carry the comment text and the anchor text and **never the
    signature**. This is the witness the desensitisation claim is held by:
    it reads what the transport actually received, not what the code
    intends to send. Each request carries its own comment — the first
    opinion's body is not the second's — which is what makes the
    per-opinion approval's digest the right granularity.
    """
    transport = CapturingTransport()
    _run_real(commented, transport, run_id="run-desens-1")
    assert transport.requests, "the loop asked the transport at least once"
    assert len(transport.requests) == 2, "one desensitised request per locatable opinion"
    assert EDITABLE_TEXT in transport.requests[0].prompt
    for request in transport.requests:
        assert "Prof. Lin" not in request.prompt


def test_the_run_row_accounts_for_every_call(commented: BindingFixture) -> None:
    """The run row is the budget's account: counts, estimates, and the entries.

    The row's request count covers every transport call the run made, its
    token figure is the estimate, and the JSON entries name the opinion,
    the outcome and the cost of each call — and none of them carries the
    request text.
    """
    transport = CapturingTransport()
    run = _run_real(commented, transport, run_id="run-account-1")
    assert run.requests_made == len(transport.requests)
    assert run.tokens_estimated > 0

    from labcairn.db.models import ModelSuggestionRunRow

    row = commented.context.store.session.get(ModelSuggestionRunRow, "run-account-1")
    assert row is not None
    assert row.requests_made == len(transport.requests)
    assert row.mode == MODEL_SUGGESTION_MODE_REAL
    assert row.model_id == transport.model_id
    assert row.requests_json, "every call has an entry"
    assert len(row.requests_json) == len(transport.requests)
    for entry in row.requests_json:
        assert "prompt" not in entry
        assert set(entry) >= {"feedback_id", "outcome", "attempts", "tokens_estimated"}


# --------------------------------------------------------------------------- #
# the route's own refusal and its substitute run
# --------------------------------------------------------------------------- #


def test_a_real_run_without_a_backend_is_refused_and_writes_nothing(
    commented: BindingFixture, client: tuple[TestClient, str]
) -> None:
    """A service with no real-model transport refuses a real run, by name.

    The refusal is ``model_suggestion_no_provider`` — the same rule claim
    extraction holds: a suggestion this service cannot ask for is not one
    it may simulate. Nothing is written: no run row, no suggestion rows.
    """
    wired, token = client
    response = wired.post(
        "/review/suggest",
        json={
            "project_id": commented.project_id,
            "version_id": commented.version_id,
            "mode": "real",
        },
        headers=_headers(token),
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "model_suggestion_no_provider"
    opinions = _opinions(wired, token, commented)
    assert all(o["suggestion"] is None for o in opinions), "no suggestion was written"


def test_a_substitute_run_through_the_route_records_and_reads_back(
    commented: BindingFixture, client: tuple[TestClient, str]
) -> None:
    """The route's substitute run lands in the store, and the workbench reads it.

    The run needs no approvals and no transport — nothing leaves the
    machine — and the response is the account: the mode, the substitute's
    model id, the counts, and no stop.
    """
    wired, token = client
    response = wired.post(
        "/review/suggest",
        json={
            "project_id": commented.project_id,
            "version_id": commented.version_id,
            "mode": "substitute",
            "max_requests": 5,
        },
        headers=_headers(token),
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["mode"] == "substitute"
    assert body["model_id"] == SUBSTITUTE_AUTHOR
    assert body["suggestions_recorded"] == 2
    assert body["stopped_reason"] is None
    opinions = _opinions(wired, token, commented)
    assert any(o["suggestion"] is not None for o in opinions)


def test_a_stored_count_is_read_back_as_the_number_it_is() -> None:
    """The record's counts come back as counts.

    **The shape a run wrote is the shape the reader reads.** A stored
    attempt count comes back as an integer and a stored duration as a
    float, whether the store spelled them as numbers or as strings — a
    record that crossed a hand-edited store can arrive spelled ``"3"``, and
    that is a measurement rather than a mystery.
    """
    entry = _entry_from_record(
        {
            "feedback_id": "fb-1",
            "source": "model-a",
            "outcome": "answered",
            "attempts": "3",
            "elapsed_s": "1.5",
            "tokens_estimated": 12,
        },
        mode=MODEL_SUGGESTION_MODE_REAL,
    )
    assert entry.attempts == 3
    assert entry.elapsed_s == 1.5
    assert entry.tokens_estimated == 12


def test_a_damaged_count_is_refused_rather_than_read_as_zero() -> None:
    """A count that does not spell a number is not a count of zero.

    **The reader does not invent a number the record does not hold.** A
    stored value that spells no number is refused, so a damaged record is
    visible rather than quietly read as a run that tried nothing and
    spent nothing. The repository's own negative control
    (``tests/test_fake_provider_invariants.py``) watches for that fold.
    """
    with pytest.raises(ApplicationRefusedError):
        _entry_from_record(
            {"feedback_id": "fb-3", "attempts": "three"},
            mode=MODEL_SUGGESTION_MODE_REAL,
        )
    with pytest.raises(ApplicationRefusedError):
        _entry_from_record(
            {"feedback_id": "fb-4", "elapsed_s": "a while"},
            mode=MODEL_SUGGESTION_MODE_REAL,
        )


def test_a_record_that_carries_no_count_is_refused_rather_than_read_as_zero() -> None:
    """A count the record does not carry is refused, not read as zero.

    **A missing field and a zero are different facts.** The run writes
    these three values itself and always writes them, so a record without
    one was not written by this writer — and reading it as a zero would
    say "it tried nothing" about a run whose attempt count was never
    recorded. The refusal names the field, so the reader knows which one is
    missing rather than seeing a run that looks as though it did nothing.
    """
    with pytest.raises(ApplicationRefusedError) as raised:
        _entry_from_record({"feedback_id": "fb-5"}, mode=MODEL_SUGGESTION_MODE_REAL)
    message = str(raised.value)
    assert "attempts" in message, f"the refusal must name the field that is missing: {message}"


# --------------------------------------------------------------------------- #
# The desk's ask and the loop's spend: two spellings, one digest?
# --------------------------------------------------------------------------- #
#
# The workbench asks for a suggestion's approval with a body it spells itself
# (``suggestionApprovalBody`` in ``web/src/api/paths.ts``), and the loop spends
# that approval against the use it derives itself (``suggestion_approval_use``).
# Two independent pieces of code compute one digest, and the fake the web tests
# drive does not check it — so a split between the two spellings is visible
# only to the witnesses below. They held the recorded split when the desk's
# excerpt was not scrubbed; since the remedy (the desk's excerpt now goes
# through the service's shape rules, read out of the shared document
# ``web/src/views/suggestion-scrub-shared.json``), they hold the one-digest
# property and the document that is why it cannot drift back. The record is
# ``docs/acceptance/the-desk-ask-and-the-loop-spend-2026-12-03.md``.

#: The model id both sides of these witnesses name. The digest covers it, so a
#: witness that changed it on one side only would be measuring a different
#: request rather than the desk's spelling.
_MODEL_ID = "gpt-test-model"

#: The two independently-written surfaces, read as text rather than
#: re-described: a Python replica of a TypeScript function is a second
#: spelling of it, and a replica nobody checks is a replica that drifts.
_WEB_API = Path(__file__).resolve().parents[1] / "web" / "src" / "api" / "paths.ts"
#: The page's scrub module — the one that spells the desk's excerpt, now
#: scrubbed, next to the view that no longer holds the function.
_WEB_SCRUB_MODULE = (
    Path(__file__).resolve().parents[1] / "web" / "src" / "views" / "suggestionExcerpt.ts"
)
#: The scrub document the two languages share: the service's shape rules, the
#: placeholder, and the live scrub's golden vectors.
_WEB_SCRUB_SHARED = (
    Path(__file__).resolve().parents[1] / "web" / "src" / "views" / "suggestion-scrub-shared.json"
)


def _web_source(path: Path) -> str:
    """One page source file, as text."""
    return path.read_text(encoding="utf-8")


def _function_region(source: str, name: str) -> str:
    """One top-level function's source, from its declaration to its closing brace."""
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


def _braced_block(source: str, marker: str) -> str:
    """The block that opens at ``marker``'s last character, brace-matched."""
    start = source.index(marker) + len(marker) - 1
    depth = 0
    for index in range(start, len(source)):
        character = source[index]
        if character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                return source[start : index + 1]
    raise AssertionError(f"the block opened at {marker!r} does not close")


def _desk_excerpt(comment_text: str, anchor_text: str) -> str:
    """``suggestionExcerpt`` in web/src/views/suggestionExcerpt.ts, as this file renders it.

    The template tokens are checked against the page's own source by
    :func:`test_the_desk_excerpt_is_the_loop_template_scrubbed_the_service_way`,
    and the shared scrub document the page compiles is held to the live
    :class:`Redactor`'s rules by
    :func:`test_the_shared_scrub_document_is_the_service_redactor`, so this
    replica — the template run through the shape rules — cannot drift from the
    page without a red witness.
    """
    return desensitised_prompt(_template_event(comment_text, anchor_text), redactor=Redactor())


def _template_event(comment_text: str, anchor_text: str) -> FeedbackEvent:
    """One feedback event over the template texts, for the replica's scrub."""
    return FeedbackEvent(
        feedback_id="fb-template-replica",
        project_id="project",
        version_id="version",
        comment_locator=None,
        anchor_paragraph=0,
        anchor_start=0,
        anchor_end=len(anchor_text),
        anchor_status="resolved",
        anchor_reason=None,
        anchor_text=anchor_text,
        anchor_text_sha256=None,
        comment_text=comment_text,
        comment_text_sha256=hashlib.sha256(comment_text.encode("utf-8")).hexdigest(),
        author=None,
        author_unknown_reason="unknown",
        commented_at=None,
        date_unknown_reason="unknown",
        grade="major",
        issue_key=None,
    )


def _rendered(tokens: list[str], comment_text: str, anchor_text: str) -> str:
    """The TypeScript excerpt tokens, evaluated with the caller's two texts."""
    pieces: list[str] = []
    for token in tokens:
        inner = token[1:-1]
        inner = inner.replace("${opinion.comment_text}", comment_text)
        inner = inner.replace("${opinion.anchor_text}", anchor_text)
        pieces.append(inner.replace("\\n", "\n"))
    return "".join(pieces)


def _desk_use(
    *,
    root_id: str,
    resource_key: str,
    model_id: str,
    comment_text: str,
    anchor_text: str,
) -> ApprovalUse:
    """``suggestionApprovalBody`` as the layer's own use: the desk's ask."""
    return ApprovalUse(
        capability=CapabilityId.MODEL_REQUEST,
        arguments={
            "provider": PROVIDER,
            "model": model_id,
            "path": resource_key,
            "excerpts": [_desk_excerpt(comment_text, anchor_text)],
            "purpose": MODEL_SUGGESTION_PURPOSE,
        },
        root_id=root_id,
        resource_key=resource_key,
    )


def _opinion(fixture: BindingFixture, *, comment_text: str, anchor_text: str) -> FeedbackEvent:
    """One opinion over the fixture's own version, carrying the caller's texts."""
    return FeedbackEvent(
        feedback_id="018f4a0e-0000-7000-8000-00000000aa01",
        project_id=fixture.project_id,
        version_id=fixture.version_id,
        comment_locator=None,
        anchor_paragraph=0,
        anchor_start=0,
        anchor_end=len(anchor_text),
        anchor_status="resolved",
        anchor_reason=None,
        anchor_text=anchor_text,
        anchor_text_sha256=None,
        comment_text=comment_text,
        comment_text_sha256=hashlib.sha256(comment_text.encode("utf-8")).hexdigest(),
        author=None,
        author_unknown_reason="unknown",
        commented_at=None,
        date_unknown_reason="unknown",
        grade="major",
        issue_key=None,
    )


def _digest(fixture: BindingFixture, use: ApprovalUse) -> str:
    """The digest both consent paths compute for one use.

    :func:`~labcairn.application.consent.decide` validates the arguments with
    ``path`` overwritten by the resource's declared key, and
    :meth:`~labcairn.security.approval.ApprovalLedger.consume` recomputes the
    same digest at the moment of use. This is that computation, called the
    same way from both sides.
    """
    resource = fixture.context.resource_in(use.root_id, use.resource_key)
    parsed = parse_args(use.capability, {**use.arguments, "path": resource.declared_key})
    return compute_args_digest(
        task_id=fixture.context.task_id,
        capability=use.capability.value,
        resource_key=resource.resolved_key,
        args=parsed.model_dump(mode="json"),
        depends_on=use.depends_on,
    )


def _ask_and_grant(fixture: BindingFixture, *, use: ApprovalUse) -> ApprovalId:
    """Ask with the desk's use, grant it, and return the id the service minted.

    The id is the layer's own value rather than its text: the store lookup
    compares it with the ids it holds, and a stringified UUID compares equal
    to nothing.
    """
    asked = request_approval(
        fixture.context,
        ApprovalRequest(use=use, expires_at=MOMENT.replace(year=2027)),
        now=MOMENT,
    )
    approval_id = asked.approval.approval_id
    grant_approval(fixture.context, approval_id, now=MOMENT)
    fixture.context.store.session.commit()
    return approval_id


def test_the_desk_ask_and_the_loop_spend_compute_one_digest_on_a_plain_opinion(
    commented: BindingFixture,
) -> None:
    """The desk's body and the loop's use are one request when the text is plain.

    The desk asks with the body it spells, the service mints the approval,
    and the loop spends it against the use it derives. If the two spellings
    differed, the spend would be refused ``args_changed`` — so this witness
    holds the agreeing case, and its sibling below holds the case the record
    once measured: an opinion carrying a credential-shaped run, which agreed
    only once the desk's excerpt went through the service's own shape rules.
    """
    comment = "This paragraph repeats the introduction; please tighten it."
    anchor = "The catalogue is large and the method is described in section two."
    event = _opinion(commented, comment_text=comment, anchor_text=anchor)
    loop_use = suggestion_approval_use(commented.context, event, provider=PROVIDER, model=_MODEL_ID)
    desk_use = _desk_use(
        root_id=loop_use.root_id,
        resource_key=loop_use.resource_key,
        model_id=_MODEL_ID,
        comment_text=comment,
        anchor_text=anchor,
    )
    assert _digest(commented, desk_use) == _digest(commented, loop_use), (
        "the desk's plain excerpt and the loop's prompt are different bytes, so "
        "the approval the desk asks for would not authorise the request the "
        "loop makes"
    )
    consumed = consume_approval(
        commented.context,
        _ask_and_grant(commented, use=desk_use),
        use=loop_use,
        now=MOMENT.replace(month=3),
    )
    assert consumed.approval.state is ApprovalState.CONSUMED


def test_a_credential_shaped_opinion_computes_one_digest_when_the_desk_scrubs(
    commented: BindingFixture,
) -> None:
    """The gap the record measured, now closed: the desk's excerpt is the bytes sent.

    The service's ``desensitised_prompt`` runs every prompt through the
    redactor, and a bare :class:`~labcairn.providers.redaction.Redactor` —
    none registered — still replaces credential-shaped runs (``sk-…``,
    ``Bearer …``, ``token: …``) with ``<redacted>``. The desk's
    ``suggestionExcerpt`` once skipped that scrub and said it need not,
    because "the redactor the service runs has no secret registered on this
    side" — the first clause was true, the second did not follow: no secret
    is registered, and the shapes still apply. So an opinion carrying a
    credential-shaped run made the desk ask for an approval over the raw
    bytes while the loop spent it against the scrubbed bytes — two digests,
    and the ledger's refusal.

    The remedy moved the scrub to the page side: the desk's excerpt now goes
    through the service's own shape rules, read out of the shared document
    ``web/src/views/suggestion-scrub-shared.json``, and the two digest
    computations agree again. **This witness is the replacement the record
    named**: it holds the case the gap opened — a credential-shaped opinion
    now computes one digest, and the ledger spends it.
    """
    # **The credential-shaped run is assembled at run time.** Written out, it
    # is a string shaped like a credential sitting in the tree, and the secret
    # scan flags it -- correctly, because no rule can tell a fixture from a
    # leaked token. The redactor matches on the assembled text either way, so
    # the witness proves what it proved before; the tree no longer carries the
    # shape. `tests/test_threat_model.py` made the same move for the same
    # reason, and `.gitleaks.toml` records it.
    shaped = "abc" + "defgh" + "1234"
    comment = f"Rotate token: {shaped} before the revision is submitted."
    anchor = "The catalogue is large and the method is described in section two."
    event = _opinion(commented, comment_text=comment, anchor_text=anchor)
    loop_use = suggestion_approval_use(commented.context, event, provider=PROVIDER, model=_MODEL_ID)
    desk_use = _desk_use(
        root_id=loop_use.root_id,
        resource_key=loop_use.resource_key,
        model_id=_MODEL_ID,
        comment_text=comment,
        anchor_text=anchor,
    )
    # The desk's excerpt is scrubbed the service's way, so the two spellings
    # compute one digest — the case the recorded gap once split.
    assert _digest(commented, desk_use) == _digest(commented, loop_use), (
        "the desk's credential-shaped excerpt and the loop's prompt now compute "
        "different digests: the scrub the page applies no longer matches the "
        "service's, and the ledger would refuse the spend the record closed "
        "on (docs/acceptance/the-desk-ask-and-the-loop-spend-2026-12-03.md)"
    )
    # And the spend lands: one digest, ask → grant → consume, CONSUMED.
    consumed = consume_approval(
        commented.context,
        _ask_and_grant(commented, use=desk_use),
        use=loop_use,
        now=MOMENT.replace(month=3),
    )
    assert consumed.approval.state is ApprovalState.CONSUMED


def test_the_desk_body_names_every_argument_the_loop_requires() -> None:
    """The desk's argument keys are the loop's argument model's keys.

    Read off ``paths.ts`` itself rather than restated here: the page's
    returned ``arguments`` object, key for key, against
    :class:`~labcairn.security.capabilities.ModelRequestArgs`. A key added on
    one side and not the other would otherwise be found only when a real
    service refused a real ask.
    """
    region = _function_region(_web_source(_WEB_API), "suggestionApprovalBody")
    returned = _braced_block(region, "return {")
    arguments = _braced_block(returned, "arguments: {")
    keys = set(re.findall(r"^\s*([A-Za-z_][A-Za-z0-9_]*):", arguments, flags=re.MULTILINE))
    assert keys == set(ModelRequestArgs.model_fields), (
        "the desk's argument keys and the loop's argument model have parted: "
        f"the desk sends {sorted(keys)}, the model names "
        f"{sorted(ModelRequestArgs.model_fields)}"
    )
    assert "capability: 'model.request'" in returned
    assert "depends_on: []" in returned, (
        "the desk's body now declares dependencies; the loop spends with an "
        "empty depends_on, and the digest covers it"
    )


def test_the_desk_excerpt_is_the_loop_template_scrubbed_the_service_way() -> None:
    """The page builds the loop's template bytes and scrubs them the service's way.

    The tokens are the page's own literals and interpolations, in order, so
    a changed template word, a dropped newline or an added call around the
    concatenation is a red witness. On plain text the rendered template is
    the whole excerpt — the scrub is the identity — and the Python replica
    the digest witnesses use must agree with it.

    The witness that once recorded the gap is now a property: the page's
    module applies the service's shape rules to the template, so the bytes
    the ask is consented over are the bytes the loop sends. The module is
    read out of ``web/src/views/suggestionExcerpt.ts`` — the view no longer
    spells the excerpt — and the rules it compiles are held to the service
    by ``test_the_shared_scrub_document_is_the_service_redactor``.
    """
    region = _function_region(_web_source(_WEB_SCRUB_MODULE), "suggestionExcerpt")
    tokens = re.findall(r"'[^']*'|`[^`]*`", region)
    assert tokens == [
        "'You are suggesting one replacement for a manuscript passage.\\n'",
        "'Reviewer comment:\\n'",
        "`${opinion.comment_text}\\n`",
        "'Anchored passage:\\n'",
        "`${opinion.anchor_text}\\n`",
        "'Reply with exactly these two labelled lines and nothing else:\\n'",
        "'GROUNDS: <one line saying why the replacement answers the comment>\\n'",
        "'REPLACEMENT: <the replacement text for the passage>'",
    ], f"the desk's excerpt template changed: {tokens}"
    comment = "The paragraph needs a shorter sentence."
    anchor = "The estimate is stable across runs."
    assert _rendered(tokens, comment, anchor) == _desk_excerpt(comment, anchor)
    # The module scrubs the template with the service's shape rules, rather
    # than spelling the raw bytes the service would never send. A module
    # that dropped the scrub would agree with the service on plain text and
    # split on any credential-shaped opinion — the gap the record closed.
    assert "return scrubSuggestionText(raw)" in region, (
        "the desk's excerpt no longer goes through the service's shape rules; "
        "the split recorded in docs/acceptance/"
        "the-desk-ask-and-the-loop-spend-2026-12-03.md would open again"
    )
    module = _web_source(_WEB_SCRUB_MODULE)
    assert "suggestion-scrub-shared.json" in module, (
        "the desk's scrub no longer reads the shared document, so its rules "
        "are a second spelling the service's are not"
    )


def test_the_shared_scrub_document_is_the_service_redactor() -> None:
    """The two languages share one scrub document, held to the live redactor.

    The page compiles the shape rules out of
    ``web/src/views/suggestion-scrub-shared.json``; this witness asserts
    that document is the service's own. The rules are ``_SHAPES``' pattern
    texts, byte for byte, in the service's order; the placeholder is
    ``PLACEHOLDER``; and every golden vector's ``expected`` is re-derived
    from the live :class:`Redactor`, so the document goes red the moment
    the service's scrub changes and the page's port is not re-checked. The
    JavaScript side is held to the same document by the page's own test,
    and the chain is why a split the two suites could each miss on its own
    has to move both sides' bytes at once to be missed at all.
    """
    document = json.loads(_web_source(_WEB_SCRUB_SHARED))
    rules = document.get("rules")
    assert isinstance(rules, list) and rules, "the shared scrub document names no rules"
    assert [rule.get("pattern") for rule in rules] == [pattern.pattern for pattern in _SHAPES], (
        "the shared scrub document no longer names the service's shape rules: "
        "regenerate web/src/views/suggestion-scrub-shared.json from "
        "labcairn.providers.redaction and re-check the page's port"
    )
    assert document.get("placeholder") == PLACEHOLDER, (
        "the shared scrub document names a different placeholder than the "
        "service's redactor replaces with"
    )
    vectors = document.get("vectors")
    assert isinstance(vectors, list) and vectors, "the shared scrub document carries no vectors"
    scrubber = Redactor()
    for vector in vectors:
        assert scrubber.scrub(vector["input"]) == vector["expected"], (
            "a golden vector's expected is no longer the live scrub's output; "
            "the document drifted from the service and the page's port was "
            "checked against the wrong bytes"
        )


def test_the_desk_purpose_is_the_loop_purpose() -> None:
    """The page's purpose constant is the loop's, read from both sources.

    The consent layer's purposes are a closed vocabulary, and the digest
    covers the word. Two spellings of one constant are exactly the shape
    that drifts quietly; here they are read from their own files and
    compared.
    """
    source = _web_source(_WEB_API)
    match = re.search(r"export const SUGGESTION_PURPOSE = '([^']+)'", source)
    assert match is not None, "paths.ts no longer declares SUGGESTION_PURPOSE"
    assert match.group(1) == MODEL_SUGGESTION_PURPOSE, (
        f"the desk spells the purpose {match.group(1)!r} and the loop {MODEL_SUGGESTION_PURPOSE!r}"
    )
    region = _function_region(source, "suggestionApprovalBody")
    assert f"inputs.purpose ?? '{MODEL_SUGGESTION_PURPOSE}'" in region


# --------------------------------------------------------------------------- #
# the selected skill's style lines in the prompt and in the approval
# --------------------------------------------------------------------------- #


def test_the_suggestion_prompt_carries_the_selected_style(
    commented: BindingFixture,
) -> None:
    """The style's counts ride the request, and the approval covers them.

    The approvals here are minted with the same lines the run sends, because
    the approval's digest covers the prompt: a variant that mints them
    without the lines is refused at the first opinion (the digest differs),
    which is the property the derivation exists for.
    """
    transport = CapturingTransport()
    style_lines = (
        "Selected revision style: advisor-2 (version 2)",
        "Edit kinds (tracked changes): insert 120, delete 88, move 0",
    )
    approvals = _approvals_for(commented, transport.model_id, style_lines=style_lines)
    run = suggest_for_version(
        commented.context,
        run_id="run-style-selected",
        project_id=commented.project_id,
        version_id=commented.version_id,
        mode=MODEL_SUGGESTION_MODE_REAL,
        provider=PROVIDER,
        transport=transport,
        approvals=approvals,
        grants=[_grant_for(commented.project_id)],
        destination=DESTINATION,
        style_lines=style_lines,
    )
    assert run.requests_made >= 1
    prompt = transport.requests[0].prompt
    for line in style_lines:
        assert line in prompt, f"the prompt dropped {line!r}"
    assert "Consult this style when you propose the replacement." in prompt


def test_a_run_without_a_selection_carries_no_style(
    commented: BindingFixture,
) -> None:
    """No style selected means no style block in the request."""
    transport = CapturingTransport()
    _run_real(commented, transport, run_id="run-style-none")
    assert "The revision style selected for this round" not in transport.requests[0].prompt


def test_the_style_lines_change_the_approval_and_the_prompt_together(
    commented: BindingFixture,
) -> None:
    """The approval's digest covers the style lines the run will send."""
    events = [
        event
        for event in list_feedback_events(
            commented.context,
            project_id=commented.project_id,
            version_id=commented.version_id,
        )
        if event.comment_text.strip()
        and event.anchor_text is not None
        and event.anchor_text.strip()
    ]
    event = events[0]
    plain = suggestion_approval_use(commented.context, event, provider=PROVIDER, model="m")
    styled = suggestion_approval_use(
        commented.context,
        event,
        provider=PROVIDER,
        model="m",
        style_lines=("Selected revision style: advisor-2 (version 2)",),
    )
    assert plain.arguments != styled.arguments
    assert "Selected revision style: advisor-2 (version 2)" in styled.arguments["excerpts"][0]
    assert "Selected revision style" not in plain.arguments["excerpts"][0]
