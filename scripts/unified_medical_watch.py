"""Combine PubMed publications and ClinicalTrials.gov studies into one NLP-enriched feed."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

from src.core.watch_scoring import score_watch_record
from src.nlp import MedicalNLP
from src.nlp.study_design import classify_study_design
from src.sources import ClinicalTrialsClient, PubMedClient

_MONTHS = {
    name.lower(): number
    for number, name in enumerate(
        ("January", "February", "March", "April", "May", "June",
         "July", "August", "September", "October", "November", "December"),
        start=1,
    )
}
_MONTHS.update({name[:3].lower(): number for name, number in _MONTHS.items()})


def _date_key(value: str) -> date:
    """Parse common full and partial dates; unknown dates sort last."""
    if not value:
        return date.min
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        pass
    match = re.fullmatch(r"(\d{4})(?:[- ](\d{1,2}|[A-Za-z]+))?", value.strip())
    if not match:
        return date.min
    year = int(match.group(1))
    month_value = (match.group(2) or "1").lower()
    month = int(month_value) if month_value.isdigit() else _MONTHS.get(month_value, 1)
    if not 1 <= month <= 12:
        return date.min
    return date(year, month, 1)


def _nlp_fields(text: str, pipeline: MedicalNLP) -> dict[str, Any]:
    analysis = pipeline.analyze(text)
    return {
        "mentions": [
            {
                "concept_id": item.concept_id,
                "label": item.label,
                "text": item.text,
                "start": item.start,
                "end": item.end,
            }
            for item in analysis.mentions
        ],
        "topics": [
            {
                "topic": item.topic,
                "matches": list(item.matches),
                "score": item.score,
            }
            for item in analysis.topics
        ],
    }


def build_unified_feed(
    query: str,
    *,
    retmax: int = 20,
    page_size: int = 20,
    max_trials: int | None = None,
    email: str | None = None,
) -> dict[str, Any]:
    """Retrieve both sources, normalize records, deduplicate, sort, and analyze."""
    if not query.strip():
        raise ValueError("Search query must not be empty")

    source_errors: dict[str, str] = {}
    try:
        articles = PubMedClient(email=email).search(query, retmax=retmax)
    except Exception as exc:
        articles = []
        source_errors["PubMed"] = f"{type(exc).__name__}: {exc}"

    try:
        trial_kwargs: dict[str, Any] = {"page_size": page_size}
        if max_trials is not None:
            trial_kwargs["max_results"] = max_trials
        trials = ClinicalTrialsClient().search(query, **trial_kwargs)
    except Exception as exc:
        trials = []
        source_errors["ClinicalTrials.gov"] = f"{type(exc).__name__}: {exc}"

    if len(source_errors) == 2:
        details = "; ".join(
            f"{source}: {message}" for source, message in source_errors.items()
        )
        raise RuntimeError(f"All medical watch sources failed: {details}")

    pipeline = MedicalNLP()
    records: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for article in articles:
        source_id = article.pmid
        key = ("PubMed", source_id)
        if key in seen:
            continue
        seen.add(key)
        text = "\n".join(part for part in (article.title, article.abstract) if part)
        records.append(
            {
                "source": "PubMed",
                "source_type": "scientific_publication",
                "source_id": source_id,
                "title": article.title,
                "date": article.publication_date,
                "text": article.abstract,
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{source_id}/",
                "metadata": {
                    "authors": list(article.authors),
                    "journal": article.journal,
                    "doi": article.doi,
                    "publication_types": list(article.publication_types),
                },
                **_nlp_fields(text, pipeline),
            }
        )

    for trial in trials:
        source_id = trial.nct_id
        key = ("ClinicalTrials.gov", source_id)
        if key in seen:
            continue
        seen.add(key)
        text = "\n".join(
            part for part in (trial.title, " ".join(trial.conditions),
                              " ".join(trial.interventions)) if part
        )
        records.append(
            {
                "source": "ClinicalTrials.gov",
                "source_type": "clinical_trial_registry",
                "source_id": source_id,
                "title": trial.title,
                "date": trial.start_date,
                "text": " ".join(trial.conditions),
                "url": f"https://clinicaltrials.gov/study/{source_id}",
                "metadata": {
                    "status": trial.status,
                    "conditions": list(trial.conditions),
                    "interventions": list(trial.interventions),
                    "phases": list(trial.phases),
                    "sponsor": trial.sponsor,
                    "completion_date": trial.completion_date,
                },
                **_nlp_fields(text, pipeline),
            }
        )

    for record in records:
        record.update(score_watch_record(record, query))
        record.update(
            classify_study_design(
                title=record.get("title", ""),
                text=record.get("text", ""),
                source=record.get("source", ""),
                publication_types=record.get("metadata", {}).get("publication_types", []),
            )
        )

    records.sort(
        key=lambda item: (item["priority_score"], _date_key(item["date"]), item["source"], item["source_id"]),
        reverse=True,
    )
    return {
        "query": query,
        "result_count": len(records),
        "source_counts": {
            "PubMed": sum(item["source"] == "PubMed" for item in records),
            "ClinicalTrials.gov": sum(
                item["source"] == "ClinicalTrials.gov" for item in records
            ),
        },
        "records": records,
        "source_status": {
            source: "error" if source in source_errors else "ok"
            for source in ("PubMed", "ClinicalTrials.gov")
        },
        "source_errors": source_errors,
        "ranking_method": "Deterministic query-relevance heuristic (0-100), not a probability or evidence-quality score.",
        "limitations": [
            "Priority scores rank records against the submitted query using transparent lexical and NLP signals; they do not measure study quality or clinical evidence strength.",
            "The two sources use different date meanings: publication date for PubMed "
            "and study start date for ClinicalTrials.gov.",
            "Only public bibliographic abstracts and study registry metadata are used; "
            "full-text articles and participant-level data are not retrieved.",
            "NLP extraction is deterministic and lexicon-based, not a trained or "
            "clinically validated model.",
            "Topic scores are heuristic evidence, not probabilities or clinical "
            "relevance assessments. Human review is required.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Shared search terms, e.g. glioblastoma AND MRI")
    parser.add_argument("--retmax", type=int, default=20, help="Maximum PubMed records.")
    parser.add_argument("--page-size", type=int, default=20, help="ClinicalTrials.gov API page size.")
    parser.add_argument(
        "--max-trials",
        type=int,
        help="Optional total ClinicalTrials.gov result limit; follows API pagination.",
    )
    parser.add_argument("--email", help="Optional contact email passed to NCBI.")
    parser.add_argument("--output", help="Optional JSON output path; defaults to stdout.")
    args = parser.parse_args()
    try:
        report = build_unified_feed(
            args.query,
            retmax=args.retmax,
            page_size=args.page_size,
            max_trials=args.max_trials,
            email=args.email,
        )
    except Exception as exc:
        print(f"Unified medical watch failed: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
