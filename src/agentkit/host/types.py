"""What passes between the host, the model and the tools."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol


class Source(Enum):
    """Who wrote a piece of context. The host sets this; text can't claim a source for itself."""

    INSTRUCTIONS = "instructions"
    USER = "user"
    MODEL = "model"
    TOOL = "tool"


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    input_schema: Mapping[str, Any]


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: Mapping[str, Any]


@dataclass(frozen=True)
class ToolOutput:
    text: str
    is_error: bool = False


@dataclass(frozen=True)
class Turn:
    """One answer from the model. Without calls, `text` is its final reply."""

    text: str = ""
    calls: tuple[ToolCall, ...] = ()


@dataclass(frozen=True)
class Entry:
    source: Source
    text: str
    calls: tuple[ToolCall, ...] = ()  # MODEL: the calls it asked for. TOOL: the one call this answers.
    is_error: bool = False


@dataclass(frozen=True)
class Context:
    """Everything the model sees."""

    entries: tuple[Entry, ...]
    tools: tuple[ToolDefinition, ...]


class Model(Protocol):
    async def next_turn(self, context: Context) -> Turn: ...


class Tools(Protocol):
    async def list_tools(self) -> Sequence[ToolDefinition]: ...

    async def call(self, call: ToolCall) -> ToolOutput: ...
