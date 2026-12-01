"""MPRIS source for Apple Music in a browser tab or a native client.

The highest-scoring player wins; its bus name is kept for controls."""

from __future__ import annotations

import contextlib
import dataclasses
import logging
import re
import time
from urllib.parse import urlsplit

import dbus
import dbus.mainloop

from refrain.sources.base import (
    PlaybackStatus,
    TrackInfo,
    clean_field,
    quiet_without_a_song,
)

log = logging.getLogger(__name__)

APPLE_MUSIC_HOSTS = ("music.apple.com",)
_APPLE_DEEPLINK_SCHEMES = ("itunes://", "itmss://", "itms://", "music://")
BROWSER_HINTS = (
    # Firefox family
    "firefox",
    "zen",
    "librewolf",
    "floorp",
    "waterfox",
    "mullvad-browser",
    "tor-browser",
    # Chromium family
    "chromium",
    "chrome",
    "brave",
    "edge",
    "vivaldi",
    "opera",
    "ungoogled-chromium",
    # Per-DE bridge
    "plasma-browser-integration",
)
# Native Apple Music clients, which play nothing else and so need no URL.
APP_HINTS = ("slipmat", "cider", "sidra")

_ROOT_IFACE = "org.mpris.MediaPlayer2"
_PLAYER_IFACE = "org.mpris.MediaPlayer2.Player"
_HUNG_ERRORS = ("NoReply", "Timeout")
_GONE_ERRORS = ("ServiceUnknown", "NameHasNoOwner", "Disconnected")


# Nothing a player can honestly call a title is longer than this. A player
# that sends more is either broken or trying something: the text travels
# into a regular expression, a catalog query, the history file and an argv
# for notify-send, and each of those has its own idea of "too long".
_FIELD_MAX = 512
# No song is a day long. Chromium reports a tab's `mpris:length` as a buffer
# marker that grows, and sometimes as int64-max; anything past a day is not a
# length, and a value over 32 bits makes the tray's progress signal raise.
_TIME_MAX_MS = 24 * 60 * 60 * 1000


def _safe_ms(value, divisor: int = 1) -> int:
    """A millisecond count from a source, or 0 when it cannot be one.

    ``divisor`` converts first: MPRIS counts in microseconds, and the range
    check only means anything once the number is milliseconds.
    """
    try:
        ms = int(value) // divisor
    except Exception:
        return 0
    return ms if 0 <= ms <= _TIME_MAX_MS else 0


def _safe_str(v) -> str:
    return "" if v is None else clean_field(str(v)[:_FIELD_MAX])


def _to_str_list(v) -> list[str]:
    # Capped per entry and in count: `xesam:artist` is a list, and joining an
    # uncapped one rebuilds exactly the long string `_safe_str` just refused.
    if isinstance(v, str):
        return [clean_field(v[:_FIELD_MAX])]
    try:
        return [clean_field(str(x)[:_FIELD_MAX]) for x in list(v)[:32]]
    except Exception:
        return []


def _looks_apple_music(url: str) -> bool:
    """Is Apple Music itself the host of this address?

    The name has to be the whole host, not a piece of the address
    somewhere. Any site can put "music.apple.com" in its path, and the
    address travels on to Discord as a link labelled "Listen on Apple
    Music" — under someone else's name.
    """
    if not url:
        return False
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    return any(host == h or host.endswith(f".{h}") for h in APPLE_MUSIC_HOSTS)


def _is_apple_music_page_title(title: str) -> bool:
    """Is this a page title of Apple Music's own, like "Afterimage – Album von
    Kite Theory – Apple Music" or "Apple Music – Webplayer"?

    Merely naming it is not enough: another tab can play a video called
    "Apple Music review".
    """
    # split() folds every kind of space: the page title spells it
    # "Apple\xa0Music", with a no-break space. Apple also puts a
    # left-to-right mark in front.
    t = " ".join(title.replace("\u200e", "").casefold().split())
    t = t.replace("\u2013", "-").replace("\u2014", "-")
    return t == "apple music" or t.endswith("- apple music") or t.startswith("apple music -")


