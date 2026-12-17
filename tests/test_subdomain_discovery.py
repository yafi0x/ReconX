import json
from io import BytesIO
from unittest.mock import Mock

import pytest

from reconx.subdomain_discovery import (
    SubdomainDiscoveryError,
    discover_subdomains,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def test_discover_subdomains_normalizes_deduplicates_and_filters(monkeypatch):
    payload = [
        {"name_value": "www.example.com\nmail.example.com\n*.example.com"},
        {"name_value": "WWW.EXAMPLE.COM\napi.example.com."},
        {"name_value": "example.net\nnotexample.com\n*.evil.example.net"},
        {"name_value": "bad label.example.com\n- invalid.example.com"},
    ]
    opener = Mock(return_value=FakeResponse(json.dumps(payload).encode()))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)

    result = discover_subdomains("example.com", timeout=9)

    assert result == ["api.example.com", "mail.example.com", "www.example.com"]
    assert opener.call_args.kwargs["timeout"] == 9
    request = opener.call_args.args[0]
    assert "crt.sh" in request.full_url


def test_discover_subdomains_returns_empty_list_for_no_matches(monkeypatch):
    opener = Mock(return_value=FakeResponse(b"[]"))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)

    assert discover_subdomains("example.com") == []


def test_discover_subdomains_wraps_network_errors(monkeypatch):
    opener = Mock(side_effect=TimeoutError("timed out"))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)

    with pytest.raises(SubdomainDiscoveryError, match="query failed"):
        discover_subdomains("example.com")


def test_discover_subdomains_rejects_invalid_json(monkeypatch):
    opener = Mock(return_value=FakeResponse(b"not json"))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)

    with pytest.raises(SubdomainDiscoveryError, match="invalid JSON"):
        discover_subdomains("example.com")


def test_discover_subdomains_rejects_unexpected_response(monkeypatch):
    opener = Mock(return_value=FakeResponse(b'{"error": "unavailable"}'))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)

    with pytest.raises(SubdomainDiscoveryError, match="unexpected response"):
        discover_subdomains("example.com")
