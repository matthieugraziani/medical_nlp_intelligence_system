"""Transparent baseline pipeline for medical text exploration.

The current implementation uses curated aliases and deterministic rules only.
It does not perform statistical NER, diagnosis, or clinical decision-making.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from src.nlp.lexicon import MEDICAL_CONCEPTS, TOPIC_TERMS


@dataclass(frozen=True)
class Mention:
    """A lexicon match with offsets referring to the original input string."""

    concept_id: str
    label: str
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class TopicEvidence:
    """Rule-based topic evidence; score is a heuristic, not a probability."""

    topic: str
    matches: tuple[str, ...]
    score: float


@dataclass(frozen=True)
class MedicalNLPResult:
    """Structured output from the baseline medical NLP pipeline."""

    normalized_text: str
    mentions: tuple[Mention, ...]
    topics: tuple[TopicEvidence, ...]


_WORD_BOUNDARY = r"(?<!\w){}(?!\w)"


def _normalize_with_offsets(text: str) -> tuple[str, list[int]]:
    """Case-fold and remove accents while preserving source character offsets."""
    normalized: list[str] = []
    offsets: list[int] = []
    for index, character in enumerate(text):
        decomposed = unicodedata.normalize("NFKD", character).casefold()
        for part in decomposed:
            if not unicodedata.combining(part):
                normalized.append(part)
                offsets.append(index)
    return "".join(normalized), offsets


def _term_pattern(term: str) -> re.Pattern[str]:
    normalized, _ = _normalize_with_offsets(term)
    escaped = re.escape(normalized).replace(r"\ ", r"[\s_-]+")
    return re.compile(_WORD_BOUNDARY.format(escaped))


class MedicalNLP:
    """Lightweight, explainable medical text analysis without model downloads."""

    def extract_mentions(self, text: str) -> tuple[Mention, ...]:
        """Extract known concepts and retain exact spans in the original text."""
        if not text:
            return ()

        normalized, offsets = _normalize_with_offsets(text)
        candidates: list[Mention] = []
        for concept_id, definition in MEDICAL_CONCEPTS.items():
            label = str(definition["label"])
            aliases = definition["aliases"]
            for alias in aliases:
                for match in _term_pattern(str(alias)).finditer(normalized):
                    start = offsets[match.start()]
                    end = offsets[match.end() - 1] + 1
                    candidates.append(
                        Mention(concept_id, label, text[start:end], start, end)
                    )

        # Prefer the longest match when aliases overlap (e.g. GBM within a phrase).
        selected: list[Mention] = []
        for candidate in sorted(
            candidates, key=lambda item: (-(item.end - item.start), item.start)
        ):
            if not any(
                candidate.start < existing.end and existing.start < candidate.end
                for existing in selected
            ):
                selected.append(candidate)
        return tuple(sorted(selected, key=lambda item: item.start))

    def classify_topics(self, text: str) -> tuple[TopicEvidence, ...]:
        """Return topic evidence based on matched lexicon terms."""
        normalized, _ = _normalize_with_offsets(text)
        evidence: list[TopicEvidence] = []
        for topic, terms in TOPIC_TERMS.items():
            matched = tuple(
                term for term in terms if _term_pattern(term).search(normalized)
            )
            if matched:
                evidence.append(
                    TopicEvidence(
                        topic=topic,
                        matches=matched,
                        score=min(1.0, len(matched) / 3.0),
                    )
                )
        return tuple(sorted(evidence, key=lambda item: (-item.score, item.topic)))

    def analyze(self, text: str) -> MedicalNLPResult:
        """Run normalization, concept extraction, and topic classification."""
        normalized, _ = _normalize_with_offsets(text)
        return MedicalNLPResult(
            normalized_text=normalized,
            mentions=self.extract_mentions(text),
            topics=self.classify_topics(text),
        )
