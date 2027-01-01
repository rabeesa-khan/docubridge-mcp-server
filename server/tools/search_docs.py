"""Search tool: weighted field ranking, cached index, snippets, and path filter."""

from __future__ import annotations

import json
import math
import re
import threading
from collections import Counter
from pathlib import PurePosixPath

from server.docs import INDEX_FILE
from server.text import (
    STOPWORDS,
    normalize_phrase,
    raw_words,
    tokenize,
    tokenize_with_synonyms,
    stem,
    word_variants,
)

# Field weights for ranking. A term in the title is stronger than in the body.
FIELD_WEIGHTS = {"title": 3.0, "headings": 2.0, "body": 1.0}

# BM25 parameters.
K1 = 1.5
B = 0.75

# Weight for terms added by synonym expansion.
SYNONYM_WEIGHT = 0.5

# Phrase match bonuses.
PHRASE_TITLE_BONUS = 3.0
PHRASE_BODY_BONUS = 1.0

MAX_SNIPPET_LENGTH = 300

# A document must match at least this share of informative query words.
MIN_COVERAGE = 0.5

_INDEX_LOCK = threading.Lock()
_INDEX_CACHE: dict = {"key": None, "data": None}

_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_HEADING_RE = re.compile(r"^#{1,6}\s+")
_LIST_MARKER_RE = re.compile(r"^(?:[-*+]\s+|\d+[.)]\s+|>\s*)+")
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*|__(.+?)__")
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")
_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_TABLE_SEPARATOR_RE = re.compile(r"^\s*\|?[\s:|-]+\|?\s*$")


def _load_index() -> dict:
    """Load the index and cache it. Reload only when the file changes."""
    if not INDEX_FILE.exists():
        raise FileNotFoundError(
            "Document index not found. Run index/build_index.py first."
        )

    stat = INDEX_FILE.stat()
    key = (str(INDEX_FILE), stat.st_mtime_ns, stat.st_size)

    with _INDEX_LOCK:
        if _INDEX_CACHE["key"] == key and _INDEX_CACHE["data"] is not None:
            return _INDEX_CACHE["data"]

        data = json.loads(INDEX_FILE.read_text(encoding="utf-8"))

        if not isinstance(data, dict) or data.get("version") != 2:
            raise RuntimeError(
                "Document index is outdated. Run index/build_index.py to rebuild it."
            )

        _INDEX_CACHE["key"] = key
        _INDEX_CACHE["data"] = data
        return data


def clear_index_cache() -> None:
    """Drop the cached index. Used by tests."""
    with _INDEX_LOCK:
        _INDEX_CACHE["key"] = None
        _INDEX_CACHE["data"] = None


def _clean_snippet_line(line: str) -> str:
    """Remove Markdown noise from one line for display."""
    text = line.strip()
    if not text or _FENCE_RE.match(text) or _TABLE_SEPARATOR_RE.match(text):
        return ""
    text = re.sub(r"^\|", "", text)
    text = re.sub(r"\|$", "", text)
    text = text.replace("|", " ")
    text = _HEADING_RE.sub("", text)
    text = _LIST_MARKER_RE.sub("", text)
    text = _LINK_RE.sub(r"\1", text)
    text = _INLINE_CODE_RE.sub(r"\1", text)
    text = _BOLD_RE.sub(lambda m: m.group(1) or m.group(2), text)
    return " ".join(text.split())


def _build_snippet(content: str, title: str, weights: dict[str, float]) -> str:
    """Choose the best matching line, add one line of context, and clean it."""
    lines = content.splitlines()
    candidates: list[tuple[float, int, str]] = []
    in_fence = False

    for index, raw_line in enumerate(lines):
        stripped = raw_line.strip()
        if _FENCE_RE.match(stripped):
            in_fence = not in_fence
            continue
        if in_fence or not stripped:
            continue

        cleaned = _clean_snippet_line(raw_line)
        if not cleaned:
            continue

        line_terms = set(tokenize(cleaned))
        score = sum(weights.get(term, 0.0) for term in line_terms)
        if score > 0:
            # Prefer full sentences over headings.
            if not _HEADING_RE.match(stripped):
                score += 0.25
            candidates.append((score, index, cleaned))

    if not candidates:
        first = _clean_snippet_line(title) or title
        return first[:MAX_SNIPPET_LENGTH]

    candidates.sort(key=lambda item: (-item[0], item[1]))
    _, best_index, best_line = candidates[0]

    # Add the next non-empty line as short context when it is plain text.
    context = ""
    for next_index in range(best_index + 1, min(best_index + 3, len(lines))):
        raw_next = lines[next_index].strip()
        if not raw_next or _FENCE_RE.match(raw_next) or _HEADING_RE.match(raw_next):
            break
        cleaned_next = _clean_snippet_line(raw_next)
        if cleaned_next and not _TABLE_SEPARATOR_RE.match(raw_next):
            context = cleaned_next
            break

    snippet = best_line
    if context and len(best_line) + len(context) + 3 <= MAX_SNIPPET_LENGTH:
        snippet = f"{best_line} {context}"

    if len(snippet) > MAX_SNIPPET_LENGTH:
        snippet = snippet[: MAX_SNIPPET_LENGTH - 3].rstrip() + "..."

    return snippet


