"""Finding browser history on Windows, Linux and macOS, simulated with a fake home folder."""

import sys
from pathlib import Path

import pytest

import config
import harvest
import resolve


def touch(p: Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"")


@pytest.fixture
def fake_home(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    for var in ("LOCALAPPDATA", "APPDATA", "XDG_CONFIG_HOME"):
        monkeypatch.delenv(var, raising=False)
    return tmp_path


def labels(cfg=None):
    return sorted(label for label, _ in harvest.find_histories(cfg or config.Config()))


def test_windows(fake_home, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(fake_home / "AppData/Local"))
    monkeypatch.setenv("APPDATA", str(fake_home / "AppData/Roaming"))
    touch(fake_home / "AppData/Local/Google/Chrome/User Data/Default/History")
    touch(fake_home / "AppData/Local/Microsoft/Edge/User Data/Profile 1/History")
    touch(fake_home / "AppData/Roaming/Mozilla/Firefox/Profiles/abc.default-release/places.sqlite")
    assert labels() == ["chrome:Default", "edge:Profile 1", "firefox:abc.default-release"]


def test_windows_without_env_vars(fake_home, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    touch(fake_home / "AppData/Local/Google/Chrome/User Data/Default/History")
    assert labels() == ["chrome:Default"]


def test_linux(fake_home, monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    touch(fake_home / ".config/google-chrome/Default/History")
    touch(fake_home / ".config/BraveSoftware/Brave-Browser/Profile 2/History")
    touch(fake_home / "snap/firefox/common/.mozilla/firefox/xyz.default/places.sqlite")
    assert labels() == ["brave:Profile 2", "chrome:Default", "firefox:xyz.default"]


def test_macos_only_chosen_browsers(fake_home, monkeypatch):
    monkeypatch.setattr(sys, "platform", "darwin")
    touch(fake_home / "Library/Application Support/Google/Chrome/Default/History")
    touch(fake_home / "Library/Application Support/Arc/User Data/Default/History")
    assert labels() == ["arc:Default", "chrome:Default"]
    assert labels(config.Config(browsers=["chrome"])) == ["chrome:Default"]


def test_locked_history_is_skipped_with_a_message(tmp_path, monkeypatch, capsys):
    db = tmp_path / "History"
    db.write_bytes(b"")

    def locked(*a, **k):
        raise PermissionError("in use")

    monkeypatch.setattr(harvest.shutil, "copy2", locked)
    assert harvest.history_events("chrome:Default", db, harvest.datetime.now(), harvest.datetime.now(), harvest.Rules()) == []
    assert "Quit it and run again" in capsys.readouterr().out


def test_not_a_database_is_skipped(tmp_path, capsys):
    db = tmp_path / "History"
    db.write_text("not sqlite", encoding="utf-8")
    assert harvest.history_events("file:History", db, harvest.datetime.now(), harvest.datetime.now(), harvest.Rules()) == []
    assert "skipping" in capsys.readouterr().out


@pytest.mark.parametrize("name, mine", [
    ("Jürgen Müller", True), ("JURGEN MULLER", True), ("Jürgen Müller-Schmidt", True),
    ("Anna Müllerová", False), ("Mueller", False),  # different people; "Mueller" needs its own entry
])
def test_own_name_ignores_accents_and_case(name, mine):
    is_own = resolve.own_matcher(config.Config(own_names=["Müller"]))
    assert is_own({"name": name, "id": None}) is mine


def test_own_openalex_id():
    is_own = resolve.own_matcher(config.Config(own_ids=["A5023888391"]))
    assert is_own({"name": "Someone Else", "id": "https://openalex.org/A5023888391"})
    assert not is_own({"name": "Someone Else", "id": "https://openalex.org/A1"})


@pytest.mark.parametrize("env, want", [
    ("en_AU.UTF-8", "en-AU"), ("de_DE@euro", "de-DE"), ("C", "en-US"), ("POSIX", "en-US"),
    ("English_United States", "en-US"),   # what Python reports on Windows; the video can't use it
])
def test_system_locale_is_a_valid_tag(env, want, monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("LC_ALL", env)
    monkeypatch.delenv("LANG", raising=False)
    monkeypatch.setattr(config.locale, "getlocale", lambda *a: (None, None))
    assert config.system_locale() == want
