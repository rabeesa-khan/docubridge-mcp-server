"""Manual smoke test for the DocuBridge MCP server over stdio.

Run with: python debug_client.py
"""

import asyncio
import sys
import traceback

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from server.docs import PROJECT_ROOT


async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "server.main"],
        cwd=str(PROJECT_ROOT),
    )

    checks = [
        ("search_docs", {"query": "How do I rotate an API key?", "limit": 3}),
        ("list_sections", {"path": "docs/api-authentication.md"}),
        ("read_section", {"path": "docs/api-authentication.md", "heading": "Rotating an API Key"}),
        ("read_doc", {"path": "docs/api-authentication.md"}),
        ("read_doc", {"path": "../README.md"}),
    ]

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("\nConnected to DocuBridge MCP!\n")

            for tool_name, arguments in checks:
                print(f"\nTesting: {tool_name} {arguments}")
                try:
                    result = await session.call_tool(tool_name, arguments)
                    print("is_error:", result.is_error)
                    print("content:", [getattr(block, "text", "") for block in result.content][:2])
                except Exception:
                    traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
