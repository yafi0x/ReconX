"""Passive subdomain discovery using multiple public Certificate Transparency providers.

Queries crt.sh and SSLMate Cert Spotter independently, merges their DNS names,
and keeps only names belonging to the requested domain.
"""
import json
import logging
import os
import socket
import ssl
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import certifi

CRT_SH_URL = "https://crt.sh/"
CERTSPOTTER_URL = "https://api.certspotter.com/v1/issuances"
DEFAULT_TIMEOUT = 10
DEFAULT_RETRIES = 2
DEFAULT_RETRY_DELAY = 0.5
MAX_CERTSPOTTER_PAGES = 3
RETRYABLE_HTTP_STATUSES = {429, 500, 502, 503, 504}
USER_AGENT = "ReconX/1.2 (+https://github.com/yafi0x/ReconX)"
LOGGER = logging.getLogger(__name__)


class SubdomainDiscoveryError(RuntimeError):
    """Raised when all configured Certificate Transparency providers fail."""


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
        # Certificate verification errors are configuration/trust failures;
        # retrying cannot repair the local CA store.
        if isinstance(error.reason, ssl.SSLCertVerificationError):
            return False
        return isinstance(
            error.reason, (TimeoutError, socket.timeout, ConnectionError, OSError)
        )
    return False


def _fetch_json(request: Request, timeout: float, retries: int,
                retry_delay: float):
    """Fetch and decode JSON with verified TLS and bounded exponential backoff."""
    attempts = max(0, int(retries)) + 1
    tls_context = ssl.create_default_context(cafile=certifi.where())
    for attempt in range(attempts):
        try:
            with urlopen(request, timeout=timeout, context=tls_context) as response:
                payload = response.read()
            if not payload or not payload.strip():
                raise SubdomainDiscoveryError("Provider returned an empty response.")
            try:
                return json.loads(payload.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as error:
                raise SubdomainDiscoveryError(
                    "Provider returned invalid JSON."
                ) from error
        except HTTPError as error:
            message = f"HTTP {error.code}: {error.reason}"
            if error.code not in RETRYABLE_HTTP_STATUSES or attempt + 1 >= attempts:
                raise SubdomainDiscoveryError(message) from error
            if retry_delay > 0:
                time.sleep(retry_delay * (2 ** attempt))
        except (URLError, TimeoutError, socket.timeout, ConnectionError, OSError) as error:
            if not _is_retryable_network_error(error) or attempt + 1 >= attempts:
                raise SubdomainDiscoveryError(
                    f"Network request failed: {error}"
                ) from error
            if retry_delay > 0:
                time.sleep(retry_delay * (2 ** attempt))
    raise SubdomainDiscoveryError(f"Request failed after {attempts} attempts.")


def _build_request(url: str) -> Request:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    api_key = os.environ.get("CERTSPOTTER_API_KEY", "").strip()
    if url.startswith(CERTSPOTTER_URL) and api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return Request(url, headers=headers)


def _crt_sh_names(domain: str, timeout: float, retries: int,
                  retry_delay: float) -> set[str]:
    # urlencode escapes '%' as '%25', producing crt.sh's expected q=%25.domain.
    params = urlencode({"q": f"%.{domain}", "output": "json"})
    entries = _fetch_json(
        _build_request(f"{CRT_SH_URL}?{params}"),
        timeout, retries, retry_delay,
    )
    if not isinstance(entries, list):
        raise SubdomainDiscoveryError("crt.sh returned an unexpected response.")
    names = set()
    for entry in entries:
        if isinstance(entry, dict) and isinstance(entry.get("name_value"), str):
            names.update(entry["name_value"].splitlines())
    return names


def _certspotter_names(domain: str, timeout: float, retries: int,
                       retry_delay: float) -> set[str]:
    """Fetch up to a few pages from SSLMate Cert Spotter's CT Search API."""
    names = set()
    after = None
    for _ in range(MAX_CERTSPOTTER_PAGES):
        params = [
            ("domain", domain),
            ("include_subdomains", "true"),
            ("expand", "dns_names"),
        ]
        if after:
            params.append(("after", after))
        url = f"{CERTSPOTTER_URL}?{urlencode(params)}"
        entries = _fetch_json(
            _build_request(url), timeout, retries, retry_delay
        )
        if not isinstance(entries, list):
            raise SubdomainDiscoveryError(
                "Cert Spotter returned an unexpected response."
            )
        if not entries:
            break
        for entry in entries:
            if isinstance(entry, dict):
                dns_names = entry.get("dns_names", [])
                if isinstance(dns_names, list):
                    names.update(name for name in dns_names if isinstance(name, str))
        last_id = entries[-1].get("id") if isinstance(entries[-1], dict) else None
        if not last_id or len(entries) < 100:
            break
        after = str(last_id)
    return names


def discover_subdomains(
    domain: str,
    timeout: float = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    retry_delay: float = DEFAULT_RETRY_DELAY,
) -> list[str]:
    """Return deduplicated subdomains aggregated from public CT providers.

    Providers are queried independently. Failures are logged and do not discard
    results from a healthy provider. Cert Spotter optionally accepts
    CERTSPOTTER_API_KEY as a Bearer token.
    """
    normalized_domain = (
        domain.strip().rstrip(".").encode("idna").decode("ascii").lower()
    )
    providers = (
        ("crt.sh", _crt_sh_names),
        ("Cert Spotter", _certspotter_names),
    )
    discovered = set()
    failures = []
    successful_providers = 0

    for provider_name, fetch_names in providers:
        try:
            raw_names = fetch_names(
                normalized_domain, timeout, retries, retry_delay
            )
            successful_providers += 1
            provider_names = {
                hostname for name in raw_names
                if (hostname := _normalize_hostname(name, normalized_domain))
            }
            discovered.update(provider_names)
            if provider_names:
                LOGGER.info("%s: succeeded; found %d subdomains.",
                            provider_name, len(provider_names))
            else:
                LOGGER.info("%s: succeeded; returned zero matching subdomains.",
                            provider_name)
        except SubdomainDiscoveryError as error:
            failures.append(f"{provider_name}: {error}")
            LOGGER.warning("%s: failed: %s", provider_name, error)

    if successful_providers == 0:
        raise SubdomainDiscoveryError(
            "All Certificate Transparency providers failed: "
            + "; ".join(failures)
        )
    return sorted(discovered)
