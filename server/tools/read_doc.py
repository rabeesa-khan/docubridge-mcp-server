
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = (PROJECT_ROOT / "docs").resolve()


def read_document(path: str) -> dict:
    """Read one Markdown document using its exact relative path."""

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

    title = resolved_path.stem.replace("-", " ").title()

    for line in content.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            break

    return {
        "title": title,
        "path": resolved_path.relative_to(PROJECT_ROOT).as_posix(),
        "content": content,
    }


if __name__ == "__main__":
    result = read_document("docs/api-authentication.md")
    print(result["title"])
    print(result["content"])
