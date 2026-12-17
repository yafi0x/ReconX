"""WHOIS registration lookups for domain names."""

from datetime import date, datetime

import whois


class WHOISLookupError(RuntimeError):
    """Raised when WHOIS lookup cannot be completed."""


def _to_json_value(value):
    """Convert WHOIS values into JSON-compatible values."""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (list, tuple, set)):
        return [_to_json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _to_json_value(item) for key, item in value.items()}
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def lookup_whois(domain: str, timeout: float = 5) -> dict:
    """Return normalized WHOIS registration data for a domain."""
    try:
        result = whois.whois(domain, timeout=timeout)
    except Exception as error:
        raise WHOISLookupError(f"WHOIS query failed: {error}") from error

    if not result:
        raise WHOISLookupError("The WHOIS server returned no registration data.")

    try:
        data = dict(result)
    except (TypeError, ValueError) as error:
        raise WHOISLookupError("WHOIS response could not be parsed.") from error

    normalized = {
        str(key): _to_json_value(value)
        for key, value in data.items()
        if value is not None
    }
    if not normalized:
        raise WHOISLookupError("The WHOIS server returned no registration data.")
    return normalized
