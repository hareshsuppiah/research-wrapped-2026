"""The one-command entry point and settings typed by people new to config files."""

import shutil
import sys
from pathlib import Path

import config
import resolve

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import wrapped  # noqa: E402


def test_first_run_saves_surnames(tmp_path, monkeypatch):
    shutil.copy(ROOT / "config.example.toml", tmp_path)
    monkeypatch.setattr(wrapped, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["wrapped.py"])
    monkeypatch.setattr("builtins.input", lambda _="": "Müller, O’Brien")
    wrapped.first_run_settings()
    cfg = config.load(tmp_path / "config.toml")
    assert cfg.own_names == ["Müller", "O’Brien"]


def test_first_run_can_be_skipped(tmp_path, monkeypatch):
    shutil.copy(ROOT / "config.example.toml", tmp_path)
    monkeypatch.setattr(wrapped, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["wrapped.py"])
    monkeypatch.setattr("builtins.input", lambda _="": "")
    wrapped.first_run_settings()
    assert config.load(tmp_path / "config.toml").own_names == []


def test_first_run_leaves_existing_settings_alone(tmp_path, monkeypatch):
    (tmp_path / "config.toml").write_text("year = 2025\n", encoding="utf-8")
    monkeypatch.setattr(wrapped, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["wrapped.py"])
    monkeypatch.setattr("builtins.input", lambda _="": (_ for _ in ()).throw(AssertionError("asked again")))
    wrapped.first_run_settings()
    assert (tmp_path / "config.toml").read_text(encoding="utf-8") == "year = 2025\n"


def test_settings_typed_in_textedit(tmp_path):
    """Smart quotes from TextEdit or Word are straightened instead of failing."""
    f = tmp_path / "config.toml"
    f.write_text('year = 2025\n[you]\nnames = [“O’Brien”]\n[genres]\n“Sleep” = ‘sleep|circadian’\n', encoding="utf-8")
    cfg = config.load(f)
    assert cfg.year == 2025 and cfg.own_names == ["O'Brien"] and cfg.genres == {"Sleep": "sleep|circadian"}


def test_curly_and_straight_apostrophes_match():
    assert resolve.fold("O’Brien") == resolve.fold("O'Brien")
