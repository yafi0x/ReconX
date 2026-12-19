"""Passive subdomain discovery using public Certificate Transparency logs.

This module queries crt.sh. It does not brute-force names or actively scan hosts.
"""
import json
import socket
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CRT_SH_URL = "https://crt.sh/"
DEFAULT_TIMEOUT = 10
DEFAULT_RETRIES = 3
DEFAULT_RETRY_DELAY = 0.5
RETRYABLE_HTTP_STATUSES = {429, 500, 502, 503, 504}
USER_AGENT = "ReconX/1.0 (+https://github.com/yafi0x/ReconX)"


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


def _is_retryable_network_error(error: Exception) -> bool:
    """Return whether a URL/network exception is likely temporary."""
    if isinstance(error, (TimeoutError, socket.timeout, ConnectionError)):
        return True
    if isinstance(error, URLError):
        return isinstance(
            error.reason, (TimeoutError, socket.timeout, ConnectionError, OSError)
        )
    return False


def _fetch_ct_entries(request: Request, timeout: float, retries: int,
                      retry_delay: float) -> list:
    """Fetch and decode CT entries, retrying temporary provider/network errors."""
    attempts = max(0, int(retries)) + 1
    for attempt in range(attempts):
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = response.read()
            if not payload or not payload.strip():
                raise SubdomainDiscoveryError(
                    "Certificate Transparency service returned an empty response."
                )
            try:
                entries = json.loads(payload.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as error:
                raise SubdomainDiscoveryError(
                    "Certificate Transparency service returned invalid JSON."
                ) from error
            if not isinstance(entries, list):
                raise SubdomainDiscoveryError(
                    "Certificate Transparency service returned an unexpected response."
                )
            return entries
        except HTTPError as error:
            if error.code not in RETRYABLE_HTTP_STATUSES or attempt + 1 >= attempts:
                raise SubdomainDiscoveryError(
                    f"Certificate Transparency query failed: {error}"
                ) from error
            if retry_delay > 0:
                time.sleep(retry_delay * (2 ** attempt))
        except (URLError, TimeoutError, socket.timeout, ConnectionError, OSError) as error:
            if not _is_retryable_network_error(error) or attempt + 1 >= attempts:
                raise SubdomainDiscoveryError(
                    f"Certificate Transparency query failed: {error}"
                ) from error
            if retry_delay > 0:
                time.sleep(retry_delay * (2 ** attempt))
    raise SubdomainDiscoveryError(
        f"Certificate Transparency query failed after {attempts} attempts."
    )


def discover_subdomains(
    domain: str,
    timeout: float = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    retry_delay: float = DEFAULT_RETRY_DELAY,
) -> list[str]:
    """Return unique subdomains found in crt.sh Certificate Transparency data.

    Temporary HTTP failures and network timeouts are retried with exponential
    backoff. A final provider failure is reported so callers can continue a scan.
    """
    normalized_domain = domain.strip().rstrip(".").encode("idna").decode("ascii").lower()
    params = urlencode({"q": f"%.{normalized_domain}", "output": "json"})
    request = Request(
        f"{CRT_SH_URL}?{params}",
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    entries = _fetch_ct_entries(request, timeout, retries, retry_delay)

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
