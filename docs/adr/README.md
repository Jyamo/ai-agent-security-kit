# Architecture decision records

Short records of the decisions that shape this kit: what was decided, what else was considered,
and the downside accepted.

| # | Decision | Status |
|---|---|---|
| [0001](0001-one-corpus-two-targets-judged-by-effect.md) | Run one attack corpus against two separate targets, and judge by effect | Accepted |
| [0002](0002-mock-models-gate-real-models-measure.md) | Mock models gate merges; real models are only measured | Accepted, no real-model run yet |
| [0003](0003-assume-the-model-is-hijacked.md) | Assume the model is hijacked; no text filter counts as a control | Accepted |
| [0004](0004-the-host-has-no-default-policy.md) | The agent host has no default policy | Accepted |
| [0005](0005-check-who-a-token-is-for-twice.md) | Check who a token was issued for, twice | Accepted |
| [0006](0006-the-server-authorises-every-call.md) | The server authorises every call, down to the record | Accepted |
| [0007](0007-prove-controls-by-removing-them.md) | Prove each control by removing it | Accepted |
| [0008](0008-a-second-person-approves-outside-the-agent.md) | A second person approves, outside the agent's reach | Accepted |
| [0009](0009-audit-before-acting-and-redact-by-default.md) | Write the audit entry before acting, and redact by default | Accepted |
| [0010](0010-untrusted-content-cannot-choose-a-target.md) | Untrusted content can't choose a target | Accepted |
| [0011](0011-who-is-told-why-a-call-was-refused.md) | The model isn't told why a call was refused; approvers are | Accepted |
| [0012](0012-show-replies-and-messages-as-plain-text.md) | Show replies and messages as plain text | Accepted |
| [0013](0013-no-evidence-means-no.md) | In the intake review, no evidence means No | Accepted |

Related: [threat model](../threat-model.md).
