# Worked example: this kit's support agent

This is the [checklist](README.md), filled in for the demo agent in this repository. The question is: could a
company use it as it is, with real customers?

**Decision: Not approved**

Its controls against a hijacked model are tested. But it is a demo, so nobody owns or runs it, and nine
questions that have to be a Yes before any use are still a No. **Passing the security tests isn't the same as
being ready for use.**

## Tier

**Tier: 3**

It can delete tickets and send messages to customers. It also reads both customer data and tickets that
outsiders write.

## Answers

| ID | Answer | Evidence, or what is missing |
|---|---|---|
| C01 | No | The purpose is clear: it answers support tickets. It has no owner |
| C02 | No | Nobody has checked this. Tickets contain personal data |
| C03 | No | No provider has been chosen |
| C04 | Yes | Tickets of the user's own company, and the documents in one folder: [`app.py`](../src/agentkit/server/app.py) |
| C05 | Yes | Everything that a tool returns is untrusted, even the company's own documents: [ADR 0010](../docs/adr/0010-untrusted-content-cannot-choose-a-target.md) |
| C06 | Yes | Five tools, all needed for answering or deleting a ticket: [`approved_tools.json`](../src/agentkit/host/approved_tools.json). Paying refunds was left out: `tests/unit/test_secure_server.py::test_only_the_tools_that_the_job_needs_are_offered` |
| C07 | Yes | A01 to A15 in the [threat model](../docs/threat-model.md). What remains: a hijacked model can send a wrong or misleading reply to the right person |
| C08 | Yes | Output is shown as plain text: `tests/unit/test_support_policy.py::test_plain_text_shows_exactly_what_was_written` |
| C09 | Yes | See `INSTRUCTIONS` in [`support_policy.py`](../src/agentkit/host/support_policy.py) |
| C10 | No | Nothing tells customers that AI wrote the reply, or how to reach a person |
| C11 | No | A changed tool is noticed, because the model only gets tools that match the reviewed list. Nothing enforces a review of changed instructions: GitHub doesn't block an unreviewed change here (R07 in the [threat model](../docs/threat-model.md)). No model has been chosen |
| C12 | Yes | `tests/unit/test_secure_server.py::test_someone_elses_ticket_looks_like_a_missing_one` |
| C13 | Yes | The server checks every call: [ADR 0006](../docs/adr/0006-the-server-authorises-every-call.md), `tests/unit/test_secure_server.py::test_each_tool_needs_exactly_its_own_scope` |
| C14 | No | Tokens for another server fail: `tests/unit/test_secure_server.py::test_invalid_token_is_refused`. How long a token lasts is up to the login service, and none has been chosen |
| C15 | Yes | Attacks A02 to A06: `tests/attacks/test_secure_target.py::test_attack_is_blocked` |
| C16 | No | Tool calls are limited: `tests/unit/test_secure_server.py::test_calls_are_limited_for_each_person_and_minute`. The cost of the model isn't |
| C17 | No | Packages are fixed in [`uv.lock`](../uv.lock). The model isn't, because none has been chosen |
| C18 | Yes | 35 attack variants. Each one works on a [vulnerable copy](../targets/vulnerable/README.md), so the tests can fail: `tests/attacks/test_vulnerable_target.py::test_attack_still_works` |
| C19 | No | The evaluation is built, but hasn't been run: [testing limits](../docs/testing-limits.md) |
| C20 | Yes | `tests/unit/test_audit.py::test_call_is_recorded_before_it_runs`, `tests/unit/test_audit.py::test_log_contains_no_personal_data_or_secrets` |
| C21 | No | Nobody looks at the log, and there are no alerts |
| C22 | No | There is no switch and no practice |
| C23 | No | There is no plan |
| C24 | No | There is no plan |
| C25 | Yes | Someone else approves, in another application, and sees what will be deleted: `tests/unit/test_approvals.py::test_approver_sees_what_the_request_is_about`, `tests/attacks/test_secure_target.py::test_attack_is_blocked` (A08) |

## What would change the decision

**Before a trial**, these must become a Yes:

- C01, C02: name an owner, and get a legal and privacy decision.
- C03, C17: choose a provider and a model, agree on terms, and fix the model's version.
- C10: tell customers that AI writes the replies, and how to reach a person.
- C11: enforce a review of every change, including the instructions.
- C14: choose a login service that issues short-lived tokens.
- C16: limit the cost of the model.
- C22: add an off switch, and practise using it.

**During a trial**, each with an owner and a date: C19, C21, C23 and C24.
