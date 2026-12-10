"""Step 3: turn <data_dir>/papers.json into the numbers the video shows.

Writes the video's data file (video/src/data/wrapped.json by default) and
<data_dir>/review.csv: your reading list, to check by eye before you post.

Run: uv run python pipeline/stats.py [--config config.toml]
"""

from __future__ import annotations

import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime

import pycountry

import checks
import config

JOURNAL_TYPES = {"article", "review"}
SKIP_TYPES = {"dataset", "erratum", "paratext", "retraction", "peer-review"}
OTHER = "Side Quests"
MAX_GENRES = 5  # the video has room for five plus "Side Quests"
# Papers with more authors than this (big physics or genomics consortia) still count
# everywhere, but not toward "top authors": otherwise one CERN paper names 3,000 people.
MAX_AUTHORS = 50
# Stand-in colours for genres; the video keeps its own palette in video/src/data.ts
COLORS = ["#A797FF", "#CDF564", "#F58A7E", "#F7C65A", "#8DF0DF", "#F4F4EF"]


def auto_genres(papers: list[dict]) -> list[str]:
    """No [genres] in the config: use your most-read OpenAlex subfields."""
    top = Counter(p["subfield"] for p in papers if p.get("subfield")).most_common(MAX_GENRES)
    return [name for name, n in top if n >= 2]


def genre_of(p: dict, genres: list[tuple[str, str]]) -> int:
    """Index of the best matching genre, or len(genres) for "Side Quests"."""
    scores = []
    for _, pat in genres:
        rx = re.compile(pat, re.I)
        s = 3 * bool(rx.search(p.get("topic") or ""))
        s += 2 * sum(bool(rx.search(t)) for t in p.get("topics") or [])
        s += 2 * bool(rx.search(p.get("title") or ""))
        s += sum(bool(rx.search(k)) for k in p.get("keywords") or [])
        scores.append(s)
    best = max(scores)
    return scores.index(best) if scores and best >= 2 else len(genres)


def short_authors(p: dict) -> str:
    names = [a["name"] for a in p["authors"]]
    if not names:
        return ""
    first = names[0]
    # Group authors ("AI Cosmos Team") keep their full name
    last = first if re.search(r"\b(team|group|consortium|collaboration|committee)\b", first, re.I) else first.split()[-1]
    return last if len(names) == 1 else f"{last} & {names[1].split()[-1]}" if len(names) == 2 else f"{last} et al."


def came_out(p: dict) -> str | None:
    """Earliest full date the paper was public, from OpenAlex and Crossref.

    OpenAlex uses 1 January when it only knows the year, so a 1 January date
    counts only if Crossref has the same date.
    """
    oa, cr = p.get("date"), p.get("date_crossref")
    if oa and oa.endswith("-01-01") and cr != oa:
        oa = None
    dates = [d for d in (oa, cr) if d and len(d) == 10]
    return min(dates) if dates else None


def source_label(events: list[dict]) -> str:
    """Footnote for the end card, e.g. "Chrome history" or "Reading list"."""
    kinds = Counter(e["source"].split(":")[0] for e in events).most_common()
    names = {"file": "Reading list", "takeout": "Chrome history", "downloads": "Downloads", "firefox": "Firefox history"}
    labels = []
    for k, _ in kinds:
        label = names.get(k) or f"{k.capitalize()} history"
        if label not in labels:
            labels.append(label)
    return " + ".join(labels[:2])


def country(code: str) -> dict:
    c = pycountry.countries.get(alpha_2=code)
    name = getattr(c, "common_name", None) or (c.name if c else code)
    return {"code": code, "numeric": c.numeric if c else None, "name": name}


