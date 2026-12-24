
from pathlib import Path
import re


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = (PROJECT_ROOT / "docs").resolve()


def list_document_sections(path: str) -> dict:
    """Return all Markdown headings from one exact document."""

    if not isinstance(path, str) or not path.strip():
        raise ValueError("Document path cannot be empty.")

    requested_path = Path(path)

    if requested_path.is_absolute():
        raise ValueError("Absolute paths are not allowed.")

    if requested_path.suffix.lower() != ".md":
        raise ValueError("Only Markdown documents are supported.")

    try:
        resolved_path = (PROJECT_ROOT / requested_path).resolve()
        resolved_path.relative_to(DOCS_DIR)
    except (ValueError, OSError, RuntimeError):
        raise ValueError("Access outside the docs directory is not allowed.")

    if not resolved_path.is_file():
        raise FileNotFoundError(f"Document not found: {path}")

    content = resolved_path.read_text(encoding="utf-8")

    sections = []

    for line in content.splitlines():
        match = re.match(r"^#{1,6}\s+(.+)$", line.strip())

        if match:
            sections.append(match.group(1).strip())

    title = sections[0] if sections else resolved_path.stem.replace("-", " ").title()

    return {
        "title": title,
        "path": resolved_path.relative_to(PROJECT_ROOT).as_posix(),
        "sections": sections,
    }


if __name__ == "__main__":
    print(list_document_sections("docs/api-authentication.md"))
