<p align="center">
  <img src="reconx-banner.png" width="100%" alt="ReconX Banner">
</p>

# ReconX

<p align="center"><strong>Discover. Analyze. Understand.</strong><br>A modular Python reconnaissance and automation toolkit.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Language-Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Windows and Linux">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License">
</p>

ReconX brings essential reconnaissance workflows into one organized, extensible command-line tool built for learning and authorized security testing.

## ReconX in Action

### Linux
<p align="center">
  <img src="assets/reconx-linux1.png" width="90%" alt="ReconX Linux screenshot 1">
  <img src="assets/reconx-linux2.png" width="90%" alt="ReconX Linux screenshot 2">
</p>

### Windows
<p align="center">
  <img src="assets/reconx-windows.png" width="90%" alt="ReconX Windows screenshot">
</p>

## Features

- Polished Rich-powered CLI with grouped help, usage examples, and domain/IP validation
- DNS lookup: A, AAAA, MX, NS, and TXT records
- WHOIS registration lookup
- Passive subdomain discovery from Certificate Transparency logs
- TLS certificate inspection
- Passive HTTP security-header analysis (HTTPS)
- Automatic JSON and self-contained HTML reports for every lookup
- Custom JSON report path, with its matching HTML file saved beside it
- JSON configuration, logging, and automated Pytest coverage

## Project Structure

```text
ReconX/
├── .github/workflows/ci.yml
├── assets/
├── config/settings.json
├── reconx/
│   ├── main.py
│   ├── validator.py
│   ├── config.py
│   ├── logger.py
│   ├── dns_lookup.py
│   ├── whois_lookup.py
│   ├── subdomain_discovery.py
│   ├── tls_inspection.py
│   └── reporting.py
├── reports/
├── tests/
├── reconx-banner.png
├── requirements.txt
└── LICENSE
```

## Installation

```bash
git clone https://github.com/yafi0x/ReconX.git
cd ReconX
python -m venv .venv
```

Activate the environment:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**Linux / macOS**
```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Usage

```bash
python -m reconx.main --help
python -m reconx.main --version
python -m reconx.main --target example.com --dns
python -m reconx.main --target example.com --subdomains
python -m reconx.main --target example.com --tls
python -m reconx.main --target example.com --whois
python -m reconx.main --target example.com --http-headers
```

Each lookup automatically creates two files in the configured output directory (default: `reports/`):

- `<target>-<module>.json` — machine-readable structured data.
- `<target>-<module>.html` — standalone report that can be opened in a browser.

For example, DNS lookup creates `reports/example.com-dns.json` and `reports/example.com-dns.html`.

Choose a custom JSON path with `--output`. The HTML report uses the same path with an `.html` extension:

```bash
python -m reconx.main --target example.com --dns --output reports/custom-dns.json
```

Both reports contain the module, target, UTC generation time, and results. Dynamic values are escaped in HTML output. HTTP header analysis checks common browser security headers on the final HTTPS response; presence alone does not guarantee a secure configuration.

## Testing

```bash
python -m pytest -v
```

GitHub Actions runs tests on Windows and Linux when changes are pushed or a pull request is opened.

## Technologies

Python, Rich, dnspython, python-whois, standard-library HTML/JSON/SSL/socket modules, Pytest, and GitHub Actions.

## Roadmap

- [x] CLI, validation, configuration, and logging
- [x] DNS, WHOIS, passive subdomain discovery, and TLS inspection
- [x] JSON and HTML report generation
- [x] HTTP security header analysis
- [ ] Web technology fingerprinting

## Responsible Use

ReconX does not currently verify ownership or permission for a target. You are responsible for ensuring that you own the systems you assess or have explicit permission to test. Unauthorized reconnaissance may violate applicable laws and policies.

## License

Released under the [MIT License](https://opensource.org/licenses/MIT).
