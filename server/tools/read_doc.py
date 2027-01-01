"""Read tool: read a whole document or one section of it."""

from __future__ import annotations

from server.docs import (
    extract_title,
    normalize_heading,
    read_doc_file,
    relative_doc_path,
    split_sections,
)


def read_document(path: str, section: str | None = None) -> dict:
    """Read one Markdown document, or one named section of it."""
    resolved_path, content = read_doc_file(path)
    title = extract_title(content, resolved_path)

    if section is None:
        return {
            "title": title,
            "path": relative_doc_path(resolved_path),
            "content": content,
        }

    return read_section_from_content(path, content, title, resolved_path, section)


def read_section_from_content(
    path: str,
    content: str,
    title: str,
    resolved_path,
    section: str,
) -> dict:
    """Return one section selected by heading text."""
    if not isinstance(section, str) or not section.strip():
        raise ValueError("Section name cannot be empty.")

    sections = split_sections(content)
    wanted = normalize_heading(section)

    # Remove the top-level title section: only real sections are selectable.
    candidates = [item for item in sections if not (item.level == 1 and item.title == title)]
    if not candidates:
        candidates = sections

    matches = [item for item in candidates if normalize_heading(item.title) == wanted]

    if not matches:
        partial = [item for item in candidates if wanted in normalize_heading(item.title)]
        if len(partial) == 1:
            matches = partial
        elif len(partial) > 1:
            names = ", ".join(f"'{item.title}'" for item in partial)
            raise ValueError(
                f"Section name '{section}' is ambiguous. Matching sections: {names}."
            )

    if not matches:
        available = ", ".join(f"'{item.title}'" for item in candidates)
        raise ValueError(
            f"Section not found: {section}. Available sections: {available}."
        )

    chosen = matches[0]
    body = chosen.body if chosen.body else ""
    heading_line = f"{'#' * chosen.level} {chosen.title}"
    section_content = f"{heading_line}\n\n{body}".strip() if body else heading_line

    return {
        "title": title,
        "path": relative_doc_path(resolved_path),
        "heading": chosen.title,
        "level": chosen.level,
        "content": section_content,
    }


def read_section(path: str, heading: str) -> dict:
    """Read one named section from one document."""
    return read_document(path, section=heading)


if __name__ == "__main__":
    result = read_document("docs/api-authentication.md")
    print(result["title"])
    print(result["content"])
