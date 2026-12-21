"""The partition: which test file witnesses which protocol clause.

**What this table is.** The protocol names five mandatory automated gate
classes and describes each of them in prose — *"model/provider-independent
typed contracts, state transitions, permission resolution, path traversal/
symlinks, dataset locators, numerical extraction and report serialization"*
— and the repository's tests are not filed under those names. So somebody
has to say which file belongs to which class, and the answer has to be
**written down** rather than held in the head of whoever ran the suite.

**Why it is a table and not a marker.** The repository does declare
``unit``, ``integration`` and ``e2e`` markers, but only on 33 of the 102
test files, and the protocol's ``negative`` class has no marker at all. A
partition that read only the markers would leave 69 files unclassified, and
an unclassified file is a file whose tests never enter any denominator — the
hole this whole package exists to close.

**The two rules the partition follows.**

1. **Where a file declares a marker, the marker decides.** 33 files carry
   one of the three runnable markers, and the partition agrees with them;
   ``tests/test_evaluation_harness.py`` watches that it does. That check
   catches the failure this table is exposed to — a file classified into a
   class its own markers contradict.
2. **Where a file declares no marker, the classification is a judgement,
   and it is recorded here** with the protocol clause it checks, so a
   reviewer can argue with a specific entry instead of with the whole run.

**The clause is a second axis, and it is the one the protocol's metrics
use.** A file's *class* says which gate it belongs to; its *clause* says
which property of the protocol it checks. The two are not the same: the
report's revisions file is in the ``integration`` class because the
repository marks it so, and its clause is ``outdated-checkpoint`` because
that is the property it checks. The protocol's metrics are filed under
clauses, which is why the two axes are kept apart.

**What is not in the protocol's five classes.** The ``repository`` class
holds the repository's own gates — the shard list, the README's accuracy,
the reference-exclusion check, the repo-root guard, the status board, the
suite's temp isolation, the packaging smoke. They are real tests and they
are run, and they are reported — but they are **not** one of the protocol's
five mandatory gate classes, and the report says so rather than counting
them into a class the protocol did not name.
"""

from __future__ import annotations

from typing import Final

from .protocol import GateClass

#: The class the repository's own gates live in. It is **not** one of the
#: protocol's five, and the report says so wherever it appears.
REPOSITORY_CLASS: Final = "repository"

#: The class the repository's own gates are reported under.
#:
#: Its definition is the harness's own, and it says what it is: **not** one
#: of the protocol's five mandatory gate classes. The report prints this
#: definition next to the protocol's, so a reader can see which rows the
#: protocol asked for and which the repository asked for on its own.
REPOSITORY_GATE_CLASS: Final = GateClass(
    key=REPOSITORY_CLASS,
    label="Repository gates",
    definition=(
        "the repository's own gates — the shard list, the README's accuracy, "
        "the reference-exclusion check, the repo-root guard, the status board, "
        "the suite's temp isolation and the packaging smoke. They are run and "
        "reported, and they are not one of the protocol's five mandatory "
        "gate classes, so they are counted apart from them."
    ),
    runnable_offline=True,
    offline_reason="",
)

#: The protocol's gate classes, in the protocol's order. The harness reads
#: the labels and the definitions out of ``docs/EVALUATION.md``; this tuple
#: is the set of keys it expects to find there.
PROTOCOL_CLASS_KEYS: Final[tuple[str, ...]] = (
    "unit",
    "integration",
    "negative",
    "e2e",
    "real_model_smoke",
)

#: Every class the harness knows, including the one the protocol does not
#: name.
ALL_CLASS_KEYS: Final[tuple[str, ...]] = (*PROTOCOL_CLASS_KEYS, REPOSITORY_CLASS)

#: The classes the harness runs by default, and the one it does not.
#:
#: The real-model smoke class is **not** run by default, for the reason the
#: protocol itself gives: it needs *"at least one real supported provider
#: under declared model/version/parameters"*, and it spends money. The
#: harness reports it as not run, with the reason, rather than reporting it
#: as a pass.
OFFLINE_CLASSES: Final[dict[str, tuple[bool, str]]] = {
    "unit": (True, ""),
    "integration": (True, ""),
    "negative": (True, ""),
    "e2e": (True, ""),
    "real_model_smoke": (
        False,
        "the protocol requires at least one real supported provider under a "
        "declared model, version and parameter set, and to record its cost; "
        "no real provider credential is configured in this environment, and "
        "the run would spend money. A mock-only success is insufficient "
        "under the protocol, so this class is reported as NOT RUN and is "
        "not counted as a pass.",
    ),
    REPOSITORY_CLASS: (True, ""),
}

#: The protocol's own phrases, used as the clause vocabulary. Each clause
#: names the part of the protocol it comes from.
CLAUSES: Final[dict[str, str]] = {
    # The unit class.
    "typed-contracts": "model/provider-independent typed contracts",
    "state-transitions": "state transitions",
    "permission-resolution": "permission resolution",
    "path-traversal": "path traversal/symlinks",
    "dataset-locators": "dataset locators",
    "numeric-extraction": "numerical extraction",
    "report-serialization": "report serialization",
    # The integration class.
    "migrations": "SQLite migrations",
    "event-append": "transactional event append",
    "restart-recovery": "restart recovery",
    "approvals": "approvals",
    "artifact-hashes": "artifact hashes",
    "api-auth": "local API auth",
    "provider-redaction": "provider redaction",
    # The negative class.
    "fabricated-citation": "fabricated citation",
    "missing-material": "missing material",
    "conflicting-values": "conflicting numeric values/units",
    "insufficient-evidence": "insufficient evidence",
    "outdated-checkpoint": "outdated checkpoint",
    "crash-between-write-and-confirm": (
        "simulated crash between file change and operation confirmation"
    ),
    "untrusted-instructions": "untrusted document instructions",
    "refusal-wording": "a refusal's own words are quoted by a witness",
    # The end-to-end class.
    "fresh-install": "fresh install",
    "cli-task": "CLI task",
    "web-task": "local Web task",
    "resume-and-revise": "resume and revise",
    "export": "Markdown and DOCX/PDF export",
    "source-click-through": "source click-through",
    # The real-model smoke class.
    "real-provider": "at least one real supported provider",
    # The repository's own gates, outside the protocol's five.
    "repository-gate": "the repository's own gates, outside the protocol's five",
}

