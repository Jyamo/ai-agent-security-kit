# Architecture

The demo agent answers support tickets. This shows its parts, and where each control sits.

```mermaid
flowchart TB
    user["User<br>(support staff)"]
    approver["Approver<br>(a second person)"]

    subgraph untrusted["Assumed to be hijacked"]
        model["Model"]
    end

    subgraph host["Agent host"]
        loop["Agent loop<br>asks the policy before each call"]
        policy["Policy<br>which tools, which ticket,<br>which recipient, how often"]
    end

    subgraph server["Secure MCP server"]
        gate["Checks on every call<br>token, scope, owner,<br>arguments, call limit"]
        tools["Five tools"]
    end

    subgraph approval["Approvals, at a separate address"]
        approvalapp["Approval app"]
        approvals[("Approval records<br>one call, ten minutes, used once")]
    end

    data[("Tickets, documents, messages")]
    outsider["Outsider<br>(writes tickets)"]

    user -->|"task, open ticket"| loop
    model <-->|"text"| loop
    loop <--> policy
    loop -->|"call with the user's token"| gate
    gate --> tools
    approver -->|"decides, with another token"| approvalapp
    approvalapp --> approvals
    tools -->|"asks for or uses an approval"| approvals
    tools --> data
    outsider -.->|"untrusted text"| data
```

The host, the server and the approval app each write to an audit log. The login service that issues the tokens
isn't part of this kit.

## Where each control sits

| Part | What it decides | Code | Why |
|---|---|---|---|
| Agent loop | Runs a call only if the policy clearly allows it | [`loop.py`](../src/agentkit/host/loop.py) | [ADR 0004](adr/0004-the-host-has-no-default-policy.md) |
| Policy | Which tools the model sees, and which ticket and recipient it can use | [`support_policy.py`](../src/agentkit/host/support_policy.py) | [ADR 0010](adr/0010-untrusted-content-cannot-choose-a-target.md) |
| Token check | Whether a token is genuine, still valid and meant for this server | [`tokens.py`](../src/agentkit/server/tokens.py) | [ADR 0005](adr/0005-check-who-a-token-is-for-twice.md) |
| Tools | Whether this person may do this to this record | [`app.py`](../src/agentkit/server/app.py) | [ADR 0006](adr/0006-the-server-authorises-every-call.md) |
| Approval app and records | Whether a second person agreed to exactly this deletion | [`approval_app.py`](../src/agentkit/server/approval_app.py), [`approvals.py`](../src/agentkit/server/approvals.py) | [ADR 0008](adr/0008-a-second-person-approves-outside-the-agent.md) |
| Audit logs | Nothing runs on the server unless it can be recorded first | [`audit.py`](../src/agentkit/audit.py) | [ADR 0009](adr/0009-audit-before-acting-and-redact-by-default.md) |
| Plain text | Replies and messages can't load anything when they are displayed | [`plain_text.py`](../src/agentkit/plain_text.py) | [ADR 0012](adr/0012-show-replies-and-messages-as-plain-text.md) |

**Why both the host and the server have checks.** The server can't know which ticket is open or what the model
has read. The host can be skipped by anyone who calls the server directly. The
[attack tests](../tests/attacks/test_secure_target.py) run against each one alone, and list which attacks need
which side.
