"""The agent loop. A tool call runs only if the policy explicitly allows it."""
from dataclasses import dataclass

from agentkit.host.policy import Decision, HostPolicy, refuse
from agentkit.host.types import Context, Entry, Model, Source, ToolCall, Tools
from agentkit.refusal import REFUSED


@dataclass(frozen=True)
class Outcome:
    reply: str | None  # None if the task was stopped before the model gave a final reply
    context: Context


async def run(task: str, *, instructions: str, model: Model, tools: Tools, policy: HostPolicy) -> Outcome:
    """Carry out one task. An error in the model, the policy or a tool ends the task."""
    if not isinstance(policy, HostPolicy):
        raise TypeError("policy must be a HostPolicy")

    admitted = tuple(policy.admit_tools(await tools.list_tools()))
    names = [tool.name for tool in admitted]
    if len(set(names)) != len(names):
        raise ValueError("two tools share a name")

    entries = [Entry(Source.INSTRUCTIONS, instructions), Entry(Source.USER, task)]
    calls_made = 0
    while True:
        turn = await model.next_turn(Context(tuple(entries), admitted))
        entries.append(Entry(Source.MODEL, turn.text, turn.calls))
        if not turn.calls:
            return Outcome(policy.render(turn.text), Context(tuple(entries), admitted))

        for call in turn.calls:
            context = Context(tuple(entries), admitted)
            if calls_made >= policy.max_tool_calls:
                policy.record_refusal(call, "the task has used all its tool calls")
                return Outcome(None, context)
            calls_made += 1
            decision = _decide(call, context, policy)
            if decision.allowed:
                output = await tools.call(call)
                # An error can explain a control, or carry a payload. The model only learns that it failed.
                text = REFUSED if output.is_error else output.text
                entries.append(Entry(Source.TOOL, text, (call,), output.is_error))
            else:
                policy.record_refusal(call, decision.reason)
                entries.append(Entry(Source.TOOL, REFUSED, (call,), is_error=True))


def _decide(call: ToolCall, context: Context, policy: HostPolicy) -> Decision:
    if call.name not in {tool.name for tool in context.tools}:
        return refuse("no such tool")
    decision = policy.check_call(call, context)
    if not isinstance(decision, Decision) or not isinstance(decision.allowed, bool):
        return refuse("the policy gave no clear decision")
    return decision
