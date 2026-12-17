<p align="center">
  <img src="reconx-banner.png" width="100%" alt="ReconX Banner">
</p>

# ReconX

<p align="center">
  <a href="https://www.python.org/" target="_blank" rel="noopener noreferrer">
    <img src="https://img.shields.io/badge/Language-Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  </a>
  <a href="https://www.linux.org/" target="_blank" rel="noopener noreferrer">
    <img src="https://img.shields.io/badge/Platform-Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Linux">
  </a>
  <a href="https://opensource.org/license/mit/" target="_blank" rel="noopener noreferrer">
    <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License">
  </a>
</p>

<p align="center">
  <strong>Discover. Analyze. Understand.</strong>
  <br>
  A modular Python reconnaissance and automation toolkit.
</p>

<p align="center">
  ReconX brings essential reconnaissance workflows into one organized,
  extensible command-line tool built for learning and authorized security testing.
</p>

---

## ReconX in Action

<p align="center">
  <img src="assets/reconx-demo.png"
       width="90%"
       alt="ReconX terminal demonstration">
</p>

## DNS Lookup in Action

<p align="center">
  <img src="assets/dns-demo.png"
       width="90%"
       alt="ReconX DNS lookup results for google.com">
</p>

The DNS lookup feature retrieves A, AAAA, MX, NS, and TXT records for a domain.

## Table of Contents

- [Features](#features)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Usage](#usage)
- [Testing](#testing)
- [Technologies](#technologies)
- [Roadmap](#roadmap)
- [Responsible Use](#responsible-use)
- [License](#license)

---

## Features

### Current Features

- Command-line interface powered by Rich
- Domain and IP address validation
- DNS record lookup for A, AAAA, MX, NS, and TXT records
- WHOIS domain-registration information lookup\n- TLS certificate inspection (issuer, SANs, validity, expiry, fingerprint, TLS version, and cipher)\n- Automatic JSON reports for TLS inspection results
- Automatic JSON reports for DNS lookup results, with a custom output path option
- JSON-based configuration management
- Application logging
- Automated unit testing with Pytest

### Planned Features

- Passive subdomain discovery
- Port scanning with Nmap
- HTTP header analysis
- Web technology fingerprinting
- TLS certificate inspection
- JSON and HTML report generation

---

## Project Structure

```text
ReconX/
├── .github/
│   └── workflows/
│       └── ci.yml
├── assets/
│   ├── reconx-demo.png
│   └── dns-demo.png
├── config/
│   └── settings.json
├── reconx/
│   ├── __init__.py
│   ├── main.py
│   ├── validator.py
│   ├── dns_lookup.py
│   ├── whois_lookup.py\n│   ├── subdomain_discovery.py\n│   ├── tls_inspection.py
│   ├── config.py
│   └── logger.py
├── reports/
├── tests/
│   ├── test_validator.py
│   ├── test_config.py
│   ├── test_main.py
│   └── test_dns_lookup.py
├── reconx-banner.png
├── reconx-logo-1024.png
├── .gitignore
├── requirements.txt
├── LICENSE
└── README.md
```

---

## Installation

Clone the repository:

```bash
git clone https://github.com/yafi0x/ReconX.git
cd ReconX
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

**Windows (PowerShell):**

```powershell
.venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**

```bat
.venv\Scripts\activate.bat
```

**Linux / macOS:**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

---

## Usage

Display help:

```bash
python -m reconx.main --help
```

Validate a domain:

```bash
python -m reconx.main --target example.com
```

Validate an IP address:

```bash
python -m reconx.main --target 192.168.1.1
```

Look up DNS records for a domain:

```bash
python -m reconx.main --target example.com --dns
```

The DNS option queries A, AAAA, MX, NS, and TXT records. Record types with no answer are shown as absent; DNS resolver failures are reported as errors. DNS lookups require a domain name, not an IP address.

DNS results are automatically saved as a formatted JSON report in the configured output directory (by default, `reports/<domain>-dns.json`):

```bash
python -m reconx.main --target example.com --dns
```

Choose a custom report path with `--output`:

```bash
python -m reconx.main --target example.com --dns --output reports/example-report.json
```

Each DNS report includes the tool name, module, target, UTC generation timestamp, and DNS records.

Inspect a target's TLS certificate on the default HTTPS port (443):\n\n\`\`\`bash\npython -m reconx.main --target example.com --tls\n\`\`\`\n\nTLS inspection verifies the certificate using the system trust store and checks the hostname. Results are saved to \`reports/<host>-tls.json\`; use \`--output\` to choose a custom path. The module makes one TLS connection to the specified host and port 443.\n\nRetrieve WHOIS registration information:

```bash
python -m reconx.main --target example.com --whois
```

WHOIS results are saved by default to `reports/<domain>-whois.json`. Use `--output` to choose a custom report path. WHOIS information may be incomplete or privacy-protected depending on the registrar and registry.

---

## Testing

Run the automated test suite:

```bash
python -m pytest -v
```

GitHub Actions automatically runs the test suite when changes are pushed to the repository or a pull request is opened.

---

## Technologies

- Python
- Kali Linux
- Nmap (planned integration)
- Rich
- Pytest
- Git
- GitHub Actions

---

## Roadmap

- [x] Project structure
- [x] Target validation
- [x] Configuration manager
- [x] Logging system
- [x] Command-line interface
- [x] Automated tests
- [x] DNS reconnaissance (A, AAAA, MX, NS, TXT)
- [x] JSON export for DNS results
- [x] WHOIS lookup with JSON export
- [x] Passive subdomain discovery\n- [x] TLS certificate inspection
- [ ] Port scanning
- [ ] Web reconnaissance
- [ ] Automated reporting

---

## Responsible Use

ReconX does not currently verify ownership or permission for a target. The removed `authorized_only` option did not enforce authorization and must not be treated as a security control.

You are responsible for ensuring that you own the systems you assess or have explicit permission to test them. Unauthorized reconnaissance may violate applicable laws and policies.

---

## License

This project is released under the [MIT License](https://opensource.org/license/mit/).
