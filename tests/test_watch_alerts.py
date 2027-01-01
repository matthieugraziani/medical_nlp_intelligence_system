"""Offline tests for optional medical-watch notifications."""

from src.notifications.watch_alerts import (
    _format_message,
    _send_slack_webhook,
    send_watch_notifications,
)


def _report():
    return {
        "query": "glioblastoma AND MRI",
        "change_counts": {"new": 1, "updated": 1, "unchanged": 4},
        "events": [
            {
                "change": "new",
                "source": "PubMed",
                "title": "Synthetic glioblastoma MRI publication",
                "url": "https://pubmed.ncbi.nlm.nih.gov/123/",
            }
        ],
        "source_errors": {"FDA / Safety": "TimeoutError: secret-safe"},
    }


def test_notification_message_contains_public_event_details_only() -> None:
    message = _format_message(_report())
    assert "Nouveautés : 1 | Mises à jour : 1" in message
    assert "Synthetic glioblastoma MRI publication" in message
    assert "https://pubmed.ncbi.nlm.nih.gov/123/" in message
    assert "FDA / Safety: indisponible" in message
    assert "secret-safe" not in message


def test_notifications_are_not_sent_without_changes_or_errors(monkeypatch) -> None:
    monkeypatch.delenv("WATCH_SLACK_WEBHOOK_URL", raising=False)
    monkeypatch.delenv("WATCH_SMTP_HOST", raising=False)
    result = send_watch_notifications(
        {
            "change_counts": {"new": 0, "updated": 0, "unchanged": 2},
            "events": [],
            "source_errors": {},
        }
    )
    assert result["slack"]["status"] == "skipped"
    assert result["email"]["status"] == "skipped"


def test_slack_notification_uses_only_configured_webhook(monkeypatch) -> None:
    sent = {}
    monkeypatch.setenv(
        "WATCH_SLACK_WEBHOOK_URL",
        "https://hooks.slack.com/services/T000/B000/example",
    )
    monkeypatch.delenv("WATCH_SMTP_HOST", raising=False)
    monkeypatch.setattr(
        "src.notifications.watch_alerts._send_slack_webhook",
        lambda url, message: sent.update(url=url, message=message),
    )
    result = send_watch_notifications(_report())
    assert result["slack"]["status"] == "sent"
    assert sent["url"].startswith("https://hooks.slack.com/services/")
    assert "Synthetic glioblastoma MRI publication" in sent["message"]
    assert result["email"]["status"] == "not_configured"


def test_email_notification_requires_complete_configuration(monkeypatch) -> None:
    monkeypatch.delenv("WATCH_SLACK_WEBHOOK_URL", raising=False)
    monkeypatch.setenv("WATCH_SMTP_HOST", "smtp.example.org")
    monkeypatch.setenv("WATCH_SMTP_FROM", "watch@example.org")
    monkeypatch.delenv("WATCH_EMAIL_TO", raising=False)
    result = send_watch_notifications(_report())
    assert result["email"]["status"] == "not_configured"


def test_email_notification_sends_when_configured(monkeypatch) -> None:
    sent = {}
    monkeypatch.delenv("WATCH_SLACK_WEBHOOK_URL", raising=False)
    monkeypatch.setenv("WATCH_SMTP_HOST", "smtp.example.org")
    monkeypatch.setenv("WATCH_SMTP_FROM", "watch@example.org")
    monkeypatch.setenv("WATCH_EMAIL_TO", "reader@example.org")
    monkeypatch.setattr(
        "src.notifications.watch_alerts._send_email",
        lambda message, subject: sent.update(message=message, subject=subject),
    )
    result = send_watch_notifications(_report())
    assert result["email"]["status"] == "sent"
    assert "1 new / 1 updated" in sent["subject"]
    assert "Synthetic glioblastoma MRI publication" in sent["message"]


def test_slack_webhook_rejects_non_slack_hosts() -> None:
    import pytest

    with pytest.raises(ValueError, match="hooks.slack.com"):
        _send_slack_webhook("https://example.org/services/fake", "test")



def test_notification_transport_failure_is_reported_without_raising(monkeypatch) -> None:
    monkeypatch.setenv(
        "WATCH_SLACK_WEBHOOK_URL",
        "https://hooks.slack.com/services/T000/B000/example",
    )
    monkeypatch.delenv("WATCH_SMTP_HOST", raising=False)

    def fail_send(url, message):
        raise TimeoutError("network unavailable")

    monkeypatch.setattr("src.notifications.watch_alerts._send_slack_webhook", fail_send)
    result = send_watch_notifications(_report())
    assert result["slack"] == {"status": "error", "error": "TimeoutError"}
    assert result["email"]["status"] == "not_configured"
