"""Status window: what is playing, whether Discord and Last.fm show it, and what to do if not."""

from __future__ import annotations

import contextlib
import json
import logging
import time
import unicodedata
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import (
    QByteArray,
    QCoreApplication,
    QEvent,
    QLocale,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QIcon,
    QPainter,
    QPainterPath,
    QPalette,
    QPixmap,
)
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from refrain import __version__, dev_metrics
from refrain.browser import names_its_page
from refrain.cover_art import display_title, image_path_for_url
from refrain.history import PAUSE_SHOWN_AFTER_S, HistoryEntry, HistorySnapshot
from refrain.paths import assets_dir, state_dir, write_private
from refrain.service_status import DiscordStatus, LastfmStatus, StatusSnapshot
from refrain.sources.base import PlaybackStatus, TrackInfo
from refrain.ui import clock, icons
from refrain.ui.cursors import apply_interactive_cursors
from refrain.ui.dialog_default import only_dialog_buttons_take_enter
from refrain.ui.external_link import confirm_and_open
from refrain.ui.history_window import (
    _ElidedLabel,
    _muted,
    _read_scaled,
    _same_song,
    _set_color,
    song_link,
)
from refrain.ui.legal_dialog import GITHUB_URL
from refrain.ui.restyle import repolish
from refrain.ui.tooltips import keep_on_text, keep_on_window, show_on_window

log = logging.getLogger(__name__)

_COVER_PX = 80
_COVER_RADIUS = 8
# The list shows as many songs as the window has room for, never more, and
# never enough to need a scrollbar. Both are guesses until a row exists.
_ROW_GUESS_PX = 26
_RECENT_GUESS = 5

# (light theme, dark theme)
_TONES = {
    "ok": ("#1e8a4c", "#4cc27a"),
    "warn": ("#9a6700", "#e8b800"),
    "bad": ("#b3261e", "#ff7777"),
}

_DISCORD_TONE = {
    DiscordStatus.STARTING: "off",
    DiscordStatus.NOT_SET_UP: "warn",
    DiscordStatus.NO_CLIENT: "warn",
    DiscordStatus.REJECTED: "bad",
    DiscordStatus.NOT_LOGGED_IN: "warn",
    DiscordStatus.ERROR: "warn",
    DiscordStatus.READY: "ok",
    DiscordStatus.SHOWING: "ok",
    DiscordStatus.SHOWING_MINIMAL: "ok",
    DiscordStatus.PAUSED: "ok",
    DiscordStatus.PRIVACY_OFF: "off",
}

_LASTFM_TONE = {
    LastfmStatus.OFF: "off",
    LastfmStatus.CONNECTED_OFF: "off",
    LastfmStatus.NOT_CONNECTED: "warn",
    LastfmStatus.SCROBBLING: "ok",
    LastfmStatus.WAITING: "warn",
    LastfmStatus.EXPIRED: "bad",
    LastfmStatus.PAUSED: "off",
}


def geometry_path():
    return state_dir() / "status-window.json"


def _tone_color(tone: str, palette: QPalette) -> QColor:
    if tone == "off":
        return _muted(palette)
    dark = palette.color(QPalette.ColorGroup.Active, QPalette.ColorRole.Window).lightness() < 128
    return QColor(_TONES[tone][dark])


