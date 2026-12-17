from email.message import Message
from unittest.mock import Mock

import pytest

from reconx.tech_fingerprint import (
    TechnologyFingerprintError,
    fingerprint_web_technologies,
)


class FakeResponse:
    def __init__(self, body="", headers=None, status=200, url="https://example.com/"):
        self.body = body.encode()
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

    def read(self, size=-1):
        return self.body[:size]


def test_fingerprint_detects_framework_and_server_signatures(monkeypatch):
    response = FakeResponse(
        '<html><script src="/_next/static/app.js"></script>'
        '<meta name="generator" content="WordPress"></html>',
        {"Server": "nginx/1.24", "X-Powered-By": "PHP/8.2"},
    )
    opener = Mock(return_value=response)
    monkeypatch.setattr("reconx.tech_fingerprint.urlopen", opener)

    result = fingerprint_web_technologies("example.com", timeout=8)

    opener.assert_called_once()
    names = {item["name"] for item in result["technologies"]}
    assert "Next.js" in names
    assert "WordPress" in names
    assert "nginx/1.24" in names
    assert result["status_code"] == 200


def test_fingerprint_returns_empty_list_when_no_signatures(monkeypatch):
    monkeypatch.setattr(
        "reconx.tech_fingerprint.urlopen",
        Mock(return_value=FakeResponse("<html><p>Hello</p></html>")),
    )

    result = fingerprint_web_technologies("example.com")

    assert result["technologies"] == []


def test_fingerprint_rejects_https_downgrade_redirect(monkeypatch):
    monkeypatch.setattr(
        "reconx.tech_fingerprint.urlopen",
        Mock(return_value=FakeResponse(url="http://example.com/")),
    )

    with pytest.raises(TechnologyFingerprintError, match="not HTTPS"):
        fingerprint_web_technologies("example.com")


def test_fingerprint_wraps_network_errors(monkeypatch):
    from urllib.error import URLError

    monkeypatch.setattr(
        "reconx.tech_fingerprint.urlopen",
        Mock(side_effect=URLError("connection refused")),
    )

    with pytest.raises(TechnologyFingerprintError, match="Could not retrieve"):
        fingerprint_web_technologies("example.com")
