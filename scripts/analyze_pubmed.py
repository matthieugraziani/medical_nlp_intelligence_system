"""Fetch PubMed abstracts and analyze them with the deterministic medical NLP baseline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from src.nlp import MedicalNLP
from src.sources import PubMedClient


def analyze_articles(query: str, *, retmax: int = 20, email: str | None = None) -> dict[str, Any]:
    """Retrieve PubMed records and attach exploratory NLP evidence to each record."""
    articles = PubMedClient(email=email).search(query, retmax=retmax)
    pipeline = MedicalNLP()
    results: list[dict[str, Any]] = []
    for article in articles:
        text = "\\n".join(part for part in (article.title, article.abstract) if part)
        analysis = pipeline.analyze(text)
        results.append(
            {
                **article.to_dict(),
                "mentions": [
                    {
                        "concept_id": mention.concept_id,
                        "label": mention.label,
                        "text": mention.text,
                        "start": mention.start,
                        "end": mention.end,
                    }
                    for mention in analysis.mentions
                ],
                "topics": [
                    {
                        "topic": topic.topic,
                        "matches": list(topic.matches),
                        "score": topic.score,
                    }
                    for topic in analysis.topics
                ],
            }
        )
    return {
        "query": query,
        "result_count": len(results),
        "articles": results,
        "limitations": [
            "NLP output is based on a deterministic lexicon, not a trained or clinically validated model.",
            "Topic scores are heuristic evidence, not probabilities or relevance guarantees.",
            "Review records and extracted mentions manually; this is not clinical decision support.",
            "Only PubMed metadata and abstracts are retrieved; full text is not downloaded.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="PubMed query syntax, for example: glioblastoma AND MRI")
    parser.add_argument("--retmax", type=int, default=20, help="Maximum number of records (1-10000).")
    parser.add_argument("--email", help="Contact email passed to NCBI E-utilities (optional).")
    parser.add_argument("--output", help="Optional JSON output path; defaults to stdout.")
    args = parser.parse_args()
    try:
        report = analyze_articles(args.query, retmax=args.retmax, email=args.email)
    except (OSError, ValueError, TimeoutError) as exc:
        print(f"PubMed analysis failed: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # Network and XML parser errors should produce a useful CLI message.
        print(f"PubMed request failed: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
