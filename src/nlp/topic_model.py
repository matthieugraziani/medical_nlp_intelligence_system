"""Trainable multi-label topic classifier using a transparent Naive Bayes baseline.

This is an experimental research model. Its scores are not calibrated probabilities
and are not suitable for clinical decisions.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from src.nlp.lexicon import TOPIC_TERMS

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(
        character for character in normalized
        if not unicodedata.combining(character)
    )
    return _TOKEN_PATTERN.findall(plain)


class TopicNaiveBayes:
    """One-vs-rest multinomial Naive Bayes classifier for medical topics."""

    def __init__(self, *, alpha: float = 1.0, threshold: float = 0.5) -> None:
        if alpha <= 0:
            raise ValueError("alpha must be positive")
        if not 0 < threshold < 1:
            raise ValueError("threshold must be between 0 and 1")
        self.alpha = float(alpha)
        self.threshold = float(threshold)
        self.topics = tuple(sorted(TOPIC_TERMS))
        self.vocabulary: set[str] = set()
        self.total_documents = 0
        self._stats: dict[str, dict[str, Any]] = {}

    def fit(self, examples: list[dict[str, Any]]) -> TopicNaiveBayes:
        """Fit one binary classifier per topic from annotated training examples."""
        if not examples:
            raise ValueError("Training examples cannot be empty")

        self.vocabulary = set()
        self.total_documents = len(examples)
        self._stats = {
            topic: {
                "positive_documents": 0,
                "negative_documents": 0,
                "positive_tokens": Counter(),
                "negative_tokens": Counter(),
                "positive_total": 0,
                "negative_total": 0,
            }
            for topic in self.topics
        }

        for example in examples:
            text = example.get("text")
            labels = example.get("topics")
            if not isinstance(text, str) or not isinstance(labels, list):
                raise ValueError("Each training example needs text and topics")
            tokens = _tokenize(text)
            counts = Counter(tokens)
            self.vocabulary.update(counts)
            positive_labels = set(labels)

            unknown = positive_labels - set(self.topics)
            if unknown:
                raise ValueError(f"Unknown topic labels: {', '.join(sorted(unknown))}")

            for topic, stats in self._stats.items():
                positive = topic in positive_labels
                document_key = "positive_documents" if positive else "negative_documents"
                token_key = "positive_tokens" if positive else "negative_tokens"
                total_key = "positive_total" if positive else "negative_total"
                stats[document_key] += 1
                stats[token_key].update(counts)
                stats[total_key] += sum(counts.values())

        return self

    def predict_scores(self, text: str) -> dict[str, float]:
        """Return model ranking scores in [0, 1]; these are not calibrated probabilities."""
        if self.total_documents == 0:
            raise RuntimeError("The topic model has not been fitted")
        tokens = Counter(_tokenize(text))
        vocabulary_size = max(1, len(self.vocabulary))
        scores: dict[str, float] = {}

        for topic, stats in self._stats.items():
            positive_docs = stats["positive_documents"]
            negative_docs = stats["negative_documents"]
            log_odds = math.log(
                (positive_docs + self.alpha) / (negative_docs + self.alpha)
            )
            positive_denominator = stats["positive_total"] + self.alpha * vocabulary_size
            negative_denominator = stats["negative_total"] + self.alpha * vocabulary_size

            for token, count in tokens.items():
                if token not in self.vocabulary:
                    continue
                positive_probability = (
                    stats["positive_tokens"][token] + self.alpha
                ) / positive_denominator
                negative_probability = (
                    stats["negative_tokens"][token] + self.alpha
                ) / negative_denominator
                log_odds += count * (
                    math.log(positive_probability) - math.log(negative_probability)
                )

            if log_odds >= 0:
                score = 1.0 / (1.0 + math.exp(-log_odds))
            else:
                exponential = math.exp(log_odds)
                score = exponential / (1.0 + exponential)
            scores[topic] = score

        return scores

    def predict_topics(
        self,
        text: str,
        *,
        threshold: float | None = None,
    ) -> list[str]:
        """Return topics whose model scores meet the selected threshold."""
        selected_threshold = self.threshold if threshold is None else threshold
        if not 0 < selected_threshold < 1:
            raise ValueError("threshold must be between 0 and 1")
        scores = self.predict_scores(text)
        return [
            topic for topic, score in scores.items()
            if score >= selected_threshold
        ]

    def to_dict(self) -> dict[str, Any]:
        """Serialize the fitted model to JSON-compatible data."""
        if self.total_documents == 0:
            raise RuntimeError("The topic model has not been fitted")
        return {
            "format_version": 1,
            "model_type": "one-vs-rest-multinomial-naive-bayes",
            "alpha": self.alpha,
            "threshold": self.threshold,
            "topics": list(self.topics),
            "vocabulary": sorted(self.vocabulary),
            "total_documents": self.total_documents,
            "stats": {
                topic: {
                    "positive_documents": stats["positive_documents"],
                    "negative_documents": stats["negative_documents"],
                    "positive_tokens": dict(stats["positive_tokens"]),
                    "negative_tokens": dict(stats["negative_tokens"]),
                    "positive_total": stats["positive_total"],
                    "negative_total": stats["negative_total"],
                }
                for topic, stats in self._stats.items()
            },
            "limitations": [
                "Experimental baseline trained on the supplied annotated corpus only.",
                "Scores are not calibrated probabilities or clinical evidence assessments.",
                "Performance depends on corpus size, annotation quality, language and domain coverage.",
            ],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> TopicNaiveBayes:
        """Restore a model saved by to_dict."""
        if payload.get("format_version") != 1:
            raise ValueError("Unsupported topic model format version")
        model = cls(
            alpha=float(payload["alpha"]),
            threshold=float(payload["threshold"]),
        )
        if tuple(payload["topics"]) != model.topics:
            raise ValueError("Saved model topic labels do not match the current ontology")
        model.vocabulary = set(payload["vocabulary"])
        model.total_documents = int(payload["total_documents"])
        model._stats = {}
        for topic in model.topics:
            stats = payload["stats"][topic]
            model._stats[topic] = {
                "positive_documents": int(stats["positive_documents"]),
                "negative_documents": int(stats["negative_documents"]),
                "positive_tokens": Counter(stats["positive_tokens"]),
                "negative_tokens": Counter(stats["negative_tokens"]),
                "positive_total": int(stats["positive_total"]),
                "negative_total": int(stats["negative_total"]),
            }
        return model

    def save(self, path: str | Path) -> None:
        """Save the fitted model as UTF-8 JSON."""
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: str | Path) -> TopicNaiveBayes:
        """Load a previously saved JSON model."""
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(payload)
