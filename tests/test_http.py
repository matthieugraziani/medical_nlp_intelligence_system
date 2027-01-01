"""Offline tests for bounded HTTP retry behavior."""

import urllib.error
from email.message import Message

import pytest

from src.sources.http import request_bytes


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self):
        return b"ok"


def test_request_bytes_retries_temporary_network_errors(monkeypatch) -> None:
    calls = []

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, timeout))
        if len(calls) == 1:
            raise urllib.error.URLError("temporary network issue")
        return FakeResponse()

    monkeypatch.setattr("src.sources.http.urllib.request.urlopen", fake_urlopen)
    monkeypatch.setattr("src.sources.http.time.sleep", lambda delay: None)

    assert request_bytes("https://example.org", headers={}, max_retries=1) == b"ok"
    assert len(calls) == 2


def test_request_bytes_does_not_retry_permanent_http_errors(monkeypatch) -> None:
    calls = []

    def fake_urlopen(request, timeout):
        calls.append(request.full_url)
        raise urllib.error.HTTPError(
            request.full_url, 400, "Bad Request", Message(), None
        )

    monkeypatch.setattr("src.sources.http.urllib.request.urlopen", fake_urlopen)

    with pytest.raises(urllib.error.HTTPError):
        request_bytes("https://example.org", headers={}, max_retries=3)
    assert len(calls) == 1


def test_request_bytes_validates_retry_configuration() -> None:
    with pytest.raises(ValueError, match="max_retries"):
        request_bytes("https://example.org", headers={}, max_retries=-1)
