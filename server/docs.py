"""Shared helpers for document paths, titles, and Markdown sections."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = (PROJECT_ROOT / "docs").resolve()
INDEX_DIR = PROJECT_ROOT / "index"
INDEX_FILE = INDEX_DIR / "docs_index.json"

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


@dataclass(frozen=True)
class Section:
    level: int
    title: str
    body: str


def extract_title(content: str, file_path: Path | str) -> str:
    """Return the first H1 heading, or a readable title from the file name."""
    for line in content.splitlines():
        match = _HEADING_RE.match(line.strip())
        if match and match.group(1) == "#":
            return match.group(2).strip()
    return Path(file_path).stem.replace("-", " ").title()


def extract_sections(content: str) -> list[dict]:
    """Return all Markdown headings as {"level", "title"} in original order."""
    sections = []
    for line in content.splitlines():
        match = _HEADING_RE.match(line.strip())
        if match:
            sections.append({"level": len(match.group(1)), "title": match.group(2).strip()})
    return sections


def split_sections(content: str) -> list[Section]:
    """Split a document into sections. A section body excludes its heading line."""
    sections: list[Section] = []
    current_title: str | None = None
    current_level = 0
    current_lines: list[str] = []

    def flush() -> None:
        if current_title is not None:
            sections.append(
                Section(current_level, current_title, "\n".join(current_lines).strip())
            )

    for line in content.splitlines():
        match = _HEADING_RE.match(line.strip())
        if match:
            flush()
            current_level = len(match.group(1))
            current_title = match.group(2).strip()
            current_lines = []
        elif current_title is not None:
            current_lines.append(line)

    flush()
    return sections


def normalize_heading(text: str) -> str:
    """Normalize a heading for matching: lowercase, no numbering or extra spaces."""
    text = re.sub(r"^\d+(\.\d+)*[.)]?\s+", "", text.strip())
    text = text.replace("**", "").replace("`", "")
    return " ".join(text.lower().split())


def resolve_doc_path(path: str) -> Path:
    """Validate a relative Markdown path inside docs/ and return the resolved path.

    Raises ValueError for invalid or unsafe paths and FileNotFoundError when
    the document does not exist.
    """
    if not isinstance(path, str) or not path.strip():
        raise ValueError("Document path cannot be empty.")

    requested_path = Path(path.strip())

    if requested_path.is_absolute():
        raise ValueError("Absolute paths are not allowed. Use a relative path such as docs/billing.md.")

    if requested_path.suffix.lower() != ".md":
        raise ValueError("Only Markdown documents are supported. Use a path that ends with .md.")

    try:
        resolved_path = (PROJECT_ROOT / requested_path).resolve()
        resolved_path.relative_to(DOCS_DIR)
    except (ValueError, OSError, RuntimeError):
        raise ValueError(
            "Access outside the docs directory is not allowed. "
            "Use search_docs to find valid document paths."
        )

    if not resolved_path.is_file():
        raise FileNotFoundError(
            f"Document not found: {path}. Use search_docs to find valid document paths."
        )

    return resolved_path


def read_doc_file(path: str) -> tuple[Path, str]:
    """Resolve a document path and return (resolved_path, content)."""
    resolved_path = resolve_doc_path(path)
    content = resolved_path.read_text(encoding="utf-8")
    return resolved_path, content


def relative_doc_path(resolved_path: Path) -> str:
    """Return the POSIX path of a resolved document, relative to the project root."""
    return resolved_path.relative_to(PROJECT_ROOT).as_posix()


def doc_files() -> list[Path]:
    """Return all Markdown files in docs/, sorted by path."""
    return sorted(DOCS_DIR.glob("*.md"))


def compute_source_hash(files: list[Path] | None = None) -> str:
    """Return a stable hash of all documentation files and their content."""
    files = doc_files() if files is None else files
    digest = hashlib.sha256()
    for file_path in files:
        digest.update(file_path.relative_to(DOCS_DIR).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(file_path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def index_is_stale() -> bool:
    """Return True when the index is missing, outdated, or built from other docs."""
    if not INDEX_FILE.is_file():
        return True
    try:
        import json

        data = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    if not isinstance(data, dict) or data.get("version") != 2:
        return True
    return data.get("source_hash") != compute_source_hash()
