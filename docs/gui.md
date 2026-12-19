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

## Standalone release installation

The v1.1.0 release provides standalone x64 packages. Python is not required. Download the appropriate archive and verify its SHA256 checksum before launching it.

### Windows

1. Download `ReconX-Desktop-Windows-x64.zip` from the [v1.1.0 release](https://github.com/yafi0x/ReconX/releases/tag/v1.1.0).
2. In File Explorer, right-click the ZIP and choose **Extract All**.
3. Open the extracted folder and run `ReconX-Desktop.exe`. The application icon is embedded in the Windows executable.
4. If SmartScreen says Windows protected your PC, first verify the checksum and that the download came from the official repository. If you trust the verified file, choose **More info** then **Run anyway**. The binary is unsigned, so Windows may show this warning. Do not bypass warnings for files from untrusted sources.

### Linux

1. Download `ReconX-Desktop-Linux-x64.tar.gz` from the [v1.1.0 release](https://github.com/yafi0x/ReconX/releases/tag/v1.1.0).
2. Extract it and enter the extracted directory:

   ```bash
   mkdir ReconX-Desktop-Linux-x64
   tar -xzf ReconX-Desktop-Linux-x64.tar.gz -C ReconX-Desktop-Linux-x64
   cd ReconX-Desktop-Linux-x64
   ```

3. Make the installer executable if needed and install for the current user (no `sudo` required):

   ```bash
   chmod +x install.sh
   ./install.sh
   ```

4. Launch **ReconX Desktop** from your applications menu. The installer places the executable and icon under `${XDG_DATA_HOME:-~/.local/share}/reconx` and creates a `.desktop` entry under the matching `applications` directory.
5. To launch it directly from the extracted package instead, run `chmod +x ReconX-Desktop && ./ReconX-Desktop`.
6. To uninstall, run the installed uninstaller at `${XDG_DATA_HOME:-~/.local/share}/reconx/uninstall.sh`, or run the included `./uninstall.sh` from the extracted package. Both remove only ReconX-owned files and preserve unrelated files.

If the GUI fails to start on a minimal Linux distribution, install the Qt/X11 runtime libraries required by your distribution (including xcb platform dependencies). The release is built on Ubuntu 22.04; other distributions may require additional system libraries.

## Build a standalone Windows application

The GitHub Actions workflow `.github/workflows/build-desktop.yml` builds a standalone Windows executable with PyInstaller and uploads it as the `ReconX-Desktop-Windows-x64.zip` workflow artifact.

The desktop build is separate from the existing CLI packages. Optional GUI dependencies are kept in `requirements-gui.txt`, and bounded PyInstaller build dependencies are listed in `requirements-build.txt`. Installing the CLI requirements does not install PySide6.

The Linux workflow package includes `install.sh` and `uninstall.sh`. Extract the archive and run `./install.sh` to install the executable and icon under the current user's data directory and create a working application-menu entry. The executable can also be launched directly from the extracted package with `./ReconX-Desktop`.

## Download the latest desktop build

The desktop workflow runs automatically for relevant changes on `main` and pull requests targeting `main`. It also supports manual runs from the Actions tab.

1. Open [Build ReconX Desktop](https://github.com/yafi0x/ReconX/actions/workflows/build-desktop.yml).
2. Select the latest successful run on `main`.
3. Download the Windows or Linux artifact from the run's **Artifacts** section.
4. Extract it and launch the platform executable. On Linux, run `./install.sh` for a per-user application-menu entry.

Pull-request and main-branch builds are available as temporary workflow artifacts. Versioned desktop releases are built from `v1.1.x` tags; the workflow attaches both platform archives and their `.sha256` checksum files to the matching GitHub Release. Test the downloaded packages on clean Windows and Linux machines before publishing a new version.

## Build validation

The desktop workflow installs the optional GUI dependencies, runs the full test suite (including the PySide6 GUI tests), smoke-tests the GUI, and builds both standalone applications. The Linux job launches the packaged executable outside the repository, installs it under a temporary home directory containing spaces, validates the `.desktop` entry, launches the installed app, and verifies clean uninstall. The Windows job checks that the packaged application remains running after startup.


## Responsible use

ReconX is intended for learning and authorized security assessments. Only assess systems you own or have explicit permission to test.
