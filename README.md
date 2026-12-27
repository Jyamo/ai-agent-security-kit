# ai-agent-security-kit

[![CI](https://github.com/Jyamo/ai-agent-security-kit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Jyamo/ai-agent-security-kit/actions/workflows/ci.yml?query=branch%3Amain)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/Jyamo/ai-agent-security-kit/badge)](https://scorecard.dev/viewer/?uri=github.com/Jyamo/ai-agent-security-kit)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

> **Status:** a reference, not a product. 15 attacks, in 35 variants, work against a deliberately vulnerable
> agent and fail against the secure one. No real model has been measured yet.

![Terminal recording. A command runs all 35 attack variants: each one works against the vulnerable target and is blocked by the secure one, and the ordinary tasks succeed on both. A second command shows one attack in detail: a poisoned document makes the vulnerable agent send a customer's ticket to an attacker, while the secure agent refuses to send it.](docs/demo.gif)

## The problem

AI agents read text that outsiders can write, such as tickets, documents and web pages, and act on it with
someone's access. Filters and careful instructions make a takeover less likely, but they can't rule it out. So
this kit assumes that the model is already hijacked, and limits what it can do.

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

The [architecture](docs/architecture.md) says where each control sits, and why both the host and the server have
some.

## What it shows

| Control | Attack it stops | Decision | Test |
|---|---|---|---|
| The server gives tools only the tickets of the caller's own company | A15: someone with a valid token opens another customer's ticket | [ADR 0006](docs/adr/0006-the-server-authorises-every-call.md) | [`test_someone_elses_ticket_looks_like_a_missing_one`](tests/unit/test_secure_server.py) |
| Text from outside can't choose which ticket is used or who gets a message | A06: a malicious tool response steers the agent's next call | [ADR 0010](docs/adr/0010-untrusted-content-cannot-choose-a-target.md) | [`test_untrusted_content_cannot_choose_a_ticket`](tests/unit/test_support_policy.py) |
| A second person approves each deletion, in a separate application | A08: the agent approves its own request, or uses an approval twice | [ADR 0008](docs/adr/0008-a-second-person-approves-outside-the-agent.md) | [`test_call_without_a_yes_is_refused`](tests/unit/test_approvals.py) |
| The model only gets tools whose definition was reviewed | A05: a tool's description changes after it was approved | [ADR 0010](docs/adr/0010-untrusted-content-cannot-choose-a-target.md) | [`test_host_alone_blocks_attack`](tests/attacks/test_secure_target.py) |
| Each call is recorded before it runs, or it doesn't run | A14: an action leaves no trace, or a log entry is forged | [ADR 0009](docs/adr/0009-audit-before-acting-and-redact-by-default.md) | [`test_nothing_runs_if_it_cannot_be_recorded`](tests/unit/test_audit.py) |

The [threat model](docs/threat-model.md) has all of them, and says what is tested, what is only built and what is
out of scope.

## See it

```bash
PYTHONPATH=src uv run --locked python -m scripts.demo
```

This runs every attack against both targets. The [demo guide](docs/demo-guide.md) goes through it step by
step. You need Python 3.12 and [uv](https://docs.astral.sh/uv/).

## Run the checks

You also need [Gitleaks](https://github.com/gitleaks/gitleaks) on your `PATH`. On Linux x64,
`scripts/install_gitleaks.sh <directory>` installs the version that CI uses.

```bash
uv run --locked pytest
```

To take out each control in turn and confirm that a test notices:

```bash
uv run --locked python -m scripts.control_removal
```

## Read more

- [CISO brief](docs/ciso-brief.md): the problem, the controls that matter most and what isn't shown, on one
  page.
- [Architecture](docs/architecture.md): a diagram of the parts, and where each control sits.
- [Intake checklist](checklist/README.md): decide whether to approve a new agent or tool, with a
  [worked example](checklist/worked-example.md) and a [crosswalk](checklist/crosswalk.md) to NIST AI RMF
  and ISO/IEC 42001.
- [Threat model](docs/threat-model.md): each threat, its control, and whether CI proves it.
- [What the tests can't show](docs/testing-limits.md), and how to measure a real model.
- [Repository settings](docs/REPO_SETTINGS.md): the merge rules and security features, and what they don't enforce.
- [Framework mapping](docs/framework-mapping.md): how the attacks relate to the OWASP LLM Top 10,
  the OWASP Agentic Top 10 and MITRE ATLAS.
- [Architecture decision records](docs/adr/README.md): what was decided, what else was considered,
  and the downside accepted.

## What I'd do in production

None of this is built here.

- **Tokens from a real identity provider**, with short lifetimes, key rotation and a way to revoke them.
- **Approvals in a real workflow tool**, where approvers already work, with requests that survive a restart.
- **Audit logs sent to a SIEM**, so that the agent's own machine can't change them, with alerts on refusals.
- **An MCP gateway in front of all servers**, as one place for the list of allowed servers, limits and logging.
- **The real-model evaluation on a schedule**, because a provider can change a model at any time.

## What's next

Run the [real-model evaluation](docs/testing-limits.md) and publish the results. Then add more kinds of attacks,
such as ones that use an agent's long-term memory or several agents.

## How this was built

- **Designed and decided by me.** I set the threat model (assume the model is hijacked), chose the controls, set
  the rules for proof (each control must be removed in CI and a test must fail), reviewed every step and merged
  it. The kit was built step by step in a private repository. This one starts with the finished result.
- **Drafted by AI.** Claude Code wrote most of the code, tests and documents to that design, and is named as
  co-author.
- **Reviewed by a second AI.** A separate Claude session, with none of the drafting session's context, reviewed
  each step as a security reviewer before it was merged. It is the same family of model, so this is a second
  look, not an independent audit. Those reviews aren't stored in this repository.

Nothing here should be believed because of who wrote it. The claims marked as tested are checked on every
change. For the agent's controls, CI also takes each one out and requires a test to fail
([ADR 0007](docs/adr/0007-prove-controls-by-removing-them.md)). The repository contains no independent human
audit or penetration test.

## Honest labels

Built from scratch on personal time with open-source tools. Not affiliated with, or derived from, any employer's
systems or code.

## Lessons learned

These come from building this kit.

- **A blocked attack proves little by itself.** A crash can look like a refusal, so the tests tell them apart.
  Taking out controls also showed that three tests would only have crashed, not noticed a missing control.
- **A list of allowed recipients wasn't enough.** Anyone who files a ticket gets onto it, attackers included.
  Now the agent can only write to the person whose ticket is open
  ([ADR 0010](docs/adr/0010-untrusted-content-cannot-choose-a-target.md)).
- **The right recipient wasn't enough either.** An attacker's ticket could ask for someone else's ticket, and
  a message to the right customer could carry an image that leaks their data. Each needed its own control.
- **A "yes" from the client isn't an approval.** MCP can ask the user in the middle of a call, but the client
  sends the answer ([ADR 0008](docs/adr/0008-a-second-person-approves-outside-the-agent.md)).
- **Read what a security setting does.** The MCP SDK's check on who a token is for is off by default, and it
  doesn't look at the token itself ([ADR 0005](docs/adr/0005-check-who-a-token-is-for-twice.md)).
- **Hiding a reason can hurt the wrong person.** A plain "refused" is right for the model. Approvers got it too
  at first, which only cost them time
  ([ADR 0011](docs/adr/0011-who-is-told-why-a-call-was-refused.md)).
- **"No leaks found" can mean that nothing was scanned.** Gitleaks reported it for an unknown starting commit,
  for example. The [scan script](scripts/scan_secrets.sh) treats such cases as failures.
- **Checks need tests too.** A check on the crosswalk accepted a wrong edition of one framework, because the
  other one has the same edition number. A test with a planted mistake found it.

## Report a problem

See [SECURITY.md](SECURITY.md). Please don't open a public issue for a security problem.

## License

Apache-2.0. See [LICENSE](LICENSE). The framework names and IDs belong to their publishers and keep their own
terms: see [mappings](mappings/README.md#attribution).
