"""The shapes this service speaks: the refusal body, the request bodies, and
the one panel it composes out of the layer's own objects.

The *response* models are not here, and that is the point. They are the
application layer's own models — ``TaskState``, ``TaskPlan``, ``SourceView``,
``ArtifactView`` and the rest — because §1.4.2's decision is that the CLI and
the API serve the same bytes: *"one serialization, two surfaces"*. A model
defined in this package for the API's convenience would be a second spelling
of what the CLI prints, and the CLI's ``--json`` and this API's body would
drift apart the first time one of them changed.

So the only models here are the ones the API owns outright:

* :class:`RefusalBody` — how a refusal is rendered. It carries exactly the
  two fields the layer's :meth:`~labcairn.application.refusal.ApplicationRefusedError.to_payload`
  produces, so the two refusals — the layer's and a guard's — are the same
  shape on the wire and a script branches on one field either way;
* the request bodies, which are the API's own because the CLI has no request
  bodies to share;
* :class:`SessionInfo` and :class:`Health`, which describe **the service**
  — the token it minted and the address it listens on — and there is no
  layer operation that produces either;

The composed shapes are not a second model
------------------------------------------

:class:`Trajectory` is a bundle, and **every member of it is the layer's own
object**: the comments are ``application.chain``'s, the edits are its, and
the states of the judgements are its. The bundle adds no field of its own
except the one that ties a state to the comment it is about — and that tie
is a *fact the layer's own read does not spell out*, so the API states it
once, in one place, rather than every reader guessing it.

**A composed shape that re-spelled a member would be the defect this module
exists to prevent.** So a member is carried as the layer carries it, and
the composition is the only thing this package adds.

The refusal body is not a copy of the layer's payload
------------------------------------------------------

It is a *model* of a payload the layer already defines, and the test asserts
the two agree: the body of a refusal response equals the layer's
``to_payload()`` exactly. The layer remains the authority on what a refusal
says; this model is only the schema the OpenAPI document can describe.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from labcairn.application.export_audit import ExportAuditRecord
from labcairn.application.models import Result
from labcairn.application.suggestion_entry import SuggestionRequestEntry
from labcairn.core.ids import ApprovalId, RunId
from labcairn.evidence.states import CheckKind, EvidenceKind
from labcairn.security.capabilities import CapabilityId


class RefusalBody(Result):
    """A refusal, as the two fields every refusal has.

    ``reason`` is the machine-readable half — the thing a script branches on —
    and ``message`` is the human half, which names what was wrong. The pair
    is the layer's own, so the API's error body and the CLI's error body are
    the same bytes.
    """

    reason: str
    message: str


class ApprovalBody(Result):
    """A request for consent, as the API accepts it.

    The shape is the application layer's :class:`~labcairn.application.approvals.ApprovalRequest`
    flattened for the wire: what it covers (``capability``, ``arguments``,
    ``root_id``, ``resource_key``, ``depends_on``) and when it lapses
    (``expires_at``), plus where the operation lives (``run_id``,
    ``stage_name``).
    """

    capability: CapabilityId
    arguments: dict[str, Any] = Field(default_factory=dict)
    root_id: str
    resource_key: str
    depends_on: tuple[str, ...] = ()
    expires_at: datetime
    run_id: RunId | None = None
    stage_name: str = "approval"


class ApprovalUseBody(Result):
    """What an approval is spent on, as the API accepts it.

    The same fields as :class:`ApprovalBody` without the expiry: an approval
    was issued for one moment and is spent on one request, and the moment it
    was issued for is the ledger's business rather than the caller's.
    """

    capability: CapabilityId
    arguments: dict[str, Any] = Field(default_factory=dict)
    root_id: str
    resource_key: str
    depends_on: tuple[str, ...] = ()


class StageBody(Result):
    """A stage run, as the API accepts it.

    The application layer's :class:`~labcairn.application.stages.StageRequest`
    without the work: the *effect* a stage performs belongs to the package
    that owns that effect, and a web request cannot supply one.
    """

    stage_name: str
    capability: CapabilityId
    arguments: dict[str, Any] = Field(default_factory=dict)
    root_id: str
    resource_key: str
    run_id: RunId | None = None
    approval_id: ApprovalId | None = None
    depends_on: tuple[str, ...] = ()


class AnalysisBody(Result):
    """One figure run, as the API accepts it.

    The six fields are the layer's own request, and all of them are required
    except the operator's parameters: the material's root and key, the
    registered operator, the chart recipe, and **the approval that covers exactly
    this set**. The approval is not inferred and not created here — the service
    has `POST /approvals` for asking and `/approvals/{id}/grant` for answering,
    and a run that could mint its own consent would not be a consented run.
    """

    root_id: str = Field(min_length=1)
    path: str = Field(min_length=1)
    operator_id: str = Field(min_length=1)
    recipe: str = Field(min_length=1)
    parameters: dict[str, Any] = Field(default_factory=dict)
    approval_id: ApprovalId


class ReportBody(Result):
    """A report render, as the API accepts it.

    The application layer's :class:`~labcairn.application.reports.ReportRequest`,
    field for field, and both are required: **the service takes no default for
    either.** Which key the report lives under and which template it is drawn
    from are the caller's claims, and a default here would be the service making
    them — the same reasoning that keeps a stage's effect out of a web request.
    """

    path: str = Field(min_length=1)
    template_id: str = Field(min_length=1)


class ClaimBody(Result):
    """A claim to record, as the API accepts it.

    The application layer's :class:`~labcairn.application.evidence.ClaimRequest`,
    field for field. ``kind`` is the ledger's own vocabulary rather than a
    string this package translates, so an unknown kind is refused by the model
    that defines the kinds; which fields a kind requires is the record model's
    rule, and the service states it nowhere a second time.
    """

    source_id: str = Field(min_length=1)
    locator_key: str = Field(min_length=1)
    kind: EvidenceKind = EvidenceKind.CLAIM
    text: str | None = None
    span: str | None = None
    value: float | None = None
    unit: str | None = None
    tolerance: float | None = None


class RecordVerificationBody(Result):
    """Which rule to run against a record, as the API accepts it.

    The check is the ledger's own closed vocabulary rather than a string this
    package translates, so an unknown check is refused by the model that
    defines the checks. Which of them can verify a claim — C1, C2 and C3, and
    never C4 — is the store's own set, and the layer holds that rule.
    """

    check: CheckKind


class TaskSelectBody(Result):
    """Which task the service should be bound to, as the API accepts it.

    The id is a string and not a parsed id type here, because the refusal for
    a malformed id belongs to the same vocabulary as the refusal for an id the
    store does not hold — and the layer is where that vocabulary lives.

    **``workspace_id`` names the workspace the selection is recorded on**
    (design §4.4). It is optional because the workbench as it stands sends
    only the task, and its own workspace is the service's; a caller that
    opens another workspace names it here so that workspace's row — not the
    service's own — comes to hold the selection. It still does not select a
    workspace: the service keeps the root it was started with, and this
    field only says which row's ``current_task_id`` the selection writes.
    """

    task_id: str = Field(min_length=1)
    workspace_id: str | None = Field(default=None, min_length=1)


class ClaimExtractionBody(Result):
    """An extraction, as the API accepts it.

    **The body names where to read and what to ask; it does not carry the
    claim.** The text comes from the ledger's stored address and the claim
    comes from the model, so a caller cannot put words in either. The
    proposal the route writes says ``created_by=model_proposal`` and names the
    model that answered; the person's act is acceptance, and it is a
    different route.

    ``user_id`` is a **self-reported string** — the CLI's trust level. The
    product keeps no accounts and performs no authentication, so this names
    who started the operation without proving it. It is not written as the
    proposal's author: a model wrote the proposal, and the record says so.

    ``approval_id`` is the consent the model call is spent against. It is
    optional in the shape so the layer can give its own refusal
    (``approval_missing``) rather than FastAPI's validation error: "you did
    not ask" and "your request was malformed" are different remedies.
    """

    source_id: str = Field(min_length=1)
    locator_key: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    provider: str = Field(min_length=1)
    model: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    subject_ref: str = Field(min_length=1)
    purpose: str = Field(default="claim_extraction", min_length=1)
    approval_id: str | None = None


class ProposalAcceptanceBody(Result):
    """A person's answer to a model's proposal, as the API accepts it.

    ``verdict`` is the closed pair the application layer publishes; it is a
    plain string here so an unknown word is refused by the layer's own
    vocabulary rather than by FastAPI's validation. ``note`` is required for
    a dispute and refused for a confirmation — the layer enforces both, and
    this body only carries what the caller said.

    **``user_id`` is a self-reported string.** No account stands behind it and
    none is checked; the record says it was reported, not proven.
    """

    user_id: str = Field(min_length=1)
    verdict: str = Field(min_length=1)
    note: str = ""


class SessionInfo(Result):
    """The session the caller is in, and the token that proves it.

    **This is the one response that carries the token.** The plan's §1.4.4
    records the owner's decision that *"the UI obtains the token through a
    same-origin request"*, and this is that request. The guard that lets it
    through is the origin check, so a page on another site cannot read it: a
    cross-origin read is blocked by the browser, and a cross-origin *request*
    is refused here with ``origin_refused``.

    Everywhere else the token stays out of the response, out of the events and
    out of the log, and the tests assert it.
    """

    token: str
    #: Where the token was written, so the CLI can tell the user where it is.
    path: str


class Health(Result):
    """What the service says about itself, without saying anything secret.

    Deliberately dull: the address it listens on, the origins it answers to
    and the task it is about. It is the one response a person may read aloud,
    so it carries no token and no credential of any kind. In hosted mode the
    route withholds the host, port, origins and task id (empty string, 0,
    empty tuple and empty string) and keeps only ``status`` for liveness;
    local-first mode keeps the full shape.
    """

    status: str
    host: str
    port: int
    origins: tuple[str, ...]
    task_id: str


class ReviewOpinionsQuery(Result):
    """Which review round to read, as the API accepts it.

    **A project and a version, and nothing else.** The opinions, their
    suggestions and their decisions are the round's own; the response is the
    application layer's :class:`~labcairn.application.review.ReviewOpinions`.
    """

    project_id: str = Field(min_length=1)
    version_id: str = Field(min_length=1)


class ReviewManuscriptQuery(Result):
    """Which manuscript to read, as the API accepts it."""

    project_id: str = Field(min_length=1)
    version_id: str = Field(min_length=1)


class ReviewSuggestionBody(Result):
    """One suggestion the model proposed, as the API accepts it.

    **A proposal is a record, not a decision.** The body carries the seam's
    own units — one whole plain run of one paragraph — and nothing that
    looks like a verdict: writing a suggestion grants nothing and applies
    nothing. The verdict is :class:`ReviewDecisionBody`'s to take.

    **And the evidence it rests on travels with it** — plan §6.2's "the
    advice and the evidence it rests on", ADR-0018 D3's ``evidence_refs``.
    The references are the chain's own opaque strings, so the body carries
    them verbatim and interprets none of them; a database whose schema
    cannot hold them is refused by the application layer by name rather
    than recorded smaller.
    """

    project_id: str = Field(min_length=1)
    version_id: str = Field(min_length=1)
    feedback_id: str = Field(min_length=1)
    part: str = Field(min_length=1)
    paragraph: int = Field(ge=1)
    old_text: str
    new_text: str
    author: str = Field(min_length=1)
    evidence_refs: tuple[str, ...] = ()
    #: The model's own one-line reason, when it gave one. Absent means the
    #: answer carried no reason; nothing fills it on the caller's behalf.
    grounds: str | None = None


class ReviewDecisionBody(Result):
    """The reviewer's verdict, as the API accepts it.

    **The vocabulary is in the type rather than in the handler**: the four
    words are execution plan §4's own statuses, and the application layer
    refuses a fifth. The
    body carries no ``decided_by`` — every decision this route takes is a
    person's, and the chain's word for that is ``user`` — and the
    reviewer's own handle travels in ``operator``.
    """

    project_id: str = Field(min_length=1)
    feedback_id: str = Field(min_length=1)
    verdict: Literal["accepted", "partly_accepted", "rejected", "pending"]
    operator: str = Field(min_length=1)
    needs_evidence: bool = False


class ReviewSuggestBody(Result):
    """One suggestion-loop run, as the API asks for it.

    **The mode is the whole difference between the two runs.** ``real``
    asks the authorised model and spends one approval per opinion;
    ``substitute`` asks the local stand-in and spends nothing, because
    nothing leaves the machine. The approvals are named per opinion —
    ``approval_ids`` maps the chain's ``feedback_id`` to the approval the
    caller holds for it — because ADR-0006's consent is per request, and a
    batch of opinions is a batch of requests, not one.

    The budget fields are the authorisation record's own numbers (G0 §5).
    An absent field is unbounded for a substitute run and the caller's
    responsibility for a real one; the loop records what it spent either
    way.
    """

    project_id: str = Field(min_length=1)
    version_id: str = Field(min_length=1)
    mode: Literal["real", "substitute"] = "substitute"
    #: Per-opinion approvals: the chain's ``feedback_id`` to the approval id
    #: that covers that opinion's request. A real run spends one per
    #: opinion; a substitute run needs none.
    approval_ids: dict[str, str] = Field(default_factory=dict)
    max_requests: int | None = Field(default=None, ge=1)
    max_tokens: int | None = Field(default=None, ge=1)
    max_consecutive_failures: int = Field(default=3, ge=1, le=100)
    retry_attempts: int = Field(default=2, ge=0, le=10)
    #: The registry id the reader picked. The suggestion route resolves it
    #: before running and builds the real transport from that resolved entry.
    model_id: str | None = Field(default=None, min_length=1)


class ReviewSuggestRun(Result):
    """One suggestion-loop run's account, as the API returns it.

    The application layer's own
    :class:`~labcairn.application.model_suggestions.ModelSuggestionRunData`
    is the model; this is the same fields, validated the same way. The run
    row it mirrors is the budget's account — a reader answers "what did
    this run cost, what did it produce, and why did it stop" from this one
    object, without reading the suggestion rows.

    **The same account is returned twice, and that is the point.** The run
    writes its own record, and ``GET /review/suggest/runs/{run_id}`` reads
    it back — so a gate that wants the evidence of a run *after* the run
    has finished has something to read, rather than a slot it can only
    record as unknown.

    **The per-request entries carry the durations and the approvals.** One
    entry per request the run made: which opinion, which model answered,
    what happened, how long it took and what it cost. **No prose** — the
    request text and the model's answer are not here, and never were.
    """

    run_id: str
    project_id: str
    version_id: str
    mode: str
    model_id: str
    requests_made: int
    tokens_estimated: int
    stopped_reason: str | None
    suggestions_recorded: int
    opinions_skipped: int
    started_at: str
    finished_at: str
    #: How long the run took, in seconds — the run's own two timestamps,
    #: subtracted, so the backoff between retries counts too.
    duration_seconds: float
    #: One entry per request the run made, in the order it made them.
    requests: tuple[SuggestionRequestEntry, ...] = ()


class ReviewSuggestRunSummary(Result):
    """One suggestion run as a listing names it, not as the run accounts for it.

    **The listing's question is "which runs does this workspace hold?"**,
    and the answer is each run's ids, mode, model, counts and timestamps —
    never its per-request entries. A caller that wants the account reads
    the run by its id through ``GET /review/suggest/runs/{run_id}``.

    The application layer's own
    :class:`~labcairn.application.model_suggestions.ModelSuggestionRunSummary`
    is the model; this is the same fields, validated the same way.
    """

    run_id: str
    project_id: str
    version_id: str
    mode: str
    model_id: str
    requests_made: int
    tokens_estimated: int
    stopped_reason: str | None
    suggestions_recorded: int
    opinions_skipped: int
    started_at: str
    finished_at: str
    #: How long the run took, in seconds — the row's own two timestamps.
    duration_seconds: float


class ApplyReviewBody(Result):
    """What the apply step needs, as the API accepts it.

    The application layer's own :class:`~labcairn.application.review.ApplyReviewRequest`
    is the model; this body exists because the request body is the API's
    own — and it is the same fields, validated the same way, so the two
    do not drift. The preview route takes the same body, because the
    preview answers the same question about the same round — what this
    request's addresses name — and it needs nothing the apply does not.
    """

    project_id: str = Field(min_length=1)
    input_version_id: str = Field(min_length=1)
    source_root_id: str = Field(min_length=1)
    source_key: str = Field(min_length=1)
    output_label: str = Field(min_length=1)
    window_end: str = Field(min_length=1)


class ReviewApplyCancelBody(Result):
    """What a cancellation request names, as the API accepts it.

    The round is addressed by the project it belongs to, the same name the
    apply body carries. **A cancellation is asked for, not asserted**: the
    body carries the project and the reason the operator gave, and the
    service sets an in-process flag that the running apply round reads at
    its next :class:`~labcairn.papers.binding.CancelCheck` point.

    **The flag is in-process and deliberate.** A flag that crossed a process
    or a restart would be a flag nobody set: the apply runs in this service,
    and the cancellation is answered by this service, before the next
    publication. When no apply round is running for the project, the cancel
    route refuses with ``apply_cancelled``'s sibling -- there is nothing to
    cancel -- rather than planting a flag for a round that will never start.
    """

    project_id: str = Field(min_length=1)
    #: The operator's own words, carried verbatim into the round's refusal --
    #: the record says where the round stopped and why the operator stopped it.
    reason: str = Field(min_length=1)


class ReviewApplyCancelled(Result):
    """What a cancellation request did, as the API answers it.

    The answer is the flag's own account: the project whose apply was asked
    to stop, and the reason the operator gave. **It does not say the round
    has stopped** -- the round stops at its next publication checkpoint,
    which may be a moment away -- and the message says so, so a reader of
    the answer is not told a round is over before the binding has said so.
    """

    project_id: str
    reason: str
    #: Whether a round was running and read the flag. ``False`` means the
    #: service had no apply round in flight for this project, and the route
    #: refused rather than planting a flag for a round that will never ask.
    accepted: bool


class InterruptedResolveBody(Result):
    """The prediction a probe resolves an interrupted publication against.

    **The hash is stated, not looked up.** The store keeps only the digest of
    the operation's arguments, so the bytes' hash is not recoverable from the
    record — the caller states it from the round's own record, and a wrong
    statement is a ``conflict`` verdict rather than a silent overwrite.
    """

    expected_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")


class InterruptedReplayBody(Result):
    """What replaying an interrupted publication needs, as the API accepts it.

    **The bytes travel base64-encoded**, the way every other byte-carrying
    body here travels: a draft is a zip and a zip is not text. The approval
    is named in the body rather than inferred, because a replay is a fresh
    attempt — the interrupted one's consent was bound to its own operation's
    digest, and one consent, one effect stands.
    """

    edited_base64: str = Field(min_length=1)
    approval_id: str = Field(min_length=1)


class InterruptedResolutionWire(Result):
    """What a probe answered about one interrupted publication, on the wire.

    The layer's :class:`~labcairn.recovery.contracts.ReconciliationOutcome`
    is a frozen dataclass, not a pydantic model, so it has no JSON-schema
    spelling of its own; this is the same fields, validated, and nothing
    more — re-spelling a field here would be a second place for the probe's
    answer to drift.
    """

    operation_id: str
    resolution: str
    resulting_state: str
    replay_permitted: bool
    expected_sha256: str
    observed_sha256: str | None
    resource_key: str
    detail: str


class DeliverableFileWire(Result):
    """One deliverable on the wire: its bytes, base64-encoded, and its download name.

    The layer's :class:`~labcairn.application.review.DeliverableFile`
    carries raw bytes, because a caller that saves a deliverable writes
    bytes to disk. A JSON body cannot carry raw bytes — a DOCX is a zip,
    and a zip is not text — so the API's encoding of one is the bytes'
    base64. A client decodes it and hashes the decoded bytes; the sha256
    field is over the decoded bytes, the same digest the receipt and the
    manifest bind. ``filename`` and ``content_type`` are the same values the
    download route sets on its headers, so a client saving from this JSON
    names and types the file the way the service does.
    """

    kind: str
    relative_path: str
    content_base64: str
    sha256: str
    size_bytes: int
    filename: str
    content_type: str


class DeliverablesExportWire(Result):
    """The four deliverables of one closed binding, as the wire carries them.

    The ids are the layer's own, unchanged — the export's whole claim is
    that these four files bind to one round, and the wire shape exists only
    to carry their bytes; re-spelling an id here would be a second place
    for the binding to drift.
    """

    project_id: str
    dossier_artifact_id: str
    task_id: str
    input_version_id: str
    output_version_id: str
    marked_receipt_id: str
    clean_receipt_id: str
    edge_id: str
    deliverables: tuple[DeliverableFileWire, ...]
    audit_record: ExportAuditRecord


class RoleRunBody(Result):
    """One role-loop request, as the API accepts it.

    The application layer's :class:`~labcairn.application.roles_run.RoleRunRequest`
    is the model for the work part of this body, and its
    :class:`~labcairn.application.roles_run.ModelCallPlan` is the model for
    the plan part: the loop is the layer's own operation, and this body
    exists only because the request body is the API's own. The fields are
    the same fields, validated the same way, so the wire and the CLI's
    options do not drift.

    **The plan is stated, and the loop checks it.** The material the run
    would send is read from the chain and compared against
    ``root_id``/``resource_key``/``material_ref``; a declaration that does
    not match is refused by name rather than replaced. The plan is required
    whenever a judgement is missing, because a missing judgement is a model
    call and a model call needs to know who to ask and where the material
    is; a request whose judgements are all supplied needs no plan at all.

    **A supplied judgement is the caller's own, and it travels as the shape
    the role takes** -- the same fields
    :class:`~labcairn.application.roles_run.TrajectoryJudgement` and its
    siblings take. A caller that has every judgement spends nothing and
    reaches no wire; the loop still refuses an alignment outside the role's
    vocabulary, because the roles' own checks are the architecture's.
    """

    roles: tuple[str, ...] = Field(min_length=1)
    project_id: str = Field(min_length=1)
    issue_key: str = Field(min_length=1)
    version_ids: tuple[str, ...] = ()
    rule_id: str | None = None
    evidence_refs: tuple[str, ...] | None = None
    #: The judgements the caller supplies outright. A role named without one
    #: is answered by the model -- which is the part of the run that spends
    #: consent -- and one supplied for a role nobody named is simply unused.
    trajectory: RoleTrajectoryJudgement | None = None
    guidance: RoleGuidanceJudgement | None = None
    critique: RoleCritiqueJudgement | None = None
    #: Who to ask, and where the material is. Required exactly when a
    #: judgement is missing, because that is when the run asks the model.
    provider: str | None = Field(default=None, min_length=1)
    model: str | None = Field(default=None, min_length=1)
    root_id: str | None = Field(default=None, min_length=1)
    resource_key: str | None = Field(default=None, min_length=1)
    material_ref: str | None = Field(default=None, min_length=1)
    purpose: str | None = Field(default=None, min_length=1)
    destination: str | None = Field(default=None, min_length=1)
    subject_ref: str | None = Field(default=None, min_length=1)
    #: When the consent the run will spend lapses. A run that needs a model
    #: judgement asks for its approval with this expiry; a run that needs
    #: none never reads it.
    expires_at: datetime | None = None
    #: The granted approval the run spends, on the run route. The ask mints
    #: it pending; a person grants it over the approval door; the run
    #: presents it here. A run whose judgements are all supplied needs none,
    #: and never reads it.
    approval_id: str | None = Field(default=None, min_length=1)


class RoleTrajectoryJudgement(Result):
    """Role A's judgement, as the API accepts it. The role checks the values."""

    issue_type: str
    alignment: str
    advisor_quote: str
    note: str
    edit_action_id: str | None = None


