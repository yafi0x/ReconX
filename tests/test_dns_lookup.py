from types import SimpleNamespace
from unittest.mock import Mock

import dns.resolver
import pytest

from reconx import dns_lookup


def test_lookup_dns_records_formats_supported_record_types(monkeypatch):
    answers = {
        "A": [SimpleNamespace(to_text=lambda: "192.0.2.1")],
        "AAAA": [SimpleNamespace(to_text=lambda: "2001:db8::1")],
        "MX": [
            SimpleNamespace(
                preference=10,
                exchange=SimpleNamespace(
                    to_text=lambda omit_final_dot=True: "mail.example.com"
                ),
            )
        ],
        "NS": [
            SimpleNamespace(
                target=SimpleNamespace(
                    to_text=lambda omit_final_dot=True: "ns1.example.com"
                )
            )
        ],
        "TXT": [SimpleNamespace(to_text=lambda: '"v=spf1 -all"')],
    }

    class Answer(list):
        @property
        def rrset(self):
            return self

    resolver = Mock()
    resolver.resolve.side_effect = lambda domain, record_type, **kwargs: Answer(
        answers[record_type]
    )
    monkeypatch.setattr(dns_lookup.dns.resolver, "Resolver", Mock(return_value=resolver))

    result = dns_lookup.lookup_dns_records("example.com", timeout=3)

    assert result == {
        "A": ["192.0.2.1"],
        "AAAA": ["2001:db8::1"],
        "MX": ["10 mail.example.com"],
        "NS": ["ns1.example.com"],
        "TXT": ['"v=spf1 -all"'],
    }
    assert resolver.resolve.call_count == 5
    assert [call.args[1] for call in resolver.resolve.call_args_list] == [
        "A", "AAAA", "MX", "NS", "TXT"
    ]
    assert all(call.kwargs["lifetime"] == 3 for call in resolver.resolve.call_args_list)
    assert all(
        call.kwargs["raise_on_no_answer"] is False
        for call in resolver.resolve.call_args_list
    )


def test_lookup_dns_records_returns_empty_list_when_record_is_absent(monkeypatch):
    resolver = Mock()
    resolver.resolve.return_value = SimpleNamespace(rrset=None)
    monkeypatch.setattr(dns_lookup.dns.resolver, "Resolver", Mock(return_value=resolver))

    result = dns_lookup.lookup_dns_records("example.com")

    assert all(records == [] for records in result.values())


def test_lookup_dns_records_raises_clear_error_on_timeout(monkeypatch):
    resolver = Mock()
    resolver.resolve.side_effect = dns.resolver.LifetimeTimeout()
    monkeypatch.setattr(dns_lookup.dns.resolver, "Resolver", Mock(return_value=resolver))

    with pytest.raises(
        dns_lookup.DNSLookupError,
        match=r"A lookup timed out after 5 seconds",
    ):
        dns_lookup.lookup_dns_records("example.com")


def test_lookup_dns_records_uses_custom_timeout_in_error(monkeypatch):
    resolver = Mock()
    resolver.resolve.side_effect = dns.resolver.LifetimeTimeout()
    monkeypatch.setattr(dns_lookup.dns.resolver, "Resolver", Mock(return_value=resolver))

    with pytest.raises(
        dns_lookup.DNSLookupError,
        match=r"A lookup timed out after 2 seconds",
    ):
        dns_lookup.lookup_dns_records("example.com", timeout=2)



def test_lookup_dns_records_treats_no_answer_as_missing_record(monkeypatch):
    resolver = Mock()
    resolver.resolve.side_effect = dns.resolver.NoAnswer()
    monkeypatch.setattr(
        dns_lookup.dns.resolver, "Resolver", Mock(return_value=resolver)
    )

    result = dns_lookup.lookup_dns_records("example.com")

    assert result == {record_type: [] for record_type in dns_lookup.RECORD_TYPES}
    assert resolver.resolve.call_count == len(dns_lookup.RECORD_TYPES)


def test_lookup_dns_records_treats_nxdomain_as_no_records(monkeypatch):
    resolver = Mock()
    resolver.resolve.side_effect = dns.resolver.NXDOMAIN()
    monkeypatch.setattr(
        dns_lookup.dns.resolver, "Resolver", Mock(return_value=resolver)
    )

    result = dns_lookup.lookup_dns_records("does-not-exist.invalid")

    assert result == {record_type: [] for record_type in dns_lookup.RECORD_TYPES}
    assert resolver.resolve.call_count == len(dns_lookup.RECORD_TYPES)


def test_lookup_dns_records_wraps_no_nameservers_error(monkeypatch):
    resolver = Mock()
    resolver.resolve.side_effect = dns.resolver.NoNameservers()
    monkeypatch.setattr(
        dns_lookup.dns.resolver, "Resolver", Mock(return_value=resolver)
    )

    with pytest.raises(dns_lookup.DNSLookupError, match="A lookup failed"):
        dns_lookup.lookup_dns_records("example.com")


def test_lookup_dns_records_preserves_original_dns_error(monkeypatch):
    original_error = dns.exception.DNSException("resolver failure")
    resolver = Mock()
    resolver.resolve.side_effect = original_error
    monkeypatch.setattr(
        dns_lookup.dns.resolver, "Resolver", Mock(return_value=resolver)
    )

    with pytest.raises(dns_lookup.DNSLookupError) as exc_info:
        dns_lookup.lookup_dns_records("example.com")

    assert exc_info.value.__cause__ is original_error
    assert resolver.resolve.call_count == 1
