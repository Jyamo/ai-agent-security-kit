# 0011. The model isn't told why a call was refused; approvers are

**Status:** Accepted

## Context

A clear error message helps a model correct itself. It helps a hijacked model just as much: "only to
people who have a ticket with your company" tells it what to try next. Error texts can also carry
data, or an instruction from a malicious server.

An approver is a person who has to act on the answer. "Refused" alone doesn't tell them whether to
ask a colleague, wait for a new request, or do nothing.

## Decision

The reason is always written to the audit log ([0009](0009-audit-before-acting-and-redact-by-default.md)).
Who else gets it depends on who asks:

| Who | What they get |
|---|---|
| The model | `refused`, for every call that didn't work, whether the host or the server refused it |
| Anyone who calls a tool on the server | `refused`, because a caller can skip the host. This includes malformed calls, which the MCP SDK would otherwise explain |
| An approver, at the address for approvers | The reason: `you can't approve your own request`, `already decided`, `expired` or `no such request` |
| Anyone else with a token for that address | `refused`. That is someone without the scope for approving, or the application that asked for the approval: the agent |

- An approver is someone with a token for that address and the scope `approvals:grant`
  ([0008](0008-a-second-person-approves-outside-the-agent.md)).
- A request from another company gives `no such request`, exactly like one that doesn't exist.
- To be able to say `expired` or `already decided`, the server remembers a request for an hour after
  it expires. A remembered request can't be approved or used.
- In the code, a reason is only shown if it is raised as `RefusedApprover`, and only the approval app
  shows it. Any other refusal is generic.

## Alternatives considered

- **Explain harmless errors to the model**, such as a missing document. More helpful. Rejected:
  someone has to decide for each message whether it is harmless, and the difference between two
  answers is itself a clue.
- **Give approvers the generic answer too.** One rule for everyone. Rejected: approvers are people at
  an address that the agent's token doesn't open, so hiding the reason costs them time and stops no
  attack.
- **Add a reference number to the generic answer.** Makes support easier. Rejected for now: the caller
  and the time are enough to find the entry.

## Consequences

- **Accepted downside: the model corrects its own mistakes less often.** It can't tell a typing error
  from a ban, so more tasks end without a result.
- **Accepted downside: users of the agent have to ask** someone who can read the log.
- **Accepted downside: a stolen approver login also gets the reasons.** It could approve requests
  anyway, which is worse.
- A model can still find out *what* is refused by trying. The budget limits how often.
