
import pytest

from server.tools.search_docs import search_documents


def test_search_returns_matching_document():
    results = search_documents("create an API key", limit=5)

    assert len(results) > 0
    assert results[0]["path"] == "docs/api-authentication.md"


def test_search_returns_required_fields():
    results = search_documents("billing", limit=5)

    assert len(results) > 0

    for result in results:
        assert "title" in result
        assert "path" in result
        assert "snippet" in result


def test_search_rejects_empty_query():
    with pytest.raises(ValueError):
        search_documents("")


def test_search_rejects_invalid_limit_type():
    with pytest.raises(ValueError):
        search_documents("billing", limit="five")


def test_search_limits_results_to_ten():
    results = search_documents("NexaDesk", limit=20)

    assert len(results) <= 10
