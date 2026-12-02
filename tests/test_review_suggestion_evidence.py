"""The suggestion's evidence, witnessed at the seam and at the wire.

Plan §6.2 asks the workbench to show "the advice and the evidence it rests
on"; ADR-0018 D3 puts ``evidence_refs`` on the advice's typed output and
ADR-0017 D5 defines the references as "what decided it — the evidence rows,
the check log, or the person". What this file witnesses is that the review
seam carries that field end to end — the write, the read, and the refusal
that stands where the store cannot hold the field.

**The schema is a fact about the database, so this file is written against
both of its worlds rather than against one of them.** Until the migration
that adds ``review_suggestions.evidence_refs`` lands, a suggestion written
with evidence is refused by name — recorded smaller would say the advice
stands on nothing when it does not. Once the column exists, the same write
round-trips: what was recorded reads back. One witness, asserted against
whatever schema the run is on, holds in both worlds and needs no edit when
the migration lands.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from binding_support import (
    EDITABLE_TEXT,
    MODEL_AUTHOR,
    MOMENT,
    BindingFixture,
    build_binding_fixture,
)
from fastapi.testclient import TestClient
from store_support import StoreEnv
from store_support import env as _shared_env

from labcairn.api.app import create_app
from labcairn.application.context import ApplicationContext
from labcairn.papers.feedback import record_feedback

pytestmark = pytest.mark.integration

env = _shared_env


class _NoEvents:
    """An event source that serves nothing: the review routes do not stream."""

    def page(self, session: Any, request: Any) -> Any:
        raise NotImplementedError("the review witnesses read no event stream")


@pytest.fixture
def fixture(env: StoreEnv, tmp_path: Path) -> BindingFixture:
    return build_binding_fixture(env.store(), tmp_path / "workspace")


@pytest.fixture
def client(fixture: BindingFixture) -> Iterator[tuple[TestClient, str]]:
    """A client for the service, with the fixture's context behind it."""
    _record_comments(fixture)
    context: ApplicationContext = fixture.context
    app = create_app(context, event_source=_NoEvents())
    with TestClient(app) as wired:
        session = wired.get("/session")
        assert session.status_code == 200
        token = str(session.json()["token"])
        yield wired, token


def _record_comments(fixture: BindingFixture) -> None:
    """Record the sample's comments through the product's own door.

    **The import precedes the review.** The workbench reads the opinions the
    import recorded; it does not record them itself. **And the fixture's
    session ends its transaction here**, because every read takes SQLite's
    write lock and the fixture's session outlives the requests.
    """
    record_feedback(
        fixture.context,
        project_id=fixture.project_id,
        version_id=fixture.version_id,
        now=MOMENT,
    )
    fixture.context.store.session.commit()


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _column_present(fixture: BindingFixture) -> bool:
    """Whether this run's schema carries the evidence column.

    **The fixture's session ends its transaction after the probe**, the
    courtesy the sibling file's helpers extend: the probe is a read, and an
    open read holds SQLite's lock against the service's forked writers. The
    probe's answer is cached in the session's own info, so ending the
    transaction costs the property nothing.
    """
    from labcairn.application.review import _suggestion_evidence_column_present

    present = _suggestion_evidence_column_present(fixture.context)
    fixture.context.store.session.commit()
    return present


