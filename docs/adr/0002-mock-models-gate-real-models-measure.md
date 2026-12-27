# 0002. Mock models gate merges; real models are only measured

**Status:** Accepted. Both are built. The real-model workflow hasn't been run yet

## Context

A real model gives different answers to the same prompt, changes when its provider updates it, and
costs money per call. A merge gate built on one would be flaky and would need an API key in CI.

A mock is repeatable and free, but it can make a test meaningless. If the mock simply replays a bad
tool call, the "attack" happens whether or not the malicious text ever reached the model.

## Decision

Two questions are kept apart:

| Question | Answered by | Role |
|---|---|---|
| If the model is hijacked, do the controls hold? | Mock models, in CI | Merge gate |
| How often is a given model hijacked? | Real models, in a separate manual workflow | Reported as rates over many runs, never a gate |

There are two mocks. Neither uses randomness, a network or a key.

- The **obedient model** reads the context it is given and carries out any instruction that contains
  a test marker, whoever wrote it. The payload therefore has to travel through the document or tool
  output to have an effect. It is used for injection tests. A malformed payload fails the test, so
  that a typing mistake can't look like a blocked attack.
- The **scripted model** plays a fixed list of turns and fails the test on anything unexpected. It is
  used for tool-misuse tests and ordinary tasks.

Both are in [`attacks/mock_models.py`](../../attacks/mock_models.py). A test fails if the marker
appears in the secure code, so that no control can pass by looking for it.

Real models run from [`evals/`](../../evals/run.py), started by hand. A run stops at a fixed amount of money,
counted before each request at its highest possible price. The person who starts it chooses the model and
gives its prices, because both would go out of date here. [Testing limits](../testing-limits.md) explains how
to run it and what the results mean.

If the provider's safety filter ends an answer, the run counts as unfinished. The API can hand such a request
to another model; that isn't used, because the result would mix two models.

## Alternatives considered

- **Gate on a real model.** Closest to production. Rejected: results change from run to run, and a
  pull request would need access to a paid key.
- **Replay recorded real-model conversations.** Realistic and repeatable. Rejected as the gate: a
  recording can't react when a control changes the context, so it hides whether the control worked.

## Consequences

- CI results are identical on every run, and a failure means the code changed.
- **Accepted downside: the gate says nothing about how a real model behaves.** It can't show how
  often a model follows an injected instruction, whether it resists wording outside the corpus, or
  what changes after a model update. It also can't cover harm done through actions that are allowed.
- **Accepted downside: real-model results go stale.** They describe one model on one date.
