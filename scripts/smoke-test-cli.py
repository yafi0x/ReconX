#!/usr/bin/env python3
"""Validate a packaged ReconX CLI archive and exercise its frozen executable."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path


def run(command: list[str], *, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(
            f"Command failed ({result.returncode}): {' '.join(command)}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--network-tests", action="store_true")
    args = parser.parse_args()
    archive = args.archive.resolve()

    with tempfile.TemporaryDirectory(prefix="reconx-cli-smoke-") as temp:
        destination = Path(temp)
        if archive.suffix.lower() == ".zip":
            with zipfile.ZipFile(archive) as package:
                names = set(package.namelist())
                required = {"ReconX.exe", "README.md", "LICENSE", "settings.json.example"}
                missing = required - names
                if missing:
                    raise RuntimeError(f"Windows CLI archive is missing: {sorted(missing)}")
                package.extractall(destination)
            executable = destination / "ReconX.exe"
        else:
            with tarfile.open(archive, "r:gz") as package:
                members = package.getmembers()
                by_name = {Path(member.name).name: member for member in members}
                required = {"ReconX", "README.md", "LICENSE", "settings.json.example"}
                missing = required - set(by_name)
                if missing:
                    raise RuntimeError(f"Linux CLI archive is missing: {sorted(missing)}")
                if not (by_name["ReconX"].mode & 0o111):
                    raise RuntimeError("Linux ReconX executable is missing executable permission bits.")
                package.extractall(destination)
            executable = destination / "ReconX"
            executable.chmod(executable.stat().st_mode | 0o111)

        if not executable.is_file():
            raise RuntimeError(f"Packaged executable not found: {executable}")
        run([str(executable), "--help"])
        version = run([str(executable), "--version"])
        if "1.0.0" not in version.stdout:
            raise RuntimeError(f"Unexpected CLI version output: {version.stdout!r}")

        if args.network_tests:
            for module in ("dns", "whois"):
                json_report = destination / f"{module}.json"
                run(
                    [
                        str(executable), "--target", "example.com",
                        f"--{module}", "--output", str(json_report),
                    ],
                    timeout=90,
                )
                html_report = json_report.with_suffix(".html")
                if not json_report.is_file() or not html_report.is_file():
                    raise RuntimeError(f"{module} did not produce both JSON and HTML reports.")
                payload = json.loads(json_report.read_text(encoding="utf-8"))
                if payload.get("target") != "example.com":
                    raise RuntimeError(f"{module} report has an unexpected target.")
    print("Packaged ReconX CLI archive and executable smoke tests passed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"CLI package smoke test failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
