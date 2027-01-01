"""Read-only MCP stdio health check. Never execute a client-supplied command."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from noetic.mcp.clients import SERVER_KEY, server_entry


def validate_config(path: Path, vault: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    expected = server_entry(vault.resolve())
    if not isinstance(data, dict) or not isinstance(data.get("mcpServers"), dict):
        raise ValueError("Missing mcpServers mapping")
    entry = data["mcpServers"].get(SERVER_KEY)
    if not isinstance(entry, dict) or any(entry.get(k) != v for k, v in expected.items()):
        raise ValueError("Noetic launch command or vault arguments differ from mcp-config")


def tool_payload(result):
    if result.is_error:
        raise RuntimeError("MCP tool returned an error")
    if result.structured_content is not None:
        return result.structured_content
    return json.loads(result.content[0].text)


async def probe():
    with TemporaryDirectory() as root:
        params = StdioServerParameters(command=sys.executable,
                                      args=["-m", "noetic.cli", "mcp", "--vault", root])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                resources = await session.list_resources()
                state = await session.read_resource("noetic://status")
                if json.loads(state.contents[0].text)["recent_runs"] != []:
                    raise RuntimeError("Unexpected state in empty vault")
                result = await session.call_tool("inspect_code_safety", {"code": "pass"})
                if not tool_payload(result)["safe"]:
                    raise RuntimeError("Static check failed")
                return len(tools.tools), len(resources.resources)
