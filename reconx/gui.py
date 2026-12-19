"""ReconX Desktop — native PySide6 interface.

Run with: python -m reconx.gui
"""
from __future__ import annotations

import ipaddress
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import QObject, QThread, QStandardPaths, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QCloseEvent, QFont, QIcon, QPixmap, QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget,
    QPlainTextEdit, QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QProgressBar, QMessageBox, QFileDialog, QCheckBox, QScrollArea,
    QSizePolicy, QSpacerItem,
)

from reconx.config import load_config
from reconx.validator import validate_target
from reconx.dns_lookup import lookup_dns_records
from reconx.whois_lookup import lookup_whois
from reconx.gui_subdomain import discover_subdomains_resilient
from reconx.tls_inspection import inspect_tls_certificate
from reconx.http_headers import inspect_http_security_headers
from reconx.tech_fingerprint import fingerprint_web_technologies
from reconx.reporting import save_html_report

APP_VERSION = "1.0.0"
MODULES = [
    ("dns", "DNS lookup", "Resolve A, AAAA, MX, NS and TXT records", "01"),
    ("whois", "WHOIS", "Review domain registration and ownership data", "02"),
    ("subdomains", "Subdomain discovery", "Discover names from Certificate Transparency", "03"),
    ("tls", "TLS inspection", "Inspect certificate chain, validity and protocol", "04"),
    ("http-headers", "HTTP security headers", "Review browser-facing security headers", "05"),
    ("tech", "Technology fingerprinting", "Identify publicly exposed web technologies", "06"),
]
MODULE_TITLES = {key: title for key, title, _, _ in MODULES}

DARK = """
QMainWindow { background:#0B0F1A; }
QWidget#AppRoot, QStackedWidget { background:#0B0F1A; }
QWidget { background:transparent; color:#E5E7EB; font-family:'Inter','Segoe UI',sans-serif; font-size:10pt; }
QLabel, QCheckBox { background:transparent; }
QFrame#Sidebar { background:#0D1320; border-right:1px solid #1F2937; }
QFrame#Topbar { background:#0B0F1A; border-bottom:1px solid #1F2937; }
QFrame#Panel, QFrame#ModuleCard, QFrame#MetricCard { background:#121826; border:1px solid #1F2937; border-radius:10px; }
QFrame#ModuleCard:hover { border:1px solid #38558E; }
QLabel#Brand { color:#F8FAFC; font-size:19pt; font-weight:800; letter-spacing:-.5px; }
QLabel#BrandMark { color:#4F7CFF; font-size:18pt; font-weight:900; }
QLabel#Version, QLabel#Muted, QLabel#Hint { color:#9CA3AF; }
QLabel#Eyebrow { color:#7895FF; font-size:8pt; font-weight:700; letter-spacing:1.5px; }
QLabel#PageTitle { color:#F8FAFC; font-size:21pt; font-weight:750; }
QLabel#CardTitle { color:#F3F4F6; font-size:11pt; font-weight:700; }
QLabel#MetricValue { color:#F8FAFC; font-size:22pt; font-weight:750; }
QLabel#MetricLabel { color:#9CA3AF; font-size:9pt; }
QLabel#StatusGood { color:#34D399; font-weight:650; }
QLabel#StatusWarn { color:#FBBF24; font-weight:650; }
QLabel#StatusBad { color:#F87171; font-weight:650; }
QLabel#Mono { color:#D1D5DB; font-family:'JetBrains Mono','Consolas',monospace; }
QLineEdit { background:#0B1220; border:1px solid #273449; border-radius:8px; padding:11px 13px; color:#F8FAFC; selection-background-color:#4F7CFF; }
QLineEdit:focus { border:1px solid #4F7CFF; }
QPushButton { background:transparent; color:#AEB8C8; border:1px solid transparent; border-radius:7px; padding:10px 12px; text-align:left; }
QPushButton:hover { background:#172235; color:#F8FAFC; }
QPushButton:checked { background:#172746; color:#A9BCFF; border:1px solid #2D477A; }
QPushButton#Primary { background:#4F7CFF; color:white; font-weight:700; border:0; padding:11px 18px; text-align:center; }
QPushButton#Primary:hover { background:#648BFF; }
QPushButton#Primary:disabled { background:#303D58; color:#8793A8; }
QPushButton#Secondary { background:#151F30; border:1px solid #29364A; color:#D1D5DB; text-align:center; }
QPushButton#Secondary:hover { border-color:#4F7CFF; }
QPushButton#Nav { padding:11px 12px; }
QPushButton#Nav:checked { background:#172746; color:#A9BCFF; border-left:3px solid #4F7CFF; }
QCheckBox { color:#D1D5DB; spacing:8px; }
QCheckBox::indicator { width:15px; height:15px; }
QPlainTextEdit { background:#0A101C; color:#C7D0DF; border:1px solid #263246; border-radius:8px; padding:10px; font-family:'JetBrains Mono','Consolas',monospace; font-size:9pt; }
QTabWidget::pane { border:1px solid #263246; border-radius:8px; top:-1px; background:#101827; }
QTabBar::tab { background:#0D1422; color:#9CA3AF; padding:10px 16px; border:0; }
QTabBar::tab:selected { color:#A9BCFF; border-bottom:2px solid #4F7CFF; }
QTableWidget { background:#101827; alternate-background-color:#121C2B; color:#D1D5DB; border:1px solid #263246; gridline-color:#202C3E; border-radius:8px; }
QHeaderView::section { background:#151F30; color:#9CA3AF; padding:9px; border:0; border-bottom:1px solid #29364A; font-weight:650; }
QProgressBar { background:#202B3C; border:0; border-radius:4px; height:7px; text-align:center; }
QProgressBar::chunk { background:#4F7CFF; border-radius:4px; }
QScrollArea { border:0; }
"""

