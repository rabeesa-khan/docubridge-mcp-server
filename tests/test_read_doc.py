
from pathlib import Path

import pytest

from server.tools.read_doc import read_document


def test_read_existing_document():
    result = read_document("docs/api-authentication.md")

    assert result["title"] == "API Authentication"
    assert result["path"] == "docs/api-authentication.md"
    assert "content" in result
    assert len(result["content"]) > 0


def test_read_missing_document():
    with pytest.raises(FileNotFoundError):
        read_document("docs/nonexistent.md")


def test_read_rejects_empty_path():
    with pytest.raises(ValueError):
        read_document("")


def test_read_rejects_path_outside_docs():
    with pytest.raises(ValueError):
        read_document("../README.md")


def test_read_rejects_absolute_path():
    absolute_path = str(
        Path(__file__).resolve().parents[1]
        / "docs"
        / "api-authentication.md"
    )

    with pytest.raises(ValueError):
        read_document(absolute_path)