def _matches_hints(name: str, identity: str, desktop_entry: str, hints: list[str]) -> bool:
    hay = f"{name} {identity} {desktop_entry}".lower()
    return any(h in hay for h in hints)


def _normalize_apple_url(url: str) -> str:
    if not url:
        return ""
    low = url.lower()
    for scheme in _APPLE_DEEPLINK_SCHEMES:
        if low.startswith(scheme):
            return "https://" + url[len(scheme) :]
    return url


def _normalize(s: str) -> str:
    s = s.lower()
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"\s*-\s*.*", "", s)
    s = re.sub(r"[^a-z0-9]", "", s)
    return s.strip()


def _clean_album(album: str, title: str) -> str:
    if not album:
        return ""
    cleaned = re.sub(r"\(.*?\)", "", album)
    cleaned = re.sub(r"\s*-\s*.*", "", cleaned)
    cleaned = re.sub(
        r"\b(single|ep|remastered|version|deluxe|edition)\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Strip ASCII hyphen, en-dash, em-dash — three different glyphs the
    # iTunes catalog likes to use interchangeably in album titles.
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -–—")  # noqa: RUF001
    # Drop the album only when, *after* cleanup, it's the same as the
    # track title — the iTunes catalog often duplicates the title in
    # the album field for singles ("Salt Flats" / "Salt Flats (Single)").
    # Not a substring match: Album="Sun" must survive
    # Title="Salt Flats (Extended Mix)".
    if _normalize(cleaned) and _normalize(title) and _normalize(cleaned) == _normalize(title):
        return ""
    return cleaned


class MPRISSource:
    """Reads — and controls — the currently active Apple Music browser session.

    ``browser_hints`` and ``app_hints`` are the substrings to look for in
    MPRIS bus names / desktop entries to identify a browser, or a native
    Apple Music client. Both can be overridden via the Sources tab.
    """

    def __init__(
        self,
        browser_hints: list[str] | None = None,
        app_hints: list[str] | None = None,
    ) -> None:
        self._last_player_name: str | None = None
        self._control_fallback_names: list[str] = []
        # The browser's own MPRIS entries for an Apple Music tab — no URL,
        # but the page title ends in "Apple Music". Unlike plasma-browser-
        # integration they describe the audio; see `read` and `play_pause`.
        self._native_apple_names: list[str] = []
        # The state that tab overruled plasma with last poll, for logging
        # the change once rather than twice a second.
        self._overruled: PlaybackStatus | None = None
        self._browser_hints = list(browser_hints) if browser_hints else list(BROWSER_HINTS)
        # None means "not configured"; an empty list is a choice and stays empty.
        self._app_hints = list(app_hints) if app_hints is not None else list(APP_HINTS)
        # Per-player blacklist: bus-name → monotonic time when it
        # becomes eligible to retry. A single property timeout banishes
        # the player for `_BLACKLIST_S` seconds so subsequent reads
        # don't keep eating the dbus reply timeout per stuck player.
        # plasma-browser-integration freezes under load; without this
        # the poll cycle backs up to ~50 s.
        self._timeout_blacklist: dict[str, float] = {}
        # Where the next pass starts, so a budget cut-off rotates.
        self._pass_start = 0
        self._bus = None  # see _session_bus
        # MPRIS bus names from the last ListNames, and when that was.
        self._player_names: list[str] = []
        self._names_listed_at = 0.0
        self._names_stale = True
        # Properties proxy per bus name. dbus-python resolves the name to its
        # current owner once, in get_object (a blocking GetNameOwner); when the
        # owner goes away, calls fail with ServiceUnknown and it is dropped.
        self._proxies: dict[str, object] = {}
        # Identity / DesktopEntry per bus name; they never change while it is owned.
        self._identities: dict[str, tuple[str, str]] = {}
        # (bus name, interface) pairs whose GetAll failed; read property by property.
        self._no_get_all: set[tuple[str, str]] = set()

    _BLACKLIST_S = 5.0
    # One pass over every player must not outlast the poll interval. A player
    # that answers just inside the per-call timeout is never blacklisted, so a
    # handful of them together can keep the daemon from finishing a tick at
    # all. Whoever is left over waits for the next pass.
    _PASS_BUDGET_S = 1.0
    # New players (a browser started, a Firefox tab starting media) are noticed
    # this late at most; a vanished one is noticed on its failed read.
    _LIST_REFRESH_S = 3.0

    def set_browser_hints(self, hints: list[str]) -> None:
        if hints:
            self._browser_hints = list(hints)

    def set_app_hints(self, hints: list[str]) -> None:
        self._app_hints = list(hints)

    def _session_bus(self):
        """This source's own session-bus connection, with no main loop.

        Never ``dbus.SessionBus()``: that is the process-wide connection
        the MPRIS server exports on, dispatched by dbus-glib on the main
        thread. This source runs on the daemon thread, and dbus-glib keeps
        its per-connection timeout bookkeeping without any locking — a
        blocking call from here while the main thread dispatches on the
        same connection corrupts the heap ("malloc(): unaligned tcache
        chunk detected"). A private connection
        without a main loop never reaches dbus-glib; polling only needs
        blocking method calls, which work without one.
        """
        if self._bus is None:
            self._bus = dbus.SessionBus(private=True, mainloop=dbus.mainloop.NULL_MAIN_LOOP)
        return self._bus

    def _drop_bus(self) -> None:
        """Forget a connection that failed, so the next call opens a new one."""
        bus, self._bus = self._bus, None
        self._player_names = []
        self._names_stale = True
        self._proxies.clear()
        self._identities.clear()
        self._no_get_all.clear()
        if bus is not None:
            with contextlib.suppress(Exception):
                bus.close()

    def _list_players(self, bus) -> list[str]:
        obj = bus.get_object("org.freedesktop.DBus", "/org/freedesktop/DBus")
        dbus_iface = dbus.Interface(obj, "org.freedesktop.DBus")
        names = []
        for raw in dbus_iface.ListNames():
            name = str(raw)
            if not name.startswith("org.mpris.MediaPlayer2."):
                continue
            # Skip our own published MPRIS server — reading from
            # refrain's own bus name is circular, and the GLib-thread
            # response can race the polling thread badly enough to add
            # whole seconds of latency per tick.
            if name == "org.mpris.MediaPlayer2.refrain":
                continue
            names.append(name)
        for cache in (self._proxies, self._identities, self._timeout_blacklist):
            for name in set(cache) - set(names):
                del cache[name]
        self._no_get_all = {key for key in self._no_get_all if key[0] in names}
        return names

    def _forget_player(self, name: str) -> None:
        self._names_stale = True
        self._proxies.pop(name, None)
        self._identities.pop(name, None)
        self._no_get_all = {key for key in self._no_get_all if key[0] != name}

    def read(self) -> TrackInfo:
        now = time.monotonic()
        if (
            self._names_stale
            or not self._player_names
            or now - self._names_listed_at >= self._LIST_REFRESH_S
        ):
            try:
                self._player_names = self._list_players(self._session_bus())
            except Exception as e:
                log.debug("MPRIS: ListNames failed: %s", e)
                self._drop_bus()
                return TrackInfo.empty()
            self._names_listed_at = now
            self._names_stale = False
        bus = self._bus

        candidates: list[tuple[int, TrackInfo, str]] = []
        # The other entries describing the same Apple Music playback, filled
        # in below once the best candidate is known.
        fallbacks: list[str] = []
        native: dict[str, str] = {}  # the Apple Music tab's own entries → "playing"/"paused"
        no_url_hint = ""  # a browser playing with no URL at all — see _read_player
        deadline = time.monotonic() + self._PASS_BUDGET_S
        # Round-robin: the pass starts one player further along each time, so
        # a slow one early in the list cannot keep the rest from ever being
        # read when the budget runs out.
        names = self._player_names[self._pass_start :] + self._player_names[: self._pass_start]
        for index, name in enumerate(names):
            if time.monotonic() > deadline:
                self._pass_start = (self._pass_start + index) % max(1, len(self._player_names))
                log.debug(
                    "MPRIS poll budget spent; %d player(s) left for the next pass",
                    len(names) - index,
                )
                break
            until = self._timeout_blacklist.get(name, 0.0)
            if now < until:
                continue  # this player just timed out; skip until cooldown ends
            had_proxy = name in self._proxies
            result = self._read_player(bus, name)
            if (
                had_proxy
                and name not in self._proxies
                and now >= self._timeout_blacklist.get(name, 0.0)
            ):
                # The name may have passed to a new owner; look it up again.
                result = self._read_player(bus, name)
            ti, score, native_status, hint = result
            if ti is not None:
                candidates.append((score, ti, name))
            if native_status:
                native[name] = native_status
            if hint and not no_url_hint:
                no_url_hint = hint

        self._native_apple_names = list(native)
        if not candidates:
            # Nothing of ours is playing: a tray click must not flip some
            # other tab while the tray shows nothing.
            self._control_fallback_names = []
            if no_url_hint:
                # Display-only: no track, just who is playing unrecognised —
                # `player` is never part of fingerprint(), so this never
                # counts as a track change.
                return dataclasses.replace(TrackInfo.empty(), player=no_url_hint)
            return TrackInfo.empty()
        # On a tie (two paused tabs) stay with the last one instead of D-Bus name order.
        last = self._last_player_name
        candidates.sort(key=lambda c: (c[0], c[2] == last), reverse=True)
        best = candidates[0]
        self._last_player_name = best[2]
        # Every other apple-music candidate (typically the browser-native
        # MPRIS sitting next to plasma-browser-integration) joins the
        # fallback list. Their Next/Previous calls reach Apple Music's
        # mediaSession via a different path than plasma's wrapper, and
        # in practice that's the path that *actually* fires when plasma
        # claims success but the song doesn't change.
        for _, _, name in candidates[1:]:
            if name not in fallbacks:
                fallbacks.append(name)
        self._control_fallback_names = fallbacks
        track = best[1]
        if (
            "plasma-browser-integration" in best[2]
            and native
            and track.status != PlaybackStatus.STOPPED
        ):
            # plasma-browser-integration takes its metadata from the page's
            # media session but its state from whichever media element is
            # playing — on Apple Music, the looping artwork video. Paused,
            # the music keeps "playing" there. The tab's own entry is the
            # audio; its word on playing vs. paused wins. (Its "stopped"
            # blip at a song change doesn't count — see the condition.)
            status = (
                PlaybackStatus.PLAYING if "playing" in native.values() else PlaybackStatus.PAUSED
            )
            if status != track.status:
                if self._overruled != status:
                    log.debug("MPRIS: %s per the Apple Music tab itself, not plasma", status.value)
                self._overruled = status
                track = dataclasses.replace(track, status=status)
                return quiet_without_a_song(track)
        self._overruled = None
        return quiet_without_a_song(track)

    def play_pause(self) -> bool:
        # PlayPause is a TOGGLE — calling it twice is back to the
        # original state. Prefer the primary metadata player so a
        # single user click never races a fallback into double-toggling.
        # Except that the Apple Music tab's own entry goes first when there
        # is one: plasma's toggle follows the artwork video, which keeps
        # playing through a pause — so it can pause the music but never
        # start it again.
        return self._dispatch_action(
            "PlayPause", "CanPause", deprioritise_plasma=False, prefer=self._native_apple_names
        )

    def play(self) -> bool:
        # Play and Pause are no toggles, so a repeated Pause never restarts
        # the music. Same player order as the toggle.
        return self._dispatch_action(
            "Play", "CanPlay", deprioritise_plasma=False, prefer=self._native_apple_names
        )

    def pause(self) -> bool:
        return self._dispatch_action(
            "Pause", "CanPause", deprioritise_plasma=False, prefer=self._native_apple_names
        )

    def next(self) -> bool:
        # Next/Previous are idempotent for the user *intent* (skip one
        # song forward) but plasma-browser-integration's Next on Apple
        # Music silently no-ops more often than not. We deprioritise
        # plasma so the browser-native MPRIS gets the call first when
        # available — and stop on the first success so we don't skip
        # two songs.
        return self._dispatch_action("Next", "CanGoNext", deprioritise_plasma=True)

    def previous(self) -> bool:
        return self._dispatch_action("Previous", "CanGoPrevious", deprioritise_plasma=True)

    def seek_to(self, position_ms: int) -> bool:
        """Jump to ``position_ms`` in the song the player is on.

        This one cannot fall back to a second player the way the others
        do: the position on screen belongs to the player that was read,
        and MPRIS has a player drop a seek that names another player's
        track handle. The handle is re-read here rather than carried
        over, so a seek that arrives after a track change is dropped by
        the player instead of landing in the wrong song.
        """
        name = self._last_player_name
        if not name:
            log.debug("MPRIS seek: no player has been read yet")
            return False
        try:
            bus = self._session_bus()
        except Exception as e:
            log.debug("MPRIS seek: bus connect failed: %s", e)
            self._drop_bus()
            return False
        try:
            obj = bus.get_object(name, "/org/mpris/MediaPlayer2", introspect=False)
            props = dbus.Interface(obj, "org.freedesktop.DBus.Properties")
            if not bool(props.Get(_PLAYER_IFACE, "CanSeek", timeout=0.5)):
                log.info("MPRIS seek: %s says it cannot seek", name)
                return False
            metadata = props.Get(_PLAYER_IFACE, "Metadata", timeout=0.5)
            track_id = _safe_str(metadata.get("mpris:trackid", ""))
            if not track_id:
                log.info("MPRIS seek: %s names no track to seek in", name)
                return False
            # A player silently drops a position past the end, so clamp
            # it here: the end of the bar means the end of the song, not
            # a seek that quietly does nothing.
            length_ms = _safe_ms(metadata.get("mpris:length", 0) or 0, 1000)
            target_ms = max(0, position_ms)
            if length_ms:
                target_ms = min(target_ms, length_ms)
            target_us = target_ms * 1000
            player = dbus.Interface(obj, _PLAYER_IFACE)
            player.SetPosition(dbus.ObjectPath(track_id), dbus.Int64(target_us))
            log.info("MPRIS seek to %d ms dispatched on %s", target_ms, name)
            return True
        except dbus.DBusException as e:
            log.debug("MPRIS seek on %s failed: %s", name, e)
            return False
        except Exception:
            log.exception("MPRIS seek on %s unexpected error", name)
            return False

    def _dispatch_action(
        self,
        method: str,
        capability_prop: str,
        *,
        deprioritise_plasma: bool,
        prefer: list[str] | None = None,
    ) -> bool:
        """Call ``method`` on whichever known player advertises ``capability_prop``.

        ``deprioritise_plasma=True`` reorders the try-list so the
        browser-native MPRIS (chromium, firefox) is tried before
        plasma-browser-integration. This is the right policy for
        Next/Previous, where plasma routinely returns success without
        actually skipping. PlayPause keeps "primary first"
        order so a single click never double-toggles by hitting two
        players.
        """
        try:
            bus = self._session_bus()
        except Exception as e:
            log.debug("MPRIS dispatch %s: bus connect failed: %s", method, e)
            self._drop_bus()
            return False

        # Build the try-list: primary first (if capable), then any
        # known fallbacks.
        candidates: list[str] = list(prefer or ())
        if self._last_player_name and self._last_player_name not in candidates:
            candidates.append(self._last_player_name)
        for name in self._control_fallback_names:
            if name not in candidates:
                candidates.append(name)

        capable: list[str] = [n for n in candidates if self._player_can(bus, n, capability_prop)]
        if deprioritise_plasma:
            capable.sort(key=lambda n: 1 if "plasma-browser-integration" in n else 0)

        for target in capable:
            outcome = self._call_method_on(bus, target, method)
            if outcome:
                return True
            if outcome is None:
                # Unanswered is not refused: the player may be acting on
                # it, and the next candidate would toggle it right back.
                log.info("MPRIS %s on %s went unanswered; not trying another", method, target)
                return True
        return False

    def _player_can(self, bus, name: str, prop: str) -> bool:
        try:
            obj = bus.get_object(name, "/org/mpris/MediaPlayer2", introspect=False)
            props = dbus.Interface(obj, "org.freedesktop.DBus.Properties")
            return bool(props.Get("org.mpris.MediaPlayer2.Player", prop, timeout=0.5))
        except Exception as e:
            log.debug("MPRIS %s.%s probe failed: %s", name, prop, e)
            return False

    def _call_method_on(self, bus, name: str, method: str) -> bool | None:
        """True when the player took it, False on a refusal, None when unanswered."""
        try:
            obj = bus.get_object(name, "/org/mpris/MediaPlayer2", introspect=False)
            iface = dbus.Interface(obj, "org.mpris.MediaPlayer2.Player")
            getattr(iface, method)(timeout=0.5)
            # INFO so the live log shows which player received the action
            # when a fallback player handles it wrong.
            log.info("MPRIS %s dispatched on %s", method, name)
            return True
        except dbus.DBusException as e:
            log.debug("MPRIS %s on %s failed: %s", method, name, e)
            if any(h in str(e) for h in _HUNG_ERRORS):
                return None
            return False
        except Exception:
            log.exception("MPRIS %s on %s unexpected error", method, name)
            return False

    def _known_player(self, name: str, identity: str, desktop_entry: str) -> bool:
        return _matches_hints(name, identity, desktop_entry, self._browser_hints) or _matches_hints(
            name, identity, desktop_entry, self._app_hints
        )

    def _read_player(self, bus, name: str) -> tuple[TrackInfo | None, int, str, str]:
        """Returns (track_info_or_None, score, apple_music_tab_status,
        no_url_browser_identity).

        The third is "playing"/"paused" when the player's title — the page
        title — says it is the Apple Music tab, else "". The fourth is the
        browser's Identity when it is playing but reported no URL at all
        (Chromium outside KDE never does) — the Status window's cue that
        Plasma Browser Integration is missing — else "".
        """
        try:
            ident = self._identities.get(name)
            if ident is not None and not self._known_player(name, *ident):
                return None, 0, "", ""
            props = self._proxies.get(name)
            if props is None:
                # introspect=False so a flaky MPRIS player can't hang our poll
                # for 25 s waiting for an Introspect reply; the signatures are known.
                player = bus.get_object(name, "/org/mpris/MediaPlayer2", introspect=False)
                props = dbus.Interface(player, "org.freedesktop.DBus.Properties")
                self._proxies[name] = props

            if ident is None:
                root, complete = self._read_props(
                    props, name, _ROOT_IFACE, ("Identity", "DesktopEntry")
                )
                ident = (
                    _safe_str(root.get("Identity", "")),
                    _safe_str(root.get("DesktopEntry", "")),
                )
                if complete:
                    self._identities[name] = ident
            identity, desktop_entry = ident
            if not self._known_player(name, identity, desktop_entry):
                return None, 0, "", ""
            is_app = _matches_hints(name, identity, desktop_entry, self._app_hints)

            values, _ = self._read_props(
                props, name, _PLAYER_IFACE, ("PlaybackStatus", "Metadata", "Position")
            )
            playback = _safe_str(values.get("PlaybackStatus", "")).lower()
            metadata = values.get("Metadata", {})

            title = _safe_str(metadata.get("xesam:title", ""))
            artists = _to_str_list(metadata.get("xesam:artist", []))
            artist = ", ".join(a for a in artists if a).strip()
            album = _safe_str(metadata.get("xesam:album", ""))
            url = _normalize_apple_url(_safe_str(metadata.get("xesam:url", "")))

            duration_ms = _safe_ms(metadata.get("mpris:length", 0) or 0, 1000)
            position_ms = _safe_ms(values.get("Position", 0) or 0, 1000)

            if not is_app and not _looks_apple_music(url):
                # Browser is playing *something* — it might be the same Apple
                # Music tab seen from the browser's native MPRIS view, while
                # KDE's plasma-browser-integration owns the rich URL/metadata.
                # Tag it as a control fallback so skip/play/pause have a
                # capable player to dispatch onto.
                control_capable = playback in ("playing", "paused")
                apple_tab = control_capable and _is_apple_music_page_title(title)
                # No URL at all (not merely a non-Apple one) and actually
                # playing: Chromium outside KDE never exposes xesam:url, so
                # this is the "can't tell which page" case, not "not Apple
                # Music" (a YouTube URL is the latter and gets no hint).
                no_url_hint = identity or desktop_entry if not url and playback == "playing" else ""
                return None, 0, playback if apple_tab else "", no_url_hint

            if not artist and _is_apple_music_page_title(title):
                # The page's own title ("Apple Music – Webplayer"), reported
                # while no song is loaded — not a track, however long it
                # "plays". Kept as a candidate for its state and controls.
                title = ""

            status = (
                PlaybackStatus.PLAYING
                if playback == "playing"
                else PlaybackStatus.PAUSED
                if playback == "paused"
                else PlaybackStatus.STOPPED
            )

            score = 0
            if status == PlaybackStatus.PLAYING:
                score += 100
            elif status == PlaybackStatus.PAUSED:
                score += 50
            if title:
                score += 10
            if artist:
                score += 5

            return (
                TrackInfo(
                    source="mpris",
                    title=title,
                    artist=artist,
                    album=_clean_album(album, title),
                    duration_ms=duration_ms,
                    position_ms=position_ms,
                    status=status,
                    # The app list decides which player to read, never which
                    # address to trust: this one travels on to Discord as a
                    # link labelled "Listen on Apple Music".
                    url=url if _looks_apple_music(url) else "",
                    player=identity or desktop_entry,
                    track_id=_safe_str(metadata.get("mpris:trackid", "")),
                ),
                score,
                "",
                "",
            )

        except dbus.DBusException as e:
            log.debug("MPRIS player %s gone or unreadable: %s", name, e)
            self._forget_player(name)
            return None, 0, "", ""
        except Exception as e:
            log.debug("MPRIS player %s read error: %s", name, e)
            return None, 0, "", ""

    def _blacklist(self, name: str, what: str) -> None:
        self._timeout_blacklist[name] = time.monotonic() + self._BLACKLIST_S
        log.debug("MPRIS %s timed out on %s — blacklisting %.0fs", name, what, self._BLACKLIST_S)

    def _read_props(self, props, name: str, iface: str, keys: tuple[str, ...]) -> tuple[dict, bool]:
        """Read ``keys`` of ``iface``: one GetAll, or one Get each where GetAll failed before.

        Returns the values that could be read, and False when a property timed
        out. A missing value means the caller's default. A GetAll that times
        out or finds the player gone raises; any other failure falls back to
        single Gets and is remembered for this player.

        The 0.5 s timeout caps the cost of a hung player: dbus-python's
        default 25 s would freeze the poll loop.
        """
        if (name, iface) not in self._no_get_all:
            try:
                reply = props.GetAll(iface, timeout=0.5)
            except dbus.DBusException as e:
                err = str(e)
                if any(h in err for h in _HUNG_ERRORS):
                    self._blacklist(name, f"GetAll({iface})")
                    raise
                if any(g in err for g in _GONE_ERRORS):
                    raise
                reply = None
            except Exception:
                reply = None
            if isinstance(reply, dict):
                return {k: reply[k] for k in keys if k in reply}, True
            self._no_get_all.add((name, iface))
            log.debug("MPRIS %s: GetAll(%s) failed, reading properties singly", name, iface)

        # Each Get on its own: chromium's MPRIS rejects some optional
        # properties (DesktopEntry in particular) with a generic
        # `org.freedesktop.DBus.Error.Failed` instead of returning
        # an empty string, and one bad property must not drop the
        # whole player — least of all the chromium player whose
        # Next/Previous calls actually skip Apple Music tracks.
        values: dict = {}
        complete = True
        for key in keys:
            try:
                values[key] = props.Get(iface, key, timeout=0.5)
            except dbus.DBusException as e:
                err = str(e)
                # A hung player is skipped on the next polls instead of
                # eating another 0.5 s each. Other errors (Error.Failed,
                # UnknownProperty) are normal for optional properties.
                if any(h in err for h in _HUNG_ERRORS):
                    self._blacklist(name, key)
                    complete = False
                elif any(g in err for g in _GONE_ERRORS):
                    self._forget_player(name)
                    complete = False
            except Exception:
                pass
        return values, complete