LIGHT = """
QMainWindow { background:#F5F7FB; }
QWidget#AppRoot, QStackedWidget { background:#F5F7FB; }
QWidget { background:transparent; color:#182235; font-family:'Inter','Segoe UI',sans-serif; font-size:10pt; }
QLabel, QCheckBox { background:transparent; }
QFrame#Sidebar { background:#FFFFFF; border-right:1px solid #E3E8F0; }
QFrame#Topbar { background:#F5F7FB; border-bottom:1px solid #E3E8F0; }
QFrame#Panel, QFrame#ModuleCard, QFrame#MetricCard { background:#FFFFFF; border:1px solid #E1E7F0; border-radius:10px; }
QFrame#ModuleCard:hover { border:1px solid #91A9F8; }
QLabel#Brand { color:#172033; font-size:19pt; font-weight:800; }
QLabel#BrandMark { color:#4169E1; font-size:18pt; font-weight:900; }
QLabel#Version, QLabel#Muted, QLabel#Hint, QLabel#MetricLabel { color:#64748B; }
QLabel#Eyebrow { color:#4169E1; font-size:8pt; font-weight:700; letter-spacing:1.5px; }
QLabel#PageTitle { color:#172033; font-size:21pt; font-weight:750; }
QLabel#CardTitle { color:#172033; font-size:11pt; font-weight:700; }
QLabel#MetricValue { color:#172033; font-size:22pt; font-weight:750; }
QLabel#StatusGood { color:#047857; font-weight:650; }
QLabel#StatusWarn { color:#B45309; font-weight:650; }
QLabel#StatusBad { color:#B91C1C; font-weight:650; }
QLabel#Mono { color:#334155; font-family:'JetBrains Mono','Consolas',monospace; }
QLineEdit { background:#FFFFFF; border:1px solid #CBD5E1; border-radius:8px; padding:11px 13px; color:#172033; }
QLineEdit:focus { border:1px solid #4169E1; }
QPushButton { background:transparent; color:#475569; border:1px solid transparent; border-radius:7px; padding:10px 12px; text-align:left; }
QPushButton:hover { background:#EDF2FA; color:#172033; }
QPushButton:checked { background:#EAF0FF; color:#3156C8; border:1px solid #C9D6FF; }
QPushButton#Primary { background:#4169E1; color:white; font-weight:700; border:0; padding:11px 18px; text-align:center; }
QPushButton#Primary:hover { background:#3158D4; }
QPushButton#Primary:disabled { background:#B7C3DD; color:#F8FAFC; }
QPushButton#Secondary { background:#FFFFFF; border:1px solid #D6DEEA; color:#334155; text-align:center; }
QPushButton#Nav { padding:11px 12px; }
QPushButton#Nav:checked { background:#EAF0FF; color:#3156C8; border-left:3px solid #4169E1; }
QCheckBox { color:#334155; spacing:8px; }
QPlainTextEdit { background:#FFFFFF; color:#334155; border:1px solid #D6DEEA; border-radius:8px; padding:10px; font-family:'JetBrains Mono','Consolas',monospace; }
QTabWidget::pane { border:1px solid #D6DEEA; border-radius:8px; background:#FFFFFF; }
QTabBar::tab { background:#EDF1F7; color:#64748B; padding:10px 16px; border:0; }
QTabBar::tab:selected { color:#3156C8; border-bottom:2px solid #4169E1; }
QTableWidget { background:#FFFFFF; alternate-background-color:#F7F9FC; color:#334155; border:1px solid #D6DEEA; gridline-color:#E7ECF3; }
QHeaderView::section { background:#EDF1F7; color:#64748B; padding:9px; border:0; font-weight:650; }
QProgressBar { background:#E2E8F0; border:0; border-radius:4px; height:7px; }
QProgressBar::chunk { background:#4169E1; border-radius:4px; }
QScrollArea { border:0; }
"""


