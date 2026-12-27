# 0007. Prove each control by removing it

**Status:** Accepted

## Context

A passing test shows that an attack failed. It doesn't show *why*. The attack may have been stopped
by something else, and the control that gets the credit may do nothing.

## Decision

- [`tests/removals.yaml`](../../tests/removals.yaml) lists an edit that takes out each control, and
  the test that must notice.
- The `control-removal` job applies each edit to a throwaway copy. It fails if the test still passes,
  if the edit no longer applies, or if the test crashes instead of failing on its assertion.
- A row for the agent or its server in the [threat model](../threat-model.md) can't say "Implemented
  and tested" without at least one removal that names the same test.

## Alternatives considered

- **Remove controls by hand, once, in a pull request.** Nothing to maintain. Rejected: it proves the
  control on one day, and later changes can undo that unnoticed.
- **A mutation-testing tool.** It makes many small edits by itself. Rejected for now: most of its
  findings don't concern a control, and it is slow.

## Consequences

- The proof is repeated on every change.
- **Accepted downside: the edits are tied to the exact code.** Changing a control means updating its
  removal too.
- **Accepted downside: it proves only the removals on the list.** A control can still be wrong in a
  way that nobody wrote down.
