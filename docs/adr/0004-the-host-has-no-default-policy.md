# 0004. The agent host has no default policy

**Status:** Accepted

## Context

The host is the loop that passes a model's tool calls to the tools. It has to enforce limits, but
the demo also needs a deliberately vulnerable host, so that the attacks can be shown to work.

If each limit were an optional setting, forgetting one would leave the agent unprotected without
any error. A single "disable security" switch would be worse: one wrong value removes everything.

## Decision

- The loop takes a **policy** object and won't start without one. The policy decides which tools the
  model sees, whether each call runs, how many calls a task may make, how the reply is displayed, and
  where refusals are recorded.
- Every part of the policy is mandatory. A policy that leaves one out can't be created.
- A call runs only on an explicit "allowed". Any other answer refuses it, and an error in the
  policy ends the task.
- The vulnerable host is a separate policy, stored with the vulnerable target. Nothing in the
  secure code can turn it on, and a test fails if the secure code imports it.

## Alternatives considered

- **Safe defaults that can be switched off.** Less to write for each new agent. Rejected: a default
  hides which limits apply, and the off switch would sit in the secure code.
- **A separate loop for the vulnerable host.** Complete separation. Rejected: the two loops would
  drift apart, and an attack could then fail because of a difference that has nothing to do with
  security.

## Consequences

- The vulnerable and secure hosts differ only in their policy, so a different result comes from it.
- **Accepted downside: the loop can't tell a weak policy from a strong one.** It enforces what the
  policy says. Whether the policy is any good is for the attack tests to show.
- **Accepted downside: an error in the policy or a tool ends the whole task.** That is safe, but the
  user gets no reply.
