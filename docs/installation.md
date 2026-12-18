# Installation

## Requirements

- Python 3.10 or newer
- Windows or Linux
- Internet access for network lookups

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
