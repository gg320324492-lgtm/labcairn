"""The Skills library's witnesses: distillation, provenance, refusal, selection, prompt.

**What is under test.** Phase 5 workstream 5.4's backend, through the API:
a Skill distilled from a marked-up paper's chain, the provenance rows that
name what it was distilled from, the refusals that keep unauthorized or
unsuitable sources out, a round's selection and the round read that returns
it, the prompt that carries the selected skill's summary, and the
organization boundary that keeps one organization's styles out of another's
hands.

**The chain is a real one.** The manuscripts are built by the chain's own
fixture, the comments and tracked changes are read into the store by the
product's own writers, the changes are attributed to actors through the
operator's roster, and the decisions are the product's own records. The
marker is the file's ``Prof. Lin`` and the student is ``Wang`` — **names a
file records**, and the witnesses below hold that neither reaches a skill.

**Each test breaks one rule on purpose and reads the refusal**, so the rule
is held by a failure rather than by a sentence.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from docx_fixtures import Revision
from fastapi.testclient import TestClient
from feedback_chain_fixtures import MOMENT, ChainEnv, a_comment, build_chain
from sqlalchemy import select
from sqlalchemy.orm import Session
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.accounts.mail import CapturingMailer
from labcairn.accounts.service import ACCOUNT_SESSION_HEADER
from labcairn.api import create_app
from labcairn.api.events import UnwiredEventSource
from labcairn.application.chain import record_response
from labcairn.application.refusal import ApplicationRefusedError
from labcairn.application.review import record_review_decision
from labcairn.application.skill_library import distil_skill, list_skills
from labcairn.db.models import (
    AccessGrantRow,
    EditActionRow,
    FeedbackEventRow,
    PaperProjectRow,
    ResponseLinkRow,
    ReviewDecisionRow,
    RevisionEventRow,
)
from labcairn.papers.chain import edit_action_id_for
from labcairn.papers.edits import ActorClaim, record_edits_from_revisions
from labcairn.papers.feedback import record_feedback
from labcairn.papers.revisions import record_revision_events
from labcairn.security.policy import Permission, PermissionPolicy, Rule
from labcairn.skill_library.models import (
    RoundSkillSelectionRow,
    SkillDecisionPatternRow,
    SkillEditKindRow,
    SkillPhrasingMoveRow,
    SkillRow,
    SkillSourceRow,
)
from labcairn.skill_library.operators import (
    SkillOperatorConfiguration,
    SkillOperatorConfigurationError,
)

pytestmark = pytest.mark.integration

# The shared fixture, bound under the name pytest resolves.
env = _shared_env

PASSWORD = "a sentence of twelve"

#: The marker's name, as the file records it.
_ADVISOR = "Prof. Lin"
#: The student's name, as the file records it.
_STUDENT = "Wang"

#: Four paragraphs, one of which carries a sentence no skill row may hold.
_PARAGRAPHS = (
    "The method estimates the parameter roughly from a single observation.",
    "The result is quite robust across the runs we tried.",
    "We processed the samples rapidly before the analysis.",
    "A distinctive sentence that must never reach a skill row: xylophone.",
)

#: **Seven changes by two people.** The marker's six make three paragraphs
#: show three different moves — a compression, an expansion and a reword —
#: and the student's one insertion must not be counted as the marker's.
_REVISIONS = (
    Revision(
        kind="del",
        text="roughly",
        author=_ADVISOR,
        date="2026-03-02T09:30:00Z",
        element_id="101",
        paragraph=0,
        anchor_text="roughly",
    ),
    Revision(
        kind="ins",
        text="in",
        author=_ADVISOR,
        date="2026-03-02T09:31:00Z",
        element_id="102",
        paragraph=0,
        after_text="parameter",
    ),
    Revision(
        kind="del",
        text="quite",
        author=_ADVISOR,
        date="2026-03-02T09:32:00Z",
        element_id="103",
        paragraph=1,
        anchor_text="quite",
    ),
    Revision(
        kind="ins",
        text="extremely",
        author=_ADVISOR,
        date="2026-03-02T09:33:00Z",
        element_id="104",
        paragraph=1,
        after_text="is",
    ),
    Revision(
        kind="del",
        text="rapidly",
        author=_ADVISOR,
        date="2026-03-02T09:34:00Z",
        element_id="105",
        paragraph=2,
        anchor_text="rapidly",
    ),
    Revision(
        kind="ins",
        text="quickly",
        author=_ADVISOR,
        date="2026-03-02T09:35:00Z",
        element_id="106",
        paragraph=2,
        after_text="samples",
    ),
    Revision(
        kind="ins",
        text="xylophone and a distinctive clause",
        author=_STUDENT,
        date="2026-03-03T10:15:00Z",
        element_id="107",
        paragraph=3,
        after_text="row:",
    ),
)

#: The operator's roster: a name in a file is a string somebody typed, so
#: the roster says who each name is. **The skill is distilled by the role,
#: never by the name.**
_ROSTER = {
    _ADVISOR: ActorClaim(actor_kind="advisor", actor_id="advisor-1"),
    _STUDENT: ActorClaim(actor_kind="student", actor_id="student-1"),
}

_GRANT_ID = "grant-skill-1"


# --------------------------------------------------------------------------- #
# the harness
# --------------------------------------------------------------------------- #


class Harness:
    """The app, its mailer, and the two tokens a request may carry."""

    def __init__(self, client: TestClient, mailer: CapturingMailer) -> None:
        self.client = client
        self.mailer = mailer
        self.service_token = str(client.get("/session").json()["token"])

    def headers(self, session: str | None = None) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {self.service_token}"}
        if session is not None:
            headers[ACCOUNT_SESSION_HEADER] = session
        return headers

    def post(self, path: str, body: dict[str, object], session: str | None = None) -> Any:
        return self.client.post(path, json=body, headers=self.headers(session))

    def put(self, path: str, body: dict[str, object], session: str | None = None) -> Any:
        return self.client.put(path, json=body, headers=self.headers(session))

    def get(self, path: str, session: str | None = None) -> Any:
        return self.client.get(path, headers=self.headers(session))

    def delete(self, path: str, session: str | None = None) -> Any:
        return self.client.delete(path, headers=self.headers(session))

    def sign_up(
        self,
        destination: str,
        organization_name: str | None,
        *,
        invite_code: str | None = None,
    ) -> dict[str, Any]:
        """Sign a person up through the product's own flow, and return the session."""
        challenge = self.post(
            "/accounts/verifications", {"destination": destination, "purpose": "signup"}
        )
        assert challenge.status_code == 201, challenge.text
        message = self.mailer.last_to(destination)
        assert message is not None and message.code is not None, "no code was delivered"
        response = self.post(
            "/accounts/signup",
            {
                "challenge_id": challenge.json()["challenge_id"],
                "code": message.code,
                "display_name": "Lin",
                "password": PASSWORD,
                "organization_name": organization_name,
                "invite_code": invite_code,
            },
        )
        assert response.status_code == 201, response.text
        return dict(response.json())


@pytest.fixture
def chain(env: StoreEnv, tmp_path: Path) -> ChainEnv:
    """Two versions of one paper, marked up by the marker and by the student.

    **The marker's six changes are in the second version**, and so is the
    roster that says whose they are; one of them answers the second
    version's comment, and the chain's judgement on that answer is recorded.
    The first version's comment carries a reviewer's verdict. **The project
    names a grant**, because a project that names none is a project nobody
    may distil from.
    """
    built = build_chain(
        env.store(),
        tmp_path / "workspace",
        comments=(a_comment("201"),),
        second_comments=(a_comment("202"),),
        paragraphs=_PARAGRAPHS,
        revisions=_REVISIONS,
    )
    first = record_feedback(
        built.context, project_id=built.project_id, version_id=built.version_id, now=MOMENT
    )
    second = record_feedback(
        built.context,
        project_id=built.project_id,
        version_id=built.second_version_id,
        now=MOMENT,
    )
    recorded = record_revision_events(
        built.context,
        project_id=built.project_id,
        version_id=built.second_version_id,
        now=MOMENT,
    )
    answering = next(record for record in recorded if record.author == _ADVISOR)
    record_edits_from_revisions(
        built.context,
        project_id=built.project_id,
        version_id=built.second_version_id,
        version_edge_id=built.edge_id,
        actors=_ROSTER,
        answers={answering.revision_event_id: second[0].feedback_id},
        now=MOMENT,
    )
    record_response(
        built.context,
        response_link_id="rl-1",
        feedback_id=second[0].feedback_id,
        edit_action_id=edit_action_id_for(answering.revision_event_id),
        state="addressed",
        decided_by="user",
        decided_at=MOMENT,
        evidence_refs=("manuscript-2.docx",),
        now=MOMENT,
    )
    record_review_decision(
        built.context,
        project_id=built.project_id,
        feedback_id=first[0].feedback_id,
        verdict="rejected",
        operator="the-owner",
        decided_at=MOMENT,
    )
    session = built.context.store.session
    session.add(
        AccessGrantRow(
            grant_id=_GRANT_ID,
            subject_ref=built.project_id,
            permission="store_read",
            purpose="read",
            scope=built.project_id,
            destination=None,
            granted_by="the-owner",
            granted_at=MOMENT,
            expires_at=None,
            state="active",
            withdrawn_at=None,
            withdrawn_by=None,
            withdrawal_reason=None,
        )
    )
    project = session.get(PaperProjectRow, built.project_id)
    assert project is not None
    project.consent_ref = _GRANT_ID
    session.commit()
    return built


