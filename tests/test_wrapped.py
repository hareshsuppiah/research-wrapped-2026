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


def test_first_run_takes_surnames_from_rw_names(tmp_path, monkeypatch):
    """How the installers and AI agents answer the question without a keyboard."""
    shutil.copy(ROOT / "config.example.toml", tmp_path)
    monkeypatch.setattr(wrapped, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["wrapped.py"])
    monkeypatch.setenv("RW_NAMES", "Nakamura, Smith")
    monkeypatch.setattr("builtins.input", lambda _="": (_ for _ in ()).throw(AssertionError("asked anyway")))
    wrapped.first_run_settings()
    assert config.load(tmp_path / "config.toml").own_names == ["Nakamura", "Smith"]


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


OUT = {
    "top5": [{"id": "W1", "title": "First paper", "journal": "Sleep", "year": 2020},
             {"id": "W2", "title": "Second paper", "journal": None, "year": 2021}],
    "timeMachine": {"oldest": {"id": "W3", "title": "Old paper", "year": 1990},
                    "freshest": {"id": "W1", "title": "First paper", "year": 2020}},
    "classic": {"id": "W4", "title": "Cited paper", "year": 2001},
}


def test_named_papers_in_card_order_without_repeats():
    assert [p["id"] for p in wrapped.named_papers(OUT)] == ["W1", "W2", "W3", "W4"]


def test_unattended_run_lists_named_papers_with_ids(capsys):
    wrapped.list_named(config.Config(source=Path("config.toml")), OUT)
    out = capsys.readouterr().out
    assert "1. First paper (Sleep, 2020)  [W1]" in out and "[W4]" in out and "hide" in out


def test_hide_added_to_existing_line(tmp_path):
    f = tmp_path / "config.toml"
    f.write_text(Path(ROOT / "config.example.toml").read_text(encoding="utf-8"), encoding="utf-8")
    assert wrapped.add_hidden(f, [OUT["top5"][1], OUT["classic"]])
    assert config.load(f).hide == ["w2", "w4"]
    assert wrapped.add_hidden(f, [OUT["top5"][0], OUT["top5"][1]])  # W2 isn't added twice
    assert config.load(f).hide == ["w2", "w4", "w1"]
    assert "Kept off the cards" in f.read_text(encoding="utf-8")


def test_hide_added_when_settings_have_no_hide_line(tmp_path):
    f = tmp_path / "config.toml"
    f.write_text("year = 2026\n[privacy]\nhide_topics = ['x']\n[genres]\n", encoding="utf-8")
    assert wrapped.add_hidden(f, [OUT["classic"]])
    assert config.load(f).hide == ["w4"] and config.load(f).hide_topics == ["x"]
    g = tmp_path / "bare.toml"
    g.write_text("year = 2026\n", encoding="utf-8")
    assert wrapped.add_hidden(g, [OUT["classic"]]) and config.load(g).hide == ["w4"]


def test_hide_spread_over_lines_is_left_to_the_user(tmp_path):
    f = tmp_path / "config.toml"
    text = 'year = 2026\n[privacy]\nhide = [\n  "W9",\n]\n'
    f.write_text(text, encoding="utf-8")
    assert not wrapped.add_hidden(f, [OUT["classic"]])
    assert f.read_text(encoding="utf-8") == text


def test_review_hides_then_carries_on(tmp_path, monkeypatch):
    f = tmp_path / "config.toml"
    f.write_text(Path(ROOT / "config.example.toml").read_text(encoding="utf-8"), encoding="utf-8")
    answers = iter(["2", ""])
    monkeypatch.setattr("builtins.input", lambda _="": next(answers))
    after = {**OUT, "top5": [OUT["top5"][0]]}
    monkeypatch.setattr(wrapped.stats, "main", lambda cfg: (after, []))
    cfg = wrapped.review(config.load(f), OUT)
    assert cfg.hide == ["w2"]


def test_review_ignores_numbers_not_on_the_list(tmp_path, monkeypatch):
    f = tmp_path / "config.toml"
    f.write_text(Path(ROOT / "config.example.toml").read_text(encoding="utf-8"), encoding="utf-8")
    answers = iter(["9", "", ""])
    monkeypatch.setattr("builtins.input", lambda _="": next(answers))
    cfg = wrapped.review(config.load(f), OUT)
    assert cfg.hide == []


def test_video_tools_reinstalled_only_when_package_versions_change(tmp_path):
    import json

    def write(path, packages):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"lockfileVersion": 3, "packages": packages}))

    lock = {
        "": {"name": "research-wrapped-video"},
        "node_modules/remotion": {"version": "4.0.549"},
        "node_modules/@esbuild/win32-x64": {"version": "0.25.0", "optional": True},
        "node_modules/@esbuild/darwin-arm64": {"version": "0.25.0", "optional": True},
    }
    installed = {k: v for k, v in lock.items() if k and "win32" not in k}  # this computer's packages only
    assert not wrapped.video_tools_ready(tmp_path)  # nothing installed yet
    write(tmp_path / "package-lock.json", lock)
    assert not wrapped.video_tools_ready(tmp_path)
    write(tmp_path / "node_modules" / ".package-lock.json", installed)
    assert wrapped.video_tools_ready(tmp_path)  # however it was installed, no reinstall

    lock["node_modules/remotion"] = {"version": "4.0.560"}  # an update to the video tools
    write(tmp_path / "package-lock.json", lock)
    assert not wrapped.video_tools_ready(tmp_path)

    lock["node_modules/remotion"] = {"version": "4.0.549"}
    lock["node_modules/@esbuild/darwin-arm64"] = {"version": "0.26.0", "optional": True}
    write(tmp_path / "package-lock.json", lock)
    assert not wrapped.video_tools_ready(tmp_path)  # an installed optional package changed too


def test_video_tools_ready_for_this_checkout():
    """The packages installed here match package-lock.json (skipped if they aren't installed)."""
    import pytest

    if not (ROOT / "video" / "node_modules" / ".package-lock.json").exists():
        pytest.skip("video packages not installed")
    assert wrapped.video_tools_ready()
