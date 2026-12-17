"""Passive web technology fingerprinting from public HTTPS response clues."""

import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


MAX_BODY_BYTES = 1_000_000
SIGNATURES = [
    ("WordPress", "CMS", (r"wp-content/", r"wp-includes/", r'name=["\']generator["\'][^>]*wordpress')),
    ("Drupal", "CMS", (r"drupalsettings", r"/sites/default/files/", r'name=["\']generator["\'][^>]*drupal')),
    ("Joomla", "CMS", (r"/media/system/js/", r'name=["\']generator["\'][^>]*joomla')),
    ("React", "JavaScript framework", (r"__react", r"react-dom", r"data-reactroot")),
    ("Next.js", "JavaScript framework", (r"/_next/static/", r"__next_data__")),
    ("Nuxt", "JavaScript framework", (r"/_nuxt/", r"__nuxt")),
    ("Vue.js", "JavaScript framework", (r"vue\.runtime", r"data-v-[0-9a-f]{6,}")),
    ("Angular", "JavaScript framework", (r"ng-version=", r"angular\.js")),
    ("jQuery", "JavaScript library", (r"jquery(?:\.min)?\.js",)),
    ("Bootstrap", "CSS framework", (r"bootstrap(?:\.min)?\.(?:css|js)",)),
    ("Tailwind CSS", "CSS framework", (r"tailwindcss",)),
    ("Google Analytics", "Analytics", (r"googletagmanager\.com/gtag/js", r"google-analytics\.com/analytics\.js")),
    ("Google Tag Manager", "Tag management", (r"googletagmanager\.com/gtm\.js",)),
    ("Cloudflare", "CDN / proxy", (r"cf-ray", r"__cf_bm")),
    ("Varnish", "Caching / proxy", (r"x-varnish",)),
    ("Nginx", "Web server", (r"^nginx(?:/|$)",)),
    ("Apache", "Web server", (r"^apache(?:/|$)",)),
    ("Microsoft IIS", "Web server", (r"^microsoft-iis(?:/|$)",)),
]


class TechnologyFingerprintError(Exception):
    """Raised when the HTTPS response cannot be inspected."""


def _add_finding(found, name, category, evidence):
    item = found.setdefault(name, {"name": name, "category": category,
                                   "confidence": "Low", "evidence": []})
    if evidence not in item["evidence"]:
        item["evidence"].append(evidence)
    if len(item["evidence"]) >= 2:
        item["confidence"] = "High"
    elif item["confidence"] != "High":
        item["confidence"] = "Medium"


def fingerprint_web_technologies(host: str, timeout: float = 5) -> dict:
    """Inspect one HTTPS root response; retain at most 1 MB of HTML."""
    url = f"https://{host}/"
    request = Request(
        url,
        headers={"User-Agent": "ReconX/1.0 (+passive technology fingerprinting)"},
        method="GET",
    )
    try:
        try:
            response = urlopen(request, timeout=timeout)
        except HTTPError as error:
            response = error
        with response:
            final_url = response.geturl()
            if urlparse(final_url).scheme.lower() != "https":
                raise TechnologyFingerprintError(
                    "Redirected response was not HTTPS; refusing to inspect it."
                )
            status_code = getattr(response, "status", getattr(response, "code", None))
            headers = response.headers
            body = response.read(MAX_BODY_BYTES).decode("utf-8", errors="ignore")
    except TechnologyFingerprintError:
        raise
    except (URLError, OSError, TimeoutError, ValueError) as error:
        reason = getattr(error, "reason", error)
        raise TechnologyFingerprintError(
            f"Could not retrieve HTTPS response from {host}: {reason}"
        ) from error

    found = {}
    server = headers.get("Server", "")
    powered_by = headers.get("X-Powered-By", "")
    generator = ""
    match = re.search(
        r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)',
        body, re.IGNORECASE,
    )
    if match:
        generator = match.group(1)

    for label, value in (("Server", server), ("X-Powered-By", powered_by),
                         ("HTML generator", generator)):
        if value:
            _add_finding(found, value.strip(), label, f"{label}: {value.strip()}")

    searchable = body.lower()
    for name, category, patterns in SIGNATURES:
        evidence = []
        for pattern in patterns:
            if re.search(pattern, searchable if pattern not in (r"^nginx(?:/|$)", r"^apache(?:/|$)", r"^microsoft-iis(?:/|$)") else server.lower(), re.IGNORECASE):
                evidence.append(f"Matched response signature: {pattern}")
        if evidence:
            for item in evidence:
                _add_finding(found, name, category, item)

    technologies = sorted(found.values(), key=lambda item: (item["category"], item["name"]))
    return {
        "host": host,
        "url": url,
        "final_url": final_url,
        "status_code": status_code,
        "technologies": technologies,
        "body_bytes_inspected": min(len(body.encode("utf-8")), MAX_BODY_BYTES),
        "body_limit_bytes": MAX_BODY_BYTES,
        "note": "Fingerprinting is heuristic. Results may be incomplete or inaccurate; absence does not prove a technology is unused.",
    }