#: The sign-in address this harness configures as the deployment's operator.
_OPERATOR_ADDRESS = "owner@example.com"


@pytest.fixture
def api(chain: ChainEnv) -> Iterator[Harness]:
    """The service over the chain's own task, with a capturing mailer.

    **The owner's sign-in address is the deployment's operator.** The
    owner's decision of 2026-12-13 gives Skill creation to the operator the
    service is configured with, so the harness configures one: the address
    the ``owner`` fixture signs up with. A member who joins that
    organization is not on the list and is refused the creation.
    """
    mailer = CapturingMailer()
    app = create_app(
        chain.context,
        event_source=UnwiredEventSource(),
        accounts_mailer=mailer,
        skill_operators=(_OPERATOR_ADDRESS,),
    )
    with TestClient(app) as wired:
        yield Harness(wired, mailer)


def _record_consent(
    api: Harness,
    token: str,
    *,
    consent_id: str,
    mentor: str = "advisor-2",
    project_ids: tuple[str, ...] = ("proj-1",),
    version_ids: tuple[str, ...] = ("ver-1", "ver-2"),
) -> Any:
    """Record one consent through the operator's route."""
    return api.post(
        "/skills/consents",
        {
            "consent_record_id": consent_id,
            "mentor_role_label": mentor,
            "scope": "style_distillation",
            "date": "2026-03-05",
            "recorded_by": "curator-a",
            "project_ids": list(project_ids),
            "version_ids": list(version_ids),
            "signed_form_digest": "a" * 64,
            "storage_ref": "consent-forms/2026-03-05/mentor-a.pdf",
        },
        session=token,
    )


@pytest.fixture
def owner(api: Harness, chain: ChainEnv) -> dict[str, Any]:
    """The signed-in owner of Cairn Lab, with their session token.

    **The owner is the deployment's operator, and the consents are recorded
    with the owner's own session.** The library now refuses a distillation no
    consent covers, so the tests that are about the distillation's counts
    start from a recorded consent; the witnesses about the consent itself
    call the route directly and read what it does.
    """
    issued = api.sign_up("owner@example.com", "Cairn Lab")
    owner = {
        "token": str(issued["token"]),
        "organization_id": str(issued["account"]["organization"]["organization_id"]),
        "account_id": str(issued["account"]["account_id"]),
        "display_name": str(issued["account"]["display_name"]),
    }
    for role in ("advisor-2", "reviewer-b"):
        recorded = _record_consent(
            api,
            owner["token"],
            consent_id=f"consent-{role}",
            mentor=role,
            project_ids=("proj-1",),
            version_ids=(chain.version_id, chain.second_version_id),
        )
        assert recorded.status_code == 201, recorded.text
    return owner


@pytest.fixture
def other(api: Harness) -> dict[str, Any]:
    """A signed-in person in a different organization."""
    issued = api.sign_up("other@example.com", "Other Lab")
    return {
        "token": str(issued["token"]),
        "organization_id": str(issued["account"]["organization"]["organization_id"]),
    }


class _PublishedAnswer:
    """A distillation's answer after the helper published it.

    **The witnesses below predate the draft state.** They are about the
    distillation's counts, provenance and refusals, and the flow they assume
    is "distilled means a member can see it". The product now asks for a
    publication between those two facts, so the helper publishes what it
    distilled and hands the published detail back as the distillation's 201
    answer. A witness about the draft state itself calls the route directly
    and reads what the service does.
    """

    status_code = 201

    def __init__(self, distilled: dict[str, Any], published: dict[str, Any]) -> None:
        self._distilled = distilled
        self._published = published
        self.text = json.dumps(published)

    def json(self) -> dict[str, Any]:
        return self._published


def _distil(
    api: Harness,
    token: str,
    *,
    display_name: str = "advisor-2",
    publish: bool = True,
    **body: object,
) -> Any:
    response = api.post(
        "/skills",
        {"display_name": display_name, "project_ids": ["proj-1"], **body},
        session=token,
    )
    if response.status_code != 201 or not publish:
        return response
    distilled = response.json()
    published = api.post(f"/skills/{distilled['skill_id']}/publish", {}, session=token)
    assert published.status_code == 200, published.text
    return _PublishedAnswer(distilled, published.json())


def _counts(detail: dict[str, Any], key: str) -> dict[str, int]:
    return {entry["label"]: int(entry["count"]) for entry in detail[key]}


def _skill_rows(session: Any, skill_id: str) -> list[tuple[str, str]]:
    """Every text value the library stored for one skill, as ``(column, value)``."""
    found: list[tuple[str, str]] = []
    for row in session.scalars(select(SkillRow).where(SkillRow.skill_id == skill_id)):
        found.extend(
            (column, str(getattr(row, column)))
            for column in ("skill_id", "organization_id", "display_name", "status")
        )
    for model, columns in (
        (SkillEditKindRow, ("kind",)),
        (SkillPhrasingMoveRow, ("move",)),
        (SkillDecisionPatternRow, ("pattern",)),
        (SkillSourceRow, ("source_kind", "source_id")),
        (RoundSkillSelectionRow, ("skill_id", "organization_id", "selected_by")),
    ):
        for row in session.scalars(select(model).where(model.skill_id == skill_id)):
            found.extend((column, str(getattr(row, column))) for column in columns)
    return found


@contextmanager
def _reading(session: Session) -> Iterator[Session]:
    """The chain's own session for a read, with no transaction left open.

    **This engine opens every transaction** ``IMMEDIATE``, **reads
    included**, so a read the test leaves uncommitted holds the write lock —
    and the next request's forked session waits for it until it gives up and
    reports the database as locked. The read is the test's own and so is the
    lock; this hands it back.
    """
    try:
        yield session
    finally:
        session.rollback()


def _skill_sources(session: Session, skill_id: str) -> dict[str, set[str]]:
    """The provenance rows of one skill, by kind."""
    by_kind: dict[str, set[str]] = {}
    for kind, source_id in session.execute(
        select(SkillSourceRow.source_kind, SkillSourceRow.source_id).where(
            SkillSourceRow.skill_id == skill_id
        )
    ).all():
        by_kind.setdefault(str(kind), set()).add(str(source_id))
    return by_kind


def _chain_source_ids(session: Session) -> dict[str, set[str]]:
    """The chain rows a skill of this fixture could name, by kind.

    This is the chain's own answer, read independently of the library's, so
    the comparison in the provenance witness is between two reads and not
    between a read and itself.
    """
    return {
        "revision_event": {
            row.revision_event_id
            for row in session.scalars(select(RevisionEventRow))
            if row.author == _ADVISOR
        },
        "feedback_event": {row.feedback_id for row in session.scalars(select(FeedbackEventRow))},
        "decision": {row.feedback_id for row in session.scalars(select(ReviewDecisionRow))}
        | {row.response_link_id for row in session.scalars(select(ResponseLinkRow))},
        "edit_action": {
            row.edit_action_id
            for row in session.scalars(select(EditActionRow))
            if row.actor_kind == "advisor" and row.feedback_id is not None
        },
    }


def _stored_skills(chain: ChainEnv) -> list[SkillRow]:
    with _reading(chain.context.store.session) as session:
        return list(session.scalars(select(SkillRow)).all())


