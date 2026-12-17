"""Passive subdomain discovery using public Certificate Transparency logs.

This module queries crt.sh. It does not brute-force names or actively scan hosts.
"""

import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


CRT_SH_URL = "https://crt.sh/"


class SubdomainDiscoveryError(RuntimeError):
    """Raised when passive subdomain discovery cannot be completed."""


def _normalize_hostname(hostname: str, domain: str) -> str | None:
    """Normalize a certificate name and keep only subdomains of the target."""
    hostname = hostname.strip().lower().rstrip(".")
    if hostname.startswith("*."):
        hostname = hostname[2:]
    if not hostname or "*" in hostname:
        return None
    try:
        hostname = hostname.encode("idna").decode("ascii")
    except UnicodeError:
        return None
    if hostname == domain or not hostname.endswith("." + domain):
        return None
    labels = hostname.split(".")
    if any(
        not label or len(label) > 63
        or label.startswith("-") or label.endswith("-")
        or not all(char.isalnum() or char == "-" for char in label)
        for label in labels
    ):
        return None
    return hostname


def discover_subdomains(domain: str, timeout: float = 5) -> list[str]:
    """Return unique subdomains found in crt.sh Certificate Transparency data."""
    normalized_domain = domain.strip().rstrip(".").encode("idna").decode("ascii").lower()
    params = urlencode({"q": f"%.{normalized_domain}", "output": "json"})
    request = Request(
        f"{CRT_SH_URL}?{params}",
        headers={"User-Agent": "ReconX passive subdomain discovery"},
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = response.read().decode("utf-8")
        entries = json.loads(payload)
    except (HTTPError, URLError, TimeoutError, OSError, UnicodeError) as error:
        raise SubdomainDiscoveryError(
            f"Certificate Transparency query failed: {error}"
        ) from error
    except json.JSONDecodeError as error:
        raise SubdomainDiscoveryError(
            "Certificate Transparency service returned invalid JSON."
        ) from error

    if not isinstance(entries, list):
        raise SubdomainDiscoveryError(
            "Certificate Transparency service returned an unexpected response."
        )

    discovered = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        names = entry.get("name_value", "")
        if not isinstance(names, str):
            continue
        for name in names.splitlines():
            hostname = _normalize_hostname(name, normalized_domain)
            if hostname:
                discovered.add(hostname)
    return sorted(discovered)
