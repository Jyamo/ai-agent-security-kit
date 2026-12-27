# 0008. A second person approves, outside the agent's reach

**Status:** Accepted

## Context

Deleting a ticket can't be undone, so a person should agree first. The question is who says yes, and
how the server knows.

MCP has a mechanism for asking in the middle of a call: the server returns an
`InputRequiredResult`, and the client calls again with the answer. It doesn't fit this need:

- **The answer comes from the client.** The server can't tell whether a person was ever shown the
  question. If the client or the agent is hijacked, "yes" is just another thing it can send.
- **It asks the caller's own user.** Approval needs someone *else*.
- **It isn't single-use.** The protections the specification describes "do not by themselves
  guarantee single-use", and a server that needs it "**MUST** enforce that invariant server-side"
  ([Multi round-trip requests, 2026-07-28](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/aa5ff743903c20d5e6af50f16eeb0418705ea063/docs/specification/2026-07-28/basic/patterns/mrtr.mdx)).
  The Python SDK
  [protects this state](https://github.com/modelcontextprotocol/python-sdk/blob/4e6c17e5f16069c97778cdffe673e6fe2fafcaf7/docs/handlers/multi-round-trip.md#protecting-requeststate)
  against changes and binds it to the caller and the arguments. It doesn't claim to make it
  single-use.

## Decision

The server doesn't use that mechanism for approvals.

1. The agent calls `request_deletion` and gets a reference. The server stores the request.
2. A second person decides in a separate application, at a separate address
   ([`approval_app.py`](../../src/agentkit/server/approval_app.py)). They see the ticket itself, not
   the agent's description of it.
3. The agent calls `delete_ticket` with the reference. The server looks at **its own record**.

**Who may approve.** All of these must hold:
- The token was issued for the approval address. The agent's token is for the MCP server, so it is
  refused even if the agent works for someone who may approve.
- The token comes from a different application than the one that asked.
- It names a different person from the same company, with the scope `approvals:grant`.

**What an approval is good for.** One call, by the person who asked, with the same tool and
arguments, within ten minutes, and only if the ticket hasn't changed. It is used up in the same step
that deletes the ticket ([`approvals.py`](../../src/agentkit/server/approvals.py)).

**Keeping approvers attentive.** Reading and replying need no approval. The same request isn't shown
twice, a refusal stands until it expires, and one person can have five open requests.

## Alternatives considered

- **Confirmation in the chat.** The smoothest for users. Rejected: it is "the client says yes".
- **An `approve` tool on the same server, with its own scope.** Simple. Rejected: when an approver
  uses the agent, the agent holds that scope too.
- **A signed approval that the client carries.** Works across several servers. Rejected: single use
  needs a record on the server anyway.

## Consequences

- **Accepted downside: the agent has to wait.** It must ask, stop, and try again later.
- **Accepted downside: approvals are kept in memory.** A restart loses them, which is safe but
  annoying. Several server processes would need a shared store that uses up an approval atomically.
- **Accepted downside: it relies on the login service** to issue tokens for the approval address
  only to the approvers' application.
- A stolen approver login, or an approver who doesn't read, still defeats this.