class RoleGuidanceJudgement(Result):
    """Role B's judgement, as the API accepts it. The role checks the values."""

    issue_type: str
    severity: str
    reason: str
    suggested_next_action: str
    uncertainty_kind: str
    what_is_uncertain: str
    claims: tuple[RoleClaimJudgement, ...] = ()
    style_notes: tuple[str, ...] = ()


class RoleClaimJudgement(Result):
    """One claim inside role B's judgement, as the API accepts it."""

    text: str
    kind: str
    evidence_ref: str | None = None
    issue_key: str | None = None
    advisor_quote: str | None = None


class RoleCritiqueJudgement(Result):
    """Role C's judgement, as the API accepts it. The role checks the values."""

    verdict: str
    repair_advice: str
    handover_reason: str | None = None


class RegistryModelWire(Result):
    """One model the service's registry offers, as the interface reads it.

    Exactly five fields: the id a request body carries, the display name a
    reader picks by, the protocol, the availability, and the registry's note.
    The provider's base URL, model name and credential source stay in the
    service's configuration and never appear in a response.
    """

    id: str
    display_name: str
    protocol: Literal["anthropic", "openai", "openai_compatible"]
    available: bool
    note: str | None = None


class ImportBody(Result):
    """One file handed to the import state machine.

    **The bytes travel as base64 in the JSON body.** The service already
    speaks JSON and nothing else, and a multipart parser would be a second
    request format for one route. The name is the file's base name; the
    service derives the project and version ids from the workspace and the
    content hash, so the same bytes sent twice are the same import.
    """

    filename: str = Field(min_length=1, max_length=500)
    content_base64: str = ""
    project_name: str | None = Field(default=None, max_length=200)
    workspace_id: str | None = Field(default=None, min_length=1, max_length=200)
    task_id: str | None = Field(default=None, min_length=1, max_length=200)


