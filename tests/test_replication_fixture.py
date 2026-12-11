"""Offline coverage for the installed-route replication fixture."""

import json
import sys
import time
from collections import Counter
from pathlib import Path

import harvest
import pytest

# Windows can't set the process time zone, and has no time zone database without tzdata,
# so replicate.py can't even be imported there
if not hasattr(time, "tzset"):
    pytest.skip("requires a configurable process time zone", allow_module_level=True)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "validation"))
from replicate import generate  # noqa: E402


@pytest.mark.skipif(not hasattr(time, "tzset"), reason="requires a configurable process time zone")
def test_takeout_replication_fixture(tmp_path, monkeypatch):
    home = tmp_path / "home"
    other_home = tmp_path / "other"
    generate(home, 2026)
    generate(other_home, 2026)
    archive, = harvest.find_google_exports(home)
    other_archive, = harvest.find_google_exports(other_home)
    assert archive.read_bytes() == other_archive.read_bytes()

    truth = json.loads((home / "ground-truth.json").read_text(encoding="utf-8"))
    assert 60 <= len(truth["papers"]) <= 100
    assert 150 <= truth["raw_visits"] <= 250
    # Match the real installer run's local dates, including the January redirect chain.
    try:
        with monkeypatch.context() as context:
            context.setenv("TZ", truth["timezone"])
            time.tzset()
            start = harvest.datetime(2026, 1, 1).astimezone()
            end = harvest.datetime(2027, 1, 1).astimezone()
            rows = harvest.takeout_events(archive, start, end, harvest.Rules())
            deduped = harvest.dedupe(rows)
    finally:
        time.tzset()

    assert Counter(row["id_type"] for row in deduped).keys() == {"doi", "pii", "pmid", "title"}
    assert len(rows) - len(deduped) == 2
    assert len(deduped) == sum(map(len, truth["papers"].values())) + len(truth["own_paper"]["days"])
    assert not set(truth["review_only"]) & {row["id_value"] for row in rows}
    assert {row["time"][5:7] for row in deduped} == {f"{month:02d}" for month in range(1, 13)}
