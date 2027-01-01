"""Text processing for search: tokenizing, light stemming, and synonyms."""

from __future__ import annotations

import re

STOPWORDS = {
    "how", "do", "i", "the", "a", "an", "is", "are",
    "can", "where", "what", "does", "my", "to", "for",
    "of", "in", "on", "and", "with", "it", "me", "find",
    "get", "about", "your", "their", "this", "that",
    "be", "or", "from", "you", "we", "they", "there",
    "which", "who", "when", "why", "will", "would", "should",
    "have", "has", "was", "were", "by", "at", "as", "if",
    "not", "no", "but", "so", "than", "then", "into", "need",
    "want", "use", "using", "used", "one", "all", "any",
}

# General word groups. Each member expands to the other members with lower weight.
SYNONYM_GROUPS: tuple[tuple[str, ...], ...] = (
    ("start", "started", "starting", "begin", "beginning", "getting", "setup", "set", "onboard", "onboarding", "initial", "first"),
    ("instruction", "instructions", "steps", "step", "guide", "process"),
    ("expire", "expired", "expires", "expiration", "expiry", "expiring"),
    ("rotate", "rotated", "rotating", "rotation", "replace", "replacement", "replacing"),
    ("cancel", "cancelled", "canceled", "cancelling", "cancellation", "terminate"),
    ("price", "pricing", "cost", "costs", "charge", "charges", "charged", "fee", "fees", "billing", "bill", "billed"),
    ("invoice", "invoices"),
    ("troubleshoot", "troubleshooting", "problem", "problems", "issue", "issues", "fix", "fixing"),
    ("password", "passcode", "passwords"),
    ("revoke", "revoked", "revoking"),
    ("upgrade", "upgrading", "upgraded"),
    ("signin", "login", "logon"),
    ("role", "roles", "permission", "permissions"),
    ("deactivate", "deactivation", "deactivated"),
    ("authenticate", "authentication", "auth"),
    ("verify", "verification", "verified"),
)

_SYNONYMS: dict[str, set[str]] = {}
for _group in SYNONYM_GROUPS:
    for _member in _group:
        _SYNONYMS.setdefault(_member, set(_group) - {_member})


def stem(word: str) -> str:
    """Apply a light, deterministic stemmer. Good enough for English docs."""
    if len(word) <= 3:
        return word

    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("ing") and len(word) > 5:
        word = word[:-3]
        if len(word) > 2 and word[-1] == word[-2] and word[-1] not in "lsz":
            word = word[:-1]
    elif word.endswith("ed") and len(word) > 4:
        word = word[:-2]
        if len(word) > 2 and word[-1] == word[-2] and word[-1] not in "lsz":
            word = word[:-1]
    elif word.endswith("es") and len(word) > 4:
        word = word[:-2]
    elif word.endswith("s") and len(word) > 3 and not word.endswith("ss"):
        word = word[:-1]

    if word.endswith("ation") and len(word) > 7:
        word = word[:-5] + "at"
    if word.endswith("e") and len(word) > 3:
        word = word[:-1]

    return word


def tokenize(text: str) -> list[str]:
    """Convert text into lowercase searchable terms (stopwords removed and stemmed)."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    terms = []
    for word in words:
        if word in STOPWORDS:
            continue
        terms.append(stem(word))
    return terms


def tokenize_with_synonyms(text: str) -> list[str]:
    """Tokenize text and add synonyms of each non-stopword as extra terms."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    terms = []
    for word in words:
        if word in STOPWORDS:
            continue
        stemmed = stem(word)
        terms.append(stemmed)
        for synonym in _SYNONYMS.get(word, set()):
            synonym_stem = stem(synonym)
            if synonym_stem != stemmed:
                terms.append(synonym_stem)
    return terms


def raw_words(text: str) -> list[str]:
    """Lowercase alphanumeric words without stopword removal."""
    return re.findall(r"[a-z0-9]+", text.lower())


def word_variants(word: str) -> set[str]:
    """Return the stemmed forms of one raw lowercase word and its synonyms."""
    variants = {stem(word)}
    for synonym in _SYNONYMS.get(word, set()):
        variants.add(stem(synonym))
    return variants


def normalize_phrase(text: str) -> list[str]:
    """Return a stemmed term list for phrase matching (no synonyms)."""
    return tokenize(text)


def normalize(text: str) -> str:
    """Return lowercase text with collapsed whitespace."""
    return " ".join(text.lower().split())
