"""Desktop wrapper for passive CT subdomain discovery.

The core discovery module owns retry and response handling so CLI and desktop
clients use the same provider resilience policy.
"""
from __future__ import annotations

from reconx.subdomain_discovery import discover_subdomains


def discover_subdomains_resilient(
    domain: str,
    timeout: float = 15,
    retries: int = 3,
    retry_delay: float = 0.5,
) -> list[str]:
    """Discover subdomains with the shared core retry policy."""
    return discover_subdomains(
        domain, timeout=timeout, retries=retries, retry_delay=retry_delay
    )
