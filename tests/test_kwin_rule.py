"""The Plasma window rule: written once, next to whatever rules are already there."""

from __future__ import annotations

import configparser
import os
import sys
from types import SimpleNamespace

import pytest

from refrain import kwin_rule


@pytest.fixture
def rules(tmp_path, monkeypatch):
    path = tmp_path / "kwinrulesrc"
    monkeypatch.setattr(kwin_rule, "kwin_rules_path", lambda: path)
    monkeypatch.setattr(kwin_rule, "_reconfigure", lambda: True)
    return path


def _read(path):
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    parser.read(path, encoding="utf-8")
    return parser


def _ours(parser):
    return [n for n in parser.sections() if parser[n].get("Description") == kwin_rule.DESCRIPTION]


@pytest.mark.parametrize(
    ("desktop", "expected"),
    [("KDE", True), ("plasma:KDE", True), ("GNOME", False), ("", False)],
)
def test_the_offer_is_for_plasma_only(monkeypatch, desktop, expected):
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", desktop)
    assert kwin_rule.is_plasma() is expected


def test_the_rule_is_written_where_plasma_reads_it(rules):
    assert kwin_rule.install() is True
    parser = _read(rules)
    (name,) = _ours(parser)
    rule = parser[name]
    assert rule["above"] == "true"
    assert rule["aboverule"] == "3"
    assert rule["desktops"] == "\\\\0all\\\\0", "the spelling KConfig round-trips"
    assert rule["desktopsrule"] == "3"
    assert rule["title"] == "Refrain"
    assert rule["positionrule"] == "4", "Remember: KWin puts it back where it was"
    assert parser["General"]["Order"] == name
    assert parser["General"]["rules"] == name
    assert parser["General"]["count"] == "1"


def test_asking_twice_leaves_one_rule(rules):
    kwin_rule.install()
    first = _ours(_read(rules))
    kwin_rule.install()
    assert _ours(_read(rules)) == first
    assert _read(rules)["General"]["count"] == "1"
    assert _read(rules)["General"]["Order"] == first[0]


@pytest.mark.parametrize("listing", ["Order=abc", "count=1\nrules=abc"])
def test_the_rules_someone_already_had_are_kept(rules, listing):
    """Plasma 6 lists them in `Order`, an older file in `rules` — both are followed."""
    rules.write_text(
        f"[General]\n{listing}\n\n[abc]\nDescription=Dim the terminal\nopacityactive=90\n",
        encoding="utf-8",
    )
    assert kwin_rule.install() is True
    parser = _read(rules)
    assert parser["abc"]["opacityactive"] == "90"
    (ours,) = _ours(parser)
    assert parser["General"]["Order"].split(",") == ["abc", ours]
    assert parser["General"]["rules"].split(",") == ["abc", ours]
    assert parser["General"]["count"] == "2"


def test_a_file_that_is_already_there_keeps_its_mode(rules):
    rules.write_text("[General]\ncount=0\nrules=\n", encoding="utf-8")
    os.chmod(rules, 0o644)
    kwin_rule.install()
    assert rules.stat().st_mode & 0o777 == 0o644


def test_a_new_file_is_owner_only(rules):
    kwin_rule.install()
    assert rules.stat().st_mode & 0o777 == 0o600


def test_nothing_is_claimed_when_the_write_fails(rules, monkeypatch):
    def _refuse(*_args):
        raise OSError("read-only file system")

    monkeypatch.setattr(kwin_rule, "_write", _refuse)
    assert kwin_rule.install() is False


def test_an_unreadable_file_is_not_a_crash(rules):
    rules.write_text("this is not an ini file\n= broken\n", encoding="utf-8")
    assert kwin_rule.is_installed() is False
    assert kwin_rule.install() is True


def test_the_rule_is_recognised_again_afterwards(rules):
    assert kwin_rule.is_installed() is False
    kwin_rule.install()
    assert kwin_rule.is_installed() is True


def test_kwin_not_answering_does_not_lose_the_rule(tmp_path, monkeypatch):
    """The file is on disk; a compositor that reloads later still picks it up."""
    path = tmp_path / "kwinrulesrc"
    monkeypatch.setattr(kwin_rule, "kwin_rules_path", lambda: path)
    monkeypatch.setitem(sys.modules, "dbus", None)  # `import dbus` then fails
    assert kwin_rule.install() is True
    assert kwin_rule.is_installed() is True


def test_kwin_is_asked_to_read_its_rules_again(monkeypatch):
    asked = []

    class _Kwin:
        @staticmethod
        def reconfigure(dbus_interface):
            asked.append(dbus_interface)

    class _Bus:
        @staticmethod
        def get_object(name, path, introspect):
            asked.append((name, path, introspect))
            return _Kwin

    monkeypatch.setitem(sys.modules, "dbus", SimpleNamespace(SessionBus=lambda: _Bus))
    assert kwin_rule._reconfigure() is True
    assert asked == [("org.kde.KWin", "/KWin", False), "org.kde.KWin"]


def test_a_desktop_without_kwin_is_not_an_error(monkeypatch, caplog):
    monkeypatch.setitem(sys.modules, "dbus", None)
    with caplog.at_level("INFO", logger="refrain.kwin_rule"):
        assert kwin_rule._reconfigure() is False
    assert "did not take the new window rule" in caplog.text


def test_a_write_that_cannot_be_replaced_cleans_up_after_itself(rules, monkeypatch):
    def _refuse(_src, _dst):
        raise OSError("cross-device link")

    monkeypatch.setattr(kwin_rule.os, "replace", _refuse)
    assert kwin_rule.install() is False
    assert not list(rules.parent.glob("*.refrain-tmp")), "no half-written file is left behind"


def test_the_spot_kwin_remembered_survives_a_second_run(rules):
    """KWin writes `position` into the rule itself; rewriting must not drop it."""
    kwin_rule.install()
    parser = _read(rules)
    (name,) = _ours(parser)
    text = rules.read_text(encoding="utf-8").replace(f"[{name}]", f"[{name}]\nposition=1200,300", 1)
    rules.write_text(text, encoding="utf-8")
    kwin_rule.install()
    assert _read(rules)[name]["position"] == "1200,300"


def test_a_first_run_leaves_the_spot_to_kwin(rules):
    kwin_rule.install()
    parser = _read(rules)
    (name,) = _ours(parser)
    assert "position" not in parser[name], "no corner to start in — KWin picks the first spot"
