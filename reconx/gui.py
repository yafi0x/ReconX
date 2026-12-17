"""PySide6 desktop interface for ReconX.

Run with: python -m reconx.gui
"""
from __future__ import annotations

import ipaddress
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QFont, QIcon
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPlainTextEdit, QPushButton, QSizePolicy, QVBoxLayout,
    QWidget, QButtonGroup,
)

from reconx.config import load_config
from reconx.validator import validate_target
from reconx.dns_lookup import DNSLookupError, lookup_dns_records
from reconx.whois_lookup import WHOISLookupError, lookup_whois
from reconx.subdomain_discovery import SubdomainDiscoveryError, discover_subdomains
from reconx.tls_inspection import TLSInspectionError, inspect_tls_certificate
from reconx.http_headers import HTTPSecurityHeadersError, inspect_http_security_headers
from reconx.tech_fingerprint import TechnologyFingerprintError, fingerprint_web_technologies
from reconx.reporting import save_html_report


APP_VERSION = "1.1.0"
MODULES = {
    "dns": ("DNS Lookup", "A, AAAA, MX, NS and TXT records"),
    "whois": ("WHOIS Lookup", "Domain registration information"),
    "subdomains": ("Subdomain Discovery", "Passive Certificate Transparency search"),
    "tls": ("TLS Inspection", "Certificate, issuer and expiry details"),
    "http-headers": ("HTTP Security Headers", "Inspect common HTTPS response headers"),
    "tech": ("Technology Fingerprinting", "Identify publicly exposed web technologies"),
}

DARK_STYLE = """
QMainWindow, QWidget { background: #0b1120; color: #e5e7eb; font-family: "Segoe UI"; font-size: 10pt; }
QFrame#Sidebar { background: #0f172a; border-right: 1px solid #243047; }
QLabel#Brand { color: #f8fafc; font-size: 22pt; font-weight: 800; letter-spacing: 1px; }
QLabel#Version { color: #7dd3fc; font-size: 9pt; }
QLabel#Eyebrow { color: #7dd3fc; font-size: 9pt; font-weight: 700; letter-spacing: 2px; }
QLabel#Heading { color: #f8fafc; font-size: 23pt; font-weight: 750; }
QLabel#Muted { color: #94a3b8; }
QLabel#Section { color: #cbd5e1; font-size: 10pt; font-weight: 700; }
QLineEdit { background: #111c31; color: #f8fafc; border: 1px solid #334155; border-radius: 8px; padding: 12px 14px; selection-background-color: #0ea5e9; }
QLineEdit:focus { border: 1px solid #38bdf8; }
QPushButton { background: #17243a; color: #cbd5e1; border: 1px solid #2c3b53; border-radius: 8px; padding: 11px 12px; text-align: left; }
QPushButton:hover { background: #1e304c; border-color: #3b82a0; }
QPushButton:checked { background: #12334a; color: #7dd3fc; border: 1px solid #0ea5e9; font-weight: 700; }
QPushButton#Primary { background: #0284c7; color: white; border: 0; font-weight: 700; padding: 13px 20px; text-align: center; }
QPushButton#Primary:hover { background: #0ea5e9; }
QPushButton#Primary:disabled { background: #334155; color: #94a3b8; }
QPushButton#Secondary { text-align: center; }
QPlainTextEdit { background: #070d18; color: #cbd5e1; border: 1px solid #243047; border-radius: 10px; padding: 12px; selection-background-color: #075985; }
QFrame#Card { background: #111c31; border: 1px solid #243047; border-radius: 12px; }
QLabel#Status { color: #7dd3fc; font-weight: 600; }
"""