def _stored_selections(chain: ChainEnv) -> list[RoundSkillSelectionRow]:
    with _reading(chain.context.store.session) as session:
        return list(session.scalars(select(RoundSkillSelectionRow)).all())


# --------------------------------------------------------------------------- #
# the distillation
# --------------------------------------------------------------------------- #


def test_a_distilled_skill_carries_the_markers_hand_and_not_the_students(
    api: Harness, owner: dict[str, Any]
) -> None:
    """The style counts are the marker's, and the student's insertion is not in them.

    Three paragraphs show three moves — the first lost seven characters and
    gained two (a compression), the second lost five and gained nine (an
    expansion), the third lost seven and gained seven (a reword) — and the
    student's insertion, which would have made a fourth paragraph an
    addition, is not the marker's and is not counted.
    """
    response = _distil(api, owner["token"])
    assert response.status_code == 201, response.text
    detail = response.json()

    assert detail["display_name"] == "advisor-2"
    assert detail["version"] == 1
    assert detail["status"] == "active"
    assert detail["organization_id"] == owner["organization_id"]
    assert _counts(detail, "edit_kinds") == {"insert": 3, "delete": 3, "move": 0}
    assert _counts(detail, "phrasing_moves") == {
        "add": 0,
        "cut": 0,
        "compress": 1,
        "expand": 1,
        "reword": 1,
        "reorder": 0,
    }
    assert _counts(detail, "decision_patterns") == {
        "verdict_accepted": 0,
        "verdict_partly_accepted": 0,
        "verdict_rejected": 1,
        "verdict_pending": 0,
        "response_addressed": 1,
        "response_partially_addressed": 0,
        "response_not_addressed": 0,
        "response_pending": 0,
        "undecided": 0,
    }
    assert detail["source_project_count"] == 1
    assert detail["source_version_count"] == 2
    assert detail["feedback_event_count"] == 2
    assert detail["revision_event_count"] == 6
    assert detail["decision_count"] == 2
    assert detail["edit_action_count"] == 1
    assert detail["unplaced_change_count"] == 0
    assert detail["selected_round_count"] == 0


def test_the_list_the_detail_and_the_archive_name_the_rows_author(
    api: Harness, owner: dict[str, Any]
) -> None:
    """Every answer that carries a skill carries whose distillation it was.

    **The owner's decision of 2026-12-13** shares a Skill within its
    organization, so a row must say whose style it is. The id is the one the
    store recorded, and the display name is the account's own — sent beside
    the id because the page does not read the member list. The archive answer
    is a detail too, and it is read here rather than assumed.
    """
    distilled = _distil(api, owner["token"])
    assert distilled.status_code == 201, distilled.text
    skill_id = distilled.json()["skill_id"]
    expected = {
        "distilled_by": owner["account_id"],
        "distilled_by_display_name": owner["display_name"],
    }

    assert {key: distilled.json()[key] for key in expected} == expected
    listed = api.get("/skills", session=owner["token"])
    assert listed.status_code == 200, listed.text
    assert [{key: row[key] for key in expected} for row in listed.json()] == [expected]
    detail = api.get(f"/skills/{skill_id}", session=owner["token"])
    assert detail.status_code == 200, detail.text
    assert {key: detail.json()[key] for key in expected} == expected
    archived = api.post(f"/skills/{skill_id}/archive", {}, session=owner["token"])
    assert archived.status_code == 200, archived.text
    assert {key: archived.json()[key] for key in expected} == expected


