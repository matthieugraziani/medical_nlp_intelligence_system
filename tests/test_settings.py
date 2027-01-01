"""Tests for path resolution and safe notification defaults."""

from pathlib import Path

from src.core.settings import Settings


def test_default_paths_are_anchored_to_repository_root() -> None:
    settings = Settings()
    expected_root = Path(__file__).resolve().parents[1]

    assert settings.base_dir == expected_root
    assert settings.log_dir == expected_root / "logs"
    assert settings.data_dir == expected_root / "outputs" / "exports"
    assert settings.reports_dir == expected_root / "outputs" / "reports"


def test_email_recipient_is_empty_when_not_configured(monkeypatch) -> None:
    monkeypatch.delenv("EMAIL_RECEIVER", raising=False)

    assert Settings().email_receiver == ""
