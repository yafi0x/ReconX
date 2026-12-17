"""Passive HTTP security-header inspection over HTTPS."""

import ssl
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import certifi


SECURITY_HEADERS = {
    "strict-transport-security": "HSTS helps enforce HTTPS connections.",
    "content-security-policy": "CSP helps restrict the sources browsers may load.",
    "x-content-type-options": "Prevents MIME-type sniffing when set to nosniff.",
    "x-frame-options": "Legacy clickjacking protection via frame restrictions.",
    "referrer-policy": "Controls how much referrer information browsers send.",
    "permissions-policy": "Controls access to browser features and APIs.",
    "cross-origin-opener-policy": "Isolates browsing context groups.",
    "cross-origin-resource-policy": "Controls cross-origin resource loading.",
    "cross-origin-embedder-policy": "Controls cross-origin resources required for embedding.",
}


class HTTPSecurityHeadersError(Exception):
    """Raised when the HTTPS response cannot be inspected."""


def inspect_http_security_headers(host: str, timeout: float = 5) -> dict:
    """Fetch an HTTPS response and report common security headers.

    The response body is not read or stored. urllib follows normal redirects;
    checks apply to the final response returned by the server.
    """
    url = f"https://{host}/"
    request = Request(
        url,
        headers={"User-Agent": "ReconX/1.0 (+passive security header inspection)"},
        method="GET",
    )
    try:
        try:
            context = ssl.create_default_context(cafile=certifi.where())
            response = urlopen(request, timeout=timeout, context=context)
        except HTTPError as error:
            # Error status responses still carry useful response headers.
            response = error
        with response:
            headers = response.headers
            final_url = response.geturl()
            status_code = getattr(response, "status", getattr(response, "code", None))
            results = {}
            present_count = 0
            for name, description in SECURITY_HEADERS.items():
                value = headers.get(name)
                present = value is not None
                present_count += int(present)
                results[name] = {
                    "present": present,
                    "value": value,
                    "description": description,
                }
    except (URLError, OSError, TimeoutError, ValueError) as error:
        reason = getattr(error, "reason", error)
        raise HTTPSecurityHeadersError(
            f"Could not retrieve HTTPS response from {host}: {reason}"
        ) from error

    total = len(SECURITY_HEADERS)
    return {
        "host": host,
        "url": url,
        "final_url": final_url,
        "status_code": status_code,
        "headers_checked": total,
        "headers_present": present_count,
        "headers_missing": total - present_count,
        "headers": results,
        "note": "Presence checks only; values require manual review for secure configuration.",
    }
