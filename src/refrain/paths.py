"""XDG-compliant runtime paths for Refrain."""

from __future__ import annotations

import contextlib
import os
import tempfile
from pathlib import Path

# Covers on their way live in a directory of their own, outside the cache
# the history keeps. Here rather than in cover_fetcher so the uninstall can
# find them without importing Qt.
COVER_TEMP_PREFIX = "refrain-covers-"


def _xdg(env_var: str, default_subpath: str) -> Path:
    # The XDG spec says relative values are invalid and must be ignored.
    custom = os.environ.get(env_var)
    if custom and Path(custom).is_absolute():
        return Path(custom)
    return Path.home() / default_subpath


def make_private_dir(path: Path) -> Path:
    """Create ``path`` readable by its owner only, and return it.

    A directory an older Refrain left behind can be wider than that, and
    every atomic write below happens inside it. Only ever narrowed: a
    directory the owner locked down further keeps its own mode, and a
    write into it fails instead of quietly re-opening it.
    """
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    with contextlib.suppress(OSError):
        mode = path.stat().st_mode & 0o777
        if mode & 0o077:
            os.chmod(path, mode & 0o700)
    return path


def write_private(path: Path, data: str | bytes) -> None:
    """Replace ``path`` with ``data``, atomically and owner-only.

    The temporary file next to the target carries a predictable name, so it
    is opened with ``O_EXCL | O_NOFOLLOW``: a symlink planted there has to
    make the write fail rather than send it somewhere else. The mode is set
    at creation, never by a later ``chmod`` — between the two the file would
    be readable by anyone the umask allows.

    Raises ``OSError`` like any write; every caller already handles that.
    """
    make_private_dir(path.parent)
    tmp = path.with_name(path.name + ".tmp")
    with contextlib.suppress(FileNotFoundError):
        # Ours from a crashed write, or someone else's bait. Either way it
        # must not survive into the O_EXCL open below.
        os.unlink(tmp)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(tmp, flags, 0o600)
    try:
        os.write(fd, data.encode("utf-8") if isinstance(data, str) else data)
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


def config_dir() -> Path:
    return _xdg("XDG_CONFIG_HOME", ".config") / "refrain"


def config_path() -> Path:
    return config_dir() / "config.toml"


def state_dir() -> Path:
    return _xdg("XDG_STATE_HOME", ".local/state") / "refrain"


def log_path() -> Path:
    return state_dir() / "refrain.log"


def cache_dir() -> Path:
    return _xdg("XDG_CACHE_HOME", ".cache") / "refrain"


def cover_cache_dir() -> Path:
    return cache_dir() / "covers"


def autostart_path() -> Path:
    return _xdg("XDG_CONFIG_HOME", ".config") / "autostart" / "refrain.desktop"


def kwin_rules_path() -> Path:
    """Plasma's window rules — not Refrain's file, only one Refrain adds to."""
    return _xdg("XDG_CONFIG_HOME", ".config") / "kwinrulesrc"


def desktop_entry() -> str:
    """Basename of the .desktop file this copy was installed with."""
    return os.environ.get("FLATPAK_ID") or "refrain"


def assets_dir() -> Path:
    """Bundled assets directory (lives inside the installed package)."""
    return Path(__file__).parent / "assets"


def app_icon(px: int = 256) -> Path:
    """The app icon. Below 64 px the one drawn with a heavier stroke and
    without the record grooves, which only turn to mush that small."""
    name = "refrain.svg" if px >= 64 else "refrain-small.svg"
    return assets_dir() / "icons" / name


def cover_temp_base() -> Path:
    """$XDG_RUNTIME_DIR (private, gone at logout), else the system default."""
    runtime = os.environ.get("XDG_RUNTIME_DIR", "")
    if os.path.isabs(runtime) and os.path.isdir(runtime):
        return Path(runtime)
    return Path(tempfile.gettempdir())


def cover_temp_dirs() -> list[Path]:
    """Every in-flight cover directory, this run's included."""
    with contextlib.suppress(OSError):
        base = cover_temp_base()
        return sorted(p for p in base.glob(COVER_TEMP_PREFIX + "*") if p.is_dir())
    return []
