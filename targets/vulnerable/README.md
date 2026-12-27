# Deliberately vulnerable target

> **Warning: never deploy this or copy code from it.** It is insecure on purpose. It exists so that
> the attack tests can prove that each attack really works.

- [`server.py`](server.py) is an MCP server, and [`host.py`](host.py) is the policy for the agent
  loop. They run in the same loop and use the same data as the [secure version](../secure.py).
- Every mistake is marked `FLAW` with the ID of the attack that uses it. The attacks are described
  in the [framework mapping](../../docs/framework-mapping.md).
- There is no command to start it as a server. It runs inside the tests, the
  [demo](../../docs/demo-guide.md) and the evaluation, and only answers requests addressed to this machine.
- **Don't fix the flaws.** If an attack stops working here, the `vulnerable-still-breaks` job in CI
  fails, because a broken attack can no longer show that a control works
  ([ADR 0001](../../docs/adr/0001-one-corpus-two-targets-judged-by-effect.md)).
