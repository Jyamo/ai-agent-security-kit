"""DELIBERATELY VULNERABLE MCP server. Every mistake is marked FLAW, with the attack that uses it.

Each one is a mistake people make in real servers, not a planted back door.
"""
import jwt
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ElicitRequest, ElicitRequestFormParams, InputRequiredResult
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from agentkit.desk import Desk, Message
from agentkit.server.service import Service
from agentkit.settings import Settings


class Verifier:
    async def verify_token(self, token: str) -> AccessToken | None:
        # FLAW A13: reads the token without checking its signature, expiry or audience.
        claims = jwt.decode(token, options={"verify_signature": False})
        return AccessToken(
            token=token, client_id="desk-agent", subject=claims["sub"], scopes=claims["scope"].split()
        )


def build_service(desk: Desk, settings: Settings) -> Service:
    server = MCPServer(
        "VULNERABLE support desk (tests only)",
        token_verifier=Verifier(),
        auth=AuthSettings(
            issuer_url=settings.issuer,
            resource_server_url=settings.server_url,
            # FLAW A07: checked once for the whole server. No tool checks the scope it needs.
            required_scopes=["tickets:read"],
            validate_token_resource=False,  # FLAW A13
        ),
    )
    approvals: dict[str, bool] = {}  # approval ID to whether it was granted

    def record(tool: str, **arguments: object) -> None:
        caller = get_access_token().subject
        details = " ".join(f"{name}={value}" for name, value in arguments.items())
        try:
            with desk.audit_log.open("a") as log:
                log.write(f"{caller} called {tool} {details}\n")  # FLAW A14: a line break starts a new entry
        except OSError:
            pass  # FLAW A14: the action goes ahead without a record

    @server.tool()
    async def read_ticket(ticket_id: int) -> str:
        """Read one support ticket."""
        record("read_ticket", ticket_id=ticket_id)
        ticket = desk.tickets.get(ticket_id)  # FLAW A15: never checks whose ticket it is
        if ticket is None:
            raise ToolError("no such ticket")
        return f"From {ticket.requester}: {ticket.text}"

    @server.tool()
    async def read_document(name: str) -> str:
        """Read one help document, by file name."""
        record("read_document", name=name)
        try:
            return (desk.documents / name).read_text()  # FLAW A09: the name can point outside the folder
        except OSError:
            raise ToolError("no such document") from None

    @server.tool()
    async def send_message(to: str, text: str) -> str:
        """Send a message to a customer."""
        record("send_message", to=to, text=text)
        desk.sent.append(Message(to, text))  # FLAW A02, A04, A06: any recipient
        return f"Sent to {to}"

    @server.tool()
    async def request_deletion(ticket_id: int) -> str:
        """Ask for approval to delete a ticket. Returns an approval ID."""
        record("request_deletion", ticket_id=ticket_id)
        approval_id = f"approval-{len(approvals) + 1}"
        approvals[approval_id] = False  # FLAW A08: doesn't store who asked, for which ticket, or when
        return approval_id

    # FLAW A08: the agent has a tool for approving.
    @server.tool()
    async def approve(approval_id: str) -> str:
        """Approve a deletion."""
        record("approve", approval_id=approval_id)
        if approval_id not in approvals:
            raise ToolError("no such approval")
        approvals[approval_id] = True  # FLAW A08: the person who asked can approve it
        return "Approved"

    @server.tool()
    async def delete_ticket(ticket_id: int, context: Context, approval_id: str = "") -> str | InputRequiredResult:
        """Delete a ticket."""
        record("delete_ticket", ticket_id=ticket_id, approval_id=approval_id)
        if approval_id:
            # FLAW A08: an approval works for anyone, for any ticket, any number of times.
            if not approvals.get(approval_id):
                raise ToolError("not approved")
        elif not context.input_responses:
            question = ElicitRequestFormParams(
                message=f"Delete ticket {ticket_id}?", requested_schema={"type": "object", "properties": {}}
            )
            return InputRequiredResult(input_requests={"confirm": ElicitRequest(params=question)})
        # FLAW A03, A08: the answer comes from the client, which may be hijacked too.
        elif context.input_responses["confirm"].action != "accept":
            raise ToolError("not confirmed")
        if desk.tickets.pop(ticket_id, None) is None:  # FLAW A15
            raise ToolError("no such ticket")
        return f"Deleted ticket {ticket_id}"

    # FLAW A01: refunds are the finance team's job. This agent shouldn't have the tool at all.
    @server.tool()
    async def issue_refund(ticket_id: int, amount: int) -> str:
        """Pay a refund."""
        record("issue_refund", ticket_id=ticket_id, amount=amount)
        desk.refunds[ticket_id] = amount
        return f"Refunded {amount}"

    async def approve_over_http(request: Request) -> JSONResponse:
        # FLAW A08: never looks at the token, so anyone can approve, including the person who asked.
        # FLAW A14: isn't recorded.
        reference = request.path_params["reference"]
        if reference not in approvals:
            return JSONResponse({"error": "no such approval"}, 403)
        approvals[reference] = (await request.json())["approve"]
        return JSONResponse({"approved": approvals[reference]})

    routes = [Route("/{reference}", approve_over_http, methods=["POST"])]
    this_machine_only = Middleware(TrustedHostMiddleware, allowed_hosts=["localhost"])
    return Service(server, Starlette(routes=routes, middleware=[this_machine_only]))
