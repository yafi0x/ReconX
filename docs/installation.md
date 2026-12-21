# Installation

## Source installation requirements

- Python 3.10 or newer
- Windows or Linux
- Internet access for network lookups

## Standalone CLI releases (no Python installation required)

Download the matching archive from the [ReconX v1.0.0 release](https://github.com/yafi0x/ReconX/releases/tag/v1.0.0). Extract it, then run the executable from the extracted directory. The archive contains the executable, `README.md`, `LICENSE`, and `settings.json.example`.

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

The executable names above match the current build outputs. The v1.0.0 checksum files are maintained in the repository: [Windows ZIP checksum](../checksums/v1.0.0/ReconX-Windows-x64.zip.sha256) and [Linux TAR.GZ checksum](../checksums/v1.0.0/ReconX-Linux-x64.tar.gz.sha256). Verify the archive before running it.

**Windows PowerShell** (run from the folder containing the ZIP and checksum file):

```powershell
(Get-FileHash .\ReconX-Windows-x64.zip -Algorithm SHA256).Hash.ToLower()
Get-Content .\ReconX-Windows-x64.zip.sha256
```

Compare the two hashes; they must match.

**Linux** (run from the folder containing the TAR.GZ and checksum file):

```bash
sha256sum -c ReconX-Linux-x64.tar.gz.sha256
```

## 1. Clone the repository

```bash
git clone https://github.com/yafi0x/ReconX.git
cd ReconX
```

## 2. Create a virtual environment

```bash
python -m venv .venv
```

## 3. Activate it

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use the virtual-environment interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m reconx.main --help
```

**Linux**

```bash
source .venv/bin/activate
```

## 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

## 5. Verify the installation

```bash
python -m reconx.main --help
python -m reconx.main --version
python -m pytest -v
```

Run commands from the repository root so the project configuration and package can be found.


## Optional desktop application

For the PySide6 interface, install the GUI dependency set instead of the CLI-only requirements:

```bash
python -m pip install -r requirements-gui.txt
python -m reconx.gui
```

See the [Desktop GUI guide](gui.md) for standalone Windows and Linux downloads.
