"""Simulated researchers from many fields, plus awkward edge cases (validation/synth.py).

Every profile must pass all of pipeline/checks.py, and each has its own expectations.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "validation"))
import synth  # noqa: E402


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    out = tmp_path_factory.mktemp("profiles")
    return {name: synth.run_profile(name, out) for name in synth.PROFILES}


@pytest.mark.parametrize("name", list(synth.PROFILES))
def test_profile_passes_all_checks(results, name):
    wrapped, problems = results[name]
    assert problems == []


def test_physics_consortium_doesnt_take_over_top_authors(results):
    wrapped, _ = results["particle-physicist"]
    assert not any(a["name"].startswith(("Consortium", "CMS")) for a in wrapped["topAuthors"])
    assert wrapped["totals"]["authors"] > 2500  # but they still count in the totals


def test_clinician_hidden_and_own_papers(results):
    wrapped, _ = results["clinician"]
    assert wrapped["totals"]["papers"] == 114  # 120 minus 6 of their own
    assert wrapped["topPaper"] is not None
    assert all(not a["name"].startswith("Colleague") for a in wrapped["topAuthors"])
    # The video step opens the top paper's DOI link to take a picture of its page
    assert wrapped["topPaper"]["doi"].startswith("10.9999/") and wrapped["pagePicture"] is True


def test_everything_hidden_still_makes_a_video(results):
    wrapped, _ = results["all-hidden"]
    assert wrapped["totals"]["papers"] == 20
    assert wrapped["topPaper"] is None and wrapped["topAuthors"] == [] and wrapped["classic"] is None


def test_tiny_reader(results):
    wrapped, _ = results["tiny-reader"]
    assert wrapped["totals"]["papers"] == 3
    assert wrapped["timeMachine"]["span"] == 0  # the video skips the time-span card


def test_other_years_and_time_zones(results):
    assert results["historian"][0]["year"] == 2025
    assert results["economist"][0]["window"]["from"].startswith("2024")


def test_missing_metadata_names_only_titled_papers(results):
    wrapped, _ = results["missing-metadata"]
    assert wrapped["totals"]["countries"] == 0
    assert all(c["title"] for c in [wrapped["topPaper"], *wrapped["top5"]])


def test_non_latin_names_survive(results):
    wrapped, _ = results["chemist-multilingual"]
    names = " ".join(a["name"] for a in wrapped["topAuthors"])
    assert any(ord(ch) > 0x0600 for ch in names)


@pytest.mark.parametrize("setting", ["hide_topics", "hide"])
def test_hidden_topic_counts_but_is_never_named(tmp_path, setting):
    """A sensitive project's papers stay in the totals but off every card."""
    import json
    import checks
    import config
    import stats

    sim = synth.make("x", **synth.PROFILES["economist"])
    papers = sim["papers"]
    secret = [p for p in papers if p["title"]][:12]
    for p in secret:
        p["title"] = "Confidential fleet study: " + p["title"]
    (tmp_path / "papers.json").write_text(json.dumps({k: sim[k] for k in ("papers", "institutions", "unresolved")}),
                                          encoding="utf-8")
    base = dict(year=sim["config"]["year"], genres={}, data_dir=tmp_path, out=tmp_path / "w.json")
    shown, _ = stats.main(config.Config(**base))
    hide = {"hide_topics": ["fleet study"], "hide": [p["doi"] for p in secret]}[setting]
    out, problems = stats.main(config.Config(**base, **{setting: hide}))
    assert problems == []
    assert out["totals"] == shown["totals"]  # still counted
    assert not any("fleet study" in c["title"].lower() for c in checks.named_cards(out))
    assert any("fleet study" in c["title"].lower() for c in checks.named_cards(shown))  # the test means something
