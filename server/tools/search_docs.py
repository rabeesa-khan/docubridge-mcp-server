
import json
import re
import math
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
INDEX_FILE = PROJECT_ROOT / "index" / "docs_index.json"


STOPWORDS = {
    "how", "do", "i", "the", "a", "an", "is", "are",
    "can", "where", "what", "does", "my", "to", "for",
    "of", "in", "on", "and", "with", "it", "me", "find",
    "get", "about", "your", "their", "this", "that",
    "be", "or", "from", "you", "we", "they"
}


SYNONYMS = {
    "initial": {"first", "start", "started", "getting"},
    "setup": {"start", "started", "getting", "creating"},
    "instructions": {"steps", "guide", "process"},
    "guide": {"instructions", "steps"},
    "begin": {"start", "started", "getting"},
}


ERROR_TERMS = {
    "401", "403", "429", "error",
    "errors", "troubleshoot", "troubleshooting"
}


def tokenize(text: str) -> list[str]:
    """Convert text into lowercase searchable words."""
    words = re.findall(r"\w+", text.lower())
    return [word for word in words if word not in STOPWORDS]


def search_documents(query: str, limit: int = 5) -> list[dict]:
    """Search documentation using weighted keyword relevance."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    limit = max(1, min(limit, 10))

    if not INDEX_FILE.exists():
        raise FileNotFoundError(
            "Document index not found. Run index/build_index.py first."
        )

    documents = json.loads(INDEX_FILE.read_text(encoding="utf-8"))

    query_terms = set(tokenize(query))

    # Expand query with related terms.
    expanded_terms = set(query_terms)

    for term in query_terms:
        expanded_terms.update(SYNONYMS.get(term, set()))

    query_terms = expanded_terms

    if not query_terms:
        return []

    total_documents = len(documents)

    # Calculate how common each query term is across documents.
    document_frequency = Counter()

    for document in documents:
        all_terms = set(
            tokenize(document["title"] + " " + document["content"])
        )

        for term in query_terms.intersection(all_terms):
            document_frequency[term] += 1

    # Rare terms receive more importance than common terms.
    idf = {
        term: math.log(
            1 + (total_documents + 1) /
            (document_frequency[term] + 1)
        )
        for term in query_terms
    }

    results = []

    normalized_query = " ".join(tokenize(query))

    # Check whether the query is related to API errors.
    original_query_terms = set(re.findall(r"\w+", query.lower()))
    query_has_error = bool(
        original_query_terms.intersection(ERROR_TERMS)
    )

    for document in documents:
        title = document["title"]
        content = document["content"]

        title_terms = set(tokenize(title))
        content_counts = Counter(tokenize(content))

        score = 0.0

        # Boost troubleshooting documentation for error queries.
        if (
            query_has_error
            and document["path"] == "docs/troubleshooting.md"
        ):
            score += 5.0

        for term in query_terms:
            if term in title_terms:
                score += idf[term] * 3.0

            if content_counts[term] > 0:
                score += idf[term] * (
                    1 + math.log1p(content_counts[term])
                )

        # Reward an exact phrase match.
        normalized_title = " ".join(tokenize(title))
        normalized_content = " ".join(tokenize(content))

        if normalized_query in normalized_title:
            score += 4.0
        elif normalized_query in normalized_content:
            score += 1.5

        if score == 0:
            continue

        # Find the most relevant line for the snippet.
        best_line = title
        best_line_score = 0.0

        for line in content.splitlines():
            line = line.strip()

            if not line:
                continue

            line_terms = set(tokenize(line))
            matching_terms = query_terms.intersection(line_terms)

            line_score = sum(idf[term] for term in matching_terms)

            if line_score > best_line_score:
                best_line_score = line_score
                best_line = line

        results.append({
            "title": title,
            "path": document["path"],
            "snippet": best_line[:300],
            "score": score
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    # Keep internal ranking scores hidden from MCP clients.
    return [
        {
            "title": item["title"],
            "path": item["path"],
            "snippet": item["snippet"]
        }
        for item in results[:limit]
    ]


if __name__ == "__main__":
    matches = search_documents("401 Unauthorized API error", limit=5)

    for match in matches:
        print(match)
