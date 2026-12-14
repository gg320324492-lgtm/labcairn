"""The application layer's refusals, witnessed by their own words.

**A library surface is watched the way the API's is.** The application
layer is what an external program calls when it imports this package and
drives a task through it, and its refusals are the same two-field shape
every surface renders. The API inventory of 2026-12-01 found that its
witnesses compared the **reason** a caller branches on and not the words
the product writes — a product that reworded a refusal would turn nothing
red. **The library half of the same surface had never been enumerated at
all**, so this file enumerates it: every exported operation whose refusal
words no test quoted, witnessed by those words.

The witnesses are ordered by risk. The first tier is the refusal that a
caller could mistake for a write: a state machine that refuses a
transition but is watched only as "a refusal appeared" would let a
rewording turn a refusal into something else while every test stayed
green. The second tier is the read and argument paths.

Every witness quotes the product's own sentence and nothing else — the
reason code is asserted beside it in the tests that already branch on it,
because the reason is what a caller branches on and the sentence is what
a person reads, and both are the product's.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import text
from store_support import StoreEnv, ensure_workspace
from store_support import env as _shared_env

from labcairn.application.approvals import (
    ApprovalRequest,
    ApprovalUse,
    grant_approval,
    request_approval,
)
from labcairn.application.consent import consume
from labcairn.application.context import ApplicationContext
from labcairn.application.guidance import (
    CheckDraft,
    RuleDraft,
    read_guidance_rule_version,
    write_guidance_check,
    write_guidance_check_confirmation,
    write_guidance_check_withdrawal,
    write_guidance_rule_check,
    write_guidance_rule_confirmation,
    write_guidance_rule_publication,
    write_guidance_rule_resolution,
    write_guidance_rule_retraction,
    write_guidance_rule_version,
    write_guidance_rule_withdrawal,
)
from labcairn.application.papers import (
    ConfirmationRequest,
    EdgeRequest,
    ProjectRequest,
    VersionRequest,
    read_edge,
    read_version,
    record_confirmation,
    record_edge,
    record_project,
    record_version,
)
from labcairn.application.refusal import ApplicationRefusedError
from labcairn.application.roles import RoleSpecDraft, write_role_spec
from labcairn.application.tasks import create_task
from labcairn.core.ids import ApprovalId, new_id
from labcairn.db.materials import put_source
from labcairn.papers.versions import ConfirmationOutcome, EdgeSource
from labcairn.roles.models import FORBIDDEN_ACTIONS
from labcairn.runtime.lifecycle import TaskGoal
from labcairn.runtime.operation import compute_args_digest
from labcairn.security.approval import ApprovalLedger
from labcairn.security.capabilities import CapabilityId
from labcairn.security.policy import Permission, PermissionPolicy, Rule
from labcairn.sources.source import Source, SourceKind, SourceReadability

pytestmark = pytest.mark.negative

env = _shared_env

_MOMENT = datetime(2026, 1, 1, tzinfo=UTC)
_LATER = datetime(2026, 1, 2, tzinfo=UTC)
_RULE_STATEMENT = (
    "When the claim rests on a comparison, the advisor asks for the baseline to be named."
)
_QUESTION = "Does the results section name its baseline?"
_CRITERION = "It names the baseline in the same sentence as the contrast."


def allow_all() -> PermissionPolicy:
    """A policy that permits everything, for a test about something else."""
    return PermissionPolicy.from_rules([Rule(effect=Permission.ALLOW, pattern="**")])


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    """A workspace with a source directory in it."""
    root = tmp_path / "workspace"
    (root / "materials").mkdir(parents=True)
    return root


@pytest.fixture
def context(env: StoreEnv, workspace_root: Path) -> ApplicationContext:
    """A context for a task that exists, under a policy that allows all."""
    store = env.store()
    created = create_task(
        store=store,
        policy=allow_all(),
        workspace_root=workspace_root,
        title="Test task",
        goal=TaskGoal(
            objective="Establish whether the observation holds.",
            success_criterion="A cited answer, or an honest 'not established'.",
        ),
        source_dirs=(workspace_root / "materials",),
    )
    return ApplicationContext(
        workspace=created.workspace,
        store=store,
        policy=allow_all(),
        ledger=ApprovalLedger(),
    )


def _rule(rule_id: str = "rule-1", version: int = 1) -> RuleDraft:
    """A rule's fields, as the layer's write takes them."""
    return RuleDraft(
        rule_id=rule_id,
        version=version,
        issue_type="method_and_hypothesis",
        statement=_RULE_STATEMENT,
        rule_context="A results section whose claim is comparative.",
        scope="Empirical papers in this group's field.",
        example="The comment of 2026-03-02 on the ablation paragraph.",
        proposed_by="distil-run-7",
        sources=("issue-1",),
        proposed_at=_MOMENT,
    )


def _check(check_id: str = "check-1") -> CheckDraft:
    """A check's fields, as the layer's write takes them."""
    return CheckDraft(
        check_id=check_id,
        question=_QUESTION,
        pass_criterion=_CRITERION,
        proposed_by="distil-run-7",
        proposed_at=_MOMENT,
    )


def _spec() -> RoleSpecDraft:
    """A role's contract, as the layer's write takes it."""
    return RoleSpecDraft(
        role_id="trajectory",
        role_version=1,
        objective="Align the advisor's comments with the edits actually made.",
        input_schema="TrajectoryInput",
        output_schema="TrajectoryCandidate",
        allowed_capabilities=(CapabilityId.SOURCE_READ,),
        forbidden_actions=FORBIDDEN_ACTIONS,
        allowed_data_purposes=("guidance_review",),
        provider_routing_policy="none",
        cost_budget=None,
        token_budget=1,
        timeout_seconds=60,
        retry_policy="no-retry",
        fallback_policy="abstain",
        abstain_conditions=("material_under_two_comments",),
        escalation_conditions=("a_fork_in_the_graph",),
        prompt_template_version="trajectory-v1",
        model_config_ref="configs/model.json",
        defined_at=_MOMENT,
    )


def _a_graph(context: ApplicationContext) -> None:
    """One project, two versions and a proposal between them.

    The project names a grant the store does not hold, and the grant row is
    written directly — the product has no writer for grants yet, and what
    the operations ask is the store's own reader over it.
    """
    ensure_workspace(context.store.session, "workspace-1")
    record_project(
        context,
        ProjectRequest(
            project_id="proj-1",
            workspace_id="workspace-1",
            subject_pseudonym="subject-42",
            consent_ref="grant-1",
        ),
        now=_MOMENT,
    )
    first = _add_material(context, "materials/v1.md", "the first draft")
    record_version(
        context,
        VersionRequest(
            version_id="v1",
            project_id="proj-1",
            source_id=first,
            version_label_raw="v1-final.docx",
        ),
        now=_MOMENT,
    )
    second = _add_material(context, "materials/v2.md", "the second draft")
    record_version(
        context,
        VersionRequest(
            version_id="v2",
            project_id="proj-1",
            source_id=second,
            version_label_raw="v2-final.docx",
        ),
        now=_MOMENT,
    )
    record_edge(
        context,
        EdgeRequest(
            edge_id="edge-1",
            project_id="proj-1",
            parent_version_id="v1",
            child_version_id="v2",
            source=EdgeSource.EVIDENCE,
            confidence=0.6,
            evidence_spans=("Introduction", "0.12"),
        ),
        now=_MOMENT,
    )


def _add_material(context: ApplicationContext, relative_path: str, text_body: str) -> str:
    """One material in the ledger; returns the id it landed under."""
    payload = text_body.encode("utf-8")
    source = Source(
        source_id=f"src-{relative_path.replace('/', '-')}",
        kind=SourceKind.MARKDOWN,
        display_name=relative_path.rsplit("/", 1)[-1],
        relative_path=relative_path,
        content_sha256=hashlib.sha256(payload).hexdigest(),
        size_bytes=len(payload),
        readability=SourceReadability.READABLE,
        ingested_at=_MOMENT,
    )
    put_source(context.store.session, source)
    context.store.session.commit()
    return source.source_id


def _grant(context: ApplicationContext) -> None:
    """One grant row, in the shape the store's reader reads."""
    context.store.session.execute(
        text(
            "INSERT INTO access_grants (grant_id, subject_ref, permission, purpose, "
            "scope, destination, granted_by, granted_at, expires_at, state, "
            "withdrawn_at, withdrawn_by, withdrawal_reason) VALUES "
            "('grant-1', 'proj-1', 'store_read', 'read', 'proj-1/**', NULL, "
            "'Prof. Lin', '2026-01-01T00:00:00+00:00', NULL, 'active', NULL, NULL, NULL)"
        )
    )
    context.store.session.commit()


