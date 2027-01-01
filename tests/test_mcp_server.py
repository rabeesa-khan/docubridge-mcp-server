import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from server.docs import PROJECT_ROOT


async def _call_tools():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "server.main"],
        cwd=str(PROJECT_ROOT),
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            tool_names = {tool.name for tool in tools.tools}

            results = {}
            arguments = {
                "search_docs": {"query": "How do I create an API key?", "limit": 3},
                "read_doc": {"path": "docs/api-authentication.md"},
                "list_sections": {"path": "docs/api-authentication.md"},
                "read_section": {
                    "path": "docs/api-authentication.md",
                    "heading": "Creating an API Key",
                },
            }

            for name, payload in arguments.items():
                results[name] = await session.call_tool(name, payload)

            bad_path = await session.call_tool("read_doc", {"path": "../README.md"})
            bad_section = await session.call_tool(
                "read_section",
                {"path": "docs/billing.md", "heading": "Does Not Exist"},
            )

            return tool_names, results, bad_path, bad_section


def _payload_text(result):
    return "\n".join(
        getattr(block, "text", "") for block in result.content
    )


def test_mcp_server_exposes_all_tools_and_returns_data():
    tool_names, results, bad_path, bad_section = asyncio.run(_call_tools())

    assert {"search_docs", "read_doc", "list_sections", "read_section"} <= tool_names

    for name, result in results.items():
        assert result.is_error is False, f"{name} returned an error"
        assert _payload_text(result).strip(), f"{name} returned no content"

    assert "docs/api-authentication.md" in _payload_text(results["search_docs"])
    assert "Creating an API Key" in _payload_text(results["list_sections"])
    assert "Developer Settings" in _payload_text(results["read_section"])

    assert bad_path.is_error is True
    assert bad_section.is_error is True
