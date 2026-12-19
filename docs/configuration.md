# Configuration and Logging

## Configuration file

ReconX reads settings from:

```text
config/settings.json
```

Current default settings:

```json
{
    "app_name": "ReconX",
    "version": "1.0.0",
    "timeout": 5,
    "max_threads": 10,
    "user_agent": "ReconX/1.0",
    "output_dir": "reports"
}
```

| Setting | Purpose |
| --- | --- |
| `app_name` | Application name metadata. |
| `version` | Version displayed by the CLI and status panel. |
| `timeout` | Positive timeout, in seconds, passed to supported network lookups. |
| `max_threads` | Retained configuration value displayed in the run status; current lookup modules do not use it to create worker threads. |
| `user_agent` | Retained configuration value; current HTTP requests define their user-agent strings in the relevant modules. |
| `output_dir` | Default directory for generated reports. |

If the configuration file is missing, ReconX uses its built-in defaults. Invalid JSON or invalid timeout/thread values cause a configuration error.

### Certificate Transparency provider key

Passive subdomain discovery queries crt.sh and SSLMate Cert Spotter. Cert Spotter allows limited unauthenticated use. For higher-volume or production use, obtain an API key from SSLMate and set it as an environment variable:

**Windows PowerShell (current session):**

```powershell
$env:CERTSPOTTER_API_KEY = "your-api-key"
```

**Linux/macOS (current shell):**

```bash
export CERTSPOTTER_API_KEY="your-api-key"
```

ReconX reads this variable at runtime and sends it as a Bearer token. Do not hard-code API keys in source code, commit them to Git, or share them in logs or screenshots.

The `authorized_only` setting is ignored. ReconX does not enforce target authorization; users must obtain permission themselves.

## Logging

The logger creates the `reports/` directory when needed and writes application events to:

```text
reports/reconx.log
```

The log includes timestamps, severity levels, and messages. Unexpected exceptions are recorded with traceback details. Check this file when diagnosing a failed run.

## Report directory

By default, generated JSON and HTML reports are written under the configured `output_dir`. The CLI's `--output` option overrides the JSON report path for an individual run.
