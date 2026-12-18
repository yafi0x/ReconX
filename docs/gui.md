# ReconX Desktop

ReconX Desktop is the optional PySide6 graphical interface for the existing ReconX reconnaissance modules. It complements the CLI; it does not replace it.

## Run from source

Use Python 3.10 or newer.

Create and activate a virtual environment, then install the desktop dependencies:

```bash
python -m venv .venv
```

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-gui.txt
python -m reconx.gui
```

**Linux**

```bash
source .venv/bin/activate
python -m pip install -r requirements-gui.txt
python -m reconx.gui
```

## Use the application

1. Enter a domain name or IP address.
2. Choose one of the six modules in the left sidebar.
3. Select **Start scan**.
4. Review the structured results in the output panel.
5. Use **Open JSON** or **Open HTML report** to view the generated reports.

Scans run in a background Qt thread so the interface remains responsive. Relative report paths (normally `reports/`) are stored under the platform's per-user application-data directory, so launching the desktop app from a protected or read-only working directory does not prevent report creation. An absolute `output_dir` in `config/settings.json` is respected.

DNS, WHOIS, and passive subdomain discovery require a domain name. TLS inspection, HTTP security-header inspection, and technology fingerprinting accept a domain or IP address according to the existing module behavior.

## Build a standalone Windows application

The GitHub Actions workflow `.github/workflows/build-desktop.yml` builds a standalone Windows executable with PyInstaller and uploads it as the `ReconX-Desktop-Windows-x64.zip` workflow artifact.

The desktop build is separate from the existing CLI packages. The optional GUI dependencies are kept in `requirements-gui.txt`, so installing the CLI requirements does not install PySide6.

The Linux workflow artifact includes `install.sh`. Extract the archive and run `./install.sh` to install the executable and icon under the current user's data directory and create a working application-menu entry. The executable can also be launched directly from the extracted package with `./ReconX-Desktop`.

## Responsible use

ReconX is intended for learning and authorized security assessments. Only assess systems you own or have explicit permission to test.
