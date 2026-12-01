"""The Plasma window rule the overlay needs: above everything, on every desktop.

Wayland has no way for a window to claim either; the compositor grants
them. On Plasma that is a window rule, and this writes it.
"""

from __future__ import annotations

import configparser
import contextlib
import io
import logging
import os
import uuid
from pathlib import Path

from refrain.paths import kwin_rules_path

log = logging.getLogger(__name__)

DESCRIPTION = "Refrain overlay"

# Force (3) rather than Apply Initially: the point is that nothing can
# push the overlay down later. `\\0all\\0` is how KWin writes "every
# virtual desktop" — KConfig escapes the backslashes, and this is the
# spelling it round-trips. The title is the overlay's alone, the Status
# window is called "Status — Refrain".
_RULE = {
    "Description": DESCRIPTION,
    "above": "true",
    "aboverule": "3",
    "desktops": "\\\\0all\\\\0",
    "desktopsrule": "3",
    # 4 is Remember: KWin puts the overlay back where it was last time
    # and writes that spot into this file itself. Wayland gives a window
    # no way to place itself, so this is the only way to keep a spot.
    "positionrule": "4",
    "title": "Refrain",
    "titlematch": "1",
    "wmclass": "refrain",
    "wmclasscomplete": "false",
    "wmclassmatch": "1",
}


def is_plasma() -> bool:
    return "kde" in os.environ.get("XDG_CURRENT_DESKTOP", "").lower()


def _parser() -> configparser.ConfigParser:
    # KWin writes keys in camelCase and values holding `%` and `\0`, so
    # neither lowercasing nor interpolation may happen here.
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str  # type: ignore[method-assign,assignment]
    return parser


def _read(path: Path) -> configparser.ConfigParser:
    parser = _parser()
    with contextlib.suppress(OSError, configparser.Error):
        parser.read(path, encoding="utf-8")
    return parser


def _ours(parser: configparser.ConfigParser) -> str | None:
    for name in parser.sections():
        if parser[name].get("Description") == DESCRIPTION:
            return name
    return None


def is_installed(path: Path | None = None) -> bool:
    return _ours(_read(path or kwin_rules_path())) is not None


def _write(path: Path, parser: configparser.ConfigParser) -> None:
    """Replace ``path``, keeping the mode it had.

    Not `paths.write_private`: that locks the *directory* down to the
    owner as well, and `~/.config` belongs to the user, not to Refrain.
    """
    buffer = io.StringIO()
    parser.write(buffer, space_around_delimiters=False)
    data = buffer.getvalue().encode("utf-8")
    mode = 0o600
    with contextlib.suppress(OSError):
        mode = path.stat().st_mode & 0o777
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".refrain-tmp")
    with contextlib.suppress(FileNotFoundError):
        os.unlink(tmp)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
    try:
        os.replace(tmp, path)
    except OSError:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def _reconfigure() -> bool:
    """Ask the running KWin to read its rules again."""
    try:
        import dbus

        bus = dbus.SessionBus()
        kwin = bus.get_object("org.kde.KWin", "/KWin", introspect=False)
        kwin.reconfigure(dbus_interface="org.kde.KWin")
    except Exception as e:
        log.info("KWin did not take the new window rule yet: %s", e)
        return False
    return True


def install(path: Path | None = None) -> bool:
    """Add or update the rule and ask KWin to reload. False if nothing was written.

    Every other rule in the file is kept, and a second run updates the
    one Refrain wrote rather than adding another.
    """
    path = path or kwin_rules_path()
    parser = _read(path)
    name = _ours(parser) or str(uuid.uuid4())
    # Whatever KWin remembered stays: rewriting the rule must not send
    # the overlay back to a corner.
    remembered = parser[name].get("position") if parser.has_section(name) else None
    parser[name] = dict(_RULE)
    if remembered:
        parser[name]["position"] = remembered
    if not parser.has_section("General"):
        parser.add_section("General")
    general = parser["General"]
    # KWin 6 lists its rules in `Order`; older files use `rules` and a
    # count. Whichever the file already has decides what is there, and
    # both are written back so either version finds the rule.
    listed = general.get("Order") or general.get("rules") or ""
    names = [n for n in listed.split(",") if n]
    if name not in names:
        names.append(name)
    general["Order"] = ",".join(names)
    general["rules"] = ",".join(names)
    general["count"] = str(len(names))
    try:
        _write(path, parser)
    except OSError as e:
        log.warning("Could not write the Plasma window rule: %s", e)
        return False
    log.info("Plasma window rule for the overlay written to %s", path)
    _reconfigure()
    return True