class ConversationStartBody(Result):
    """Which project a new conversation is about, and its optional label.

    **The body names the project and nothing it must carry.** The conversation
    is bound to a project the store holds; the label is the reader's own and
    may be absent, in which case the home shows the project's derived title.
    """

    project_id: str = Field(min_length=1)
    title: str | None = Field(default=None, max_length=300)
    #: The registry id the reader picked. Absent or null keeps the existing
    #: behaviour: the conversation carries no model choice.
    model_id: str | None = Field(default=None, min_length=1)


class ConversationMessageBody(Result):
    """One turn the reader is sending: its words, and nothing else.

    **The reader's turn is speech, not a request to act.** A conversation has
    no field for a verdict, an apply or an export; those are the review desk's
    own writes, and a conversation that carried one would be a second way to
    decide something the desk owns.
    """

    text: str = Field(min_length=1)
    #: The registry id the reader picked, carried into this turn's record.
    model_id: str | None = Field(default=None, min_length=1)
    #: The ``model.request`` approval this turn's reply is spent against.
    #: **No approval is no reply**: the reply path refuses a turn that names
    #: none, and the reader's turn is still recorded. Absent means no reply was
    #: asked for, which is the refusal the answer reports.
    approval_id: str | None = Field(default=None, min_length=1)


