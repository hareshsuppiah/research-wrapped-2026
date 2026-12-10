"""Does the pipeline find papers in every field? A test against real papers.

For each of OpenAlex's 26 fields, take a random sample of real papers and
the web address a reader would actually visit (the publisher's page, as
OpenAlex records it: ScienceDirect, JSTOR, IEEE Xplore, Cambridge Core,
bioRxiv...). Write those visits into a fake Chrome history file, run the
whole pipeline on it, and count how many papers come back, and whether
they come back as the right paper.

    uv run python validation/fields.py [--per-field 10] [--seed 7] [--harvest-only]

--harvest-only stops after step 1 (no paper lookups), to check which pages
are recognised as papers without using the OpenAlex allowance.

Needs the network (a few hundred OpenAlex and Crossref requests; responses
are cached in data/validation-fields/cache, so reruns are free).
"""

from __future__ import annotations

import csv
import json
import random
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

import config  # noqa: E402
import harvest  # noqa: E402
import resolve  # noqa: E402
import stats  # noqa: E402

OA = "https://api.openalex.org"
WEBKIT_EPOCH = harvest.WEBKIT_EPOCH


def arg(name: str, default: int) -> int:
    return int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def utc_minute(t: datetime | str) -> str:
    """The UTC minute of a time, so daylight-saving changes don't break the matching."""
    t = datetime.fromisoformat(t) if isinstance(t, str) else t
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M")


def visit_url(work: dict) -> str | None:
    """The page a reader would most likely open: a publisher or repository page, not doi.org."""
    pages = []
    for loc in [work.get("primary_location") or {}, *(work.get("locations") or [])]:
        for key in ("landing_page_url", "pdf_url"):
            url = loc.get(key)
            if url and urlsplit(url).hostname not in (None, "doi.org", "dx.doi.org"):
                pages.append(url)
    if pages:
        return pages[0]
    return f"https://doi.org/{work['doi'][16:]}" if work.get("doi") else None


def sample(per_field: int, seed: int) -> list[dict]:
    fields = resolve.get_json(f"{OA}/fields?per-page=50&select=id,display_name")["results"]
    works = []
    for f in sorted(fields, key=lambda f: f["display_name"]):
        fid = f["id"].rsplit("/", 1)[-1]
        url = (f"{OA}/works?filter=primary_topic.field.id:{fid},publication_year:2000-2025,"
               f"type:article|review|preprint|book-chapter&sample={per_field}&seed={seed}&per-page={per_field}"
               "&select=id,doi,display_name,type,primary_location,locations")
        for w in (resolve.get_json(url) or {}).get("results", []):
            w["field"] = f["display_name"]
            works.append(w)
    return works


def fake_history(works: list[dict], db: Path, year: int, seed: int) -> dict[str, dict]:
    """A Chromium History file with one visit per work, each at its own minute. Returns minute -> work."""
    rng = random.Random(seed)
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    con.executescript("""create table urls (id integer primary key, url text, title text);
                         create table visits (id integer primary key, url int, visit_time int, visit_duration int);""")
    by_minute = {}
    t0 = datetime(year, 2, 1, 9, 0).astimezone()
    for i, w in enumerate(works):
        url = visit_url(w)
        if not url:
            continue
        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        title = f"{w['display_name']} | {src}" if src else w["display_name"]
        when = t0 + timedelta(days=rng.randint(0, 250), minutes=i)
        con.execute("insert into urls values (?, ?, ?)", (i + 1, url, title))
        con.execute("insert into visits values (?, ?, ?, ?)",
                    (i + 1, i + 1, int((when.timestamp() + WEBKIT_EPOCH) * 1e6), 60_000_000))
        by_minute[utc_minute(when)] = w | {"visited": url}
    con.commit()
    con.close()
    return by_minute


def main() -> None:
    per_field, seed, year = arg("--per-field", 10), arg("--seed", 7), 2026
    data = ROOT / "data" / "validation-fields"
    data.mkdir(parents=True, exist_ok=True)
    resolve.CACHE = data / "cache"
    resolve.CACHE.mkdir(exist_ok=True)

    works = sample(per_field, seed)
    by_minute = fake_history(works, data / "History", year, seed)
    cfg = config.Config(year=year, browsers=[], history_files=[data / "History"], downloads=False,
                        genres={}, data_dir=data, out=data / "wrapped.json", locale="en-GB")
    harvest.main(cfg)
    only_harvest = "--harvest-only" in sys.argv
    if not only_harvest:
        resolve.main(cfg)
        _, problems = stats.main(cfg)

    # Score each sampled work: recognised as a paper? resolved to the same OpenAlex work?
    found: dict[str, str] = {}  # minute -> OpenAlex ID it resolved to
    papers = [] if only_harvest else json.loads((data / "papers.json").read_text(encoding="utf-8"))["papers"]
    for p in papers:
        for e in p["events"]:
            found[utc_minute(e["time"])] = p["openalex"]
    with open(data / "events.csv", encoding="utf-8", newline="") as f:
        harvested = {utc_minute(r["time"]) for r in csv.DictReader(f)}

    rows = defaultdict(Counter)
    missed_hosts, wrong = Counter(), []
    for minute, w in by_minute.items():
        f = rows[w["field"]]
        f["sampled"] += 1
        host = urlsplit(w["visited"]).hostname
        if minute not in harvested:
            missed_hosts[host] += 1
            continue
        f["recognised"] += 1
        got = found.get(minute)
        if got == w["id"]:
            f["correct"] += 1
        elif got:
            f["wrong"] += 1
            wrong.append((w["display_name"][:60], w["visited"][:70], got))

    print(f"\n{'Field':45} {'sampled':>7} {'found':>6} {'right':>6} {'wrong':>6}")
    total = Counter()
    for name in sorted(rows):
        r = rows[name]
        total.update(r)
        print(f"{name[:45]:45} {r['sampled']:7} {r['recognised']:6} {r['correct']:6} {r['wrong']:6}")
    print(f"{'ALL FIELDS':45} {total['sampled']:7} {total['recognised']:6} {total['correct']:6} {total['wrong']:6}")
    print(f"\nfound {total['recognised'] / total['sampled']:.0%}, identified correctly "
          f"{total['correct'] / total['sampled']:.0%}, wrong matches {total['wrong']}")
    print("\nmost common pages not recognised as papers:")
    for host, n in missed_hosts.most_common(15):
        print(f"  {n:3}  {host}")
    if wrong:
        print("\nwrong matches:")
        for t in wrong:
            print("  ", t)
    if not only_harvest:
        print("\nsanity checks:", "all passed" if not problems else problems)


if __name__ == "__main__":
    main()