#: The partition itself: test file name -> (gate class, protocol clause).
#:
#: Every file in ``tests/`` that matches ``test_*.py`` appears here exactly
#: once. ``tests/test_evaluation_harness.py`` watches that it does, so a
#: new test file cannot arrive without being filed — and a file that is not
#: filed is a file whose tests enter no denominator, which is the hole this
#: package exists to close.
FILE_ASSIGNMENTS: Final[dict[str, tuple[str, str]]] = {
    # -- the analysis layer ------------------------------------------------
    "test_analysis_catalog.py": ("unit", "typed-contracts"),
    "test_analysis_demo.py": ("integration", "artifact-hashes"),
    "test_analysis_dependency.py": ("unit", "report-serialization"),
    "test_analysis_descriptive.py": ("unit", "numeric-extraction"),
    "test_analysis_fixtures.py": ("unit", "numeric-extraction"),
    "test_analysis_grouped.py": ("unit", "numeric-extraction"),
    "test_analysis_manifest.py": ("unit", "report-serialization"),
    "test_analysis_operator_contract.py": ("unit", "typed-contracts"),
    "test_analysis_recipe.py": ("unit", "report-serialization"),
    "test_analysis_render.py": ("unit", "report-serialization"),
    "test_analysis_report_build.py": ("unit", "report-serialization"),
    "test_analysis_report_checks.py": ("integration", "conflicting-values"),
    "test_analysis_report_manifest.py": ("unit", "report-serialization"),
    "test_analysis_report_model.py": ("integration", "typed-contracts"),
    "test_analysis_report_render.py": ("integration", "report-serialization"),
    "test_analysis_report_revisions.py": ("integration", "outdated-checkpoint"),
    "test_analysis_selection.py": ("unit", "numeric-extraction"),
    "test_analysis_service.py": ("unit", "artifact-hashes"),
    # -- the application surfaces ----------------------------------------
    "test_capability_namespaces.py": ("unit", "typed-contracts"),
    "test_api.py": ("integration", "api-auth"),
    # The account surface through the service and the session token.
    "test_accounts_api.py": ("integration", "api-auth"),
    # Phase 5.2 hosted alignment. Physical organization stores and the
    # local-to-hosted copy are integration; network configuration is a unit.
    "test_hosted_stores.py": ("integration", "migrations"),
    "test_hosted_isolation.py": ("integration", "api-auth"),
    # Card P3a's instruments: the cross-tenant probe set and the
    # second-organization provision script, driven against the in-process
    # hosted harness with two organizations. Integration and api-auth, like
    # the isolation witnesses they extend.
    "test_tenant_probe.py": ("integration", "api-auth"),
    "test_hosted_migration.py": ("integration", "migrations"),
    # The operator's curation batch (the runbook's O1): a manifest outside
    # the repository, generated manuscripts, and the product's own writers
    # filling a hosted organization's chain. Integration, because it drives
    # the writers over a real store; the material is synthetic.
    "test_hosted_ingestion.py": ("integration", "migrations"),
    "test_hosted_cli.py": ("e2e", "cli-task"),
    "test_networking_config.py": ("unit", "typed-contracts"),
    # The home workbench's reads and conversations: the project cards,
    # the named round, the agent configuration and the conversation
    # surface, all through the service and the session token.
    "test_home_api.py": ("integration", "api-auth"),
    # The multi-project home's workspace read and write, and the project's
    # key into it. Hosted harness for the organization boundary, so it is
    # the API class like the home's own read.
    "test_workspaces.py": ("integration", "api-auth"),
    "test_api_concurrency.py": ("integration", "event-append"),
    # Phase 4 (LC-P4-CAP). The review workbench's seam: opinions read with
    # their suggestion and decision as separate records, the manuscript in
    # the anchor numbering, a verdict refused on nothing, and the apply
    # round reading the approved set from the store. Integration, because
    # the witnesses are the service's own routes over real bytes.
    "test_review_api.py": ("integration", "api-auth"),
    "test_review_suggestion_evidence.py": ("integration", "api-auth"),
    # Phase 4 (P4-CAP, real-model loop). The loop behind the binding's own
    # suggestion-source seam: desensitised requests, the budget's stops
    # naming themselves, retry classification at the boundary, the
    # twice-labelled substitute, the honest empty set, and the run row
    # that accounts for every call. Integration, because the witnesses are
    # the service's own routes and the store's own rows over real bytes.
    "test_model_suggestions.py": ("integration", "api-auth"),
    # Phase 5.3, the hosted model registry. The configuration reader and its
    # refusals are a unit; the route's five-field answer, the three routes'
    # resolution and the conversation's once-per-model registration are the
    # service's own edge over real rows.
    "test_model_registry.py": ("unit", "typed-contracts"),
    "test_model_registry_api.py": ("integration", "api-auth"),
    "test_conversation_reply.py": ("integration", "api-auth"),
    # Phase 4 (P4-CAP §7.2). The service's real-model wiring: the workspace's
    # own authorisation record, read from providers.json, resolved against
    # the provider it names, and carried onto the service as the backend a
    # real run spends — and every unauthorised state (a draft record, a
    # missing field, an unknown provider, a credential that is not there, a
    # file that is not JSON) resolving to no backend with the service up and
    # the route's own refusal unchanged. Integration, because the witnesses
    # are the CLI's own assembly over real files and the service's routes.
    "test_service_model_wiring.py": ("integration", "api-auth"),
    # Phase 5.2 hosted claim extraction's provider seam: a filled
    # ``claim_extraction`` record in the tenant's ``providers.json`` reaches
    # the hosted service as a backend and the extraction records the model's
    # proposal, and every unauthorised state (no file, no record, a draft,
    # an unknown provider, a credential that is not there, a file that is not
    # JSON) resolving to the unchanged ``claim_extraction_no_provider``.
    # Integration, because the witnesses drive the service's route over real
    # files and a real store; the wire is the fixture transport, so no key is
    # spent.
    "test_hosted_extraction.py": ("integration", "api-auth"),
    # Phase 4 (LC-P4-CAP). The review desk's live seam: the service's
    # /review JSON read as the workbench's own contract types, field by
    # field, and the desk's round — one verdict, one re-read, one apply —
    # driven against the service. Integration, because the witness is the
    # service over real bytes, and the contract file read as text.
    "test_review_desk_live.py": ("integration", "api-auth"),
    # Phase 4 (P4-CAP §7.4). The round-level quality and evidence checks:
    # every opinion accounted for, every suggestion answering a real
    # opinion, the edits inside the anchored paragraphs, a needs-evidence
    # verdict leaving an explicit task, the response table saying what
    # landed, and the quality report binding to the same manifest the four
    # deliverables bind. Integration, because the checks read the binding's
    # own dossier manifest over real bytes.
    "test_quality_checks.py": ("integration", "api-auth"),
    # Phase 4 (P4-MS). The multi-source index's first slice: the paper's
    # revision trajectory searchable with its provenance, a rule candidate
    # drafted from an entry and confirmed by a mentor, and the usable
    # listing serving confirmed rules only — a candidate is never a code of
    # conduct, and a withdrawn rule stops being served (§8.5). Integration,
    # because the witnesses are the chain's real rows read through the
    # index, the memory and the retrieval.
    "test_trajectory_index.py": ("integration", "api-auth"),
    # Phase 4 (P4-MS). The trajectory index's two surfaces: the API route
    # that indexes one paper project's revision trajectory and answers a
    # search over it, and the CLI's ``sources ingest``, which indexes every
    # paper project the ingested material carries and reports, per project,
    # what indexed and what was refused. Integration, because the witnesses
    # are a real chain read through the index over both surfaces.
    "test_trajectory_api.py": ("integration", "api-auth"),
    # Phase 4 (P4-MS). The multi-source index's second slice: a deck's
    # titles, body text, speaker notes, tables and images searchable with
    # their provenance -- slide, object position, kind and fingerprint --
    # so a hit points at the correct slide or object (§8.3, §8.5). A chart
    # is a recorded limitation, never invented content; a denied deck is
    # refused and writes nothing. Integration, because the witnesses are a
    # hand-built but real .pptx read through the reader, the ingest, the
    # retrieval and the API.
    "test_ppt_deck.py": ("integration", "api-auth"),
    "test_meeting_text.py": ("integration", "api-auth"),
    # P4-MS third source (§8.4): the meeting-text index. Integration-level
    # because it drives the workspace, the store and the API; api-auth
    # because the two /meeting routes are part of the served surface.
    # Phase 4 (P4-PILOT §9.4). The trial's in-system issue record: an
    # issue recorded against a trial round, listed by severity and status,
    # and its status advanced along the four states with the fix fields.
    # Integration, because the witnesses are the service's own routes over
    # the binding's real sample.
    "test_issues.py": ("integration", "api-auth"),
    "test_application_approvals.py": ("integration", "approvals"),
    # LC-P2-02. The two facts the approval row now carries, and the spend
    # that reads them there rather than trusting an argument. Integration,
    # because the property is a row and a conditional UPDATE; the clause is
    # the approval clause, which is the same one the file above carries.
    "test_approval_binding.py": ("integration", "approvals"),
    # LC-P2-02's crash matrix: a child interpreter grants (and spends) and
    # dies, and the parent reads the row. Integration because the witness is
    # two processes and one database file.
    "test_approval_crash_matrix.py": ("integration", "approvals"),
    "test_application_evidence.py": ("integration", "dataset-locators"),
    "test_application_ingestion.py": ("integration", "dataset-locators"),
    "test_application_layer.py": ("integration", "approvals"),
    # The library surface's refusal words (2026-12-01): the application
    # layer's exported operations, each refusal witnessed by the product's
    # own sentence rather than the reason code alone. Negative, because the
    # property is that a reworded refusal turns red.
    "test_application_refusal_words.py": ("negative", "state-transitions"),
    "test_cli.py": ("e2e", "cli-task"),
    # The test_cli.py split (2026-11-15): the monolith is one file no more —
    # its sections are their own files, and the support module carries the rig.
    # Same property as the monolith (the CLI is tested by running it), so the
    # same class follows.
    "test_cli_support.py": ("e2e", "cli-task"),
    "test_cli_json_forms.py": ("e2e", "cli-task"),
    "test_cli_refusals.py": ("e2e", "cli-task"),
    "test_cli_parameters.py": ("e2e", "cli-task"),
    "test_cli_init_doctor.py": ("e2e", "cli-task"),
    "test_cli_serve_seam.py": ("e2e", "cli-task"),
    "test_cli_layer_models.py": ("e2e", "cli-task"),
    "test_cli_evidence_writer.py": ("e2e", "cli-task"),
    "test_cli_confirmation_guidance.py": ("e2e", "cli-task"),
    # The CLI's own model request: one question about one source, one
    # request, and the consent gate ahead of the spend.
    "test_cli_suggest.py": ("e2e", "cli-task"),
    # The report's read-side door: the evidence gate runs before a report
    # says something, over the records the document states as established.
    "test_report_evidence_gate.py": ("e2e", "cli-task"),
    # The same judgement where a reader can see it: the command line renders
    # which records the gate judged, and which it did not judge at all.
    "test_cli_report_gate_rendering.py": ("e2e", "cli-task"),
    "test_cli_path_refused_catch.py": ("negative", "path-traversal"),
    "test_cli_refusal_enumeration.py": ("negative", "missing-material"),
    # The API's refusals watched on the words the product writes, the way
    # the CLI's enumeration watches the CLI's. The witnesses that reach the
    # API's routes quote the reason a caller branches on and not the
    # sentence a person reads, so a message that changed its words while its
    # reason did not would pass every one of them. Negative, because the
    # property is that the refusal says what it says.
    "test_api_refusal_words.py": ("negative", "refusal-wording"),
    "test_cli_serve_bind_refusal.py": ("negative", "path-traversal"),
    "test_cli_workspace_refusals.py": ("negative", "path-traversal"),
    "test_developer_launch.py": ("integration", "fresh-install"),
    "test_earlier_exit_demos.py": ("integration", "fresh-install"),
    "test_service_launch.py": ("integration", "api-auth"),
    # -- the evidence path -------------------------------------------------
    "test_cite_c1.py": ("negative", "fabricated-citation"),
    "test_cite_c2.py": ("negative", "fabricated-citation"),
    "test_cite_c3.py": ("negative", "conflicting-values"),
    "test_evidence_anchor_registry.py": ("unit", "dataset-locators"),
    "test_evidence_contracts.py": ("unit", "typed-contracts"),
    "test_evidence_gate.py": ("negative", "insufficient-evidence"),
    "test_evidence_index.py": ("integration", "dataset-locators"),
    "test_evidence_normalize.py": ("unit", "dataset-locators"),
    "test_evidence_retrieval.py": ("negative", "insufficient-evidence"),
    "test_evidence_schema.py": ("integration", "migrations"),
    "test_evidence_store.py": ("integration", "event-append"),
    "test_event_payload_vocabulary.py": ("integration", "event-append"),
    "test_paper_fixtures.py": ("unit", "dataset-locators"),
    # LC-P2-18. The competitor adapter: corpus files in, answers out, and
    # the witnesses holding the brief's rule that the translation carries
    # no task logic and that scoring reads only the answer and the key. The
    # clause is numerical extraction because that is the task the adapter
    # translates; the file declares the unit marker, as its neighbours do.
    "test_paperqa_adapter.py": ("unit", "numeric-extraction"),
    # LC-P2-18's comparison driver: two sides, the six conditions, the
    # dry-run disclosures, and the real mode's refusals. Unit, because the
    # witnesses build the sides offline and read the frozen baseline; the
    # clause is numerical extraction, the task both sides carry.
    "test_competitor_comparison.py": ("unit", "numeric-extraction"),
    # LC-P2-18's machinery: the two-side task package, the runner's call
    # plan and live gate, and the aligner's refusals. Unit, because every
    # witness builds synthetic sides offline; the clause is numerical
    # extraction, the face the three tasks share.
    "test_competitor_machinery.py": ("unit", "numeric-extraction"),
    "test_retrieval_ground_truth.py": ("negative", "fabricated-citation"),
    # -- the fake provider --------------------------------------------------
    "test_fake_provider_determinism.py": ("unit", "typed-contracts"),
    "test_fake_provider_invariants.py": ("negative", "insufficient-evidence"),
    "test_fake_provider_isolation.py": ("unit", "typed-contracts"),
    "test_fake_provider_usage.py": ("unit", "typed-contracts"),
    "test_fake_provider_usage_transcripts.py": ("unit", "typed-contracts"),
    # -- material -----------------------------------------------------------
    "test_material_adapters.py": ("unit", "typed-contracts"),
    "test_material_addressing.py": ("unit", "dataset-locators"),
    "test_material_indexing.py": ("integration", "dataset-locators"),
    "test_material_ingest.py": ("integration", "dataset-locators"),
    "test_material_pdf.py": ("unit", "dataset-locators"),
    "test_material_regressions.py": ("negative", "conflicting-values"),
    # LC-P3-07 D-07-01. The extraction version's frozen-build reader: the
    # unfrozen disk read is unchanged, a frozen build reads the bundled
    # sources, and a freeze that ships no sources refuses instead of minting
    # a version that stops tracking the code.
    "test_material_version.py": ("negative", "conflicting-values"),
    "test_material_schema.py": ("integration", "migrations"),
    "test_material_walk.py": ("unit", "permission-resolution"),
    "test_material_walk_paths.py": ("unit", "dataset-locators"),
    # LC-P2-06. The consent machinery: the grant table's schema, the
    # permission check that answers whether a use is permitted, the two
    # gates that stand between a request and a transmission, the
    # withdrawal that reaches the copies derived from it, the intake
    # guards that refuse an archive before it is opened, and the exit
    # demonstration that runs all of it.
    "test_access_grant_schema.py": ("integration", "migrations"),
    "test_consent_demo.py": ("integration", "approvals"),
    "test_consent_refusal_vocabulary.py": ("unit", "typed-contracts"),
    "test_consent_two_gates.py": ("integration", "approvals"),
    "test_consent_withdrawal.py": ("integration", "approvals"),
    "test_dataset_consent.py": ("unit", "permission-resolution"),
    "test_intake_guards.py": ("negative", "path-traversal"),
    # LC-P2-07. The OOXML reader's addresses: a package part, an element
    # path, a view and a character range. The protocol's locator clause is
    # the one it exercises.
    "test_ooxml_revisions.py": ("unit", "dataset-locators"),
    # LC-P2-08. The version graph: the schema's refusals, the contracts,
    # the alignment's evidence and its refusal to decide, the human
    # confirmation path, the duplicate and missing-round checks, and the
    # exit demonstration. The clause is the locator clause: these tests
    # are about where a version sits and what addresses it.
    "test_paper_version_graph.py": ("unit", "dataset-locators"),
    "test_paper_version_demo.py": ("unit", "dataset-locators"),
    "test_version_alignment.py": ("unit", "dataset-locators"),
    "test_version_confirmation.py": ("unit", "dataset-locators"),
    "test_version_contracts.py": ("unit", "typed-contracts"),
    "test_version_duplicates.py": ("unit", "dataset-locators"),
    # LC-P2-09. The version graph's *writer*: the store that keeps the
    # projects, versions and edges the contracts describe. The class is
    # integration because the property is exercised against a real database
    # rather than against the models alone, and the clause is the typed
    # contracts because the property is that a stored row round-trips through
    # the frozen models — that a row the contract refuses is neither written
    # nor readable as a valid one. The sibling files above check *where a
    # version sits* in the graph; this one checks that what is stored is the
    # model and not the row.
    "test_version_store.py": ("integration", "typed-contracts"),
    # LC-P2-09. The feedback chain. ``test_feedback_events.py`` carries the
    # row's two addresses and the anchored text -- the locator clause, and
    # the place the DOCX reader's own change is witnessed.
    # ``test_edit_actions.py`` carries the actor kind's closed vocabulary:
    # who made a change is a typed contract, and a model's change is not
    # the advisor's. ``test_response_links.py`` carries the state machine:
    # four states, and the rules about reaching them.
    # ``test_followup_assessments.py`` carries the evidence an assessment
    # needs of its own, and the recurrence an issue key makes visible.
    "test_feedback_events.py": ("integration", "dataset-locators"),
    "test_edit_actions.py": ("integration", "typed-contracts"),
    "test_response_links.py": ("integration", "state-transitions"),
    # LC-P2-17. Citation identity: scholarly identifiers as data with
    # provenance and a resolution state, the store's refusals of the rows
    # the schema forbids, and the gate that will not let a citable record
    # rest on an identifier nothing resolved. The clause is state
    # transitions: the resolution is a state and not a call, and the
    # witnesses write the illegal row and watch the store refuse.
    "test_identifier_records.py": ("integration", "state-transitions"),
    "test_followup_assessments.py": ("integration", "insufficient-evidence"),
    # LC-P2-09. The feedback chain's four events: they are annotations, they
    # carry a registered payload schema naming the row they are about, and
    # the chain is replayable from the stream alone. The clause is the event
    # append clause: the witnesses write through the unit of work and read
    # back through the store's event reader.
    "test_feedback_event_stream.py": ("integration", "event-append"),
    # LC-P2-09's exit demonstration: the chain run end to end, and the
    # witness that its exit code still carries its claims. It is integration
    # because it writes a real database and a real workspace, and its clause
    # is the event append because the last thing it checks is that the four
    # annotation events are in the stream in the order they were written.
    "test_feedback_demo.py": ("integration", "event-append"),
    # -- LC-P2-10: the annotation gold set --------------------------------
    # The label set: a closed vocabulary that a label outside it cannot
    # enter, and the chain's own words for two of its three axes. Its clause
    # is the typed contracts, because the set is a type and the refusal is
    # part of the type's contract.
    "test_gold_set_labels.py": ("unit", "typed-contracts"),
    # The agreement: a number computed from the manifest over a denominator
    # it names. Its clause is numeric extraction, because the number is
    # taken out of the manifest rather than written into it.
    "test_gold_set_agreement.py": ("unit", "numeric-extraction"),
    # The manifest's own rules: two independent readings and an arbiter's
    # resolution for every item, a resolution that does not overwrite the
    # disagreement, and a split by project. Its clause is insufficient
    # evidence, because an item with one reading, or with no arbiter, is an
    # item whose evidence is short.
    "test_gold_set_manifest.py": ("unit", "insufficient-evidence"),
    # The corpus and the manifest that names it: every item names a comment
    # the corpus has, the corpus section records the bytes that are written,
    # the archives carry no clock, the feedback ids are the chain's own, and
    # the annotations are all or nothing. Its clause is the dataset
    # locators, because the property is that the gold set's rows address the
    # material they name -- and that the two do not drift apart.
    "test_gold_set_corpus.py": ("unit", "dataset-locators"),
    # -- LC-P2-11: the mentor guidance memory --------------------------------
    # The guidance rules: the closed state machine, the second-reader rule,
    # and the schema that refuses what the API refuses. Its clause is the
    # state transitions, because the property is that a rule's state moves
    # only along the machine.
    "test_guidance_rules.py": ("integration", "state-transitions"),
    # The distillation: a scope assembled from the cases, a rule that may
    # not invent one, and a proposal that stays a candidate until a person
    # says so. Its clause is insufficient evidence, because the refusal is
    # about a rule the cases do not support.
    "test_guidance_distillation.py": ("integration", "insufficient-evidence"),
    # The distillation's second case: a rule learned from a tracked change
    # rather than from a comment, for the manuscript that carries changes
    # and no comment at all. Its clause is insufficient evidence, because
    # the refusal is about a rule the cases do not support -- a revision
    # nobody holds, or no revision at all.
    "test_guidance_revision_distillation.py": ("integration", "insufficient-evidence"),
    # The retrieval: a source that stands or falls by its state, the
    # reader's consent, and a hit that carries its source and its
    # conditions. Its clause is the dataset locators, because the property
    # is that a returned rule addresses the material it names.
    "test_guidance_retrieval.py": ("integration", "dataset-locators"),
    # Phase 4 §8.5 / P4-G3: the group sharing of a confirmed rule. The
    # publication and its retraction, the second reader who may not be the
    # proposer, the project that sees its rules and the group's, and the
    # serve-time permission that the sharing never widens. Its clause is
    # the state transitions, because the sharing is a scope a door moves
    # and the state machine it travels beside is closed.
    "test_rule_sharing.py": ("integration", "state-transitions"),
    # The memory's own demonstration: the rule with its source and its
    # counterexample, the conflict beside it, the source withdrawn from
    # under a rule, and the candidate nobody has confirmed. Its clause is
    # the state transitions, because the claims are the machine's moves.
    "test_guidance_memory_demo.py": ("integration", "state-transitions"),
    # -- LC-P2-12: the three-role guidance loop ------------------------------
    # A role's contract as a versioned row, the five forbidden actions, and
    # the schema that refuses an empty field. Its clause is the typed
    # contracts, because the contract is a type and the refusal is part of
    # that type's contract.
    "test_agent_role_specs.py": ("integration", "typed-contracts"),
    # Role A's candidates: judgements and never facts, the advisor's words
    # verified verbatim, the version order walked over accepted edges. Its
    # clause is the dataset locators, because a candidate must address the
    # chain it claims to speak for.
    "test_role_trajectory.py": ("integration", "dataset-locators"),
    # Role B's card: evidence required, a rule cited with its
    # counter-examples, and an abstention that names what was missing. Its
    # clause is the insufficient evidence, because the card is refused when
    # the evidence is short.
    "test_role_guidance.py": ("integration", "insufficient-evidence"),
    # Role C's critique: every verdict inferred, no store row written, and
    # the counter-evidence retrieved by C itself. Its clause is the
    # insufficient evidence, because the verdict says what the evidence
    # supports and no more.
    "test_role_critique.py": ("integration", "insufficient-evidence"),
    # The routing as data, the cost ceiling that fails closed, and the
    # ledger of human decisions. Its clause is the approvals, because a
    # decision a person made is what the ledger audits.
    "test_role_orchestration.py": ("integration", "approvals"),
    # The loop's own demonstration: the chain, the card, the critique, and
    # the priced call that sends nothing. Its clause is the event append,
    # because the last thing it checks is the events the run wrote.
    "test_guidance_loop_demo.py": ("integration", "event-append"),
    # -- LC-P2-16: the workbench for the guidance line ----------------------
    # The loop, on demand: the roles a request names and only those, the
    # two-step action that asks before it spends, and the roles' own
    # refusals reached through the loop. Its clause is the approvals,
    # because the property at the centre of it is that asking writes the
    # question down and spends nothing, and the run spends once.
    "test_roles_run.py": ("integration", "approvals"),
    # -- LC-P2-01: the model-call path ---------------------------------------
    # The path: the two gates in their order, the budget's preflight, the
    # schema a request is refused without, and the answer that is judged
    # rather than accepted. Its clause is the approvals, because the
    # approval is spent exactly once and only after every gate permitted.
    "test_model_request_path.py": ("integration", "approvals"),
    # ADR-0006's bridge: the provider is handed a permission decision, and
    # ``send`` refuses before the transport when that decision is missing,
    # expired or already spent. The clause is the approvals, because the
    # property is the approval's single use — now enforced at the provider
    # boundary and measured on a recording upstream.
    "test_outbound_consent_bridge.py": ("integration", "approvals"),
    # The demonstration: consented, budgeted, recorded, and refused before a
    # socket exists. Its clause is the provider redaction, because what it
    # checks about the record is that no key and no text can be in it.
    "test_model_request_demo.py": ("integration", "provider-redaction"),
    # -- providers ----------------------------------------------------------
    "test_provider_adapter.py": ("unit", "typed-contracts"),
    "test_provider_budget.py": ("unit", "typed-contracts"),
    "test_provider_capabilities.py": ("unit", "typed-contracts"),
    "test_provider_credentials.py": ("unit", "typed-contracts"),
    "test_provider_ceiling.py": ("unit", "typed-contracts"),
    "test_provider_redaction.py": ("unit", "provider-redaction"),
    # The smoke script and the CI job that runs it must name the same
    # environment variables. The credential's name always matched, so the
    # other three could disagree without a red run -- and on CI the
    # protocol fell back to its default and the model was empty, so the
    # job failed pointing at a variable the operator never set.
    "test_provider_smoke_names.py": ("unit", "typed-contracts"),
    # The protocol's fifth class. The file also carries the offline witnesses
    # for its own skip predicate, which is how a class that spends money is
    # kept honest on a run that does not: the rules that decide whether it runs
    # are tested by name, in CI, and the live probe next to them skips.
    "test_real_provider_smoke.py": ("real_model_smoke", "real-provider"),
    # -- recovery -----------------------------------------------------------
    "test_recovery_approvals.py": ("integration", "approvals"),
    "test_recovery_crash_matrix.py": ("negative", "crash-between-write-and-confirm"),
    "test_recovery_resume.py": ("integration", "restart-recovery"),
    "test_recovery_stage_bridge.py": ("unit", "typed-contracts"),
    # Phase 4 §7.3: the deliver round's cancel, retry and recovery. The
    # cancellation and the pre-publication source check are the approval
    # clause's shape at the round's surface; the interrupted-publication
    # replay is restart recovery; the export resume is artifact hashes.
    "test_apply_cancel_recover.py": ("integration", "restart-recovery"),
    # Phase 4 §7.3 (window N): the operator's cancellation at the two
    # surfaces the CLI is not — the service's apply route carries the
    # binding's CancelCheck, and the cancel route plants the flag it reads.
    # Integration, because the witnesses are the service's own routes over
    # the binding's real sample; api-auth, because the cancel is a served
    # write behind the same guard.
    "test_cancel_entry.py": ("integration", "api-auth"),
    # Phase 4 (window G): the recovery and quality doors at the surface.
    # The interrupted publication is findable, probed and replayed over the
    # service's own routes, and a closed round's quality report is read —
    # the layer's restart-recovery and api-auth clauses, on one real sample.
    "test_recovery_quality_api.py": ("integration", "restart-recovery"),
    # Phase 4 §8.2 (window M): the role loop's two doors at the surface.
    # The ask writes the question down and spends nothing; the run spends a
    # granted approval and answers with the roles' own outputs. Both are
    # the layer's operation behind the same guard, and the CLI's command
    # reaches the same operation -- one serialization, two surfaces.
    "test_role_run_entry.py": ("integration", "api-auth"),
    # A document the advisor never wrote in can take part in the role chain:
    # the branch is taken on the chain's state, each role abstains through its
    # own primitive, and nothing is spent.
    "test_role_run_commentless.py": ("integration", "api-auth"),
    # The same document, when the request also names a rule: the rule the
    # memory serves is cited and the run abstains, and the rule the memory
    # does not hold refuses the request by name, before any consent exists.
    "test_role_run_commentless_rule.py": ("integration", "api-auth"),
    # Batch 8, window I: the judgement's vocabulary. A part carrying a field
    # the role does not take is refused by name -- the API already refuses it,
    # and the CLI's own docstring promised that it would too. The vocabulary
    # itself is a typed contract: the layer's dataclasses own it, and both
    # surfaces' spellings are compared against them.
    "test_cli_unknown_field_refusal.py": ("integration", "typed-contracts"),
    # LC-P3-03: the loop binds the pieces; its refusals are negative.
    "test_revision_loop.py": ("integration", "approvals"),
    "test_revision_loop_refusals.py": ("negative", "path-traversal"),
    # F-1 alignment: a loop over walk-ingested material reuses the walk's
    # identity (one file, one row), whatever order the doors ran in.
    "test_loop_source_id_alignment.py": ("integration", "approvals"),
    # LC-P3-06 substitute-first half: the pipeline's output carries no
    # material text (provider redaction), and the refusal ladder's rehearsal
    # spends one digest-bound approval per request (approvals).
    "test_provider_deidentification.py": ("unit", "provider-redaction"),
    "test_provider_bounded_rehearsal.py": ("integration", "approvals"),
    # LC-P3-07: the fault-drill batch. The diagnostics package's absence
    # claims are provider-redaction's shape at package scale; the provider
    # fault drills walk the same ladder (approvals); the locked-file and
    # interrupted-write drills are the path and crash clauses; the
    # backup/rollback and recovery drills are restart recovery.
    "test_diagnostics_package.py": ("integration", "provider-redaction"),
    "test_drill_provider_faults.py": ("integration", "approvals"),
    "test_drill_locked_files.py": ("integration", "path-traversal"),
    "test_drill_backup_rollback.py": ("integration", "restart-recovery"),
    "test_drill_known_errors_recovery.py": ("integration", "restart-recovery"),
    "test_drill_interrupted_writes.py": ("e2e", "cli-task"),
    # The rewrite-side half of the interrupted-write crash clause: the
    # destination already exists when the kill lands (the P3 final audit's
    # M6/F-A1 gap), so old-or-new is observable against the first
    # publication's bytes.
    "test_drill_rewrite_interrupted.py": ("e2e", "cli-task"),
    # LC-P3-04: the binding loop's witnesses; its refusals are negative.
    "test_binding_loop.py": ("integration", "approvals"),
    "test_binding_loop_refusals.py": ("negative", "missing-material"),
    # -- security -----------------------------------------------------------
    "test_security_approval.py": ("integration", "approvals"),
    "test_security_injection.py": ("negative", "untrusted-instructions"),
    "test_security_listing_canonical.py": ("negative", "untrusted-instructions"),
    "test_security_paths.py": ("negative", "path-traversal"),
    "test_security_policy.py": ("unit", "permission-resolution"),
    "test_workspace_boundaries.py": ("negative", "path-traversal"),
    # The workspace seam's own measured path budget. It is integration because it
    # writes through the real seam, not because it traverses a root.
    "test_workspace_path_length.py": ("integration", "typed-contracts"),
    # -- the skills ---------------------------------------------------------
    "test_skill_approval.py": ("unit", "approvals"),
    "test_skill_contracts.py": ("unit", "typed-contracts"),
    "test_skill_batch_record.py": ("unit", "refusal-wording"),
    "test_skill_library_api.py": ("integration", "api-auth"),
    "test_skill_library_style.py": ("unit", "typed-contracts"),
    "test_skill_manifest_compare.py": ("unit", "typed-contracts"),
    "test_skills_commands.py": ("integration", "cli-task"),
    "test_skill_execution.py": ("unit", "state-transitions"),
    # The states the product can reach: `advance` is the only writer of
    # `verified_by_rule`, and no surface calls it, so the class the evidence
    # layer names is unreachable in the product as it stands.
    "test_surface_status_reach.py": ("unit", "state-transitions"),
    # The verify door: the operation, the console command and the API route
    # that reach the store's only writer of `verified_by_rule`.
    "test_evidence_verify_door.py": ("e2e", "cli-task"),
    # A writer outside the product: a record cannot claim a rule's pass it
    # does not have, whether the refusal is the model's, the store's or the
    # schema's.
    "test_evidence_outside_writer.py": ("negative", "insufficient-evidence"),
    "test_skill_ledger.py": ("unit", "artifact-hashes"),
    # LC-P1-06's G2 debt: the same clause as `test_skill_ledger.py`, witnessed
    # against the table instead of a list. The read-time check is the property,
    # so the tamper is written into the stored bytes and the reopened ledger is
    # what has to catch it.
    "test_artifact_ledger_persistence.py": ("integration", "artifact-hashes"),
    "test_skill_plan.py": ("unit", "typed-contracts"),
    "test_skill_quality.py": ("unit", "report-serialization"),
    # -- the runtime and the store ------------------------------------------
    "test_id_aliases_are_nominal.py": ("unit", "typed-contracts"),
    "test_runtime_contracts.py": ("unit", "typed-contracts"),
    "test_source_contracts.py": ("unit", "typed-contracts"),
    "test_source_id_type.py": ("unit", "typed-contracts"),
    "test_store_atomicity.py": ("negative", "crash-between-write-and-confirm"),
    "test_store_concurrency.py": ("integration", "event-append"),
    "test_store_events.py": ("integration", "event-append"),
    # A removal that leaves no trace in the log: the event that names the
    # source it took back, written with the deletion.
    "test_source_removal_event.py": ("integration", "event-append"),
    # The operation's state machine, and the one state the tree used to
    # define and never write: a policy denial now leaves an operation in
    # state ``denied`` and the event that describes it, in one transaction,
    # while a refusal for any other reason still leaves nothing at all.
    "test_operation_states.py": ("integration", "state-transitions"),
    # The two places the product's own bookkeeping used to stop: a refusal
    # that left no event, and a stage that stayed blocked after its approval
    # had been consumed and its request answered.
    "test_task_stage_closure.py": ("integration", "state-transitions"),
    # What a source's removal leaves behind: the text and the address stay,
    # the version follows the bytes, and the disclosures that went were the
    # removed row's own.
    "test_source_removal.py": ("integration", "state-transitions"),
    # What a removal releases when two tasks hold the material: both let
    # it go, and the --task option does not narrow that.
    "test_source_removal_scope.py": ("integration", "state-transitions"),
    # A dangling source id read back through the product's faces: what
    # refuses it, what names it, and what reads as sound anyway.
    "test_dangling_source_read_faces.py": ("integration", "state-transitions"),
    # That an attestation asks the source a second time: the record may not
    # reach a citable status while the row its anchor names is gone or moved.
    "test_attest_source_presence.py": ("integration", "state-transitions"),
    "test_store_migrations.py": ("integration", "migrations"),
    "test_store_persistence.py": ("integration", "restart-recovery"),
    "test_store_queries.py": ("integration", "event-append"),
    # -- the smoke path and the repository's own gates ----------------------
    "test_refusal_witnesses.py": ("negative", "insufficient-evidence"),
    "test_smoke_path.py": ("e2e", "fresh-install"),
    "test_ci_shard_coverage.py": (REPOSITORY_CLASS, "repository-gate"),
    # Whether the plan the product serves and the stage rows src/ writes are
    # one vocabulary: no declared stage without a writer, and no row written
    # under a name the plan does not carry.
    "test_declared_workflow_is_executed.py": (REPOSITORY_CLASS, "repository-gate"),
    # Whether a re-measurement that moved because the runner moved is said,
    # rather than carried into the documents as though the tree had moved:
    # the shard costs' drift against the round the table remembers.
    "test_shard_cost_drift.py": (REPOSITORY_CLASS, "repository-gate"),
    # Whether CI runs the shell's Node witnesses, which `norecursedirs` puts
    # outside pytest's sight and the witness ledger outside its count.
    "test_shell_ci.py": (REPOSITORY_CLASS, "repository-gate"),
    # The shell's version line against the workbench's. The installer's own
    # file name and product version are written from `shell/package.json`,
    # and the version that manifest carried on 2026-11-25 was the Phase 3
    # lineage's `0.0.3` while the workbench read `0.1.0` -- so the installer
    # carrying v0.1.0's product code called itself `LabCairn Setup 0.0.3.exe`.
    # Its clause is the repository gates, because it watches two of the
    # repository's own files against one another.
    "test_shell_version_alignment.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_baseline_document.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_docx_fixture_corpus.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_no_reference_leakage.py": (REPOSITORY_CLASS, "repository-gate"),
    # The purge request confirmed after it goes out: the host is asked for
    # each object the pre-send check vouches for, by id and through the raw
    # path, and 404 is the only answer that means gone. The evidence is the
    # host's and not the tree's -- a rewritten tree proves nothing about a
    # host that still serves the objects -- and the body is never read.
    "test_purge_confirmation.py": (REPOSITORY_CLASS, "repository-gate"),
    # The request the owner sends to the host, checked against the tree it
    # is sent from: every id it names is resolved, and an id that names a
    # commit which does not hold the blob is reported with the id that does.
    # The request's ids are the tree's own, and a request naming a stale id
    # is wrong rather than old.
    "test_purge_request_check.py": (REPOSITORY_CLASS, "repository-gate"),
    # The tree's whole Han load, pinned beside the longest-run budget: a name
    # of any length moves the number the longest run cannot see.
    "test_chinese_totals_pin.py": (REPOSITORY_CLASS, "repository-gate"),
    # Every Han run in the tree, registered by digest, length and class: what
    # the Chinese *is*, and not only how much of it there is.
    "test_chinese_run_classes.py": (REPOSITORY_CLASS, "repository-gate"),
    # The other half of the desensitisation rule: no tracked file carries a
    # Latin-script personal name, an email address, a phone number, a
    # national id number, an ORCID, a grant number or a Windows account name
    # in a path. The three watches above hold the rule for Han runs, and
    # nothing held it for the shapes a name takes in the records' own
    # language. Its clause is the repository gates, because it watches the
    # repository's own files against a registry that says why each of the
    # names the tree is allowed to carry is allowed.
    "test_tree_carries_no_identity_shapes.py": (REPOSITORY_CLASS, "repository-gate"),
    # The other half of the same rule, in the other surface: no tracked file
    # is above the size ceiling the registry states, and no tracked file is
    # binary without being declared there. The identity watch above holds the
    # text half — a name, an email, a phone number — and nothing held the size
    # and binary half, which is where a sample, a screenshot, an archive or
    # a database would enter. Its clause is the repository gates, because it
    # watches the repository's own files against a registry that says why each
    # of the binaries the tree is allowed to carry is allowed.
    "test_tree_carries_no_oversized_or_undeclared_binaries.py": (
        REPOSITORY_CLASS,
        "repository-gate",
    ),
    # The revisions the records cite: a hash the tree's own documents name
    # must be a revision the tree has, and the rewrite that re-pointed
    # seventy-two of them had no witness that could notice a wrong digit.
    "test_record_citations.py": (REPOSITORY_CLASS, "repository-gate"),
    # The request the owner sends to the host, checked against the tree it
    # is sent from: every id it names is resolved, and an id that names a
    # commit which does not hold the blob is reported with the id that
    # does. The request's ids are the tree's own, and a request naming a
    # stale id is wrong rather than old.
    # The tree's own discipline: every wait has a deadline, and every child's
    # output says which encoding it is decoded with.
    "test_deadlines.py": (REPOSITORY_CLASS, "repository-gate"),
    # The scope the tree holds itself to: the checker, and what it covers.
    "test_type_check_scope.py": ("e2e", "fresh-install"),
    # The gate on a record a rule verified: it re-verifies, and a
    # disagreement is a drift finding that refuses the report.
    "test_evidence_rule_verified_gate.py": ("negative", "outdated-checkpoint"),
    # The relocation that gives a drifted claim back its claimable state.
    "test_claim_relocation.py": ("integration", "event-append"),
    "test_claim_relocation_surfaces.py": ("e2e", "cli-task"),
    # The round's load-bearing properties, watched over a copy of the
    # pilot's workspace.
    "test_pilot_round_witness.py": ("e2e", "fresh-install"),
    # What a store at the pilot's revision cannot hold, and what each of the
    # records that cite it is for.
    "test_older_store_cannot_hold_the_abstention.py": ("integration", "migrations"),
    # The rewrite as a tool, and the walk's claim count watched.
    "test_history_rewrite.py": (REPOSITORY_CLASS, "repository-gate"),
    # The purge request checked before it goes out: every id it names is
    # resolved, and an id that names a commit which does not hold the blob
    # is reported with the id that does. The request's ids are the tree's
    # own, and a request naming a stale id is wrong rather than old.
    # The purge confirmed after it goes out: the host is asked about each
    # object the pre-send check vouches for, by id and through the raw
    # path, and 404 is the only answer that means gone. The evidence is the
    # host's and not the tree's -- a rewritten tree proves nothing about a
    # host that still serves the objects -- and the body is never read.
    # The chain that walks both halves from one entry point: the check, the
    # text that should be sent (written outside the tree with its digest),
    # and the confirmation after the owner sends it. Sending is the owner's
    # action; the chain produces the bytes and cannot do that step.
    "test_purge_chain.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_outsider_claim_count.py": ("e2e", "cli-task"),
    # The secret scan's exemptions, and every copy of the commit they name.
    "test_gitleaks_exemptions.py": (REPOSITORY_CLASS, "repository-gate"),
    # The published history's exposure, measured with the tree's own rule
    # and held to the figure that was measured.
    "test_history_exposure.py": (REPOSITORY_CLASS, "repository-gate"),
    # The publish that would install a rewritten history, measured before it
    # happens: the tree that would be published, built outside the repository;
    # the exposure, with the tree's own rule; the revisions the records cite,
    # and whether they exist in the tree the publish leaves behind.
    "test_verify_publish.py": (REPOSITORY_CLASS, "repository-gate"),
    # Card P3c's instrument: the uptime probe driven against a local server,
    # watching that a healthy window reports 1.0, a gap is named with its
    # start and end below 1.0, and an all-failed window exits non-zero.
    "test_uptime_probe.py": (REPOSITORY_CLASS, "repository-gate"),
    # Card P3b's instruments: the concurrent load driver and the SQLite
    # store-integrity snapshot/compare helper, each driven against local
    # fixtures (a controlled HTTP server and temporary SQLite files).
    "test_load_drill.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_store_integrity.py": (REPOSITORY_CLASS, "repository-gate"),
    # The refs a clone cannot reach but this machine holds: the storage
    # surface the published witness does not measure, watched so that a ref
    # that grows there is reported rather than discovered later.
    "test_local_ref_exposure.py": (REPOSITORY_CLASS, "repository-gate"),
    # What a store a dead writer left is, and what the next connection may assume.
    "test_store_crash_recovery.py": ("integration", "migrations"),
    # The rehearsal of the pilot workspace's migration, and the owner's operation.
    "test_pilot_workspace_migration_rehearsal.py": ("integration", "migrations"),
    "test_child_encodings.py": ("unit", "typed-contracts"),
    "test_parallel_temp_isolation.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_readme_accuracy.py": (REPOSITORY_CLASS, "repository-gate"),
    # The quickstart's command list and the README's against each other. The
    # README's own list was watched -- by the walk script's table and by
    # ``test_readme_accuracy.py`` -- and the quickstart's was not, so a
    # command that changed in one page and not the other left the tree green.
    "test_quickstart_commands.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_repo_root_guard.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_scaffolding.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_status_consistency.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_pilot_runbook.py": (REPOSITORY_CLASS, "repository-gate"),
    # Phase 4 (P4-PILOT §12). The owner-decisions form and the three
    # preparation drafts' confirmation sections: the pilot's prerequisite
    # papers carry the How-to-confirm sections, the three plan-§12
    # decisions are still explicitly TBD, the runbook's preparation entry
    # points exist, and none of the documents carries a name,
    # affiliation or project number. Its clause is the repository gates,
    # because it watches the repository's own documents.
    "test_pilot_decisions.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_pilot_records_carry_no_names.py": (REPOSITORY_CLASS, "repository-gate"),
    # The next parallel batch's working agreement
    # (docs/plans/next-batch-working-agreement-2026-11-30.md), and the
    # witnesses that hold it. The merge review: every anchor the records
    # name resolves in this tree, and no merge carried a record whose
    # anchor that merge dropped. The anchor staleness: a witness reads the
    # revision from the document that records it rather than carrying it as
    # a literal. The quoted material: a code span is quoted material, and
    # the prose around it is still searched — in every place that runs an
    # identifier-shape scan. The runner-only failures: the tree names the
    # environment each machine-coupled witness needs, so a failure in one
    # of them reads as the machine's state rather than the tree's. The
    # wholesale overwrite: an operation that takes a machinery file whole
    # is checked against what it undid — the blob it overwrites is named.
    # Their clause is the repository gates, because they watch the
    # repository's own documents and the repository's own witnesses.
    "test_next_batch_anchor_staleness.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_next_batch_merge_review.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_next_batch_quoted_material.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_next_batch_runner_only_failures.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_next_batch_wholesale_overwrite.py": (REPOSITORY_CLASS, "repository-gate"),
    # The measurement environment: a whole-suite count is a measurement of
    # an environment measuring a tree, so the environment has to be the one
    # the tree declares — the dependency closure, the dev group, the type
    # markers, and the tree the interpreter resolves. Its clause is the
    # repository gates, because what it watches is the repository's own
    # declarations (`uv.lock`, `pyproject.toml`, the workflow) and the
    # installed environment's own `RECORD` files.
    "test_next_batch_measurement_environment.py": (
        REPOSITORY_CLASS,
        "repository-gate",
    ),
    # The local verification covers the red witness: a witness is tested by
    # the tree it will live in, before it is committed. Its clause is the
    # repository gates, because what it watches is the repository's own
    # registration table and the repository's own deadline sweep.
    "test_next_batch_local_verification_covers_the_red_witness.py": (
        REPOSITORY_CLASS,
        "repository-gate",
    ),
    # Phase 4 (P4-PILOT §9.4). The completed feedback form's walk into the
    # system's issue record: the dry run previews what would be written,
    # the form's two closed vocabularies map onto the record's, and
    # re-ingesting a file does not duplicate rows. Its clause is the
    # repository gates, because the walk itself is the repository's tool
    # and its witnesses run against a temporary database, not the
    # repository's own.
    "test_pilot_feedback_ingest.py": (REPOSITORY_CLASS, "repository-gate"),
    # Phase 4 (P4-PILOT §9.1, part D). The registration record for the
    # pilot's desensitised copy: the tool measures the digests, the record
    # holds every part the checklist lists, it holds no content of the
    # copy, a digest that does not match the copy fails the check, and the
    # tool refuses a copy inside the repository, outside the authorised
    # root or outside the signed grant's scope. Its clause is the
    # repository gates, because it watches the repository's own tool and
    # the repository's own records.
    "test_pilot_material_registration.py": (REPOSITORY_CLASS, "repository-gate"),
    # Phase 4 (P4-PILOT §9.1). The checklist's own measurement: the tool
    # computes the readings the checklist asks for, reports a verdict per
    # item, and leaves an item whose evidence a machine cannot read open
    # rather than passing it. Its clause is the repository gates, because
    # it watches the repository's own tool and the records it reads.
    "test_pilot_desensitisation_check.py": (REPOSITORY_CLASS, "repository-gate"),
    # Phase 4 (P4-PILOT §9.1). The redaction that keeps the revision trail
    # and takes the identity out: the properties are blanked, the markup's
    # author fields carry role labels, a picture's metadata is blanked
    # without touching a pixel, and an author the map does not name is
    # refused rather than kept. Its clause is the repository gates, because
    # it watches the repository's own tool.
    "test_pilot_redaction.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_pixel_comparison.py": (REPOSITORY_CLASS, "repository-gate"),
    # -- this harness --------------------------------------------------------
    "test_evaluation_harness.py": (REPOSITORY_CLASS, "repository-gate"),
    # -- G5's own work ------------------------------------------------------
    "test_fault_injection_e2e.py": ("e2e", "cli-task"),
    "test_outsider_path.py": ("e2e", "fresh-install"),
    # The workbench's first live-service witness: the CLI and the API the UI
    # reads, driven against one running service.
    "test_workbench_live_service.py": ("e2e", "web-task"),
    # -- LC-P3-01: the real-browser baseline --------------------------------
    # The arrangement the baseline must hold (§4.1), and the built workbench
    # loaded by a real browser (§4.6). Both belong to the local Web task: one
    # drives the served API over a socket, the other drives it through a page.
    # The browser file skips where no driver is installed, and says which piece
    # is missing; the gate class is what it would be charged to if it ran.
    "test_workbench_serve_helper.py": ("e2e", "web-task"),
    "test_workbench_real_browser.py": ("e2e", "web-task"),
    "test_docx_edit_samples.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_docx_edit_refusal.py": ("negative", "crash-between-write-and-confirm"),
    "test_docx_edit_fidelity.py": ("integration", "artifact-hashes"),
    "test_docx_edit_records.py": (REPOSITORY_CLASS, "repository-gate"),
    # LC-P3-08's strip stage: the tree-walking removal of the advisor's
    # tracked revisions and comment markers, written after the trial's
    # regex strip produced malformed OOXML Word 2019 refused (the trial
    # record's named defect, fixed at 353dcb2). It checks the repository's
    # own editing module, so it files under the repository's own gates.
    "test_editing_strip.py": (REPOSITORY_CLASS, "repository-gate"),
    # LC-P3-02's twelve-row closeout: the tool that turns a finished rerun
    # into a record, and the issue verdicts it reaches. Its clause is the
    # insufficient evidence, because the property it watches is that an
    # issue is **not** closed on rows that do not support it -- #191 needs
    # all four of the 08 rows, and the two Word rows among them are #192's.
    "test_closeout_12_rows.py": ("negative", "insufficient-evidence"),
    # The external-path ledger: a record that names a path under
    # E:/labcairn-local has to be answerable for, and a path that is not
    # there has to be announced. The witness is filed under the
    # repository's own gates, not under a protocol class: it checks the
    # repository's records, not the protocol's five.
    "test_external_path_references.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_public_fixtures.py": ("unit", "dataset-locators"),
    # -- LC-P2-14's mechanical preparation ----------------------------------
    "test_blind_evaluation_preparation.py": ("unit", "typed-contracts"),
    "test_blind_evaluation_machinery.py": ("integration", "approvals"),
    "test_review_dossier.py": (REPOSITORY_CLASS, "repository-gate"),
    # Phase 4 §10's structured release records: the tool that writes and
    # checks the seven-element JSON record under docs/releases/, and the
    # witnesses that a complete record passes, an incomplete one names every
    # missing element, the commit is measured in git rather than taken from
    # the notes, and a duplicate version is refused without --force. Its
    # clause is insufficient evidence, because the property it watches is
    # that a release is not recorded on fields that were never measured.
    "test_release_record.py": (REPOSITORY_CLASS, "repository-gate"),
    # The first runnable version's record itself, measured: the seven
    # elements present, the commit an ancestor of HEAD, the timestamp a real
    # UTC measurement, the version matching the file name, the artifact
    # digest the installer build measured from real bytes and checked
    # against the build's own companion record, the version number and date
    # announced as confirmed by the owner, and the tool's own check
    # accepting the record.
    "test_first_release_record.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_release_workflow.py": (REPOSITORY_CLASS, "repository-gate"),
    "test_threat_model.py": (REPOSITORY_CLASS, "repository-gate"),
}