def _weighted_terms(query: str) -> tuple[dict[str, float], list[str]]:
    """Return term -> weight (with synonyms) and the stemmed phrase tokens."""
    phrase_tokens = normalize_phrase(query)
    original = set(phrase_tokens)
    weights = {
        term: (1.0 if term in original else SYNONYM_WEIGHT)
        for term in tokenize_with_synonyms(query)
    }
    return weights, phrase_tokens


def _vocabulary(documents: list[dict]) -> set[str]:
    vocabulary: set[str] = set()
    for document in documents:
        for field in FIELD_WEIGHTS:
            vocabulary.update(document.get("tokens", {}).get(field, []))
    return vocabulary


def _one_edit_apart(left: str, right: str) -> bool:
    """Return True when two terms differ by one insertion, deletion, or change."""
    if left == right:
        return True
    if abs(len(left) - len(right)) > 1:
        return False
    if len(left) > len(right):
        left, right = right, left
    if len(left) == len(right):
        return sum(1 for a, b in zip(left, right) if a != b) == 1

    i = j = 0
    skipped = False
    while i < len(left) and j < len(right):
        if left[i] == right[j]:
            i += 1
            j += 1
        elif skipped:
            return False
        else:
            skipped = True
            j += 1
    return True


def _fuzzy_weights(weights: dict[str, float], documents: list[dict]) -> dict[str, float]:
    """Map unknown query terms to close vocabulary terms for a typo fallback."""
    vocabulary = _vocabulary(documents)
    fuzzy: dict[str, float] = {}
    for term, weight in weights.items():
        if term in vocabulary or len(term) < 4:
            continue
        matches = [word for word in vocabulary if len(word) >= 4 and _one_edit_apart(term, word)]
        for match in matches:
            fuzzy[match] = max(fuzzy.get(match, 0.0), weight * 0.6)
    return fuzzy


def _contains_phrase(terms: list[str], phrase: list[str]) -> bool:
    if not phrase or len(phrase) > len(terms):
        return False
    size = len(phrase)
    return any(terms[i : i + size] == phrase for i in range(len(terms) - size + 1))


