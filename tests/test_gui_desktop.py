import os
from pathlib import Path
from unittest.mock import Mock

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# PySide6 is an optional desktop dependency. Keep the CLI-only test suite
# collectable; the desktop workflow installs requirements-gui.txt and runs
# these tests with the GUI dependency available.
pytest.importorskip("PySide6", reason="PySide6 desktop dependencies are not installed")

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QMessageBox

from reconx import gui


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


def make_window(monkeypatch, tmp_path):
    data_dir = tmp_path / "user-data"
    monkeypatch.setattr(gui, "app_data_dir", lambda: data_dir)
    monkeypatch.setattr(
        gui,
        "load_config",
        lambda: {
            "timeout": 5,
            "max_threads": 10,
            "output_dir": "reports",
        },
    )
    return gui.MainWindow(), data_dir


def test_relative_report_directory_uses_user_data_location(
    qapp, monkeypatch, tmp_path
):
    window, data_dir = make_window(monkeypatch, tmp_path)

    assert Path(window.config["output_dir"]) == data_dir / "reports"
    assert window.history_file == data_dir / "history.json"

    window.close()


def test_absolute_report_directory_is_preserved(qapp, monkeypatch, tmp_path):
    output_dir = tmp_path / "custom-reports"
    monkeypatch.setattr(gui, "app_data_dir", lambda: tmp_path / "user-data")
    monkeypatch.setattr(
        gui,
        "load_config",
        lambda: {
            "timeout": 5,
            "max_threads": 10,
            "output_dir": str(output_dir),
        },
    )

    window = gui.MainWindow()

    assert Path(window.config["output_dir"]) == output_dir
    window.close()


def test_close_during_scan_defers_shutdown_until_thread_finishes(
    qapp, monkeypatch, tmp_path
):
    window, _ = make_window(monkeypatch, tmp_path)
    running_thread = Mock()
    running_thread.isRunning.return_value = True
    window.thread = running_thread
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )
    close_spy = Mock()
    monkeypatch.setattr(window, "close", close_spy)

    event = QCloseEvent()
    window.closeEvent(event)

    assert not event.isAccepted()
    assert window._close_when_scan_finishes is True
    close_spy.assert_not_called()

    window.on_scan_finished()

    assert window.thread is None
    assert window.worker is None
    assert window._close_when_scan_finishes is False
    close_spy.assert_called_once()

    window.deleteLater()


def test_close_during_scan_can_be_cancelled(qapp, monkeypatch, tmp_path):
    window, _ = make_window(monkeypatch, tmp_path)
    running_thread = Mock()
    running_thread.isRunning.return_value = True
    window.thread = running_thread
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.No,
    )

    event = QCloseEvent()
    window.closeEvent(event)

    assert not event.isAccepted()
    assert window._close_when_scan_finishes is False

    window.thread = None
    window.close()



def test_results_dashboard_marks_failed_subdomains_unavailable(
    qapp, monkeypatch, tmp_path
):
    window, _ = make_window(monkeypatch, tmp_path)
    ct_error = "Certificate Transparency query failed: HTTP Error 404: Not Found"
    report = {
        "target": "example.com",
        "generated_at": "2026-12-18T05:56:50+00:00",
        "modules": {
            "dns": {"records": {}},
            "whois": {"whois": {}},
            "tls": {"tls": {}},
            "http-headers": {"http_security_headers": {}},
            "tech": {"technology_fingerprint": {"technologies": []}},
        },
        "errors": {"subdomains": ct_error},
        "summary": {
            "modules_selected": 6,
            "modules_completed": 5,
            "modules_failed_or_skipped": 1,
        },
    }

    window.update_results(report)

    assert window.metric_values["completed"].text() == "5"
    assert window.metric_values["subdomains"].text() == "—"
    assert window.metric_hints["subdomains"].text() == "Discovery unavailable"
    assert "FAILED" in window.overview_text.toPlainText()
    assert ct_error in window.errors_text.toPlainText()
    assert "FAILED — Subdomain discovery" in window.errors_text.toPlainText()
    window.close()


def test_results_dashboard_preserves_a_successful_zero_subdomain_result(
    qapp, monkeypatch, tmp_path
):
    window, _ = make_window(monkeypatch, tmp_path)
    report = {
        "target": "example.com",
        "generated_at": "2026-12-18T05:56:50+00:00",
        "modules": {"subdomains": {"subdomains": []}},
        "errors": {},
        "summary": {
            "modules_selected": 1,
            "modules_completed": 1,
            "modules_failed_or_skipped": 0,
        },
    }

    window.update_results(report)

    assert window.metric_values["subdomains"].text() == "0"
    assert window.metric_hints["subdomains"].text() == "From public CT records"
    assert window.errors_text.toPlainText() == "No module issues or skipped checks."
    window.close()


