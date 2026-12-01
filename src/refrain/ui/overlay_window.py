"""A small always-on-top window with the controls, for when the Status window is too much."""

from __future__ import annotations

import contextlib
import time
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPalette,
    QPixmap,
)
from PySide6.QtWidgets import (
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QSlider,
    QStyle,
    QStyleOptionSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from refrain.cover_art import image_path_for_url
from refrain.sources.base import PlaybackStatus, TrackInfo
from refrain.ui import icons
from refrain.ui.cursors import apply_interactive_cursors
from refrain.ui.history_window import _read_scaled
from refrain.ui.restyle import repolish
from refrain.ui.status_window import _Line

_COVER_PX = 52
_COVER_RADIUS = 12
_BUTTON_PX = 30
_ICON_PX = 18
_CORNER = 18
_WIDTH = 440
_GROOVE_PX = 4
# How long the bar stays where it was let go, waiting for the player.
_SEEK_WAIT_S = 1.0
_SEEK_NEAR_MS = 2000
_EDGE = 1
# The window is larger than the panel by this much on every side: the
# shadow is painted there, and a frameless window gets none from a
# decoration.
_SHADOW = 12


def _mmss(ms: int) -> str:
    seconds = max(0, ms) // 1000
    return f"{seconds // 60}:{seconds % 60:02d}"


def rounded_cover(source: QPixmap, px: int = _COVER_PX, radius: int = _COVER_RADIUS) -> QPixmap:
    """The cover as a square with soft corners, scaled to ``px``."""
    if source.isNull():
        return source
    dpr = source.devicePixelRatio() or 1.0
    size = round(px * dpr)
    scaled = source.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    # `drawPixmap` places a pixmap by its logical size, so one still
    # marked 2x would land at half the square on a scaled screen. These
    # are device pixels from here on; the ratio goes back on the result.
    scaled.setDevicePixelRatio(1.0)
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), radius * dpr, radius * dpr)
    painter.setClipPath(path)
    painter.drawPixmap((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
    painter.end()
    out.setDevicePixelRatio(dpr)
    return out


class _SeekBar(QSlider):
    """A progress bar you can click, whose grip only shows while in use."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setRange(0, 0)
        self.setFixedHeight(12)
        self.setPageStep(5000)
        # The wheel and the arrow keys would move the bar without ever
        # asking the player, and the next tick would snap it back.
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._grip = False
        self._restyle()

    def _restyle(self) -> None:
        """Hide the grip until the pointer is on the bar or dragging it."""
        size = 10 if self._grip else 0
        # A horizontal slider takes its handle height from the groove and
        # these margins — `height` on the handle is ignored. Anything but
        # this leaves the grip an oval rather than a dot.
        margin = -(size - _GROOVE_PX) // 2 if self._grip else 0
        # Not palette(mid): some themes put it at white, and the part
        # of the song still to come then vanishes into the panel.
        text = self.palette().color(QPalette.ColorGroup.Active, QPalette.ColorRole.WindowText)
        rest = f"rgba({text.red()}, {text.green()}, {text.blue()}, 0.18)"
        self.setStyleSheet(
            "QSlider::groove:horizontal {"
            f"  height: {_GROOVE_PX}px; border-radius: {_GROOVE_PX // 2}px;"
            f"  background: {rest};"
            "}"
            "QSlider::sub-page:horizontal {"
            f"  height: {_GROOVE_PX}px; border-radius: {_GROOVE_PX // 2}px;"
            "  background: palette(highlight);"
            "}"
            "QSlider::handle:horizontal {"
            f"  width: {size}px; height: {size}px;"
            f"  margin: {margin}px 0; border-radius: {size // 2}px;"
            "  background: palette(highlight);"
            "}"
        )

    def _set_grip(self, shown: bool) -> None:
        if shown != self._grip:
            self._grip = shown
            self._restyle()

    def enterEvent(self, event) -> None:
        # Qt hands a switched-off widget the hover, but not the press.
        if self.isEnabled():
            self._set_grip(True)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        if not self.isSliderDown():
            self._set_grip(False)
        super().leaveEvent(event)

    def _value_at(self, x: float) -> int:
        """Where the grip would sit: Qt keeps it inside the groove, so
        reading the width alone drifts by half a grip."""
        option = QStyleOptionSlider()
        self.initStyleOption(option)
        handle = self.style().subControlRect(
            QStyle.ComplexControl.CC_Slider, option, QStyle.SubControl.SC_SliderHandle, self
        )
        span = max(1, self.width() - handle.width())
        return QStyle.sliderValueFromPosition(
            0, self.maximum(), round(x - handle.width() / 2), span
        )

    def wheelEvent(self, event) -> None:
        event.ignore()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        # A slider pages towards the click by default, which on a song
        # means "a bit later" rather than "here". Taking it in hand also
        # makes the press the start of a drag.
        if event.button() == Qt.MouseButton.LeftButton and self.maximum() > 0:
            self._set_grip(True)
            self.setSliderDown(True)
            self.setValue(self._value_at(event.position().x()))
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.isSliderDown() and self.maximum() > 0:
            self.setValue(self._value_at(event.position().x()))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self.isSliderDown() and event.button() == Qt.MouseButton.LeftButton:
            self.setValue(self._value_at(event.position().x()))
            self.setSliderDown(False)  # this is what sends sliderReleased
            if not self.underMouse():
                self._set_grip(False)
            event.accept()
            return
        super().mouseReleaseEvent(event)
        if not self.underMouse():
            self._set_grip(False)


class _Body(QWidget):
    """Shadow and rounded panel. The window around it only carries it.

    Wayland has no window opacity, so the fade runs on this widget
    through a graphics effect — and an effect on a window does nothing.
    It fills the window rather than sitting inside a margin, so the
    shadow fades along with everything else.
    """

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        body = QRectF(self.rect()).adjusted(_SHADOW, _SHADOW, -_SHADOW, -_SHADOW)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 11))
        for grow in range(_SHADOW, 0, -1):
            # Stacked rounded rectangles: cheaper than a blur, and the
            # window is small enough that nobody can tell.
            painter.drawRoundedRect(
                body.adjusted(-grow, -grow + 1.5, grow, grow + 1.5),
                _CORNER + grow,
                _CORNER + grow,
            )
        palette = self.palette()
        painter.setBrush(palette.window())
        edge = QColor(palette.windowText().color())
        edge.setAlpha(45)
        painter.setPen(edge)
        painter.drawRoundedRect(body, _CORNER, _CORNER)
        painter.end()


class OverlayWindow(QWidget):
    """The controls on their own, above everything, draggable by its surface."""

    playPauseRequested = Signal()
    nextRequested = Signal()
    previousRequested = Signal()
    seekRequested = Signal(int)  # milliseconds into the song
    closeRequested = Signal()  # back to the Status window
    visibilityChanged = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Refrain")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        # The rounded corners are painted, so the corners outside them
        # have to let the desktop through.
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setObjectName("refrainOverlay")
        self.body = _Body(self)
        self._track = TrackInfo.empty()
        self._cover_url = ""
        self._cover_source = ""
        self._cover_file = ""
        self._cover_dpr = 0.0
        self._estimated = False
        self._seekable = False
        self._cover_given = False
        self._asked_for = -1
        self._asked_until = 0.0

        self.cover = QLabel()
        self.cover.setFixedSize(_COVER_PX, _COVER_PX)

        self.title = _Line("")
        self.title.setObjectName("overlayTitle")
        strong = QFont(self.title.font())
        strong.setBold(True)
        strong.setPointSizeF(strong.pointSizeF() + 0.5)
        self.title.setFont(strong)
        quiet = QFont(self.title.font())
        quiet.setBold(False)
        quiet.setPointSizeF(quiet.pointSizeF() - 1.0)
        self.artist = _Line("")
        self.artist.setObjectName("overlayArtist")
        self.artist.setStyleSheet("color: palette(placeholder-text);")
        self.elapsed = QLabel()
        self.length = QLabel()
        for clock in (self.elapsed, self.length):
            clock.setObjectName("overlayClock")
            clock.setStyleSheet("color: palette(placeholder-text);")
        for label in (self.artist, self.elapsed, self.length):
            label.setFont(quiet)
        for label in (self.title, self.artist, self.elapsed, self.length):
            label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)

        self.previous_btn = QToolButton()
        self.previous_btn.setToolTip(self.tr("Previous song"))
        self.previous_btn.clicked.connect(self.previousRequested.emit)
        self.play_btn = QToolButton()
        self.play_btn.setToolTip(self.tr("Play or pause"))
        self.play_btn.clicked.connect(self.playPauseRequested.emit)
        self.next_btn = QToolButton()
        self.next_btn.setToolTip(self.tr("Next song"))
        self.next_btn.clicked.connect(self.nextRequested.emit)
        self.close_btn = QToolButton()
        self.close_btn.setToolTip(self.tr("Back to the Status window"))
        self.close_btn.clicked.connect(self.closeRequested.emit)
        self.controls = (self.previous_btn, self.play_btn, self.next_btn, self.close_btn)
        for button in self.controls:
            button.setAutoRaise(True)
            button.setIconSize(QSize(_ICON_PX, _ICON_PX))
            button.setFixedSize(_BUTTON_PX, _BUTTON_PX)

        self.bar = _SeekBar()
        self.bar.sliderReleased.connect(self._on_seek_let_go)

        timeline = QHBoxLayout()
        timeline.setContentsMargins(0, 0, 0, 0)
        timeline.setSpacing(6)
        timeline.addWidget(self.elapsed)
        timeline.addWidget(self.bar, 1)
        timeline.addWidget(self.length)

        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.setSpacing(1)
        text.addWidget(self.title)
        text.addWidget(self.artist)
        text.addLayout(timeline)

        row = QHBoxLayout(self.body)
        row.setContentsMargins(_SHADOW + 14, _SHADOW + 12, _SHADOW + 12, _SHADOW + 12)
        row.setSpacing(12)
        row.addWidget(self.cover)
        row.addLayout(text, 1)
        for button in self.controls:
            row.addWidget(button)

        shell = QVBoxLayout(self)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.addWidget(self.body)

        # One size, and no handles to pull: a panel this small has nothing
        # to gain from being resized, and a long name scrolls instead of
        # widening it. The height still follows the font, because the
        # layout keeps the minimum and the maximum on its own size hint.
        self.body.setFixedWidth(_WIDTH + 2 * _SHADOW)
        shell.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
        # Coming and going is a fade: under Wayland a window cannot place
        # itself, so sliding it in is not ours to do.
        self._opacity = QGraphicsOpacityEffect(self.body)
        # Qt starts an effect at 0.7; anything that shows the window
        # without fading it in would draw the panel see-through.
        self._opacity.setOpacity(1.0)
        self.body.setGraphicsEffect(self._opacity)
        self._fade = QPropertyAnimation(self._opacity, b"opacity", self)
        self._fade.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._fade.finished.connect(self._on_fade_finished)
        self._going_away = False
        self._apply_icons()
        self.set_track(TrackInfo.empty())
        apply_interactive_cursors(self)

    # coming and going

    def _animation_ms(self) -> int:
        """What the desktop allows; 0 when the user turned animations off."""
        return int(
            self.style().styleHint(QStyle.StyleHint.SH_Widget_Animation_Duration, None, self)
        )

    def fade_in(self) -> None:
        self._fade.stop()
        self._going_away = False
        duration = self._animation_ms()
        if duration <= 0:
            self._opacity.setOpacity(1.0)
            self.show()
            return
        self._opacity.setOpacity(0.0)
        self.show()
        self._fade.setDuration(duration)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.start()

    def fade_out(self) -> None:
        self._fade.stop()
        duration = self._animation_ms()
        if duration <= 0:
            self.hide()
            self._opacity.setOpacity(1.0)
            return
        self._going_away = True
        self._fade.setDuration(duration)
        self._fade.setStartValue(self._opacity.opacity())
        self._fade.setEndValue(0.0)
        self._fade.start()

    def is_going_away(self) -> bool:
        """Still on screen, but on its way out: the fade is running."""
        return self._going_away

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._show_cover()
        self.visibilityChanged.emit(True)

    def hideEvent(self, event) -> None:
        """Never leave the fade running on a window that is going away.

        An animation drives a timer, and a timer that outlives its
        widget fires into freed memory.
        """
        self._fade.stop()
        self._going_away = False
        super().hideEvent(event)
        self.visibilityChanged.emit(False)

    def _on_fade_finished(self) -> None:
        if self._going_away:
            self._going_away = False
            self.hide()
            # Ready for the next fade_in, and visible again should
            # anything show the window without one.
            self._opacity.setOpacity(1.0)

    # the surface is the handle

    def _over_a_control(self, point: QPoint) -> bool:
        """A switched-off control gets no press of its own, so grabbing one
        would reach this window and drag it."""
        return any(
            widget.isVisibleTo(self) and widget.rect().contains(widget.mapFrom(self, point))
            for widget in (self.bar, *self.controls)
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Drag the window by its background.

        Wayland has no way for a window to place itself, so moving one
        is the compositor's job and `startSystemMove` is how to ask.
        """
        handle = self.windowHandle()
        if event.button() == Qt.MouseButton.LeftButton and handle is not None:
            if not self._over_a_control(event.position().toPoint()):
                handle.startSystemMove()
            event.accept()
            return
        super().mousePressEvent(event)

    # contents

    def set_track(self, track: TrackInfo, cover: QPixmap | None = None) -> None:
        self._track = track
        self.title.setText(track.title or self.tr("Nothing playing"))
        self.artist.setText(track.artist)
        self.artist.setVisible(bool(track.artist))
        if cover is not None:
            # Remembered, or the next redraw finds no URL and clears it.
            self._cover_source = ""
            self._cover_file = ""
            self._cover_url = ""
            self._cover_dpr = 0.0
            self._cover_given = not cover.isNull()
            self.cover.setPixmap(rounded_cover(cover))
            self.cover.setVisible(self._cover_given)
        else:
            # Not "no cover": the fetcher announces one only when it
            # changes, and two songs off one album share theirs. The
            # window keeps what it was given until a new announcement.
            self._show_cover()

        # No length, nothing to seek within. Bluetooth cannot take a
        # position at all, so there the bar is a read-out.
        duration = max(0, track.duration_ms)
        position = max(0, min(duration, track.position_ms)) if duration else 0
        self._seekable = bool(duration) and track.source != "bluetooth"
        self.bar.setEnabled(self._seekable)
        self.bar.setRange(0, duration)
        if not self.bar.isSliderDown():
            self.bar.setValue(position)
        if duration:
            self._set_clocks(position, duration)
        else:
            # Emptying them is not enough: a label keeps its width and spacing.
            self.elapsed.setText("")
            self.length.setText("")
            self.elapsed.setVisible(False)
            self.length.setVisible(False)
        self._apply_icons()
        for button in (self.previous_btn, self.play_btn, self.next_btn):
            button.setEnabled(track.has_track)

    def _on_seek_let_go(self) -> None:
        """Ask the player to jump, and hold the bar there until it does."""
        self._asked_for = self.bar.value()
        self._asked_until = time.monotonic() + _SEEK_WAIT_S
        self.seekRequested.emit(self._asked_for)

    def set_progress(self, position_ms: int, duration_ms: int) -> None:
        """The player's own clock, the same signal the Status window reads."""
        if duration_ms <= 0 or position_ms < 0:
            return
        if time.monotonic() < self._asked_until:
            # A tick from before the jump would pull the bar back to
            # where the song was, a moment after it was asked to move.
            if abs(position_ms - self._asked_for) > _SEEK_NEAR_MS:
                return
            self._asked_until = 0.0
        self._track = replace(self._track, position_ms=position_ms, duration_ms=duration_ms)
        # A length the track lacked still makes the bar usable.
        self._seekable = self._track.source != "bluetooth"
        if not self.bar.isSliderDown():
            self.bar.setRange(0, duration_ms)
            self.bar.setValue(min(position_ms, duration_ms))
            self.bar.setEnabled(self._seekable)
            self._set_clocks(min(position_ms, duration_ms), duration_ms)

    def set_progress_estimated(self, estimated: bool) -> None:
        """The next times given to `set_progress` are estimates; they get a ~."""
        self._estimated = estimated

    def _set_clocks(self, position_ms: int, duration_ms: int) -> None:
        mark = "~" if self._estimated else ""
        self.elapsed.setText(f"{mark}{_mmss(position_ms)}")
        self.elapsed.setToolTip(
            self.tr("Estimated from where the song was before Refrain restarted")
            if self._estimated
            else ""
        )
        self.length.setText(_mmss(duration_ms))
        self.elapsed.setVisible(True)
        self.length.setVisible(True)

    def set_cover(self, url: str, local_path: str = "") -> None:
        """The cover the fetcher just announced, kept until the next one."""
        self._cover_given = False
        self._cover_source = url
        self._cover_file = local_path
        self._show_cover()

    def _cover_dpr_now(self) -> float:
        """The ratio to decode for.

        Not `devicePixelRatioF`: before the compositor has mapped the
        window that is still 1.0, and a cover decoded at 1.0 is drawn at
        half size on a 2x screen — QLabel scales a pixmap down to the
        widget ratio, never up. The screen knows the right number from
        the start.
        """
        screen = self.screen()
        return screen.devicePixelRatio() if screen is not None else self.devicePixelRatioF()

    def _show_cover(self) -> None:
        """Draw the remembered cover, cache first, the fetcher's file second."""
        if self._cover_given:
            return
        url = self._cover_source
        dpr = self._cover_dpr_now()
        if url and url == self._cover_url and dpr == self._cover_dpr:
            return
        pixmap = None
        if url:
            paths = [image_path_for_url(url)]
            if self._cover_file:
                paths.append(Path(self._cover_file))
            for path in paths:
                with contextlib.suppress(OSError):
                    if path.exists() and path.stat().st_size > 0:
                        image = _read_scaled(str(path), round(_COVER_PX * dpr))
                        if not image.isNull():
                            source = QPixmap.fromImage(image)
                            source.setDevicePixelRatio(dpr)
                            pixmap = rounded_cover(source)
                            break
        self._cover_url = url if pixmap is not None else ""
        self._cover_dpr = dpr if pixmap is not None else 0.0
        if pixmap is None:
            self.cover.clear()
            self.cover.setVisible(False)
            return
        self.cover.setPixmap(pixmap)
        self.cover.setVisible(True)

    def set_playback(self, status: PlaybackStatus) -> None:
        if status != self._track.status:
            self._track = replace(self._track, status=status)
            self._apply_icons()

    def _apply_icons(self) -> None:
        playing = self._track.status == PlaybackStatus.PLAYING
        self.previous_btn.setIcon(icons.themed_icon("media-skip-backward"))
        self.play_btn.setIcon(
            icons.themed_icon("media-playback-pause" if playing else "media-playback-start")
        )
        self.next_btn.setIcon(icons.themed_icon("media-skip-forward"))
        self.close_btn.setIcon(icons.themed_icon("view-fullscreen"))

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (
            event.Type.PaletteChange,
            event.Type.ApplicationPaletteChange,
            event.Type.StyleChange,
        ):
            self._apply_icons()
            self.bar._restyle()
            repolish(self)
        elif event.type() in (
            event.Type.DevicePixelRatioChange,
            event.Type.ScreenChangeInternal,
        ):
            # A screen that scales differently needs the cover decoded again.
            self._show_cover()
