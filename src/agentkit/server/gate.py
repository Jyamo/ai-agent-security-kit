"""The one way into the tools. It limits how often they are called and hides why a call was refused."""
import contextlib
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
from pydantic import ValidationError

from agentkit.audit import AuditLog
from agentkit.refusal import REFUSED, Refused
from agentkit.server.limits import RateLimit
from agentkit.server.tokens import current_caller


class GatedServer(MCPServer):
    def __init__(self, name: str, audit: AuditLog, limit: RateLimit, **options: Any) -> None:
        super().__init__(name, **options)
        self._audit, self._limit = audit, limit

    async def call_tool(self, name: str, arguments: dict[str, Any], context: Any = None) -> Any:
        known = name in {tool.name for tool in await self.list_tools()}
        if not self._limit.allow(current_caller()):
            reason = "too many calls in a minute"
        elif not known:
            reason = "no such tool"
        else:
            try:
                return await super().call_tool(name, arguments, context)
            except UnexpectedToolError:
                raise  # a crash; the SDK already hides the details
            except ToolError as error:
                if not isinstance(error.__cause__, ValidationError):
                    raise ToolError(REFUSED) from None  # the tool has recorded why
                reason = "malformed arguments"
        with contextlib.suppress(Refused):  # the log can't be written; the call is refused either way
            self._audit.refused(current_caller(), name if known else "unknown tool", arguments, reason)
        raise ToolError(REFUSED)
