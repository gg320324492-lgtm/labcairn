"""One suggestion request's account, in the layer's own model.

**Why this is a module of its own.** The API's wire models import this shape,
and the suggestion loop imports it too. Keeping it beside the loop made the
wire import the loop's provider and store stack; the shape is only a
``Result`` with counts and ids, so it lives where both sides can reach it
without importing the loop.
"""

from __future__ import annotations

from labcairn.application.models import Result

__all__ = ["SuggestionRequestEntry"]


class SuggestionRequestEntry(Result):
    """One opinion's request, as the run recorded it.

    **The boundary holds on the way back too.** An entry names the opinion,
    the model that answered, what happened, how long it took and what it
    cost — and never what was said. The request text and the model's
    answer are not here; the request is not here either, only the
    identifiers and the counts.

    ``approval_spent`` says whether an approval was consumed for this
    opinion's request, and ``approval_id`` names the one that was, when the
    run recorded it. **The two are different facts and neither is inferred
    from the other**: a run written before the approval id was recorded
    still says whether an approval was spent, and a run that spent one
    names it.

    **This is the layer's own model, and the service serves it as it is.**
    It is not a dataclass beside a twin: a second spelling of one
    request's account is a spelling that drifts.
    """

    feedback_id: str
    #: The model that answered — the run's primary or its substitute.
    source: str
    #: What happened to this opinion. The closed vocabulary the run writes.
    outcome: str
    attempts: int
    elapsed_s: float
    #: The request's token figure — what the budget counted for it. **The
    #: name is the row's and the wire's, and it is the request's total**, not
    #: only the estimated part of it: a request that reported its usage was
    #: measured, and a row that said "0" for it would under-report what the
    #: provider spent. :attr:`tokens_measured` says which it was.
    tokens_estimated: int
    #: The part of :attr:`tokens_estimated` the provider reported. Zero means
    #: the provider reported nothing for this request, and the whole figure
    #: is the fallback estimate.
    tokens_measured: int
    #: A class name, never prose: the refusal's reason or the failure's kind.
    detail: str
    retryable: bool | None
    #: The remedy the failure's classification names — ``retry``, ``settings``
    #: or ``none``, the provider layer's ``UserAction`` values as class names,
    #: never prose. ``None`` when the run answered, or when the record predates
    #: the field: whether a failure can be retried says what happened, and this
    #: says what a reader can do about it, so neither is inferred from the
    #: other.
    user_action: str | None = None
    #: The approval this request spent, when the run recorded which.
    approval_id: str | None
    #: Whether an approval was consumed for this opinion's request.
    approval_spent: bool