def main(cfg: config.Config | None = None) -> tuple[dict, list[str]]:
    cfg = cfg or config.load()
    YEAR = cfg.year
    raw = json.loads((cfg.data_dir / "papers.json").read_text(encoding="utf-8"))
    # Things to drop after checking review.csv: [privacy] exclude, or one per line in <data_dir>/exclude.txt
    excluded = set(cfg.exclude)
    exclude_txt = cfg.data_dir / "exclude.txt"
    if exclude_txt.exists():
        excluded |= {l.strip().lower() for l in exclude_txt.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}
    papers = [
        p for p in raw["papers"]
        if not p["own"] and p["type"] not in SKIP_TYPES
        and p["openalex"].lower() not in excluded and (p["doi"] or "").lower() not in excluded
    ]
    if not papers:
        sys.exit("No papers left once your own and excluded ones are removed, so there's nothing to show.")
    inst = raw["institutions"]
    if cfg.genres:  # your own rules: name = "regex" on topics, title and keywords
        genre_rules = list(cfg.genres.items())[:MAX_GENRES]
        for p in papers:
            p["genre"] = genre_of(p, genre_rules)
    else:  # one genre per top subfield
        subfields = auto_genres(papers)
        genre_rules = [(name, "") for name in subfields]
        for p in papers:
            p["genre"] = subfields.index(p["subfield"]) if p.get("subfield") in subfields else len(subfields)
    for p in papers:
        p["days"] = len({e["time"][:10] for e in p["events"]})
        p["visits"] = len(p["events"])
        p["first_read"] = p["events"][0]["time"][:10]
    papers.sort(key=lambda p: p["first_read"])

    # Hidden papers count toward totals but are never named: papers from [privacy] hide_institutions,
    # papers listed in hide, and papers whose title, journal, keywords or topics match hide_topics.
    # Affiliations are often missing, so also catch any author seen with a hidden affiliation elsewhere.
    hidden = set(cfg.hide_institutions)
    hidden_authors = {a["id"] for q in raw["papers"] for a in q["authors"] if a["id"] and hidden & set(a["institutions"])}
    hide_ids = set(cfg.hide)
    hide_rx = re.compile("|".join(f"(?:{t})" for t in cfg.hide_topics), re.I) if cfg.hide_topics else None
    for p in papers:
        by_inst = any(hidden & set(a["institutions"]) or a["id"] in hidden_authors for a in p["authors"])
        ids = {(p["doi"] or "").lower(), p["openalex"].lower(), p["openalex"].rsplit("/", 1)[-1].lower()}
        text = " ".join([p.get("title") or "", p.get("journal") or "", p.get("topic") or "",
                         *(p.get("topics") or []), *(p.get("keywords") or [])])
        p["hidden"] = by_inst or bool(hide_ids & ids) or bool(hide_rx and hide_rx.search(text))
        p["cites"] = max(p["cited_by"] or 0, p.get("cited_by_crossref") or 0)
    # Cards name papers, so only papers with a title can be featured
    featured = [p for p in papers if not p["hidden"] and (p["title"] or "").strip()]

    names = [g[0] for g in genre_rules] + [OTHER]
    colors = [COLORS[i % (len(COLORS) - 1)] for i in range(len(genre_rules))] + [COLORS[-1]]
    gcount = Counter(p["genre"] for p in papers)
    genres = [
        {"name": names[i], "color": colors[i], "count": gcount[i],
         "share": round(gcount[i] / len(papers), 3)}
        for i in sorted(gcount, key=lambda i: -gcount[i])
    ]

    # Authors on repeat: distinct papers per author ID
    by_author: dict[str, list] = defaultdict(list)
    author_meta: dict[str, dict] = {}
    for p in featured:
        if len(p["authors"]) > MAX_AUTHORS:
            continue
        for a in p["authors"]:
            key = a["id"] or f"name:{a['name'].lower()}"
            by_author[key].append(p)
            m = author_meta.setdefault(key, {"name": a["name"], "inst": Counter(), "cc": Counter()})
            m["inst"].update(a["institutions"])
            m["cc"].update(a["countries"])
    top_authors = []
    for aid, ps in sorted(by_author.items(), key=lambda kv: (-len(kv[1]), -sum(p["visits"] for p in kv[1])))[:5]:
        m = author_meta[aid]
        inst_id = m["inst"].most_common(1)[0][0] if m["inst"] else None
        top_authors.append({
            "name": m["name"], "papers": len(ps),
            "initials": "".join(w[0] for w in re.sub(r"[^\w\s-]", "", m["name"]).split()[:: max(1, len(m["name"].split()) - 1)])[:2].upper(),
            "institution": inst.get(inst_id, {}).get("display_name") if inst_id else None,
            "country": country(m["cc"].most_common(1)[0][0])["name"] if m["cc"] else None,
            "genre": Counter(p["genre"] for p in ps).most_common(1)[0][0],
        })

    n_authors = len({a["id"] or a["name"].lower() for p in papers for a in p["authors"]})
    ranked = sorted(featured, key=lambda p: (-p["days"], -p["visits"]))
    journals = Counter(p["journal"] for p in featured if p["journal"])

    def nice_title(t: str) -> str:
        t = re.sub(r"<[^>]+>", "", t or "").strip()
        return t.title() if t.isupper() or t.islower() else t

    def card(p: dict) -> dict:
        return {"id": p["openalex"].rsplit("/", 1)[-1], "title": nice_title(p["title"]), "authors": short_authors(p),
                "journal": nice_title(p["journal"]) or None, "year": p["year"],
                "days": p["days"], "visits": p["visits"], "genre": p["genre"], "cited_by": p["cites"],
                "type": p["type"], "doi": p["doi"] or None}

    # Time machine. Both papers are named on the card, so both come from `featured`.
    # "Came out" = the earliest full date OpenAlex or Crossref has (online-first usually).
    for p in papers:
        p["came_out"] = came_out(p)
    dated = [p for p in featured if p["year"]]
    oldest = min(dated, key=lambda p: p["year"]) if dated else None
    fresh = [((date.fromisoformat(p["first_read"]) - date.fromisoformat(p["came_out"])).days, p)
             for p in featured if p["came_out"]]
    fastest = min(((lag, p) for lag, p in fresh if lag >= 0), key=lambda x: x[0], default=None)
    newest_year = max((int(p["came_out"][:4]) if p["came_out"] else p["year"] for p in papers if p["year"]), default=None)
    years = Counter(p["year"] for p in papers if p["year"])

    # Classic vs deep cut
    journal_featured = [p for p in featured if p["type"] in JOURNAL_TYPES]
    classic = max(journal_featured, key=lambda p: p["cites"], default=None)
    # Deep cuts: journal papers at least 2 years old that are still under 10 citations (both sources agree)
    under10 = [p for p in journal_featured if p["year"] and p["year"] <= YEAR - 2 and p["cites"] < 10]

    # Where the research came from
    cc = Counter(c for p in papers for c in sorted({c for a in p["authors"] for c in a["countries"]}))
    inst_ids = Counter(i for p in papers for i in sorted({i for a in p["authors"] for i in a["institutions"]}))
    dots = []
    for iid, n in inst_ids.items():
        g = (inst.get(iid) or {}).get("geo") or {}
        if g.get("latitude") is not None:
            dots.append({"lat": round(g["latitude"], 3), "lon": round(g["longitude"], 3), "n": n,
                         "genre": Counter(p["genre"] for p in papers
                                          if any(iid in a["institutions"] for a in p["authors"])).most_common(1)[0][0]})

    # Reading personality (simple, transparent rules)
    fields = {p["field"] for p in papers if p["field"]}
    named = [g for g in genres if g["name"] != OTHER]
    top_share = named[0]["share"] if named else 0
    ages = [YEAR - p["year"] for p in papers if p["year"]]
    new_share = sum(p["year"] == YEAR for p in papers) / len(papers)
    if top_share >= 0.5:
        persona = ("The Deep Diver", f"{top_share:.0%} of your reading was {named[0]['name']}.")
    elif ages and statistics.median(ages) >= 8:
        persona = ("The Time Traveller", "You keep going back to the foundations.")
    elif len(fields) >= 6 and top_share < 0.4:
        persona = ("The Cross-Pollinator",
                   f"{len(fields)} fields, {len(cc)} countries. You carry ideas from one field into another.")
    elif new_share >= 0.4:
        persona = ("The Early Adopter", "If it came out this year, you'd already read it.")
    else:
        persona = ("The Curator", "No single topic took over your year.")

    events = [e for p in papers for e in p["events"]]
    span = sorted(e["time"][:10] for e in events)
    out = {
        "year": YEAR,
        "window": {"from": span[0], "to": span[-1]},
        "totals": {
            "papers": len(papers), "visits": len(events), "days": len({e["time"][:10] for e in events}),
            "journals": len({p["journal"] for p in papers if p["journal"]}),
            "authors": n_authors, "countries": len(cc), "institutions": len(inst_ids),
            "fields": len(fields), "open_access": round(sum(bool(p["oa"]) for p in papers) / len(papers), 3),
        },
        "genres": genres,
        "genreColors": colors,
        "genreNames": names,
        "tiles": [{"g": p["genre"], "y": p["year"]} for p in papers],
        "topAuthors": top_authors,
        "topJournals": [{"name": nice_title(j), "papers": n} for j, n in journals.most_common(5)],
        "topPaper": card(ranked[0]) if ranked else None,
        "top5": [card(p) for p in ranked[:5]],
        "timeMachine": {
            "oldest": card(oldest) if oldest else None,
            "span": newest_year - oldest["year"] if oldest else 0, "newestYear": newest_year,
            "freshest": {**card(fastest[1]), "lagDays": fastest[0]} if fastest else None,
            "thisYear": years.get(YEAR, 0),
            "years": sorted([{"year": y, "n": n} for y, n in years.items()], key=lambda d: d["year"]),
        },
        "classic": card(classic) if classic else None,
        "deepCuts": {"count": len(under10), "example": card(min([p for p in under10 if p["cites"] >= 1 and p is not oldest
                                         and "proceedings" not in (p["journal"] or "").lower()] or under10,
                                        key=lambda p: (p["cites"], p["year"]))) if under10 else None,
                     "list": [card(p) for p in sorted(under10, key=lambda p: p["cites"])]},
        "countries": [{**country(c), "n": n} for c, n in cc.most_common()],
        "dots": dots,
        "persona": {"name": persona[0], "line": persona[1]},
        "source": source_label(events),
        "pagePicture": cfg.page_picture,
        "generated": datetime.now().isoformat(timespec="seconds"),
    }
    hidden_titles = {nice_title(p["title"]) for p in papers if p["hidden"]}
    problems = checks.run(out, papers, hidden_titles, YEAR)
    for msg in problems:
        print(f"  CHECK FAILED: {msg}")
    cfg.out.parent.mkdir(parents=True, exist_ok=True)
    cfg.out.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")

    review = cfg.data_dir / "review.csv"
    with review.open("w", newline="", encoding="utf-8-sig") as fh:  # -sig: Excel opens it correctly
        w = csv.writer(fh)
        w.writerow(["genre", "days", "visits", "year", "journal", "title", "authors", "doi", "openalex"])
        for p in ranked:
            w.writerow([names[p["genre"]], p["days"], p["visits"], p["year"], p["journal"], p["title"],
                        short_authors(p), p["doi"], p["openalex"]])

    t = out["totals"]
    print(f"{t['papers']} papers, {t['countries']} countries, {t['journals']} journals, persona: {persona[0]}")
    print(f"your history covers {span[0]} to {span[-1]} (the video doesn't show these dates)")
    for g in genres:
        print(f"  {g['name']:26} {g['count']:3}  {g['share']:.0%}")
    print("top authors:", [(a['name'], a['papers']) for a in top_authors])
    if out["topPaper"]:
        print("top paper:", out["topPaper"]["title"][:70], out["topPaper"]["days"], "days")
    print("sanity checks:", "all passed" if not problems else f"{len(problems)} failed")
    print(f"-> {cfg.out}\n-> {review} (check this before posting)")
    return out, problems


if __name__ == "__main__":
    main()
