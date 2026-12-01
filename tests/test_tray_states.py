"""Tray menu, tooltip and icon states the user sees for each daemon update."""

from __future__ import annotations

import os
import sys

import pytest

pytest.importorskip("PySide6")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QColor, QIcon, QPalette  # noqa: E402
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QWidget  # noqa: E402

from refrain.service_status import DiscordStatus, LastfmStatus, StatusSnapshot  # noqa: E402
from refrain.sources.base import PlaybackStatus, TrackInfo  # noqa: E402
from refrain.ui import tray as tray_mod  # noqa: E402
from refrain.ui.tray import TrayIcon, TrayState  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication(sys.argv)


@pytest.fixture
def tray(app):
    return TrayIcon()


def _track(**kw):
    base = {"source": "mpris", "title": "Glass Tides", "status": PlaybackStatus.PLAYING}
    base.update(kw)
    return TrackInfo(**base)


class _Hints:
    def __init__(self, value):
        self._value = value

    def colorScheme(self):
        if isinstance(self._value, Exception):
            raise self._value
        return self._value


@pytest.mark.parametrize(
    "value,expected",
    [(Qt.ColorScheme.Dark, "dark"), (Qt.ColorScheme.Light, "light")],
)
def test_color_scheme_follows_the_style_hint(app, monkeypatch, value, expected):
    monkeypatch.setattr(tray_mod.QGuiApplication, "styleHints", lambda: _Hints(value))
    assert tray_mod._detect_color_scheme() == expected


@pytest.mark.parametrize("text,expected", [("#f0f0f0", "dark"), ("#202020", "light")])
def test_color_scheme_falls_back_to_the_text_colour_when_the_hint_fails(
    app, monkeypatch, text, expected
):
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.WindowText, QColor(text))
    monkeypatch.setattr(
        tray_mod.QGuiApplication, "styleHints", lambda: _Hints(RuntimeError("no hint"))
    )
    monkeypatch.setattr(tray_mod.QGuiApplication, "palette", lambda: palette)
    assert tray_mod._detect_color_scheme() == expected


def _glyphs(tray):
    return {s: os.path.basename(p) for s, p in tray._build_icons().items()}


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_icon_is_white_by_default_whatever_the_theme(app, monkeypatch, scheme):
    monkeypatch.setattr(tray_mod, "_detect_color_scheme", lambda: scheme)
    tray = TrayIcon()
    monkeypatch.setattr(tray_mod, "QIcon", lambda path: path)
    assert _glyphs(tray) == {
        TrayState.PLAYING: "tray-playing.svg",
        TrayState.PAUSED: "tray-paused.svg",
        TrayState.STOPPED: "tray-stopped.svg",
        TrayState.OFFLINE: "tray-offline.svg",
        TrayState.PRIVATE: "tray-private.svg",
    }


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_black_icon_stays_black_whatever_the_theme(app, monkeypatch, scheme):
    monkeypatch.setattr(tray_mod, "_detect_color_scheme", lambda: scheme)
    tray = TrayIcon(icon="black")
    monkeypatch.setattr(tray_mod, "QIcon", lambda path: path)
    assert _glyphs(tray) == {
        TrayState.PLAYING: "tray-playing-dark.svg",
        TrayState.PAUSED: "tray-paused-dark.svg",
        TrayState.STOPPED: "tray-stopped-dark.svg",
        TrayState.OFFLINE: "tray-offline-dark.svg",
        TrayState.PRIVATE: "tray-private-dark.svg",
    }


@pytest.mark.parametrize(
    "scheme,glyph", [("light", "tray-playing-dark.svg"), ("dark", "tray-playing.svg")]
)
def test_an_auto_icon_follows_the_theme(app, monkeypatch, scheme, glyph):
    monkeypatch.setattr(tray_mod, "_detect_color_scheme", lambda: scheme)
    tray = TrayIcon(icon="auto")
    monkeypatch.setattr(tray_mod, "QIcon", lambda path: path)
    assert _glyphs(tray)[TrayState.PLAYING] == glyph


