"""Offline tests for bounded HTTPS-only HTTP retry behavior."""

import urllib.error
from email.message import Message

import pytest

from src.sources.http import _HTTPSOnlyRedirectHandler, request_bytes


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self):
        return b"ok"


class FakeOpener:
    def __init__(self, callback):
        self.callback = callback

    def open(self, request, timeout):
        return self.callback(request, timeout)


def test_request_bytes_retries_temporary_network_errors(monkeypatch) -> None:
    calls = []

    def fake_open(request, timeout):
        calls.append((request.full_url, timeout))
        if len(calls) == 1:
            raise urllib.error.URLError("temporary network issue")
        return FakeResponse()

    monkeypatch.setattr(
        "src.sources.http.urllib.request.build_opener",
        lambda *args: FakeOpener(fake_open),
    )
    monkeypatch.setattr("src.sources.http.time.sleep", lambda delay: None)

    assert request_bytes("https://example.org", headers={}, max_retries=1) == b"ok"
    assert len(calls) == 2


def test_request_bytes_does_not_retry_permanent_http_errors(monkeypatch) -> None:
    calls = []

    def fake_open(request, timeout):
        calls.append(request.full_url)
        raise urllib.error.HTTPError(
            request.full_url, 400, "Bad Request", Message(), None
        )

    monkeypatch.setattr(
        "src.sources.http.urllib.request.build_opener",
        lambda *args: FakeOpener(fake_open),
    )

    with pytest.raises(urllib.error.HTTPError):
        request_bytes("https://example.org", headers={}, max_retries=3)
    assert len(calls) == 1


def test_request_bytes_rejects_non_https_and_embedded_credentials() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        request_bytes("http://example.org", headers={})
    with pytest.raises(ValueError, match="HTTPS"):
        request_bytes("https://user:password@example.org", headers={})


def test_redirect_handler_rejects_https_downgrade() -> None:
    handler = _HTTPSOnlyRedirectHandler()
    with pytest.raises(urllib.error.URLError, match="non-HTTPS"):
        handler.redirect_request(None, None, 302, "Found", {}, "http://example.org")


def test_request_bytes_validates_retry_configuration() -> None:
    with pytest.raises(ValueError, match="max_retries"):
        request_bytes("https://example.org", headers={}, max_retries=-1)
