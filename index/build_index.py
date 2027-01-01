"""Build the local JSON search index from the Markdown documentation."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Make the project importable when run as "python index/build_index.py".
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from server.docs import (  # noqa: E402
    DOCS_DIR,
    INDEX_FILE,
    compute_source_hash,
    doc_files,
    extract_sections,
    extract_title,
    relative_doc_path,
)
from server.text import tokenize  # noqa: E402

INDEX_VERSION = 2


def build_index() -> dict:
    """Read Markdown documents and write a versioned, pre-tokenized index."""
    if not DOCS_DIR.exists():
        raise FileNotFoundError(f"Documentation folder not found: {DOCS_DIR}")

    files = doc_files()
    documents = []

    for file_path in files:
        content = file_path.read_text(encoding="utf-8")
        sections = extract_sections(content)

        documents.append({
            "title": extract_title(content, file_path),
            "path": relative_doc_path(file_path.resolve()),
            "content": content,
            "sections": sections,
            "tokens": {
                "title": tokenize(extract_title(content, file_path)),
                "headings": tokenize(" ".join(section["title"] for section in sections)),
                "body": tokenize(content),
            },
        })

    index = {
        "version": INDEX_VERSION,
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_hash": compute_source_hash(files),
        "documents": documents,
    }

    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    INDEX_FILE.write_text(
        json.dumps(index, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Indexed {len(documents)} documents.")
    print(f"Index saved to: {INDEX_FILE}")

    return index


if __name__ == "__main__":
    build_index()
