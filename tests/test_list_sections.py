import pytest

from server.tools.list_sections import list_document_sections


def test_list_sections_returns_headings():
    result = list_document_sections("docs/api-authentication.md")

    assert result["title"] == "API Authentication"
    assert result["path"] == "docs/api-authentication.md"
    assert len(result["sections"]) > 0


def test_list_sections_contains_expected_heading():
    result = list_document_sections("docs/api-authentication.md")

    assert {"level": 2, "title": "Creating an API Key"} in result["sections"]


def test_list_sections_includes_levels_in_order():
    result = list_document_sections("docs/api-authentication.md")

    sections = result["sections"]

    assert sections[0] == {"level": 1, "title": "API Authentication"}
    assert all(1 <= section["level"] <= 6 for section in sections)
    titles = [section["title"] for section in sections]
    assert titles.index("Overview") < titles.index("Revoking an API Key")


def test_list_sections_missing_document():
    with pytest.raises(FileNotFoundError):
        list_document_sections("docs/missing.md")


def test_list_sections_rejects_empty_path():
    with pytest.raises(ValueError):
        list_document_sections("")


def test_list_sections_rejects_outside_path():
    with pytest.raises(ValueError):
        list_document_sections("../README.md")
