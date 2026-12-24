
import asyncio
import traceback

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server_params = StdioServerParameters(
        command=r"C:\Users\Tahir\docubridge-mcp-server\.venv\Scripts\python.exe",
        args=["-m", "server.main"],
        cwd=r"C:\Users\Tahir\docubridge-mcp-server",
    )

    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                print("\nConnected to DocuBridge MCP!\n")

                for tool_name, arguments in [
                    ("read_doc", {
                        "path": "docs/api-authentication.md"
                    }),
                    ("list_sections", {
                        "path": "docs/api-authentication.md"
                    }),
                ]:
                    print(f"\nTesting: {tool_name}")

                    try:
                        result = await session.call_tool(
                            tool_name,
                            arguments
                        )

                        print("is_error:", result.is_error)
                        print("Full Result:", result.model_dump())
                    except Exception:
                        traceback.print_exc()

    except Exception:
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
