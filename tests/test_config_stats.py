"""Tests for the config loader and the parts of step 3 that need no network."""

import config
import stats


def test_example_config_loads():
    cfg = config.load(config.ROOT / "config.example.toml")
    assert cfg.year >= 2024
    assert cfg.own_names == []
    assert cfg.genres == {}
    assert cfg.data_dir == config.ROOT / "data"


def test_demo_config_loads():
    cfg = config.load(config.ROOT / "examples" / "demo.toml")
    assert cfg.browsers == []
    assert cfg.downloads is False
    assert all(p.exists() for p in cfg.doi_files)


def test_genre_rules_pick_best_match():
    rules = [("Sleep", r"sleep|circadian"), ("AI", r"neural|language model")]
    sleepy = {"topic": "Sleep and Circadian Rhythms", "topics": [], "title": "Naps", "keywords": []}
    neural = {"topic": "", "topics": ["Neural Networks"], "title": "A language model", "keywords": []}
    other = {"topic": "Ocean currents", "topics": [], "title": "Tides", "keywords": []}
    assert stats.genre_of(sleepy, rules) == 0
    assert stats.genre_of(neural, rules) == 1
    assert stats.genre_of(other, rules) == 2  # Side Quests


def test_auto_genres_need_two_papers():
    papers = [{"subfield": "Genetics"}] * 3 + [{"subfield": "Oncology"}] * 2 + [{"subfield": "Botany"}]
    assert stats.auto_genres(papers) == ["Genetics", "Oncology"]


def test_short_authors():
    a = lambda *names: {"authors": [{"name": n} for n in names]}
    assert stats.short_authors(a("Ada Lovelace")) == "Lovelace"
    assert stats.short_authors(a("Ada Lovelace", "Charles Babbage")) == "Lovelace & Babbage"
    assert stats.short_authors(a("Ada Lovelace", "Charles Babbage", "Mary Somerville")) == "Lovelace et al."
    assert stats.short_authors(a("ATLAS Collaboration", "Ada Lovelace", "X Y")) == "ATLAS Collaboration et al."
