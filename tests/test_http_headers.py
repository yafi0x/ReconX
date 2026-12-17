from email.message import Message
from urllib.error import URLError
from unittest.mock import Mock

import pytest

from reconx.http_headers import (
    HTTPSecurityHeadersError,
    SECURITY_HEADERS,
    inspect_http_security_headers,
)


class FakeResponse:
    def __init__(self, headers=None, status=200, url="https://example.com/"):
        self.headers = Message()
        for name, value in (headers or {}).items():
            self.headers[name] = value
        self.status = status
        self.url = url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def geturl(self):
        return self.url


def test_inspect_headers_reports_present_and_missing(monkeypatch):
    response = FakeResponse({
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Content-Security-Policy": "default-src 'self'",
        "X-Content-Type-Options": "nosniff",
    })
    opener = Mock(return_value=response)
    monkeypatch.setattr("reconx.http_headers.urlopen", opener)

    result = inspect_http_security_headers("example.com", timeout=7)

    opener.assert_called_once()
    assert result["status_code"] == 200
    assert result["headers"]["strict-transport-security"]["present"] is True
    assert result["headers"]["x-frame-options"]["present"] is False
    assert result["headers_present"] == 3
    assert result["headers_missing"] == len(SECURITY_HEADERS) - 3


def test_inspect_headers_uses_final_redirect_url(monkeypatch):
    response = FakeResponse(
        {"Referrer-Policy": "no-referrer"},
        status=200,
        url="https://www.example.com/",
    )
    monkeypatch.setattr("reconx.http_headers.urlopen", Mock(return_value=response))

    result = inspect_http_security_headers("example.com")

    assert result["final_url"] == "https://www.example.com/"


def test_inspect_headers_wraps_network_errors(monkeypatch):
    monkeypatch.setattr(
        "reconx.http_headers.urlopen",
        Mock(side_effect=URLError("connection refused")),
    )

    with pytest.raises(HTTPSecurityHeadersError, match="Could not retrieve"):
        inspect_http_security_headers("example.com")


def test_inspect_headers_handles_http_error_response(monkeypatch):
    from urllib.error import HTTPError

    response = FakeResponse({"X-Frame-Options": "DENY"}, status=403)
    error = HTTPError(
        "https://example.com/", 403, "Forbidden", response.headers, None
    )
    error.geturl = response.geturl
    error.__enter__ = lambda self: self
    error.__exit__ = lambda self, *args: False
    monkeypatch.setattr("reconx.http_headers.urlopen", Mock(side_effect=error))

    result = inspect_http_security_headers("example.com")

    assert result["status_code"] == 403
    assert result["headers"]["x-frame-options"]["value"] == "DENY"