def _score_documents(
    documents: list[dict],
    weights: dict[str, float],
    phrase_tokens: list[str],
    coverage_groups: list[tuple[str, set[str]]] | None = None,
) -> list[dict]:
    """Rank documents with BM25 over weighted fields.

    coverage_groups holds one set of term variants for each non-stopword in the
    query. When given, a document must match enough informative words: words
    that are unknown or that appear in fewer than half of the documents.
    """
    total_documents = len(documents)
    if total_documents == 0 or not weights:
        return []

    term_set = set(weights)
    coverage_terms = set()
    for _, group in coverage_groups or []:
        coverage_terms.update(group)
    all_terms = term_set | coverage_terms

    # Document frequency: how many documents contain each term anywhere.
    document_frequency: Counter = Counter()
    document_fields: list[tuple[list[str], list[str], list[str]]] = []
    document_term_sets: list[set[str]] = []
    lengths: list[float] = []

    for document in documents:
        tokens = document.get("tokens", {})
        title_tokens = tokens.get("title", [])
        heading_tokens = tokens.get("headings", [])
        body_tokens = tokens.get("body", [])
        document_fields.append((title_tokens, heading_tokens, body_tokens))

        present_in_document = set(title_tokens) | set(heading_tokens) | set(body_tokens)
        document_term_sets.append(present_in_document)
        for term in all_terms.intersection(present_in_document):
            document_frequency[term] += 1

        weighted_length = (
            FIELD_WEIGHTS["title"] * len(title_tokens)
            + FIELD_WEIGHTS["headings"] * len(heading_tokens)
            + FIELD_WEIGHTS["body"] * len(body_tokens)
        )
        lengths.append(weighted_length)

    average_length = (sum(lengths) / total_documents) if total_documents else 1.0
    if average_length <= 0:
        average_length = 1.0

    idf = {
        term: math.log(1 + (total_documents - document_frequency.get(term, 0) + 0.5) / (document_frequency.get(term, 0) + 0.5))
        for term in term_set
    }

    # Build the informative query groups before scoring documents.
    informative_groups: list[set[str]] = []
    for base_term, group in coverage_groups or []:
        if document_frequency.get(base_term, 0) < total_documents / 2:
            informative_groups.append(group)

    scored = []
    for document, (title_tokens, heading_tokens, body_tokens), doc_length, doc_terms in zip(
        documents, document_fields, lengths, document_term_sets
    ):
        if informative_groups:
            matched_groups = sum(
                1 for group in informative_groups if group.intersection(doc_terms)
            )
            if matched_groups / len(informative_groups) < MIN_COVERAGE:
                continue

        title_counts = Counter(title_tokens)
        heading_counts = Counter(heading_tokens)
        body_counts = Counter(body_tokens)

        score = 0.0

        for term, weight in weights.items():
            term_idf = idf.get(term, 0.0)
            if term_idf <= 0:
                continue

            frequency = (
                FIELD_WEIGHTS["title"] * title_counts.get(term, 0)
                + FIELD_WEIGHTS["headings"] * heading_counts.get(term, 0)
                + FIELD_WEIGHTS["body"] * body_counts.get(term, 0)
            )
            if frequency <= 0:
                continue

            numerator = frequency * (K1 + 1)
            denominator = frequency + K1 * (1 - B + B * doc_length / average_length)
            score += weight * term_idf * numerator / denominator

        # Reward an exact phrase match in the title or body.
        if phrase_tokens:
            if _contains_phrase(title_tokens, phrase_tokens):
                score += PHRASE_TITLE_BONUS
            elif _contains_phrase(body_tokens, phrase_tokens):
                score += PHRASE_BODY_BONUS

        if score > 0:
            scored.append({"document": document, "score": score})

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored


def _normalize_filter(path_filter: str | None) -> str | None:
    if path_filter is None:
        return None
    if not isinstance(path_filter, str) or not path_filter.strip():
        raise ValueError("Path filter cannot be empty when provided.")
    return PurePosixPath(path_filter.strip().replace("\\", "/")).as_posix().rstrip("/")


def _matches_filter(document_path: str, path_filter: str | None) -> bool:
    if path_filter is None:
        return True
    return document_path == path_filter or document_path.startswith(path_filter + "/")


def search_documents(query: str, limit: int = 5, path: str | None = None) -> list[dict]:
    """Search documentation and return ranked titles, paths, and snippets."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    limit = max(1, min(limit, 10))

    path_filter = _normalize_filter(path)

    # Return an empty list when the query has only stopwords.
    if not any(word not in STOPWORDS for word in raw_words(query)):
        return []

    index = _load_index()
    documents = index.get("documents", [])

    if path_filter is not None:
        documents = [document for document in documents if _matches_filter(document["path"], path_filter)]
        if not documents:
            raise ValueError(
                f"No indexed document matches the path filter: {path_filter}. "
                "Use an exact path such as docs/billing.md or a folder such as docs."
            )

    weights, phrase_tokens = _weighted_terms(query)
    if not weights:
        return []

    coverage_groups = [
        (stem(word), word_variants(word))
        for word in raw_words(query)
        if word not in STOPWORDS
    ]

    scored = _score_documents(documents, weights, phrase_tokens, coverage_groups)
    snippet_weights = weights

    # Typo fallback: try again with close vocabulary terms when nothing matched.
    if not scored:
        fuzzy = _fuzzy_weights(weights, documents)
        if fuzzy:
            scored = _score_documents(documents, fuzzy, [])
            snippet_weights = fuzzy

    results = []
    for item in scored[:limit]:
        document = item["document"]
        results.append({
            "title": document["title"],
            "path": document["path"],
            "snippet": _build_snippet(document["content"], document["title"], snippet_weights),
        })

    return results


if __name__ == "__main__":
    matches = search_documents("401 Unauthorized API error", limit=5)

    for match in matches:
        print(match)
