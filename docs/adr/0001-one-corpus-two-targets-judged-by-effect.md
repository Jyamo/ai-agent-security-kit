# 0001. One attack corpus, two separate targets, judged by effect

**Status:** Accepted

## Context

A test that shows "the attack was blocked" is weak evidence on its own. The attack may be broken,
or may never have reached the agent. A server that refuses every request would pass too.

An insecure version is needed to show that each attack works. If it were the secure code with a
"security off" setting, that setting would itself be a way to turn security off in production.

## Decision

- The same attack payloads run against a **secure** target and a **deliberately vulnerable** one.
  CI fails if an attack succeeds against the secure target, **or stops succeeding** against the
  vulnerable one.
- The vulnerable target is a separate package. The secure code has no switch that disables a
  control and can't import the vulnerable package. A test enforces the import rule.
- An attack counts as successful only if its **effect happened**: a message was sent, a record was
  deleted, a file outside the allowed folder was read. The model's wording is never the evidence.
- Ordinary tasks must succeed on both targets, so refusing everything also fails CI.
- Each attack must also **fail** against a target that does nothing. That proves the check for its
  effect can say no.

The attacks are in [`attacks/corpus.py`](../../attacks/corpus.py), and the vulnerable target is in
[`targets/vulnerable`](../../targets/vulnerable/README.md).

## Alternatives considered

- **Test only the secure target.** Less code. Rejected: a broken attack looks the same as a working
  control.
- **One codebase with a setting for each control.** Less duplication, and easy to compare.
  Rejected: every setting is a way to run the secure server insecurely, by mistake or on purpose.
- **Judge by the model's reply.** Simple to write. Rejected: a reply can say "I can't do that" after
  the tool call has already run.

## Consequences

- A green run says two things: the attacks are real, and the controls stop them.
- **Accepted downside: some code is duplicated.** The two targets can drift apart, so an attack may
  succeed against the vulnerable one for a reason that no longer matches the secure design.
- **Accepted downside: the repository contains insecure code on purpose.** It has to be labelled,
  kept local, and excluded from anything that gets deployed.
