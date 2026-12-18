"""Desktop-only resilience wrapper for passive CT subdomain discovery.

The stable CLI continues to call the core discovery function directly.
"""
from __future__ import annotations

import time

from reconx.subdomain_discovery import (
    SubdomainDiscoveryError,
    discover_subdomains,
)


_TRANSIENT_MARKERS = (
    "timed out",
    "timeout",
    "temporarily unavailable",
    "temporary failure",
    "connection reset",
    "connection aborted",
    "connection refused",
    "network is unreachable",
    "remote end closed connection",
    "internal server error",
    "bad gateway",
    "gateway timeout",
    "service unavailable",
    "502",
    "503",
    "504",
    "429",
)


def discover_subdomains_resilient(
    domain: str,
    timeout: float = 15,
    retries: int = 1,
    retry_delay: float = 1,
) -> list[str]:
    """Query CT with a longer desktop timeout and one bounded transient retry.

    Invalid responses and other non-transient errors are not retried. The
    function still raises SubdomainDiscoveryError after the final failure so
    the GUI can report the module accurately without failing the whole scan.
    """
    attempts = max(0, int(retries)) + 1
    for attempt in range(attempts):
        try:
            return discover_subdomains(domain, timeout=timeout)
        except SubdomainDiscoveryError as error:
            transient = any(marker in str(error).lower() for marker in _TRANSIENT_MARKERS)
            if not transient or attempt + 1 >= attempts:
                raise
            if retry_delay > 0:
                time.sleep(retry_delay)
    raise SubdomainDiscoveryError("Certificate Transparency query failed.")
