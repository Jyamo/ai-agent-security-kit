# Security policy

## Report a problem

[Report it privately](https://github.com/Jyamo/ai-agent-security-kit/security/advisories/new) (**Security →
Report a vulnerability** in this repository). The report stays private. Please don't open a public issue, and
don't include real secrets or personal data.

Describe what you did, what happened and what you expected. A failing test is the most useful report.

This is a reference kept by one person, so there is no promised response time. Only the latest version of
`main` gets fixes.

## What counts

- A way past a control that the [threat model](docs/threat-model.md) marks "Implemented and tested".
- A way to weaken the CI checks without a job turning red.
- A way for the [real-model evaluation](docs/testing-limits.md) to leak its key or pass its spending cap.

## What doesn't count

- **Flaws in [`targets/vulnerable`](targets/vulnerable/README.md).** It is insecure on purpose, so that the
  tests can prove that each attack works. Never deploy it.
- Anything that the threat model already lists as a residual risk or as out of scope. An idea for reducing one
  is welcome as an ordinary issue.
- A model that follows an attacker's instructions. The kit assumes that this happens. What matters is what the
  model can then do.