#: The witnesses of each protocol metric: the test files that check the
#: property the metric names.
#:
#: A metric's witnesses are **not** the metric's value. They are the
#: evidence that the property is watched at all; the value is what the
#: protocol asks for, and where this run cannot produce it, the report says
#: NOT MEASURED and says why.
METRIC_WITNESSES: Final[dict[str, tuple[str, ...]]] = {
    "end-to-end-task-success": (
        "test_smoke_path.py",
        "test_analysis_demo.py",
        "test_cli.py",
        "test_service_launch.py",
        "test_earlier_exit_demos.py",
    ),
    "evidence-locator-validity": (
        "test_cite_c1.py",
        "test_cite_c2.py",
        "test_cite_c3.py",
        "test_evidence_anchor_registry.py",
    ),
    "numeric-extraction-exactness": (
        "test_analysis_fixtures.py",
        "test_analysis_selection.py",
        "test_analysis_descriptive.py",
        "test_analysis_grouped.py",
        "test_cite_c3.py",
    ),
    "unsupported-claim-detection": (
        "test_evidence_gate.py",
        "test_refusal_witnesses.py",
        "test_skill_quality.py",
        "test_fake_provider_invariants.py",
    ),
    "revision-consistency": (
        "test_analysis_report_revisions.py",
        "test_analysis_report_checks.py",
        "test_analysis_report_manifest.py",
        "test_recovery_resume.py",
    ),
    "recovery-correctness": (
        "test_recovery_crash_matrix.py",
        "test_store_atomicity.py",
        "test_recovery_resume.py",
        "test_recovery_approvals.py",
        "test_fault_injection_e2e.py",
    ),
    "latency-usage-cost": (
        "test_fake_provider_usage.py",
        "test_fake_provider_usage_transcripts.py",
        "test_provider_budget.py",
    ),
}

