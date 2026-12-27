# 0013. In the intake review, no evidence means No

**Status:** Accepted

## Context

A review of a new agent is often a form that the team fills in about itself. Answers like "partly" or
"planned" are easy to give, and a total score can hide one missing control behind many good answers. This
kit assumes that the model can be hijacked ([ADR 0003](0003-assume-the-model-is-hijacked.md)), so the review
has to start there too.

## Decision

The [checklist](../../checklist/README.md) works like this:

- The tier depends on the worst that an attacker could do through the agent, not on how likely that is.
- An answer is Yes with evidence, or No. "Partly" and "not sure" are No.
- There is no score. A No leads to "Not approved", unless that question is marked as one that can follow
  during a limited trial.
- Someone outside the team decides.

The same rules apply to this kit's own agent: the
[worked example](../../checklist/worked-example.md) isn't approved.

## Alternatives considered

- **A score with a minimum.** Easy to compare, and common in supplier reviews. Rejected: a missing approval
  step can't be made up for by good documentation.
- **One list of questions for every agent.** Simpler. Rejected: a tool that only reads public pages would
  need the same evidence as one that deletes records, and people would start to skip the review.

## Consequences

- **Accepted downside: many first reviews end in "Not approved".** The result lists what is missing.
- **Accepted downside: which questions can follow is a judgement.** An organisation may need to change it.
- **Accepted downside: CI can only check the form.** It checks that the example's decision follows from its
  answers and that the tests it names exist, not that the evidence is good enough.
