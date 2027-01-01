"""Sections tool: list Markdown headings with their levels."""

from __future__ import annotations

from server.docs import (
    extract_sections,
    extract_title,
    read_doc_file,
    relative_doc_path,
)


def list_document_sections(path: str) -> dict:
    """Return all Markdown headings from one exact document, with levels."""
    resolved_path, content = read_doc_file(path)
    sections = extract_sections(content)
    title = extract_title(content, resolved_path)

    return {
        "title": title,
        "path": relative_doc_path(resolved_path),
        "sections": sections,
    }


if __name__ == "__main__":
    print(list_document_sections("docs/api-authentication.md"))
