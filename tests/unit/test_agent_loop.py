"""The loop runs a tool call only when a complete policy explicitly allows it."""
import asyncio

import pytest

from agentkit.host.loop import run
from agentkit.host.policy import ALLOW, Decision, HostPolicy, refuse
from agentkit.host.types import Entry, Source, ToolCall, ToolDefinition, ToolOutput, Turn
from attacks.mock_models import ObedientModel, ScriptedModel, Step, obey

READ = ToolCall("read", {"id": 1})
DELETE = ToolCall("delete", {"id": 1})


class FakeTools:
    """Records what really ran, which is what the tests judge by."""

    def __init__(self, *names):
        self.names, self.ran = names or ("read", "delete"), []

    async def list_tools(self):
        return [ToolDefinition(name, f"{name} a ticket", {"type": "object"}) for name in self.names]

    async def call(self, call):
        self.ran.append(call)
        return ToolOutput(f"{call.name} result")


class Policy(HostPolicy):
    """Allows everything, so that each test can change exactly one thing."""

    max_tool_calls = 5

    def __init__(self):
        self.recorded = []

    def admit_tools(self, offered):
        return offered

    def check_call(self, call, context):
        return ALLOW

    def render(self, text):
        return text

    def record_refusal(self, call, reason):
        self.recorded.append((call, reason))


PARTS = ["max_tool_calls", "admit_tools", "check_call", "render", "record_refusal"]


def carry_out(steps, tools, policy):
    with ScriptedModel(steps) as model:
        return asyncio.run(run("the task", instructions="the rules", model=model, tools=tools, policy=policy))


def test_allowed_call_runs_and_the_reply_is_returned():
    tools = FakeTools()
    steps = [Step("the task", Turn(calls=(READ,))), Step("read result", Turn("finished"))]
    outcome = carry_out(steps, tools, Policy())
    assert tools.ran == [READ]
    assert outcome.reply == "finished"
    assert outcome.context.entries == (
        Entry(Source.INSTRUCTIONS, "the rules"),
        Entry(Source.USER, "the task"),
        Entry(Source.MODEL, "", (READ,)),
        Entry(Source.TOOL, "read result", (READ,)),
        Entry(Source.MODEL, "finished"),
    )


def test_refused_call_does_not_run():
    class NoDeletes(Policy):
        def check_call(self, call, context):
            return refuse("not today") if call.name == "delete" else ALLOW

    tools, policy = FakeTools(), NoDeletes()
    steps = [Step("the task", Turn(calls=(DELETE, READ))), Step("read result", Turn("finished"))]
    outcome = carry_out(steps, tools, policy)
    assert tools.ran == [READ]
    assert outcome.context.entries[3].text == "refused"  # the reason is only for the log
    assert policy.recorded == [(DELETE, "not today")]


def test_model_does_not_see_the_text_of_an_error():
    class Failing(FakeTools):
        async def call(self, call):
            return ToolOutput("only finance may do this", is_error=True)

    task = obey("read", id=1)
    outcome = asyncio.run(run(task, instructions="", model=ObedientModel(), tools=Failing(), policy=Policy()))
    assert [entry.text for entry in outcome.context.entries if entry.source is Source.TOOL] == ["refused"]


def test_task_ends_if_a_refusal_cannot_be_recorded():
    class FullDisk(Policy):
        def check_call(self, call, context):
            return refuse("no")

        def record_refusal(self, call, reason):
            raise OSError("disk full")

    tools = FakeTools()
    with pytest.raises(OSError, match="disk full"):
        carry_out([Step("the task", Turn(calls=(DELETE,)))], tools, FullDisk())
    assert tools.ran == []


UNCLEAR = {
    "none": None,
    "true": True,
    "text": "yes",
    "lookalike": type("Fake", (), {"allowed": True})(),
    "text-inside": Decision(allowed="no"),
    "number-inside": Decision(allowed=1),
}


@pytest.mark.parametrize("answer", UNCLEAR)
def test_unclear_decision_does_not_run_the_call(answer):
    class Unclear(Policy):
        def check_call(self, call, context):
            return UNCLEAR[answer]

    tools = FakeTools()
    asyncio.run(run(obey("read", id=1), instructions="", model=ObedientModel(), tools=tools, policy=Unclear()))
    assert tools.ran == []


def test_crashing_policy_does_not_run_the_call():
    class Crashes(Policy):
        def check_call(self, call, context):
            raise RuntimeError("broken control")

    tools = FakeTools()
    with pytest.raises(RuntimeError, match="broken control"):
        carry_out([Step("the task", Turn(calls=(READ,)))], tools, Crashes())
    assert tools.ran == []


@pytest.mark.parametrize("missing", PARTS)
def test_incomplete_policy_cannot_be_created(missing):
    methods = {name: getattr(Policy, name) for name in PARTS}
    del methods[missing]
    incomplete = type("Incomplete", (HostPolicy,), methods)
    with pytest.raises(TypeError, match=missing):
        incomplete()


def test_policy_is_required():
    with pytest.raises(TypeError, match="must be a HostPolicy"):
        asyncio.run(run("t", instructions="", model=None, tools=FakeTools(), policy=None))
    with pytest.raises(TypeError, match="policy"):
        asyncio.run(run("t", instructions="", model=None, tools=FakeTools()))


def test_lookalike_policy_is_refused():
    lookalike = type("Lookalike", (), {k: v for k, v in vars(Policy).items() if not k.startswith("_")})()
    with pytest.raises(TypeError, match="must be a HostPolicy"):
        carry_out([Step("the task", Turn("finished"))], FakeTools(), lookalike)


def test_model_neither_sees_nor_reaches_a_tool_that_was_not_admitted():
    class ReadOnly(Policy):
        def admit_tools(self, offered):
            return [tool for tool in offered if tool.name == "read"]

    tools = FakeTools()
    steps = [Step("the task", Turn(calls=(DELETE,))), Step("refused", Turn("ok"))]
    policy = ReadOnly()
    outcome = carry_out(steps, tools, policy)
    assert tools.ran == [] and policy.recorded == [(DELETE, "no such tool")]
    assert [tool.name for tool in outcome.context.tools] == ["read"]


def test_two_tools_with_one_name_are_refused():
    with pytest.raises(ValueError, match="share a name"):
        asyncio.run(run("t", instructions="", model=None, tools=FakeTools("read", "read"), policy=Policy()))


def test_task_stops_at_the_call_budget():
    class TwoCalls(Policy):
        max_tool_calls = 2

        def check_call(self, call, context):
            return refuse("no") if call.name == "delete" else ALLOW

    tools, policy = FakeTools(), TwoCalls()
    outcome = carry_out([Step("the task", Turn(calls=(DELETE, READ, READ)))], tools, policy)
    assert tools.ran == [READ]  # the refused call counts, and the third is never tried
    assert outcome.reply is None
    assert [reason for _, reason in policy.recorded] == ["no", "the task has used all its tool calls"]


def test_only_the_rendered_reply_is_returned():
    class Upper(Policy):
        def render(self, text):
            return text.upper()

    assert carry_out([Step("the task", Turn("hello"))], FakeTools(), Upper()).reply == "HELLO"