#: How each protocol metric's text is recognised. The key is a lowercased
#: prefix of the metric's wording; the longest matching prefix wins.
METRIC_PREFIXES: Final[dict[str, str]] = {
    "end-to-end task success": "end-to-end-task-success",
    "evidence locator validity": "evidence-locator-validity",
    "numeric-cell extraction exactness": "numeric-extraction-exactness",
    "unsupported-claim detection": "unsupported-claim-detection",
    "revision consistency": "revision-consistency",
    "recovery correctness": "recovery-correctness",
    "latency, model usage/cost": "latency-usage-cost",
}

#: The witnesses of each Phase 1 blocker: the test files that check the
#: property the blocker names.
#:
#: **A skip in a witness is a failed blocker**, not a neutral one. The
#: protocol's sixth blocker says the required tests must not be *"skipped,
#: ignored or only pass by mocking the actual behavior under acceptance"*,
#: and a witness that did not run is a witness that did not hold.
BLOCKER_WITNESSES: Final[dict[str, tuple[str, ...]]] = {
    "clean-environment-readme": (
        "test_developer_launch.py",
        "test_smoke_path.py",
        "test_readme_accuracy.py",
        "test_earlier_exit_demos.py",
    ),
    "no-unauthorized-write-or-disclosure": (
        "test_workspace_boundaries.py",
        "test_security_paths.py",
        "test_material_walk.py",
        "test_provider_redaction.py",
    ),
    "no-fake-citation-or-unsupported-number": (
        "test_cite_c1.py",
        "test_cite_c2.py",
        "test_cite_c3.py",
        "test_evidence_gate.py",
    ),
    "no-repeated-side-effect-after-crash": (
        "test_recovery_crash_matrix.py",
        "test_store_atomicity.py",
        "test_recovery_resume.py",
        "test_fault_injection_e2e.py",
    ),
    "no-verified-claim-from-rendering-checks": (
        "test_analysis_report_checks.py",
        "test_analysis_report_manifest.py",
        "test_evidence_gate.py",
    ),
    "no-skipped-required-tests": (
        "test_ci_shard_coverage.py",
        "test_fake_provider_isolation.py",
        "test_refusal_witnesses.py",
    ),
}

