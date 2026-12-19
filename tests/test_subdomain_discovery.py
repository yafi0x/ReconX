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


def http_error(status, url="https://crt.sh/"):
    return HTTPError(url, status, "temporary provider error", {}, BytesIO(b""))


def crt_payload(*names):
    return json.dumps([{"name_value": "\n".join(names)}]).encode()


def spotter_payload(*names):
    return json.dumps([{"id": "123", "dns_names": list(names)}]).encode()


def test_aggregates_and_deduplicates_both_providers(monkeypatch):
    opener = Mock(side_effect=[
        FakeResponse(crt_payload("www.example.com", "mail.example.com")),
        FakeResponse(spotter_payload("www.example.com", "api.example.com")),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)

    result = discover_subdomains("example.com", retry_delay=0)

    assert result == [
        "api.example.com", "mail.example.com", "www.example.com"
    ]
    assert opener.call_count == 2
    assert "crt.sh" in opener.call_args_list[0].args[0].full_url
    assert "api.certspotter.com" in opener.call_args_list[1].args[0].full_url
    assert opener.call_args_list[0].args[0].get_header("User-agent") == USER_AGENT


def test_keeps_crt_sh_results_when_certspotter_fails(monkeypatch):
    opener = Mock(side_effect=[
        FakeResponse(crt_payload("www.example.com")),
        http_error(502, "https://api.certspotter.com/v1/issuances"),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", Mock())

    assert discover_subdomains("example.com", retries=0, retry_delay=0) == [
        "www.example.com"
    ]


def test_uses_certspotter_when_crt_sh_fails(monkeypatch):
    opener = Mock(side_effect=[
        http_error(502),
        FakeResponse(spotter_payload("api.example.com", "*.example.com")),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", Mock())

    assert discover_subdomains(
        "example.com", retries=0, retry_delay=0
    ) == ["api.example.com"]


def test_fails_only_when_both_providers_fail(monkeypatch):
    opener = Mock(side_effect=[
        http_error(502),
        http_error(503, "https://api.certspotter.com/v1/issuances"),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", Mock())

    with pytest.raises(SubdomainDiscoveryError, match="All Certificate"):
        discover_subdomains("example.com", retries=0, retry_delay=0)


def test_retries_http_502_then_succeeds(monkeypatch):
    opener = Mock(side_effect=[
        http_error(502),
        FakeResponse(crt_payload("www.example.com")),
        FakeResponse(spotter_payload()),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", Mock())

    assert discover_subdomains("example.com", retry_delay=0) == [
        "www.example.com"
    ]
    assert opener.call_count == 3


def test_retries_network_timeout(monkeypatch):
    opener = Mock(side_effect=[
        socket.timeout("read timed out"),
        FakeResponse(crt_payload("api.example.com")),
        FakeResponse(spotter_payload()),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    monkeypatch.setattr("reconx.subdomain_discovery.time.sleep", Mock())

    assert discover_subdomains("example.com", retry_delay=0) == [
        "api.example.com"
    ]


def test_empty_provider_result_is_valid(monkeypatch):
    opener = Mock(side_effect=[
        FakeResponse(b"[]"),
        FakeResponse(b"[]"),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    assert discover_subdomains("example.com", retry_delay=0) == []


def test_filters_out_of_scope_and_invalid_names(monkeypatch):
    opener = Mock(side_effect=[
        FakeResponse(crt_payload(
            "example.com", "notexample.com", "bad label.example.com",
            "www.example.com"
        )),
        FakeResponse(spotter_payload("*.example.com", "api.example.net")),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    assert discover_subdomains("example.com", retry_delay=0) == [
        "www.example.com"
    ]


def test_malformed_json_from_one_provider_does_not_discard_other(monkeypatch):
    opener = Mock(side_effect=[
        FakeResponse(b"not json"),
        FakeResponse(spotter_payload("safe.example.com")),
    ])
    monkeypatch.setattr("reconx.subdomain_discovery.urlopen", opener)
    assert discover_subdomains("example.com", retry_delay=0) == [
        "safe.example.com"
    ]
