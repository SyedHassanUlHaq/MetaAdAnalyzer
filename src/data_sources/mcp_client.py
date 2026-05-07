"""Generic MCP client — connects to any upstream MCP server via stdio."""

from __future__ import annotations

import json
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def list_tools(command: str, args: list[str], env: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Discover all tools exposed by an upstream MCP server."""
    server_params = StdioServerParameters(command=command, args=args, env=env)

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            return [
                {
                    "name": tool.name,
                    "description": tool.description or "",
                    "input_schema": tool.inputSchema,
                }
                for tool in result.tools
            ]


async def call_tool(
    command: str,
    args: list[str],
    tool_name: str,
    tool_args: dict[str, Any],
    env: dict[str, str] | None = None,
) -> str:
    """Connect to an upstream MCP server, call one of its tools, and return the text result."""
    server_params = StdioServerParameters(command=command, args=args, env=env)

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, tool_args)

    parts: list[str] = []
    for item in result.content:
        if hasattr(item, "text"):
            parts.append(item.text)
        elif hasattr(item, "data"):
            # image or binary — encode as note
            parts.append(f"[binary content: {item.type}]")
    return "\n".join(parts) if parts else json.dumps({"status": "ok", "raw": str(result)})
