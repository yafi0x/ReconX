<p align="center">
  <img src="reconx-banner.png" width="100%" alt="ReconX Banner">
</p>

# ReconX

<p align="center"><strong>Discover. Analyze. Understand.</strong><br>A modular Python reconnaissance toolkit for authorized security testing.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Language-Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Windows and Linux">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License">
</p>

ReconX brings common reconnaissance tasks into one organized command-line application. It combines DNS and WHOIS lookups, passive subdomain discovery, TLS inspection, HTTP security-header analysis, and web technology fingerprinting with structured reports.

Built with Python and Rich, ReconX is designed to be understandable, extensible, and useful for learning and authorized security assessments.

## Features

| Module | What it does |
| --- | --- |
| **DNS lookup** | Retrieves A, AAAA, MX, NS, and TXT records for a domain. |
| **WHOIS lookup** | Retrieves available domain registration information. |
| **Passive subdomain discovery** | Aggregates publicly logged names from crt.sh and SSLMate Cert Spotter. Provider failures are handled independently; it does not perform active brute-force discovery. |
| **TLS inspection** | Connects to the target on port 443 and inspects its TLS certificate details. |
| **HTTP security headers** | Checks common browser security headers returned by the target's HTTPS endpoint and reports which are present or missing. |
| **Web technology fingerprinting** | Identifies likely web servers, CMSs, frameworks, libraries, and analytics tools from public HTTPS response clues. |
| **JSON and HTML reporting** | Saves structured JSON data and a standalone HTML report for each lookup. |
| **Target validation** | Validates domain and IP input and blocks incompatible module/target combinations. |
| **Configuration and logging** | Loads settings from JSON configuration and records application events and errors. |
| **Cross-platform tests** | Includes Pytest coverage and GitHub Actions CI for Windows and Linux. |

### Designed for practical use

