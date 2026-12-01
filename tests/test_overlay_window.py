"""The overlay window: its clock, its rounded cover, its seek bar and its fade."""

from __future__ import annotations

import os
import sys

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QEventLoop, QPoint, QPointF, Qt, QTimer  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QEnterEvent,
    QIcon,
    QMouseEvent,
    QPixmap,
    QPointingDevice,
    QWheelEvent,
)
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from refrain.sources.base import PlaybackStatus, TrackInfo  # noqa: E402
from refrain.ui import overlay_window as ow  # noqa: E402
from refrain.ui.overlay_window import (  # noqa: E402
    OverlayWindow,
    _mmss,
    _SeekBar,
    rounded_cover,
)


@pytest.fixture
def app():
    return QApplication.instance() or QApplication(sys.argv)


def _mouse_event(kind: QEvent.Type, x: int, y: int) -> QMouseEvent:
    """A left-button event Qt accepts.

    Built without a pointing device, Qt takes it but reaches into one
    that is not there once something else drives the event loop.
    """
    where = QPointF(x, y)
    return QMouseEvent(
        kind,
        where,
        where,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPointingDevice.primaryPointingDevice(),
    )


@pytest.fixture
def window(app):
    win = OverlayWindow()
    try:
        yield win
    finally:
        win.close()
        win.deleteLater()


@pytest.fixture
def bar(app):
    seek = _SeekBar()
    try:
        yield seek
    finally:
        seek.close()
        seek.deleteLater()


def _track(**fields) -> TrackInfo:
    base = {
        "source": "mpris",
        "title": "Glass Tides",
        "artist": "Mara Keel",
        "status": PlaybackStatus.PLAYING,
    }
    return TrackInfo(**{**base, **fields})


def _wait_for_fade(app, window) -> None:
    """Run the event loop until the fade ends; a timer stops a fade that never does."""
    loop = QEventLoop()
    window._fade.finished.connect(loop.quit)
    QTimer.singleShot(3000, loop, loop.quit)
    loop.exec()
    app.processEvents()


def _enter(bar: _SeekBar) -> None:
    point = QPointF(5, 6)
    bar.enterEvent(QEnterEvent(point, point, point))


def _shown_bar(bar: _SeekBar, app, maximum: int = 200000) -> None:
    bar.setRange(0, maximum)
    bar.resize(200, 12)
    bar.show()
    app.processEvents()


@pytest.mark.parametrize(
    ("ms", "text"),
    [(0, "0:00"), (74000, "1:14"), (200000, "3:20"), (-5000, "0:00"), (-1, "0:00")],
)
def test_milliseconds_are_written_as_minutes_and_seconds(ms, text):
    assert _mmss(ms) == text


def test_an_empty_cover_comes_back_as_it_was(app):
    empty = QPixmap()
    assert rounded_cover(empty) is empty


def test_a_cover_is_rounded_so_its_corners_let_the_background_through(app):
    source = QPixmap(100, 60)
    source.fill(QColor("#ff0000"))
    out = rounded_cover(source, 44, 8)
    image = out.toImage()
    assert (out.width(), out.height()) == (44, 44)
    for x, y in ((0, 0), (43, 0), (0, 43), (43, 43)):
        assert image.pixelColor(x, y).alpha() == 0
    assert image.pixelColor(22, 22).alpha() == 255


