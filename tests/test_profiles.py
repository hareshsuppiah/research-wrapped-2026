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