# --------------------------------------------------------------------------- #
# tier one: a refusal a caller could mistake for a write
# --------------------------------------------------------------------------- #


def test_only_a_candidate_rule_is_confirmed_by_name(context: ApplicationContext) -> None:
    """**A rule that is not a candidate is refused by name.**

    The state machine is closed, and a rule that has already been confirmed
    is not a proposal any more — confirming it again would overwrite a
    decision rather than make one. **What breaks it:** a reworded sentence
    that still refuses, with the words a caller reads having drifted from
    the ones the product writes.
    """
    write_guidance_rule_version(context, _rule())
    write_guidance_rule_confirmation(
        context, rule_id="rule-1", confirmed_by="the-advisor", confirmed_at=_LATER
    )
    with pytest.raises(ApplicationRefusedError) as twice:
        write_guidance_rule_confirmation(
            context, rule_id="rule-1", confirmed_by="the-advisor", confirmed_at=_LATER
        )
    assert "a rule in state 'confirmed' cannot be confirmed; only a candidate can" in str(
        twice.value
    )


def test_only_a_confirmed_rule_is_published_by_name(context: ApplicationContext) -> None:
    """**A candidate is not published to the group.**

    A candidate is unreviewed experience, and a rule the group's other
    projects may cite has to be standing. **What breaks it:** the sentence
    drifting, so a reworded product still refuses while saying something
    else.
    """
    write_guidance_rule_version(context, _rule())
    with pytest.raises(ApplicationRefusedError) as candidate:
        write_guidance_rule_publication(
            context, rule_id="rule-1", published_by="the-advisor", published_at=_LATER
        )
    assert (
        "the rule is 'candidate', and only a confirmed rule is published to the group."
        " A candidate is unreviewed experience" in str(candidate.value)
    )


