"""One-shot Discord and Last.fm credential check shortly after startup, off the UI thread.

Log lines carry a ``[startup-check]`` marker; a failed check is reported, never fatal."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal

log = logging.getLogger(__name__)

MARKER = "[startup-check]"

# Result states, shared by both services so the tray can style them alike.
OK = "ok"
DISABLED = "disabled"  # not configured — not a problem
UNREACHABLE = "unreachable"  # network/client down — probably temporary
INVALID = "invalid"  # credentials rejected — the user must act
PRO_REQUIRED = "pro_required"  # key works for scrobbling, but not for queries


@dataclass(frozen=True)
class CheckResult:
    state: str
    detail: str = ""

    @property
    def needs_attention(self) -> bool:
        return self.state == INVALID


def check_lastfm(cfg) -> CheckResult:
    """Validate the stored Last.fm session against the live API."""
    from refrain.scrobble import LastfmClient, LastfmError

    if not getattr(cfg, "enabled", False):
        log.info("%s Last.fm: disabled", MARKER)
        return CheckResult(DISABLED)
    if not (cfg.api_key and cfg.shared_secret and cfg.session_key):
        log.info("%s Last.fm: not connected (missing credentials)", MARKER)
        return CheckResult(DISABLED, "missing credentials")

    client = LastfmClient(cfg.api_key, cfg.shared_secret, cfg.session_key)
    try:
        user = client.validate_session()
    except LastfmError as e:
        if e.invalid_session:
            log.warning(
                "%s Last.fm: session REJECTED (%s) — reconnect in "
                "Settings → Last.fm; scrobbles will not be accepted",
                MARKER,
                e,
            )
            return CheckResult(INVALID, str(e))
        if e.pro_required:
            # Since 1 December 2026 Last.fm answers only scrobbling and auth
            # without Pro, so the session cannot be confirmed either way.
            # Saying "unreachable" would send the user looking for a fault
            # that is not theirs.
            log.warning(
                "%s Last.fm: cannot be checked — this API key needs Last.fm Pro "
                "for user.getInfo. Scrobbling still works; song lengths now come "
                "from the catalogue alone (%s)",
                MARKER,
                e,
            )
            return CheckResult(PRO_REQUIRED, str(e))
        log.info("%s Last.fm: could not verify right now (%s)", MARKER, e)
        return CheckResult(UNREACHABLE, str(e))
    except Exception as e:  # pragma: no cover - defensive
        log.info("%s Last.fm: could not verify right now (%s)", MARKER, e)
        return CheckResult(UNREACHABLE, str(e))

    log.info("%s Last.fm: OK — authenticated as %s", MARKER, user or "?")
    return CheckResult(OK, user)


def check_discord(rpc) -> CheckResult:
    """Report on the Discord RPC connection attempt already made."""
    if not getattr(rpc, "client_id", ""):
        log.info("%s Discord: disabled (no Application ID configured)", MARKER)
        return CheckResult(DISABLED)

    status = getattr(rpc, "status", "no_client")
    detail = getattr(rpc, "status_detail", "")
    if status == "connected":
        log.info("%s Discord: OK — connected on %s", MARKER, detail or "?")
        return CheckResult(OK, detail)
    if status == "rejected":
        log.warning(
            "%s Discord: handshake REJECTED (%s) — check the Application ID "
            "in Settings → General → Discord, and that you are signed in",
            MARKER,
            detail,
        )
        return CheckResult(INVALID, detail)
    # The daemon only dials Discord when it has something to publish, so
    # "not connected" here usually means "nothing has played yet", not
    # "Discord is missing". Probe the sockets directly rather than
    # reporting a failure the user does not have.
    from refrain.discord_rpc import _scan_ipc_pipes

    live, stale = _scan_ipc_pipes()
    if live:
        note = f"discord-ipc-{live[0]}"
        if len(live) > 1:
            note = f"{len(live)} clients listening ({', '.join(f'discord-ipc-{n}' for n in live)})"
        if stale:
            note += f"; ignoring stale {', '.join(f'discord-ipc-{n}' for n in stale)}"
        log.info(
            "%s Discord: client is running (%s) — not dialled yet, the daemon dials on its own",
            MARKER,
            note,
        )
        return CheckResult(UNREACHABLE, note)

    log.info(
        "%s Discord: no client running (nothing listening on discord-ipc-0..9)%s",
        MARKER,
        f"; {len(stale)} stale socket(s) ignored" if stale else "",
    )
    return CheckResult(UNREACHABLE, detail or "no client running")


class StartupCheckWorker(QObject):
    """Runs both checks on a worker thread and emits the pair once."""

    finished = Signal(object, object)  # (lastfm: CheckResult, discord: CheckResult)

    def __init__(self, lastfm_cfg, rpc) -> None:
        super().__init__()
        self._lastfm_cfg = lastfm_cfg
        self._rpc = rpc

    def run(self) -> None:
        try:
            lastfm = check_lastfm(self._lastfm_cfg)
        except Exception as e:  # pragma: no cover - never take startup down
            log.debug("%s Last.fm check crashed: %s", MARKER, e)
            lastfm = CheckResult(UNREACHABLE, str(e))
        try:
            discord = check_discord(self._rpc)
        except Exception as e:  # pragma: no cover
            log.debug("%s Discord check crashed: %s", MARKER, e)
            discord = CheckResult(UNREACHABLE, str(e))
        self.finished.emit(lastfm, discord)
