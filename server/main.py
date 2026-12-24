
from mcp.server import MCPServer

from server.tools.search_docs import search_documents
from server.tools.read_doc import read_document
from server.tools.list_sections import list_document_sections


# Create the MCP server
mcp = MCPServer(
    "DocuBridge MCP",
    instructions=(
        "DocuBridge provides read-only access to NexaDesk documentation. "
        "Use search_docs to find relevant documents by topic. "
        "Use read_doc when you need the complete contents of a known document. "
        "Use list_sections when you need the headings inside a known document. "
        "Never assume a document contains information until you retrieve it."
    ),
)


@mcp.tool()
def search_docs(query: str, limit: int = 5) -> list[dict]:
    """Search NexaDesk documentation by keyword or topic.

    Use this tool when you need to locate relevant documentation.
    Returns document titles, exact relative paths, and short snippets.
    Limit defaults to 5 and cannot exceed 10.
    """
    return search_documents(query, limit)


@mcp.tool(structured_output=False)
def read_doc(path: str) -> dict:
    """Read the complete contents of one NexaDesk Markdown document.

    Use this when you know the exact document path or need its full content.
    This tool does not search for documents.
    Only paths inside the docs directory are allowed.
    """
    return read_document(path)


@mcp.tool(structured_output=False)
def list_sections(path: str) -> dict:
    """List all Markdown headings in one NexaDesk document.

    Use this when you need to discover the topics or sections
    inside a document without reading its complete contents.
    Requires the exact relative document path.
    """
    return list_document_sections(path)


if __name__ == "__main__":
    mcp.run()
