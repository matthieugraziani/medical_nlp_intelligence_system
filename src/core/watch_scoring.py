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


def _tokens(value: str) -> set[str]:
    """Return accent-insensitive alphanumeric tokens."""
    normalized = unicodedata.normalize("NFKD", value.casefold())
    plain = "".join(
        character for character in normalized
        if not unicodedata.combining(character)
    )
    return set(_TOKEN_PATTERN.findall(plain))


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


def query_match_details(record: dict[str, Any], query: str) -> dict[str, Any]:
    """Describe exact query-term coverage without treating a score as evidence."""
    terms = _query_terms(query)
    content_tokens = _tokens(
        " ".join(
            (
                str(record.get("title", "")),
                str(record.get("text", "")),
            )
        )
    )
    matched = sorted(terms & content_tokens)
    missing = sorted(terms - content_tokens)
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
    all_tokens = _tokens(" ".join((title, body, metadata)))
    title_tokens = _tokens(title)

    matched_terms = terms & all_tokens
    title_matches = terms & title_tokens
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
