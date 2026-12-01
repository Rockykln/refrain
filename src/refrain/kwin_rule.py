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

from refrain.paths import desktop_entry, kwin_rules_path

log = logging.getLogger(__name__)

DESCRIPTION = "Refrain overlay"


# The rule kinds are KWin's own numbers (src/rules.h): 2 Force, 3 Apply
# Initially, 4 Remember. Apply leaves the user free to move the window
# out of the way afterwards; Force would not. `\\0all\\0` is how KWin
# writes "every virtual desktop" — KConfig escapes the backslashes, and
# this is the spelling it round-trips. Both matches are exact (1), so
# the rule takes the overlay and no other Refrain window.
def _rule() -> dict[str, str]:
    """The rule as KWin spells it; a Flatpak's window class is its app ID."""
    return {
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
        "wmclass": desktop_entry(),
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


def _read(path: Path) -> configparser.ConfigParser | None:
    """The file as it stands, or None when it cannot be read — which is
    not the same as empty: it still holds the user's own rules."""
    parser = _parser()
    try:
        with path.open(encoding="utf-8") as handle:
            parser.read_file(handle)
    except FileNotFoundError:
        return parser
    except (OSError, UnicodeDecodeError, configparser.Error) as e:
        log.warning("Leaving %s alone, it cannot be read: %s", path, e)
        return None
    return parser


def _looks_like_a_rule(section: configparser.SectionProxy) -> bool:
    """A rule carries at least one of the keys KWin writes for every rule."""
    return any(key in section for key in ("Description", "wmclass", "title", "types"))


def _ours(parser: configparser.ConfigParser) -> str | None:
    for name in parser.sections():
        if parser[name].get("Description") == DESCRIPTION:
            return name
    return None


def is_installed(path: Path | None = None) -> bool:
    parser = _read(path or kwin_rules_path())
    return parser is not None and _ours(parser) is not None


def _write(path: Path, parser: configparser.ConfigParser) -> None:
    """Replace ``path``, keeping the mode it had.

    Not `paths.write_private`: that locks the *directory* down to the
    owner as well, and `~/.config` belongs to the user, not to Refrain.
    """
    buffer = io.StringIO()
    parser.write(buffer, space_around_delimiters=False)
    data = buffer.getvalue().encode("utf-8")
    # A symlink is the user's doing — a dotfile manager, say. Replacing
    # it would leave the real file without the rule.
    path = path.resolve() if path.is_symlink() else path
    try:
        mode = path.stat().st_mode & 0o777
    except OSError:
        # No mode to keep: the file is new, or stat refused to say.
        mode = 0o600
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".refrain-tmp")
    with contextlib.suppress(FileNotFoundError):
        os.unlink(tmp)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        # A full disk takes less than it was handed, without an error.
        written = 0
        while written < len(data):
            written += os.write(fd, data[written:])
        os.fsync(fd)
        os.fchmod(fd, mode)
    except BaseException:
        os.close(fd)
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise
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
    if parser is None:
        return False
    name = _ours(parser) or str(uuid.uuid4())
    # What KWin remembered stays, or every rewrite loses the spot.
    remembered = parser[name].get("position") if parser.has_section(name) else None
    parser[name] = _rule()
    if remembered:
        parser[name]["position"] = remembered
    if not parser.has_section("General"):
        parser.add_section("General")
    general = parser["General"]
    # KWin 6 lists its rules in `Order`; older files used `rules` and a
    # count, and KWin deletes every section that `rules` leaves out. So
    # the list has to name each section the file holds, and `rules` is
    # only written back to a file that already had it.
    listed = [n for n in (general.get("Order") or general.get("rules") or "").split(",") if n]
    names = list(listed)
    for section in parser.sections():
        # Only rules: KConfig keeps bookkeeping groups like [$Version]
        # in some files, and listing one as a rule would be a lie.
        if section == "General" or section in names or not _looks_like_a_rule(parser[section]):
            continue
        names.append(section)
    general["Order"] = ",".join(names)
    if "rules" in general:
        general["rules"] = ",".join(names)
    if "count" in general:
        general["count"] = str(len(names))
    try:
        _write(path, parser)
    except OSError as e:
        log.warning("Could not write the Plasma window rule: %s", e)
        return False
    log.info("Plasma window rule for the overlay written to %s", path)
    _reconfigure()
    return True
