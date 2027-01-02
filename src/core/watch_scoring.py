"""Explainable query-relevance ranking for the medical watch feed.

Scores are deterministic triage indicators. They do not measure study quality,
clinical evidence strength, patient risk, or probability of relevance.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

_LOGICAL_OPERATORS = {"and", "or", "not"}
_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")

# Deliberately conservative aliases: a query concept can match common clinical
# synonyms and abbreviations without turning a broad parent concept into an
# exact clinical equivalent.
_CONCEPT_ALIASES: dict[str, set[str]] = {
    "glioblastoma": {
        "glioblastoma",
        "glioblastomas",
        "glioblastoma multiforme",
        "gbm",
    },
    "gbm": {
        "glioblastoma",
        "glioblastomas",
        "glioblastoma multiforme",
        "gbm",
    },
    "mri": {
        "mri",
        "mr imaging",
        "magnetic resonance imaging",
        "magnetic resonance",
    },
    "tumor": {"tumor", "tumour", "neoplasm", "neoplastic"},
    "tumour": {"tumor", "tumour", "neoplasm", "neoplastic"},
    "brain": {"brain", "cerebral", "intracranial", "encephalic"},
    "imaging": {"imaging", "image", "radiology", "radiological"},
}


def _normalize(value: str) -> str:
    """Return accent-insensitive lowercase text."""
    normalized = unicodedata.normalize("NFKD", value.casefold())
    return "".join(
        character for character in normalized
        if not unicodedata.combining(character)
    )


def _tokens(value: str) -> set[str]:
    """Return accent-insensitive alphanumeric tokens."""
    return set(_TOKEN_PATTERN.findall(_normalize(value)))


def _query_terms(query: str) -> set[str]:
    """Extract meaningful terms while ignoring Boolean query operators."""
    return _tokens(query) - _LOGICAL_OPERATORS


def _metadata_text(value: Any) -> str:
    """Flatten metadata values into text without assuming a fixed schema."""
    if isinstance(value, dict):
        return " ".join(_metadata_text(item) for item in value.values())
    if isinstance(value, (list, tuple, set)):
        return " ".join(_metadata_text(item) for item in value)
    if value is None:
        return ""
    return str(value)


def _term_matches(term: str, content: str, content_tokens: set[str]) -> bool:
    """Match a query term or one of its known synonyms in source content."""
    aliases = _CONCEPT_ALIASES.get(term, {term})
    for alias in aliases:
        alias_tokens = _tokens(alias)
        if alias_tokens and alias_tokens.issubset(content_tokens):
            # Multi-token aliases must occur contiguously to avoid false joins.
            if len(alias_tokens) == 1:
                return True
            pattern = r"\\b" + r"\\s+".join(
                re.escape(token) for token in _TOKEN_PATTERN.findall(_normalize(alias))
            ) + r"\\b"
            if re.search(pattern, _normalize(content)):
                return True
    return False


def query_match_details(record: dict[str, Any], query: str) -> dict[str, Any]:
    """Describe query-term coverage, including supported medical synonyms."""
    terms = _query_terms(query)
    content = " ".join(
        (
            str(record.get("title", "")),
            str(record.get("text", "")),
            _metadata_text(record.get("metadata", {})),
        )
    )
    content_tokens = _tokens(content)
    matched = sorted(
        term for term in terms if _term_matches(term, content, content_tokens)
    )
    missing = sorted(terms - set(matched))
    if not terms:
        status = "unscoped"
    elif not missing:
        status = "exact"
    elif matched:
        status = "partial"
    else:
        status = "unrelated"
    return {
        "query_match_status": status,
        "query_matched_terms": matched,
        "query_missing_terms": missing,
        "query_match_ratio": round(len(matched) / len(terms), 3) if terms else 0.0,
    }


def score_watch_record(record: dict[str, Any], query: str) -> dict[str, Any]:
    """Return an explainable 0–100 query-relevance score and its reasons.

    Weighting:
    - query-term coverage across the record: 40 points;
    - query-term coverage in the title: 20 points;
    - detected medical concepts: up to 20 points;
    - detected NLP topics: up to 15 points;
    - non-empty source text/abstract: 5 points.
    """
    terms = _query_terms(query)
    title = str(record.get("title", ""))
    body = str(record.get("text", ""))
    metadata = _metadata_text(record.get("metadata", {}))
    all_content = " ".join((title, body, metadata))
    title_tokens = _tokens(title)
    all_tokens = _tokens(all_content)

    matched_terms = {
        term for term in terms if _term_matches(term, all_content, all_tokens)
    }
    title_matches = {
        term for term in terms if _term_matches(term, title, title_tokens)
    }
    query_points = round(40 * len(matched_terms) / len(terms)) if terms else 0
    title_points = round(20 * len(title_matches) / len(terms)) if terms else 0

    mentions = record.get("mentions") or []
    concept_ids = {
        str(item.get("concept_id", item.get("label", "")))
        for item in mentions
        if isinstance(item, dict)
    }
    concept_ids.discard("")
    concept_points = min(20, 5 * len(concept_ids))

    topics = record.get("topics") or []
    topic_ids = {
        str(item.get("topic", ""))
        for item in topics
        if isinstance(item, dict) and item.get("topic")
    }
    topic_points = min(15, 5 * len(topic_ids))
    abstract_points = 5 if body.strip() else 0

    score = min(
        100,
        query_points + title_points + concept_points + topic_points + abstract_points,
    )
    if score >= 80:
        label = "Très élevée"
    elif score >= 60:
        label = "Élevée"
    elif score >= 35:
        label = "Modérée"
    else:
        label = "Faible"

    reasons: list[str] = []
    if terms:
        reasons.append(
            f"Correspondance requête : {len(matched_terms)}/{len(terms)} terme(s)"
        )
        if title_matches:
            reasons.append(
                f"Titre : {len(title_matches)}/{len(terms)} terme(s) de la requête"
            )
    else:
        reasons.append("Requête sans terme exploitable pour le classement")
    if concept_ids:
        reasons.append(f"{len(concept_ids)} concept(s) médical(aux) détecté(s)")
    if topic_ids:
        reasons.append(f"{len(topic_ids)} thématique(s) détectée(s)")
    if abstract_points:
        reasons.append("Résumé ou texte source disponible")

    return {
        "priority_score": score,
        "priority_label": label,
        "priority_reasons": reasons,
    }
