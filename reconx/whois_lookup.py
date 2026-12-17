"""WHOIS registration data lookup."""

from datetime import date, datetime

import whois


class WHOISLookupError(RuntimeError):
    """Raised when WHOIS information cannot be retrieved."""


def _normalize_value(value):
    """Convert WHOIS values into JSON-serializable values."""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (list, tuple, set)):
        return [_normalize_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _normalize_value(item) for key, item in value.items()}
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def lookup_whois(domain: str) -> dict:
    """Return normalized WHOIS data for a domain."""
    try:
        result = whois.whois(domain)
    except Exception as error:
        raise WHOISLookupError(f"WHOIS lookup failed: {error}") from error

    if not result:
        raise WHOISLookupError("No WHOIS information was returned.")

    try:
        data = dict(result)
    except (TypeError, ValueError) as error:
        raise WHOISLookupError("WHOIS response could not be parsed.") from error

    normalized = {
        str(key): _normalize_value(value)
        for key, value in data.items()
        if value is not None
    }
    if not normalized:
        raise WHOISLookupError("No WHOIS information was returned.")

    return normalized
