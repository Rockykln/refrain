"""First-run welcome wizard: tray orientation, Discord and iTunes probes, Discord Application ID.

Shown while ``behavior.first_run_complete`` is False and no client_id is set."""

from __future__ import annotations

import contextlib
import json
import logging
import os
import socket
import urllib.error
import urllib.request
from pathlib import Path
from typing import cast

from PySide6.QtCore import (
    QT_TRANSLATE_NOOP,
    QCoreApplication,
    QEvent,
    QObject,
    Qt,
    QThread,
    QTimer,
    Signal,
)
from PySide6.QtGui import QIcon, QPalette
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from refrain import https_only
from refrain.cover_art import USER_AGENT
from refrain.discord_app import looks_like_application_id
from refrain.paths import assets_dir
from refrain.ui.cursors import apply_interactive_cursors
from refrain.ui.dialog_default import only_dialog_buttons_take_enter
from refrain.ui.restyle import repolish

log = logging.getLogger(__name__)

# Threads outliving the dialog that started them; see reject().
_detached_threads: set[QThread] = set()


_DISCORD_DEVELOPER_PORTAL = "https://discord.com/developers/applications"
_ITUNES_TEST_URL = "https://itunes.apple.com/search?term=test&entity=song&limit=1&country=us"
# The probe asks for a single song, and only reads the result count.
_MAX_PROBE_BYTES = 64 * 1024


class _DiagnosticsWorker(QObject):
    """Runs the two probes off the GUI thread.

    Emits ``finished(discord_ok, discord_msg, itunes_ok, itunes_msg)``.
    """

    finished = Signal(bool, str, bool, str)

    def run(self) -> None:
        log.info("First-run wizard: starting diagnostics")
        discord_ok, discord_template, discord_kw = _probe_discord_ipc()
        log.info(
            "First-run wizard: Discord IPC probe → ok=%s (%s)",
            discord_ok,
            discord_template.format(**discord_kw),
        )
        itunes_ok, itunes_template, itunes_kw = _probe_itunes()
        log.info(
            "First-run wizard: iTunes probe → ok=%s (%s)",
            itunes_ok,
            itunes_template.format(**itunes_kw),
        )
        discord_msg = QCoreApplication.translate("WelcomeDialog", discord_template).format(
            **discord_kw
        )
        itunes_msg = QCoreApplication.translate("WelcomeDialog", itunes_template).format(
            **itunes_kw
        )
        self.finished.emit(discord_ok, discord_msg, itunes_ok, itunes_msg)


# The probes hand their message back as a template and it is translated at
# the call site, so lupdate needs the literals here to find them. PySide6
# types QT_TRANSLATE_NOOP as returning object, hence the casts.
_IPC_FOUND: str = cast(str, QT_TRANSLATE_NOOP("WelcomeDialog", "Found Discord IPC at {path}"))
_IPC_MISSING: str = cast(
    str,
    QT_TRANSLATE_NOOP(
        "WelcomeDialog", "No Discord IPC socket found — start the Discord desktop app."
    ),
)
_ITUNES_OK: str = cast(str, QT_TRANSLATE_NOOP("WelcomeDialog", "iTunes Search API reachable."))
_ITUNES_ODD: str = cast(
    str, QT_TRANSLATE_NOOP("WelcomeDialog", "iTunes responded but the payload looked off.")
)
_ITUNES_UNREACHABLE: str = cast(
    str, QT_TRANSLATE_NOOP("WelcomeDialog", "iTunes Search unreachable: {reason}")
)
_ITUNES_FAILED: str = cast(str, QT_TRANSLATE_NOOP("WelcomeDialog", "iTunes probe failed: {error}"))


def _probe_discord_ipc() -> tuple[bool, str, dict]:
    """Try to reach a Discord IPC socket without using pypresence (avoids
    a half-open connection that would race with the daemon).

    Discord publishes its IPC socket under ``$XDG_RUNTIME_DIR`` on
    properly-configured Linux desktops. We also probe the Snap and
    Flatpak sandbox locations so users on those builds get a green
    diagnostic line — DiscordRPC._ensure_connected bridges those into
    ``$XDG_RUNTIME_DIR`` at connect time.

    Returns (ok, English message template, format kwargs) — the caller
    logs the template formatted as-is and translates it for display, so
    the log stays English regardless of the UI language.
    """
    candidate_roots: list[Path] = []
    xdg_runtime = os.environ.get("XDG_RUNTIME_DIR")
    if xdg_runtime:
        candidate_roots.append(Path(xdg_runtime))
        candidate_roots.append(Path(xdg_runtime) / "app" / "com.discordapp.Discord")
    # Flatpak (older / config-dir layout)
    candidate_roots.append(
        Path.home() / ".var" / "app" / "com.discordapp.Discord" / "config" / "discord"
    )
    # Snap
    candidate_roots.append(Path.home() / "snap" / "discord" / "current" / ".config" / "discord")
    # Legacy fallback — some early Flatpak'd Discord builds put the socket here.
    candidate_roots.append(Path.home() / ".cache")
    for candidate_root in candidate_roots:
        for n in range(10):
            path = candidate_root / f"discord-ipc-{n}"
            if path.exists():
                try:
                    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    s.settimeout(0.5)
                    s.connect(str(path))
                    s.close()
                    return True, _IPC_FOUND, {"path": path}
                except OSError as e:
                    log.debug("Discord IPC probe %s failed: %s", path, e)
    return False, _IPC_MISSING, {}


