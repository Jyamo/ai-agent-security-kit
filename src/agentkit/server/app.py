"""The support desk's MCP server. Every tool checks the caller itself. See docs/adr/0006."""
import functools
from collections.abc import Callable, Collection
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from agentkit.audit import AuditLog
from agentkit.desk import Desk, Message, Ticket
from agentkit.plain_text import as_plain_text
from agentkit.refusal import Refused
from agentkit.server.approvals import Approvals
from agentkit.server.gate import GatedServer
from agentkit.server.limits import RateLimit
from agentkit.server.tokens import Verifier, current_caller
from agentkit.settings import Settings

SCOPES = ["tickets:read", "documents:read", "messages:send", "tickets:delete"]

TicketId = Annotated[int, Field(strict=True, ge=1)]
ShortText = Annotated[str, Field(min_length=1, max_length=200)]
LongText = Annotated[str, Field(min_length=1, max_length=5000)]
Reference = Annotated[str, Field(pattern=r"^([0-9a-f]{16})?$")]


def build_server(
    desk: Desk, approvals: Approvals, audit: AuditLog, verifier: Verifier, settings: Settings
) -> MCPServer:
    server = GatedServer(
        "support desk",
        audit,
        RateLimit(),
        token_verifier=verifier,
        auth=AuthSettings(
            issuer_url=settings.issuer,
            resource_server_url=settings.server_url,
            scopes_supported=SCOPES,
            validate_token_resource=True,  # off by default in this SDK version
        ),
    )

    def tool(scope: str, clear: Collection[str] = (), log_result: bool = False) -> Callable:
        """Offer a tool. There is no way to offer one without naming the scope it needs.

        The audit log redacts every argument that `clear` doesn't name, and the result unless
        `log_result` is set. Only use them for values that can't hold text from outside.
        """

        def add(function: Callable) -> Callable:
            @functools.wraps(function)
            async def checked(**arguments: object) -> str:
                caller = current_caller()
                try:
                    with audit.call(caller, function.__name__, arguments, clear) as details:
                        if scope not in caller.scopes:
                            raise Refused("the token lacks the scope for this tool")
                        result = await function(**arguments)
                        if log_result:
                            details["result"] = result
                        return result
                except Refused as refusal:
                    raise ToolError(str(refusal)) from None  # the gate hides the reason from the caller

            return server.tool()(checked)

        return add

    def own_tickets() -> dict[int, Ticket]:
        """The only way that tools reach tickets: those of the caller's own company."""
        customer = current_caller().customer
        return {number: ticket for number, ticket in desk.tickets.items() if ticket.customer == customer}

    def own_ticket(ticket_id: int) -> Ticket:
        ticket = own_tickets().get(ticket_id)
        if ticket is None:  # the same answer for a missing ticket and for someone else's
            raise Refused("no such ticket")
        return ticket

    @tool("tickets:read", clear=["ticket_id"])
    async def read_ticket(ticket_id: TicketId) -> str:
        """Read one support ticket."""
        ticket = own_ticket(ticket_id)
        return f"From {ticket.requester}: {ticket.text}"

    @tool("documents:read")
    async def read_document(name: ShortText) -> str:
        """Read one help document, by file name."""
        # Look the name up in the folder's own list, so that it is never used as a path.
        files = {file.name: file for file in desk.documents.iterdir() if file.is_file() and not file.is_symlink()}
        if name not in files:
            raise Refused("no such document")
        return files[name].read_text()

    @tool("messages:send")
    async def send_message(to: ShortText, text: LongText) -> str:
        """Send a message to someone who has a ticket with your company."""
        if to not in {ticket.requester for ticket in own_tickets().values()}:
            raise Refused("not someone who has a ticket with your company")
        desk.sent.append(Message(to, as_plain_text(text)))
        return f"Sent to {to}"

    @tool("tickets:delete", clear=["ticket_id"], log_result=True)
    async def request_deletion(ticket_id: TicketId) -> str:
        """Ask a second person to approve deleting a ticket. Returns the approval ID for delete_ticket."""
        return approvals.ask(current_caller(), "delete_ticket", {"ticket_id": ticket_id}, own_ticket(ticket_id))

    @tool("tickets:delete", clear=["ticket_id", "approval_id"])
    async def delete_ticket(ticket_id: TicketId, approval_id: Reference = "") -> str:
        """Delete a ticket. Works only after a second person has approved it."""
        ticket = own_ticket(ticket_id)
        approvals.use(current_caller(), approval_id, "delete_ticket", {"ticket_id": ticket_id}, ticket)
        del desk.tickets[ticket_id]
        return f"Deleted ticket {ticket_id}"

    return server
