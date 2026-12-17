# Reconnaissance Modules

ReconX runs one lookup module per command. Each module returns data for display and report generation.

## DNS lookup

Option: `--dns`

Queries these record types:

- **A** — IPv4 addresses
- **AAAA** — IPv6 addresses
- **MX** — mail exchangers and preference values
- **NS** — authoritative name server records
- **TXT** — text records

A record type with no answer is represented by an empty list. DNS failures and timeouts are reported as lookup errors.

## WHOIS lookup

Option: `--whois`

Retrieves available domain registration information through the `python-whois` package. Returned dates and other values are normalized into JSON-compatible data. The fields available depend on the domain registry and WHOIS server.

## Passive subdomain discovery

Option: `--subdomains`

Queries [crt.sh](https://crt.sh/) for publicly available Certificate Transparency entries. Names are normalized, checked to ensure they belong to the requested domain, deduplicated, and sorted.

This is passive discovery: ReconX does not brute-force subdomain names or actively scan the discovered hosts. Certificate records may be incomplete, stale, or contain names that are no longer active.

## TLS certificate inspection

Option: `--tls`

Connects to the target on TCP port 443 using Python's default certificate-verifying TLS context. The result includes certificate subject and issuer, subject alternative names, validity dates, expiration status, remaining days, SHA-256 fingerprint, negotiated TLS version, and cipher.

A successful certificate check does not constitute a complete security assessment of the host.

## HTTPS security-header inspection

Option: `--http-headers`

Sends an HTTPS GET request to the target's root path and checks for these response headers:

- Strict-Transport-Security
- Content-Security-Policy
- X-Content-Type-Options
- X-Frame-Options
- Referrer-Policy
- Permissions-Policy
- Cross-Origin-Opener-Policy
- Cross-Origin-Resource-Policy
- Cross-Origin-Embedder-Policy

The response body is not stored. Redirects are followed, and the checks apply to the final response. HTTP error responses can still provide headers for inspection.

A header being present does not guarantee that its value is configured securely. Review values in context.

## Web technology fingerprinting

Option: `--tech`

Makes one HTTPS GET request to the target's root page and inspects a bounded response body (up to 1 MB), response headers, and common HTML/resource signatures. It can identify clues associated with technologies such as WordPress, Drupal, Joomla, React, Next.js, Vue.js, Angular, jQuery, Bootstrap, Tailwind CSS, Google Analytics, Cloudflare, Nginx, and Apache.

Findings include a category, confidence estimate, and the evidence that triggered the match. Fingerprinting is heuristic: technologies can be hidden, customized, or falsely indicated by cached/third-party content. An unrecognized result does not prove a technology is absent. Redirects that leave HTTPS are rejected. No brute-force paths or vulnerability tests are performed.
