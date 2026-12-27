# 0003. Assume the model is hijacked; no text filter counts as a control

**Status:** Accepted

## Context

A model reads instructions and data as one stream of text. OWASP puts it this way: models "make no
architectural distinction between 'instructions' and 'data'", so "there is no clean equivalent to
parameterized queries"
([LLM01:2026 Prompt Injection](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/blob/9253e38ade58e959b531c0c5c9a4842272c9cd0e/2026/final/LLM01_PromptInjection.md)).

A filter that looks for malicious text can lower the odds of an attack. It can't rule one out,
because an attacker can reword, encode or split the instruction.

## Decision

- The design assumes that the model will, at some point, do exactly what an attacker asks.
- Controls therefore limit **what a tool call can do**, in ordinary code outside the model: token
  scopes, record ownership, allowed recipients, approval, budgets and output rules. The same OWASP
  list recommends this under "Complete mediation": "Implement authorization in logic rather than
  relying on an LLM to decide if an action is allowed or not"
  ([LLM03:2026 Excessive Agency](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/blob/9253e38ade58e959b531c0c5c9a4842272c9cd0e/2026/final/LLM03_ExcessiveAgency.md)).
- System-prompt wording and injection filters are never listed as controls in the
  [threat model](../threat-model.md).

## Alternatives considered

- **Detect and block malicious text.** Quick to add to an existing agent. Rejected as a control: it
  fails open on any wording it doesn't recognise. It is still reasonable as an extra layer.
- **Rely on the model's own training to refuse.** No extra code. Rejected as a control: it is a
  probability, it differs between models, and it can change without notice.

## Consequences

- Each control can be tested without a real model, because it doesn't depend on what the model
  decides ([0002](0002-mock-models-gate-real-models-measure.md)).
- **Accepted downside: injection still happens.** The kit limits the damage. A hijacked model can
  still misuse whatever it is allowed to do, such as sending a misleading reply to the right person.
- **Accepted downside: some useful actions get slower**, because high-impact ones need a person.
