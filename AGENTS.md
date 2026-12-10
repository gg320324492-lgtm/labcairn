# AGENTS.md — the four rules

**The owner's request of 2026-12-10 (the `template one` card): the four rules
below apply to every agent working in this repository.** `CLAUDE.md` remains
the fuller instruction; where a decision is unclear, these four come first.

1. **Think when the task needs it.** Reason as far as the work requires and
   no further: a mechanical edit does not need a plan, and a risky one does.
2. **Look at the site before writing.** Read the code, the tests and the
   record first; never write against an assumption about what a file holds.
3. **Converge in one pass.** Gather everything the change touches, then make
   one coherent change; leave no half-fix that a second pass must undo.
4. **Verify with tools, not with guesses.** Run the check or the measurement
   and read its status; a claim about behaviour without a witness is a guess.
