from unittest.mock import Mock

import pytest

from reconx.subdomain_discovery import SubdomainDiscoveryError
from reconx.gui_subdomain import discover_subdomains_resilient


def test_retries_once_after_read_timeout(monkeypatch):
    lookup = Mock(side_effect=[
        SubdomainDiscoveryError("Certificate Transparency query failed: The read operation timed out"),
        ["www.example.com"],
    ])
    monkeypatch.setattr("reconx.gui_subdomain.discover_subdomains", lookup)
    monkeypatch.setattr("reconx.gui_subdomain.time.sleep", Mock())

    result = discover_subdomains_resilient("example.com", timeout=15)

    assert result == ["www.example.com"]
    assert lookup.call_count == 2
    assert lookup.call_args.kwargs["timeout"] == 15


def test_does_not_retry_non_transient_ct_error(monkeypatch):
    lookup = Mock(side_effect=SubdomainDiscoveryError("Certificate Transparency service returned invalid JSON."))
    monkeypatch.setattr("reconx.gui_subdomain.discover_subdomains", lookup)

    with pytest.raises(SubdomainDiscoveryError, match="invalid JSON"):
        discover_subdomains_resilient("example.com")

    assert lookup.call_count == 1


def test_raises_after_retry_is_exhausted(monkeypatch):
    lookup = Mock(side_effect=SubdomainDiscoveryError("The read operation timed out"))
    monkeypatch.setattr("reconx.gui_subdomain.discover_subdomains", lookup)
    monkeypatch.setattr("reconx.gui_subdomain.time.sleep", Mock())

    with pytest.raises(SubdomainDiscoveryError, match="timed out"):
        discover_subdomains_resilient("example.com", retries=1)

    assert lookup.call_count == 2


@pytest.mark.parametrize(
    "message",
    [
        "Certificate Transparency query failed: HTTP Error 503: Service Unavailable",
        "Certificate Transparency query failed: [Errno 111] Connection refused",
        "Certificate Transparency query failed: Network is unreachable",
    ],
)
def test_retries_common_temporary_service_and_network_failures(monkeypatch, message):
    lookup = Mock(side_effect=[SubdomainDiscoveryError(message), ["api.example.com"]])
    monkeypatch.setattr("reconx.gui_subdomain.discover_subdomains", lookup)
    monkeypatch.setattr("reconx.gui_subdomain.time.sleep", Mock())

    assert discover_subdomains_resilient("example.com") == ["api.example.com"]
    assert lookup.call_count == 2
