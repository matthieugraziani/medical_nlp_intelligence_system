"""HTTPS-only HTTP helper with bounded retries for public APIs."""

from __future__ import annotations

import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit


_RETRYABLE_STATUS_CODES = {408, 425, 429, 500, 502, 503, 504}


class _HTTPSOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject redirects that downgrade a request away from HTTPS."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlsplit(newurl)
        if parsed.scheme != "https" or not parsed.netloc:
            raise urllib.error.URLError("Refusing non-HTTPS redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def request_bytes(
    url: str,
    *,
    headers: dict[str, str],
    timeout: float = 20.0,
    max_retries: int = 2,
    retry_backoff: float = 0.5,
) -> bytes:
    """Fetch an HTTPS URL and retry transient network/server failures with backoff."""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("Only credential-free HTTPS URLs are allowed")
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    if max_retries < 0:
        raise ValueError("max_retries cannot be negative")
    if retry_backoff < 0:
        raise ValueError("retry_backoff cannot be negative")

    request = urllib.request.Request(url, headers=headers)
    opener = urllib.request.build_opener(_HTTPSOnlyRedirectHandler())
    for attempt in range(max_retries + 1):
        try:
            with opener.open(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in _RETRYABLE_STATUS_CODES or attempt == max_retries:
                raise
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            try:
                delay = max(float(retry_after), retry_backoff * (2**attempt))
            except (TypeError, ValueError):
                delay = retry_backoff * (2**attempt)
        except (urllib.error.URLError, TimeoutError, OSError):
            if attempt == max_retries:
                raise
            delay = retry_backoff * (2**attempt)
        time.sleep(delay)

    raise RuntimeError("HTTP request exhausted retries without a response")
