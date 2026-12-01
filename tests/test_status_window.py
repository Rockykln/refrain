"""The Status window for every state it can be in."""

from __future__ import annotations

import os
import sys
import time

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QEnterEvent,
    QFocusEvent,
    QFont,
    QHelpEvent,
    QImage,
    QMouseEvent,
    QPalette,
)
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractButton,
    QApplication,
    QLabel,
    QPushButton,
    QToolButton,
    QToolTip,
    QWidget,
)
from shiboken6 import Shiboken  # noqa: E402

from refrain.cover_art import image_path_for_url  # noqa: E402
from refrain.history import PAUSE_SHOWN_AFTER_S, HistoryEntry, HistorySnapshot  # noqa: E402
from refrain.service_status import DiscordStatus, LastfmStatus, StatusSnapshot  # noqa: E402
from refrain.sources.base import PlaybackStatus, TrackInfo  # noqa: E402
from refrain.ui import status_window as sw  # noqa: E402
from refrain.ui import tooltips  # noqa: E402
from refrain.ui.status_window import StatusWindow  # noqa: E402

COVER = "https://is1-ssl.mzstatic.example/image/glass-tides.jpg"
NOW = int(time.time())


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication(sys.argv)


@pytest.fixture
def window(app):
    w = StatusWindow()
    yield w
    w.hide()
    w.deleteLater()


def _playing(**kw) -> TrackInfo:
    base = {
        "source": "mpris",
        "title": "Glass Tides",
        "artist": "Neon Harbor",
        "album": "Low Light",
        "status": PlaybackStatus.PLAYING,
        "player": "Chromium",
    }
    return TrackInfo(**(base | kw))


def _history(now_playing=True, enabled=True, n=4, cover="") -> HistorySnapshot:
    songs = [
        HistoryEntry("Glass Tides", "Neon Harbor", "Low Light", "mpris", "Chromium", NOW, 0, cover),
        HistoryEntry("Paper Satellites", "Marlow Vance", "", "mpris", "Chromium", NOW - 300),
        HistoryEntry("Northbound", "The Quiet Hours", "", "bluetooth", "Phone", NOW - 600),
        HistoryEntry("Silk Road Radio", "Ilse Moreau", "", "mpris", "Brave", NOW - 900),
        HistoryEntry("Ferrous", "Oskar Lind", "", "mpris", "Zen", NOW - 1200, scrobbled=True),
    ][:n]
    return HistorySnapshot(entries=tuple(songs), now_playing=now_playing, enabled=enabled)


def test_nothing_playing_says_how_to_start(window):
    assert window.title.text() == "Nothing playing"
    assert "Apple Music" in window.hint.text()
    assert not window.hint.isHidden()
    assert window.artist.isHidden()
    assert not window.cover.pixmap().isNull()


def test_a_browser_playing_with_no_url_gets_a_troubleshooting_hint(window):
    window.set_track(TrackInfo(source="none", player="Vivaldi"))
    assert window.title.text() == "Nothing playing"
    assert not window.hint.isHidden()
    assert "Vivaldi" in window.hint.text()
    assert "Plasma" in window.hint.text()

    window.set_track(TrackInfo.empty())
    assert "Vivaldi" not in window.hint.text()
    assert "Apple Music" in window.hint.text()


def test_pausing_the_same_song_again_waits_again(window):
    """Resuming and pausing once more is a fresh pause, not a continuation
    of the first one — otherwise the second would be labelled at once."""
    window.set_track(_playing())
    window.set_playback(PlaybackStatus.PAUSED)
    window._paused_since -= PAUSE_SHOWN_AFTER_S
    window._refresh_song()
    assert "Paused" in window.source.text()
    window.set_playback(PlaybackStatus.PLAYING)
    assert "Paused" not in window.source.text()
    window.set_playback(PlaybackStatus.PAUSED)
    assert "Paused" not in window.source.text()


def test_the_current_song_with_its_source(window):
    window.set_track(_playing())
    assert window.title.text() == "Glass Tides"
    assert window.artist.text() == "Neon Harbor — Low Light"
    assert window.source.text() == "Apple Music Web · Chromium"
    assert window.hint.isHidden()
    window.set_playback(PlaybackStatus.PAUSED)
    # A track change reads as paused in passing, so the label waits.
    assert window.source.text() == "Apple Music Web · Chromium"
    window._paused_since -= PAUSE_SHOWN_AFTER_S
    window._refresh_song()
    assert window.source.text() == "Paused · Apple Music Web · Chromium"
    window.set_playback(PlaybackStatus.PAUSED)
    window.set_track(_playing(source="bluetooth", player="", artist="", album=""))
    assert window.source.text() == "Bluetooth"
    assert window.artist.isHidden()


