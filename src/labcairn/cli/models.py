"""The machine-readable forms, and the models the layer does not have.

**Most of the CLI's JSON is the layer's own model, untouched.**
``task status`` prints the layer's :class:`~labcairn.application.tasks.TaskState`,
``task run`` prints its :class:`~labcairn.application.stages.StageRun`,
``sources inspect`` prints its
:class:`~labcairn.application.sources.SourceView` and ``artifacts list``
prints an array of its
:class:`~labcairn.application.artifacts.ArtifactView`. Those serializations are
pydantic's, produced by the same call the API will make, so the two surfaces
serve the same bytes without anybody transcribing one into the other.

**Some commands have no layer operation, and their models are the CLI's.**
``init`` and ``doctor`` describe a *workspace* — a directory, a database, a
policy, a provider — and ``serve`` describes a *service* — an address, an
origin, a token's path — and the application layer has no operation that
reports either, because a task is the layer's unit and a workspace and a
service are not tasks. ``suggest`` is the fourth: the layer's own route to a
model is ``roles run``, which judges comments and refuses material that
carries none, so the layer has no operation that asks one question about one
source's material. The models below are therefore the CLI's, and the
local API will need equivalents of its own or a layer operation that answers
the same questions. That is recorded here rather than hidden, because a second
surface that invented a second spelling of the same facts is exactly what
§1.4.2 of the task breakdown forbids.

**The models exist so the two forms cannot disagree.** Every command builds one
model and then either serialises it or draws it; there is no path where the
prose is parsed to produce the JSON, because there is no prose until after the
JSON could have been written.
"""

from __future__ import annotations

from labcairn.application.models import Result
from labcairn.cli.emit import emit_model, emit_models
from labcairn.cli.refusals import (
    CLI_REFUSAL_INVALID_ARGUMENTS,
    CLI_REFUSAL_MATERIAL_INCOMPLETE,
    CLI_REFUSAL_NO_PROVIDER,
    CLI_REFUSAL_NO_TASK_SELECTED,
    CLI_REFUSAL_WORKSPACE_EXISTS,
    CLI_REFUSAL_WORKSPACE_MIGRATION_FAILED,
    CLI_REFUSAL_WORKSPACE_NOT_INITIALISED,
    CLI_REFUSAL_WORKSPACE_UNUSABLE,
    dumps,
    emit_refusal,
)
from labcairn.cli.service_models import ServiceStarting
from labcairn.skill_library.batch_record import BatchRecordVerdict
from labcairn.skill_library.compare import SkillQualityReport
from labcairn.skill_library.manifest import SkillManifest

__all__ = [
    "CLI_REFUSAL_INVALID_ARGUMENTS",
    "CLI_REFUSAL_MATERIAL_INCOMPLETE",
    "CLI_REFUSAL_NO_PROVIDER",
    "CLI_REFUSAL_NO_TASK_SELECTED",
    "CLI_REFUSAL_WORKSPACE_EXISTS",
    "CLI_REFUSAL_WORKSPACE_MIGRATION_FAILED",
    "CLI_REFUSAL_WORKSPACE_NOT_INITIALISED",
    "CLI_REFUSAL_WORKSPACE_UNUSABLE",
    "ApiSessionFinding",
    "CapabilityFinding",
    "DatabaseFinding",
    "DoctorReport",
    "PolicyFinding",
    "ProviderFinding",
    "SourceRootFinding",
    "WorkspaceFinding",
    "WorkspaceInitialised",
    "dumps",
    "emit_model",
    "emit_models",
    "emit_refusal",
]


class WorkspaceInitialised(Result):
    """What ``init`` made.

    ``created`` lists the paths that now exist because the command ran, so a
    reader can see what the command did rather than infer it from the state it
    left behind.
    """

    root: str
    database_path: str
    migration_revision: str
    source_dirs: tuple[str, ...]
    created: tuple[str, ...]
    policy_digest: str