def _probe_itunes() -> tuple[bool, str, dict]:
    """Returns (ok, English message template, format kwargs) — see
    ``_probe_discord_ipc`` for why translation happens at the call site.
    """
    try:
        # Named like every other request Refrain makes, so Apple sees who asked.
        probe = urllib.request.Request(_ITUNES_TEST_URL, headers={"User-Agent": USER_AGENT})
        data = json.loads(https_only.fetch(probe, _MAX_PROBE_BYTES, 5))
        if isinstance(data, dict) and "resultCount" in data:
            return True, _ITUNES_OK, {}
        return False, _ITUNES_ODD, {}
    except urllib.error.URLError as e:
        return False, _ITUNES_UNREACHABLE, {"reason": e.reason}
    except Exception as e:
        return False, _ITUNES_FAILED, {"error": e}


class WelcomeDialog(QDialog):
    """First-run welcome wizard. Owns no daemon state — emits ``applied``
    when the user confirms a Discord client_id."""

    applied = Signal(str)  # client_id

    def _paint_diag_edge(self) -> None:
        """The card's border, mixed from the current palette.

        palette(mid) nearly vanishes on dark themes, so the colour is
        built here instead — which means it has to be rebuilt whenever
        the palette changes under an open wizard.
        """
        edge = self.palette().color(QPalette.ColorGroup.Active, QPalette.ColorRole.Text)
        self._diag_box.setStyleSheet(
            "QFrame#diagBox { background: palette(alternate-base); "
            f"border: 1px solid rgba({edge.red()}, {edge.green()}, {edge.blue()}, 70); "
            "border-radius: 8px; }"
        )

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.PaletteChange:
            self._paint_diag_edge()
            repolish(self)
        super().changeEvent(event)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(self.tr("Welcome"))
        # Compact-but-comfortable: tall enough for the two diagnostics
        # rows + intro + ID block without scrolling, narrow enough that
        # it doesn't feel like a settings window.
        #
        # A minimum plus an explicit resize, not a pinned size: the
        # diagnostics rows word-wrap and carry whatever the probes report.
        # The stretch below absorbs a normal failure message, but a very
        # verbose one — or the same text in a wordier locale — needs more
        # room than the box has, and Qt never grows an already-shown
        # window on its own; it clips the wrapped labels instead, with no
        # scrollbar to reach the rest. _grow_to_fit() adds the missing
        # height when that happens. The dialog still opens at exactly
        # 560x470 and stays there for everything that fits.
        self.setMinimumSize(560, 470)
        self.resize(560, 470)

        icon_path = assets_dir() / "icons" / "refrain.svg"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 18)
        layout.setSpacing(12)

        # Header — large icon + title block. Subtitle gets explicit
        # spacing from the title so they don't collide on Plasma's
        # tighter default line height.
        header = QHBoxLayout()
        header.setSpacing(14)
        if icon_path.exists():
            badge = QLabel()
            badge.setPixmap(QIcon(str(icon_path)).pixmap(56, 56))
            header.addWidget(badge, alignment=Qt.AlignmentFlag.AlignTop)
        title_block = QVBoxLayout()
        title_block.setSpacing(4)
        title = QLabel(self.tr("Welcome to Refrain"))
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        subtitle = QLabel(self.tr("Discord Rich Presence for Apple Music on Linux."))
        # palette(mid) renders almost-invisible on Plasma Breeze dark
        # themes — using palette(text) with a slight opacity reduction
        # via the alpha channel keeps the visual hierarchy without
        # making the line unreadable.
        subtitle.setStyleSheet("color: palette(text); font-size: 13px; font-style: italic;")
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        title_block.addStretch(1)
        header.addLayout(title_block, 1)
        layout.addLayout(header)

        # Intro: short one-liner about how to drive refrain after this.
        intro = QLabel(
            self.tr(
                "Lives in the tray. <b>Click</b> it to see its status; "
                "<b>right-click</b> for player controls."
            )
        )
        intro.setWordWrap(True)
        intro.setStyleSheet("color: palette(text); padding: 2px 0;")
        layout.addWidget(intro)

        # Diagnostics card. Two pre-built rows so it doesn't render as
        # an empty box while the probes are running.
        diag_box = QFrame()
        diag_box.setObjectName("diagBox")
        self._diag_box = diag_box
        self._paint_diag_edge()
        diag_layout = QVBoxLayout(diag_box)
        diag_layout.setContentsMargins(14, 10, 14, 10)
        diag_layout.setSpacing(6)
        diag_heading = QLabel(self.tr("Live diagnostics"))
        diag_heading.setStyleSheet("font-weight: 600; font-size: 12px;")
        diag_layout.addWidget(diag_heading)
        self._diag_discord = QLabel(self.tr("Discord — checking…"))
        self._diag_itunes = QLabel(self.tr("Cover-art lookup — checking…"))
        for lbl in (self._diag_discord, self._diag_itunes):
            lbl.setWordWrap(True)
            lbl.setStyleSheet("color: palette(text);")
            diag_layout.addWidget(lbl)
        layout.addWidget(diag_box)

        # Client-ID block.
        id_heading = QLabel(self.tr("Discord Application ID"))
        id_heading.setStyleSheet("font-weight: 600; padding-top: 6px;")
        layout.addWidget(id_heading)

        client_label = QLabel(
            self.tr(
                'Register a free app on the <a href="{url}">Discord Developer '
                "Portal</a> — the name you pick appears as "
                '"Listening to &lt;name&gt;" in your status.'
            ).format(url=_DISCORD_DEVELOPER_PORTAL)
        )
        client_label.setOpenExternalLinks(True)
        client_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
        )
        client_label.setWordWrap(True)
        # Default text color: palette(mid) is illegible on dark
        # Breeze. Italic + slightly smaller keeps the helper-text feel
        # without sacrificing readability.
        client_label.setStyleSheet("color: palette(text); font-size: 12px; font-style: italic;")
        layout.addWidget(client_label)

        self.client_id_edit = QLineEdit()
        self.client_id_edit.setPlaceholderText(self.tr("e.g. 1234567890123456789"))
        self.client_id_edit.setMinimumHeight(30)
        layout.addWidget(self.client_id_edit)

        layout.addStretch(1)

        # Footer row — skip quiet on the left, apply primary on the right.
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        # A tool button, like the quiet ones elsewhere: a flat push button
        # draws no frame under the mouse. It also keeps Enter on Apply,
        # because only a push button can take the default on its own.
        self._skip_btn = QToolButton()
        self._skip_btn.setText(self.tr("Skip for now"))
        self._skip_btn.setAutoRaise(True)
        self._skip_btn.clicked.connect(self._on_skip)
        buttons.addWidget(self._skip_btn)
        buttons.addStretch(1)
        self._apply_btn = QPushButton(self.tr("Apply"))
        self._apply_btn.setDefault(True)
        self._apply_btn.setMinimumWidth(110)
        self._apply_btn.setMinimumHeight(32)
        self._apply_btn.clicked.connect(self._on_apply)
        buttons.addWidget(self._apply_btn)
        layout.addLayout(buttons)

        self._diag_thread: QThread | None = None
        self._diag_worker: _DiagnosticsWorker | None = None

        # Every clickable child gets the pointing hand, in one place —
        # see refrain.ui.cursors.
        apply_interactive_cursors(self)
        only_dialog_buttons_take_enter(self)

    def start_diagnostics(self) -> None:
        """Kick off Discord + iTunes probes on a background thread."""
        self._diag_thread = QThread(self)
        self._diag_worker = _DiagnosticsWorker()
        self._diag_worker.moveToThread(self._diag_thread)
        self._diag_thread.started.connect(self._diag_worker.run)
        self._diag_worker.finished.connect(self._on_diag_finished)
        self._diag_thread.start()

    def _grow_to_fit(self) -> None:
        """Give the dialog the height its (now longer) content needs.

        The two diagnostics rows word-wrap and are filled at runtime with
        whatever the probes report. Qt never grows an already-shown window
        on its own — it squeezes the wrapped labels instead, so a long
        enough failure message loses its last lines. Realistic messages
        fit in the shipped 560x470; a very verbose one (or the same text
        in a wordier locale) does not, hence no setFixedSize.

        The deficit is measured on the labels themselves rather than from
        the layout: with a stretch item in the box, the layout's own
        heightForWidth keeps reporting "fits" while the labels are
        already being clipped.

        Height only, and never shrinking: the width is deliberate, and a
        dialog that jumped smaller when a probe succeeded would be worse
        than one that stays a little tall.
        """
        layout = self.layout()
        if layout is None:
            return
        # activate() alone is not enough — the nested diagnostics box
        # reflows a turn later — so this runs from a queued singleShot.
        layout.activate()

        deficit = 0
        for label in (self._diag_discord, self._diag_itunes):
            if not label.wordWrap() or label.width() <= 0:
                continue
            need = label.heightForWidth(label.width())
            if need > label.height():
                deficit += need - label.height()
        if deficit > 0:
            self.resize(self.width(), self.height() + deficit)

    def _on_diag_finished(self, d_ok: bool, d_msg: str, i_ok: bool, i_msg: str) -> None:
        d_mark = "✓" if d_ok else "!"
        i_mark = "✓" if i_ok else "!"
        self._diag_discord.setText(
            self.tr("{mark} <b>Discord:</b> {msg}").format(mark=d_mark, msg=d_msg)
        )
        self._diag_itunes.setText(
            self.tr("{mark} <b>Cover-art lookup:</b> {msg}").format(mark=i_mark, msg=i_msg)
        )
        # Let the wrapped labels settle into the layout first — the
        # diagnostics box only reflows on the next turns of the event
        # loop, and measuring before that reports a deficit the layout
        # was about to absorb by itself.
        QTimer.singleShot(0, self, self._grow_to_fit)
        if self._diag_thread is not None:
            self._diag_thread.quit()
            with contextlib.suppress(Exception):
                self._diag_thread.wait(1500)
            self._diag_thread = None
            self._diag_worker = None

    def _on_skip(self) -> None:
        self.applied.emit("")  # empty = no client_id, but mark first_run_complete anyway
        self.accept()

    def reject(self) -> None:
        # X / Escape behave the same as "Skip for now" — emit an empty
        # client_id so `first_run_complete=True` gets persisted and the
        # wizard doesn't re-appear on every launch. Throwing away an ID the
        # user has already typed needs the same confirmation that pressing
        # Apply on an empty field gets.
        if self.client_id_edit.text().strip() and not self._confirm_discarding_id():
            return
        if self._diag_thread is not None:
            thread = self._diag_thread
            self._diag_thread = None
            self._diag_worker = None
            # A thread whose C++ side is already gone raises on every call;
            # the window still has to close.
            with contextlib.suppress(Exception):
                thread.quit()
                if not thread.wait(500):
                    # The catalog probe waits up to five seconds on the
                    # network. Deleting a QThread that is still running
                    # aborts the process, so it is detached and left to
                    # finish on its own.
                    thread.setParent(None)
                    _detached_threads.add(thread)
                    thread.finished.connect(thread.deleteLater)
                    thread.destroyed.connect(lambda: _detached_threads.discard(thread))
        self.applied.emit("")
        super().reject()

    def _confirm_discarding_id(self) -> bool:
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setWindowTitle(self.tr("Discard the Application ID?"))
        msg.setText(
            self.tr(
                "You entered an Application ID but haven't applied it. "
                "Closing now starts Refrain without Discord status.\n\n"
                "Discard what you entered?"
            )
        )
        discard_btn = msg.addButton(self.tr("Discard"), QMessageBox.ButtonRole.AcceptRole)
        back_btn = msg.addButton(self.tr("Keep editing"), QMessageBox.ButtonRole.RejectRole)
        msg.setDefaultButton(back_btn)
        msg.exec()
        return msg.clickedButton() is discard_btn

    def _on_apply(self) -> None:
        client_id = self.client_id_edit.text().strip()
        # Empty Apply is suspiciously close to a misclick — confirm before
        # silently saving "no Discord". The user can also explicitly skip
        # via the Skip button if they really meant it.
        if not client_id:
            # Built by hand rather than QMessageBox.question: the stock
            # Yes/No come from the platform theme's own catalogs, which
            # follow the process locale and not `advanced.language`, so an
            # English wizard could show "Ja" / "Nein". Naming
            # the action beats "Yes" anyway.
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Question)
            msg.setWindowTitle(self.tr("Skip Discord setup?"))
            msg.setText(
                self.tr(
                    "No Application ID entered. Refrain will start without "
                    "Discord status (you can paste the ID later in "
                    "Settings → General).\n\nContinue without Discord status?"
                )
            )
            skip_btn = msg.addButton(
                self.tr("Continue without Discord"), QMessageBox.ButtonRole.AcceptRole
            )
            back_btn = msg.addButton(self.tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
            msg.setDefaultButton(back_btn)
            msg.exec()
            if msg.clickedButton() is not skip_btn:
                return
        if client_id and not looks_like_application_id(client_id):
            QMessageBox.warning(
                self,
                self.tr("Invalid Application ID"),
                self.tr(
                    "The Discord Application ID is a numeric snowflake (17–20 digits). "
                    "Double-check the value you copied from the Developer Portal."
                ),
            )
            return
        log.info("Welcome wizard: applying client_id (%d chars)", len(client_id))
        self.applied.emit(client_id)
        self.accept()