def _opinions(client: TestClient, token: str, fixture: BindingFixture) -> list[dict[str, Any]]:
    response = client.get(
        "/review/opinions",
        params={"project_id": fixture.project_id, "version_id": fixture.version_id},
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    return list(response.json()["opinions"])


def _write_suggestion(
    client: TestClient,
    token: str,
    fixture: BindingFixture,
    feedback_id: str,
    *,
    evidence_refs: list[str] | None = None,
) -> Any:
    body = {
        "project_id": fixture.project_id,
        "version_id": fixture.version_id,
        "feedback_id": feedback_id,
        "part": "word/document.xml",
        "paragraph": 1,
        "old_text": EDITABLE_TEXT,
        "new_text": EDITABLE_TEXT.replace("estimates", "re-estimates"),
        "author": MODEL_AUTHOR,
    }
    if evidence_refs is not None:
        body["evidence_refs"] = evidence_refs
    return client.post("/review/suggestion", json=body, headers=_headers(token))


def _located_opinion(fixture: BindingFixture) -> str:
    """The feedback id of the comment the fixture places in the manuscript."""
    from labcairn.papers.feedback import list_feedback_events

    events = list_feedback_events(
        fixture.context,
        project_id=fixture.project_id,
        version_id=fixture.version_id,
    )
    placed = [event for event in events if event.anchor_status == "resolved"]
    assert placed, "the fixture holds a placed comment for this witness"
    # **The session's transaction ends here**, the courtesy the sibling
    # file's own helper extends: an open read holds SQLite's lock, and the
    # service's forked sessions write under ``BEGIN IMMEDIATE``.
    fixture.context.store.session.commit()
    return placed[0].feedback_id


# --------------------------------------------------------------------------- #
# the evidence the suggestion rests on
# --------------------------------------------------------------------------- #


def test_a_suggestion_carries_its_evidence_end_to_end(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """What was recorded reads back — when the schema can hold it.

    **The property plan §6.2 asks for**: the advice and the evidence it
    rests on travel together, so the workbench can show the evidence entry
    beside the paired texts. Written with one reference, read with the same
    one — a suggestion that came back silent would be the proposal shown
    standing on its own words with nothing cited, which reads as a fact
    nobody said.

    Against a schema without the column this asserts the refusal instead;
    see the witness below for that world's own statement.
    """
    wired, token = client
    feedback_id = _located_opinion(fixture)
    if not _column_present(fixture):
        pytest.skip(
            "the schema carries no evidence_refs column yet: the refusal witness "
            "below is this world's statement of the property"
        )
    response = _write_suggestion(wired, token, fixture, feedback_id, evidence_refs=["ev-1"])
    assert response.status_code == 201, response.text
    assert response.json()["evidence_refs"] == ["ev-1"]

    opinions = _opinions(wired, token, fixture)
    stored = next(opinion for opinion in opinions if opinion["feedback_id"] == feedback_id)
    assert stored["suggestion"] is not None
    assert stored["suggestion"]["evidence_refs"] == ["ev-1"]


def test_a_suggestion_without_evidence_reads_back_empty(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """``()`` is a state, not an omission — and it round-trips.

    A proposal standing on its own words with nothing cited is a first-class
    answer (ADR-0018 D3's card may rest on nothing), so the field is optional
    on the write and reads back as an empty list rather than as an absent
    key the workbench would have to guess at.
    """
    wired, token = client
    feedback_id = _located_opinion(fixture)
    response = _write_suggestion(wired, token, fixture, feedback_id)
    assert response.status_code == 201, response.text
    assert response.json()["evidence_refs"] == []

    opinions = _opinions(wired, token, fixture)
    stored = next(opinion for opinion in opinions if opinion["feedback_id"] == feedback_id)
    assert stored["suggestion"]["evidence_refs"] == []


def test_a_suggestion_with_evidence_is_refused_where_the_store_cannot_hold_it(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """Refused by name, not recorded smaller — while the column is absent.

    **The tree's own rule**: a stated property is held, and a store that
    cannot hold it says so rather than silently writing a smaller record.
    Recording the proposal without its evidence would make the workbench
    show an evidence entry that is empty, which is exactly the misread the
    refusal prevents: the reader would conclude the advice stands on
    nothing when it does not.

    Once the migration lands this witness asserts the opposite — the write
    succeeds — because a refusal that stayed green after the column
    existed would be the property's own witness gone quiet.
    """
    wired, token = client
    feedback_id = _located_opinion(fixture)
    response = _write_suggestion(wired, token, fixture, feedback_id, evidence_refs=["ev-1"])
    if _column_present(fixture):
        assert response.status_code == 201, response.text
        return
    assert response.status_code == 403, response.text
    body = response.json()
    assert body["reason"] == "not_implemented"
    assert "evidence_refs" in body["message"]


def test_an_empty_reference_in_the_list_is_refused(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """An empty reference is not evidence, on either schema.

    The list is the chain's own opaque strings, and an empty member of it
    is a hole in the list rather than a citation of nothing — refused in
    the vocabulary the arguments already use, so a caller that sends one
    learns the shape of the field rather than a store that silently drops
    it.
    """
    wired, token = client
    feedback_id = _located_opinion(fixture)
    response = _write_suggestion(wired, token, fixture, feedback_id, evidence_refs=[""])
    assert response.status_code == 403, response.text
    assert response.json()["reason"] == "arguments_invalid"


def test_the_contract_carries_the_field_on_the_suggestion(
    client: tuple[TestClient, str], fixture: BindingFixture
) -> None:
    """The wire's own shape: the field is on the body and on the read.

    **A field that exists only in the application layer is a shape the
    workbench never sees.** The generated TypeScript contract is compared
    byte-for-byte with the Python models by ``tests/test_api.py``, so this
    witness reads the wire twice — the write's response and the opinions
    read — and asserts the key is present on both, so the web surface's
    type (``web/src/views/reviewContract.ts``) has something to mirror.
    """
    wired, token = client
    feedback_id = _located_opinion(fixture)
    if not _column_present(fixture):
        pytest.skip(
            "the schema carries no evidence_refs column yet: the refusal witness is "
            "this world's statement of the property"
        )
    response = _write_suggestion(wired, token, fixture, feedback_id, evidence_refs=["ev-1"])
    assert "evidence_refs" in response.json()

    opinions = _opinions(wired, token, fixture)
    stored = next(
        (opinion for opinion in opinions if opinion["feedback_id"] == feedback_id),
        None,
    )
    assert stored is not None, "the opinion the suggestion answers is in the read"
    assert stored["suggestion"] is not None
    assert "evidence_refs" in stored["suggestion"]
