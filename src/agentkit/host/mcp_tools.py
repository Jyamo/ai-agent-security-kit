"""Connects the agent loop to an MCP server."""
from collections.abc import Sequence

from mcp import Client
from mcp.types import CallToolResult, TextContent

from agentkit.host.types import ToolCall, ToolDefinition, ToolOutput

MAX_PAGES = 20


class McpTools:
    def __init__(self, client: Client) -> None:
        self._client = client

    async def list_tools(self) -> Sequence[ToolDefinition]:
        found, cursor = [], None
        for _ in range(MAX_PAGES):
            page = await self._client.list_tools(cursor=cursor)
            found += [ToolDefinition(t.name, t.description or "", t.input_schema) for t in page.tools]
            cursor = page.next_cursor
            if cursor is None:
                return found
        raise RuntimeError("the server's tool list doesn't end")

    async def call(self, call: ToolCall) -> ToolOutput:
        result = await self._client.call_tool(call.name, dict(call.arguments))
        if not isinstance(result, CallToolResult) or not all(isinstance(c, TextContent) for c in result.content):
            raise RuntimeError(f"{call.name} returned something other than text")
        return ToolOutput("\n".join(block.text for block in result.content), bool(result.is_error))
