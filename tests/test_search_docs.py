import pytest

from server.docs import INDEX_FILE
from server.tools.search_docs import search_documents


def test_search_returns_matching_document():
    results = search_documents("create an API key", limit=5)

    assert len(results) > 0
    assert results[0]["path"] == "docs/api-authentication.md"


def test_search_returns_required_fields():
    results = search_documents("billing", limit=5)

    assert len(results) > 0

    for result in results:
        assert set(result) == {"title", "path", "snippet"}
        assert isinstance(result["snippet"], str)
        assert result["snippet"]


def test_search_rejects_empty_query():
    with pytest.raises(ValueError):
        search_documents("")


def test_search_rejects_invalid_limit_type():
    with pytest.raises(ValueError):
        search_documents("billing", limit="five")


def test_search_limits_results_to_ten():
    results = search_documents("NexaDesk", limit=20)

    assert len(results) <= 10


def test_search_limit_has_lower_bound():
    results = search_documents("NexaDesk", limit=0)

    assert len(results) == 1


def test_search_returns_empty_list_for_stopword_only_query():
    assert search_documents("how do i the") == []


def test_search_returns_no_results_for_unknown_topic():
    assert search_documents("What is the refund policy for unused credits?") == []


def test_search_handles_synonyms():
    results = search_documents("how much does billing cost?")

    assert results
    assert results[0]["path"] == "docs/billing.md"


def test_search_handles_small_typo():
    results = search_documents("biling plan")

    assert results
    assert results[0]["path"] == "docs/billing.md"


def test_search_snippet_is_plain_text():
    results = search_documents("How do I create an API key?", limit=3)

    snippet = results[0]["snippet"]

    assert snippet
    assert len(snippet) <= 303
    assert "\n" not in snippet
    assert "|" not in snippet
    assert "```" not in snippet
    assert not snippet.startswith("#")


def test_search_filters_by_document_path():
    results = search_documents("API key", path="docs/api-authentication.md", limit=10)

    assert results
    assert all(result["path"] == "docs/api-authentication.md" for result in results)


def test_search_filters_by_folder_path():
    results = search_documents("support", path="docs", limit=10)

    assert results
    assert all(result["path"].startswith("docs/") for result in results)


def test_search_rejects_unknown_path_filter():
    with pytest.raises(ValueError):
        search_documents("billing", path="docs/missing.md")


def test_search_rejects_empty_path_filter():
    with pytest.raises(ValueError):
        search_documents("billing", path="  ")


def test_search_reads_current_index_data():
    # The index must exist and contain tokenized fields.
    import json

    data = json.loads(INDEX_FILE.read_text(encoding="utf-8"))

    assert data["version"] == 2
    assert all("tokens" in document for document in data["documents"])
