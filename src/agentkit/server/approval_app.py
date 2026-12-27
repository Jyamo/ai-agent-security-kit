"""Where approvers decide: a separate address that an agent's token doesn't open. See docs/adr/0008.

    GET  /               the requests waiting in the approver's own company
    POST /<reference>    {"approve": true} or {"approve": false}
"""
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from agentkit.audit import AuditLog
from agentkit.caller import Caller
from agentkit.refusal import REFUSED, Refused, RefusedApprover
from agentkit.server.approvals import Approvals
from agentkit.server.tokens import Verifier, caller_from

SCOPE = "approvals:grant"


def build_approval_app(approvals: Approvals, audit: AuditLog, verifier: Verifier) -> Starlette:
    async def approver_of(request: Request) -> Caller | None:
        kind, _, token = request.headers.get("authorization", "").partition(" ")
        verified = await verifier.verify_token(token) if kind.lower() == "bearer" else None
        return caller_from(verified) if verified else None

    async def waiting(request: Request) -> JSONResponse:
        approver = await approver_of(request)
        if approver is None:
            return JSONResponse({"error": "invalid token"}, 401)
        try:
            with audit.call(approver, "list_requests", {}):
                _require_scope(approver)
                requests = [
                    {
                        "reference": r.reference, "requester": r.requester.name, "tool": r.tool,
                        "arguments": dict(r.arguments), "record": str(r.record),
                    }
                    for r in approvals.waiting_for(approver)
                ]
        except Refused:
            return JSONResponse({"error": REFUSED}, 403)
        return JSONResponse(requests)

    async def decide(request: Request) -> JSONResponse:
        approver = await approver_of(request)
        if approver is None:
            return JSONResponse({"error": "invalid token"}, 401)
        try:
            body = await request.json()
        except ValueError:
            body = None
        if not isinstance(body, dict) or set(body) != {"approve"} or not isinstance(body["approve"], bool):
            return JSONResponse({"error": 'send {"approve": true} or {"approve": false}'}, 400)
        reference = request.path_params["reference"]
        try:
            with audit.call(approver, "decide", {"reference": reference, **body}, clear=["approve"]) as details:
                _require_scope(approver)
                approvals.decide(approver, reference, body["approve"])
                details["reference"] = reference  # known to be one of ours, so safe to show
        except RefusedApprover as refusal:
            return JSONResponse({"error": str(refusal)}, 403)
        except Refused:
            return JSONResponse({"error": REFUSED}, 403)
        return JSONResponse({"approved": body["approve"]})

    return Starlette(routes=[Route("/", waiting), Route("/{reference}", decide, methods=["POST"])])


def _require_scope(approver: Caller) -> None:
    if SCOPE not in approver.scopes:
        raise Refused("the token lacks the scope for approving")