def _shown_state(tray, monkeypatch):
    monkeypatch.setattr(tray_mod, "QIcon", lambda path: path)
    tray._icons = tray._build_icons()
    shown = []
    monkeypatch.setattr(tray._tray, "setIcon", shown.append)
    return shown


def test_pausing_sharing_crosses_the_glyph_out(tray, monkeypatch):
    tray.set_status(PlaybackStatus.PLAYING)
    shown = _shown_state(tray, monkeypatch)
    tray.set_sharing_paused(True)
    assert [os.path.basename(p) for p in shown] == ["tray-private.svg"]
    tray.set_sharing_paused(False)
    assert os.path.basename(shown[-1]) == "tray-playing.svg"


@pytest.mark.parametrize(
    "state",
    [
        DiscordStatus.NOT_SET_UP,
        DiscordStatus.REJECTED,
        DiscordStatus.NOT_LOGGED_IN,
        DiscordStatus.ERROR,
    ],
)
def test_a_discord_the_music_cannot_fix_turns_the_glyph_red(tray, monkeypatch, state):
    tray.set_status(PlaybackStatus.PLAYING)
    shown = _shown_state(tray, monkeypatch)
    tray.set_service_status(StatusSnapshot(state))
    assert os.path.basename(shown[-1]) == "tray-offline.svg"


@pytest.mark.parametrize(
    "state",
    [
        DiscordStatus.NO_CLIENT,
        DiscordStatus.STARTING,
        DiscordStatus.READY,
        DiscordStatus.SHOWING,
        DiscordStatus.SHOWING_MINIMAL,
        DiscordStatus.PAUSED,
        DiscordStatus.PRIVACY_OFF,
    ],
)
def test_discord_merely_closed_or_quiet_leaves_the_music_showing(tray, monkeypatch, state):
    """A red icon every time Discord is shut would say nothing."""
    tray.set_status(PlaybackStatus.PLAYING)
    shown = _shown_state(tray, monkeypatch)
    tray.set_service_status(StatusSnapshot(state))
    assert os.path.basename(shown[-1]) == "tray-playing.svg"


def test_paused_sharing_outranks_a_broken_discord(tray, monkeypatch):
    """Switched off on purpose, so "Discord isn't answering" is no news."""
    tray.set_status(PlaybackStatus.PLAYING)
    tray.set_service_status(StatusSnapshot(DiscordStatus.ERROR))
    shown = _shown_state(tray, monkeypatch)
    tray.set_sharing_paused(True)
    assert os.path.basename(shown[-1]) == "tray-private.svg"
    tray.set_sharing_paused(False)
    assert os.path.basename(shown[-1]) == "tray-offline.svg"


def test_a_song_change_does_not_paint_over_a_warning(tray, monkeypatch):
    tray.set_service_status(StatusSnapshot(DiscordStatus.NOT_SET_UP))
    shown = _shown_state(tray, monkeypatch)
    tray.set_status(PlaybackStatus.PLAYING)
    assert os.path.basename(shown[-1]) == "tray-offline.svg"


def test_every_tray_state_has_a_glyph_for_both_panels():
    from refrain.paths import assets_dir

    icons_dir = assets_dir() / "icons"
    missing = [
        name
        for state in TrayState
        for name in (f"tray-{state.value}.svg", f"tray-{state.value}-dark.svg")
        if not (icons_dir / name).is_file()
    ]
    assert missing == []


def test_switching_the_icon_redraws_it_for_the_current_state(app, monkeypatch):
    tray = TrayIcon()
    tray.set_status(PlaybackStatus.PAUSED)
    monkeypatch.setattr(tray_mod, "QIcon", lambda path: path)
    shown = []
    monkeypatch.setattr(tray._tray, "setIcon", shown.append)
    tray.set_icon("black")
    tray.set_icon("black")
    assert [os.path.basename(p) for p in shown] == ["tray-paused-dark.svg"]