def app_data_dir() -> Path:
    """Return the platform's writable per-user application data directory."""
    location = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppDataLocation
    )
    path = Path(location) if location else Path.home() / ".reconx"
    path.mkdir(parents=True, exist_ok=True)
    return path


def resource_path(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / name


def metric_card(
    label: str, value: str = "—", hint: str = ""
) -> tuple[QFrame, QLabel, QLabel | None]:
    frame = QFrame()
    frame.setObjectName("MetricCard")
    box = QVBoxLayout(frame)
    box.setContentsMargins(16, 14, 16, 14)
    box.setSpacing(5)
    value_label = QLabel(value)
    value_label.setObjectName("MetricValue")
    label_widget = QLabel(label.upper())
    label_widget.setObjectName("MetricLabel")
    box.addWidget(label_widget)
    box.addWidget(value_label)
    hint_widget = None
    if hint:
        hint_widget = QLabel(hint)
        hint_widget.setObjectName("Muted")
        box.addWidget(hint_widget)
    return frame, value_label, hint_widget


class ScanWorker(QObject):
    progress = Signal(str, str, int, int)
    log = Signal(str)
    completed = Signal(dict, str, str)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, target: str, selected: list[str], config: dict):
        super().__init__()
        self.target = target
        self.selected = selected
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

            results = {}
            errors = {}
            started = datetime.now(timezone.utc).isoformat()
            timeout = self.config.get("timeout", 5)
            functions = {
                "dns": lambda: {"records": lookup_dns_records(target, timeout=timeout)},
                "whois": lambda: {"whois": lookup_whois(target, timeout=timeout)},
                "subdomains": lambda: {"source": "crt.sh and SSLMate Cert Spotter (Certificate Transparency)", "subdomains": discover_subdomains_resilient(target, timeout=max(timeout, 15))},
                "tls": lambda: {"tls": inspect_tls_certificate(target, timeout=timeout)},
                "http-headers": lambda: {"http_security_headers": inspect_http_security_headers(target, timeout=timeout)},
                "tech": lambda: {"technology_fingerprint": fingerprint_web_technologies(target, timeout=timeout)},
            }
            domain_only = {"dns", "whois", "subdomains"}
            for index, key in enumerate(self.selected, start=1):
                title = MODULE_TITLES[key]
                self.progress.emit(key, "running", index, len(self.selected))
                self.log.emit(f"→ {title}: starting")
                if is_ip and key in domain_only:
                    errors[key] = "Skipped: this module requires a domain name."
                    self.progress.emit(key, "skipped", index, len(self.selected))
                    self.log.emit(f"– {title}: skipped for IP target")
                    continue
                try:
                    results[key] = functions[key]()
                    self.progress.emit(key, "complete", index, len(self.selected))
                    self.log.emit(f"✓ {title}: complete")
                except Exception as exc:
                    if key == "subdomains":
                        warning = (
                            "All Certificate Transparency providers unavailable after retries; continuing without "
                            f"Certificate Transparency results: {exc}"
                        )
                        results[key] = {
                            "source": "crt.sh and SSLMate Cert Spotter (Certificate Transparency)",
                            "subdomains": [],
                            "warning": warning,
                        }
                        self.progress.emit(key, "complete", index, len(self.selected))
                        self.log.emit(f"⚠ {title}: {warning}")
                    else:
                        errors[key] = str(exc)
                        self.progress.emit(key, "failed", index, len(self.selected))
                        self.log.emit(f"× {title}: {exc}")

            if not results and not errors:
                raise RuntimeError("No modules were selected.")
            report = {
                "tool": "ReconX",
                "version": APP_VERSION,
                "target": target,
                "generated_at": started,
                "modules": results,
                "errors": errors,
                "summary": {
                    "modules_selected": len(self.selected),
                    "modules_completed": len(results),
                    "modules_failed_or_skipped": len(errors),
                },
            }
            output_dir = Path(self.config.get("output_dir", "reports")).expanduser()
            if not output_dir.is_absolute():
                output_dir = Path.cwd() / output_dir
            output_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            safe_target = re.sub(r"[^A-Za-z0-9.-]+", "_", target)
            json_path = output_dir / f"{safe_target}-reconx-{stamp}.json"
            json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            html_path = save_html_report(report, json_path)
            self.completed.emit(report, str(json_path.resolve()), str(html_path.resolve()))
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = load_config()
        configured_output = Path(
            self.config.get("output_dir", "reports")
        ).expanduser()
        if not configured_output.is_absolute():
            # Keep desktop reports out of the launcher's working directory,
            # which may be read-only (for example, /opt or Program Files).
            self.config["output_dir"] = str(app_data_dir() / configured_output)
        self.dark_mode = True
        self.theme_buttons = []
        self.current_report = {}
        self.json_path = None
        self.html_path = None
        self.thread = None
        self.worker = None
        self._close_when_scan_finishes = False
        self.module_cards = {}
        self.module_status = {}
        self.history_file = app_data_dir() / "history.json"

        self.setWindowTitle(f"ReconX Desktop {APP_VERSION}")
        self.setMinimumSize(1120, 740)
        self.resize(1440, 900)
        icon = resource_path("reconx-logo-1024.png")
        if icon.exists():
            self.setWindowIcon(QIcon(str(icon)))

        root = QWidget()
        root.setObjectName("AppRoot")
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.setCentralWidget(root)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(226)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(16, 22, 16, 18)
        side.setSpacing(8)

        brand_row = QHBoxLayout()
        logo = QLabel()
        logo.setFixedSize(30, 30)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_file = resource_path("reconx-logo-1024.png")
        if logo_file.exists():
            logo.setPixmap(QPixmap(str(logo_file)).scaled(
                30, 30, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
        brand = QLabel("ReconX")
        brand.setObjectName("Brand")
        brand_row.addWidget(logo)
        brand_row.addWidget(brand)
        brand_row.addStretch()
        side.addLayout(brand_row)
        version = QLabel(f"DESKTOP  ·  v{APP_VERSION}")
        version.setObjectName("Version")
        side.addWidget(version)
        side.addSpacing(30)

        nav_label = QLabel("WORKSPACE")
        nav_label.setObjectName("Eyebrow")
        side.addWidget(nav_label)
        self.nav_buttons = {}
        for key, label in [("scan", "◉   New scan"), ("results", "▤   Results"), ("history", "◷   History"), ("reports", "▧   Reports")]:
            button = QPushButton(label)
            button.setObjectName("Nav")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, page=key: self.navigate(page))
            self.nav_buttons[key] = button
            side.addWidget(button)
        side.addSpacing(20)
        settings_label = QLabel("PREFERENCES")
        settings_label.setObjectName("Eyebrow")
        side.addWidget(settings_label)
        settings = QPushButton("⚙   Settings")
        settings.setObjectName("Nav")
        settings.setCheckable(True)
        settings.clicked.connect(lambda: self.navigate("settings"))
        self.nav_buttons["settings"] = settings
        side.addWidget(settings)
        side.addStretch(1)

        brand_footer = QLabel("ReconX\nSecurity reconnaissance")
        brand_footer.setObjectName("Muted")
        side.addWidget(brand_footer)

        self.stack = QStackedWidget()
        self.pages = {}
        self.pages["scan"] = self.build_scan_page()
        self.pages["results"] = self.build_results_page()
        self.pages["history"] = self.build_history_page()
        self.pages["reports"] = self.build_reports_page()
        self.pages["settings"] = self.build_settings_page()
        for page in self.pages.values():
            self.stack.addWidget(page)

        outer.addWidget(self.sidebar)
        outer.addWidget(self.stack, 1)
        self.apply_theme()
        self.navigate("scan")
        self.refresh_history()

    def page_shell(self, eyebrow: str, title: str, subtitle: str):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 26, 32, 28)
        layout.setSpacing(14)
        top = QHBoxLayout()
        headings = QVBoxLayout()
        e = QLabel(eyebrow.upper())
        e.setObjectName("Eyebrow")
        h = QLabel(title)
        h.setObjectName("PageTitle")
        s = QLabel(subtitle)
        s.setObjectName("Muted")
        headings.addWidget(e)
        headings.addWidget(h)
        headings.addWidget(s)
        top.addLayout(headings)
        top.addStretch()
        theme = QPushButton("☼" if self.dark_mode else "◐")
        theme.setObjectName("Secondary")
        theme.setFixedWidth(42)
        theme.setToolTip("Switch to light appearance" if self.dark_mode else "Switch to dark appearance")
        theme.clicked.connect(self.toggle_theme)
        self.theme_buttons.append(theme)
        top.addWidget(theme)
        layout.addLayout(top)
        return page, layout

    def build_scan_page(self):
        page, layout = self.page_shell("Workspace / Scan", "New reconnaissance scan", "Run a focused assessment across the six ReconX modules.")
        target_panel = QFrame()
        target_panel.setObjectName("Panel")
        target_layout = QVBoxLayout(target_panel)
        target_layout.setContentsMargins(18, 16, 18, 16)
        target_layout.setSpacing(9)
        label = QLabel("TARGET")
        label.setObjectName("Eyebrow")
        target_layout.addWidget(label)
        row = QHBoxLayout()
        self.target_input = QLineEdit()
        self.target_input.setPlaceholderText("Enter a domain or IP address  ·  example.com")
        self.target_input.returnPressed.connect(self.start_scan)
        row.addWidget(self.target_input, 1)
        self.run_button = QPushButton("Run scan  →")
        self.run_button.setObjectName("Primary")
        self.run_button.clicked.connect(self.start_scan)
        row.addWidget(self.run_button)
        target_layout.addLayout(row)
        hint = QLabel("Only scan systems you own or have explicit permission to assess.")
        hint.setObjectName("Hint")
        target_layout.addWidget(hint)
        layout.addWidget(target_panel)

        row_head = QHBoxLayout()
        module_title = QLabel("Scan modules")
        module_title.setObjectName("CardTitle")
        row_head.addWidget(module_title)
        row_head.addStretch()
        self.select_all = QCheckBox("Select all")
        self.select_all.setChecked(True)
        self.select_all.stateChanged.connect(self.toggle_all_modules)
        row_head.addWidget(self.select_all)
        layout.addLayout(row_head)

        grid = QGridLayout()
        grid.setSpacing(12)
        for i, (key, title, desc, number) in enumerate(MODULES):
            card = QFrame()
            card.setObjectName("ModuleCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 13, 14, 13)
            card_layout.setSpacing(7)
            top = QHBoxLayout()
            num = QLabel(number)
            num.setObjectName("Eyebrow")
            top.addWidget(num)
            top.addStretch()
            check = QCheckBox("Include")
            check.setChecked(True)
            check.stateChanged.connect(self.sync_select_all)
            top.addWidget(check)
            card_layout.addLayout(top)
            name = QLabel(title)
            name.setObjectName("CardTitle")
            name.setWordWrap(True)
            card_layout.addWidget(name)
            detail = QLabel(desc)
            detail.setObjectName("Muted")
            detail.setWordWrap(True)
            card_layout.addWidget(detail)
            status = QLabel("Ready")
            status.setObjectName("Muted")
            card_layout.addWidget(status)
            self.module_cards[key] = (check, status)
            grid.addWidget(card, i // 3, i % 3)
        layout.addLayout(grid)

        progress_panel = QFrame()
        progress_panel.setObjectName("Panel")
        progress_layout = QVBoxLayout(progress_panel)
        progress_layout.setContentsMargins(16, 13, 16, 13)
        progress_head = QHBoxLayout()
        out_label = QLabel("SCAN ACTIVITY")
        out_label.setObjectName("Eyebrow")
        self.scan_status = QLabel("Ready to scan")
        self.scan_status.setObjectName("Muted")
        progress_head.addWidget(out_label)
        progress_head.addStretch()
        progress_head.addWidget(self.scan_status)
        progress_layout.addLayout(progress_head)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        progress_layout.addWidget(self.progress)
        self.log_output = QPlainTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(120)
        self.log_output.setPlaceholderText("Scan events and module status will appear here.")
        progress_layout.addWidget(self.log_output)
        layout.addWidget(progress_panel, 1)
        return page

    def build_results_page(self):
        page, layout = self.page_shell("Workspace / Results", "Results dashboard", "A consolidated view of the latest reconnaissance run.")
        self.results_target = QLabel("No scan results yet")
        self.results_target.setObjectName("Mono")
        layout.addWidget(self.results_target)
        metrics = QGridLayout()
        self.metric_values = {}
        self.metric_hints = {}
        for i, (key, label, hint) in enumerate([
            ("completed", "Modules completed", "Of the selected checks"),
            ("subdomains", "Subdomains found", "From public CT records"),
            ("technologies", "Technologies", "Fingerprint matches"),
            ("headers", "Headers present", "Of nine common checks"),
        ]):
            card, value, hint_label = metric_card(label, "—", hint)
            self.metric_values[key] = value
            self.metric_hints[key] = hint_label
            metrics.addWidget(card, 0, i)
        layout.addLayout(metrics)
        self.results_tabs = QTabWidget()
        self.overview_text = QPlainTextEdit()
        self.overview_text.setReadOnly(True)
        self.overview_text.setPlaceholderText("Run a scan to populate the dashboard.")
        self.results_tabs.addTab(self.overview_text, "Overview")
        self.details_text = QPlainTextEdit()
        self.details_text.setReadOnly(True)
        self.results_tabs.addTab(self.details_text, "Raw data")
        self.errors_text = QPlainTextEdit()
        self.errors_text.setReadOnly(True)
        self.results_tabs.addTab(self.errors_text, "Issues & skipped")
        layout.addWidget(self.results_tabs, 1)
        return page

    def build_history_page(self):
        page, layout = self.page_shell("Workspace / History", "Scan history", "Previously completed scans saved on this device.")
        self.history_table = QTableWidget(0, 4)
        self.history_table.setHorizontalHeaderLabels(["Target", "Date (UTC)", "Modules", "Report"])
        self.history_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.history_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history_table.cellDoubleClicked.connect(self.open_history_row)
        layout.addWidget(self.history_table, 1)
        row = QHBoxLayout()
        row.addStretch()
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Secondary")
        refresh.clicked.connect(self.refresh_history)
        row.addWidget(refresh)
        layout.addLayout(row)
        return page

    def build_reports_page(self):
        page, layout = self.page_shell("Workspace / Reports", "Reports", "Open, export or share the structured output from your scans.")
        panel = QFrame()
        panel.setObjectName("Panel")
        p = QVBoxLayout(panel)
        p.setContentsMargins(20, 18, 20, 18)
        title = QLabel("Latest report")
        title.setObjectName("CardTitle")
        p.addWidget(title)
        self.report_target = QLabel("No report generated yet.")
        self.report_target.setObjectName("Muted")
        p.addWidget(self.report_target)
        self.report_json_path = QLabel("JSON  ·  —")
        self.report_json_path.setObjectName("Mono")
        self.report_json_path.setWordWrap(True)
        p.addWidget(self.report_json_path)
        self.report_html_path = QLabel("HTML  ·  —")
        self.report_html_path.setObjectName("Mono")
        self.report_html_path.setWordWrap(True)
        p.addWidget(self.report_html_path)
        buttons = QHBoxLayout()
        self.open_json = QPushButton("Open JSON")
        self.open_json.setObjectName("Secondary")
        self.open_json.clicked.connect(lambda: self.open_path(self.json_path))
        self.open_html = QPushButton("Open HTML")
        self.open_html.setObjectName("Secondary")
        self.open_html.clicked.connect(lambda: self.open_path(self.html_path))
        self.export_button = QPushButton("Export report…")
        self.export_button.setObjectName("Primary")
        self.export_button.clicked.connect(self.export_report)
        for b in (self.open_json, self.open_html, self.export_button):
            b.setEnabled(False)
            buttons.addWidget(b)
        p.addLayout(buttons)
        layout.addWidget(panel)
        preview_label = QLabel("REPORT PREVIEW")
        preview_label.setObjectName("Eyebrow")
        layout.addWidget(preview_label)
        self.report_preview = QPlainTextEdit()
        self.report_preview.setReadOnly(True)
        self.report_preview.setPlaceholderText("A report preview will appear after your first scan.")
        layout.addWidget(self.report_preview, 1)
        return page

    def build_settings_page(self):
        page, layout = self.page_shell("Preferences / Settings", "Settings", "Configure the desktop workspace.")
        panel = QFrame()
        panel.setObjectName("Panel")
        p = QVBoxLayout(panel)
        p.setContentsMargins(20, 18, 20, 18)
        title = QLabel("Appearance")
        title.setObjectName("CardTitle")
        p.addWidget(title)
        self.theme_button = QPushButton("Switch to light theme")
        self.theme_button.setObjectName("Secondary")
        self.theme_button.clicked.connect(self.toggle_theme)
        p.addWidget(self.theme_button)
        p.addSpacing(12)
        title2 = QLabel("Scan configuration")
        title2.setObjectName("CardTitle")
        p.addWidget(title2)
        timeout = QLabel(f"Request timeout: {self.config.get('timeout', 5)} seconds")
        timeout.setObjectName("Muted")
        p.addWidget(timeout)
        threads = QLabel(f"Configured max threads: {self.config.get('max_threads', 10)}")
        threads.setObjectName("Muted")
        p.addWidget(threads)
        directory = QLabel(f"CLI report output: {self.config.get('output_dir', 'reports')}")
        directory.setObjectName("Muted")
        directory.setWordWrap(True)
        p.addWidget(directory)
        p.addSpacing(14)
        about = QLabel(f"ReconX Desktop  ·  v{APP_VERSION}\nSix reconnaissance modules · JSON + HTML reporting")
        about.setObjectName("Muted")
        p.addWidget(about)
        layout.addWidget(panel)
        layout.addStretch()
        return page

    def navigate(self, key: str):
        for name, button in self.nav_buttons.items():
            button.setChecked(name == key)
        self.stack.setCurrentWidget(self.pages[key])
        if key == "history":
            self.refresh_history()

    def apply_theme(self):
        """Apply one application-wide palette so every page and child uses the same theme."""
        stylesheet = DARK if self.dark_mode else LIGHT
        app = QApplication.instance()
        if app is not None:
            # Applying QSS at QApplication scope avoids platform/style inheritance
            # differences between Windows and Linux Qt widget trees.
            app.setStyleSheet(stylesheet)
        for button in self.theme_buttons:
            button.setText("☼" if self.dark_mode else "◐")
            button.setToolTip(
                "Switch to light appearance" if self.dark_mode
                else "Switch to dark appearance"
            )
        self.theme_button.setText(
            "Switch to light theme" if self.dark_mode else "Switch to dark theme"
        )

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self.apply_theme()

    def toggle_all_modules(self, state):
        checked = state == Qt.CheckState.Checked.value
        for check, _ in self.module_cards.values():
            check.blockSignals(True)
            check.setChecked(checked)
            check.blockSignals(False)

    def sync_select_all(self):
        checks = [check.isChecked() for check, _ in self.module_cards.values()]
        self.select_all.blockSignals(True)
        self.select_all.setChecked(all(checks))
        self.select_all.setTristate(False)
        self.select_all.blockSignals(False)

    def start_scan(self):
        target = self.target_input.text().strip()
        selected = [key for key, (check, _) in self.module_cards.items() if check.isChecked()]
        if not target:
            QMessageBox.warning(self, "Target required", "Enter a domain or IP address first.")
            self.target_input.setFocus()
            return
        if not selected:
            QMessageBox.warning(self, "Select a module", "Choose at least one reconnaissance module.")
            return
        if self.thread and self.thread.isRunning():
            return
        self.current_report = {}
        self.json_path = self.html_path = None
        self.log_output.clear()
        self.progress.setValue(0)
        self.scan_status.setText("Preparing scan…")
        for key, (_, status) in self.module_cards.items():
            status.setText("Queued" if key in selected else "Not selected")
            status.setObjectName("Muted")
        self.run_button.setEnabled(False)
        self.run_button.setText("Scanning…")
        self.thread = QThread(self)
        self.worker = ScanWorker(target, selected, self.config)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.on_module_progress)
        self.worker.log.connect(self.log_output.appendPlainText)
        self.worker.completed.connect(self.on_scan_complete)
        self.worker.failed.connect(self.on_scan_failed)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.on_scan_finished)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    @Slot(str, str, int, int)
    def on_module_progress(self, key, state, index, total):
        _, status = self.module_cards[key]
        status.setText({"running": "Running…", "complete": "Completed", "failed": "Failed", "skipped": "Skipped"}.get(state, state))
        self.scan_status.setText(f"{MODULE_TITLES[key]}  ·  {index} of {total}")
        if state in ("complete", "failed", "skipped"):
            self.progress.setValue(int(index / total * 100))

    @Slot(dict, str, str)
    def on_scan_complete(self, report, json_path, html_path):
        self.current_report = report
        self.json_path, self.html_path = json_path, html_path
        self.update_results(report)
        self.report_target.setText(f"{report['target']}  ·  {report['generated_at']}")
        self.report_json_path.setText(f"JSON  ·  {json_path}")
        self.report_html_path.setText(f"HTML  ·  {html_path}")
        for button in (self.open_json, self.open_html, self.export_button):
            button.setEnabled(True)
        self.report_preview.setPlainText(json.dumps(report, indent=2, ensure_ascii=False))
        self.save_history(report, json_path, html_path)
        self.scan_status.setText("Scan complete")
        self.log_output.appendPlainText("\n✓ Scan finished. Reports saved.")
        self.navigate("results")

    @Slot(str)
    def on_scan_failed(self, message):
        self.scan_status.setText("Scan failed")
        self.log_output.appendPlainText(f"\n× Scan failed: {message}")
        QMessageBox.critical(self, "Scan failed", message)

    @Slot()
    def on_scan_finished(self):
        self.run_button.setEnabled(True)
        self.run_button.setText("Run scan  →")
        self.thread = None
        self.worker = None
        if self._close_when_scan_finishes:
            self._close_when_scan_finishes = False
            self.close()

    def closeEvent(self, event: QCloseEvent):
        """Defer window shutdown until the worker thread has fully stopped."""
        if self.thread is not None and self.thread.isRunning():
            answer = QMessageBox.question(
                self,
                "Scan still running",
                "A reconnaissance scan is still running. Close ReconX after "
                "the scan finishes?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer == QMessageBox.StandardButton.Yes:
                self._close_when_scan_finishes = True
            event.ignore()
            return
        event.accept()

    def update_results(self, report):
        modules = report.get("modules", {})
        errors = report.get("errors", {})
        self.results_target.setText(f"TARGET  /  {report.get('target', '')}")
        self.metric_values["completed"].setText(str(len(modules)))
        if "subdomains" in modules:
            discovered = modules["subdomains"].get("subdomains")
            self.metric_values["subdomains"].setText(
                str(len(discovered)) if isinstance(discovered, list) else "—"
            )
            self.metric_hints["subdomains"].setText("From public CT records")
        elif "subdomains" in errors:
            self.metric_values["subdomains"].setText("—")
            self.metric_hints["subdomains"].setText("Discovery unavailable")
        else:
            self.metric_values["subdomains"].setText("—")
            self.metric_hints["subdomains"].setText("Not selected")
        self.metric_values["technologies"].setText(str(len(modules.get("tech", {}).get("technology_fingerprint", {}).get("technologies", []))))
        header_data = modules.get("http-headers", {}).get("http_security_headers", {})
        self.metric_values["headers"].setText(f"{header_data.get('headers_present', '—')} / {header_data.get('headers_checked', '—')}")
        overview = [
            f"Target       {report.get('target')}",
            f"Generated    {report.get('generated_at')}",
            "",
            "MODULE RESULTS",
        ]
        for key, title, _, _ in MODULES:
            if key in modules:
                overview.append(f"✓  {title}")
            elif key in errors:
                raw_error = str(errors[key])
                if raw_error.lower().startswith("skipped:"):
                    overview.append(f"–  SKIPPED  ·  {title}  ·  {raw_error.partition(':')[2].strip()}")
                else:
                    overview.append(f"×  FAILED  ·  {title}  ·  {raw_error}")
            else:
                overview.append(f"—  {title}  ·  Not selected")
        overview += ["", "SUMMARY", json.dumps(report.get("summary", {}), indent=2)]
        self.overview_text.setPlainText("\n".join(overview))
        self.details_text.setPlainText(json.dumps(modules, indent=2, ensure_ascii=False))
        issue_lines = []
        for key, title, _, _ in MODULES:
            if key not in errors:
                continue
            message = str(errors[key])
            if message.lower().startswith("skipped:"):
                issue_lines.append(
                    f"SKIPPED — {title}\n  {message.partition(':')[2].strip()}"
                )
            else:
                issue_lines.append(f"FAILED — {title}\n  {message}")
        self.errors_text.setPlainText(
            "\n\n".join(issue_lines)
            if issue_lines
            else "No module issues or skipped checks."
        )

    def save_history(self, report, json_path, html_path):
        try:
            items = json.loads(self.history_file.read_text(encoding="utf-8")) if self.history_file.exists() else []
            items.insert(0, {
                "target": report.get("target"),
                "generated_at": report.get("generated_at"),
                "modules": len(report.get("modules", {})),
                "json": json_path,
                "html": html_path,
            })
            self.history_file.write_text(json.dumps(items[:100], indent=2), encoding="utf-8")
        except (OSError, json.JSONDecodeError):
            pass
        self.refresh_history()

    def refresh_history(self):
        try:
            items = json.loads(self.history_file.read_text(encoding="utf-8")) if self.history_file.exists() else []
        except (OSError, json.JSONDecodeError):
            items = []
        self.history_table.setRowCount(len(items))
        for row, item in enumerate(items):
            values = [item.get("target", ""), item.get("generated_at", ""), str(item.get("modules", "")), "Open HTML"]
            for col, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if col == 3:
                    cell.setData(Qt.ItemDataRole.UserRole, item.get("html", ""))
                self.history_table.setItem(row, col, cell)

    def open_history_row(self, row, column):
        item = self.history_table.item(row, 3)
        if item:
            self.open_path(item.data(Qt.ItemDataRole.UserRole))

    def open_path(self, path):
        if path and Path(path).exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        else:
            QMessageBox.information(self, "File unavailable", "The selected report file could not be found.")

    def export_report(self):
        if not self.json_path or not Path(self.json_path).exists():
            return

        filters = "JSON report (*.json);;HTML report (*.html)"
        destination, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export ReconX report",
            Path(self.json_path).name,
            filters,
            "JSON report (*.json)",
        )
        if not destination:
            return

        is_html = selected_filter.startswith("HTML")
        source_path = Path(self.html_path if is_html else self.json_path)
        extension = ".html" if is_html else ".json"
        destination_path = Path(destination)
        if destination_path.suffix.lower() != extension:
            destination_path = destination_path.with_suffix(extension)

        if not source_path.exists():
            QMessageBox.warning(
                self,
                "Report unavailable",
                f"The {extension[1:].upper()} report could not be found.",
            )
            return

        destination_path.write_bytes(source_path.read_bytes())
        QMessageBox.information(
            self,
            "Export complete",
            f"Report exported to:\n{destination_path}",
        )


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ReconX Desktop")
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("ReconX")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
