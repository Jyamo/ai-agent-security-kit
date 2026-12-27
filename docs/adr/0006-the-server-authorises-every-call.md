# 0006. The server authorises every call, down to the record

**Status:** Accepted

## Context

The agent may be hijacked ([0003](0003-assume-the-model-is-hijacked.md)), and a caller can skip the
agent and talk to the server directly. So nothing that the host or the model does can replace a
check in the server.

A valid token with the right scope isn't enough either. "May read tickets" doesn't say *whose*
tickets, and several companies share this support desk.

## Decision

In [`app.py`](../../src/agentkit/server/app.py):

- **Scope.** A tool can't be offered without naming the scope it needs, and the check runs before
  the tool does.
- **Record.** Tools reach tickets only through one function, which returns the tickets of the
  caller's own company. Someone else's ticket gives the same answer as one that doesn't exist.
- **Recipient.** Messages go only to people who have a ticket with the caller's company. Replying to
  a customer therefore needs no approval.
- **File.** A document's name is looked up in a list of the folder's files. It is never used to
  build a path, so there is no path to clean up.
- **Arguments.** Types are strict and lengths are limited. The SDK would otherwise read `true` as
  ticket 1. It ignores arguments that a tool doesn't have, so those never reach the tool.
- **Tools.** Only what the job needs is offered. Refunds aren't. Deletion also needs a second person
  ([0008](0008-a-second-person-approves-outside-the-agent.md)).

## Alternatives considered

- **One scope for the whole server.** The SDK supports it directly. Rejected: a read-only token
  could then send messages.
- **Let the host enforce it.** Less code in the server. Rejected: a caller can skip the host.
- **Clean the path and check the result.** Common. Rejected: encodings and links make it easy to
  get wrong.

## Consequences

- The server stops these attacks even when the host allows everything. The tests run it with the
  vulnerable host on purpose.
- **Accepted downside: an attacker who files a ticket becomes someone the agent may write to.** The
  recipient check can't stop data from going to them. The host's policy does
  ([0010](0010-untrusted-content-cannot-choose-a-target.md)).
- **Accepted downside: help documents are shared by all companies.** Nothing company-specific may be
  put there.