class SourceRootFinding(Result):
    """One configured source root, and the way it cannot be used.

    ``problem`` is one of :class:`labcairn.cli.workspace.SourceRootKind`'s
    values, and those values are **the words the refusals use**: ``missing``,
    ``not a directory``, ``outside the workspace``, ``unusable name``. A
    diagnostic that named the condition differently from the refusal would be
    telling the operator two things about the same source root, and one of
    them would be wrong.
    """

    name: str
    problem: str


class WorkspaceFinding(Result):
    """What ``doctor`` found about the workspace.

    ``unusable_source_roots`` are the configured source roots the commands
    will refuse, and each one says **which of the ways** it is unusable —
    missing, not a directory, outside the workspace, or a name this build
    cannot speak. They are reported because a workspace that names a source
    root the commands will refuse **cannot be bound**: the module refuses it,
    and every task-scoped command refuses it with it. A diagnostic that
    called such a workspace fine would be calling a workspace fine that no
    command can use.

    **The list is every way, not one of them.** The field used to be called
    ``missing_source_dirs`` and was computed as "not a directory on disk",
    which is two conditions under one name and neither of the word the
    refusal used: a source root that was a file was reported as *missing*,
    and a source root outside the workspace was not reported at all, so the
    diagnostic said the workspace was initialised while every task-scoped
    command refused it.
    """

    root: str
    initialised: bool
    source_dirs: tuple[str, ...]
    unusable_source_roots: tuple[SourceRootFinding, ...]
    output_root: str
    current_task: str | None


class DatabaseFinding(Result):
    """What ``doctor`` found about the store.

    ``problem`` is **why the store could not be read**, and it is ``None``
    when the store was read. The values are the words the finding uses:
    ``not a database`` for a file that is not one, and ``unreadable`` for a
    store that is a database and cannot be opened.

    **A store that cannot be opened is reported, not left to fail
    obscurely.** The rule is in
    ``docs/acceptance/LC-P4-STORE-after-a-dead-writer-2026-11-29.md``: a
    store a dead or failed writer left is **openable by the next
    connection**, and a store that cannot be opened is **reported as such**.
    A diagnostic that crashed with a traceback on the one store the operator
    most needs a reading of would be the opposite of a diagnostic.
    """

    path: str
    present: bool
    revision: str | None
    at_head: bool
    problem: str | None = None


class PolicyFinding(Result):
    """What ``doctor`` found about the policy.

    ``rules`` are the rules rendered as text, in the order the policy holds
    them, because a rule's scope and its note are the parts an operator has
    to read.
    """

    source: str
    digest: str
    rules: tuple[str, ...]


class CapabilityFinding(Result):
    """One model provider capability, as ``doctor`` found it.

    ``outcome`` is the provider layer's own vocabulary — ``ok``,
    ``unsupported``, ``unverified`` or ``refused``. ``assumed`` says the
    operator overrode it, and ``usable`` says whether the stage that needs it
    may proceed: because the outcome was observed, or because the operator
    said so.
    """

    capability: str
    outcome: str
    reason: str | None
    assumed: bool
    usable: bool


class ProviderFinding(Result):
    """One configured model provider, as ``doctor`` found it.

    **``probed`` says the capabilities were observed; ``probe_source`` says
    where the observation came from.** The three sources are ``none`` (never
    probed -- every capability is ``unverified``), ``live`` (this run asked
    the endpoint) and ``stored`` (the reading was read back out of the
    store's probe record). The distinction is reported rather than left
    implicit: a reading the product keeps and a reading this run made are
    different claims, and a report that said only "probed" would not say
    which one a reader is looking at.

    ``observed_at`` is when the probe that produced this reading ran, in UTC,
    and it is ``None`` when there is no reading to put a time on.

    ``probe_error`` says why the record could not be kept, when it could not
    be: a reading the product does not hold is not the same claim as one it
    does, and the report says which it is making.

    ``probed_override`` says the provider's configuration declares it
    unprobed — ADR-0002's ``probed: false`` override. The provider is then
    reported as unverified whether or not the store holds a record for it,
    and the report says the configuration is the reason.

    ``max_output_tokens`` is the ceiling the configuration states, and
    ``None`` is a fact rather than a missing value: it means **the
    provider's own default decides how long an answer may be**. That was
    the gap the 2026-12-08 run measured — the answer was cut at a ceiling
    nobody chose, and the product refused it with no surface saying the
    workspace had never set one. A doctor that printed the ceiling only
    when it was set would leave a reader unable to tell "no ceiling
    configured" from "this report does not carry ceilings".
    """

    name: str
    protocol: str
    model: str
    endpoint_fingerprint: str
    probed: bool
    capabilities: tuple[CapabilityFinding, ...]
    probe_source: str = "none"
    observed_at: str | None = None
    probe_error: str | None = None
    probed_override: bool = False
    max_output_tokens: int | None = None