def test_the_cover_comes_from_the_history(window):
    path = image_path_for_url(COVER)
    path.parent.mkdir(parents=True, exist_ok=True)
    image = QImage(120, 120, QImage.Format.Format_RGB32)
    image.fill(QColor("#3a6ea5"))
    image.save(str(path), "PNG")
    window.set_track(_playing())
    window.set_history(_history(cover=COVER))
    assert window._cover_url == COVER
    window.set_history(_history(cover=COVER))
    assert window._cover_url == COVER
    path.write_bytes(b"")
    window._cover_url = ""
    window.set_history(_history(cover=COVER))
    assert window._cover_url == ""


def test_a_broken_cover_file_falls_back_to_the_placeholder(window):
    path = image_path_for_url(COVER + "?broken")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"not an image")
    window.set_track(_playing())
    window.set_history(_history(cover=COVER + "?broken"))
    assert window._cover_url == ""


DISCORD = [
    (DiscordStatus.STARTING, "Checking…", "", "off"),
    (DiscordStatus.NOT_SET_UP, "Not set up yet", "Set up…", "warn"),
    (DiscordStatus.NO_CLIENT, "The Discord app isn't running", "", "warn"),
    (DiscordStatus.REJECTED, "Application ID rejected", "Fix…", "bad"),
    (
        DiscordStatus.NOT_LOGGED_IN,
        "Discord is open but not logged in. Log in to Discord to show your status.",
        "",
        "warn",
    ),
    (DiscordStatus.ERROR, "Discord isn't answering right now", "", "warn"),
    (DiscordStatus.READY, "Ready — waiting for music", "", "ok"),
    (DiscordStatus.SHOWING, "Visible on your profile", "", "ok"),
    (DiscordStatus.SHOWING_MINIMAL, "Showing “Listening to music”", "", "ok"),
    (DiscordStatus.PAUSED, "Showing the song as paused", "", "ok"),
    (DiscordStatus.PRIVACY_OFF, "Hidden — sharing is off", "", "off"),
]


@pytest.mark.parametrize(("state", "text", "button", "tone"), DISCORD)
def test_discord_line_and_its_one_action(window, state, text, button, tone):
    window.set_status(StatusSnapshot(state, "Invalid Client ID"))
    row = window.discord
    assert row.text.text() == text
    assert row.tone == tone
    assert row.button.isHidden() is (not button)
    assert row.button.text() == button
    assert row.text.toolTip() == "Invalid Client ID"


LASTFM = [
    (LastfmStatus.OFF, "", "Off", "Set up…", "off"),
    (
        LastfmStatus.CONNECTED_OFF,
        "",
        "Connected, but scrobbling is off",
        "Open Last.fm settings…",
        "off",
    ),
    (LastfmStatus.NOT_CONNECTED, "", "Not connected yet", "Set up…", "warn"),
    (LastfmStatus.SCROBBLING, "refrain_demo", "Scrobbling as refrain_demo", "", "ok"),
    (LastfmStatus.SCROBBLING, "", "Scrobbling", "", "ok"),
    (LastfmStatus.WAITING, "2", "2 scrobble(s) waiting to be sent", "", "warn"),
    (LastfmStatus.WAITING, "x", "0 scrobble(s) waiting to be sent", "", "warn"),
    (LastfmStatus.EXPIRED, "", "Sign-in expired", "Reconnect…", "bad"),
    (LastfmStatus.PAUSED, "", "Paused — sharing is off", "", "off"),
]


@pytest.mark.parametrize(("state", "detail", "text", "button", "tone"), LASTFM)
def test_lastfm_line_and_its_one_action(window, state, detail, text, button, tone):
    window.set_status(StatusSnapshot(DiscordStatus.READY, "", state, detail))
    row = window.lastfm
    assert row.text.text() == text
    assert row.tone == tone
    assert row.button.isHidden() is (not button)


def test_action_buttons_ask_for_the_right_settings_page(window):
    asked = []
    window.settingsRequested.connect(asked.append)
    window.set_status(StatusSnapshot(DiscordStatus.REJECTED, "", LastfmStatus.EXPIRED))
    window.discord.button.click()
    window.lastfm.button.click()
    window.settings_btn.click()
    assert asked == ["discord", "lastfm", ""]


