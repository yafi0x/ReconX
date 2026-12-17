from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
import whois

from reconx.whois_lookup import WHOISLookupError, lookup_whois


def test_lookup_whois_returns_registration_data(monkeypatch):
    response = {
        "domain_name": "EXAMPLE.COM",
        "registrar": "Example Registrar",
        "creation_date": datetime(2020, 1, 1, tzinfo=timezone.utc),
        "name_servers": ["NS1.EXAMPLE.COM", "NS2.EXAMPLE.COM"],
        "status": None,
    }
    query = Mock(return_value=response)
    monkeypatch.setattr(whois, "whois", query)

    result = lookup_whois("example.com", timeout=8)

    query.assert_called_once_with("example.com", timeout=8)
    assert result["domain_name"] == "EXAMPLE.COM"
    assert result["creation_date"] == "2020-01-01T00:00:00+00:00"
    assert result["name_servers"] == ["NS1.EXAMPLE.COM", "NS2.EXAMPLE.COM"]
    assert "status" not in result


def test_lookup_whois_converts_date_values(monkeypatch):
    query = Mock(return_value={"expiration_date": datetime(2030, 1, 1)})
    monkeypatch.setattr(whois, "whois", query)

    result = lookup_whois("example.com")

    assert result["expiration_date"] == "2030-01-01T00:00:00"


def test_lookup_whois_wraps_query_errors(monkeypatch):
    query = Mock(side_effect=TimeoutError("server timed out"))
    monkeypatch.setattr(whois, "whois", query)

    with pytest.raises(WHOISLookupError, match="WHOIS query failed"):
        lookup_whois("example.com")


def test_lookup_whois_rejects_empty_response(monkeypatch):
    monkeypatch.setattr(whois, "whois", Mock(return_value={}))

    with pytest.raises(WHOISLookupError, match="no registration data"):
        lookup_whois("example.com")