class ApiSessionFinding(Result):
    """The local API's session token, as ``doctor`` found it.

    ``token`` is ``None`` unless the operator asked for it. A token in a
    diagnostic dump is a token in whatever the dump was pasted into, so it is
    withheld by default and the path it lives at is given instead.
    """

    path: str
    present: bool
    token: str | None = None


class DoctorReport(Result):
    """Everything ``doctor`` found, in one value.

    One value rather than four, because the command's job is to report and a
    report that can be half-printed is a report nobody can rely on.
    """

    workspace: WorkspaceFinding
    database: DatabaseFinding
    policy: PolicyFinding
    providers: tuple[ProviderFinding, ...]
    api_session: ApiSessionFinding


class WorkspaceAdopted(Result):
    """What ``hosted adopt`` copied, or why the re-run copied nothing."""

    organization_id: str
    source: str
    destination: str
    adopted: bool
    digest: str
    tables: tuple[dict[str, object], ...]

    @classmethod
    def from_report(cls, report: object) -> WorkspaceAdopted:
        from labcairn.hosted.migration import AdoptionReport

        assert isinstance(report, AdoptionReport)
        return cls(
            organization_id=report.organization_id,
            source=report.source,
            destination=report.destination,
            adopted=report.adopted,
            digest=report.digest,
            tables=tuple(
                {"name": table.name, "count": table.count, "sha256": table.sha256}
                for table in report.tables
            ),
        )


class BatchIngested(Result):
    """What ``hosted ingest-batch`` found and wrote.

    **The counts are the chain's totals, not deltas.** The writers are
    idempotent, so a second run over the same manifest reports the same
    numbers and writes nothing.
    """

    batch_id: str
    organization_id: str
    projects_recorded: int
    projects_present: int
    versions_recorded: int
    versions_present: int
    edges_recorded: int
    edges_present: int
    revision_event_count: int
    edit_action_count: int
    source_ids: tuple[str, ...]

    @classmethod
    def from_report(cls, report: object) -> BatchIngested:
        from labcairn.hosted.ingestion import BatchIngested as Report

        assert isinstance(report, Report)
        return cls(
            batch_id=report.batch_id,
            organization_id=report.organization_id,
            projects_recorded=report.projects_recorded,
            projects_present=report.projects_present,
            versions_recorded=report.versions_recorded,
            versions_present=report.versions_present,
            edges_recorded=report.edges_recorded,
            edges_present=report.edges_present,
            revision_event_count=report.revision_event_count,
            edit_action_count=report.edit_action_count,
            source_ids=report.source_ids,
        )


class SuggestionAsked(Result):
    """What ``suggest`` asks for, before anything is spent.

    **Nothing has been spent, and this says so.** The approval named here is
    *pending*: the operation is recorded as awaiting approval, no exchange
    was recorded, no request was sent, and no money was spent. A second
    call with ``--approval`` is what spends it.

    **The question is the operator's own words, and it is printed; the
    material is not.** A person grants an approval for *this* question about
    *this* material, so the question is here to be read. The material is
    named by its digest and by how much of it was asked about, and
    ``truncated`` says whether that was all of it — a reader who is told
    the material was cut knows that the answer is about the part that was
    sent and not about the whole.
    """

    source_id: str
    provider: str
    model: str
    destination: str
    subject_ref: str
    approval_id: str
    question: str
    question_sha256: str
    material_sha256: str
    material_characters: int
    excerpt_characters: int
    truncated: bool
    expires_at: str


