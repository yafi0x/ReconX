# Command-Line Reference

Run ReconX from the repository root:

```bash
python -m reconx.main --target example.com --dns
```

## General options

| Option | Description |
| --- | --- |
| `-t`, `--target` | Required domain name or IP address to validate. |
| `--output PATH` | Custom path for the JSON report. The matching HTML report is written beside it. |
| `--version` | Display the ReconX version and exit. |
| `-h`, `--help` | Display help and exit. |

## Lookup options

Choose exactly one lookup option per run. They are mutually exclusive.

| Option | Description | Target type |
| --- | --- | --- |
| `--dns` | Query A, AAAA, MX, NS, and TXT records. | Domain |
| `--whois` | Retrieve available domain registration data. | Domain |
| `--subdomains` | Aggregate publicly logged names from crt.sh and SSLMate Cert Spotter Certificate Transparency data. | Domain |
| `--tls` | Inspect the TLS certificate on port 443. | Domain or IP |
| `--http-headers` | Inspect common security headers from the HTTPS endpoint. | Domain or IP |
| `--tech` | Fingerprint technologies from public HTTPS response headers and page signatures. | Domain or IP |

DNS, WHOIS, and passive subdomain discovery reject IP address targets.

## Examples

```bash
python -m reconx.main --target example.com --dns
python -m reconx.main --target example.com --whois
python -m reconx.main --target example.com --subdomains
python -m reconx.main --target example.com --tls
python -m reconx.main --target example.com --http-headers
python -m reconx.main --target example.com --tech
```

Custom report location:

```bash
python -m reconx.main --target example.com --dns --output reports/example-dns.json
```

## Exit behavior

- Exit code `0`: command completed successfully.
- Exit code `1`: validation, configuration, lookup, or report-writing failure.
- Exit code `130`: interrupted with Ctrl+C.

An unexpected application error is logged to `reports/reconx.log`.