def test_the_layer_answers_an_empty_name_where_no_account_store_is_given(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    """The shared scope is a field, not a guess: no accounts store, no name.

    A context built by hand — the local-first workspace's, or a test's — has
    no account authority to read. The layer sends the id its own row records
    and an empty display name, which is the answer a page draws as
    unattributed; it does not reach into the tenant store for a name that is
    not there.
    """
    distilled = _distil(api, owner["token"])
    assert distilled.status_code == 201, distilled.text

    with _reading(chain.context.store.session):
        listed = list_skills(
            replace(chain.context, accounts=None),
            organization_id=owner["organization_id"],
        )
        named = list_skills(
            replace(chain.context, accounts=chain.context.store),
            organization_id=owner["organization_id"],
        )
    assert [row.distilled_by for row in listed] == [owner["account_id"]]
    assert [row.distilled_by_display_name for row in listed] == [""]
    assert [row.distilled_by_display_name for row in named] == [owner["display_name"]]


def test_a_skill_names_every_row_its_counts_came_from(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    """Each provenance row is an id the chain holds, and the counts agree with it.

    A provenance row that named a row the chain does not hold would be a
    source the skill cannot show; a count that disagreed with the rows would
    be a summary nobody can check.
    """
    detail = _distil(api, owner["token"]).json()
    with _reading(chain.context.store.session) as session:
        by_kind = _skill_sources(session, detail["skill_id"])
        held = _chain_source_ids(session)
        sources = sum(len(ids) for ids in by_kind.values())

    assert by_kind == held
    assert detail["provenance"] == [
        {"source_kind": "decision", "source_count": 2},
        {"source_kind": "edit_action", "source_count": 1},
        {"source_kind": "feedback_event", "source_count": 2},
        {"source_kind": "revision_event", "source_count": 6},
    ]
    assert sources == (
        detail["revision_event_count"]
        + detail["feedback_event_count"]
        + detail["decision_count"]
        + detail["edit_action_count"]
    )


def test_no_skill_row_holds_a_word_of_the_manuscript_or_a_persons_name(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    """Every text value the library stored is a label, an id or a pseudonym.

    The check is over what is *stored*, not over what the code is supposed
    to store: every text column of the six tables is read back and searched
    for the two names the file records, for the comment's words, and for any
    twelve-character run of the manuscript or of an inserted phrase.

    **Twelve characters, and not a shorter run.** A two-letter insertion
    such as ``in`` is a substring of the label ``insert``, and a witness
    that fails on that is a witness that fails for a reason that has nothing
    to do with the property it watches.
    """
    detail = _distil(api, owner["token"]).json()
    stored = _skill_rows(chain.context.store.session, detail["skill_id"])
    assert stored, "the fixture distilled nothing to check"
    chain.context.store.session.rollback()

    forbidden = {_ADVISOR, _STUDENT, "Lin", "Wang", "Define the parameter."}
    for paragraph in _PARAGRAPHS:
        forbidden.update(paragraph[i : i + 12] for i in range(len(paragraph) - 11))
    for revision in _REVISIONS:
        if len(revision.text) >= 12:
            forbidden.update(revision.text[i : i + 12] for i in range(len(revision.text) - 11))

    for column, value in stored:
        for phrase in forbidden:
            assert phrase not in value, f"{column} holds {phrase!r}"


def test_the_prompt_lines_are_counts_and_the_pseudonym(api: Harness, owner: dict[str, Any]) -> None:
    """The prompt lines are the whole vocabulary, zero counts included.

    A zero is information here: a marker who never moved text says so, and
    an agent reading ``reorder 0`` does not have to guess whether the label
    exists and went uncounted or was never a thing.
    """
    detail = _distil(api, owner["token"]).json()
    assert detail["prompt_summary"] == [
        "Selected revision style: advisor-2 (version 1)",
        "Edit kinds (tracked changes): insert 3, delete 3, move 0",
        "Phrasing moves (paragraphs touched): add 0, cut 0, compress 1, expand 1, "
        "reword 1, reorder 0",
        "Decision patterns (pieces of feedback): verdict_accepted 0, "
        "verdict_partly_accepted 0, verdict_rejected 1, verdict_pending 0, "
        "response_addressed 1, response_partially_addressed 0, response_not_addressed 0, "
        "response_pending 0, undecided 0",
    ]


def test_a_second_distillation_is_the_next_version_and_the_first_is_unchanged(
    api: Harness, owner: dict[str, Any]
) -> None:
    """A version is a row; distilling again writes beside it and rewrites nothing."""
    first = _distil(api, owner["token"]).json()
    second = _distil(api, owner["token"]).json()
    assert (first["version"], second["version"]) == (1, 2)
    assert first["skill_id"] != second["skill_id"]

    listed = api.get("/skills", session=owner["token"]).json()
    assert [entry["skill_id"] for entry in listed] == [second["skill_id"]]

    reread = api.get(f"/skills/{first['skill_id']}", session=owner["token"]).json()
    assert reread["version"] == 1
    assert reread["prompt_summary"][0].endswith("(version 1)")


def test_a_version_named_is_the_only_version_read(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    """The first version holds the marker's comments and none of the changes."""
    response = _distil(api, owner["token"], version_ids=[chain.version_id])
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "skill_without_source"


def test_the_operator_may_create_a_skill_and_the_row_names_the_actor(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    """The configured operator may create and archive, and the row says who did.

    **The owner's decision of 2026-12-13.** Creating a style is the
    deployment's operator curation, and the record carries the actor:
    without the column, a row could not say whether the version was created
    by the operator who signed in or by a bug.
    """
    distilled = _distil(api, owner["token"])
    assert distilled.status_code == 201, distilled.text
    skill_id = distilled.json()["skill_id"]

    archived = api.post(f"/skills/{skill_id}/archive", {}, session=owner["token"])
    assert archived.status_code == 200, archived.text
    # **The fields are read inside the reading block.** The read holds the
    # engine's write lock until it is rolled back, and an attribute touched
    # after the rollback would refresh through the same session and open a
    # new transaction the test never closes.
    with _reading(chain.context.store.session) as session:
        row = session.scalars(select(SkillRow)).one()
        assert row.distilled_by == owner["account_id"]
        assert row.status == "archived"
        assert row.archived_by == owner["account_id"]


def test_a_member_is_refused_creation_and_may_select_download_and_archive(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    """A member's part is to pick and download; creation is the operator's.

    **The owner's decision of 2026-12-13.** The operator curates the Skills
    and serves them; a member selects one, downloads it, and -- as the
    library was built -- retires one from selection. The witness drives both
    halves through the API: the operator's skill exists, the member's own
    creation is refused with the reason that names the rule and stores
    nothing, the operator's skill is in the member's list and downloads
    whole, and the member's archive records the member. **Archive was left
    as built**: the decision closed distillation, and the second archive
    below shows the first actor and moment are not rewritten.
    """
    created = _distil(api, owner["token"])
    assert created.status_code == 201, created.text
    skill_id = created.json()["skill_id"]

    invite = api.post("/organizations/invites", {"role": "member"}, session=owner["token"])
    assert invite.status_code == 201, invite.text
    member = api.sign_up("member@example.com", None, invite_code=str(invite.json()["code"]))
    member_token = str(member["token"])
    member_id = str(member["account"]["account_id"])
    assert str(member["account"]["organization"]["organization_id"]) == owner["organization_id"]

    refused = _distil(api, member_token)
    assert refused.status_code == 403, refused.text
    assert refused.json()["reason"] == "skill_creation_operator_only"
    assert "operator" in refused.json()["detail"]
    with _reading(chain.context.store.session) as session:
        assert len(list(session.scalars(select(SkillRow)).all())) == 1

    listed = api.get("/skills", session=member_token)
    assert listed.status_code == 200, listed.text
    assert [row["skill_id"] for row in listed.json()] == [skill_id]

    downloaded = api.get(f"/skills/{skill_id}/download", session=member_token)
    assert downloaded.status_code == 200, downloaded.text
    assert downloaded.json()["skill"]["skill_id"] == skill_id

    archived = api.post(f"/skills/{skill_id}/archive", {}, session=member_token)
    assert archived.status_code == 200, archived.text
    with _reading(chain.context.store.session) as session:
        row = session.scalars(select(SkillRow)).one()
        assert row.archived_by == member_id
        first_moment = row.archived_at

    again = api.post(f"/skills/{skill_id}/archive", {}, session=owner["token"])
    assert again.status_code == 200, again.text
    with _reading(chain.context.store.session) as session:
        row = session.scalars(select(SkillRow)).one()
        assert row.archived_by == member_id
        assert row.archived_at == first_moment


def test_an_organizations_owner_is_not_an_operator_unless_configured(
    api: Harness, other: dict[str, Any]
) -> None:
    """The membership role is not the capability; the deployment's list is.

    **The reading this pins away.** "The operator curates" could be read as
    "the organization's owner curates", which would give every
    organization's first account a capability the decision gave to the
    service. The other organization's owner is signed in, holds the
    ``owner`` membership, is not on the configured list, and is refused.
    """
    refused = _distil(api, other["token"])
    assert refused.status_code == 403, refused.text
    assert refused.json()["reason"] == "skill_creation_operator_only"


def test_an_unconfigured_service_refuses_creation_for_its_first_account(
    chain: ChainEnv,
) -> None:
    """With no operator address configured, creation is closed to everyone.

    **A missing variable is a closed door, not an open one.** The trial
    closed user-facing distillation, so a service nobody configured must not
    create styles for its first account; a default that allowed creation
    would reopen the surface on every deployment that forgot the variable.
    """
    mailer = CapturingMailer()
    app = create_app(chain.context, event_source=UnwiredEventSource(), accounts_mailer=mailer)
    with TestClient(app) as wired:
        harness = Harness(wired, mailer)
        issued = harness.sign_up("closed@example.com", "Closed Lab")
        refused = _distil(harness, str(issued["token"]))
    assert refused.status_code == 403, refused.text
    assert refused.json()["reason"] == "skill_creation_operator_only"


def test_the_operator_list_is_read_normalized_and_comma_separated() -> None:
    """The deployment may spell the addresses in any case and with spaces."""
    configuration = SkillOperatorConfiguration.from_environment(
        {"LABCAIRN_SKILL_OPERATORS": " Owner@Example.com , , second@example.org "}
    )
    assert configuration.accounts == frozenset({"owner@example.com", "second@example.org"})


def test_an_unset_operator_list_configures_none() -> None:
    """No variable is the closed default, not a blank address."""
    assert SkillOperatorConfiguration.from_environment({}).accounts == frozenset()


def test_a_malformed_operator_address_is_refused_at_startup() -> None:
    """An entry that can never match an account is refused, not skipped.

    **The defect this pins.** A skipped entry would leave a deployment that
    meant to name an operator running with none, and every request would
    still answer -- the green report nobody questions.
    """
    with pytest.raises(SkillOperatorConfigurationError) as refusal:
        SkillOperatorConfiguration.from_environment({"LABCAIRN_SKILL_OPERATORS": "the operator"})
    assert refusal.value.reason == "skill_operator_not_an_address"


def test_the_service_builder_carries_the_operator_list(chain: ChainEnv) -> None:
    """The host hands the deployment's list to the app it builds."""
    from labcairn.cli.commands import service_app

    app = service_app(
        chain.context,
        host="127.0.0.1",
        port=8000,
        extra_origins=(),
        static_dir=None,
        skill_operators=("Owner@Example.com",),
    )
    assert app.state.skill_operators == frozenset({"owner@example.com"})


# --------------------------------------------------------------------------- #
# the refusals
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "display_name",
    ["Prof. Lin", "tianzhi-wang", "Lin", "advisor 2", "Advisor-2", "advisor_2", "advisor-2!"],
)
def test_a_display_name_that_is_not_a_role_pseudonym_is_refused(
    api: Harness, chain: ChainEnv, owner: dict[str, Any], display_name: str
) -> None:
    """A skill is called by a role, and a person's name is not a role."""
    response = _distil(api, owner["token"], display_name=display_name)
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "skill_name_not_a_role"
    assert _stored_skills(chain) == []


def test_a_source_the_policy_denies_is_refused_before_anything_is_stored(
    chain: ChainEnv, owner: dict[str, Any], tmp_path: Path
) -> None:
    """A denial is a refusal, not a partial distillation of the permitted half."""
    deny = PermissionPolicy.from_rules([Rule(effect=Permission.DENY, pattern="**")])
    mailer = CapturingMailer()
    app = create_app(
        replace(chain.context, policy=deny),
        event_source=UnwiredEventSource(),
        accounts_mailer=mailer,
        skill_operators=(_OPERATOR_ADDRESS,),
    )
    with TestClient(app) as wired:
        harness = Harness(wired, mailer)
        response = _distil(harness, owner["token"])
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "permission_denied"
    assert _stored_skills(chain) == []


def test_a_project_that_names_no_grant_is_refused(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    """The permission is denied by the absence of a row, not by a flag."""
    session = chain.context.store.session
    project = session.get(PaperProjectRow, chain.project_id)
    assert project is not None
    project.consent_ref = None
    session.commit()

    response = _distil(api, owner["token"])
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "consent_no_grant"
    assert _stored_skills(chain) == []


def test_a_withdrawn_grant_is_refused(api: Harness, chain: ChainEnv, owner: dict[str, Any]) -> None:
    """A grant that was withdrawn is not the same as one never given, and neither is read."""
    session = chain.context.store.session
    grant = session.get(AccessGrantRow, _GRANT_ID)
    assert grant is not None
    grant.state = "withdrawn"
    grant.withdrawn_at = MOMENT
    grant.withdrawn_by = "the-owner"
    grant.withdrawal_reason = "the owner withdrew it"
    session.commit()

    response = _distil(api, owner["token"])
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "consent_grant_withdrawn"
    assert _stored_skills(chain) == []


def test_a_version_the_projects_do_not_hold_is_refused(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    response = _distil(api, owner["token"], version_ids=["ver-nowhere"])
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "skill_version_not_in_project"
    assert _stored_skills(chain) == []


def test_a_project_the_store_does_not_hold_is_refused(api: Harness, owner: dict[str, Any]) -> None:
    response = api.post(
        "/skills",
        {"display_name": "advisor-2", "project_ids": ["proj-nowhere"]},
        session=owner["token"],
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "chain_project_not_found"


# --------------------------------------------------------------------------- #
# the visibility
# --------------------------------------------------------------------------- #


def test_a_request_without_a_session_is_refused(api: Harness) -> None:
    """There is no organization an anonymous reader could be reading."""
    response = api.get("/skills")
    assert response.status_code == 401, response.text
    assert response.json()["reason"] == "session_missing"


def test_another_organizations_skill_is_answered_as_one_that_is_not_there(
    api: Harness, chain: ChainEnv, owner: dict[str, Any], other: dict[str, Any]
) -> None:
    """The list, the detail, the download and the selection all refuse, and none says why."""
    detail = _distil(api, owner["token"]).json()
    skill_id = detail["skill_id"]

    listed = api.get("/skills", session=other["token"]).json()
    assert listed == []

    read = api.get(f"/skills/{skill_id}", session=other["token"])
    assert read.status_code == 403, read.text
    assert read.json()["reason"] == "skill_not_found"

    versioned = api.get(f"/skills/{skill_id}/versions", session=other["token"])
    assert versioned.status_code == 403, versioned.text
    assert versioned.json()["reason"] == "skill_not_found"

    downloaded = api.get(f"/skills/{skill_id}/download", session=other["token"])
    assert downloaded.status_code == 403, downloaded.text
    assert downloaded.json()["reason"] == "skill_not_found"
    assert "content-disposition" not in downloaded.headers

    selected = api.put(
        "/review/round/skill",
        {"project_id": "proj-1", "version_id": "ver-2", "skill_id": skill_id},
        session=other["token"],
    )
    assert selected.status_code == 403, selected.text
    assert selected.json()["reason"] == "skill_not_found"

    archived = api.post(f"/skills/{skill_id}/archive", {}, session=other["token"])
    assert archived.status_code == 403, archived.text
    assert archived.json()["reason"] == "skill_not_found"
    assert _stored_selections(chain) == []


# --------------------------------------------------------------------------- #
# the download
# --------------------------------------------------------------------------- #


def test_a_download_is_the_detail_as_one_named_json_document(
    api: Harness, owner: dict[str, Any]
) -> None:
    """The file is the detail route's shape, in one document, under a name.

    **Four properties, and each would pass a test that read only the status
    code.** The content type says the bytes are JSON and that they are UTF-8;
    the disposition says the name and that the browser writes them down
    rather than opening them; the body is one document whose ``skill`` is
    byte-for-byte what ``GET /skills/{id}`` answers; and the moment the
    document says it was exported is the moment it was.

    The comparison is between two HTTP answers and not between an answer and
    the model it was built from, so a route that narrowed the detail — a
    "download-shaped" view — would fail here.
    """
    detail = _distil(api, owner["token"]).json()

    before = datetime.now(UTC)
    response = api.get(f"/skills/{detail['skill_id']}/download", session=owner["token"])
    after = datetime.now(UTC)
    assert response.status_code == 200, response.text

    assert response.headers["content-type"] == "application/json; charset=utf-8"
    assert (
        response.headers["content-disposition"]
        == f'attachment; filename="{detail["display_name"]}-v{detail["version"]}.skill.json"'
    )

    document = response.json()
    assert list(document) == ["format", "exported_at", "skill"]
    assert document["format"] == "labcairn.skill/1"
    settled = datetime.fromisoformat(document["exported_at"])
    assert settled.tzinfo is not None and settled.utcoffset() == timedelta(0)
    assert before <= settled <= after

    read = api.get(f"/skills/{detail['skill_id']}", session=owner["token"])
    assert read.status_code == 200, read.text
    assert document["skill"] == read.json()
    assert document["skill"]["distilled_by"] == owner["account_id"]
    assert document["skill"]["distilled_by_display_name"] == owner["display_name"]


def test_a_download_of_an_archived_skill_is_still_served(
    api: Harness, owner: dict[str, Any]
) -> None:
    """Archiving retires a style from selection; it does not take the file away.

    A member who downloaded a skill before it was archived has the same
    bytes afterwards, and a member downloading one the library still holds
    gets them. The detail answers the archived skill too — the two routes
    read one model — and the download says the same status the detail does.
    """
    detail = _distil(api, owner["token"]).json()
    archived = api.post(f"/skills/{detail['skill_id']}/archive", {}, session=owner["token"])
    assert archived.status_code == 200, archived.text
    assert archived.json()["status"] == "archived"

    response = api.get(f"/skills/{detail['skill_id']}/download", session=owner["token"])
    assert response.status_code == 200, response.text
    assert response.json()["skill"] == archived.json()
    assert response.json()["skill"]["status"] == "archived"


@pytest.mark.parametrize(
    ("session", "reason"),
    [
        (None, "session_missing"),
        ("a session this service never issued", "session_invalid"),
    ],
)
def test_a_download_without_a_usable_session_is_refused(
    api: Harness, owner: dict[str, Any], session: str | None, reason: str
) -> None:
    """There is no organization an anonymous reader could be downloading from."""
    skill_id = _distil(api, owner["token"]).json()["skill_id"]

    response = api.get(f"/skills/{skill_id}/download", session=session)
    assert response.status_code == 401, response.text
    assert response.json()["reason"] == reason
    assert "content-disposition" not in response.headers


def test_a_download_without_the_service_token_is_refused_for_the_missing_session(
    api: Harness, owner: dict[str, Any]
) -> None:
    """A read needs no service token, and the account session is still required.

    **``session_required`` is not among this route's answers, deliberately.**
    The service token guards the routes that change something; a download
    changes nothing, and the account session is what a library read is
    scoped by. The contract's own list names the three session reasons a
    client may have to quote, and on this route the two that can happen are
    ``session_missing`` and ``session_invalid``.
    """
    skill_id = _distil(api, owner["token"]).json()["skill_id"]

    response = api.client.get(f"/skills/{skill_id}/download")
    assert response.status_code == 401, response.text
    assert response.json()["reason"] == "session_missing"
    assert "content-disposition" not in response.headers


def test_a_download_of_an_id_the_organization_does_not_hold_is_not_there(
    api: Harness, owner: dict[str, Any]
) -> None:
    """The refusal is the detail's own, and it says only that the id is unknown."""
    response = api.get("/skills/no-such-skill/download", session=owner["token"])
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "skill_not_found"


# --------------------------------------------------------------------------- #
# the selection
# --------------------------------------------------------------------------- #


def test_a_round_selects_a_skill_and_the_rounds_read_returns_it(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    detail = _distil(api, owner["token"]).json()
    skill_id = detail["skill_id"]

    selected = api.put(
        "/review/round/skill",
        {"project_id": "proj-1", "version_id": "ver-2", "skill_id": skill_id},
        session=owner["token"],
    )
    assert selected.status_code == 200, selected.text
    assert selected.json() == {
        "project_id": "proj-1",
        "version_id": "ver-2",
        "skill_id": skill_id,
        "organization_id": owner["organization_id"],
        "selected_by": owner["account_id"],
        "selected_at": selected.json()["selected_at"],
    }

    rounds = api.get("/review/rounds").json()
    by_version = {entry["version_id"]: entry for entry in rounds}
    assert by_version["ver-2"]["skill_id"] == skill_id
    assert by_version["ver-1"]["skill_id"] is None

    newest = api.get("/review/round").json()
    assert (newest["version_id"], newest["skill_id"]) == ("ver-2", skill_id)

    reread = api.get(f"/skills/{skill_id}", session=owner["token"]).json()
    assert reread["selected_round_count"] == 1


def test_a_round_selects_at_most_one_skill_and_selecting_again_replaces_it(
    api: Harness, owner: dict[str, Any]
) -> None:
    first = _distil(api, owner["token"]).json()
    second = _distil(api, owner["token"], display_name="reviewer-b").json()
    body = {"project_id": "proj-1", "version_id": "ver-2"}
    assert (
        api.put(
            "/review/round/skill", {**body, "skill_id": first["skill_id"]}, session=owner["token"]
        ).status_code
        == 200
    )
    assert (
        api.put(
            "/review/round/skill", {**body, "skill_id": second["skill_id"]}, session=owner["token"]
        ).status_code
        == 200
    )

    rounds = {entry["version_id"]: entry["skill_id"] for entry in api.get("/review/rounds").json()}
    assert rounds["ver-2"] == second["skill_id"]
    assert (
        api.get(f"/skills/{first['skill_id']}", session=owner["token"]).json()[
            "selected_round_count"
        ]
        == 0
    )
    assert (
        api.get(f"/skills/{second['skill_id']}", session=owner["token"]).json()[
            "selected_round_count"
        ]
        == 1
    )


def test_a_round_that_is_not_a_version_of_the_project_selects_nothing(
    api: Harness, owner: dict[str, Any]
) -> None:
    skill_id = _distil(api, owner["token"]).json()["skill_id"]
    response = api.put(
        "/review/round/skill",
        {"project_id": "proj-1", "version_id": "ver-nowhere", "skill_id": skill_id},
        session=owner["token"],
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "skill_version_not_in_project"


def test_an_archived_skill_is_not_selected_and_keeps_its_record(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    detail = _distil(api, owner["token"]).json()
    skill_id = detail["skill_id"]

    archived = api.post(f"/skills/{skill_id}/archive", {}, session=owner["token"])
    assert archived.status_code == 200, archived.text
    assert archived.json()["status"] == "archived"
    assert archived.json()["archived_at"] is not None
    # Archiving again is the same answer, and the moment does not move.
    again = api.post(f"/skills/{skill_id}/archive", {}, session=owner["token"]).json()
    assert again["archived_at"] == archived.json()["archived_at"]

    selected = api.put(
        "/review/round/skill",
        {"project_id": "proj-1", "version_id": "ver-2", "skill_id": skill_id},
        session=owner["token"],
    )
    assert selected.status_code == 403, selected.text
    assert selected.json()["reason"] == "skill_not_active"
    assert _stored_selections(chain) == []

    # The record and its provenance are still there to be read.
    reread = api.get(f"/skills/{skill_id}", session=owner["token"]).json()
    assert reread["revision_event_count"] == 6
    assert reread["provenance"]


def test_clearing_a_selection_removes_it_and_clearing_twice_is_refused(
    api: Harness, owner: dict[str, Any]
) -> None:
    skill_id = _distil(api, owner["token"]).json()["skill_id"]
    body = {"project_id": "proj-1", "version_id": "ver-2", "skill_id": skill_id}
    assert api.put("/review/round/skill", body, session=owner["token"]).status_code == 200

    cleared = api.delete(
        "/review/round/skill?project_id=proj-1&version_id=ver-2", session=owner["token"]
    )
    assert cleared.status_code == 204, cleared.text
    rounds = {entry["version_id"]: entry["skill_id"] for entry in api.get("/review/rounds").json()}
    assert rounds["ver-2"] is None

    again = api.delete(
        "/review/round/skill?project_id=proj-1&version_id=ver-2", session=owner["token"]
    )
    assert again.status_code == 403, again.text
    assert again.json()["reason"] == "skill_selection_not_found"


def test_another_organization_cannot_clear_a_selection(
    api: Harness, owner: dict[str, Any], other: dict[str, Any]
) -> None:
    skill_id = _distil(api, owner["token"]).json()["skill_id"]
    assert (
        api.put(
            "/review/round/skill",
            {"project_id": "proj-1", "version_id": "ver-2", "skill_id": skill_id},
            session=owner["token"],
        ).status_code
        == 200
    )

    cleared = api.delete(
        "/review/round/skill?project_id=proj-1&version_id=ver-2", session=other["token"]
    )
    assert cleared.status_code == 403, cleared.text
    assert cleared.json()["reason"] == "skill_selection_not_found"
    rounds = {entry["version_id"]: entry["skill_id"] for entry in api.get("/review/rounds").json()}
    assert rounds["ver-2"] == skill_id


# --------------------------------------------------------------------------- #
# the prompt
# --------------------------------------------------------------------------- #


def _a_conversation(api: Harness) -> str:
    started = api.post("/conversations", {"project_id": "proj-1", "title": None})
    assert started.status_code == 201, started.text
    return str(started.json()["conversation_id"])


def _send(api: Harness, conversation_id: str, session: str | None) -> dict[str, Any]:
    response = api.post(
        f"/conversations/{conversation_id}/messages",
        {"text": "What did the advisor change?"},
        session=session,
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


def test_the_prompt_carries_the_selected_skills_summary(
    api: Harness, owner: dict[str, Any]
) -> None:
    """The conversation's newest round selected a skill, and the prompt names it."""
    detail = _distil(api, owner["token"]).json()
    assert (
        api.put(
            "/review/round/skill",
            {"project_id": "proj-1", "version_id": "ver-2", "skill_id": detail["skill_id"]},
            session=owner["token"],
        ).status_code
        == 200
    )
    conversation_id = _a_conversation(api)

    turn = _send(api, conversation_id, owner["token"])
    prompt = turn["agent_prompt"]
    assert prompt["skill_id"] == detail["skill_id"]
    assert prompt["skill_display_name"] == "advisor-2"
    assert prompt["skill_version"] == 1
    for line in detail["prompt_summary"]:
        assert line in prompt["text"]
    assert "You never decide" in prompt["text"]
    # The turn is still deferred: a prompt composed is not a model consulted.
    assert turn["reply_deferred"] is True
    assert turn["agent_reply"] is None


def test_the_prompt_carries_no_skill_where_no_round_selected_one(
    api: Harness, owner: dict[str, Any]
) -> None:
    conversation_id = _a_conversation(api)
    prompt = _send(api, conversation_id, owner["token"])["agent_prompt"]
    assert prompt["skill_id"] is None
    assert prompt["skill_display_name"] is None
    assert prompt["skill_version"] is None
    assert "Selected revision style" not in prompt["text"]
    assert "You read and propose" in prompt["text"]


def test_the_prompt_carries_no_skill_for_a_request_with_no_session(
    api: Harness, owner: dict[str, Any]
) -> None:
    """The local workspace's own request names no organization and gets no style."""
    detail = _distil(api, owner["token"]).json()
    assert (
        api.put(
            "/review/round/skill",
            {"project_id": "proj-1", "version_id": "ver-2", "skill_id": detail["skill_id"]},
            session=owner["token"],
        ).status_code
        == 200
    )
    conversation_id = _a_conversation(api)

    prompt = _send(api, conversation_id, None)["agent_prompt"]
    assert prompt["skill_id"] is None
    assert "Selected revision style" not in prompt["text"]


def test_the_prompt_carries_no_skill_for_another_organization(
    api: Harness, owner: dict[str, Any], other: dict[str, Any]
) -> None:
    """A style never reaches an agent through a round another organization selected it on."""
    detail = _distil(api, owner["token"]).json()
    assert (
        api.put(
            "/review/round/skill",
            {"project_id": "proj-1", "version_id": "ver-2", "skill_id": detail["skill_id"]},
            session=owner["token"],
        ).status_code
        == 200
    )
    conversation_id = _a_conversation(api)

    prompt = _send(api, conversation_id, other["token"])["agent_prompt"]
    assert prompt["skill_id"] is None
    assert "Selected revision style" not in prompt["text"]


def test_an_archived_skill_stops_being_consulted_and_the_round_still_names_it(
    api: Harness, owner: dict[str, Any]
) -> None:
    detail = _distil(api, owner["token"]).json()
    assert (
        api.put(
            "/review/round/skill",
            {"project_id": "proj-1", "version_id": "ver-2", "skill_id": detail["skill_id"]},
            session=owner["token"],
        ).status_code
        == 200
    )
    conversation_id = _a_conversation(api)
    assert (
        _send(api, conversation_id, owner["token"])["agent_prompt"]["skill_id"]
        == detail["skill_id"]
    )

    assert (
        api.post(f"/skills/{detail['skill_id']}/archive", {}, session=owner["token"]).status_code
        == 200
    )
    prompt = _send(api, conversation_id, owner["token"])["agent_prompt"]
    assert prompt["skill_id"] is None
    assert "Selected revision style" not in prompt["text"]

    rounds = {entry["version_id"]: entry["skill_id"] for entry in api.get("/review/rounds").json()}
    assert rounds["ver-2"] == detail["skill_id"]


def test_the_list_keeps_archived_records_available_on_request(
    api: Harness, owner: dict[str, Any]
) -> None:
    """The default list is selectable rows; include_archived adds retired records.

    The library list used to drop an archived skill with no way back to its
    record from the page. The opt-in read keeps the newest archived row of
    each name beside the active rows while drafts stay out of both reads.
    """
    active = _distil(api, owner["token"]).json()
    archived = _distil(api, owner["token"], display_name="reviewer-b").json()
    draft = _distil(api, owner["token"], publish=False).json()
    assert (
        api.post(f"/skills/{archived['skill_id']}/archive", {}, session=owner["token"]).status_code
        == 200
    )

    default = api.get("/skills", session=owner["token"])
    assert default.status_code == 200, default.text
    assert [row["skill_id"] for row in default.json()] == [active["skill_id"]]

    with_archived = api.get("/skills?include_archived=true", session=owner["token"])
    assert with_archived.status_code == 200, with_archived.text
    assert {row["skill_id"]: row["status"] for row in with_archived.json()} == {
        active["skill_id"]: "active",
        archived["skill_id"]: "archived",
    }
    assert draft["skill_id"] not in {row["skill_id"] for row in with_archived.json()}


def test_a_presented_session_that_is_not_good_is_refused_not_downgraded(
    api: Harness, owner: dict[str, Any]
) -> None:
    """A bad session is a refusal; silently treating it as no session would answer it."""
    conversation_id = _a_conversation(api)
    response = api.post(
        f"/conversations/{conversation_id}/messages",
        {"text": "What did the advisor change?"},
        session="not-a-session-this-service-issued",
    )
    assert response.status_code == 401, response.text
    assert response.json()["reason"] == "session_invalid"


# --------------------------------------------------------------------------- #
# the consent and the draft state
#
# The witnesses above call ``_distil``, which publishes what it distilled;
# these call the routes directly, because the state between the two calls is
# the property under test.
# --------------------------------------------------------------------------- #


def test_a_distillation_without_a_consent_is_refused_and_writes_nothing(
    api: Harness, chain: ChainEnv
) -> None:
    """The mentor's rule is enforced by the service, not only by the runbook.

    The chain's material is fully authorized and would distil; the only
    missing fact is the consent. The refusal is ``skill_consent_required``,
    and the library holds no row afterwards — a gate that checked the consent
    after writing would leave a skill the rule forbids.

    Red by: removing ``require_consent`` from ``distil_skill``.
    """
    issued = api.sign_up("owner@example.com", "Cairn Lab")
    session = str(issued["token"])
    response = api.post(
        "/skills",
        {"display_name": "advisor-2", "project_ids": ["proj-1"], "version_ids": ["ver-1"]},
        session=session,
    )
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "skill_consent_required"

    listed = api.get("/skills", session=session)
    assert listed.status_code == 200
    assert listed.json() == []


def test_a_consent_covers_the_versions_it_names_and_no_others(
    api: Harness, owner: dict[str, Any], chain: ChainEnv
) -> None:
    """A consent over one version does not cover a batch reading two.

    The recorded consent names ``ver-1`` only; the distillation resolves
    every version of ``proj-1``, and ``ver-2`` is not in the list. Coverage is
    a subset and the version list is exact, so this is the refusal.

    Red by: matching the consent on project ids alone.
    """
    partial = _record_consent(
        api,
        owner["token"],
        consent_id="consent-one-version",
        mentor="advisor-2",
        version_ids=(chain.version_id,),
    )
    assert partial.status_code == 201, partial.text

    # The owner's fixture already recorded a full consent; name a role no
    # consent covers to isolate the version-coverage rule.
    response = api.post(
        "/skills",
        {
            "display_name": "reviewer-b",
            "project_ids": ["proj-1"],
            "version_ids": [chain.version_id, chain.second_version_id],
        },
        session=owner["token"],
    )
    assert response.status_code == 201, response.text

    other = api.post(
        "/skills",
        {
            "display_name": "editor-c",
            "project_ids": ["proj-1"],
            "version_ids": [chain.version_id],
        },
        session=owner["token"],
    )
    assert other.status_code == 403, other.text
    assert other.json()["reason"] == "skill_consent_required"

    # And a consent recorded for ``editor-c`` over one version still does not
    # cover a batch that reads both.
    one = _record_consent(
        api,
        owner["token"],
        consent_id="consent-editor-one",
        mentor="editor-c",
        version_ids=(chain.version_id,),
    )
    assert one.status_code == 201, one.text
    two = api.post(
        "/skills",
        {
            "display_name": "editor-c",
            "project_ids": ["proj-1"],
            "version_ids": [chain.version_id, chain.second_version_id],
        },
        session=owner["token"],
    )
    assert two.status_code == 403, two.text
    assert two.json()["reason"] == "skill_consent_required"


def test_a_distillation_lands_in_draft_and_is_published_by_the_curator(
    api: Harness, owner: dict[str, Any], chain: ChainEnv
) -> None:
    """Draft is invisible to the list and refused by selection; publish ends both.

    The flow the runbook describes is distil → verify → publish, and this
    witness holds the middle state: the curator holds the id and may read the
    detail, the organization's list does not show it, and a round cannot
    select it.

    Red by: writing ``active`` in ``distil_skill``, or listing every status
    in ``list_skills``.
    """
    distilled = api.post(
        "/skills",
        {"display_name": "advisor-2", "project_ids": ["proj-1"]},
        session=owner["token"],
    )
    assert distilled.status_code == 201, distilled.text
    skill_id = distilled.json()["skill_id"]
    assert distilled.json()["status"] == "draft"

    assert api.get("/skills", session=owner["token"]).json() == []

    detail = api.get(f"/skills/{skill_id}", session=owner["token"])
    assert detail.status_code == 200, detail.text
    assert detail.json()["status"] == "draft"

    selected = api.put(
        "/review/round/skill",
        {"project_id": "proj-1", "version_id": "ver-1", "skill_id": skill_id},
        session=owner["token"],
    )
    assert selected.status_code == 403, selected.text
    assert selected.json()["reason"] == "skill_not_active"

    published = api.post(f"/skills/{skill_id}/publish", {}, session=owner["token"])
    assert published.status_code == 200, published.text
    assert published.json()["status"] == "active"

    # **The publication is a record, not only a flag.** The row says which
    # account verified it and when.
    with _reading(chain.context.store.session) as session:
        row = session.scalars(select(SkillRow).where(SkillRow.skill_id == skill_id)).one()
        assert row.published_by == owner["account_id"]
        assert row.published_at is not None

    listed = api.get("/skills", session=owner["token"]).json()
    assert [entry["skill_id"] for entry in listed] == [skill_id]

    selected_again = api.put(
        "/review/round/skill",
        {"project_id": "proj-1", "version_id": "ver-1", "skill_id": skill_id},
        session=owner["token"],
    )
    assert selected_again.status_code == 200, selected_again.text


def test_a_draft_version_does_not_hide_the_published_one(
    api: Harness, owner: dict[str, Any]
) -> None:
    """The list shows the newest *published* version of a name.

    A second distillation lands in draft; the organization's members keep the
    published version 1 they already had.

    Red by: taking the newest version regardless of status.
    """
    first = api.post(
        "/skills",
        {"display_name": "advisor-2", "project_ids": ["proj-1"]},
        session=owner["token"],
    ).json()
    assert (
        api.post(f"/skills/{first['skill_id']}/publish", {}, session=owner["token"]).status_code
        == 200
    )

    second = api.post(
        "/skills",
        {"display_name": "advisor-2", "project_ids": ["proj-1"]},
        session=owner["token"],
    ).json()
    assert second["version"] == 2
    assert second["status"] == "draft"

    listed = api.get("/skills", session=owner["token"]).json()
    assert [(entry["skill_id"], entry["version"]) for entry in listed] == [(first["skill_id"], 1)]


def test_a_withdrawal_retires_the_versions_distilled_under_it(
    api: Harness, owner: dict[str, Any]
) -> None:
    """Withdrawal is an event with an effect, not a flag nobody reads.

    The draft was distilled under the consent; withdrawing archives it, and a
    new distillation over the same versions is refused because no active
    consent covers them.

    Red by: stamping ``withdrawn_at`` and leaving the derived rows alone.
    """
    distilled = api.post(
        "/skills",
        {"display_name": "advisor-2", "project_ids": ["proj-1"]},
        session=owner["token"],
    ).json()
    assert (
        api.post(f"/skills/{distilled['skill_id']}/publish", {}, session=owner["token"]).status_code
        == 200
    )

    withdrawn = api.post("/skills/consents/consent-advisor-2/withdraw", {}, session=owner["token"])
    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["withdrawn_at"] is not None

    detail = api.get(f"/skills/{distilled['skill_id']}", session=owner["token"])
    assert detail.json()["status"] == "archived"
    assert api.get("/skills", session=owner["token"]).json() == []

    again = api.post(
        "/skills",
        {"display_name": "advisor-2", "project_ids": ["proj-1"]},
        session=owner["token"],
    )
    assert again.status_code == 403, again.text
    assert again.json()["reason"] == "skill_consent_required"


def test_a_consent_names_roles_and_a_duplicate_id_is_not_rewritten(
    api: Harness, owner: dict[str, Any], chain: ChainEnv
) -> None:
    """A person's name is refused, and a recorded id is a recorded event.

    Red by: accepting the name, or overwriting the row a second id names.
    """
    person = _record_consent(
        api,
        owner["token"],
        consent_id="consent-a-person",
        mentor="Prof. Lin",
        version_ids=(chain.version_id,),
    )
    assert person.status_code == 403, person.text
    assert person.json()["reason"] == "skill_consent_invalid"

    duplicate = _record_consent(
        api,
        owner["token"],
        consent_id="consent-advisor-2",
        mentor="advisor-2",
        version_ids=(chain.version_id,),
    )
    assert duplicate.status_code == 403, duplicate.text
    assert duplicate.json()["reason"] == "skill_consent_duplicate"


def test_the_consent_and_publish_routes_are_the_operators(
    api: Harness, owner: dict[str, Any], chain: ChainEnv
) -> None:
    """A member cannot record a consent or publish a draft.

    The capability is the deployment's, exactly as the distillation's; a
    member who could publish would be verifying the curator's work.

    Red by: dropping the ``_skill_operator`` dependency from either route.
    """
    invite = api.post("/organizations/invites", {"role": "member"}, session=owner["token"])
    assert invite.status_code == 201, invite.text
    member = api.sign_up("member@example.com", None, invite_code=str(invite.json()["code"]))
    member_token = str(member["token"])
    distilled = api.post(
        "/skills",
        {"display_name": "advisor-2", "project_ids": ["proj-1"]},
        session=owner["token"],
    ).json()

    consent = _record_consent(
        api,
        member_token,
        consent_id="consent-member",
        mentor="advisor-2",
        version_ids=(chain.version_id,),
    )
    assert consent.status_code == 403, consent.text
    assert consent.json()["reason"] == "skill_creation_operator_only"

    published = api.post(f"/skills/{distilled['skill_id']}/publish", {}, session=member_token)
    assert published.status_code == 403, published.text
    assert published.json()["reason"] == "skill_creation_operator_only"


# --------------------------------------------------------------------------- #
# the version history (O5)
# --------------------------------------------------------------------------- #


def test_the_version_history_is_the_chain_newest_first_with_its_notes(
    api: Harness, owner: dict[str, Any]
) -> None:
    """The whole chain of the name, newest first, with the note recorded.

    The id names one row; the history is every row of the organization under
    the same display name. A note is drawn only where the operator wrote one,
    an empty note is ``null`` rather than an empty string, and the archive
    time is present on exactly the archived row. Newest first is part of the
    answer, not only of the sheet's sort.
    """
    first = api.post(
        "/skills",
        {"display_name": "advisor-2", "project_ids": ["proj-1"]},
        session=owner["token"],
    )
    assert first.status_code == 201, first.text
    first_id = str(first.json()["skill_id"])
    published = api.post(f"/skills/{first_id}/publish", {}, session=owner["token"])
    assert published.status_code == 200, published.text
    second = api.post(
        "/skills",
        {
            "display_name": "advisor-2",
            "project_ids": ["proj-1"],
            "summary": "  second pass  ",
        },
        session=owner["token"],
    )
    assert second.status_code == 201, second.text
    second_id = str(second.json()["skill_id"])
    archived = api.post(f"/skills/{first_id}/archive", {}, session=owner["token"])
    assert archived.status_code == 200, archived.text

    response = api.get(f"/skills/{first_id}/versions", session=owner["token"])
    assert response.status_code == 200, response.text
    entries = response.json()
    assert [entry["version"] for entry in entries] == [2, 1]
    assert [entry["skill_id"] for entry in entries] == [second_id, first_id]
    assert [entry["status"] for entry in entries] == ["draft", "archived"]
    assert [entry["summary"] for entry in entries] == ["second pass", None]
    assert [entry["distilled_by_role"] for entry in entries] == ["owner", "owner"]
    assert entries[0]["archived_at"] is None
    assert entries[1]["archived_at"] is not None
    assert all(datetime.fromisoformat(entry["created_at"]) for entry in entries)
    # **A role, not a person.** The account's display name never crosses.
    assert owner["display_name"] not in response.text


def test_the_history_names_the_actors_membership_role_not_the_account(
    api: Harness, chain: ChainEnv, owner: dict[str, Any]
) -> None:
    """``distilled_by_role`` is read from the membership, and is null without one.

    A member of the organization carries ``member``; an account the
    organization holds no membership for carries ``null``. Neither answer
    carries the account's id or its display name: the history says which
    role, not which person.
    """
    detail = _distil(api, owner["token"]).json()
    skill_id = str(detail["skill_id"])

    invite = api.post("/organizations/invites", {"role": "member"}, session=owner["token"])
    assert invite.status_code == 201, invite.text
    member = api.sign_up("member@example.com", None, invite_code=str(invite.json()["code"]))
    member_id = str(member["account"]["account_id"])

    session = chain.context.store.session
    row = session.scalars(select(SkillRow).where(SkillRow.skill_id == skill_id)).one()
    row.distilled_by = member_id
    session.commit()

    entries = api.get(f"/skills/{skill_id}/versions", session=owner["token"]).json()
    assert [entry["distilled_by_role"] for entry in entries] == ["member"]

    row = session.scalars(select(SkillRow).where(SkillRow.skill_id == skill_id)).one()
    row.distilled_by = "acct-with-no-membership"
    session.commit()

    entries = api.get(f"/skills/{skill_id}/versions", session=owner["token"]).json()
    assert [entry["distilled_by_role"] for entry in entries] == [None]


def test_a_note_is_one_bounded_line(api: Harness, chain: ChainEnv, owner: dict[str, Any]) -> None:
    """A note longer than the column, or split across lines, is refused.

    The route's body refuses the length at the edge; the application layer
    refuses it too, so a caller that does not pass through the route cannot
    store a note the column could not hold. A refused note is not truncated:
    a truncated sentence is one the operator did not write.
    """
    too_long = api.post(
        "/skills",
        {
            "display_name": "advisor-2",
            "project_ids": ["proj-1"],
            "summary": "x" * 501,
        },
        session=owner["token"],
    )
    assert too_long.status_code == 422, too_long.text

    with pytest.raises(ApplicationRefusedError) as refused:
        distil_skill(
            chain.context,
            organization_id=owner["organization_id"],
            display_name="advisor-2",
            project_ids=["proj-1"],
            distilled_by=owner["account_id"],
            summary="x" * 501,
        )
    assert refused.value.reason.value == "skill_summary_invalid"

    with pytest.raises(ApplicationRefusedError) as broken:
        distil_skill(
            chain.context,
            organization_id=owner["organization_id"],
            display_name="advisor-2",
            project_ids=["proj-1"],
            distilled_by=owner["account_id"],
            summary="first line\nsecond line",
        )
    assert broken.value.reason.value == "skill_summary_invalid"