def test_a_rule_already_shared_is_not_published_twice(context: ApplicationContext) -> None:
    """**A publication is not twice.**

    Republishing would overwrite the first mentor's name with the second's,
    and a decision made twice is a decision nobody can date. **What breaks
    it:** a reworded sentence that still refuses.
    """
    write_guidance_rule_version(context, _rule())
    write_guidance_rule_confirmation(
        context, rule_id="rule-1", confirmed_by="the-advisor", confirmed_at=_LATER
    )
    write_guidance_rule_publication(
        context, rule_id="rule-1", published_by="the-advisor", published_at=_LATER
    )
    with pytest.raises(ApplicationRefusedError) as twice:
        write_guidance_rule_publication(
            context, rule_id="rule-1", published_by="the-advisor", published_at=_LATER
        )
    assert "the rule is already shared with the group, by 'the-advisor'" in str(twice.value)


def test_a_withdrawn_rule_is_not_disputed_by_name(context: ApplicationContext) -> None:
    """**A withdrawn rule cannot be disputed.**

    A retraction says the rule stopped being true, and disputing it after
    the fact would put two answers on one row; the way to say a new thing
    is a new version. **What breaks it:** the sentence drifting.
    """
    write_guidance_rule_version(context, _rule())
    write_guidance_rule_withdrawal(context, rule_id="rule-1", reason="The source was re-judged.")
    with pytest.raises(ApplicationRefusedError) as late:
        write_guidance_rule_resolution(
            context,
            rule_id="rule-1",
            reason="after the fact",
            disputed_by="reader-2",
            now=_LATER,
        )
    assert "a withdrawn rule cannot be disputed; propose a new version instead" in str(late.value)


def test_a_rule_that_is_not_shared_is_not_retracted_by_name(
    context: ApplicationContext,
) -> None:
    """**A door that is not open cannot be closed.**

    The retraction refuses a rule whose scope is already private — rather
    than quietly doing nothing and reporting success. **What breaks it:**
    the sentence drifting.
    """
    write_guidance_rule_version(context, _rule())
    with pytest.raises(ApplicationRefusedError) as private:
        write_guidance_rule_retraction(context, rule_id="rule-1")
    assert "the rule is not shared with the group, so there is no sharing to retract" in str(
        private.value
    )


def test_a_check_that_is_not_a_candidate_is_not_confirmed_by_name(
    context: ApplicationContext,
) -> None:
    """**Only a candidate check can be confirmed.**

    The same closed state machine the rule's confirmation holds. **What
    breaks it:** the sentence drifting.
    """
    write_guidance_check(context, _check())
    write_guidance_check_confirmation(
        context, check_id="check-1", confirmed_by="the-advisor", confirmed_at=_LATER
    )
    with pytest.raises(ApplicationRefusedError) as twice:
        write_guidance_check_confirmation(
            context, check_id="check-1", confirmed_by="the-advisor", confirmed_at=_LATER
        )
    assert "a check in state 'confirmed' cannot be confirmed; only a candidate can" in str(
        twice.value
    )


