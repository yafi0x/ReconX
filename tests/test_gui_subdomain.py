from unittest.mock import Mock

from reconx.gui_subdomain import discover_subdomains_resilient


def test_gui_wrapper_uses_shared_retry_policy(monkeypatch):
    lookup = Mock(return_value=["www.example.com"])
    monkeypatch.setattr("reconx.gui_subdomain.discover_subdomains", lookup)
    result = discover_subdomains_resilient(
        "example.com", timeout=15, retries=3, retry_delay=0.25
    )
    assert result == ["www.example.com"]
    lookup.assert_called_once_with(
        "example.com", timeout=15, retries=3, retry_delay=0.25
    )
