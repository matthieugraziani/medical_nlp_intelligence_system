"""Optional email and Slack notifications for incremental medical-watch alerts.

Notifications contain bibliographic titles, source names and public URLs only.
They are disabled unless an operator explicitly configures a channel.
"""

from __future__ import annotations

import http.client
import json
import os
import smtplib
from email.message import EmailMessage
from typing import Any
from urllib.parse import urlsplit


def _format_message(report: dict[str, Any]) -> str:
    counts = report.get("change_counts") or {}
    new_count = int(counts.get("new", 0))
    updated_count = int(counts.get("updated", 0))
    lines = [
        "Medical NLP Intelligence — veille médicale",
        f"Requête : {report.get('query', '')}",
        f"Nouveautés : {new_count} | Mises à jour : {updated_count}",
    ]
    events = report.get("events") or []
    if events:
        lines.append("")
        lines.append("Notices détectées :")
        for event in events[:12]:
            title = str(event.get("title", "")).replace("\n", " ").strip()
            source = str(event.get("source", "")).strip()
            change = str(event.get("change", "")).strip()
            url = str(event.get("url", "")).strip()
            lines.append(f"- [{change}] {source}: {title[:180]}")
            if url.startswith("https://"):
                lines.append(f"  {url}")
        if len(events) > 12:
            lines.append(f"- … et {len(events) - 12} autre(s) notice(s)")
    errors = report.get("source_errors") or {}
    if errors:
        lines.extend(("", "Sources en erreur :"))
        for source in sorted(errors):
            lines.append(f"- {source}: indisponible")
    return "\n".join(lines)


def _send_slack_webhook(webhook_url: str, message: str) -> None:
    parsed = urlsplit(webhook_url)
    if (
        parsed.scheme != "https"
        or parsed.hostname != "hooks.slack.com"
        or parsed.username
        or parsed.password
        or (parsed.port not in (None, 443))
        or not parsed.path.startswith("/services/")
    ):
        raise ValueError("Slack webhook must be a valid hooks.slack.com HTTPS URL")

    connection = http.client.HTTPSConnection("hooks.slack.com", timeout=15)
    try:
        path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
        body = json.dumps({"text": message}).encode("utf-8")
        connection.request(
            "POST",
            path,
            body=body,
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        response.read()
        if response.status < 200 or response.status >= 300:
            raise RuntimeError(f"Slack webhook returned HTTP {response.status}")
    finally:
        connection.close()


def _send_email(message: str, subject: str) -> None:
    host = os.getenv("WATCH_SMTP_HOST", "").strip()
    sender = os.getenv("WATCH_SMTP_FROM", "").strip()
    recipients = [
        value.strip()
        for value in os.getenv("WATCH_EMAIL_TO", "").replace(";", ",").split(",")
        if value.strip()
    ]
    if not host or not sender or not recipients:
        raise ValueError("SMTP host, sender and recipient configuration are required")

    try:
        port = int(os.getenv("WATCH_SMTP_PORT", "587"))
    except ValueError as exc:
        raise ValueError("WATCH_SMTP_PORT must be an integer") from exc
    if not 1 <= port <= 65535:
        raise ValueError("WATCH_SMTP_PORT must be between 1 and 65535")

    username = os.getenv("WATCH_SMTP_USERNAME", "").strip()
    password = os.getenv("WATCH_SMTP_PASSWORD", "")
    if bool(username) != bool(password):
        raise ValueError("SMTP username and password must be configured together")

    email = EmailMessage()
    email["Subject"] = subject
    email["From"] = sender
    email["To"] = ", ".join(recipients)
    email.set_content(message)

    with smtplib.SMTP(host, port, timeout=20) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        if username:
            server.login(username, password)
        server.send_message(email)


def send_watch_notifications(report: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Send configured notifications; failures never abort data collection."""
    counts = report.get("change_counts") or {}
    has_changes = int(counts.get("new", 0)) + int(counts.get("updated", 0)) > 0
    has_source_errors = bool(report.get("source_errors"))
    if not has_changes and not has_source_errors:
        return {
            "slack": {"status": "skipped", "reason": "no changes or source errors"},
            "email": {"status": "skipped", "reason": "no changes or source errors"},
        }

    message = _format_message(report)
    subject = (
        "Medical watch: "
        f"{int(counts.get('new', 0))} new / "
        f"{int(counts.get('updated', 0))} updated"
    )
    results: dict[str, dict[str, str]] = {}

    slack_url = os.getenv("WATCH_SLACK_WEBHOOK_URL", "").strip()
    if not slack_url:
        results["slack"] = {"status": "not_configured"}
    else:
        try:
            _send_slack_webhook(slack_url, message)
            results["slack"] = {"status": "sent"}
        except Exception as exc:
            results["slack"] = {"status": "error", "error": type(exc).__name__}

    email_configured = all(
        os.getenv(name, "").strip()
        for name in ("WATCH_SMTP_HOST", "WATCH_SMTP_FROM", "WATCH_EMAIL_TO")
    )
    if not email_configured:
        results["email"] = {"status": "not_configured"}
    else:
        try:
            _send_email(message, subject)
            results["email"] = {"status": "sent"}
        except Exception as exc:
            results["email"] = {"status": "error", "error": type(exc).__name__}
    return results