def test_a_withdrawn_check_is_not_withdrawn_twice(context: ApplicationContext) -> None:
    """**A second withdrawal overwrites the first.**

    The row would name two people for one decision, and the question
    "who took this back?" would have two answers. **What breaks it:** the
    sentence drifting.
    """
    write_guidance_check(context, _check())
    write_guidance_check_withdrawal(context, check_id="check-1", reason="The question moved.")
    with pytest.raises(ApplicationRefusedError) as twice:
        write_guidance_check_withdrawal(context, check_id="check-1", reason="A second reason.")
    assert "the check is already withdrawn, for 'The question moved.'" in str(twice.value)


def test_a_rule_may_name_only_a_check_a_person_has_confirmed(
    context: ApplicationContext,
) -> None:
    """**A rule that leans on a proposal leans on nothing that has been decided.**

    **What breaks it:** the sentence drifting, so a reworded product still
    refuses while saying something else.
    """
    write_guidance_check(context, _check())
    write_guidance_rule_version(context, _rule())
    with pytest.raises(ApplicationRefusedError) as candidate:
        write_guidance_rule_check(context, rule_id="rule-1", check_id="check-1")
    assert (
        "the check 'check-1' is in state 'candidate', and a rule may name"
        " only a check a person has confirmed" in str(candidate.value)
    )


def test_an_approval_that_was_never_issued_is_refused_by_name(
    context: ApplicationContext,
) -> None:
    """**An operation without an approval is an operation nobody agreed to.**

    The ledger's own words reach the caller through the layer, because the
    layer is the only way an external program reaches the ledger. **What
    breaks it:** the sentence drifting — a caller reading "no approval"
    would hunt a different bug than the one that is there.
    """
    requested = request_approval(
        context,
        ApprovalRequest(
            use=ApprovalUse(
                capability=CapabilityId.ANALYSIS_RUN,
                arguments={"operator_id": "mean", "recipe": "recipe.json", "parameters": {}},
                root_id="source:0",
                resource_key="one.csv",
            ),
            expires_at=_MOMENT.replace(hour=1),
        ),
        now=_MOMENT,
    )
    grant_approval(context, requested.approval.approval_id, now=_MOMENT)
    resource = context.resource_in("source:0", "one.csv")
    from labcairn.application.consent import evaluate

    authorisation = evaluate(
        context,
        capability=CapabilityId.ANALYSIS_RUN,
        arguments={"operator_id": "mean", "recipe": "recipe.json", "parameters": {}},
        resource=resource,
    )
    with pytest.raises(ApplicationRefusedError) as never:
        consume(
            context,
            authorisation=authorisation,
            capability=CapabilityId.ANALYSIS_RUN,
            approval_id=ApprovalId(new_id()),
            now=_MOMENT,
        )
    assert "was issued, or it has already been consumed" in str(never.value)


def test_a_second_contract_for_the_same_role_and_version_is_refused_by_name(
    context: ApplicationContext,
) -> None:
    """**A new contract is a new version, not an overwrite.**

    The old terms would be gone, which is what versioning exists to
    prevent. **What breaks it:** the sentence drifting.
    """
    write_role_spec(context, _spec())
    with pytest.raises(ApplicationRefusedError) as taken:
        write_role_spec(context, _spec())
    assert (
        "a spec for 'trajectory' at version 1 is already defined; a new contract"
        " is a new version, not an overwrite" in str(taken.value)
    )


def test_a_settled_decision_is_refused_by_name(context: ApplicationContext) -> None:
    """**Correcting a settled relationship is a new decision, not a re-reading.**

    The contract refuses it, and the layer's sentence names that it was
    the contract that refused — **what breaks it:** the sentence drifting,
    so a caller cannot tell a contract refusal from a store one.
    """
    _grant(context)
    _a_graph(context)
    record_confirmation(
        context,
        ConfirmationRequest(
            edge_id="edge-1",
            outcome=ConfirmationOutcome.ACCEPTED,
            decided_by="Prof. Lin",
            decided_at=_MOMENT,
        ),
        now=_MOMENT,
    )
    with pytest.raises(ApplicationRefusedError) as settled:
        record_confirmation(
            context,
            ConfirmationRequest(
                edge_id="edge-1",
                outcome=ConfirmationOutcome.CORRECTED,
                decided_by="Prof. Lin",
                decided_at=_LATER,
                reason="The parent was the other version.",
                corrected_parent_version_id="v1",
            ),
            now=_LATER,
        )
    assert "the decision was refused:" in str(settled.value)


# --------------------------------------------------------------------------- #
# tier two: the read and argument paths
# --------------------------------------------------------------------------- #