class SuggestionOutcome(Result):
    """What came back from one question about one source's material.

    **The answer is here, and the material is not.** The answer is what the
    operator asked for, so it is in the machine-readable form; the material
    it came from is named by its digest, because the material belongs to the
    workspace and not to the form the answer is printed in.

    **The answer was written into the workspace, and this says where.** The
    path is workspace-relative and the digest is the file's own, so a reader
    can check the bytes the record names. The exchange event is the store's
    record of the call: what was sent is a digest and a count there, never
    text.

    **The credential is not here either.** The call is recorded under a
    fingerprint, and there is no field in this model a key could occupy.
    """

    source_id: str
    provider: str
    model: str
    destination: str
    approval_id: str
    question_sha256: str
    material_sha256: str
    answer: str
    answer_sha256: str
    answer_characters: int
    answer_path: str
    answer_bytes: int
    exchange_event_id: str


class TaskReconciliation(Result):
    """What a probe answered about one operation a crash abandoned.

    **Both hashes are printed.** The expected one is what the operator supplied
    and the observed one is what the file actually holds; an outcome that names
    only the verdict asks the reader to trust a comparison it cannot check.
    ``observed_sha256`` is ``None`` exactly when nothing was at the path, which
    is the answer that makes a replay safe rather than a conflict.
    """

    operation_id: str
    resource_key: str
    resolution: str
    expected_sha256: str
    observed_sha256: str | None
    resulting_state: str
    replay_permitted: bool
    detail: str


class FeedbackRecorded(Result):
    """What ``papers feedback-record`` read out of one version's manuscript.

    **The layer returns a tuple of dataclass events, so the wrapper is the
    CLI's.** :func:`labcairn.application.record_feedback` answers with the
    chain's :class:`~labcairn.papers.feedback.FeedbackEvent` values, which
    carry a document locator each; the command prints the ids and the count,
    because those are what a caller names afterwards and what the trial's own
    driver printed. The rows themselves are reachable through
    ``GET /review/opinions``, which is the read that serves them.
    """

    project_id: str
    version_id: str
    comment_count: int
    feedback_ids: tuple[str, ...]


class GrantRecorded(Result):
    """What ``papers grant-add`` wrote, in the grant's own words.

    **The layer's writer returns nothing, so the value is built here.** The
    fields are the ones the stored row carries and the consent check reads,
    so a caller can compare what it asked for with what the operator's record
    now holds without opening the database.
    """

    grant_id: str
    subject_ref: str
    permission: str
    purpose: str
    scope: str
    granted_by: str
    granted_at: str
    expires_at: str | None


class SkillComparisonReport(Result):
    """What ``skills compare`` found: the report, and the values it compared.

    **The manifest is echoed whole.** A report that named the differing fields
    without the manifest would leave a reader asking what the right-hand side
    of each comparison was; the batch record's "comparison of the two
    details" line quotes this document.
    """

    skill_id: str
    organization_id: str
    manifest: SkillManifest
    report: SkillQualityReport
    agrees: bool


class SkillVerificationReport(Result):
    """What ``skills verify`` found: the comparison and the record's check."""

    skill_id: str
    organization_id: str
    manifest: SkillManifest
    comparison: SkillQualityReport
    record: BatchRecordVerdict
    #: Both halves held. **The gate's own value**, so a caller does not have
    #: to compute it from two boolean members and get one of them wrong.
    holds: bool


__all__ = [
    "ApiSessionFinding",
    "CapabilityFinding",
    "DatabaseFinding",
    "DoctorReport",
    "FeedbackRecorded",
    "GrantRecorded",
    "PolicyFinding",
    "ProviderFinding",
    "ServiceStarting",
    "SkillComparisonReport",
    "SkillVerificationReport",
    "SourceRootFinding",
    "SuggestionAsked",
    "SuggestionOutcome",
    "TaskReconciliation",
    "WorkspaceFinding",
    "WorkspaceInitialised",
    "dumps",
    "emit_model",
    "emit_models",
]
