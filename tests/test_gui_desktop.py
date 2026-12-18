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