def test_a_cover_marked_for_a_scaled_screen_fills_its_square(app):
    """Drawn by logical size, a 2x source covered a quarter of the square."""
    source = QPixmap(600, 600)
    source.fill(QColor("#336699"))
    source.setDevicePixelRatio(2.0)
    out = rounded_cover(source)
    image = out.toImage()
    edge = out.width() - 4
    assert out.width() == ow._COVER_PX * 2
    for x, y in ((out.width() // 2, 2), (2, out.width() // 2), (edge, out.width() // 2)):
        assert image.pixelColor(x, y).alpha() == 255


def test_a_cover_keeps_the_pixel_ratio_of_its_source(app):
    source = QPixmap(200, 200)
    source.setDevicePixelRatio(2.0)
    source.fill(QColor("#00aa00"))
    out = rounded_cover(source, 44, 8)
    assert out.devicePixelRatio() == 2.0
    assert (out.width(), out.height()) == (88, 88)


def test_a_track_shows_its_title_and_artist(window):
    window.set_track(_track())
    assert window.title.text() == "Glass Tides"
    assert window.artist.text() == "Mara Keel"
    assert window.artist.isVisibleTo(window)


_LONG_TITLE = "Everything I Wanted To Say Before The Lights Came On (Extended Mix)"


def _shown_window(window, app) -> None:
    window.resize(window.minimumWidth(), window.sizeHint().height())
    window.show()
    app.processEvents()


def test_the_window_says_while_it_is_on_its_way_out(window, app):
    """Mid-fade it is still mapped, and whoever asks has to be able to tell."""
    window.fade_in()
    app.processEvents()
    assert window.is_going_away() is False
    window.fade_out()
    assert window.is_going_away() is (window._animation_ms() > 0)
    _wait_for_fade(app, window)
    assert window.is_going_away() is False


def test_a_name_too_long_for_the_panel_scrolls_past_instead_of_widening_it(window, app):
    _shown_window(window, app)
    window.set_track(_track(title=_LONG_TITLE))
    app.processEvents()
    assert window.title.text().endswith("\u2026"), "what does not fit ends in an ellipsis"
    assert window.title._timer.isActive(), "and the whole name scrolls past"
    assert window.minimumSizeHint().width() <= window.minimumWidth()


def test_the_panel_has_one_size_and_cannot_be_pulled_bigger(window, app):
    """Min and max are the same, so Wayland offers no resize handles at all."""
    _shown_window(window, app)
    window.set_track(_track(title=_LONG_TITLE))
    app.processEvents()
    size = window.size()
    window.resize(size.width() * 2, size.height() + 120)
    app.processEvents()
    assert window.size() == size
    assert window.minimumSize() == window.maximumSize() == size


def test_a_name_that_fits_stays_where_it_is(window, app):
    _shown_window(window, app)
    window.set_track(_track())
    app.processEvents()
    assert window.title.text() == "Glass Tides"
    assert not window.title._timer.isActive()


def test_a_long_artist_scrolls_too(window, app):
    _shown_window(window, app)
    window.set_track(_track(artist="A Very Long Name Of An Artist Collective And Their Friends"))
    app.processEvents()
    assert window.artist._timer.isActive()


def test_without_a_title_it_says_nothing_is_playing_and_the_controls_rest(window):
    window.set_track(TrackInfo.empty())
    assert window.title.text() == "Nothing playing"
    assert not window.previous_btn.isEnabled()
    assert not window.play_btn.isEnabled()
    assert not window.next_btn.isEnabled()
    assert window.close_btn.isEnabled()


def test_the_controls_wake_up_with_a_track(window):
    window.set_track(TrackInfo.empty())
    window.set_track(_track())
    assert window.previous_btn.isEnabled()
    assert window.play_btn.isEnabled()
    assert window.next_btn.isEnabled()


def test_the_artist_is_hidden_when_there_is_none(window):
    window.set_track(_track(artist=""))
    assert not window.artist.isVisibleTo(window)


def test_a_cover_is_shown_rounded_and_an_empty_one_hides_the_label(window):
    pixmap = QPixmap(80, 80)
    pixmap.fill(QColor("#336699"))
    window.set_track(_track(), pixmap)
    assert window.cover.isVisibleTo(window)
    assert window.cover.pixmap().width() == ow._COVER_PX
    window.set_track(_track(), QPixmap())
    assert not window.cover.isVisibleTo(window)


def test_a_bluetooth_song_shows_its_place_but_cannot_be_moved(window):
    """BlueZ has no way to take a position, so the bar is a read-out there."""
    window.set_track(_track(source="bluetooth", duration_ms=200000, position_ms=60000))
    assert window.bar.value() == 60000
    assert not window.bar.isEnabled(), "a click that does nothing is worse than no click"
    window.set_progress(70000, 200000)
    assert not window.bar.isEnabled()
    window.set_track(_track(duration_ms=200000, position_ms=60000))
    assert window.bar.isEnabled(), "and the browser takes one again"


def test_without_a_length_the_bar_lines_up_with_the_text_above_it(window, app):
    """Emptied clocks would keep their width and leave the bar indented."""
    window.set_track(_track(duration_ms=0))
    window.show()
    window.grab()  # only a real layout gives the widgets their own geometry
    assert not window.elapsed.isVisibleTo(window)
    assert not window.length.isVisibleTo(window)
    bar_x = window.bar.mapTo(window, QPoint(0, 0)).x()
    assert bar_x == window.title.mapTo(window, QPoint(0, 0)).x()
    assert window.bar.width() == window.title.width()

    window.set_progress(74000, 214000)
    window.grab()
    assert window.elapsed.isVisibleTo(window)
    assert window.bar.width() < window.title.width(), "the clocks take their room back"


def test_a_read_out_bar_shows_no_grip_to_grab(window):
    """A grip on a switched-off bar can only ever drag the window."""
    window.set_track(_track(source="bluetooth", duration_ms=200000, position_ms=60000))
    _enter(window.bar)
    assert "width: 0px" in window.bar.styleSheet()
    window.set_track(_track(duration_ms=200000, position_ms=60000))
    _enter(window.bar)
    assert "width: 10px" in window.bar.styleSheet(), "and a bar that seeks offers one again"


@pytest.mark.parametrize(
    "track_fields",
    [
        {"source": "bluetooth", "duration_ms": 200000},
        {"duration_ms": 0},
    ],
    ids=["bluetooth", "no length"],
)
def test_a_switched_off_control_is_no_window_handle(window, app, track_fields):
    """Qt gives it no press of its own, so the press would reach the window."""
    moves = []

    class _Handle:
        @staticmethod
        def startSystemMove() -> None:
            moves.append(1)

    window.windowHandle = _Handle
    window.set_track(_track(position_ms=60000, **track_fields))
    window.resize(420, 150)
    window.show()
    app.processEvents()
    assert not window.bar.isEnabled()

    on_bar = window.bar.mapTo(window, window.bar.rect().center())
    window.mousePressEvent(_mouse_event(QEvent.Type.MouseButtonPress, on_bar.x(), on_bar.y()))
    assert moves == [], "grabbing the bar must not move the window"

    window.mousePressEvent(_mouse_event(QEvent.Type.MouseButtonPress, 2, 2))
    assert moves == [1], "while the background still carries the window"


def test_the_click_lands_where_the_grip_is_painted(bar, app):
    """Qt keeps the grip inside the groove; reading the width alone drifts by half of it."""
    _shown_bar(bar, app)
    bar._set_grip(True)
    bar.ensurePolished()
    assert bar._value_at(0) == 0
    assert bar._value_at(bar.width()) == bar.maximum()
    assert bar._value_at(bar.width() / 2) == pytest.approx(bar.maximum() / 2, abs=2000)


def test_a_song_without_a_length_leaves_the_timeline_empty_and_disabled(window):
    window.set_track(_track(duration_ms=0, position_ms=5000))
    assert not window.bar.isEnabled()
    assert window.elapsed.text() == ""
    assert window.length.text() == ""


def test_the_timeline_shows_position_and_length(window):
    window.set_track(_track(duration_ms=200000, position_ms=74000))
    assert window.bar.isEnabled()
    assert window.elapsed.text() == "1:14"
    assert window.length.text() == "3:20"
    assert window.bar.maximum() == 200000
    assert window.bar.value() == 74000


def test_a_position_past_the_end_is_held_at_the_length(window):
    window.set_track(_track(duration_ms=200000, position_ms=250000))
    assert window.bar.value() == 200000
    assert window.elapsed.text() == "3:20"


def test_a_position_that_is_dragged_is_not_pulled_back_by_a_new_track(window):
    window.set_track(_track(duration_ms=200000, position_ms=10000))
    window.bar.setSliderDown(True)
    try:
        window.bar.setValue(150000)
        window.set_track(_track(duration_ms=200000, position_ms=12000))
        assert window.bar.value() == 150000
    finally:
        window.bar.setSliderDown(False)


def _heard(bar) -> list[int]:
    out: list[int] = []
    bar.sliderReleased.connect(lambda: out.append(bar.value()))
    return out


def test_a_click_in_the_middle_of_the_bar_seeks_to_about_half(bar, app):
    _shown_bar(bar, app)
    heard = _heard(bar)
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(bar.width() // 2, 6))
    assert len(heard) == 1
    assert heard[0] == pytest.approx(100000, abs=2000)
    assert bar.value() == heard[0]


def test_the_bar_can_be_dragged_and_asks_once_it_is_let_go(bar, app):
    """Pressing takes the bar over; what follows is a drag, not a second click."""
    _shown_bar(bar, app)
    heard = _heard(bar)
    QTest.mousePress(bar, Qt.MouseButton.LeftButton, pos=QPoint(bar.width() // 4, 6))
    assert bar.isSliderDown(), "the bar is in hand while the button is down"
    assert heard == [], "nothing is asked of the player mid-drag"
    QTest.mouseMove(bar, QPoint(bar.width() - 10, 6))
    app.processEvents()
    assert bar.value() > 150000, "the bar follows the pointer"
    QTest.mouseRelease(bar, Qt.MouseButton.LeftButton, pos=QPoint(bar.width() - 10, 6))
    assert len(heard) == 1 and heard[0] == bar.value()
    assert not bar.isSliderDown()


def test_the_pointer_passing_over_the_bar_moves_nothing(bar, app):
    _shown_bar(bar, app)
    bar.setValue(50000)
    QTest.mouseMove(bar, QPoint(bar.width() - 5, 6))
    app.processEvents()
    bar.mouseMoveEvent(_mouse_event(QEvent.Type.MouseMove, bar.width() - 5, 6))
    assert bar.value() == 50000


def test_the_players_clock_leaves_a_bar_in_hand_alone(window, app):
    """A tick mid-drag would drag the grip back out from under the pointer."""
    window.set_track(_track(duration_ms=200000, position_ms=0))
    window.show()
    app.processEvents()
    QTest.mousePress(window.bar, Qt.MouseButton.LeftButton, pos=QPoint(window.bar.width() - 5, 6))
    held = window.bar.value()
    assert held > 150000, "the press moved it"
    window.set_progress(1000, 200000)
    assert window.bar.value() == held
    QTest.mouseRelease(window.bar, Qt.MouseButton.LeftButton, pos=QPoint(window.bar.width() - 5, 6))
    asked = window.bar.value()
    window.set_progress(1000, 200000)
    assert window.bar.value() == asked, "a tick from before the jump does not pull it back"
    window.set_progress(asked - 500, 200000)
    assert window.bar.value() == asked - 500, "the player caught up, so it takes over again"


def test_the_bar_waits_only_so_long_for_the_player(window, app, monkeypatch):
    """A player that never moves must not leave the bar stuck where it was asked."""
    window.set_track(_track(duration_ms=200000, position_ms=0))
    window.show()
    app.processEvents()
    QTest.mouseClick(window.bar, Qt.MouseButton.LeftButton, pos=QPoint(window.bar.width() - 5, 6))
    asked = window.bar.value()
    window.set_progress(1000, 200000)
    assert window.bar.value() == asked
    monkeypatch.setattr(ow.time, "monotonic", lambda: window._asked_until + 0.1)
    window.set_progress(1000, 200000)
    assert window.bar.value() == 1000


def test_a_click_beyond_the_ends_stays_within_the_range(bar, app):
    _shown_bar(bar, app)
    heard = _heard(bar)
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(-50, 6))
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(bar.width() + 50, 6))
    assert heard == [0, 200000]


def test_a_click_on_a_bar_without_a_range_sends_nothing(bar, app):
    _shown_bar(bar, app, maximum=0)
    heard = _heard(bar)
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(bar.width() // 2, 6))
    assert heard == []


def test_only_the_left_button_seeks(bar, app):
    _shown_bar(bar, app)
    heard = _heard(bar)
    QTest.mouseClick(bar, Qt.MouseButton.RightButton, pos=QPoint(bar.width() // 2, 6))
    assert heard == []


def test_the_grip_is_hidden_until_the_bar_is_used(bar, app):
    """Checked before show(): the offscreen pointer may already sit on the bar."""
    assert "width: 0px" in bar.styleSheet()
    _shown_bar(bar, app)
    QTest.mousePress(bar, Qt.MouseButton.LeftButton, pos=QPoint(bar.width() // 2, 6))
    sheet = bar.styleSheet()
    assert "width: 10px" in sheet
    assert "width: 0px" not in sheet
    QTest.mouseRelease(bar, Qt.MouseButton.LeftButton, pos=QPoint(bar.width() // 2, 6))


def test_the_grip_comes_with_the_pointer_and_goes_with_it(bar, app):
    _enter(bar)
    assert "width: 10px" in bar.styleSheet()
    bar.leaveEvent(QEvent(QEvent.Type.Leave))
    assert "width: 0px" in bar.styleSheet()


def test_the_grip_stays_while_the_bar_is_being_dragged(bar, app):
    _enter(bar)
    bar.setSliderDown(True)
    try:
        bar.leaveEvent(QEvent(QEvent.Type.Leave))
        assert "width: 10px" in bar.styleSheet()
    finally:
        bar.setSliderDown(False)


def test_letting_go_away_from_the_bar_hides_the_grip(bar, app, monkeypatch):
    _shown_bar(bar, app)
    bar._set_grip(True)
    monkeypatch.setattr(bar, "underMouse", lambda: False)
    QTest.mouseRelease(bar, Qt.MouseButton.LeftButton, pos=QPoint(5, 6))
    assert "width: 0px" in bar.styleSheet()


def test_letting_go_on_the_bar_keeps_the_grip(bar, app, monkeypatch):
    bar._set_grip(True)
    monkeypatch.setattr(bar, "underMouse", lambda: True)
    bar.mouseReleaseEvent(_mouse_event(QEvent.Type.MouseButtonRelease, 5, 6))
    assert "width: 10px" in bar.styleSheet()


def test_a_click_on_the_bar_reaches_the_window_as_a_seek_request(window, app):
    window.set_track(_track(duration_ms=200000, position_ms=0))
    window.show()
    app.processEvents()
    heard: list[int] = []
    window.seekRequested.connect(heard.append)
    bar = window.bar
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(bar.width() // 2, 6))
    assert len(heard) == 1
    assert heard[0] == pytest.approx(100000, rel=0.05)


def test_releasing_a_dragged_bar_asks_for_that_position(window):
    window.set_track(_track(duration_ms=200000, position_ms=0))
    heard: list[int] = []
    window.seekRequested.connect(heard.append)
    window.bar.setValue(60000)
    window.bar.sliderReleased.emit()
    assert heard == [60000]


@pytest.mark.parametrize(
    ("button", "signal"),
    [
        ("previous_btn", "previousRequested"),
        ("play_btn", "playPauseRequested"),
        ("next_btn", "nextRequested"),
        ("close_btn", "closeRequested"),
    ],
)
def test_each_button_sends_its_own_signal(window, button, signal):
    window.set_track(_track())
    heard: list[int] = []
    getattr(window, signal).connect(lambda: heard.append(1))
    getattr(window, button).click()
    assert heard == [1]


def test_the_desktop_animation_time_is_a_whole_number_of_milliseconds(window):
    assert window._animation_ms() >= 0


def test_fading_in_ends_visible_and_fully_opaque(app, window, monkeypatch):
    monkeypatch.setattr(window, "_animation_ms", lambda: 60)
    window.fade_in()
    assert window.isVisible()
    assert window._opacity.opacity() == 0.0
    _wait_for_fade(app, window)
    assert window.isVisible()
    assert window._opacity.opacity() == 1.0


def test_fading_out_ends_hidden_with_the_opacity_restored(app, window, monkeypatch):
    monkeypatch.setattr(window, "_animation_ms", lambda: 60)
    window.fade_in()
    _wait_for_fade(app, window)
    window.fade_out()
    assert window.isVisible()
    _wait_for_fade(app, window)
    assert not window.isVisible()
    assert window._opacity.opacity() == 1.0


def test_a_fade_in_cuts_a_fade_out_short(app, window, monkeypatch):
    monkeypatch.setattr(window, "_animation_ms", lambda: 60)
    window.fade_in()
    _wait_for_fade(app, window)
    window.fade_out()
    window.fade_in()
    _wait_for_fade(app, window)
    assert window.isVisible()
    assert window._opacity.opacity() == 1.0


def test_without_animations_the_window_appears_at_once(window, monkeypatch):
    """The style reports 0 ms when the user has turned animations off."""
    monkeypatch.setattr(window, "_animation_ms", lambda: 0)
    window.fade_in()
    assert window.isVisible()
    assert window._opacity.opacity() == 1.0
    assert window._fade.state() != window._fade.State.Running


def test_without_animations_the_window_goes_at_once(window, monkeypatch):
    monkeypatch.setattr(window, "_animation_ms", lambda: 0)
    window.fade_in()
    window.fade_out()
    assert not window.isVisible()
    assert window._opacity.opacity() == 1.0
    assert window._fade.state() != window._fade.State.Running


@pytest.fixture
def coloured_icons(monkeypatch):
    """Every icon name gets its own colour; offscreen there is no icon theme."""
    seen: dict[str, QIcon] = {}

    def fake(name: str, *_extra: str) -> QIcon:
        if name not in seen:
            pixmap = QPixmap(18, 18)
            pixmap.fill(QColor.fromHsv(len(seen) * 40, 255, 255))
            seen[name] = QIcon(pixmap)
        return seen[name]

    monkeypatch.setattr(ow.icons, "themed_icon", fake)


def test_the_play_button_shows_a_different_symbol_while_playing(window, coloured_icons):
    window.set_track(_track(status=PlaybackStatus.PLAYING))
    playing = window.play_btn.icon().cacheKey()
    window.set_track(_track(status=PlaybackStatus.PAUSED))
    paused = window.play_btn.icon().cacheKey()
    assert playing != paused


def test_the_play_symbol_follows_the_player_without_a_new_track(window, coloured_icons):
    window.set_track(_track(status=PlaybackStatus.PLAYING))
    playing = window.play_btn.icon().cacheKey()
    window.set_playback(PlaybackStatus.PAUSED)
    assert window.play_btn.icon().cacheKey() != playing
    window.set_playback(PlaybackStatus.PLAYING)
    assert window.play_btn.icon().cacheKey() == playing


def test_the_same_playback_status_changes_nothing(window, coloured_icons):
    window.set_track(_track(status=PlaybackStatus.PLAYING))
    before = window.play_btn.icon().cacheKey()
    window.set_playback(PlaybackStatus.PLAYING)
    assert window.play_btn.icon().cacheKey() == before


def test_the_players_clock_moves_the_bar(window):
    window.set_track(_track(duration_ms=0))
    window.set_progress(74000, 200000)
    assert window.bar.isEnabled()
    assert window.bar.maximum() == 200000
    assert window.bar.value() == 74000
    assert window.elapsed.text() == "1:14"
    assert window.length.text() == "3:20"


def test_the_players_clock_is_held_at_the_length(window):
    window.set_progress(250000, 200000)
    assert window.bar.value() == 200000
    assert window.elapsed.text() == "3:20"


@pytest.mark.parametrize(("position", "duration"), [(1000, 0), (1000, -5), (-1, 200000)])
def test_a_clock_without_a_length_or_with_a_negative_position_is_ignored(
    window, position, duration
):
    window.set_track(_track(duration_ms=100000, position_ms=5000))
    window.set_progress(position, duration)
    assert window.bar.maximum() == 100000
    assert window.bar.value() == 5000


def test_the_players_clock_does_not_pull_a_dragged_bar_back(window):
    window.set_track(_track(duration_ms=200000, position_ms=10000))
    window.bar.setSliderDown(True)
    try:
        window.bar.setValue(150000)
        window.set_progress(12000, 200000)
        assert window.bar.value() == 150000
    finally:
        window.bar.setSliderDown(False)


def test_a_palette_change_sets_the_bar_stylesheet_again(window):
    window.bar.setStyleSheet("")
    window.changeEvent(QEvent(QEvent.Type.PaletteChange))
    assert "QSlider::groove" in window.bar.styleSheet()


def test_an_unrelated_change_leaves_the_bar_alone(window):
    window.bar.setStyleSheet("")
    window.changeEvent(QEvent(QEvent.Type.EnabledChange))
    assert window.bar.styleSheet() == ""


def test_the_window_paints_its_body_without_trouble(window, app):
    window.show()
    app.processEvents()
    assert not window.grab().isNull()


def test_dragging_the_window_hands_the_move_to_the_compositor(window, app, monkeypatch):
    window.show()
    app.processEvents()
    moved: list[int] = []
    # On the class, not on the handle: monkeypatch puts the attribute
    # back when the test ends, and by then Qt may have taken the handle
    # down — writing to a freed object takes the interpreter with it.
    handle = window.windowHandle()
    monkeypatch.setattr(type(handle), "startSystemMove", lambda _self: moved.append(1))
    QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=QPoint(2, 2))
    assert moved == [1]


def test_a_press_without_a_window_handle_is_left_to_qt(window):
    assert window.windowHandle() is None
    window.mousePressEvent(_mouse_event(QEvent.Type.MouseButtonPress, 2, 2))


def _cover_file(path, px: int = 60) -> str:
    image = QPixmap(px, px)
    image.fill(QColor("#3366cc"))
    assert image.save(str(path), "PNG")
    return str(path)


def test_the_cover_in_the_cache_is_shown_rounded(window, tmp_path, monkeypatch):
    cached = tmp_path / "cover.png"
    _cover_file(cached)
    monkeypatch.setattr(ow, "image_path_for_url", lambda _url: cached)
    window.set_cover("https://example.invalid/cover.jpg")
    assert window.cover.isVisibleTo(window)
    assert window.cover.pixmap().width() == ow._COVER_PX


def test_a_cover_the_fetcher_still_holds_is_read_from_its_file(window, tmp_path, monkeypatch):
    """A song only reaches the cache once the history keeps it."""
    monkeypatch.setattr(ow, "image_path_for_url", lambda _url: tmp_path / "not-there.png")
    held = _cover_file(tmp_path / "held.png")
    window.set_cover("https://example.invalid/cover.jpg", held)
    assert window.cover.isVisibleTo(window)


@pytest.mark.parametrize("size", [0, 60])
def test_a_cover_that_is_not_readable_hides_the_label(window, tmp_path, monkeypatch, size):
    missing = tmp_path / "cover.png"
    if size:
        missing.write_bytes(b"not an image")
    else:
        missing.write_bytes(b"")
    monkeypatch.setattr(ow, "image_path_for_url", lambda _url: missing)
    window.set_cover("https://example.invalid/cover.jpg")
    assert not window.cover.isVisibleTo(window)
    assert window._cover_url == "", "nothing was shown, so the next try must go through"


def test_without_a_cover_url_there_is_nothing_to_show(window):
    window.set_cover("")
    assert not window.cover.isVisibleTo(window)


def test_the_same_cover_is_not_decoded_twice(window, tmp_path, monkeypatch):
    cached = _cover_file(tmp_path / "cover.png")
    monkeypatch.setattr(ow, "image_path_for_url", lambda _url: tmp_path / "cover.png")
    reads = []
    real = ow._read_scaled
    monkeypatch.setattr(ow, "_read_scaled", lambda path, px: reads.append(path) or real(path, px))
    window.set_cover("https://example.invalid/cover.jpg")
    window.set_cover("https://example.invalid/cover.jpg")
    assert reads == [cached]


def test_the_next_song_off_the_same_album_keeps_its_cover(window, tmp_path, monkeypatch):
    """The fetcher announces a cover only when it changes — the window keeps it."""
    monkeypatch.setattr(ow, "image_path_for_url", lambda _url: tmp_path / "cover.png")
    _cover_file(tmp_path / "cover.png")
    window.set_cover("https://example.invalid/cover.jpg")
    window.set_track(_track(title="Neon Harbor"))
    assert window.cover.isVisibleTo(window)
    assert window._cover_url == "https://example.invalid/cover.jpg"


def test_a_song_without_a_cover_clears_the_one_before(window, tmp_path, monkeypatch):
    monkeypatch.setattr(ow, "image_path_for_url", lambda _url: tmp_path / "cover.png")
    _cover_file(tmp_path / "cover.png")
    window.set_cover("https://example.invalid/cover.jpg")
    window.set_cover("")
    assert not window.cover.isVisibleTo(window)


def test_the_cover_is_decoded_for_the_screen_not_for_the_hidden_window(window, monkeypatch):
    """A window the compositor has not mapped yet reports 1.0 whatever the screen does."""
    monkeypatch.setattr(type(window), "devicePixelRatioF", lambda _self: 1.0)
    monkeypatch.setattr(type(window.screen()), "devicePixelRatio", lambda _self: 2.0)
    assert window._cover_dpr_now() == 2.0


def test_without_a_screen_the_window_is_all_there_is_to_go_on(window, monkeypatch):
    monkeypatch.setattr(type(window), "screen", lambda _self: None)
    monkeypatch.setattr(type(window), "devicePixelRatioF", lambda _self: 1.5)
    assert window._cover_dpr_now() == 1.5


def test_a_cover_is_read_at_the_size_that_ratio_asks_for(window, tmp_path, monkeypatch):
    monkeypatch.setattr(ow, "image_path_for_url", lambda _url: tmp_path / "cover.png")
    _cover_file(tmp_path / "cover.png", 200)
    sizes = []
    real = ow._read_scaled
    monkeypatch.setattr(ow, "_read_scaled", lambda path, px: sizes.append(px) or real(path, px))
    monkeypatch.setattr(type(window), "_cover_dpr_now", lambda _self: 2.0)
    window.set_cover("https://example.invalid/cover.jpg")
    assert sizes == [ow._COVER_PX * 2], "decoded for the screen, not for the widget"


def test_a_screen_that_scales_differently_gets_the_cover_decoded_again(
    window, tmp_path, monkeypatch
):
    monkeypatch.setattr(ow, "image_path_for_url", lambda _url: tmp_path / "cover.png")
    _cover_file(tmp_path / "cover.png", 200)
    sizes = []
    real = ow._read_scaled
    monkeypatch.setattr(ow, "_read_scaled", lambda path, px: sizes.append(px) or real(path, px))
    monkeypatch.setattr(type(window), "_cover_dpr_now", lambda _self: 1.0)
    window.set_cover("https://example.invalid/cover.jpg")
    monkeypatch.setattr(type(window), "_cover_dpr_now", lambda _self: 2.0)
    window.changeEvent(QEvent(QEvent.Type.DevicePixelRatioChange))
    assert sizes == [ow._COVER_PX, ow._COVER_PX * 2]


def test_a_window_shown_again_at_the_same_ratio_keeps_the_cover_it_decoded(
    window, app, tmp_path, monkeypatch
):
    monkeypatch.setattr(ow, "image_path_for_url", lambda _url: tmp_path / "cover.png")
    _cover_file(tmp_path / "cover.png")
    reads = []
    real = ow._read_scaled
    monkeypatch.setattr(ow, "_read_scaled", lambda path, px: reads.append(path) or real(path, px))
    window.set_cover("https://example.invalid/cover.jpg")
    window.show()
    app.processEvents()
    window.hide()
    window.show()
    app.processEvents()
    assert len(reads) == 1


def test_an_estimated_clock_says_so(window):
    window.set_progress_estimated(True)
    window.set_progress(60_000, 200_000)
    assert window.elapsed.text().startswith("~")
    assert window.elapsed.toolTip()
    window.set_progress_estimated(False)
    window.set_progress(61_000, 200_000)
    assert window.elapsed.text() == "1:01"
    assert window.elapsed.toolTip() == ""


def test_a_new_track_keeps_the_estimate_mark(window):
    window.set_progress_estimated(True)
    window.set_track(_track(position_ms=30_000, duration_ms=200_000))
    assert window.elapsed.text() == "~0:30"


def test_coming_and_going_is_told(window):
    seen = []
    window.visibilityChanged.connect(seen.append)
    window.show()
    window.hide()
    assert seen == [True, False]


def test_a_cover_handed_over_directly_survives_the_window_opening(window, app):
    """The render script hands one in; a redraw must not wipe it."""
    pixmap = QPixmap(80, 80)
    pixmap.fill(QColor("#336699"))
    window.set_track(_track(), pixmap)
    window.show()
    app.processEvents()
    assert window.cover.isVisibleTo(window)
    assert not window.cover.pixmap().isNull()


def test_the_wheel_does_not_move_the_bar(bar, app):
    """It would move the song's mark without ever asking the player."""
    _shown_bar(bar, app)
    bar.setValue(50000)
    bar.wheelEvent(
        QWheelEvent(
            QPointF(10, 6),
            QPointF(10, 6),
            QPoint(0, 0),
            QPoint(0, 120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
    )
    assert bar.value() == 50000
    assert bar.focusPolicy() == Qt.FocusPolicy.NoFocus, "and the arrow keys never reach it"
