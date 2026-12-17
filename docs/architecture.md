# Architecture

ReconX is a modular Python command-line application. The CLI coordinates validation, configuration, module execution, terminal output, logging, and report generation.

## Repository layout

```text
ReconX/
├── .github/workflows/   # Automated test workflow
├── assets/              # README screenshots
├── config/
│   └── settings.json    # Runtime settings
├── docs/                # Project documentation
├── reconx/
│   ├── main.py          # CLI entry point and orchestration
│   ├── validator.py     # Domain/IP input validation
│   ├── config.py        # Configuration loading and validation
│   ├── logger.py        # File logging setup
│   ├── dns_lookup.py    # DNS record queries
│   ├── whois_lookup.py  # WHOIS queries and normalization
│   ├── subdomain_discovery.py # Passive crt.sh lookup
│   ├── tls_inspection.py      # TLS certificate inspection
│   ├── http_headers.py        # HTTPS response-header checks
│   └── reporting.py     # HTML report generation
├── tests/               # Pytest test suite
├── requirements.txt
├── README.md
└── LICENSE
```

## Application flow

1. Parse CLI arguments and require a target.
2. Load and validate configuration.
3. Validate and normalize the target.
4. Run the single selected lookup module.
5. Display results in the terminal.
6. Build the module report data.
7. Save JSON and companion HTML reports.
8. Record events and errors in the application log.

## Design notes

- Each lookup module is kept in its own file and exposes a focused function.
- Lookup-specific exceptions allow the CLI to display understandable errors.
- The reporting module converts report data into a self-contained HTML page; JSON serialization is handled by the CLI.
- Tests are organized by module under `tests/`.
- GitHub Actions runs the test suite on Windows and Linux.

## Extending ReconX

When adding a module:

1. Implement the lookup in a dedicated `reconx/<module>.py` file.
2. Define a module-specific exception for expected lookup failures.
3. Add focused tests under `tests/`.
4. Add a mutually exclusive CLI option and integrate result display/report data in `reconx/main.py`.
5. Update the README and the relevant documentation pages.
6. Run `python -m pytest -v` before committing.
