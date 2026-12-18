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

The desktop build is separate from the existing CLI packages. Optional GUI dependencies are kept in `requirements-gui.txt`, and bounded PyInstaller build dependencies are listed in `requirements-build.txt`. Installing the CLI requirements does not install PySide6.

The Linux workflow artifact includes `install.sh`. Extract the archive and run `./install.sh` to install the executable and icon under the current user's data directory and create a working application-menu entry. The executable can also be launched directly from the extracted package with `./ReconX-Desktop`.

## Download the latest desktop build

The desktop workflow runs automatically for relevant changes on `main` and pull requests targeting `main`. It also supports manual runs from the Actions tab.

1. Open [Build ReconX Desktop](https://github.com/yafi0x/ReconX/actions/workflows/build-desktop.yml).
2. Select the latest successful run on `main`.
3. Download the Windows or Linux artifact from the run's **Artifacts** section.
4. Extract it and launch the platform executable. On Linux, run `./install.sh` for a per-user application-menu entry.

Workflow artifacts are temporary CI downloads, not versioned GitHub Releases. A tagged public release should be created only after the downloaded applications have been tested on clean Windows and Linux machines.

## Build validation

The desktop workflow installs the optional GUI dependencies, runs the full test suite (including the PySide6 GUI tests), smoke-tests the GUI, and builds both standalone applications. The Linux job additionally runs the installer in an isolated temporary home directory and checks that the installed executable launches with Qt's offscreen platform. The Windows job checks that the packaged application remains running after startup.


## Responsible use

ReconX is intended for learning and authorized security assessments. Only assess systems you own or have explicit permission to test.
