
import pytest

from server.tools.list_sections import list_document_sections


def test_list_sections_returns_headings():
    result = list_document_sections(
        "docs/api-authentication.md"
    )

    assert result["title"] == "API Authentication"
    assert result["path"] == "docs/api-authentication.md"
    assert len(result["sections"]) > 0


def test_list_sections_contains_expected_heading():
    result = list_document_sections(
        "docs/api-authentication.md"
    )

    assert "Creating an API Key" in result["sections"]


def test_list_sections_missing_document():
    with pytest.raises(FileNotFoundError):
        list_document_sections("docs/missing.md")


def test_list_sections_rejects_empty_path():
    with pytest.raises(ValueError):
        list_document_sections("")


def test_list_sections_rejects_outside_path():
    with pytest.raises(ValueError):
        list_document_sections("../README.md")
