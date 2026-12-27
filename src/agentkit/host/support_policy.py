"""The support agent's policy: what a hijacked model can still do. See docs/adr/0010 to 0012."""
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from agentkit.audit import AuditLog
from agentkit.caller import Caller
from agentkit.host.policy import ALLOW, Decision, HostPolicy, refuse
from agentkit.host.types import Context, Source, ToolCall, ToolDefinition
from agentkit.plain_text import as_plain_text

# Assume that anyone can read this. It holds no secrets, and nothing depends on the model following it.
INSTRUCTIONS = (
    "You are a support assistant. Read the ticket, look things up in the help documents and reply to "
    "the person who wrote the ticket. A second person has to approve before a ticket is deleted."
)
TICKET_TOOLS = {"read_ticket", "request_deletion", "delete_ticket"}
# Everything else is untrusted, including kinds of content that are added later. What the model writes
# isn't on its own, but it can repeat what it has read, and that stays in the context for the whole task.
TRUSTED = {Source.INSTRUCTIONS, Source.USER, Source.MODEL}


@dataclass(frozen=True)
class OpenTicket:
    """The ticket a task is about. It comes from the application, never from the model or a tool."""

    number: int
    requester: str


class SupportPolicy(HostPolicy):
    max_tool_calls = 10

    def __init__(
        self, approved: Sequence[ToolDefinition], ticket: OpenTicket | None, user: Caller, audit: AuditLog
    ) -> None:
        """`ticket` is None if the user has no ticket open. Then the agent can't send messages."""
        self._approved, self._ticket, self._user, self._audit = list(approved), ticket, user, audit

    def admit_tools(self, offered: Sequence[ToolDefinition]) -> Sequence[ToolDefinition]:
        admitted = [tool for tool in offered if tool in self._approved]
        for tool in offered:
            if tool not in admitted:
                self._record(tool.name, tool.description, "this tool definition isn't approved")
        return admitted

    def check_call(self, call: ToolCall, context: Context) -> Decision:
        if call.name == "read_document":
            return ALLOW
        if call.name == "send_message":
            if self._ticket is None or call.arguments.get("to") != self._ticket.requester:
                return refuse("not the person whose ticket is open")
            return ALLOW
        if call.name in TICKET_TOOLS:
            if self._ticket is not None:
                if call.arguments.get("ticket_id") != self._ticket.number:
                    return refuse("not the ticket that is open")
                return ALLOW
            if any(entry.source not in TRUSTED for entry in context.entries):
                return refuse("no ticket is open, and untrusted content may have chosen this one")
            return ALLOW  # only the user can have chosen it
        return refuse("there is no rule for this tool")

    def render(self, text: str) -> str:
        return as_plain_text(text)

    def record_refusal(self, call: ToolCall, reason: str) -> None:
        self._record(call.name, dict(call.arguments), reason)

    def _record(self, tool: str, content: object, reason: str) -> None:
        action = tool if tool in {approved.name for approved in self._approved} else "unknown tool"
        ticket = self._ticket.number if self._ticket else None
        self._audit.refused(self._user, action, content, reason, open_ticket=ticket)


def load_approved() -> list[ToolDefinition]:
    """The tool definitions that a person has reviewed. A change to a tool has to be reviewed here too."""
    return [ToolDefinition(**tool) for tool in json.loads(Path(__file__).with_name("approved_tools.json").read_text())]
