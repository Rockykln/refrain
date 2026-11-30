"""Keep Enter on a dialog's own buttons instead of a button in the form."""

from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QPushButton


def only_dialog_buttons_take_enter(dialog: QDialog) -> None:
    """Take autoDefault off every button that is not a dialog action.

    Qt switches autoDefault on for every button in a dialog, so one that
    merely opens a page can become the default: it is then drawn in the
    accent colour and answers Enter instead of OK.
    """
    in_box: set[int] = set()
    for box in dialog.findChildren(QDialogButtonBox):
        in_box.update(id(button) for button in box.buttons())
    for button in dialog.findChildren(QPushButton):
        if id(button) not in in_box:
            button.setAutoDefault(False)
