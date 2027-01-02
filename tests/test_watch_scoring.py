"""Offline tests for explainable medical-watch relevance ranking."""

from src.core.watch_scoring import query_match_details, score_watch_record


def test_ranking_rewards_query_title_concepts_and_topics() -> None:
    record = {
        "title": "Glioblastoma MRI segmentation study",
        "text": "A synthetic abstract about glioblastoma imaging.",
        "metadata": {"conditions": ["glioblastoma"]},
        "mentions": [
            {"concept_id": "glioblastoma"},
            {"concept_id": "magnetic_resonance_imaging"},
        ],
        "topics": [{"topic": "oncology"}, {"topic": "medical_imaging"}],
    }

    result = score_watch_record(record, "glioblastoma AND MRI")

    assert result["priority_score"] == 85
    assert result["priority_label"] == "Très élevée"
    assert any("Correspondance requête : 2/2" in item for item in result["priority_reasons"])


def test_ranking_is_bounded_and_explains_missing_matches() -> None:
    result = score_watch_record(
        {"title": "Unrelated synthetic record", "text": ""},
        "glioblastoma AND MRI",
    )

    assert 0 <= result["priority_score"] <= 100
    assert result["priority_label"] == "Faible"
    assert result["priority_reasons"][0] == "Correspondance requête : 0/2 terme(s)"


def test_ranking_handles_empty_query_and_accented_text() -> None:
    result = score_watch_record(
        {
            "title": "Étude sur l'imagerie médicale",
            "text": "Résumé synthétique.",
            "mentions": [{"concept_id": "medical_imaging"}],
        },
        "   ",
    )

    assert result["priority_score"] == 10
    assert result["priority_label"] == "Faible"
    assert "Requête sans terme exploitable pour le classement" in result["priority_reasons"]


def test_medical_synonyms_match_query_without_literal_terms() -> None:
    record = {
        "title": "GBM assessment using magnetic resonance imaging",
        "text": "A synthetic neuro-oncology study.",
    }

    result = query_match_details(record, "glioblastoma AND MRI")

    assert result["query_match_status"] == "exact"
    assert result["query_matched_terms"] == ["glioblastoma", "mri"]
    assert result["query_missing_terms"] == []


def test_medical_synonym_does_not_match_disconnected_words() -> None:
    record = {
        "title": "Magnetic scanner update",
        "text": "A resonance experiment unrelated to imaging.",
    }

    result = query_match_details(record, "MRI")

    assert result["query_match_status"] == "unrelated"