class ScanWorker(QObject):
    succeeded = Signal(dict, str, str)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, target: str, module: str, config: dict):
        super().__init__()
        self.target = target
        self.module = module
        self.config = config

    @Slot()
    def run(self):
        try:
            valid, normalized = validate_target(self.target)
            if not valid:
                raise ValueError(normalized)
            target = normalized
            try:
                ipaddress.ip_address(target)
                is_ip = True
            except ValueError:
                is_ip = False

            if is_ip and self.module in {"dns", "whois", "subdomains"}:
                raise ValueError(f"{MODULES[self.module][0]} requires a domain name, not an IP address.")

            timeout = self.config["timeout"]
            generated = datetime.now(timezone.utc).isoformat()
            if self.module == "dns":
                data = {"records": lookup_dns_records(target, timeout=timeout)}
            elif self.module == "whois":
                data = {"whois": lookup_whois(target, timeout=timeout)}
            elif self.module == "subdomains":
                data = {
                    "source": "crt.sh (Certificate Transparency)",
                    "subdomains": discover_subdomains(target, timeout=timeout),
                }
            elif self.module == "tls":
                data = {"tls": inspect_tls_certificate(target, timeout=timeout)}
            elif self.module == "http-headers":
                data = {"http_security_headers": inspect_http_security_headers(target, timeout=timeout)}
            elif self.module == "tech":
                data = {"technology_fingerprint": fingerprint_web_technologies(target, timeout=timeout)}
            else:
                raise ValueError("Unknown scan module.")

            report = {
                "tool": "ReconX",
                "module": MODULES[self.module][0],
                "target": target,
                "generated_at": generated,
                **data,
            }
            output_dir = Path(self.config["output_dir"])
            if not output_dir.is_absolute():
                output_dir = Path.cwd() / output_dir
            output_dir.mkdir(parents=True, exist_ok=True)
            safe_target = re.sub(r"[^A-Za-z0-9.-]+", "_", target)
            json_path = output_dir / f"{safe_target}-{self.module}.json"
            json_path.write_text(json.dumps(report, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
            html_path = save_html_report(report, json_path)
            self.succeeded.emit(report, str(json_path.resolve()), str(html_path.resolve()))
        except (
            ValueError, OSError, DNSLookupError, WHOISLookupError,
            SubdomainDiscoveryError, TLSInspectionError,
            HTTPSecurityHeadersError, TechnologyFingerprintError,
        ) as error:
            self.failed.emit(str(error))
        except Exception as error:
            self.failed.emit(f"Unexpected error: {error}")
        finally:
            self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = load_config()
        self.selected_module = "dns"
        self.thread = None
        self.worker = None
        self.json_report_path = None
        self.html_report_path = None
        self.setWindowTitle(f"ReconX Desktop {APP_VERSION}")
        self.setMinimumSize(980, 680)
        self.resize(1180, 780)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(255)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(20, 26, 20, 20)
        side.setSpacing(10)

        brand = QLabel("ReconX")
        brand.setObjectName("Brand")
        side.addWidget(brand)
        version = QLabel(f"DESKTOP  ·  v{APP_VERSION}")
        version.setObjectName("Version")
        side.addWidget(version)
        side.addSpacing(24)
        modules_label = QLabel("RECON MODULES")
        modules_label.setObjectName("Section")
        side.addWidget(modules_label)

        self.module_group = QButtonGroup(self)
        self.module_group.setExclusive(True)
        self.module_buttons = {}
        for key, (name, description) in MODULES.items():
            button = QPushButton(f"{name}\n{description}")
            button.setCheckable(True)
            button.setMinimumHeight(62)
            button.setToolTip(description)
            button.clicked.connect(lambda checked=False, module=key: self.select_module(module))
            self.module_group.addButton(button)
            self.module_buttons[key] = button
            side.addWidget(button)
        self.module_buttons["dns"].setChecked(True)

        side.addStretch(1)
        note = QLabel("For authorized security assessments only.")
        note.setObjectName("Muted")
        note.setWordWrap(True)
        side.addWidget(note)

        content = QWidget()
        main = QVBoxLayout(content)
        main.setContentsMargins(34, 28, 34, 24)
        main.setSpacing(16)

        eyebrow = QLabel("DISCOVER  /  ANALYZE  /  UNDERSTAND")
        eyebrow.setObjectName("Eyebrow")
        main.addWidget(eyebrow)
        heading = QLabel("Reconnaissance workspace")
        heading.setObjectName("Heading")
        main.addWidget(heading)
        subtitle = QLabel("Run focused, passive reconnaissance checks and review structured results.")
        subtitle.setObjectName("Muted")
        main.addWidget(subtitle)

        target_label = QLabel("TARGET DOMAIN OR IP")
        target_label.setObjectName("Section")
        main.addWidget(target_label)
        self.target_input = QLineEdit()
        self.target_input.setPlaceholderText("example.com")
        self.target_input.returnPressed.connect(self.start_scan)
        main.addWidget(self.target_input)

        selected_card = QFrame()
        selected_card.setObjectName("Card")
        selected_layout = QVBoxLayout(selected_card)
        selected_layout.setContentsMargins(18, 14, 18, 14)
        selected_layout.setSpacing(4)
        self.module_title = QLabel(MODULES["dns"][0])
        self.module_title.setStyleSheet("font-size: 13pt; font-weight: 700; color: #f8fafc;")
        self.module_description = QLabel(MODULES["dns"][1])
        self.module_description.setObjectName("Muted")
        selected_layout.addWidget(self.module_title)
        selected_layout.addWidget(self.module_description)
        main.addWidget(selected_card)

        actions = QHBoxLayout()
        self.start_button = QPushButton("Start scan")
        self.start_button.setObjectName("Primary")
        self.start_button.clicked.connect(self.start_scan)
        actions.addWidget(self.start_button)
        self.open_json_button = QPushButton("Open JSON")
        self.open_json_button.setObjectName("Secondary")
        self.open_json_button.setEnabled(False)
        self.open_json_button.clicked.connect(lambda: self.open_report(self.json_report_path))
        actions.addWidget(self.open_json_button)
        self.open_html_button = QPushButton("Open HTML report")
        self.open_html_button.setObjectName("Secondary")
        self.open_html_button.setEnabled(False)
        self.open_html_button.clicked.connect(lambda: self.open_report(self.html_report_path))
        actions.addWidget(self.open_html_button)
        main.addLayout(actions)

        status_row = QHBoxLayout()
        status_label = QLabel("SCAN OUTPUT")
        status_label.setObjectName("Section")
        status_row.addWidget(status_label)
        status_row.addStretch(1)
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("Status")
        status_row.addWidget(self.status_label)
        main.addLayout(status_row)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setPlaceholderText("Your scan results will appear here.")
        self.output.setFont(QFont("Consolas", 10))
        self.output.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main.addWidget(self.output, 1)

        footer = QLabel("ReconX Desktop • Only assess systems you own or have explicit permission to test.")
        footer.setObjectName("Muted")
        main.addWidget(footer)

        layout.addWidget(sidebar)
        layout.addWidget(content, 1)
        self.setStyleSheet(DARK_STYLE)

        icon_path = self.resource_path("reconx-logo-1024.png")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

    @staticmethod
    def resource_path(filename: str) -> Path:
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
        return base / filename

    def select_module(self, module: str):
        self.selected_module = module
        title, description = MODULES[module]
        self.module_title.setText(title)
        self.module_description.setText(description)
        self.status_label.setText("Ready")

    def start_scan(self):
        target = self.target_input.text().strip()
        if not target:
            QMessageBox.warning(self, "Target required", "Enter a domain or IP address first.")
            self.target_input.setFocus()
            return
        if self.thread is not None and self.thread.isRunning():
            return

        self.start_button.setEnabled(False)
        self.start_button.setText("Scanning…")
        self.open_json_button.setEnabled(False)
        self.open_html_button.setEnabled(False)
        self.json_report_path = None
        self.html_report_path = None
        self.output.clear()
        self.output.appendPlainText(f"Target: {target}")
        self.output.appendPlainText(f"Module: {MODULES[self.selected_module][0]}")
        self.output.appendPlainText("\nStarting scan…")
        self.status_label.setText("Running")

        self.thread = QThread(self)
        self.worker = ScanWorker(target, self.selected_module, self.config)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.succeeded.connect(self.on_success)
        self.worker.failed.connect(self.on_failure)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.on_thread_finished)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    @Slot(dict, str, str)
    def on_success(self, report: dict, json_path: str, html_path: str):
        self.json_report_path = json_path
        self.html_report_path = html_path
        self.output.setPlainText(json.dumps(report, indent=4, ensure_ascii=False))
        self.output.appendPlainText(f"\n\nJSON report: {json_path}\nHTML report: {html_path}")
        self.status_label.setText("Completed successfully")
        self.open_json_button.setEnabled(True)
        self.open_html_button.setEnabled(True)

    @Slot(str)
    def on_failure(self, message: str):
        self.output.appendPlainText(f"\nScan failed: {message}")
        self.status_label.setText("Scan failed")

    @Slot()
    def on_thread_finished(self):
        self.start_button.setEnabled(True)
        self.start_button.setText("Start scan")
        self.thread = None
        self.worker = None

    def open_report(self, path):
        if path and Path(path).exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))
        else:
            QMessageBox.information(self, "Report unavailable", "The report file could not be found.")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ReconX Desktop")
    app.setApplicationVersion(APP_VERSION)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
