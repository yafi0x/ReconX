<p align="center">
  <img src="reconx-banner.png" width="100%" alt="ReconX Banner">
</p>

# ReconX

<p align="center">
  <img src="https://img.shields.io/badge/Language-Python-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/Platform-Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge">
  <img src="https://img.shields.io/badge/Status-In_Development-orange?style=for-the-badge">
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
- JSON-based configuration management
- Application logging
- Automated unit testing with Pytest

### Planned Features
- DNS record enumeration
- WHOIS information gathering
- Passive subdomain discovery
- Port scanning with Nmap
- HTTP header analysis
- Web technology fingerprinting
- TLS certificate inspection
- JSON and HTML report generation

## Project Structure

```text
ReconX/
├── config/
│   └── settings.json
├── reconx/
│   ├── __init__.py
│   ├── main.py
│   ├── validator.py
│   ├── config.py
│   └── logger.py
├── reports/
├── tests/
│   └── test_validator.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

Clone the repository:

```bash
git clone https://github.com/yafi0x/ReconX.git
cd ReconX
```

Create a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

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

## Testing

Run the automated test suite:

```bash
python -m pytest -v
```

Current test status: 14 tests passed.

## Technologies

- Python
- Kali Linux
- Nmap
- Rich
- Pytest
- Git

## Roadmap

- [x] Project structure
- [x] Target validation
- [x] Configuration manager
- [x] Logging system
- [x] Command-line interface
- [x] Automated tests
- [ ] DNS reconnaissance
- [ ] WHOIS lookup
- [ ] Passive subdomain discovery
- [ ] Port scanning
- [ ] Web reconnaissance
- [ ] Automated reporting

## Responsible Use

ReconX is developed for educational purposes and authorized security assessments only.

Only assess systems that you own or have explicit permission to test. Unauthorized scanning or reconnaissance may violate applicable laws and policies.

## License

This project is released under the MIT License.
