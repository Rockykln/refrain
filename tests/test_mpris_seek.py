"""Seeking goes to the player that was read, and quotes its own track handle."""

from __future__ import annotations

import importlib.util
import sys
from unittest.mock import MagicMock

import pytest

_fake_dbus = MagicMock()


class _FakeDBusException(Exception):
    pass


_fake_dbus.DBusException = _FakeDBusException
_fake_dbus.ObjectPath = str
_fake_dbus.Int64 = int
_real_dbus = {name: sys.modules.get(name) for name in ("dbus", "dbus.mainloop")}
sys.modules["dbus"] = _fake_dbus
sys.modules["dbus.mainloop"] = _fake_dbus.mainloop
try:
    _spec = importlib.util.find_spec("refrain.sources.mpris")
    _mpris_mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mpris_mod)
finally:
    for _name, _module in _real_dbus.items():
        if _module is None:
            sys.modules.pop(_name, None)
        else:
            sys.modules[_name] = _module
MPRISSource = _mpris_mod.MPRISSource

_PLAYER = "org.mpris.MediaPlayer2.testplayer"
_OTHER = "org.mpris.MediaPlayer2.other"


class _FakePlayer:
    """Records the seeks it is asked for and what it was asked about."""

    def __init__(self, *, can_seek=True, track_id="/track/1", length_us=200_000_000):
        self.can_seek = can_seek
        self.track_id = track_id
        self.length_us = length_us
        self.seeks: list[tuple[str, int]] = []
        self.raise_on_seek: str | None = None

    def get_prop(self, prop):
        if prop == "CanSeek":
            return self.can_seek
        if prop == "Metadata":
            md = {}
            if self.track_id:
                md["mpris:trackid"] = self.track_id
            if self.length_us:
                md["mpris:length"] = self.length_us
            return md
        raise KeyError(prop)

    def set_position(self, track_id, position_us):
        if self.raise_on_seek:
            raise _FakeDBusException(self.raise_on_seek)
        self.seeks.append((track_id, position_us))


def _wire_bus(players: dict[str, _FakePlayer]):
    def fake_session_bus(*_args, **_kwargs):
        bus = MagicMock()

        def get_object(name, _path, **_kw):
            obj = MagicMock()
            obj._name = name
            return obj

        bus.get_object.side_effect = get_object
        return bus

    def fake_interface(obj, iface_name):
        player = players[obj._name]
        proxy = MagicMock()
        if iface_name == "org.freedesktop.DBus.Properties":
            proxy.Get.side_effect = lambda _ifc, prop, **_kw: player.get_prop(prop)
        else:
            proxy.SetPosition.side_effect = lambda tid, pos, **_kw: player.set_position(tid, pos)
        return proxy

    _fake_dbus.SessionBus.side_effect = fake_session_bus
    _fake_dbus.Interface.side_effect = fake_interface


def _source(player_name=_PLAYER):
    src = MPRISSource()
    src._last_player_name = player_name
    return src


def test_a_seek_names_the_players_own_track_and_counts_in_microseconds():
    player = _FakePlayer(track_id="/org/test/track/7")
    _wire_bus({_PLAYER: player})

    assert _source().seek_to(50_000) is True
    assert player.seeks == [("/org/test/track/7", 50_000_000)]


def test_a_player_that_cannot_seek_is_not_asked_to():
    player = _FakePlayer(can_seek=False)
    _wire_bus({_PLAYER: player})

    assert _source().seek_to(50_000) is False
    assert player.seeks == [], "refusing beats asking and being ignored"


def test_a_seek_past_the_end_lands_on_the_end():
    """A player drops a position past the end, so the bar's far edge would do nothing."""
    player = _FakePlayer(length_us=200_000_000)
    _wire_bus({_PLAYER: player})

    assert _source().seek_to(999_000) is True
    assert player.seeks == [("/track/1", 200_000_000)]


def test_a_negative_position_lands_on_the_start():
    player = _FakePlayer()
    _wire_bus({_PLAYER: player})

    assert _source().seek_to(-5_000) is True
    assert player.seeks == [("/track/1", 0)]


def test_a_player_without_a_track_handle_is_not_seeked():
    player = _FakePlayer(track_id="")
    _wire_bus({_PLAYER: player})

    assert _source().seek_to(50_000) is False
    assert player.seeks == []


def test_a_player_without_a_length_is_still_seekable():
    """Only the clamp needs the length; the seek itself does not."""
    player = _FakePlayer(length_us=0)
    _wire_bus({_PLAYER: player})

    assert _source().seek_to(50_000) is True
    assert player.seeks == [("/track/1", 50_000_000)]


def test_nothing_is_seeked_before_a_player_has_been_read():
    _wire_bus({})
    src = MPRISSource()

    assert src.seek_to(50_000) is False


def test_a_refused_seek_is_reported_as_such():
    player = _FakePlayer()
    player.raise_on_seek = "player rejected SetPosition"
    _wire_bus({_PLAYER: player})

    assert _source().seek_to(50_000) is False


def test_a_seek_never_reaches_a_second_player():
    """Unlike skip, a seek has no fallback: the position belongs to one player."""
    read = _FakePlayer(can_seek=False)
    other = _FakePlayer(can_seek=True)
    _wire_bus({_PLAYER: read, _OTHER: other})

    src = _source()
    src._control_fallback_names = [_OTHER]

    assert src.seek_to(50_000) is False
    assert other.seeks == [], "the other player's track is a different song"


@pytest.mark.parametrize("broken", [KeyError("Metadata"), ValueError("nonsense")])
def test_an_unexpected_error_is_a_refusal_not_a_crash(broken):
    player = _FakePlayer()
    _wire_bus({_PLAYER: player})

    def explode(_ifc, _prop, **_kw):
        raise broken

    def fake_interface(obj, iface_name):  # noqa: ARG001
        proxy = MagicMock()
        proxy.Get.side_effect = explode
        return proxy

    _fake_dbus.Interface.side_effect = fake_interface

    assert _source().seek_to(50_000) is False


def test_a_bus_that_will_not_connect_is_a_refusal():
    _wire_bus({})
    src = _source()

    def no_bus():
        raise _FakeDBusException("bus is gone")

    src._session_bus = no_bus
    assert src.seek_to(50_000) is False
