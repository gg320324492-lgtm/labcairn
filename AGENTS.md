# AGENTS.md — the five rules

**The owner's request of 2026-12-10 (the `template one` card), with rule 5
added on 2026-12-11: the five rules below apply to every agent working in
this repository.** `CLAUDE.md` remains the fuller instruction; where a
decision is unclear, these five come first.

1. **Think when the task needs it.** Reason as far as the work requires and
   no further: a mechanical edit does not need a plan, and a risky one does.
2. **Look at the site before writing.** Read the code, the tests and the
   record first; never write against an assumption about what a file holds.
3. **Converge in one pass.** Gather everything the change touches, then make
   one coherent change; leave no half-fix that a second pass must undo.
4. **Verify with tools, not with guesses.** Run the check or the measurement
   and read its status; a claim about behaviour without a witness is a guess.
5. **Do not overthink.** Reasoning is a tool, not a deliverable. When the
   task and its inputs are clear, start producing — the first line, table,
   test or file early — and refine from what exists. Exploration has a
   stopping rule: once the task, its inputs and its output are known, stop
   reading and write. An agent that has produced nothing is
   indistinguishable from one that has not started.
