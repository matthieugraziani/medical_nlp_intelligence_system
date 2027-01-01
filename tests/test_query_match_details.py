"""Tests for explicit query coverage in medical-watch records."""

from src.core.watch_scoring import query_match_details


def test_query_match_details_distinguishes_exact_partial_and_unrelated() -> None:
    query = "glioblastoma AND MRI"
    assert query_match_details(
        {"title": "Glioblastoma MRI segmentation", "text": ""},
        query,
    )["query_match_status"] == "exact"
    partial = query_match_details(
        {"title": "Glioblastoma molecular profiling", "text": ""},
        query,
    )
    assert partial["query_match_status"] == "partial"
    assert partial["query_missing_terms"] == ["mri"]
    assert query_match_details(
        {"title": "Robotic manipulation", "text": ""},
        query,
    )["query_match_status"] == "unrelated"


def test_query_match_details_ignores_boolean_operators() -> None:
    result = query_match_details(
        {"title": "MRI study of glioblastoma", "text": ""},
        "glioblastoma AND MRI",
    )
    assert result["query_matched_terms"] == ["glioblastoma", "mri"]
    assert result["query_match_ratio"] == 1.0
