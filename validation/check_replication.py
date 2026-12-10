"""Compare the installed app's outputs with the independent fixture manifest."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def compare(home: Path, install: Path) -> list[tuple[str, object, object]]:
    truth = json.loads((home / "ground-truth.json").read_text(encoding="utf-8"))
    wrapped = json.loads((install / "video/src/data/wrapped.json").read_text(encoding="utf-8"))
    resolved = json.loads((install / "data/papers.json").read_text(encoding="utf-8"))
    with (install / "data/review.csv").open(encoding="utf-8-sig", newline="") as fh:
        review = {row["doi"]: row for row in csv.DictReader(fh)}
    papers = {p["doi"]: p for p in resolved["papers"]}
    expected = truth["papers"]
    own = truth["own_paper"]["doi"]
    review_only = set(truth["review_only"])
    top = truth["top_paper"]
    chain = truth["redirect_chain"]
    event_days = {
        doi: sorted(event["time"][:10] for event in paper["events"])
        for doi, paper in papers.items() if doi != own
    }
    all_days = {day for days in expected.values() for day in days}
    consortium = papers.get(truth["consortium_paper"], {})
    return [
        ("Distinct papers", len(expected), wrapped["totals"]["papers"]),
        ("Visits", sum(map(len, expected.values())), wrapped["totals"]["visits"]),
        ("Reading days", len(all_days), wrapped["totals"]["days"]),
        ("Window", {"from": min(all_days), "to": max(all_days)}, wrapped["window"]),
        ("Review DOI match", [], sorted(set(expected) ^ review.keys())),
        ("Paper visit dates match", [], sorted(doi for doi in event_days.keys() | expected.keys()
                                               if event_days.get(doi) != expected.get(doi))),
        ("Review day and visit counts match", [], sorted(
            doi for doi, row in review.items() if doi in expected
            and (int(row["days"]), int(row["visits"])) != (len(set(expected[doi])), len(expected[doi]))
        )),
        ("Top paper", (top, len(set(expected[top]))), (wrapped["topPaper"]["doi"], wrapped["topPaper"]["days"])),
        ("Redirect chain visits", chain["expected_visits"], Counter(event_days.get(top, []))[chain["day"]]),
        ("Own paper flagged", [own], sorted(doi for doi, paper in papers.items() if paper["own"])),
        ("Own paper in review or video data", False, own in review or own in json.dumps(wrapped)),
        ("Peer-review papers in output", [], sorted(doi for doi in review_only
                                                   if doi in papers or doi in review or doi in json.dumps(wrapped))),
        ("Consortium has over 50 authors", True, len(consortium.get("authors", [])) > 50),
        ("Unresolved candidates", [], resolved["unresolved"]),
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("home", type=Path)
    parser.add_argument("install", type=Path)
    args = parser.parse_args()
    rows = compare(args.home, args.install)
    for name, expected, actual in rows:
        print(f"{'PASS' if expected == actual else 'FAIL'} {name} | expected {expected} | got {actual}")
    raise SystemExit(any(expected != actual for _, expected, actual in rows))