def test_theme_change_redraws_an_auto_icon_for_the_current_state(app, monkeypatch):
    tray = TrayIcon(icon="auto")
    tray.set_status(PlaybackStatus.PLAYING)
    shown = []
    monkeypatch.setattr(tray._tray, "setIcon", shown.append)
    monkeypatch.setattr(tray_mod, "_detect_color_scheme", lambda: "dark")
    tray._on_color_scheme_changed()
    assert shown == [tray._icons[TrayState.PLAYING]]


def test_theme_change_leaves_a_fixed_icon_alone(tray, monkeypatch):
    shown = []
    monkeypatch.setattr(tray._tray, "setIcon", shown.append)
    tray._on_color_scheme_changed()
    assert shown == []


def test_left_click_opens_the_status_window_and_middle_click_toggles_playback(tray):
    opened, toggled = [], []
    tray.statusRequested.connect(lambda: opened.append(1))
    tray.playPauseRequested.connect(lambda: toggled.append(1))

    tray._on_activated(QSystemTrayIcon.Trigger)
    tray._on_activated(QSystemTrayIcon.MiddleClick)
    tray._on_activated(QSystemTrayIcon.Context)

    assert opened == [1]
    assert toggled == [1]


def test_menu_entries_emit_their_signals(tray):
    got = []
    tray.nextRequested.connect(lambda: got.append("next"))
    tray.previousRequested.connect(lambda: got.append("previous"))
    tray.updateRequested.connect(lambda: got.append("update"))
    tray._next_action.trigger()
    tray._previous_action.trigger()
    tray._update_action.trigger()
    assert got == ["next", "previous", "update"]


def test_update_entry_without_a_version_and_hidden_again(tray):
    tray.set_update_available(True)
    assert tray._update_action.text() == "Update available"
    assert tray._update_action.isVisible()
    tray.set_update_available(False, "2.0.0")
    assert not tray._update_action.isVisible()
    assert "2.0.0" not in tray._update_action.text()


def test_neither_service_row_shows_before_the_first_state(tray):
    assert not tray._discord_action.isVisible()
    assert not tray._lastfm_action.isVisible()


@pytest.mark.parametrize(
    "state",
    [
        DiscordStatus.STARTING,
        DiscordStatus.READY,
        DiscordStatus.SHOWING,
        DiscordStatus.SHOWING_MINIMAL,
        DiscordStatus.PAUSED,
        DiscordStatus.PRIVACY_OFF,
    ],
)
def test_a_discord_doing_its_job_says_nothing(tray, state):
    """Showing, ready to, or quiet because it was asked to be."""
    tray.set_service_status(StatusSnapshot(state))
    assert not tray._discord_action.isVisible()


@pytest.mark.parametrize(
    "state",
    [
        DiscordStatus.NO_CLIENT,
        DiscordStatus.NOT_SET_UP,
        DiscordStatus.REJECTED,
        DiscordStatus.NOT_LOGGED_IN,
        DiscordStatus.ERROR,
    ],
)
def test_a_discord_with_something_to_say_appears_under_troubleshooting(tray, state):
    tray.set_service_status(StatusSnapshot(state))
    assert tray._discord_action.isVisible()
    assert tray._discord_action in tray._more_menu.actions()
    assert tray._discord_action not in tray._menu.actions()


@pytest.mark.parametrize(
    ("state", "shown"),
    [
        (LastfmStatus.OFF, False),
        (LastfmStatus.SCROBBLING, False),
        (LastfmStatus.CONNECTED_OFF, False),
        # Explains why Last.fm shows nothing yet.
        (LastfmStatus.WAITING, True),
        (LastfmStatus.PAUSED, True),
        (LastfmStatus.NOT_CONNECTED, True),
        (LastfmStatus.EXPIRED, True),
    ],
)
def test_the_last_fm_row_only_appears_when_it_has_something_to_report(tray, state, shown):
    tray.set_service_status(StatusSnapshot(DiscordStatus.READY, "", state, "3"))
    assert tray._lastfm_action.isVisible() is shown
    assert tray._lastfm_action in tray._more_menu.actions()


