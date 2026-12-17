# Reports

Each successful lookup generates a JSON report and a companion HTML report.

## Default location

Reports are saved in the configured output directory, which defaults to:

```text
reports/
```

The default filenames use the target and module, for example:

```text
reports/
├── example.com-dns.json
└── example.com-dns.html
```

## Custom location

Use `--output` to choose the JSON report path:

```bash
python -m reconx.main --target example.com --dns --output reports/custom-dns.json
```

ReconX creates the parent directory if needed and writes the companion HTML file with the same basename.

## JSON format

Reports include common metadata such as:

- Tool name
- Selected module
- Target
- UTC generation timestamp
- Module-specific results

The exact result key depends on the selected module. JSON is suitable for scripts and further processing.

## HTML format

The HTML report is a standalone page containing the report metadata and formatted JSON results. Open it in a browser to review the output.

## Interpreting results

Reconnaissance output is evidence to review, not a final security verdict. DNS and WHOIS data can change; Certificate Transparency data may be stale; and the presence of a security header does not prove that its value is safe.