def _rounded(image, px: int, radius: float, dpr: float) -> QPixmap:
    size = round(px * dpr)
    scaled = QPixmap.fromImage(image).scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), radius * dpr, radius * dpr)
    p.setClipPath(path)
    p.drawPixmap((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
    p.end()
    out.setDevicePixelRatio(dpr)
    return out


def _clock(ms: int) -> str:
    seconds = max(0, ms) // 1000
    return f"{seconds // 60}:{seconds % 60:02d}"


def _placeholder(px: int, dpr: float) -> QPixmap:
    size = round(px * dpr)
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    icon = QIcon(str(assets_dir() / "icons" / "refrain.svg"))
    glyph = round(size * 0.8)
    icon.paint(p, (size - glyph) // 2, (size - glyph) // 2, glyph, glyph)
    p.end()
    out.setDevicePixelRatio(dpr)
    return out


def starts_rtl(text: str) -> bool:
    """Does the first letter with a direction of its own read right to left?

    The same first-strong rule Qt uses to lay a label out. Scrolling paints
    the text by hand, which skips that, so it has to be asked here.
    """
    for ch in text:
        direction = unicodedata.bidirectional(ch)
        if direction in ("R", "AL"):
            return True
        if direction == "L":
            return False
    return False


class _Line(_ElidedLabel):
    """A song line that scrolls its full text twice when it does not fit."""

    _PAUSE_MS = 1200
    _END_MS = 2000
    _BETWEEN_MS = 3000
    _FRAME_MS = 16
    _SPEED_PX_S = 30.0
    _PASSES = 2

    def __init__(self, text: str, parent: QWidget | None = None, *, on_change: bool = True) -> None:
        super().__init__(text, parent)
        self.setProperty("refrainScrolls", True)
        # A list of rows must not all start moving at once: those scroll on hover.
        self._scroll_on_change = on_change
        self._offset = 0.0
        self._pass = 0
        self._passes = self._PASSES
        self._at_end = False
        self._hold_until = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(self._FRAME_MS)
        self._timer.timeout.connect(self._step)

    def setText(self, text: str) -> None:
        self._full = text
        QLabel.setText(self, text)
        self._elide()
        self.updateGeometry()
        if self._scroll_on_change:
            self.restart_scroll()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._scroll_on_change:
            self.restart_scroll()

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        # Asked for by the mouse: one pass is enough.
        self.restart_scroll(passes=1)

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._timer.stop()

    def restart_scroll(self, passes: int | None = None) -> None:
        self._timer.stop()
        self._offset = 0.0
        self._pass = 0
        self._passes = self._PASSES if passes is None else passes
        self._at_end = False
        self._hold_until = time.monotonic() + self._PAUSE_MS / 1000
        if self._overflow() > 0:
            self._timer.start()
        self.update()

    def _overflow(self) -> float:
        return self.fontMetrics().horizontalAdvance(self._full) - self.contentsRect().width()

    def _step(self) -> None:
        now = time.monotonic()
        if now < self._hold_until:
            return
        over = self._overflow()
        if over <= 0 or not self.isVisible():
            self._timer.stop()
            self._offset = 0.0
            self.update()
            return
        self._offset += self._SPEED_PX_S * self._FRAME_MS / 1000
        if self._offset >= over:
            self._offset = over
            if not self._at_end:
                # Let the end stand still long enough to be read.
                self._at_end = True
                self._hold_until = now + self._END_MS / 1000
                self.update()
                return
            self._at_end = False
            self._pass += 1
            self._offset = 0.0
            if self._pass >= self._passes:
                self._timer.stop()  # from here on the line stays elided
            else:
                # Back at the start, and long enough to read it before it moves.
                self._hold_until = now + self._BETWEEN_MS / 1000
        self.update()

    def paintEvent(self, event) -> None:
        if not self._timer.isActive():
            super().paintEvent(event)
            return
        painter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.setFont(self.font())
        rect = self.contentsRect().adjusted(-round(self._offset), 0, round(self._offset), 0)
        align = self.alignment()
        if starts_rtl(self._full):
            # Right to left reads from the other end, so it has to uncover
            # the other end first.
            align = (align & ~Qt.AlignmentFlag.AlignLeft) | Qt.AlignmentFlag.AlignRight
        painter.drawText(rect, int(align), self._full)
        painter.end()


class _Dot(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(10, 10)
        self.color = QColor()

    def set_color(self, color: QColor) -> None:
        self.color = QColor(color)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self.color)
        p.drawEllipse(QRectF(1, 1, 8, 8))
        p.end()


class _ServiceRow:
    """Name, coloured dot, plain-English state and at most one action."""

    def __init__(self, grid: QGridLayout, row: int, name: str) -> None:
        self.name = QLabel(name)
        bold = QFont(self.name.font())
        bold.setBold(True)
        self.name.setFont(bold)
        self.dot = _Dot()
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        keep_on_text(self.text)
        # A tool button like the others: a flat push button draws no frame
        # under the mouse, and this one is flat whenever the service is off.
        self.button = QToolButton()
        self.button.setVisible(False)
        self.action = ""
        grid.addWidget(self.name, row, 0, Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(self.dot, row, 1, Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(self.text, row, 2)
        grid.addWidget(self.button, row, 3, Qt.AlignmentFlag.AlignVCenter)

    def show(self, text: str, tone: str, palette: QPalette, button: str, action: str) -> None:
        self.text.setText(text)
        self.tone = tone
        self.dot.set_color(_tone_color(tone, palette))
        if tone == "off":
            _set_color(self.text, _muted(palette))
        else:
            # No colour of its own: the line then dims with the rest of the
            # window instead of keeping whichever group was current when it
            # was last refreshed.
            self.text.setPalette(QPalette())
        self.action = action
        self.button.setText(button)
        # An option most people never use gets a quiet button, not a call to action.
        self.button.setAutoRaise(tone == "off")
        self.button.setVisible(bool(button))


# How long the mouse rests on a song before its title scrolls; config.toml can
# change it, and 0 turns it off.
_hover_ms = 1500


def set_hover_delay(ms: int) -> None:
    global _hover_ms
    _hover_ms = max(0, ms)


class _RecentRow(QWidget):
    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self._underline(True)
        if _hover_ms:
            self._hover.start(_hover_ms)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        # Keyboard focus keeps the underline: the mouse leaving a row the
        # user tabbed to must not make it look like a plain line again.
        self._underline(self.hasFocus())
        self._hover.stop()

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        self._underline(True)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self._underline(self.underMouse())

    def _underline(self, on: bool) -> None:
        # Shows the row is a link, the way a browser does, without cluttering the list.
        font = QFont(self.title.font())
        font.setUnderline(on)
        self.title.setFont(font)

    def __init__(self, entry: HistoryEntry, when: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.entry = entry
        self.link = song_link(entry)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 5, 0, 5)
        row.setSpacing(8)
        muted = _muted(self.palette())
        self.title = _Line(
            " · ".join(p for p in (display_title(entry.title), entry.artist) if p),
            on_change=False,
        )
        self.title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        row.addWidget(self.title, 1)
        if entry.scrobbled:
            check = QLabel("✓")
            check.setToolTip(QCoreApplication.translate("StatusWindow", "Scrobbled to Last.fm"))
            keep_on_window(check)
            _set_color(check, muted)
            row.addWidget(check)
        self.when = QLabel(when)
        _set_color(self.when, muted)
        row.addWidget(self.when)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(QCoreApplication.translate("StatusWindow", "Open in Apple Music"))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(
            " — ".join(p for p in (display_title(entry.title), entry.artist) if p)
        )
        self.setAccessibleDescription(
            QCoreApplication.translate("StatusWindow", "Open in Apple Music")
        )
        self._hover = QTimer(self)
        self._hover.setSingleShot(True)
        self._hover.setInterval(_hover_ms)
        self._hover.timeout.connect(lambda: self.title.restart_scroll(passes=1))

    def event(self, event) -> bool:
        # The list is rebuilt under the mouse whenever the history changes.
        if event.type() == QEvent.Type.ToolTip:
            show_on_window(self, event)
            return True
        return super().event(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._open()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self._open()
            event.accept()
            return
        super().keyPressEvent(event)

    def _open(self) -> None:
        confirm_and_open(
            self.window(), self.link, self.entry.player if self.entry.source == "mpris" else ""
        )


def _separator() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setFrameShadow(QFrame.Shadow.Sunken)
    return line


class StatusWindow(QDialog):
    """Answers "is everything working, and if not, what do I do?" at a glance."""

    settingsRequested = Signal(str)  # "" | "discord" | "lastfm"
    historyRequested = Signal()
    updateRequested = Signal()
    sharingToggled = Signal(bool)  # True = pause sharing
    visibilityChanged = Signal(bool)
    playPauseRequested = Signal()
    nextRequested = Signal()
    previousRequested = Signal()
    overlayRequested = Signal()

    def __init__(self, locale: QLocale | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(self.tr("Status"))
        self.setModal(False)
        self.setMinimumWidth(440)
        self.resize(520, 520)
        icon_path = assets_dir() / "icons" / "refrain.svg"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        self._locale = locale if locale is not None else QLocale()
        self._track = TrackInfo.empty()
        # When this song first read as paused, so a track change passing
        # through that state doesn't flash "Paused" on the source line.
        self._paused_since: float | None = None
        self._paused_key = ""
        self._pause_label = QTimer(self)
        self._pause_label.setSingleShot(True)
        self._pause_label.timeout.connect(self._refresh_song)
        self._history = HistorySnapshot()
        self._status = StatusSnapshot()
        self._welcome = False
        self._crash_report: Path | None = None
        self._sharing_paused = False
        self._progress_estimated = False
        self._update_version = ""
        self._cover_url = ""
        self._cover_source = ""
        self._cover_file = ""
        # Measured from the window itself once it has rows; guesses until then.
        self._row_px = 0

        self._recount = QTimer(self)
        self._recount.setSingleShot(True)
        self._recount.setInterval(0)
        self._recount.timeout.connect(self._recount_rows)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 10)
        layout.setSpacing(10)

        self.banner = QLabel()
        self.banner.setWordWrap(True)
        self.banner.setTextFormat(Qt.TextFormat.RichText)
        self.banner.setObjectName("banner")
        # Or the link to the crash report needs a mouse.
        self.banner.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
        )
        self.banner.setVisible(False)
        self.banner.linkActivated.connect(self._on_banner_link)
        layout.addWidget(self.banner)

        song = QHBoxLayout()
        song.setSpacing(12)
        self.cover = QLabel()
        self.cover.setFixedSize(_COVER_PX, _COVER_PX)
        song.addWidget(self.cover, 0, Qt.AlignmentFlag.AlignTop)
        text = QVBoxLayout()
        text.setSpacing(2)
        self.title = _Line("")
        title_font = QFont(self.title.font())
        title_font.setBold(True)
        title_font.setPointSizeF(title_font.pointSizeF() * 1.2)
        self.title.setFont(title_font)
        self.artist = _Line("")
        self.source = _Line("")
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        for label in (self.title, self.artist, self.source):
            label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            text.addWidget(label)
        self.elapsed = QLabel()
        self.elapsed.setVisible(False)
        keep_on_text(self.elapsed)
        text.addWidget(self.elapsed)
        text.addWidget(self.hint)
        text.addStretch(1)
        song.addLayout(text, 1)
        layout.addLayout(song)

        controls = QHBoxLayout()
        controls.setSpacing(0)
        self.previous_btn = QToolButton()
        self.previous_btn.setToolTip(self.tr("Previous song"))
        self.previous_btn.clicked.connect(self.previousRequested.emit)
        self.play_btn = QToolButton()
        self.play_btn.setToolTip(self.tr("Play or pause"))
        self.play_btn.clicked.connect(self.playPauseRequested.emit)
        self.next_btn = QToolButton()
        self.next_btn.setToolTip(self.tr("Next song"))
        self.next_btn.clicked.connect(self.nextRequested.emit)
        self.controls = (self.previous_btn, self.play_btn, self.next_btn)
        for button in self.controls:
            button.setAutoRaise(True)
            button.setIconSize(QSize(20, 20))
            button.setFixedSize(30, 28)
            controls.addWidget(button)
        controls.addStretch(1)
        self.overlay_btn = QToolButton()
        self.overlay_btn.setToolTip(self.tr("Switch to a small window with just the controls"))
        self.overlay_btn.setAutoRaise(True)
        self.overlay_btn.setIconSize(QSize(20, 20))
        self.overlay_btn.setFixedSize(30, 28)
        self.overlay_btn.clicked.connect(self.overlayRequested.emit)
        controls.addWidget(self.overlay_btn)
        layout.addLayout(controls)

        layout.addWidget(_separator())
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(2, 1)
        self.discord = _ServiceRow(grid, 0, "Discord")
        self.lastfm = _ServiceRow(grid, 1, "Last.fm")
        self.discord.button.clicked.connect(lambda: self._act(self.discord.action))
        self.lastfm.button.clicked.connect(lambda: self._act(self.lastfm.action))
        layout.addLayout(grid)

        self.update_row = QWidget()
        update_line = QHBoxLayout(self.update_row)
        update_line.setContentsMargins(0, 0, 0, 0)
        self.update_text = QLabel()
        self.update_text.setWordWrap(True)
        update_line.addWidget(self.update_text, 1)
        self.update_btn = QPushButton(self.tr("Update…"))
        self.update_btn.clicked.connect(self.updateRequested.emit)
        update_line.addWidget(self.update_btn)
        self.update_row.setVisible(False)
        layout.addWidget(self.update_row)

        self.recent_box = QWidget()
        recent = QVBoxLayout(self.recent_box)
        recent.setContentsMargins(0, 0, 0, 0)
        recent.setSpacing(2)
        self._recent_line = _separator()
        recent.addWidget(self._recent_line)
        head = QHBoxLayout()
        self._recent_head = head
        heading = QLabel(self.tr("Recently played"))
        heading.setFont(self.discord.name.font())
        head.addWidget(heading)
        head.addStretch(1)
        # A tool button, like the GitHub mark below: a flat push button
        # draws no frame under the mouse, so it was the odd one out.
        self.show_all = QToolButton()
        self.show_all.setText(self.tr("Show all"))
        self.show_all.setAutoRaise(True)
        self.show_all.clicked.connect(self.historyRequested.emit)
        head.addWidget(self.show_all)
        recent.addLayout(head)
        self.recent_rows = QVBoxLayout()
        self.recent_rows.setSpacing(0)
        recent.addLayout(self.recent_rows)
        self.recent_empty = QLabel(self.tr("Songs you play show up here."))
        recent.addWidget(self.recent_empty)
        self.recent_off = QToolButton()
        self.recent_off.setText(self.tr("Turn on Recently played"))
        self.recent_off.setAutoRaise(True)
        self.recent_off.clicked.connect(lambda: self.settingsRequested.emit("history"))
        recent.addWidget(self.recent_off, 0, Qt.AlignmentFlag.AlignLeft)
        # Room the songs don't fill stays below them instead of spreading them out.
        recent.addStretch(1)
        # The list must never hold the window open: it takes the space that is
        # left and gives it back when the window shrinks.
        self.recent_box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        self.recent_box.setMinimumHeight(0)
        # The song above the list grows once a track with cover and controls
        # shows up, without the window changing size.
        self.recent_box.installEventFilter(self)
        layout.addWidget(self.recent_box, 1)

        layout.addWidget(_separator())
        buttons = QHBoxLayout()
        self.sharing_btn = QPushButton()
        self.sharing_btn.clicked.connect(lambda: self.sharingToggled.emit(not self._sharing_paused))
        buttons.addWidget(self.sharing_btn)
        buttons.addStretch(1)
        self.settings_btn = QPushButton(self.tr("Settings…"))
        self.settings_btn.clicked.connect(lambda: self.settingsRequested.emit(""))
        buttons.addWidget(self.settings_btn)
        layout.addLayout(buttons)
        version_row = QHBoxLayout()
        version_row.setContentsMargins(0, 0, 0, 0)
        version_row.addStretch(1)
        self.version = QLabel(f"v{__version__}")
        version_row.addWidget(self.version)
        self.github_btn = QToolButton()
        self.github_btn.setIconSize(QSize(16, 16))
        self.github_btn.setAutoRaise(True)
        self.github_btn.setToolTip(self.tr("View Refrain on GitHub"))
        self.github_btn.clicked.connect(lambda: confirm_and_open(self, GITHUB_URL))
        self._apply_github_icon()
        version_row.addWidget(self.github_btn)
        layout.addLayout(version_row)

        only_dialog_buttons_take_enter(self)
        # Nor should the first button open with a focus frame, as if chosen:
        # the window holds the focus until Tab moves it.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFocus()
        self._apply_themed_icons()
        self._restore_geometry()
        self._refresh()
        apply_interactive_cursors(self)

    # public

    def set_track(self, track: TrackInfo) -> None:
        self._track = track
        self._refresh_song()
        self._refresh_services()

    def set_progress(self, position_ms: int, duration_ms: int) -> None:
        """The player's own clock, when Refrain trusts it — otherwise nothing."""
        if duration_ms <= 0 or position_ms < 0:
            self.elapsed.setVisible(False)
            return
        mark = "~" if self._progress_estimated else ""
        self.elapsed.setText(f"{mark}{_clock(position_ms)} / {_clock(duration_ms)}")
        self.elapsed.setToolTip(
            self.tr("Estimated from where the song was before Refrain restarted")
            if self._progress_estimated
            else ""
        )
        _set_color(self.elapsed, _muted(self.palette()))
        self.elapsed.setVisible(self._track.has_track)

    def set_progress_estimated(self, estimated: bool) -> None:
        """The next times given to `set_progress` are estimates; they get a ~."""
        self._progress_estimated = estimated

    def set_playback(self, status: PlaybackStatus) -> None:
        if status != self._track.status:
            self._track = replace(self._track, status=status)
            self._refresh_song()

    def set_history(self, snapshot: HistorySnapshot) -> None:
        self._history = snapshot
        self._refresh_song()
        self._refresh_recent()

    def set_status(self, status: StatusSnapshot) -> None:
        self._status = status
        self._refresh_services()

    def set_sharing_paused(self, paused: bool) -> None:
        self._sharing_paused = paused
        self._refresh_sharing()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.visibilityChanged.emit(True)

    def _apply_themed_icons(self) -> None:
        """(Re)fetch the theme icons that no other refresh touches.

        A symbolic glyph is painted in the palette's text colour, so a
        light/dark switch has to fetch it again.
        """
        self.previous_btn.setIcon(icons.themed_icon("media-skip-backward"))
        self.next_btn.setIcon(icons.themed_icon("media-skip-forward"))
        self.settings_btn.setIcon(icons.themed_icon("configure"))
        self.overlay_btn.setIcon(icons.themed_icon("window-minimize-pip"))

    def _apply_github_icon(self) -> None:
        from refrain.ui.settings_window import themed_svg_icon

        svg = (assets_dir() / "icons" / "github-mark.svg").read_bytes()
        color = self.palette().color(QPalette.ColorGroup.Active, QPalette.ColorRole.Text)
        self.github_btn.setIcon(themed_svg_icon(svg, color, 16, max(2.0, self.devicePixelRatioF())))

    def set_update_available(self, version: str) -> None:
        self._update_version = version
        self._refresh_update()

    def set_crash_report(self, path: Path | None) -> None:
        """A notification is easy to miss, so the window says it too."""
        self._crash_report = path
        self._refresh_banner()

    def _on_banner_link(self, href: str) -> None:
        if href == "crash" and self._crash_report is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._crash_report)))
            self._crash_report = None
            self._refresh_banner()

    def set_welcome(self, on: bool) -> None:
        """After the first-run wizard: say it's done, not just list states."""
        self._welcome = on
        self._refresh_banner()

    def present(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    # refresh

    def _refresh(self) -> None:
        self._refresh_song()
        self._refresh_services()
        self._refresh_recent()
        self._refresh_sharing()
        self._refresh_update()

    def _refresh_song(self) -> None:
        muted = _muted(self.palette())
        for label in (self.artist, self.source, self.hint):
            _set_color(label, muted)
        track = self._track
        dpr = self._cover_dpr()
        if not track.has_track:
            self.title.setText(self.tr("Nothing playing"))
            self.artist.setText("")
            self.source.setText("")
            self.artist.setVisible(False)
            self.source.setVisible(False)
            if track.player and names_its_page(track.player):
                self.hint.setText(
                    self.tr(
                        "{player} is playing, but didn't say which page. Refrain recognises "
                        "Apple Music by the page address, and a private window never sends one. "
                        "Otherwise, check that the Apple Music tab is the one playing."
                    ).format(player=track.player)
                )
            elif track.player:
                # A browser is playing but MPRIS gave no URL to recognise
                # Apple Music by — Chromium outside KDE, typically.
                self.hint.setText(
                    self.tr(
                        "{player} is playing, but doesn't say which page. Install Plasma "
                        "Browser Integration (package plasma-browser-integration plus the "
                        'browser extension "Plasma Integration") or use Firefox.'
                    ).format(player=track.player)
                )
            else:
                self.hint.setText(
                    self.tr(
                        "Start a song in Apple Music in your browser, or on your phone over Bluetooth."
                    )
                )
            self.hint.setVisible(True)
            self.cover.setPixmap(_placeholder(_COVER_PX, dpr))
            self._cover_url = ""
            self.elapsed.setVisible(False)
            self._refresh_controls()
            return
        self.hint.setVisible(False)
        self.title.setText(display_title(track.title))
        self.artist.setText(" — ".join(p for p in (track.artist, display_title(track.album)) if p))
        self.artist.setVisible(bool(track.artist or track.album))
        if track.source == "bluetooth":
            source = self.tr("Bluetooth")
        else:
            source = self.tr("Apple Music Web")
        if track.player:
            source = f"{source} · {track.player}"
        if track.status != PlaybackStatus.PAUSED:
            self._paused_since = None
        elif self._pause_has_lasted(track):
            source = self.tr("Paused · {source}").format(source=source)
        self.source.setText(source)
        self.source.setVisible(True)
        self._refresh_controls()
        self._show_cover(dpr)

    def _pause_has_lasted(self, track: TrackInfo) -> bool:
        """Whether this song has read as paused long enough to say so.

        The same wait the history uses: a player reports "paused" for a
        poll or two between songs, and the label would flicker on every
        track change. Nothing else brings the window back once the wait
        is over, so it asks to be refreshed itself.
        """
        key = track.content_key()
        if key != self._paused_key:
            self._paused_key, self._paused_since = key, time.monotonic()
        elif self._paused_since is None:
            self._paused_since = time.monotonic()
        left = dev_metrics.grace(PAUSE_SHOWN_AFTER_S) - (time.monotonic() - self._paused_since)
        if left > 0:
            self._pause_label.start(int(left * 1000) + 50)
            return False
        return True

    def _cover_dpr(self) -> float:
        """The ratio to decode for.

        Not `devicePixelRatioF`: a window the compositor has not mapped
        yet reports 1.0 whatever its screen does, and a cover decoded at
        1.0 stays soft on a scaled screen. The screen knows from the start.
        """
        screen = self.screen()
        return screen.devicePixelRatio() if screen is not None else self.devicePixelRatioF()

    def set_cover(self, url: str, local_path: str = "") -> None:
        self._cover_source = url
        self._cover_file = local_path
        self._show_cover(self._cover_dpr())

    def _refresh_controls(self) -> None:
        playing = self._track.status == PlaybackStatus.PLAYING
        self.play_btn.setIcon(
            icons.themed_icon("media-playback-pause" if playing else "media-playback-start")
        )
        for button in self.controls:
            button.setEnabled(self._track.has_track)

    def _show_cover(self, dpr: float) -> None:
        url = self._cover_source
        entries = self._history.entries
        if (
            not url
            and self._history.now_playing
            and entries
            and entries[0].title == self._track.title
        ):
            url = entries[0].cover_url
        if url and url == self._cover_url:
            return
        pixmap = None
        if url:
            # The cache first, then the file the fetcher is holding: a song
            # only reaches the cache once the history keeps it, and the
            # history can be off.
            paths = [image_path_for_url(url)]
            if self._cover_file:
                paths.append(Path(self._cover_file))
            for path in paths:
                with contextlib.suppress(OSError):
                    if path.exists() and path.stat().st_size > 0:
                        image = _read_scaled(str(path), round(_COVER_PX * dpr))
                        if not image.isNull():
                            pixmap = _rounded(image, _COVER_PX, _COVER_RADIUS, dpr)
                            break
        if pixmap is None:
            pixmap = _placeholder(_COVER_PX, dpr)
            url = ""
        self._cover_url = url
        self.cover.setPixmap(pixmap)

    def _refresh_services(self) -> None:
        palette = self.palette()
        s = self._status
        d = s.discord
        button, action = "", ""
        if d is DiscordStatus.NOT_SET_UP:
            text = self.tr("Not set up yet")
            button, action = self.tr("Set up…"), "discord"
        elif d is DiscordStatus.NO_CLIENT:
            text = self.tr("The Discord app isn't running")
        elif d is DiscordStatus.REJECTED:
            text = self.tr("Application ID rejected")
            button, action = self.tr("Fix…"), "discord"
        elif d is DiscordStatus.NOT_LOGGED_IN:
            text = self.tr(
                "Discord is open but not logged in. Log in to Discord to show your status."
            )
        elif d is DiscordStatus.ERROR:
            text = self.tr("Discord isn't answering right now")
        elif d is DiscordStatus.READY:
            text = self.tr("Ready — waiting for music")
        elif d is DiscordStatus.SHOWING:
            text = self.tr("Visible on your profile")
        elif d is DiscordStatus.SHOWING_MINIMAL:
            text = self.tr("Showing “Listening to music”")
        elif d is DiscordStatus.PAUSED:
            text = self.tr("Showing the song as paused")
        elif d is DiscordStatus.PRIVACY_OFF:
            text = self.tr("Hidden — sharing is off")
        else:
            text = self.tr("Checking…")
        self.discord.show(text, _DISCORD_TONE[d], palette, button, action)
        self.discord.text.setToolTip(s.discord_detail)

        f = s.lastfm
        button, action = "", ""
        if f is LastfmStatus.OFF:
            text = self.tr("Off")
            button, action = self.tr("Set up…"), "lastfm"
        elif f is LastfmStatus.CONNECTED_OFF:
            text = self.tr("Connected, but scrobbling is off")
            button, action = self.tr("Open Last.fm settings…"), "lastfm"
        elif f is LastfmStatus.NOT_CONNECTED:
            text = self.tr("Not connected yet")
            button, action = self.tr("Set up…"), "lastfm"
        elif f is LastfmStatus.WAITING:
            count = int(s.lastfm_detail) if s.lastfm_detail.isdigit() else 0
            text = self.tr("%n scrobble(s) waiting to be sent", "", count)
        elif f is LastfmStatus.EXPIRED:
            text = self.tr("Sign-in expired")
            button, action = self.tr("Reconnect…"), "lastfm"
        elif f is LastfmStatus.PAUSED:
            text = self.tr("Paused — sharing is off")
        elif s.lastfm_detail:
            text = self.tr("Scrobbling as {user}").format(user=s.lastfm_detail)
        else:
            text = self.tr("Scrobbling")
        self.lastfm.show(text, _LASTFM_TONE[f], palette, button, action)
        self._refresh_banner()

    def _refresh_banner(self) -> None:
        if self._crash_report is not None:
            self.banner.setText(
                "<b>{}</b><br>{}".format(
                    self.tr("Refrain closed unexpectedly last time."),
                    self.tr('The report is in <a href="crash">{path}</a>.').format(
                        path=self._crash_report.name
                    ),
                )
            )
            warn = _tone_color("warn", self.palette())
            self.banner.setStyleSheet(
                f"QLabel#banner {{ border: 1px solid {warn.name()}; border-radius: 6px;"
                " padding: 8px 10px; }"
            )
            self.banner.setVisible(True)
            return
        on = self._welcome and self._status.discord is not DiscordStatus.NOT_SET_UP
        if on:
            self.banner.setText(
                "<b>{}</b><br>{}".format(
                    self.tr("You're all set."),
                    self.tr(
                        "Play a song in Apple Music — it shows up in Discord within a few seconds."
                    ),
                )
            )
            ok = _tone_color("ok", self.palette())
            self.banner.setStyleSheet(
                f"QLabel#banner {{ border: 1px solid {ok.name()}; border-radius: 6px;"
                " padding: 8px 10px; }"
            )
        self.banner.setVisible(on)

    def _fits(self) -> int:
        """How many songs fit in the space the list actually has right now."""
        if not self._row_px:
            return _RECENT_GUESS
        box_layout = self.recent_box.layout()
        spacing = box_layout.spacing() if box_layout is not None else 0
        head = self._recent_line.sizeHint().height() + self._recent_head.sizeHint().height()
        room = self.recent_box.height() - head - 2 * spacing
        if room <= 0:
            return 0
        return int(room // self._row_px)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        # After the layout has settled: only then is the list's own height real.
        self._recount.start()

    def eventFilter(self, watched, event) -> bool:
        if watched is self.recent_box and event.type() == QEvent.Type.Resize:
            self._recount.start()
        return super().eventFilter(watched, event)

    def _recount_rows(self) -> None:
        if self._fits() != self.recent_rows.count():
            self._refresh_recent()

    def _refresh_recent(self) -> None:
        snap = self._history
        # Every row is rebuilt on a track change; put the keyboard back
        # on the same song.
        focused = self.focusWidget()
        keep = _same_song(focused.entry) if isinstance(focused, _RecentRow) else None
        # An off history leaves the window bare; say so instead of hiding the box.
        self.recent_off.setVisible(not snap.enabled)
        while self.recent_rows.count():
            item = self.recent_rows.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                # Out of the tree now, freed later — the same two steps the
                # history window takes: deleteLater alone leaves the old rows
                # as children until the event loop runs, and this runs on
                # every track change.
                widget.setParent(None)
                widget.deleteLater()
        available = list(snap.entries[1:] if snap.now_playing else snap.entries)
        entries = available[: self._fits()]
        for entry in entries:
            row = _RecentRow(entry, clock.when(self._locale, entry.started_at))
            self.recent_rows.addWidget(row)
            if keep is not None and _same_song(row.entry) == keep:
                row.setFocus(Qt.FocusReason.OtherFocusReason)
        # Qt walks a window in the order its widgets were built, and these
        # are rebuilt last, so without this Tab reaches them only after the
        # buttons at the bottom of the window.
        previous: QWidget = self.show_all
        for i in range(self.recent_rows.count()):
            item = self.recent_rows.itemAt(i)
            in_order = item.widget() if item is not None else None
            if in_order is not None:
                self.setTabOrder(previous, in_order)
                previous = in_order
        self.setTabOrder(previous, self.sharing_btn)
        first = self.recent_rows.itemAt(0)
        first_row = first.widget() if first is not None else None
        if first_row is not None:
            self._row_px = max(1, first_row.sizeHint().height())
        self.recent_empty.setText(
            self.tr("Songs you play show up here.")
            if snap.enabled
            else self.tr("Recently played is off, so Refrain keeps no list of your songs.")
        )
        self.recent_empty.setWordWrap(True)
        self.recent_empty.setVisible(not available)
        _set_color(self.recent_empty, _muted(self.palette()))
        # "Show all" matters most when the window cannot show them all.
        self.show_all.setVisible(bool(available))

    def _refresh_sharing(self) -> None:
        if self._sharing_paused:
            self.sharing_btn.setText(self.tr("Resume sharing"))
            self.sharing_btn.setIcon(icons.themed_icon("media-playback-start"))
            self.sharing_btn.setToolTip(
                self.tr("Show your song in Discord and scrobble to Last.fm again.")
            )
        else:
            self.sharing_btn.setText(self.tr("Pause sharing"))
            self.sharing_btn.setIcon(icons.themed_icon("media-playback-pause"))
            self.sharing_btn.setToolTip(
                self.tr("Hide your Discord status and stop scrobbling until you resume.")
            )

    def _refresh_update(self) -> None:
        version = self._update_version
        self.update_row.setVisible(bool(version))
        if version:
            self.update_text.setText(
                self.tr("Refrain {version} is available.").format(version=version)
            )

    def _act(self, action: str) -> None:
        self.settingsRequested.emit(action)

    # geometry

    def _restore_geometry(self) -> None:
        try:
            data = json.loads(geometry_path().read_text(encoding="utf-8"))
            self.restoreGeometry(QByteArray.fromBase64(data["geometry"].encode("ascii")))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass

    def _save_geometry(self) -> None:
        data = {"geometry": bytes(self.saveGeometry().toBase64().data()).decode("ascii")}
        try:
            write_private(geometry_path(), json.dumps(data))
        except OSError as e:
            log.debug("Could not remember the Status window's size: %s", e)

    def hideEvent(self, event) -> None:
        self._save_geometry()
        if self._welcome:
            self.set_welcome(False)
        super().hideEvent(event)
        self.visibilityChanged.emit(False)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (event.Type.PaletteChange, event.Type.StyleChange):
            self._apply_themed_icons()
            self._apply_github_icon()
            # Their glyph depends on what is playing, so it is set where
            # that is decided — which a style change alone never reaches.
            self._refresh_controls()
            self._refresh_sharing()
            repolish(self)
        if event.type() == event.Type.PaletteChange:
            self._cover_url = ""
            self._refresh()
        elif event.type() in (
            event.Type.DevicePixelRatioChange,
            event.Type.ScreenChangeInternal,
        ):
            # A screen that scales differently needs the cover decoded again.
            self._cover_url = ""
            self._show_cover(self._cover_dpr())
