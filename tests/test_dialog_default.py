"""Enter belongs to the dialog's own buttons, not to a link in the form."""

from __future__ import annotations

import os
import sys

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QDialog,
    QDialogButtonBox,
    QPushButton,
    QVBoxLayout,
)

from refrain.config import Config  # noqa: E402
from refrain.ui.dialog_default import only_dialog_buttons_take_enter  # noqa: E402


@pytest.fixture
def app():
    return QApplication.instance() or QApplication(sys.argv)


def _loose_buttons(dialog):
    """Buttons that are not a dialog action, so must not answer Enter."""
    boxed = {id(b) for box in dialog.findChildren(QDialogButtonBox) for b in box.buttons()}
    return [b for b in dialog.findChildren(QPushButton) if id(b) not in boxed]


def test_a_button_in_the_form_does_not_become_the_default(app):
    """Qt switches autoDefault on for every button in a dialog."""
    dialog = QDialog()
    layout = QVBoxLayout(dialog)
    in_form = QPushButton("Open a page", dialog)
    layout.addWidget(in_form)
    box = QDialogButtonBox()
    ok = box.addButton(QDialogButtonBox.StandardButton.Ok)
    layout.addWidget(box)
    ok.setDefault(True)
    try:
        assert in_form.autoDefault(), "Qt changed its default; the fix may be unnecessary"
        only_dialog_buttons_take_enter(dialog)
        assert not in_form.autoDefault()
        assert ok.autoDefault(), "the dialog's own buttons keep it"
    finally:
        dialog.deleteLater()


def test_the_settings_window_answers_enter_with_ok(app):
    config = Config()
    config.discord.client_id = "1234567890123456789"
    from refrain.ui.settings_window import SettingsWindow

    window = SettingsWindow(config)
    try:
        window.show()
        app.processEvents()
        assert [
            b.text().replace("&", "") for b in window.findChildren(QPushButton) if b.isDefault()
        ] == ["OK"]
        assert not [b for b in _loose_buttons(window) if b.autoDefault()]
    finally:
        window.close()
        window.deleteLater()


def test_enter_in_the_settings_window_opens_no_page(app, monkeypatch):
    """It used to reach "Open Discord Developer Portal" instead of OK."""
    from refrain.ui import settings_window as sw

    opened: list[str] = []
    monkeypatch.setattr(sw, "confirm_and_open", lambda *args, **kwargs: opened.append(args[1]))

    config = Config()
    config.discord.client_id = "1234567890123456789"
    window = sw.SettingsWindow(config)
    try:
        window.show()
        app.processEvents()
        app.sendEvent(
            window,
            QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier),
        )
        app.processEvents()
        assert opened == []
        assert not window.isVisible(), "Enter should have reached OK and closed the window"
    finally:
        window.close()
        window.deleteLater()


def test_the_history_window_still_closes_on_enter(app):
    from refrain.ui.history_window import HistoryWindow

    window = HistoryWindow(None)
    try:
        window.show()
        app.processEvents()
        assert [
            b.text().replace("&", "") for b in window.findChildren(QPushButton) if b.isDefault()
        ] == ["Close"]
    finally:
        window.close()
        window.deleteLater()


def test_the_log_window_answers_enter_with_close(app):
    """Enter used to reach "Copy all", the first button in the row."""
    from PySide6.QtCore import QObject, Signal

    from refrain.ui.log_window import LogWindow

    class _Bridge(QObject):
        log_record = Signal(str, int)

    window = LogWindow(_Bridge())
    try:
        window.show()
        app.processEvents()
        assert [
            b.text().replace("&", "") for b in window.findChildren(QPushButton) if b.isDefault()
        ] == ["Close"]
        assert not [b for b in _loose_buttons(window) if b.autoDefault()]
    finally:
        window.close()
        window.deleteLater()


def test_the_lastfm_wait_dialog_opens_no_page_on_enter(app):
    """Its first button reopens the approval page; Enter must not."""
    from refrain.ui.settings_window import LastfmApprovalDialog

    opened: list[int] = []

    class _Client:
        def __getattr__(self, _name):
            return lambda *args, **kwargs: None

    dialog = LastfmApprovalDialog(_Client(), "token", lambda: opened.append(1))
    try:
        dialog.show()
        app.processEvents()
        assert [b for b in dialog.findChildren(QPushButton) if b.isDefault()] == []
        app.sendEvent(
            dialog,
            QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier),
        )
        app.processEvents()
        assert opened == []
    finally:
        dialog.close()
        dialog.deleteLater()