def test_a_row_that_had_something_to_say_goes_quiet_again(tray):
    tray.set_service_status(StatusSnapshot(DiscordStatus.ERROR, "", LastfmStatus.EXPIRED))
    assert tray._discord_action.isVisible() and tray._lastfm_action.isVisible()
    tray.set_service_status(StatusSnapshot(DiscordStatus.SHOWING, "", LastfmStatus.SCROBBLING))
    assert not tray._discord_action.isVisible()
    assert not tray._lastfm_action.isVisible()


def test_stopping_from_idle_applies_at_once(tray):
    tray.set_status(PlaybackStatus.PAUSED)
    assert tray._current_status == PlaybackStatus.PAUSED
    assert not tray._pause_timer.isActive()
    assert tray._play_pause_action.text() == "Play"


@pytest.mark.parametrize(
    ("state", "text"),
    [
        (DiscordStatus.NOT_SET_UP, "Discord: not set up — add your Application ID"),
        (DiscordStatus.NO_CLIENT, "Discord: app isn't running"),
        (DiscordStatus.REJECTED, "Discord: Application ID rejected — check it"),
        (DiscordStatus.NOT_LOGGED_IN, "Discord: not logged in — log in to show your status"),
        (DiscordStatus.ERROR, "Discord: not answering"),
        (DiscordStatus.READY, "Discord: ready — waiting for music"),
        (DiscordStatus.SHOWING, "Discord: visible on your profile"),
        (DiscordStatus.SHOWING_MINIMAL, "Discord: showing “Listening to music”"),
        (DiscordStatus.PAUSED, "Discord: showing the song as paused"),
        (DiscordStatus.PRIVACY_OFF, "Discord: hidden — sharing is off"),
        (DiscordStatus.STARTING, "Discord: checking…"),
    ],
)
def test_every_discord_state_has_its_own_line(tray, state, text):
    tray.set_service_status(StatusSnapshot(state))
    assert tray._discord_action.text() == text


@pytest.mark.parametrize(
    ("state", "detail", "text"),
    [
        (LastfmStatus.SCROBBLING, "marlowvance", "Last.fm: scrobbling as marlowvance"),
        (LastfmStatus.SCROBBLING, "", "Last.fm: scrobbling"),
        (LastfmStatus.WAITING, "3", "Last.fm: 3 scrobble(s) waiting"),
        (LastfmStatus.WAITING, "?", "Last.fm: 0 scrobble(s) waiting"),
        (LastfmStatus.EXPIRED, "", "Last.fm: sign-in expired — reconnect"),
        (LastfmStatus.NOT_CONNECTED, "", "Last.fm: not connected"),
        (LastfmStatus.CONNECTED_OFF, "", "Last.fm: scrobbling is off"),
        (LastfmStatus.PAUSED, "", "Last.fm: paused — sharing is off"),
    ],
)
def test_lastfm_row_follows_the_live_state(tray, state, detail, text):
    tray.set_service_status(StatusSnapshot(DiscordStatus.READY, "", state, detail))
    assert tray._lastfm_action.text() == text


def test_info_rows_open_the_status_window(tray):
    opened = []
    tray.statusRequested.connect(lambda: opened.append(1))
    for action in (
        tray._title_action,
        tray._artist_action,
        tray._progress_action,
        tray._discord_action,
        tray._lastfm_action,
    ):
        action.trigger()
    assert opened == [1] * 5


def test_pausing_sharing_is_not_in_the_menu_but_settings_is(tray):
    # A click on the icon opens the Status window, which holds the pause
    # switch; Settings is where people look for it, so it stays here too.
    top = [a.text() for a in tray._menu.actions() if a.text()]
    assert "Pause sharing" not in top
    assert "Resume sharing" not in top
    assert "Settings…" in top
    tray.set_sharing_paused(True)
    assert tray._sharing_paused is True


def test_the_settings_entry_asks_for_the_settings_window(tray):
    asked = []
    tray.settingsRequested.connect(lambda: asked.append(1))
    tray._settings_action.trigger()
    assert asked == [1]


