from pathlib import Path

import pytest

from server.tools.read_doc import read_document, read_section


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


def test_read_rejects_non_markdown_file():
    with pytest.raises(ValueError):
        read_document("docs/docs_index.json")


def test_read_section_returns_only_that_section():
    result = read_section("docs/api-authentication.md", "Creating an API Key")

    assert result["path"] == "docs/api-authentication.md"
    assert result["heading"] == "Creating an API Key"
    assert result["level"] == 2
    assert result["content"].startswith("## Creating an API Key")
    assert "Developer Settings" in result["content"]
    assert "Revoking an API Key" not in result["content"]


def test_read_section_ignores_case_and_numbering():
    result = read_document(
        "docs/tool-contracts.md", section="search_docs"
    )

    assert result["heading"].endswith("search_docs")
    assert "Purpose:" in result["content"]


def test_read_section_accepts_unique_partial_heading():
    result = read_section("docs/billing.md", "Cancelling")

    assert result["heading"] == "Cancelling a Subscription"


def test_read_section_rejects_ambiguous_heading():
    with pytest.raises(ValueError, match="ambiguous"):
        read_section("docs/api-authentication.md", "API Key")


def test_read_section_rejects_unknown_heading():
    with pytest.raises(ValueError, match="Section not found"):
        read_section("docs/billing.md", "Refund Policy")


def test_read_section_rejects_empty_heading():
    with pytest.raises(ValueError):
        read_section("docs/billing.md", "   ")


def test_read_section_rejects_path_outside_docs():
    with pytest.raises(ValueError):
        read_section("../README.md", "Billing")
