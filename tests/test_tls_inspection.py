from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from reconx import tls_inspection


class FakeTLSSocket:
    def __init__(self, certificate):
        self.certificate = certificate

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def getpeercert(self, binary_form=False):
        return b"fake-certificate" if binary_form else self.certificate

    def version(self):
        return "TLSv1.3"

    def cipher(self):
        return ("TLS_AES_256_GCM_SHA384", "TLSv1.3", 256)


def valid_certificate():
    future = datetime.now(timezone.utc) + timedelta(days=30)
    past = datetime.now(timezone.utc) - timedelta(days=1)
    return {
        "subject": ((("commonName", "example.com"),),),
        "issuer": ((("organizationName", "Example CA"),),),
        "subjectAltName": (("DNS", "example.com"), ("DNS", "www.example.com")),
        "notBefore": past.strftime("%b %d %H:%M:%S %Y GMT"),
        "notAfter": future.strftime("%b %d %H:%M:%S %Y GMT"),
    }


def test_inspect_tls_certificate_returns_certificate_metadata(monkeypatch):
    certificate = valid_certificate()
    tls_socket = FakeTLSSocket(certificate)
    context = Mock()
    context.wrap_socket.return_value = tls_socket
    monkeypatch.setattr(tls_inspection.ssl, "create_default_context", Mock(return_value=context))
    raw_socket = Mock()
    raw_socket.__enter__ = Mock(return_value=raw_socket)
    raw_socket.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(tls_inspection.socket, "create_connection", Mock(return_value=raw_socket))

    result = tls_inspection.inspect_tls_certificate("example.com", timeout=8)

    assert result["host"] == "example.com"
    assert result["subject"]["commonName"] == "example.com"
    assert result["issuer"]["organizationName"] == "Example CA"
    assert result["subject_alt_names"][1]["value"] == "www.example.com"
    assert result["is_expired"] is False
    assert result["days_remaining"] >= 29
    assert result["tls_version"] == "TLSv1.3"
    assert result["cipher"] == "TLS_AES_256_GCM_SHA384"
    assert len(result["sha256_fingerprint"]) == 64
    tls_inspection.socket.create_connection.assert_called_once_with(
        ("example.com", 443), timeout=8
    )
    context.wrap_socket.assert_called_once_with(raw_socket, server_hostname="example.com")


def test_inspect_tls_certificate_marks_expired_certificate(monkeypatch):
    certificate = valid_certificate()
    certificate["notAfter"] = (
        datetime.now(timezone.utc) - timedelta(days=3)
    ).strftime("%b %d %H:%M:%S %Y GMT")
    tls_socket = FakeTLSSocket(certificate)
    context = Mock()
    context.wrap_socket.return_value = tls_socket
    monkeypatch.setattr(tls_inspection.ssl, "create_default_context", Mock(return_value=context))
    raw_socket = Mock()
    raw_socket.__enter__ = Mock(return_value=raw_socket)
    raw_socket.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(tls_inspection.socket, "create_connection", Mock(return_value=raw_socket))

    result = tls_inspection.inspect_tls_certificate("example.com")

    assert result["is_expired"] is True
    assert result["days_remaining"] < 0


def test_inspect_tls_certificate_wraps_connection_errors(monkeypatch):
    monkeypatch.setattr(
        tls_inspection.socket,
        "create_connection",
        Mock(side_effect=TimeoutError("timed out")),
    )

    with pytest.raises(tls_inspection.TLSInspectionError, match="TLS inspection failed"):
        tls_inspection.inspect_tls_certificate("example.com")


def test_inspect_tls_certificate_rejects_untrusted_certificate(monkeypatch):
    context = Mock()
    context.wrap_socket.side_effect = tls_inspection.ssl.SSLCertVerificationError(
        "certificate verify failed"
    )
    monkeypatch.setattr(tls_inspection.ssl, "create_default_context", Mock(return_value=context))
    raw_socket = Mock()
    raw_socket.__enter__ = Mock(return_value=raw_socket)
    raw_socket.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(tls_inspection.socket, "create_connection", Mock(return_value=raw_socket))

    with pytest.raises(tls_inspection.TLSInspectionError, match="certificate verify failed"):
        tls_inspection.inspect_tls_certificate("example.com")