- Clear, colorized terminal output powered by [Rich](https://github.com/Textualize/rich).
- Helpful CLI descriptions, examples, and version information.
- Configurable request timeout and report output directory.
- Custom JSON report path with the matching HTML report saved alongside it.
- Graceful handling of expected errors, unexpected failures, and keyboard interruption.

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

## Requirements

- Python 3.10 or newer
- Windows or Linux
- Internet access for remote lookups

## Installation

## Standalone CLI release (v1.0.0)

The CLI archives are self-contained and do not require Python to be installed. Download the appropriate asset from the [v1.0.0 GitHub Release](https://github.com/yafi0x/ReconX/releases/tag/v1.0.0).

**Windows PowerShell**

```powershell
Expand-Archive .\ReconX-Windows-x64.zip -DestinationPath .\ReconX
cd .\ReconX
.\ReconX.exe --help
.\ReconX.exe --version
```

**Linux**

```bash
mkdir ReconX
tar -xzf ReconX-Linux-x64.tar.gz -C ReconX
cd ReconX
chmod +x ReconX
./ReconX --help
./ReconX --version
```

The confirmed executable names are `ReconX.exe` on Windows and `ReconX` on Linux. Verify the matching checksum file from the [v1.0.0 checksum directory](checksums/v1.0.0/) before running a downloaded archive.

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

**Windows PowerShell**
```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux**
```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Desktop application

ReconX Desktop v1.1.1 is the optional PySide6 GUI edition. It complements the CLI and includes scan results, JSON/HTML report viewing, and scan history.

### Standalone Windows installation

1. Download `ReconX-Desktop-Windows-x64.zip` from the [v1.1.1 GitHub Release](https://github.com/yafi0x/ReconX/releases/tag/v1.1.1).
2. Right-click the ZIP in File Explorer and choose **Extract All**.
3. Open the extracted folder and run `ReconX-Desktop.exe`. The application icon is embedded in the executable.
4. If SmartScreen warns that the app is unsigned, verify the release checksum and source first. If you trust the verified download, choose **More info** and then **Run anyway**. Do not bypass warnings for files from untrusted sources.

### Standalone Linux installation

1. Download `ReconX-Desktop-Linux-x64.tar.gz` from the [v1.1.1 GitHub Release](https://github.com/yafi0x/ReconX/releases/tag/v1.1.1).
2. Extract the archive and enter the extracted folder:

   ```bash
   mkdir ReconX-Desktop-Linux-x64
   tar -xzf ReconX-Desktop-Linux-x64.tar.gz -C ReconX-Desktop-Linux-x64
   cd ReconX-Desktop-Linux-x64
   ```

3. Make the installer executable if needed and install for the current user (no root privileges required):

   ```bash
   chmod +x install.sh
   ./install.sh
   ```

4. Launch **ReconX Desktop** from your applications menu.
5. To launch directly from the extracted folder instead, run `chmod +x ReconX-Desktop && ./ReconX-Desktop`.
6. To uninstall, run `./uninstall.sh` from the extracted folder or `${XDG_DATA_HOME:-~/.local/share}/reconx/uninstall.sh` from the installed location. The uninstaller removes only ReconX-owned files and leaves unrelated files in place.

The Linux installer places the executable and icon under the current user's data directory and creates a `.desktop` application-menu entry. Some minimal Linux distributions may need additional Qt/xcb runtime libraries.

### Run the desktop app from source

Install the GUI dependencies in your virtual environment, then run:

```bash
python -m pip install -r requirements-gui.txt
python -m reconx.gui
```

Development builds are available from [GitHub Actions](https://github.com/yafi0x/ReconX/actions/workflows/build-desktop.yml). See the [Desktop GUI guide](docs/gui.md) for feature details.

## Usage

Run ReconX from the repository root. Each command accepts one target and one lookup module at a time.

### Help and version

```bash
python -m reconx.main --help
python -m reconx.main --version
```

### Run a lookup

**DNS records**
```bash
python -m reconx.main --target example.com --dns
```

**WHOIS registration information**
```bash
python -m reconx.main --target example.com --whois
```

**Passive subdomain discovery**
```bash
python -m reconx.main --target example.com --subdomains
```

**TLS certificate inspection**
```bash
python -m reconx.main --target example.com --tls
```

**HTTPS security headers**
```bash
python -m reconx.main --target example.com --http-headers
```

**Web technology fingerprinting**
```bash
python -m reconx.main --target example.com --tech
```

Replace `example.com` with a domain you own or are explicitly authorized to assess. DNS, WHOIS, and passive subdomain discovery require a domain name; TLS, HTTP header inspection, and technology fingerprinting connect to the host.

### Choose a custom report path

Use `--output` to set the JSON report path. ReconX saves the matching HTML report beside it, using the same filename:

```bash
python -m reconx.main --target example.com --dns --output reports/example-dns.json
```

This creates:

```text
reports/
├── example-dns.json
└── example-dns.html
```

### Report contents

By default, reports are saved in the configured output directory (normally `reports/`). Each report includes the tool name, selected module, target, UTC generation timestamp, and module results.

- **JSON** is suitable for parsing, automation, and further analysis.
- **HTML** is a self-contained report that can be opened in a web browser.

HTTP security-header results show whether each checked header was present and its returned value. A present header does not, by itself, guarantee that a website is secure.

## Configuration and logs

ReconX reads its settings from `config/settings.json`. The active settings include the request timeout and report output directory. `max_threads` is retained in the configuration for compatibility but is not currently used to create worker threads.

Passive subdomain discovery queries crt.sh and SSLMate Cert Spotter. Cert Spotter supports an optional API key through the `CERTSPOTTER_API_KEY` environment variable. Set it for the current PowerShell session on Windows:

```powershell
$env:CERTSPOTTER_API_KEY = "your-api-key"
```

Or for the current shell on Linux/macOS:

```bash
export CERTSPOTTER_API_KEY="your-api-key"
```

Do not commit API keys or paste them into issue reports. Discovery can still use unauthenticated Cert Spotter access subject to its rate limits.

### Certificate Transparency troubleshooting

- If one provider is unavailable, ReconX can retain results from the other provider.
- If both providers fail, the CLI displays a warning and records the provider error in the JSON report.
- An empty result does not prove that a domain has no subdomains; Certificate Transparency data may be incomplete or delayed.
- If Cert Spotter rate-limits unauthenticated requests, configure an API key or retry later.
- Keep TLS certificate verification enabled. Investigate certificate-chain or trust-store problems rather than disabling verification.

Application logs are written to `reports/reconx.log`. If an unexpected application error occurs, check this log for diagnostic details.

## Download verification and security

The published standalone binaries are unsigned. Windows SmartScreen or antivirus software may display a warning. Verify the SHA256 digest shown on the GitHub release asset before running a downloaded archive, or build ReconX from source.

SHA256 checksum files for the v1.0.0 CLI archives are maintained in the repository: [Windows ZIP checksum](checksums/v1.0.0/ReconX-Windows-x64.zip.sha256) and [Linux TAR.GZ checksum](checksums/v1.0.0/ReconX-Linux-x64.tar.gz.sha256). The v1.1.1 desktop release includes its own checksum assets. Verify the matching file before running a downloaded archive.

## Testing

Install the project dependencies, activate the virtual environment, and run:

```bash
python -m pytest -v
```

GitHub Actions automatically runs the test suite on Windows and Linux when changes are pushed or a pull request is opened.

## Project Structure

```text
ReconX/
├── .github/
│   └── workflows/
│       ├── build-binaries.yml
│       ├── build-desktop.yml
│       └── ci.yml
├── assets/
│   ├── reconx-linux1.png
│   ├── reconx-linux2.png
│   └── reconx-windows.png
├── config/
│   └── settings.json
├── docs/
│   ├── architecture.md
│   ├── cli-reference.md
│   ├── configuration.md
│   ├── gui.md
│   ├── index.md
│   ├── installation.md
│   ├── modules.md
│   └── reports.md
├── scripts/
│   ├── install-linux.sh
│   ├── uninstall-linux.sh
│   ├── smoke-test-cli.py
│   └── smoke-test-linux-desktop.sh
├── reconx/
│   ├── __init__.py
│   ├── config.py
│   ├── dns_lookup.py
│   ├── gui.py
│   ├── gui_subdomain.py
│   ├── http_headers.py
│   ├── logger.py
│   ├── main.py
│   ├── reporting.py
│   ├── subdomain_discovery.py
│   ├── tech_fingerprint.py
│   ├── tls_inspection.py
│   ├── validator.py
│   └── whois_lookup.py
├── tests/
│   ├── test_config.py
│   ├── test_dns_lookup.py
│   ├── test_gui_desktop.py
│   ├── test_gui_subdomain.py
│   ├── test_http_headers.py
│   ├── test_main.py
│   ├── test_reporting.py
│   ├── test_subdomain_discovery.py
│   ├── test_tech_fingerprint.py
│   ├── test_tls_inspection.py
│   ├── test_validator.py
│   └── test_whois_lookup.py
├── .gitignore
├── LICENSE
├── README.md
├── reconx-banner.png
├── reconx-logo-1024.png
├── requirements-build.txt
├── requirements-cli-build.txt
├── requirements-gui.txt
└── requirements.txt
```

The `reports/`, `build/`, and `dist/` directories are generated locally and are not committed.

## Technology Stack

- **Language:** Python
- **Terminal interface:** Rich
- **DNS:** dnspython
- **WHOIS:** python-whois
- **HTTP certificate bundle:** certifi
- **Desktop interface:** PySide6 (optional; install from `requirements-gui.txt`)
- **Testing:** Pytest
- **Automation:** GitHub Actions
- **Reporting and networking:** Python standard library (JSON, HTML, SSL, sockets, and related modules)

## Roadmap

- [x] CLI, target validation, configuration, and logging
- [x] DNS and WHOIS lookups
- [x] Passive subdomain discovery
- [x] TLS certificate inspection
- [x] HTTP security-header analysis
- [x] JSON and HTML report generation
- [x] Windows and Linux CI testing
- [x] Web technology fingerprinting
- [x] Optional PySide6 desktop GUI for all six modules
- [x] Windows and Linux desktop packaging workflows

## Documentation

Detailed guides are available in the [`docs/`](docs/index.md) directory:

- [Installation](docs/installation.md)
- [CLI reference](docs/cli-reference.md)
- [Configuration and logging](docs/configuration.md)
- [Reconnaissance modules](docs/modules.md)
- [Reports](docs/reports.md)
- [Desktop GUI](docs/gui.md)
- [Architecture](docs/architecture.md)

## Responsible Use

ReconX is intended for learning and authorized security testing. It does not verify that you own a target or have permission to assess it. You are responsible for obtaining authorization before running lookups against systems you do not own. Unauthorized reconnaissance may violate applicable laws or terms of service.

## License

Released under the [MIT License](https://opensource.org/licenses/MIT).
