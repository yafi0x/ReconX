import json
import socket
from io import BytesIO
from unittest.mock import Mock

import pytest
from urllib.error import HTTPError

from reconx.subdomain_discovery import (
    SubdomainDiscoveryError, USER_AGENT, discover_subdomains,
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


def http_error(status):
    return HTTPError(
        "https://crt.sh/", status, "temporary provider error", {}, BytesIO(b"")
    )


def test_discover_subdomains_normalizes_deduplicates_and_filters(monkeypatch):
    payload = [
        {"name_value": "www.example.com\nmail.example.com\n*.example.com"},
        {"name_value": "WWW.EXAMPLE.COM\napi.example.com."},
        {"name_value": "example.net\nnotexample.com\n*.evil.example.net"},
        {"name_value": "bad label.example.com\n- invalid.example.com"},
    ]
    opener = Mock(return_value=FakeResponse(json.dumps(payload).encode()))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)

    result = discover_subdomains("example.com", timeout=9, retry_delay=0)

    assert result == ["api.example.com", "mail.example.com", "www.example.com"]
    assert opener.call_args.kwargs["timeout"] == 9
    request = opener.call_args.args[0]
    assert "crt.sh" in request.full_url
    assert request.get_header("User-agent") == USER_AGENT


def test_discover_subdomains_returns_empty_list_for_no_matches(monkeypatch):
    opener = Mock(return_value=FakeResponse(b"[]"))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    assert discover_subdomains("example.com", retry_delay=0) == []


def test_retries_http_502_then_succeeds(monkeypatch):
    opener = Mock(side_effect=[
        http_error(502), FakeResponse(b'[{"name_value":"www.example.com"}]')
    ])
    sleep = Mock()
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", sleep)

    assert discover_subdomains("example.com", retry_delay=0.25) == ["www.example.com"]
    assert opener.call_count == 2
    sleep.assert_called_once_with(0.25)


def test_retries_http_429(monkeypatch):
    opener = Mock(side_effect=[http_error(429), FakeResponse(b"[]")])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", Mock())
    assert discover_subdomains("example.com", retry_delay=0) == []
    assert opener.call_count == 2


def test_retries_network_timeout(monkeypatch):
    opener = Mock(side_effect=[
        socket.timeout("read timed out"),
        FakeResponse(b'[{"name_value":"api.example.com"}]'),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", Mock())
    assert discover_subdomains("example.com", retry_delay=0) == ["api.example.com"]
    assert opener.call_count == 2


def test_malformed_json_is_reported_without_retry(monkeypatch):
    opener = Mock(return_value=FakeResponse(b"not json"))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    with pytest.raises(SubdomainDiscoveryError, match="invalid JSON"):
        discover_subdomains("example.com", retry_delay=0)
    opener.assert_called_once()


def test_empty_response_is_reported(monkeypatch):
    opener = Mock(return_value=FakeResponse(b""))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    with pytest.raises(SubdomainDiscoveryError, match="empty response"):
        discover_subdomains("example.com", retry_delay=0)


def test_unexpected_response_is_reported(monkeypatch):
    opener = Mock(return_value=FakeResponse(b'{"error":"unavailable"}'))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    with pytest.raises(SubdomainDiscoveryError, match="unexpected response"):
        discover_subdomains("example.com", retry_delay=0)


def test_exhausted_http_502_retries_raise_clear_error(monkeypatch):
    opener = Mock(side_effect=http_error(502))
    sleep = Mock()
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", sleep)
    with pytest.raises(SubdomainDiscoveryError, match="HTTP Error 502"):
        discover_subdomains("example.com", retries=2, retry_delay=0.5)
    assert opener.call_count == 3
    assert [call.args[0] for call in sleep.call_args_list] == [0.5, 1.0]


def test_connection_failure_is_reported(monkeypatch):
    opener = Mock(side_effect=ConnectionError("connection refused"))
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", Mock())
    with pytest.raises(SubdomainDiscoveryError, match="connection refused"):
        discover_subdomains("example.com", retries=0)