class ConversationRetryBody(Result):
    """What a retry of a failed or cancelled reply job may carry.

    **A retry spends a fresh approval.** The first attempt may have spent its
    approval before the provider timed out, so the caller presents a new one;
    when it omits the field the job's original approval is tried and the
    ledger's own refusal stands. The model may be changed on retry, and the
    job's own model is used when the body names none.
    """

    approval_id: str | None = Field(default=None, min_length=1)
    model_id: str | None = Field(default=None, min_length=1)


class ConversationApprovalUseBody(Result):
    """What one conversation turn's reply approval would cover.

    The reply path derives the approval's arguments from the composed prompt,
    the registry entry and the reader's words; this body carries the three so
    the answer is the same derivation rather than a second spelling of it.

    **The prompt may be left out, and then the service composes it.** The
    prompt depends on the project's newest round and the requesting
    organization's skill, so a caller that does not hold it would have to
    reproduce ``agent_prompt`` to fill this field — a second derivation of the
    bytes the reply sends. A body with ``prompt`` absent is answered from
    :func:`labcairn.application.home.agent_prompt`, which is the same call the
    send makes; a body that carries one is answered from it as given.
    """

    model_id: str = Field(min_length=1)
    prompt: str | None = Field(default=None, min_length=1)
    text: str = Field(min_length=1)


__all__ = [
    "AnalysisBody",
    "ApplyReviewBody",
    "ApprovalBody",
    "ApprovalUseBody",
    "ClaimBody",
    "ConversationApprovalUseBody",
    "ConversationMessageBody",
    "ConversationRetryBody",
    "ConversationStartBody",
    "DeliverableFileWire",
    "DeliverablesExportWire",
    "Health",
    "ImportBody",
    "InterruptedReplayBody",
    "InterruptedResolutionWire",
    "InterruptedResolveBody",
    "RefusalBody",
    "RegistryModelWire",
    "ReportBody",
    "ReviewApplyCancelBody",
    "ReviewApplyCancelled",
    "ReviewDecisionBody",
    "ReviewManuscriptQuery",
    "ReviewOpinionsQuery",
    "ReviewSuggestBody",
    "ReviewSuggestRun",
    "ReviewSuggestRunSummary",
    "ReviewSuggestionBody",
    "RoleClaimJudgement",
    "RoleCritiqueJudgement",
    "RoleGuidanceJudgement",
    "RoleRunBody",
    "RoleTrajectoryJudgement",
    "SessionInfo",
    "StageBody",
]
