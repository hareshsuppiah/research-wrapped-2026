"""Make an offline, reproducible coastal ecology reading fixture.

The base catalogue is Crossref's Estuarine, Coastal and Shelf Science journal
(ISSN 0272-7714), sampled from 2023–2024 and pinned in coastal-papers.tsv.
No catalogue API is needed to generate the fixture.
"""

import argparse
import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from zoneinfo import ZoneInfo

YEAR = 2026
ZONE = ZoneInfo("Pacific/Honolulu")
TOP = "10.1002/lno.11397"
OWN = "10.1038/ngeo1477"
CONSORTIUM = "10.1126/science.1261359"
TOP_TITLE = "Long-term trends and resilience of seagrass metabolism: A decadal aquatic eddy covariance study"
PUBLISHER = f"https://aslopubs.onlinelibrary.wiley.com/doi/full/{TOP}"
REVIEW_ONLY = {
    "10.1371/journal.pone.0111913": (
        "https://www.editorialmanager.com/example/download/10.1371/journal.pone.0111913",
        "Plastic Pollution in the World's Oceans",
    ),
    "10.1016/j.ecss.2024.109080": (
        "https://review.frontiersin.org/review/1234567/10.1016/j.ecss.2024.109080",
        "The dissolved oxygen variation in seagrasses is influenced by DOC excretion and its associated microbes",
    ),
}


def generate(home: Path, seed: int) -> None:
    rng = random.Random(seed)
    visits = []
    sessions = {}

    def visit(url: str, title: str, when: datetime) -> None:
        visits.append({
            "header": "Chrome", "title": f"Visited {title}", "titleUrl": url,
            "time": when.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        })

    def session(doi: str, title: str, when: datetime, *urls: str) -> None:
        sessions.setdefault(doi, []).append(when.date().isoformat())
        for i, url in enumerate(urls or (f"https://doi.org/{doi}",)):
            visit(url, title, when + timedelta(seconds=10 * i))

    with Path(__file__).with_name("coastal-papers.tsv").open(encoding="utf-8", newline="") as fh:
        papers = [(row["doi"], row["title"]) for row in csv.DictReader(fh, delimiter="\t")]
    rng.shuffle(papers)
    for i, (doi, title) in enumerate(papers):
        for month in rng.sample(range(1, 13), 3 if i % 3 == 0 else 2):
            session(doi, title, datetime(YEAR, month, rng.randint(1, 28), rng.randint(7, 21), i % 60, tzinfo=ZONE))

    for month in range(1, 13):
        when = datetime(YEAR, month, 1, 0, 5, tzinfo=ZONE)
        if month == 1:
            session(TOP, TOP_TITLE, when, f"https://doi.org/{TOP}", PUBLISHER,
                    f"https://aslopubs.onlinelibrary.wiley.com/doi/pdf/{TOP}")
        elif month == 2:
            session(TOP, TOP_TITLE, when, "https://www.jstor.org/stable/26938133")
        else:
            session(TOP, TOP_TITLE, when, PUBLISHER)

    session(OWN, "Seagrass ecosystems as a globally significant carbon stock", datetime(YEAR, 7, 1, 9, tzinfo=ZONE))
    session(CONSORTIUM, "Structure and function of the global ocean microbiome", datetime(YEAR, 8, 2, 12, tzinfo=ZONE))
    session("10.1073/pnas.0905620106", "Accelerating loss of seagrasses across the globe threatens coastal ecosystems",
            datetime(YEAR, 4, 2, 12, tzinfo=ZONE), "https://pubmed.ncbi.nlm.nih.gov/19587236/")
    session("10.48550/arxiv.1706.03762", "Attention Is All You Need", datetime(YEAR, 5, 2, 12, tzinfo=ZONE),
            "https://arxiv.org/abs/1706.03762")
    session("10.1016/j.ecss.2024.109096",
            "Identifying resilient areas for seagrass restoration by integrating suitability modelling and climate forecasting",
            datetime(YEAR, 6, 2, 12, tzinfo=ZONE),
            "https://www-sciencedirect-com.ezproxy.example.edu/science/article/pii/S0272771424004840")
    for url, title in REVIEW_ONLY.values():
        visit(url, title, datetime(YEAR, 9, 3, 14, tzinfo=ZONE))
    for month in range(1, 13):
        visit("https://mail.example.org/inbox", "Inbox", datetime(YEAR, month, 3, 10, tzinfo=ZONE))
        visit("https://news.example.org/coast", "Coastal news", datetime(YEAR, month, 3, 11, tzinfo=ZONE))
        visit("https://www.google.com/search?q=seagrass+monitoring", "Seagrass monitoring - Google Search",
              datetime(YEAR, month, 3, 12, tzinfo=ZONE))

    downloads = home / "Downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    archive = downloads / f"takeout-{YEAR}1231T235959Z-1-001.zip"
    member = ZipInfo("Takeout/My Activity/Chrome/MyActivity.json", (YEAR, 12, 31, 0, 0, 0))
    with ZipFile(archive, "w") as z:
        z.writestr(member, json.dumps(sorted(visits, key=lambda v: v["time"], reverse=True)), compress_type=ZIP_DEFLATED)

    own_dates = sessions.pop(OWN)
    expected = {
        "researcher": "Fictional coastal ecology researcher Tamsin Apostolaki",
        "surname": "Apostolaki",
        "timezone": ZONE.key,
        "seed": seed,
        "raw_visits": len(visits),
        "papers": {doi: sorted(days) for doi, days in sorted(sessions.items())},
        "top_paper": TOP,
        "own_paper": {"doi": OWN, "days": own_dates},
        "consortium_paper": CONSORTIUM,
        "review_only": REVIEW_ONLY,
        "redirect_chain": {"doi": TOP, "day": f"{YEAR}-01-01", "raw_visits": 3, "expected_visits": 1},
    }
    (home / "ground-truth.json").write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8")
    print(archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("home", type=Path, help="isolated home directory for the fixture")
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    generate(args.home, args.seed)
