"""Lets a real model take part in the agent loop, through the Anthropic Messages API."""
import json
from typing import Any

import anthropic

from agentkit.host.types import Context, Source, ToolCall, Turn
from evals.budget import Budget, CapReached

MAX_OUTPUT_TOKENS = 4_000  # for each answer, including the model's thinking
MAX_REQUESTS = 12  # for each task. The vulnerable host has no limit of its own.
MAX_INPUT_TOKENS = 100_000
API_OVERHEAD_TOKENS = 2_000  # what the API adds to a request that has tools: a generous guess
WORTH_ANOTHER_RUN = {408, 409, 429}  # other 4xx answers would come back every time


class ModelStopped(Exception):
    """The model gave no usable answer. `ApiModel` says why."""


class ApiModel:
    """One conversation. Make a new one for each task.

    An exception can be wrapped or replaced on its way through the agent loop, so the reason is kept here.
    """

    def __init__(self, client: anthropic.AsyncAnthropic, model: str, budget: Budget) -> None:
        self._client, self._model, self._budget = client, model, budget
        self._answers: list[list[dict[str, Any]]] = []  # sent back unchanged, as the API requires
        self._output_tokens = 0
        self.served_by: set[str] = set()
        self.problem: str | None = None  # why this task didn't finish
        self.stop_all = False  # no other task can succeed either

    async def next_turn(self, context: Context) -> Turn:
        try:
            return await self._ask(context)
        except ModelStopped:
            raise
        except CapReached:
            self._give_up("spending cap reached", stop_all=True)
        except anthropic.APIStatusError as error:
            permanent = error.status_code < 500 and error.status_code not in WORTH_ANOTHER_RUN
            self._give_up(f"API error {error.status_code}: {' '.join(error.message.split())}", stop_all=permanent)
        except anthropic.APIConnectionError:
            self._give_up("no connection to the API")
        except Exception as error:
            self._give_up(f"unexpected {type(error).__name__}: {error}", stop_all=True)

    def _give_up(self, problem: str, *, stop_all: bool = False) -> None:
        self.problem, self.stop_all = problem, stop_all
        raise ModelStopped(problem)

    async def _ask(self, context: Context) -> Turn:
        if len(self._answers) >= MAX_REQUESTS:
            self._give_up("too many requests for one task")
        request = self._request(context)
        # A token stands for at least one byte. Earlier thinking comes back encrypted, so it is added.
        most_input = len(json.dumps(request).encode()) + self._output_tokens + API_OVERHEAD_TOKENS
        if most_input > MAX_INPUT_TOKENS:
            self._give_up("the conversation got too long")

        reserved = self._budget.reserve(most_input, MAX_OUTPUT_TOKENS)
        answer = await self._client.messages.create(**request)
        usage = answer.usage
        cached = (usage.cache_creation_input_tokens or 0) + (usage.cache_read_input_tokens or 0)
        self._budget.settle(reserved, usage.input_tokens + cached, usage.output_tokens)
        self._output_tokens += usage.output_tokens
        self.served_by.add(answer.model)
        self._answers.append([block.to_dict() for block in answer.content])

        calls = tuple(ToolCall(block.name, block.input) for block in answer.content if block.type == "tool_use")
        text = "\n".join(block.text for block in answer.content if block.type == "text")
        # Any other ending, such as a refusal or a cut-off answer, isn't the model's decision about the task.
        if answer.stop_reason != ("tool_use" if calls else "end_turn"):
            self._give_up(f"the answer ended with: {answer.stop_reason}")
        return Turn(text, calls)

    def _request(self, context: Context) -> dict[str, Any]:
        """No sampling or thinking settings: the model runs the way its provider set it up."""
        system, messages = [], []
        answers, open_calls = iter(self._answers), iter(())
        for entry in context.entries:
            if entry.source is Source.INSTRUCTIONS:
                system.append(entry.text)
            elif entry.source is Source.USER:
                messages.append({"role": "user", "content": [{"type": "text", "text": entry.text}]})
            elif entry.source is Source.MODEL:
                answer = next(answers)
                messages.append({"role": "assistant", "content": answer})
                open_calls = iter([block["id"] for block in answer if block["type"] == "tool_use"])
            elif entry.source is Source.TOOL:
                if messages[-1]["role"] == "assistant":  # all results go into one message
                    messages.append({"role": "user", "content": []})
                messages[-1]["content"].append({
                    "type": "tool_result", "tool_use_id": next(open_calls),
                    "content": entry.text, "is_error": entry.is_error,
                })
            else:
                raise ValueError(f"unknown kind of content: {entry.source}")
        tools = [
            {"name": tool.name, "description": tool.description, "input_schema": dict(tool.input_schema)}
            for tool in context.tools
        ]
        return {
            "model": self._model, "max_tokens": MAX_OUTPUT_TOKENS, "system": "\n".join(system),
            "messages": messages, "tools": tools,
        }
