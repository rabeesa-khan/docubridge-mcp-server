
from pathlib import Path
import json
import re


# Project root: DocuBridge MCP
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Documentation folder
DOCS_DIR = PROJECT_ROOT / "docs"

# Output index file
INDEX_FILE = PROJECT_ROOT / "index" / "docs_index.json"


def extract_title(content: str, file_path: Path) -> str:
    """Extract the first H1 heading or use the filename."""
    for line in content.splitlines():
        if line.startswith("# "):
            return line[2:].strip()

    return file_path.stem.replace("-", " ").title()


def extract_sections(content: str) -> list[str]:
    """Extract all Markdown headings in their original order."""
    sections = []

    for line in content.splitlines():
        match = re.match(r"^(#{1,6})\s+(.+)$", line.strip())

        if match:
            sections.append(match.group(2).strip())

    return sections


def build_index() -> list[dict]:
    """Read Markdown documents and build a searchable JSON index."""
    documents = []

    if not DOCS_DIR.exists():
        raise FileNotFoundError(f"Documentation folder not found: {DOCS_DIR}")

    for file_path in sorted(DOCS_DIR.glob("*.md")):
        content = file_path.read_text(encoding="utf-8")

        relative_path = file_path.relative_to(PROJECT_ROOT).as_posix()

        document = {
            "title": extract_title(content, file_path),
            "path": relative_path,
            "content": content,
            "sections": extract_sections(content),
        }

        documents.append(document)

    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)

    INDEX_FILE.write_text(
        json.dumps(documents, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Indexed {len(documents)} documents.")
    print(f"Index saved to: {INDEX_FILE}")

    return documents


if __name__ == "__main__":
    build_index()
