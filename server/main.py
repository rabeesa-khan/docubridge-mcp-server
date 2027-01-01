"""DocuBridge MCP server entry point."""

from __future__ import annotations

from mcp.server import MCPServer

from server.tools.list_sections import list_document_sections
from server.tools.read_doc import read_document
from server.tools.search_docs import search_documents


mcp = MCPServer(
    "DocuBridge MCP",
    instructions=(
        "DocuBridge provides read-only access to NexaDesk documentation. "
        "Use search_docs to find relevant documents by topic. "
        "Use list_sections to see the headings and levels inside a known document. "
        "Use read_section to read one heading inside a known document when you do not need the full text. "
        "Use read_doc when you need the complete contents of a known document. "
        "An empty search result means no document matched; try different keywords. "
        "Never assume a document contains information until you retrieve it."
    ),
)


@mcp.tool()
def search_docs(query: str, limit: int = 5, path: str | None = None) -> list[dict]:
    """Search NexaDesk documentation by keyword or topic.

    Use this tool when you need to locate relevant documentation.
    Returns document titles, exact relative paths, and short snippets.
    Limit defaults to 5 and cannot exceed 10.
    Optional path filters results to one document (docs/billing.md) or folder (docs).
    An empty list means no document matched; try different keywords.
    """
    return search_documents(query, limit, path)


@mcp.tool(structured_output=False)
def read_doc(path: str) -> dict:
    """Read the complete contents of one NexaDesk Markdown document.

    Use this when you know the exact document path or need its full content.
    To save context, prefer list_sections and read_section for long documents.
    This tool does not search for documents.
    Only paths inside the docs directory are allowed.
    """
    return read_document(path)


@mcp.tool(structured_output=False)
def read_section(path: str, heading: str) -> dict:
    """Read one named section of a NexaDesk Markdown document.

    Use list_sections first to find the heading text.
    Matching ignores case, surrounding spaces, and leading numbering.
    Only paths inside the docs directory are allowed.
    """
    return read_document(path, section=heading)


@mcp.tool(structured_output=False)
def list_sections(path: str) -> dict:
    """List all Markdown headings and their levels in one NexaDesk document.

    Use this when you need to discover the topics or sections
    inside a document without reading its complete contents.
    Requires the exact relative document path.
    """
    return list_document_sections(path)


def main() -> None:
    """Run the server over the default stdio transport."""
    mcp.run()


if __name__ == "__main__":
    main()