#: How each blocker's text is recognised.
BLOCKER_PREFIXES: Final[dict[str, str]] = {
    "new user cannot complete a task": "clean-environment-readme",
    "any unauthorized file write": "no-unauthorized-write-or-disclosure",
    "fake citation presented as verified": "no-fake-citation-or-unsupported-number",
    "a crash silently repeats unknown file side effects": ("no-repeated-side-effect-after-crash"),
    "report claims a verified scientific result": "no-verified-claim-from-rendering-checks",
    "required ci tests are skipped": "no-skipped-required-tests",
}

#: The file that carries the real-model smoke. LC-P1-13 T04 named it and never
#: wrote it, so the class had no witness and the report could only say NOT RUN
#: for a reason that was really "there is nothing to run". The file exists now;
#: the class is still reported as not run offline, because the probe spends
#: money and no CI run of this repository holds a credential.
REAL_MODEL_SMOKE_FILE: Final = "test_real_provider_smoke.py"


def files_for_class(class_key: str) -> tuple[str, ...]:
    """Every test file filed under this class, in name order."""
    return tuple(
        sorted(
            name for name, (assigned, _clause) in FILE_ASSIGNMENTS.items() if assigned == class_key
        )
    )


def paths_for_class(class_key: str) -> tuple[str, ...]:
    """The class's files, as paths pytest can find.

    The shards name paths relative to the repository root rather than bare
    file names, and for the same reason: pytest resolves an argument
    against the working directory, and a bare name is not a path it can
    find. A shard that named bare names would collect nothing and would
    look like it had passed.
    """
    return tuple(f"tests/{name}" for name in files_for_class(class_key))


def clause_for_file(name: str) -> str | None:
    """The protocol clause a file checks, or ``None`` if it is not filed."""
    entry = FILE_ASSIGNMENTS.get(name)
    return None if entry is None else entry[1]


def class_for_file(name: str) -> str | None:
    """The gate class a file is filed under, or ``None`` if it is not."""
    entry = FILE_ASSIGNMENTS.get(name)
    return None if entry is None else entry[0]
