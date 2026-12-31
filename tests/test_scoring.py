"""Unit tests for priority scoring."""

from config.sources import REG_PRIORITY_LABELS
from src.core.scoring import priority_stars, reg_priority, tech_priority


def test_tech_priority_is_bounded() -> None:
    assert 1 <= tech_priority("Routine update", "No relevant terms.") <= 5
    assert tech_priority("AI deep learning transformer", "segmentation benchmark") == 5


def test_priority_stars_clamps_invalid_values() -> None:
    assert priority_stars(3) == "***--"
    assert priority_stars(0) == "*----"
    assert priority_stars(9) == "*****"


def test_regulatory_source_is_not_automatically_critical() -> None:
    score, label = reg_priority("Publication ANSM", "Information générale.", "ANSM")
    assert score == 1
    assert label == REG_PRIORITY_LABELS[1]


def test_critical_content_is_critical_for_any_source() -> None:
    score, label = reg_priority("Urgent safety alert", "Device recall", "FDA")
    assert score == 5
    assert label == "CRITIQUE"


def test_high_priority_content_is_not_marked_critical() -> None:
    score, label = reg_priority("New medical device approval", "FDA clearance", "FDA")
    assert score < 5
    assert label == REG_PRIORITY_LABELS[score]