def test_scan_worker_runs_all_modules_and_writes_reports(monkeypatch, tmp_path):
    output_dir = tmp_path / "reports"
    config = {"timeout": 5, "output_dir": str(output_dir)}
    expected = {
        "dns": {"records": {"A": ["192.0.2.10"]}},
        "whois": {"whois": {"registrar": "Example Registrar"}},
        "subdomains": {"source": "crt.sh and SSLMate Cert Spotter (Certificate Transparency)", "subdomains": ["www.example.com"]},
        "tls": {"tls": {"issuer": "Example CA"}},
        "http-headers": {"http_security_headers": {"status_code": 200, "headers": {}}},
        "tech": {"technology_fingerprint": {"status_code": 200, "technologies": []}},
    }
    monkeypatch.setattr(gui, "validate_target", lambda target: (True, target))
    monkeypatch.setattr(gui, "lookup_dns_records", lambda *a, **k: expected["dns"]["records"])
    monkeypatch.setattr(gui, "lookup_whois", lambda *a, **k: expected["whois"]["whois"])
    monkeypatch.setattr(gui, "discover_subdomains_resilient", lambda *a, **k: expected["subdomains"]["subdomains"])
    monkeypatch.setattr(gui, "inspect_tls_certificate", lambda *a, **k: expected["tls"]["tls"])
    monkeypatch.setattr(gui, "inspect_http_security_headers", lambda *a, **k: expected["http-headers"]["http_security_headers"])
    monkeypatch.setattr(gui, "fingerprint_web_technologies", lambda *a, **k: expected["tech"]["technology_fingerprint"])

    def write_html(report, json_path):
        html_path = Path(json_path).with_suffix(".html")
        html_path.write_text("<html>test report</html>", encoding="utf-8")
        return html_path

    monkeypatch.setattr(gui, "save_html_report", write_html)

    worker = gui.ScanWorker(
        "example.com",
        ["dns", "whois", "subdomains", "tls", "http-headers", "tech"],
        config,
    )
    completed = []
    failed = []
    worker.completed.connect(lambda report, json_path, html_path: completed.append((report, json_path, html_path)))
    worker.failed.connect(failed.append)

    worker.run()

    assert not failed
    assert len(completed) == 1
    report, json_path, html_path = completed[0]
    assert report["summary"]["modules_completed"] == 6
    assert report["summary"]["modules_failed_or_skipped"] == 0
    assert set(report["modules"]) == {"dns", "whois", "subdomains", "tls", "http-headers", "tech"}
    assert Path(json_path).is_file()
    assert Path(html_path).is_file()
    saved = __import__("json").loads(Path(json_path).read_text(encoding="utf-8"))
    assert saved["target"] == "example.com"
    assert saved["summary"]["modules_completed"] == 6


def test_theme_switching_updates_every_page_and_application_style(
    qapp, monkeypatch, tmp_path
):
    window, _ = make_window(monkeypatch, tmp_path)

    assert qapp.styleSheet() == gui.DARK
    assert len(window.theme_buttons) == len(window.pages)
    assert all(button.text() == "☼" for button in window.theme_buttons)
    assert window.theme_button.text() == "Switch to light theme"

    # A page-header toggle must update the application stylesheet and every
    # other page toggle, not just the clicked button.
    window.theme_buttons[0].click()

    assert window.dark_mode is False
    assert qapp.styleSheet() == gui.LIGHT
    assert all(button.text() == "◐" for button in window.theme_buttons)
    assert window.theme_button.text() == "Switch to dark theme"

    # The Settings toggle must switch the entire application back as well.
    window.theme_button.click()

    assert window.dark_mode is True
    assert qapp.styleSheet() == gui.DARK
    assert all(button.text() == "☼" for button in window.theme_buttons)
    assert window.theme_button.text() == "Switch to light theme"
    window.close()


def test_scan_history_is_persisted_and_openable(qapp, monkeypatch, tmp_path):
    window, data_dir = make_window(monkeypatch, tmp_path)
    data_dir.mkdir(parents=True, exist_ok=True)
    json_path = tmp_path / "reports" / "example.json"
    html_path = tmp_path / "reports" / "example.html"
    json_path.parent.mkdir(parents=True)
    json_path.write_text('{"target": "example.com"}', encoding="utf-8")
    html_path.write_text("<html>report</html>", encoding="utf-8")
    opened = []
    monkeypatch.setattr(
        gui.QDesktopServices,
        "openUrl",
        lambda url: opened.append(url.toLocalFile()) or True,
    )
    report = {
        "target": "example.com",
        "generated_at": "2026-12-19T00:00:00+00:00",
        "modules": {"dns": {"records": {}}},
    }

    window.save_history(report, str(json_path), str(html_path))

    history = __import__("json").loads(
        (data_dir / "history.json").read_text(encoding="utf-8")
    )
    assert history[0]["target"] == "example.com"
    assert history[0]["json"] == str(json_path)
    assert history[0]["html"] == str(html_path)
    assert window.history_table.rowCount() == 1
    assert window.history_table.item(0, 0).text() == "example.com"

    window.open_history_row(0, 3)
    assert len(opened) == 1
    assert Path(opened[0]) == html_path
    window.close()


def test_reports_can_be_exported_as_json_and_html(qapp, monkeypatch, tmp_path):
    window, _ = make_window(monkeypatch, tmp_path)
    source_json = tmp_path / "source.json"
    source_html = tmp_path / "source.html"
    source_json.write_text('{"target": "example.com"}', encoding="utf-8")
    source_html.write_text("<html>ReconX report</html>", encoding="utf-8")
    window.json_path = str(source_json)
    window.html_path = str(source_html)
    monkeypatch.setattr(gui.QMessageBox, "information", lambda *args, **kwargs: None)

    json_destination = tmp_path / "exported-json"
    monkeypatch.setattr(
        gui.QFileDialog,
        "getSaveFileName",
        lambda *args, **kwargs: (str(json_destination), "JSON report (*.json)"),
    )
    window.export_report()
    exported_json = json_destination.with_suffix(".json")
    assert exported_json.read_bytes() == source_json.read_bytes()

    html_destination = tmp_path / "exported-html"
    monkeypatch.setattr(
        gui.QFileDialog,
        "getSaveFileName",
        lambda *args, **kwargs: (str(html_destination), "HTML report (*.html)"),
    )
    window.export_report()
    exported_html = html_destination.with_suffix(".html")
    assert exported_html.read_bytes() == source_html.read_bytes()
    window.close()
