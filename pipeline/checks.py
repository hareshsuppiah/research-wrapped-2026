"""Sanity checks on the numbers before they go into a public video.

stats.py runs these on every output and prints any problem. The tests run
them on simulated readers from many fields (validation/synth.py).
Each check returns a list of problems; an empty list means it passed.
"""

from __future__ import annotations

PERSONAS = {"The Deep Diver", "The Time Traveller", "The Cross-Pollinator", "The Early Adopter", "The Curator"}


def named_cards(out: dict) -> list[dict]:
    """Every paper the video shows by name."""
    tm = out["timeMachine"]
    cards = [out["topPaper"], *out["top5"], tm["oldest"], tm["freshest"], out["classic"],
             out["deepCuts"]["example"], *out["deepCuts"]["list"]]
    return [c for c in cards if c]


def run(out: dict, papers: list[dict], hidden_names: set[str], year: int) -> list[str]:
    """`papers` are the counted papers (own ones already removed), with stats.py's fields."""
    problems: list[str] = []

    def need(ok: bool, msg: str) -> None:
        if not ok:
            problems.append(msg)

    t = out["totals"]
    need(t["papers"] == len(papers) == len(out["tiles"]), "paper total disagrees with the paper list")
    need(sum(g["count"] for g in out["genres"]) == t["papers"], "genre counts don't add up to the paper total")
    need(abs(sum(g["share"] for g in out["genres"]) - 1) < 0.02, "genre shares don't add up to 100%")
    need(len(out["genres"]) <= 6, "more than six genres")
    need(1 <= t["days"] <= t["visits"], "reading days should be between 1 and the number of visits")
    need(out["window"]["from"] <= out["window"]["to"], "reading window is back to front")
    need(out["window"]["from"][:4] == out["window"]["to"][:4] == str(year), f"reading window is outside {year}")
    need(t["countries"] == len(out["countries"]), "country total disagrees with the country list")
    need(all(c["n"] >= 1 and c["name"] for c in out["countries"]), "a country has no name or no papers")
    need([c["n"] for c in out["countries"]] == sorted((c["n"] for c in out["countries"]), reverse=True),
         "countries aren't sorted")
    need(out["persona"]["name"] in PERSONAS, "unknown persona")
    need("Side Quests" not in out["persona"]["line"], "persona names the catch-all genre")

    # Nothing hidden or blank is ever named
    for c in named_cards(out):
        need(bool(c["title"]) and c["title"] not in ("None", "null"), "a named paper has no title")
        need(c["title"] not in hidden_names, f"hidden paper named on a card: {c['title'][:60]}")
    shown = [p for p in papers if not p.get("hidden") and p.get("title")]
    for a in out["topAuthors"]:
        mine = [p for p in shown if any(x["name"] == a["name"] for x in p["authors"])]
        need(bool(mine), f"top author {a['name']} only appears on hidden papers")
        need(a["papers"] <= len(mine), f"top author {a['name']} credited with papers that are hidden")
    need([a["papers"] for a in out["topAuthors"]] == sorted((a["papers"] for a in out["topAuthors"]), reverse=True),
         "top authors aren't sorted")

    # Time machine
    tm = out["timeMachine"]
    if tm["oldest"]:
        need(tm["span"] == tm["newestYear"] - tm["oldest"]["year"] >= 0, "time span doesn't match its two ends")
        need(all(tm["oldest"]["year"] <= p["year"] for p in papers if p["year"] and not p.get("hidden") and p.get("title")),
             "the 'oldest' paper isn't the oldest")
    if tm["freshest"]:
        need(tm["freshest"]["lagDays"] >= 0, "freshest paper was opened before it came out")

    # Citations
    journal = [p for p in papers if not p.get("hidden") and p.get("title") and p["type"] in ("article", "review")]
    if out["classic"]:
        need(out["classic"]["cited_by"] == max(p["cites"] for p in journal), "most-cited read isn't the most cited")
    for c in out["deepCuts"]["list"]:
        need(c["cited_by"] < 10 and c["year"] <= year - 2 and c["type"] in ("article", "review"),
             f"hidden gem breaks the rule: {c['title'][:60]}")
    need(out["deepCuts"]["count"] == len(out["deepCuts"]["list"]), "hidden gem count disagrees with the list")
    return problems
