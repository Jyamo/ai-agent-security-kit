# CISO brief

**An AI agent that reads text from outsiders can be taken over by that text. So its limits have to sit outside
the model.**

## The problem

Agents read tickets, documents and web pages, and act with someone's access. Anyone who can write such a text
can try to give the agent orders. Filters and careful instructions make this less likely, but they can't rule
it out. This kit assumes that the attacker has already won over the model, and asks what they can still do.

## The controls that matter most

| Control | What it prevents |
|---|---|
| The server checks every call against the user's own rights | The agent reaches data that its user may not see |
| Outside text can't choose which record is used or who gets a message | Customer data is sent to an attacker |
| A second person approves deletions, in a separate application | A hijacked agent destroys data, or approves itself |
| Only reviewed tool definitions are used | A supplier changes a tool after it was approved |
| Every call is recorded before it runs, without personal data | Actions leave no trace, or the log becomes a leak |

## What is shown

35 variants of 15 known attacks succeed against a careless version of a support agent and fail against the
careful one. On every change, the controls are taken out one at a time, and a test has to notice.
[The threat model](threat-model.md) lists the evidence for each threat.

## What isn't shown

- **How often a real model is fooled.** That evaluation is built but hasn't been run
  ([testing limits](testing-limits.md)).
- **Safety from new kinds of attacks.** Only the listed ones are tested.
- **Honest answers.** A hijacked agent can still send a misleading reply to the right person.
- **Readiness for use.** The surroundings are simulated. The kit's own review of its demo agent ends in
  ["Not approved"](../checklist/worked-example.md).

## Decisions for your organisation

1. **Who owns each agent**, and who keeps the list of them?
2. **Which actions always need a second person?** Start with those that can't be undone.
3. **Who may accept a risk** that a review has turned down?
4. **Who can switch an agent off**, and when was that last practised?

The [intake checklist](../checklist/README.md) turns these into a review with evidence, before an agent goes
into use.