def test_colours_follow_a_dark_palette(window):
    palette = QPalette(window.palette())
    palette.setColor(QPalette.ColorRole.Window, QColor("#202326"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#fcfcfc"))
    window.setPalette(palette)
    window.set_status(StatusSnapshot(DiscordStatus.SHOWING))
    assert window.discord.dot.color.name() == sw._TONES["ok"][1]
    window.setPalette(QApplication.palette())
    window.set_status(StatusSnapshot(DiscordStatus.REJECTED))
    assert window.discord.dot.color.name() == sw._TONES["bad"][0]


def test_recently_played_leaves_out_the_song_on_now(window):
    window.set_history(_history(n=5))
    rows = [window.recent_rows.itemAt(i).widget() for i in range(window.recent_rows.count())]
    assert [r.entry.title for r in rows] == [
        "Paper Satellites",
        "Northbound",
        "Silk Road Radio",
        "Ferrous",
    ]  # five entries, one of them playing now
    assert window.recent_empty.isHidden()
    assert not window.show_all.isHidden()
    window.set_history(_history(now_playing=False, n=5))
    rows = [window.recent_rows.itemAt(i).widget() for i in range(window.recent_rows.count())]
    assert rows[0].entry.title == "Glass Tides"


def test_empty_history_invites_and_a_disabled_one_says_so(window):
    window.set_history(HistorySnapshot())
    assert not window.recent_empty.isHidden()
    assert window.show_all.isHidden()
    assert window.recent_off.isHidden()
    window.set_history(_history(enabled=False))
    assert not window.recent_box.isHidden()
    assert "off" in window.recent_empty.text()
    assert not window.recent_off.isHidden()


def test_a_recent_song_opens_in_its_browser_and_show_all_opens_the_history(window, monkeypatch):
    opened, asked = [], []
    monkeypatch.setattr(
        sw, "confirm_and_open", lambda parent, url, player: opened.append((url, player))
    )
    window.historyRequested.connect(lambda: asked.append(True))
    window.set_history(_history(n=5))
    rows = [window.recent_rows.itemAt(i).widget() for i in range(window.recent_rows.count())]
    for row, button in ((rows[0], Qt.MouseButton.LeftButton), (rows[1], Qt.MouseButton.LeftButton)):
        event = QMouseEvent(
            QEvent.Type.MouseButtonRelease,
            QPointF(5, 5),
            QPointF(5, 5),
            button,
            button,
            Qt.KeyboardModifier.NoModifier,
        )
        row.mouseReleaseEvent(event)
    right = QMouseEvent(
        QEvent.Type.MouseButtonRelease,
        QPointF(5, 5),
        QPointF(5, 5),
        Qt.MouseButton.RightButton,
        Qt.MouseButton.RightButton,
        Qt.KeyboardModifier.NoModifier,
    )
    rows[0].mouseReleaseEvent(right)
    window.show_all.click()
    assert opened[0][0].startswith("https://music.apple.com/search?term=")
    assert opened[0][1] == "Chromium"
    assert opened[1][1] == ""
    assert asked == [True]


def test_scrobbled_songs_carry_a_tick(window):
    window.set_history(_history(now_playing=False, n=5))
    window.set_history(
        HistorySnapshot(entries=(HistoryEntry("Ferrous", "Oskar Lind", scrobbled=True),))
    )
    row = window.recent_rows.itemAt(0).widget()
    assert any(child.text() == "✓" for child in row.findChildren(type(window.version)))


def test_pause_sharing_is_labelled_for_what_it_does(window):
    asked = []
    window.sharingToggled.connect(asked.append)
    assert window.sharing_btn.text() == "Pause sharing"
    assert "stop scrobbling" in window.sharing_btn.toolTip()
    window.sharing_btn.click()
    window.set_sharing_paused(True)
    assert window.sharing_btn.text() == "Resume sharing"
    window.sharing_btn.click()
    assert asked == [True, False]


def test_an_update_shows_a_hint_with_its_button(window):
    assert window.update_row.isHidden()
    asked = []
    window.updateRequested.connect(lambda: asked.append(True))
    window.set_update_available("0.6.0")
    assert not window.update_row.isHidden()
    assert window.update_text.text() == "Refrain 0.6.0 is available."
    window.update_btn.click()
    assert asked == [True]


def test_after_the_wizard_it_says_youre_all_set_once(window):
    window.set_status(StatusSnapshot(DiscordStatus.READY))
    window.set_welcome(True)
    assert not window.banner.isHidden()
    assert "You're all set." in window.banner.text()
    window.present()
    window.hide()
    assert window.banner.isHidden()


def test_no_youre_all_set_while_discord_is_not_set_up(window):
    window.set_status(StatusSnapshot(DiscordStatus.NOT_SET_UP))
    window.set_welcome(True)
    assert window.banner.isHidden()


def test_size_and_place_are_remembered(app):
    first = StatusWindow()
    first.resize(460, 520)
    first.show()
    first.hide()
    assert sw.geometry_path().exists()
    second = StatusWindow()
    assert (second.width(), second.height()) == (460, 520)


def test_an_unreadable_geometry_file_is_ignored(app):
    sw.geometry_path().parent.mkdir(parents=True, exist_ok=True)
    sw.geometry_path().write_text("{not json", encoding="utf-8")
    StatusWindow()


def test_a_geometry_that_cannot_be_saved_is_only_logged(window, monkeypatch, caplog, tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("")
    monkeypatch.setattr(sw, "geometry_path", lambda: blocker / "status-window.json")
    import logging

    with caplog.at_level(logging.DEBUG, logger="refrain.ui.status_window"):
        window.show()
        window.hide()
    assert "Could not remember" in caplog.text


def test_a_theme_change_repaints_everything(window):
    window.set_track(_playing())
    window._cover_url = "stale"
    window.setPalette(QPalette(QColor("#303030")))
    assert window._cover_url == ""


def test_the_window_paints_its_status_dots(window):
    window.set_status(StatusSnapshot(DiscordStatus.SHOWING))
    window.resize(420, 440)
    assert not window.grab().isNull()


def test_the_elapsed_time_only_shows_up_with_a_real_position_and_duration(window):
    window.set_track(_playing())
    window.set_progress(65_000, 200_000)
    assert window.elapsed.text() == "1:05 / 3:20"
    assert not window.elapsed.isHidden()
    window.set_progress(0, 0)
    assert window.elapsed.isHidden()
    window.set_progress(-1, 200_000)
    assert window.elapsed.isHidden()


def test_an_estimated_time_carries_a_tilde_until_a_real_one_returns(window):
    window.set_track(_playing())
    window.set_progress_estimated(True)
    window.set_progress(68_000, 200_000)
    assert window.elapsed.text() == "~1:08 / 3:20"
    assert window.elapsed.toolTip() == "Estimated from where the song was before Refrain restarted"
    window.set_progress_estimated(False)
    window.set_progress(69_000, 200_000)
    assert (window.elapsed.text(), window.elapsed.toolTip()) == ("1:09 / 3:20", "")


def test_a_cover_pushed_in_live_shows_up_even_without_a_history_entry(window):
    path = image_path_for_url(COVER)
    path.parent.mkdir(parents=True, exist_ok=True)
    image = QImage(120, 120, QImage.Format.Format_RGB32)
    image.fill(QColor("#3a6ea5"))
    image.save(str(path), "PNG")
    window.set_track(_playing())
    window.set_cover(COVER)
    assert window._cover_url == COVER


def test_the_cover_is_decoded_for_the_screen_not_for_a_window_still_hidden(window, monkeypatch):
    """Before the compositor maps it, a window reports 1.0 whatever its screen does."""
    monkeypatch.setattr(type(window), "devicePixelRatioF", lambda _self: 1.0)
    monkeypatch.setattr(type(window.screen()), "devicePixelRatio", lambda _self: 2.0)
    assert window._cover_dpr() == 2.0


def test_without_a_screen_the_window_is_all_there_is_to_go_on(window, monkeypatch):
    monkeypatch.setattr(type(window), "screen", lambda _self: None)
    monkeypatch.setattr(type(window), "devicePixelRatioF", lambda _self: 1.5)
    assert window._cover_dpr() == 1.5


def test_a_screen_that_scales_differently_has_the_cover_decoded_again(window, monkeypatch):
    path = image_path_for_url(COVER)
    path.parent.mkdir(parents=True, exist_ok=True)
    image = QImage(240, 240, QImage.Format.Format_RGB32)
    image.fill(QColor("#3a6ea5"))
    image.save(str(path), "PNG")
    window.set_track(_playing())
    sizes = []
    real = sw._read_scaled
    monkeypatch.setattr(sw, "_read_scaled", lambda p, px: sizes.append(px) or real(p, px))
    monkeypatch.setattr(type(window), "_cover_dpr", lambda _self: 1.0)
    window.set_cover(COVER)
    monkeypatch.setattr(type(window), "_cover_dpr", lambda _self: 2.0)
    window.changeEvent(QEvent(QEvent.Type.DevicePixelRatioChange))
    assert sizes == [sw._COVER_PX, sw._COVER_PX * 2]


def test_a_cover_shows_from_the_fetcher_s_own_file(window, tmp_path):
    """With the history off the image never reaches the cache, so the window
    has to take the file the fetcher is still holding."""
    assert not image_path_for_url(COVER).exists()
    held = tmp_path / "held.png"
    image = QImage(120, 120, QImage.Format.Format_RGB32)
    image.fill(QColor("#3a6ea5"))
    image.save(str(held), "PNG")
    window.set_track(_playing())

    window.set_cover(COVER)
    assert window._cover_url == ""

    window.set_cover(COVER, str(held))
    assert window._cover_url == COVER


def test_a_title_too_wide_for_the_window_scrolls_twice_then_settles_elided(window, monkeypatch):
    """The marquee shows the full title twice before falling back to the elided line."""
    window.show()
    fake_now = [1000.0]
    monkeypatch.setattr(sw.time, "monotonic", lambda: fake_now[0])
    window.set_track(_playing(title="Marlow Vance and the Wandering Radio Orchestra"))
    title = window.title
    title.resize(60, title.height())
    assert title._timer.isActive(), "the full title does not fit at this width"

    title._step()  # still inside the opening pause
    assert title._offset == 0.0

    fake_now[0] = title._hold_until
    title._step()
    assert title._offset > 0
    assert not title.grab().isNull()  # the scrolled paint path runs without error

    for _ in range(5000):
        if not title._timer.isActive():
            break
        if fake_now[0] < title._hold_until:
            fake_now[0] = title._hold_until
        title._step()
    assert not title._timer.isActive(), "scrolling stops on its own after two passes"
    assert title._offset == 0.0
    assert title.text().endswith("…")


def test_scrolling_gives_up_early_if_the_title_stops_overflowing_mid_scroll(window, monkeypatch):
    """A live font-size change can shrink the text without a resize event."""
    window.show()
    fake_now = [1000.0]
    monkeypatch.setattr(sw.time, "monotonic", lambda: fake_now[0])
    window.set_track(_playing(title="Marlow Vance and the Wandering Radio Orchestra"))
    title = window.title
    title.resize(60, title.height())
    fake_now[0] = title._hold_until
    title._step()
    assert title._offset > 0

    tiny = QFont(title.font())
    tiny.setPointSize(1)
    title.setFont(tiny)
    fake_now[0] = title._hold_until
    title._step()
    assert not title._timer.isActive()
    assert title._offset == 0.0


def test_a_crash_report_is_offered_in_the_window_and_opens_once(window, monkeypatch, tmp_path):
    report = tmp_path / "crash.log"
    report.write_text("Fatal Python error: Segmentation fault\n")
    opened = []
    monkeypatch.setattr(
        sw.QDesktopServices, "openUrl", lambda url: opened.append(url.toLocalFile())
    )
    window.set_crash_report(report)
    assert not window.banner.isHidden()
    assert "crash.log" in window.banner.text()
    window._on_banner_link("crash")
    assert opened == [str(report)]
    assert window.banner.isHidden()


def test_the_hover_delay_comes_from_the_config(window):
    sw.set_hover_delay(0)  # off
    window.set_history(_history(n=3))
    row = window.recent_rows.itemAt(0).widget()
    row.enterEvent(QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
    assert row._hover.isActive() is False
    sw.set_hover_delay(2500)
    window.set_history(_history(n=3))
    row = window.recent_rows.itemAt(0).widget()
    row.enterEvent(QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
    assert row._hover.isActive() is True and row._hover.interval() == 2500
    sw.set_hover_delay(1500)


def test_a_recent_row_only_scrolls_after_a_moment_of_hovering(window):
    window.set_history(_history(n=3))
    row = window.recent_rows.itemAt(0).widget()
    assert row._hover.isActive() is False
    row.enterEvent(QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
    assert row._hover.isActive() is True
    assert row._hover.interval() == sw._hover_ms
    row.leaveEvent(QEvent(QEvent.Type.Leave))
    assert row._hover.isActive() is False


def test_a_recent_song_is_underlined_only_while_the_mouse_is_on_it(window):
    window.set_history(_history(n=3))
    row, other = (window.recent_rows.itemAt(i).widget() for i in range(2))
    assert row.title.font().underline() is False
    row.enterEvent(QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
    assert row.title.font().underline() is True
    assert row.when.font().underline() is False
    assert other.title.font().underline() is False
    row.leaveEvent(QEvent(QEvent.Type.Leave))
    assert row.title.font().underline() is False


def test_a_recent_song_is_underlined_even_with_hover_scrolling_off(window):
    sw.set_hover_delay(0)
    try:
        window.set_history(_history(n=3))
        row = window.recent_rows.itemAt(0).widget()
        row.enterEvent(QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
        assert row.title.font().underline() is True
    finally:
        sw.set_hover_delay(1500)


def test_the_playing_title_scrolls_once_when_the_mouse_arrives(window):
    window.title.setText("A title far too long for any window this size to show at once")
    window.title.resize(60, 20)
    window.title.show()
    window.title.enterEvent(QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
    assert window.title._passes == 1


def test_no_button_opens_with_the_focus_but_tab_still_reaches_them(window, app):
    window.present()
    for _ in range(3):
        app.processEvents()
    assert window.focusWidget() is window
    window.focusNextChild()
    assert isinstance(window.focusWidget(), QAbstractButton)


def test_a_window_with_no_room_left_shows_no_songs(window):
    window.set_history(_history(n=5))
    window.recent_box.resize(window.recent_box.width(), 10)  # nothing left over
    assert window._fits() == 0


def test_songs_keep_their_full_height_once_a_track_shows_up(window, app):
    """The cover and controls push the list down; it must drop a row, not squeeze them all."""
    many = HistorySnapshot(
        entries=tuple(
            HistoryEntry(f"Song {i}", "Marlow Vance", "", "mpris", "Chromium", NOW - 60 * i)
            for i in range(12)
        ),
        now_playing=False,
        enabled=True,
    )
    window.resize(520, 520)
    window.show()
    window.set_history(many)
    for _ in range(3):
        app.processEvents()
    window.set_track(_playing())
    for _ in range(3):
        app.processEvents()
    rows = [window.recent_rows.itemAt(i).widget() for i in range(window.recent_rows.count())]
    assert rows
    assert [r.height() for r in rows] == [r.sizeHint().height() for r in rows]


def test_a_short_recent_list_stays_together_at_the_top(window, app):
    """Two songs in a tall window sit one under the other, not spread over the height."""
    window.resize(520, 900)
    window.show()
    window.set_history(_history(n=3))
    for _ in range(3):  # new rows start at Qt's default size until the layout runs
        app.processEvents()
    rows = window.recent_rows
    assert rows.count() == 2
    for i in range(rows.count()):
        row = rows.itemAt(i).widget()
        assert row.height() <= row.sizeHint().height() + 2


def _open_tooltip(widget) -> QWidget | None:
    pos = QPoint(5, 5)
    QApplication.sendEvent(widget, QHelpEvent(QEvent.Type.ToolTip, pos, widget.mapToGlobal(pos)))
    tips = [w for w in QApplication.topLevelWidgets() if w.objectName() == "qtooltip_label"]
    return tips[-1] if tips else None


def test_a_rebuilt_list_leaves_an_open_tooltip_alone(window):
    # Qt parents a tooltip to its widget; a row deleted with its tooltip open
    # then destroys a visible Wayland window, which Qt 6.11 can crash on.
    window.show()
    for pick in ("row", "tick"):
        window.set_history(_history(now_playing=False, n=5))
        rows = [window.recent_rows.itemAt(i).widget() for i in range(window.recent_rows.count())]
        widget = rows[0]
        if pick == "tick":
            widget = next(c for c in rows[-1].findChildren(QLabel) if c.text() == "✓")
        tip = _open_tooltip(widget)
        assert tip is not None and tip.isVisible()
        assert tip.parentWidget() is window
        window.set_history(_history(now_playing=False, n=5))
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        assert Shiboken.isValid(tip) and tip.isVisible()
        QToolTip.hideText()
        tip.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


class _ToolTipSpy:
    """What a label asks Qt to show, without waiting for Qt's hide timer."""

    def __init__(self):
        self.calls: list[str] = []

    def showText(self, _pos, text, _owner, _rect):
        self.calls.append(text)

    def hideText(self):
        self.calls.append("")


@pytest.fixture
def tooltip_spy(monkeypatch):
    spy = _ToolTipSpy()
    monkeypatch.setattr(tooltips, "QToolTip", spy)
    return spy


def _hover(label, x) -> None:
    pos = QPoint(x, label.height() // 2)
    QApplication.sendEvent(label, QHelpEvent(QEvent.Type.ToolTip, pos, label.mapToGlobal(pos)))


def test_a_service_state_explains_itself_only_over_its_text(window, app, tooltip_spy):
    # The row stretches the state label across the window; the empty space
    # beside the words is not part of the state.
    window.show()
    window.set_status(StatusSnapshot(DiscordStatus.SHOWING, "discord-ipc-0"))
    for _ in range(3):
        app.processEvents()
    label = window.discord.text
    written = tooltips.text_rect(label)
    assert label.width() > written.width() + 20
    _hover(label, written.width() // 2)
    _hover(label, label.width() - 5)
    assert tooltip_spy.calls == ["discord-ipc-0", ""]


def test_the_estimated_time_explains_itself_only_over_the_time(window, app, tooltip_spy):
    window.show()
    window.set_track(_playing())
    window.set_progress_estimated(True)
    window.set_progress(45_000, 196_000)
    for _ in range(3):
        app.processEvents()
    label = window.elapsed
    written = tooltips.text_rect(label)
    assert label.width() > written.width() + 20
    _hover(label, written.width() // 2)
    _hover(label, label.width() - 5)
    assert [bool(call) for call in tooltip_spy.calls] == [True, False]
    assert tooltip_spy.calls[0].startswith("Estimated")


def test_a_wrapped_state_keeps_its_tooltip_on_both_lines(window, app, tooltip_spy):
    window.show()
    window.set_status(StatusSnapshot(DiscordStatus.NOT_LOGGED_IN, "Error Code: 1000"))
    for _ in range(3):
        app.processEvents()
    label = window.discord.text
    written = tooltips.text_rect(label)
    assert written.height() > label.fontMetrics().height()
    _hover(label, 5)
    assert tooltip_spy.calls == ["Error Code: 1000"]


def test_a_right_to_left_title_scrolls_from_its_own_end(app, monkeypatch):
    """Painting by hand skips the direction Qt would pick for a label."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPainter

    from refrain.ui.status_window import _Line, starts_rtl

    assert starts_rtl("שיר ארוך מאוד") is True
    assert starts_rtl("A long song title") is False
    assert starts_rtl("1234 שיר") is True  # digits carry no direction of their own
    assert starts_rtl("") is False

    seen: list[int] = []
    real = QPainter.drawText

    def spy(self, rect, flags, text):
        seen.append(flags)
        return real(self, rect, flags, text)

    monkeypatch.setattr(QPainter, "drawText", spy)

    def flags_for(text: str) -> int:
        seen.clear()
        line = _Line(text)
        line.resize(120, 20)
        line._timer.start()  # paintEvent only draws by hand while scrolling
        line.render(line.grab())
        line._timer.stop()
        line.deleteLater()
        assert seen, "the line never painted by hand"
        return seen[-1]

    ltr = flags_for("A song title far too long to fit into this narrow line here")
    rtl = flags_for("שיר עברי ארוך מאוד שלא נכנס בשורה הזאת בכלל")
    assert ltr & int(Qt.AlignmentFlag.AlignLeft)
    assert not (ltr & int(Qt.AlignmentFlag.AlignRight))
    assert rtl & int(Qt.AlignmentFlag.AlignRight)
    assert not (rtl & int(Qt.AlignmentFlag.AlignLeft))


# Reaching a recently played row without a mouse


def _first_recent_row(window):
    window.set_history(_history(n=5))
    return window.recent_rows.itemAt(0).widget()


def test_a_recent_row_can_be_reached_and_named_without_a_mouse(window):
    row = _first_recent_row(window)
    assert row.focusPolicy() == Qt.FocusPolicy.StrongFocus
    assert row.entry.title in row.accessibleName()
    assert row.entry.artist in row.accessibleName()


@pytest.mark.parametrize("key", [Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space])
def test_enter_on_a_focused_recent_row_opens_the_song(window, monkeypatch, key):
    opened = []
    monkeypatch.setattr(
        "refrain.ui.status_window.confirm_and_open",
        lambda parent, url, player="": opened.append(url),
    )
    row = _first_recent_row(window)
    QTest.keyClick(row, key)
    assert len(opened) == 1


def test_another_key_on_a_recent_row_opens_nothing(window, monkeypatch):
    opened = []
    monkeypatch.setattr(
        "refrain.ui.status_window.confirm_and_open",
        lambda parent, url, player="": opened.append(url),
    )
    row = _first_recent_row(window)
    QTest.keyClick(row, Qt.Key.Key_A)
    assert opened == []


def test_the_underline_follows_focus_and_survives_the_mouse_leaving(window, monkeypatch):
    row = _first_recent_row(window)
    assert not row.title.font().underline()
    row.focusInEvent(QFocusEvent(QEvent.Type.FocusIn, Qt.FocusReason.TabFocusReason))
    assert row.title.font().underline()
    # The pointer leaving must not undo what the keyboard set.
    monkeypatch.setattr(type(row), "hasFocus", lambda self: True)
    row.leaveEvent(QEvent(QEvent.Type.Leave))
    assert row.title.font().underline()


def test_the_underline_goes_when_focus_leaves_and_the_mouse_is_elsewhere(window):
    row = _first_recent_row(window)
    row.focusInEvent(QFocusEvent(QEvent.Type.FocusIn, Qt.FocusReason.TabFocusReason))
    row.focusOutEvent(QFocusEvent(QEvent.Type.FocusOut, Qt.FocusReason.TabFocusReason))
    assert not row.title.font().underline()


def test_the_keyboard_keeps_its_place_when_the_list_is_rebuilt(window, monkeypatch):
    window.set_history(_history(n=5))
    rows = [window.recent_rows.itemAt(i).widget() for i in range(window.recent_rows.count())]
    chosen = rows[1]
    # Offscreen the window is never active, so focusWidget() has to be told.
    monkeypatch.setattr(type(window), "focusWidget", lambda self: chosen)
    landed = []
    monkeypatch.setattr(sw._RecentRow, "setFocus", lambda self, *a: landed.append(self))

    window._refresh_recent()

    assert [r.entry.title for r in landed] == [chosen.entry.title]
    assert landed[0] is not chosen  # a new row, standing for the same song


def test_tab_reaches_the_songs_where_they_sit(window):
    """Rebuilt last, the rows would otherwise come after the buttons below them."""
    window.set_history(_history(n=5, now_playing=False))
    rows = [window.recent_rows.itemAt(i).widget() for i in range(window.recent_rows.count())]
    assert len(rows) == 5

    order = []
    node = window.show_all
    for _ in range(len(rows) + 1):
        node = node.nextInFocusChain()
        order.append(node)

    assert order[: len(rows)] == rows
    assert order[len(rows)] is window.sharing_btn


def test_nothing_is_focused_when_the_keyboard_was_elsewhere(window, monkeypatch):
    window.set_history(_history(n=5))
    monkeypatch.setattr(type(window), "focusWidget", lambda self: window.show_all)
    landed = []
    monkeypatch.setattr(sw._RecentRow, "setFocus", lambda self, *a: landed.append(self))

    window._refresh_recent()

    assert landed == []


def test_firefox_without_a_url_is_not_told_to_install_plasma(window):
    """It publishes the tab itself, so that advice cannot be the cure."""
    window.set_track(TrackInfo(source="none", player="Mozilla firefox-esr"))
    hint = window.hint.text()
    assert "Mozilla firefox-esr" in hint
    assert "Plasma" not in hint
    assert "page address" in hint


def test_the_placeholder_cover_is_the_logo_on_its_own(app):
    """No tinted box behind it, and the logo at its own colours."""
    from refrain.ui.status_window import _COVER_PX, _placeholder

    image = _placeholder(_COVER_PX, 1.0).toImage()
    corners = ((0, 0), (image.width() - 1, 0), (0, image.height() - 1))
    assert [image.pixelColor(x, y).alpha() for x, y in corners] == [0, 0, 0]
    alphas = {
        image.pixelColor(x, y).alpha() for x in range(image.width()) for y in range(image.height())
    }
    assert max(alphas) == 255


def test_a_working_service_line_is_not_greyed_in_while_the_window_waits(window):
    """A refresh with the window unfocused used to bake the dim colour in.

    QWidget.palette() hands out the inactive group then — on GTK themes a
    grey — and the colour written back from it landed in every group, so
    the line stayed grey once the window had the focus again.
    """
    active, inactive = QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive
    unfocused = QPalette()
    unfocused.setColor(active, QPalette.ColorRole.WindowText, QColor("#000000"))
    unfocused.setColor(inactive, QPalette.ColorRole.WindowText, QColor("#929595"))
    unfocused.setCurrentColorGroup(inactive)

    window.discord.show("Visible on your profile", "ok", unfocused, "", "")
    line = window.discord.text.palette().color(active, QPalette.ColorRole.WindowText)
    assert line == window.palette().color(active, QPalette.ColorRole.WindowText)
    assert line.name() != "#929595"

    # A line that is off is dimmed on purpose, and by its own rule.
    window.discord.show("Hidden — sharing is off", "off", unfocused, "", "")
    off = window.discord.text.palette().color(active, QPalette.ColorRole.WindowText)
    assert off != line
    assert off.name() != "#929595"


def test_the_quiet_buttons_react_to_the_mouse_like_the_github_mark(window):
    """A flat push button draws no frame under the mouse; a tool button does."""
    assert isinstance(window.show_all, QToolButton)
    assert window.show_all.autoRaise()
    assert window.github_btn.autoRaise()


def test_no_button_in_the_window_is_flat(window):
    """Caught three buttons the first pass missed — the rule holds for all of them."""
    window.recent_off.setVisible(True)
    window.discord.show("Not running", "off", window.palette(), "Set up", "discord")
    flat = [b.text() for b in window.findChildren(QPushButton) if b.isFlat()]
    assert flat == []
    assert window.recent_off.autoRaise()
    assert window.discord.button.autoRaise()


def test_the_remaster_tag_is_left_off_the_song_lines(window):
    """What is shown drops it; what the window holds on to does not."""
    track = _playing(
        title="Glass Tides (2016 Remastered)",
        album="Low Light (Deluxe Edition) [Remastered]",
    )
    window.set_track(track)
    assert window.title._full == "Glass Tides"
    assert window.artist._full == "Neon Harbor — Low Light (Deluxe Edition)"
    assert window._track.title == "Glass Tides (2016 Remastered)"


def test_an_edit_keeps_its_name_on_the_song_lines(window):
    window.set_track(_playing(title="Glass Tides (Radio Edit)"))
    assert window.title._full == "Glass Tides (Radio Edit)"