def test_no_rule_carries_that_id_at_that_version(context: ApplicationContext) -> None:
    """**A version read of a rule the memory does not hold is refused.**

    **What breaks it:** the sentence drifting, so a caller cannot tell
    "no such rule" from "no such version".
    """
    write_guidance_rule_version(context, _rule())
    with pytest.raises(ApplicationRefusedError) as absent:
        read_guidance_rule_version(context, rule_id="rule-1", version=2)
    assert "no rule carries the id 'rule-1' at version 2" in str(absent.value)


def test_the_store_holds_no_version_with_that_id(context: ApplicationContext) -> None:
    """**A read of a version the store does not hold is refused.**

    **What breaks it:** the sentence drifting.
    """
    _grant(context)
    _a_graph(context)
    with pytest.raises(ApplicationRefusedError) as absent:
        read_version(context, version_id="v9")
    assert "the store holds no version with the id 'v9'" in str(absent.value)


def test_the_store_holds_no_edge_with_that_id(context: ApplicationContext) -> None:
    """**A read of an edge the store does not hold is refused.**

    **What breaks it:** the sentence drifting.
    """
    _grant(context)
    _a_graph(context)
    with pytest.raises(ApplicationRefusedError) as absent:
        read_edge(context, edge_id="edge-9")
    assert "the store holds no edge with the id 'edge-9'" in str(absent.value)


def test_arguments_that_cannot_be_used_are_refused_by_name(
    context: ApplicationContext,
) -> None:
    """**The arguments are validated before the question is put.**

    A capability's frozen contract refuses what it cannot make sense of —
    and the layer's sentence names the capability and the validation, so a
    caller can tell a contract refusal from a policy one. **What breaks
    it:** the sentence drifting.
    """
    with pytest.raises(ApplicationRefusedError) as refused:
        request_approval(
            context,
            ApprovalRequest(
                use=ApprovalUse(
                    capability=CapabilityId.ANALYSIS_RUN,
                    arguments={
                        "operator_id": "mean",
                        "recipe": "recipe.json",
                        "parameters": float("nan"),
                    },
                    root_id="source:0",
                    resource_key="one.csv",
                ),
                expires_at=_MOMENT.replace(hour=1),
            ),
            now=_MOMENT,
        )
    assert "the analysis.run arguments are not usable" in str(refused.value)
    # The digest branch never runs for this refusal: the validation above
    # happens first, so a caller that restored the deleted wording would be
    # promising a sentence no NaN request can ever reach. What breaks it:
    # the digest branch coming back as a live path.
    assert "the approval's arguments are not digestible" not in str(refused.value)


def test_a_nan_inside_the_parameters_never_reaches_the_digest(
    context: ApplicationContext,
) -> None:
    """**A NaN a level deeper is washed to null before the digest is computed.**

    ``parameters`` is typed ``dict[str, Any]``, so pydantic accepts a NaN
    inside it — and the canonical-JSON dump that
    :meth:`~labcairn.application.consent.Authorisation.digest_arguments`
    performs coerces it to ``null`` rather than refusing it. The measurement
    that settled this branch's removal (2026-12-05): a NaN at the top level
    of ``parameters`` is refused as "not usable"; a NaN one level deeper
    arrives at the digest already washed, so the digest's own refusal stays
    unreachable from ``request_approval`` — only a caller that bypasses
    consent and hands ``compute_args_digest`` a NaN payload directly can
    reach it. The question is put, the approval is pending, and no digest
    refusal appears. **What breaks it:** the digest branch becoming a live
    path for this call, or the washing stopping.
    """
    asked = request_approval(
        context,
        ApprovalRequest(
            use=ApprovalUse(
                capability=CapabilityId.ANALYSIS_RUN,
                arguments={
                    "operator_id": "mean",
                    "recipe": "recipe.json",
                    "parameters": {"x": float("nan")},
                },
                root_id="source:0",
                resource_key="one.csv",
            ),
            expires_at=_MOMENT.replace(hour=1),
        ),
        now=_MOMENT,
    )
    # The digest was computed over the washed arguments — recompute it from
    # the null form and it matches the row. A NaN reaching the digest
    # computation would have raised, so a matching digest is the proof that
    # the washing happened before it.
    resource = context.resource_in("source:0", "one.csv")
    washed: dict[str, object] = {
        "path": resource.declared_key,
        "operator_id": "mean",
        "recipe": "recipe.json",
        "parameters": {"x": None},
    }
    assert (
        compute_args_digest(
            task_id=context.task_id,
            capability=CapabilityId.ANALYSIS_RUN.value,
            resource_key=resource.resolved_key,
            args=washed,
        )
        == asked.approval.args_digest
    )