def test_rarely_used_entries_live_under_troubleshooting(tray):
    top = [a.text() for a in tray._menu.actions() if a.text()]
    assert "Live log…" not in top
    assert "Restart Refrain" not in top
    assert "Troubleshooting" in top
    assert [a.text() for a in tray._more_menu.actions() if a.text()] == [
        "Discord: checking…",
        "Live log…",
        "Restart Refrain",
    ]
    got = []
    tray.logRequested.connect(lambda: got.append("log"))
    tray.restartRequested.connect(lambda: got.append("restart"))
    tray._log_action.trigger()
    tray._restart_action.trigger()
    assert got == ["log", "restart"]


def test_tooltip_carries_track_and_progress(tray):
    tray.set_track(_track(artist="Neon Harbor", album="Low Light"))
    assert tray._tray.toolTip() == "Glass Tides\nNeon Harbor • Low Light"
    tray.set_progress(65_000, 200_000)
    assert tray._tray.toolTip() == "Glass Tides\nNeon Harbor • Low Light\n1:05 / 3:20 (–2:15)"


def test_an_estimated_time_carries_a_tilde(tray):
    tray.set_track(_track(artist="Neon Harbor", album="Low Light"))
    tray.set_progress_estimated(True)
    tray.set_progress(68_000, 200_000)
    assert tray._progress_action.text() == "~1:08 / 3:20 (–2:12)"
    tray.set_progress(68_000, 0)
    assert tray._progress_action.text() == "~1:08"
    tray.set_progress_estimated(False)
    tray.set_progress(69_000, 200_000)
    assert tray._progress_action.text() == "1:09 / 3:20 (–2:11)"


def test_nothing_playing_resets_menu_and_tooltip(tray):
    tray.set_track(_track(artist="Neon Harbor", album="Low Light"))
    tray.set_progress(65_000, 200_000)
    tray.set_track(TrackInfo.empty())
    assert tray._title_action.text() == "(nothing playing)"
    assert not tray._artist_action.isVisible()
    assert not tray._progress_action.isVisible()
    assert tray._tray.toolTip() == "Refrain"
    tray.set_progress(-1, 0)
    assert tray._tray.toolTip() == "Refrain"


@pytest.mark.parametrize(
    "artist,album,line",
    [("Marlow Vance", "", "Marlow Vance"), ("", "Northbound", "Northbound"), ("", "", "—")],
)
def test_second_row_uses_what_the_source_knows(tray, artist, album, line):
    tray.set_track(_track(title="Paper Satellites", artist=artist, album=album))
    assert tray._artist_action.text() == line
    assert tray._artist_action.isVisible()


def test_new_track_drops_the_old_progress(tray):
    tray.set_track(_track(title="Ferrous", artist="Oskar Lind"))
    tray.set_progress(90_000, 131_000)
    tray.set_track(_track(title="Late Train Home", artist="Velvet Static"))
    assert tray._tray.toolTip() == "Late Train Home\nVelvet Static"
    assert not tray._progress_action.isVisible()


def test_same_track_again_keeps_the_progress(tray):
    tray.set_track(_track(title="Salt Flats", artist="Wren & Ash"))
    tray.set_progress(30_000, 0)
    tray.set_track(_track(title="Salt Flats", artist="Wren & Ash"))
    assert tray._tray.toolTip() == "Salt Flats\nWren & Ash\n0:30"
    assert tray._progress_action.isVisible()


def test_a_pause_asked_for_from_the_tray_shows_at_once(tray):
    tray.set_status(PlaybackStatus.PLAYING)
    tray._play_pause_action.trigger()
    tray.set_status(PlaybackStatus.PAUSED)
    assert not tray._pause_timer.isActive()
    assert tray._current_status == PlaybackStatus.PAUSED


def test_a_pause_from_elsewhere_waits_out_a_song_change(tray):
    tray.set_status(PlaybackStatus.PLAYING)
    tray.set_status(PlaybackStatus.PAUSED)
    assert tray._pause_timer.isActive()
    assert tray._pause_timer.interval() == 1000
    assert tray._current_status == PlaybackStatus.PLAYING


