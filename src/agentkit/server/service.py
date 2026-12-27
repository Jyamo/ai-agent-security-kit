"""Puts the secure server together: the MCP server for agents and the approval app for people."""
from dataclasses import dataclass

from mcp.server import MCPServer
from starlette.types import ASGIApp

from agentkit.audit import AuditLog
from agentkit.desk import Desk
from agentkit.server.app import build_server
from agentkit.server.approval_app import build_approval_app
from agentkit.server.approvals import Approvals
from agentkit.server.tokens import Verifier
from agentkit.settings import Settings


@dataclass(frozen=True)
class Service:
    mcp: MCPServer
    approvals: ASGIApp


def build_service(desk: Desk, settings: Settings) -> Service:
    approvals, audit = Approvals(), AuditLog(desk.audit_log, settings.audit_key)
    # A token is valid for one of the two addresses, never both.
    agents = Verifier(settings.issuer, settings.server_url, settings.issuer_key)
    approvers = Verifier(settings.issuer, settings.approvals_url, settings.issuer_key)
    return Service(
        build_server(desk, approvals, audit, agents, settings), build_approval_app(approvals, audit, approvers)
    )
