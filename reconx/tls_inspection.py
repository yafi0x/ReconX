"""TLS certificate inspection for an explicitly supplied host."""

import hashlib
import socket
import ssl
from datetime import datetime, timezone


class TLSInspectionError(RuntimeError):
    """Raised when a TLS connection or certificate inspection fails."""


def _format_name(name):
    """Convert the nested subject/issuer tuple returned by ssl to a dictionary."""
    return {
        key: value
        for group in (name or ())
        for key, value in group
    }


def inspect_tls_certificate(host: str, port: int = 443, timeout: float = 5) -> dict:
    """Connect to host:port and return verified TLS certificate metadata."""
    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as raw_socket:
            with context.wrap_socket(raw_socket, server_hostname=host) as tls_socket:
                certificate = tls_socket.getpeercert()
                certificate_der = tls_socket.getpeercert(binary_form=True)
                if not certificate or not certificate_der:
                    raise TLSInspectionError("The server did not provide a readable TLS certificate.")

                not_before = datetime.fromtimestamp(
                    ssl.cert_time_to_seconds(certificate["notBefore"]),
                    tz=timezone.utc,
                )
                not_after = datetime.fromtimestamp(
                    ssl.cert_time_to_seconds(certificate["notAfter"]),
                    tz=timezone.utc,
                )
                now = datetime.now(timezone.utc)
                days_remaining = (not_after - now).days
                cipher = tls_socket.cipher()

                return {
                    "host": host,
                    "port": port,
                    "subject": _format_name(certificate.get("subject")),
                    "issuer": _format_name(certificate.get("issuer")),
                    "subject_alt_names": [
                        {"type": kind, "value": value}
                        for kind, value in certificate.get("subjectAltName", ())
                    ],
                    "valid_from": not_before.isoformat(),
                    "valid_until": not_after.isoformat(),
                    "is_expired": not_after <= now,
                    "days_remaining": days_remaining,
                    "sha256_fingerprint": hashlib.sha256(certificate_der).hexdigest(),
                    "tls_version": tls_socket.version(),
                    "cipher": cipher[0] if cipher else None,
                }
    except TLSInspectionError:
        raise
    except (OSError, ssl.SSLError, ValueError, KeyError) as error:
        raise TLSInspectionError(
            f"TLS inspection failed for {host}:{port}: {error}"
        ) from error