def test_only_the_hint_that_asked_for_it_reacts_to_a_click(tray):
    clicked = []
    tray.show_hint("Refrain closed unexpectedly last time.", lambda: clicked.append(1))
    tray._tray.messageClicked.emit()
    tray._tray.messageClicked.emit()
    assert clicked == [1]

    tray.show_hint("Refrain keeps running in the tray.")
    tray._tray.messageClicked.emit()
    assert clicked == [1]


def test_an_ampersand_in_a_song_shows_as_itself_not_as_a_shortcut(tray):
    """Menus take "&" as the mark of a shortcut key, so "Wren & Ash" lost its "&" on some desktops."""
    tray.set_track(_track(title="Salt & Stone", artist="Wren & Ash", album="Open Country"))
    assert tray._title_action.text() == "Salt && Stone"
    assert tray._artist_action.text().startswith("Wren && Ash")


def test_the_remaster_tag_is_left_off_the_menu_and_the_tooltip(tray):
    tray.set_track(
        _track(
            title="Glass Tides (2016 Remastered)",
            artist="Neon Harbor",
            album="Low Light [Remastered]",
        )
    )
    assert tray._title_action.text() == "Glass Tides"
    assert tray._artist_action.text() == "Neon Harbor • Low Light"
    assert tray._tray.toolTip().startswith("Glass Tides\n")
    assert "Remaster" not in tray._tray.toolTip()


def test_an_edit_keeps_its_name_in_the_menu(tray):
    tray.set_track(_track(title="Glass Tides (Radio Edit)"))
    assert tray._title_action.text() == "Glass Tides (Radio Edit)"


def test_a_palette_change_refetches_the_menu_icons_once(app, tray, monkeypatch):
    """Watched from the application object, the filter ran once per open widget."""
    calls = []
    monkeypatch.setattr(tray, "_apply_menu_icons", lambda: calls.append(1))
    before = QPalette(app.palette())
    widgets = [QWidget() for _ in range(3)]
    try:
        for w in widgets:
            w.show()
        app.processEvents()
        dark = QPalette(before)
        dark.setColor(QPalette.ColorRole.Window, QColor("#101010"))
        app.setPalette(dark)
        app.processEvents()
        assert calls == [1]
    finally:
        app.setPalette(before)
        for w in widgets:
            w.close()
            w.deleteLater()
        app.processEvents()


def test_the_menu_entry_says_which_way_the_click_goes(tray):
    assert tray._overlay_action.text() == "Switch to the overlay"
    assert tray._overlay_icon() == "window-minimize-pip"
    tray.set_overlay_shown(True)
    assert tray._overlay_action.text() == "Back to the Status window"
    assert tray._overlay_icon() == "view-fullscreen"
    tray.set_overlay_shown(False)
    assert tray._overlay_action.text() == "Switch to the overlay"
    assert tray._overlay_icon() == "window-minimize-pip"


def test_the_entry_sits_with_the_player_controls(tray):
    """Where people look for it: under Next, above the rest of the menu."""
    actions = tray._menu.actions()
    assert actions.index(tray._overlay_action) == actions.index(tray._next_action) + 1
    assert actions[actions.index(tray._overlay_action) + 1].isSeparator()


def test_a_theme_change_refetches_the_icon_the_entry_has_now(tray, monkeypatch):
    """Both glyphs are symbolic, so a light/dark switch asks for them again."""
    asked: list[str] = []
    monkeypatch.setattr(tray_mod.icons, "themed_icon", lambda name: asked.append(name) or QIcon())
    tray.set_overlay_shown(True)
    asked.clear()
    tray._apply_menu_icons()
    assert "view-fullscreen" in asked
    assert "window-minimize-pip" not in asked


def test_the_overlay_entry_asks_for_the_switch(tray):
    asked = []
    tray.overlayRequested.connect(lambda: asked.append(True))
    tray._overlay_action.trigger()
    assert asked == [True]
