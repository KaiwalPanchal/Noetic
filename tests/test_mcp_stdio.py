"""Protocol tests against real stdio child processes, no desktop clients required."""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import pytest

from noetic.mcp.clients import write_client
from noetic.mcp.diagnostics import tool_payload, validate_config


def test_stdio_session(vault):
    from noetic.knowledge.notes import set_status
    source = Path(__file__).resolve().parents[1] / "examples/frameworks/steal-like-an-artist.md"
    note = vault / "frameworks" / source.name
    text = source.read_text(encoding="utf-8")
    if not text.startswith("---"):
        text = "---\nstatus: pending_review\n---\n" + text
    note.write_text(text, encoding="utf-8")
    set_status(note, "approved")
    thread = vault / "draft.md"
    thread.write_bytes((source.parents[2] / "demo/sample_thread.md").read_bytes())

    async def check():
        params = StdioServerParameters(command=sys.executable,
            args=["-m", "noetic.cli", "mcp", "--vault", str(vault)], env={"NOETIC_LIMINAL_URL": ""})
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                init = await session.initialize()
                assert init.capabilities.tools and init.capabilities.resources
                resources = {str(r.uri).rstrip("/") for r in (await session.list_resources()).resources}
                assert len(resources) == 7
                for uri in resources:
                    assert (await session.read_resource(uri)).contents
                uri = f"noetic://frameworks/{note.stem}"
                assert (await session.read_resource(uri)).contents[0].text == note.read_text(encoding="utf-8")
                calls = {
                    "validate_thread": {"file_path": str(thread)},
                    "inspect_code_safety": {"code": "pass"},
                    "check_json_schema": {"data": {}, "schema_name": "thread"},
                    "get_active_stances": {}, "list_projects": {}, "get_briefing": {},
                    "check_taste": {"text": text[:100]}, "recall": {"question": "framework"},
                    "get_framework": {"slug": note.stem}, "stack_frameworks": {"slugs": [note.stem]},
                    "audit_against_frameworks": {"diff_or_text": text[:100], "frameworks": [note.stem]},
                }
                assert {t.name for t in (await session.list_tools()).tools} == set(calls)
                results = {k: tool_payload(await session.call_tool(k, args)) for k, args in calls.items()}
                assert results["validate_thread"]["total_tweets"] > 0
                assert results["inspect_code_safety"]["safe"]
                assert results["check_json_schema"]["valid"] is False
                assert results["recall"]["source"] == "vault-grep"
                assert results["get_framework"]["ok"]
                assert results["stack_frameworks"]["active_frameworks"] == [note.stem]
                assert results["audit_against_frameworks"]["ok"]
                assert (await session.call_tool("validate_thread", {})).is_error
                denied = await session.call_tool("inspect_code_safety", {"code": "import subprocess"})
                assert not tool_payload(denied)["safe"]
                note.write_text(text + "changed", encoding="utf-8")
                assert not tool_payload(await session.call_tool("get_framework", {"slug": note.stem}))["ok"]
    asyncio.run(asyncio.wait_for(check(), timeout=60))


def test_invalid_json_then_disconnect(tmp_path):
    from mcp.types import LATEST_PROTOCOL_VERSION

    async def check():
        process = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "noetic.cli", "mcp", "--vault", str(tmp_path),
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE)
        try:
            init = {"jsonrpc": "2.0", "method": "initialize", "id": 1, "params": {
                "protocolVersion": LATEST_PROTOCOL_VERSION, "capabilities": {},
                "clientInfo": {"name": "noetic-check", "version": "1"}}}
            process.stdin.write(b"{\n" + json.dumps(init).encode() + b"\n")
            await process.stdin.drain()
            message = json.loads(await process.stdout.readline())
            if "error" in message:
                message = json.loads(await process.stdout.readline())
            assert message["id"] == 1 and "capabilities" in message["result"]
            process.stdin.close()
            assert await process.wait() == 0
        finally:
            if process.returncode is None:
                process.kill()
                await process.wait()

    asyncio.run(asyncio.wait_for(check(), timeout=30))


def test_diagnostics_timeout_and_mapping(tmp_path):
    folder = tmp_path.resolve()
    config = write_client("claude-code", folder).path
    validate_config(config, folder)
    with pytest.raises(ValueError):
        validate_config(config, folder / "other")
    result = subprocess.run([sys.executable, "-m", "noetic.cli", "mcp-test", "--timeout", "0.001"],
                            text=True, capture_output=True, timeout=30)
    assert result.returncode == 1 and "timed out" in result.stdout
