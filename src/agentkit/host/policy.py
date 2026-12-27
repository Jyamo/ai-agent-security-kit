"""The decisions the host makes about a model it doesn't trust.

Every method is abstract, so a policy that leaves one out can't be created. There is no default
policy: whoever runs the agent has to choose one.
"""
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

from agentkit.host.types import Context, ToolCall, ToolDefinition


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""


ALLOW = Decision(allowed=True)


def refuse(reason: str) -> Decision:
    return Decision(allowed=False, reason=reason)


class HostPolicy(ABC):
    @property
    @abstractmethod
    def max_tool_calls(self) -> int:
        """How many tool calls one task may make. Refused calls count."""

    @abstractmethod
    def admit_tools(self, offered: Sequence[ToolDefinition]) -> Sequence[ToolDefinition]:
        """Return the tools the model may see and call."""

    @abstractmethod
    def check_call(self, call: ToolCall, context: Context) -> Decision:
        """Decide on one call, given everything that is in the model's context."""

    @abstractmethod
    def render(self, text: str) -> str:
        """Return the model's final reply in a form that is safe to display."""

    @abstractmethod
    def record_refusal(self, call: ToolCall, reason: str) -> None:
        """Write down why a call was refused. The model isn't told. An error here ends the task."""
