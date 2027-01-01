"""Conservative, explainable candidate links between cross-source records."""

from __future__ import annotations

import re
from typing import Any

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
_STOP_WORDS = {
    "about", "after", "also", "among", "and", "are", "been", "before",
    "between", "clinical", "could", "from", "have", "into", "more", "most",
    "other", "over", "study", "studies", "that", "their", "these", "this",
    "those", "using", "were", "with", "without",
}


def _tokens(record: dict[str, Any]) -> set[str]:
    text = " ".join((str(record.get("title", "")), str(record.get("text", "")))).casefold()
    return {
        token for token in _TOKEN_PATTERN.findall(text)
        if len(token) >= 3 and token not in _STOP_WORDS
    }


def _concepts(record: dict[str, Any]) -> set[str]:
    mentions = record.get("mentions") or []
    return {
        str(item.get("concept_id", "")).strip()
        for item in mentions
        if isinstance(item, dict) and str(item.get("concept_id", "")).strip()
    }


def _candidate_link(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any] | None:
    left_source = str(left.get("source", "")).strip()
    right_source = str(right.get("source", "")).strip()
    if not left_source or not right_source or left_source == right_source:
        return None

    shared_concepts = sorted(_concepts(left) & _concepts(right))
    shared_terms = sorted(_tokens(left) & _tokens(right))
    if not shared_concepts or not shared_terms:
        return None

    union_terms = _tokens(left) | _tokens(right)
    lexical_overlap = len(shared_terms) / len(union_terms) if union_terms else 0.0
    score = min(
        100,
        60 + min(20, (len(shared_concepts) - 1) * 10) + round(20 * lexical_overlap),
    )
    return {
        "source": right_source,
        "source_id": str(right.get("source_id", "")),
        "title": str(right.get("title", "")),
        "url": str(right.get("url", "")),
        "relation_score": score,
        "relation_reasons": [
            f"Concept(s) médical(aux) commun(s) : {', '.join(shared_concepts[:5])}",
            f"Termes communs : {', '.join(shared_terms[:8])}",
        ],
    }


def link_related_records(
    records: list[dict[str, Any]],
    *,
    max_related: int = 5,
) -> list[dict[str, Any]]:
    """Attach cross-source candidate links based on shared concepts and terms.

    Dates are deliberately excluded because publication and trial dates have
    different meanings. The score is a ranking aid, not a clinical relation.
    """
    if not 1 <= max_related <= 50:
        raise ValueError("max_related must be between 1 and 50")

    related: list[list[dict[str, Any]]] = [[] for _ in records]
    for left_index, left in enumerate(records):
        for right_index in range(left_index + 1, len(records)):
            right = records[right_index]
            forward = _candidate_link(left, right)
            if forward is None:
                continue
            reverse = _candidate_link(right, left)
            if reverse is None:
                continue
            related[left_index].append(forward)
            related[right_index].append(reverse)

    enriched: list[dict[str, Any]] = []
    for record, candidates in zip(records, related):
        ordered = sorted(
            candidates,
            key=lambda item: (
                -int(item["relation_score"]),
                str(item["source"]),
                str(item["source_id"]),
            ),
        )
        enriched.append({**record, "related_records": ordered[:max_related]})
    return enriched
