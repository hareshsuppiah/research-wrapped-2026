"""Step 2: resolve harvested identifiers to OpenAlex works and enrich them.

Only public identifiers (DOI, PMID, PMCID, PII) and page titles from journal
sites are sent to OpenAlex and Crossref. Your history, your name and your
config stay on your machine. Responses are cached in <data_dir>/cache/, so a
rerun costs nothing.
Writes <data_dir>/papers.json: one record per paper, with its reading events.

Optional environment variables:
  OPENALEX_API_KEY  free key from openalex.org (more daily requests)
  OPENALEX_MAILTO   your email, sent to OpenAlex and Crossref (their "polite pool")

Run: uv run python pipeline/resolve.py [--config config.toml]
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path

import config
import harvest

OA = "https://api.openalex.org"
UA = {"User-Agent": "research-wrapped/0.1"}
CACHE = config.ROOT / "data" / "cache"  # set from the config in main()

SELECT = ",".join([
    "id", "doi", "display_name", "publication_year", "publication_date", "type",
    "cited_by_count", "authorships", "primary_location", "primary_topic",
    "topics", "keywords", "open_access", "referenced_works", "ids",
])


def with_auth(url: str) -> str:
    """Add the optional API key / contact email. Done after hashing, so they never reach the cache."""
    params = {}
    if url.startswith(OA) and os.environ.get("OPENALEX_API_KEY"):
        params["api_key"] = os.environ["OPENALEX_API_KEY"]
    if os.environ.get("OPENALEX_MAILTO"):
        params["mailto"] = os.environ["OPENALEX_MAILTO"]
    if not params:
        return url
    return url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)


# Seconds between requests to each service. Crossref states its own limit in response
# headers (one request a second for anonymous use in Dec 2026); learn_gap() keeps up with it.
GAP = {"api.openalex.org": 0.15, "api.crossref.org": 1.0}
LAST: dict[str, float] = {}
NOTED: set[str] = set()
# OpenAlex costs, Dec 2026: fetching one work or institution by ID is free; a filtered list
# costs $0.0001 and a search $0.001, from a $0.10 daily budget shared by everyone on your
# network (a free API key gives you your own $1). So this script fetches everything one at a
# time and only searches for titles Crossref doesn't know. When the budget runs out, those
# searches are skipped and the run carries on.
BUDGET: dict = {"out": False, "skipped": set()}  # skipped: titles left for another day
OUTAGE = ("Can't reach OpenAlex, so there's nothing to look the papers up in. Check your internet\n"
          "connection and try again later. Finished lookups are saved, so it carries on where it stopped.")


def pace(host: str) -> None:
    wait = LAST.get(host, 0.0) + GAP.get(host, 0.2) - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    LAST[host] = time.monotonic()


def learn_gap(host: str, headers) -> None:
    """Crossref sends X-Rate-Limit-Limit requests per X-Rate-Limit-Interval: slow down to match."""
    try:
        n = int(headers.get("x-rate-limit-limit"))
        secs = float(str(headers.get("x-rate-limit-interval", "1s")).rstrip("s"))
        if n > 0:
            GAP[host] = secs / n * 1.05
    except (TypeError, ValueError):
        pass


def out_of_budget(headers) -> bool:
    """OpenAlex refuses a request that costs more than what's left of today's budget."""
    try:
        return int(headers.get("x-ratelimit-credits-required")) > int(headers.get("x-ratelimit-remaining"))
    except (TypeError, ValueError):
        return False


def retry_after(headers, attempt: int) -> float:
    try:
        return min(float(headers.get("retry-after")), 60.0)
    except (TypeError, ValueError):
        return 2.0 * (attempt + 1)


def get_json(url: str) -> dict | None:
    """GET a JSON API response, cached on disk by URL, at the pace each service allows."""
    key = hashlib.sha1(url.encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    host = urllib.parse.urlsplit(url).hostname or ""
    for attempt in range(5):
        pace(host)
        try:
            req = urllib.request.Request(with_auth(url), headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                learn_gap(host, r.headers)
                data = json.loads(r.read())
            f.write_text(json.dumps(data), encoding="utf-8")
            return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                f.write_text("null", encoding="utf-8")
                return None
            if e.code == 429:
                if host == "api.openalex.org" and out_of_budget(e.headers):
                    BUDGET["out"] = True  # paid requests wait for tomorrow; free ones still work
                    return None
                learn_gap(host, e.headers)
                time.sleep(retry_after(e.headers, attempt))
                continue
            time.sleep(2 * (attempt + 1))
        except Exception:
            time.sleep(2 * (attempt + 1))
    if host == "api.openalex.org":
        sys.exit(OUTAGE)
    if host not in NOTED:  # Crossref only adds citation counts and dates: carry on without them
        NOTED.add(host)
        print(f"  {host} is busy; some extra details are skipped this run (rerun later to fill them in)")
    return None


def single(path: str) -> dict | None:
    """One work by DOI, PubMed ID or OpenAlex ID. Free, so it never touches the daily budget."""
    return get_json(f"{OA}/works/{path}?select={SELECT}")


def by_doi(doi: str) -> dict | None:
    return single(f"doi:{urllib.parse.quote(doi, safe='/:().-_;')}")


def pii_to_doi(pii: str) -> str | None:
    data = get_json(f"https://api.crossref.org/works?filter=alternative-id:{pii}&rows=1&select=DOI")
    items = (data or {}).get("message", {}).get("items", [])
    return items[0]["DOI"].lower() if items else None


def hk_to_doi(value: str) -> str | None:
    """A Human Kinetics article ("ijspp/18/10/1219": journal, volume, issue, first page) -> DOI.
    Their article URLs carry no DOI. Crossref (free) is asked, and only an answer that matches
    all four, with the journal's code in the DOI, is used."""
    code, vol, issue, page = value.split("/")
    q = urllib.parse.quote(f"{code} {vol} {issue} {page}")
    data = get_json(f"https://api.crossref.org/works?filter=prefix:10.1123&query.bibliographic={q}"
                    "&rows=20&select=DOI,volume,issue,page")
    for it in (data or {}).get("message", {}).get("items", []):
        if (it.get("volume"), it.get("issue")) == (vol, issue) and (it.get("page") or "").split("-")[0] == page \
                and f"/{code}." in it.get("DOI", "").lower():
            return it["DOI"].lower()
    return None


def crossref_date(msg: dict) -> str | None:
    """Earliest full (year-month-day) date Crossref has for when the work came out."""
    days = []
    for key in ("published-online", "published-print", "published", "issued", "posted"):
        for parts in (msg.get(key) or {}).get("date-parts") or []:
            if parts and len(parts) == 3 and all(parts):
                days.append(f"{parts[0]:04d}-{parts[1]:02d}-{parts[2]:02d}")
    return min(days) if days else None


def fold(t: str) -> str:
    """Lowercase without accents, so "Müller", "Muller" and "MÜLLER" match ("Mueller" doesn't).
    Curly apostrophes count as straight ones: O’Brien is O'Brien."""
    t = (t or "").replace("\u2019", "'").replace("\u2018", "'")
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c)).lower()


def own_matcher(cfg: config.Config):
    """True for an author record that is you: a whole-word name match, or your OpenAlex ID."""
    names = [fold(n) for n in cfg.own_names if n.strip()]
    rx = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b") if names else None
    ids = {i.rsplit("/", 1)[-1].lower() for i in cfg.own_ids}
    return lambda a: bool((rx and rx.search(fold(a["name"]))) or (a["id"] or "").rsplit("/", 1)[-1].lower() in ids)


def norm(t: str) -> str:
    return re.sub(r"[^\w ]", "", (t or "").lower()).strip()


def similarity(title: str, other: str) -> float:
    """How alike a tab title and a catalogue title are, 0 to 1. Tab titles are often cut short,
    so a long shared start counts as a match."""
    a, b = norm(title), norm(other or "")
    score = SequenceMatcher(None, a, b).ratio()
    if len(a[:60]) >= 20 and b.startswith(a[:60]):
        score = max(score, 0.9)
    return score


def crossref_title_doi(title: str) -> str | None:
    """Crossref's free title search. Its records also carry translated titles."""
    q = urllib.parse.quote(title[:250])
    data = get_json(f"https://api.crossref.org/works?query.bibliographic={q}&rows=5&select=DOI,title")
    best, score = None, 0.0
    for item in (data or {}).get("message", {}).get("items", []):
        for t in item.get("title") or []:
            s = similarity(title, t)
            if s > score:
                best, score = item.get("DOI"), s
    return best.lower() if best and score >= 0.85 else None


def by_title(title: str) -> dict | None:
    """Find a paper from its tab title. Costs: Crossref is free, and fetching one OpenAlex work
    by DOI is free, so try that first. An OpenAlex search costs ten times a DOI batch from the
    shared daily budget, so it runs only when Crossref doesn't know the title, and is skipped
    once the budget is used up."""
    if not harvest.lookup_title(title):
        return None
    doi = crossref_title_doi(title)
    if doi:
        work = by_doi(doi)
        if work:
            return work
    if BUDGET["out"]:
        BUDGET["skipped"].add(title)
        return None
    words = re.sub(r"[^\w\s-]", " ", title).split()
    q = urllib.parse.quote(" ".join(words)[:250])
    data = get_json(f"{OA}/works?search={q}&per-page=5&select={SELECT}")
    if data is None and BUDGET["out"]:
        BUDGET["skipped"].add(title)
    results = (data or {}).get("results", [])
    scored = [(similarity(title, w.get("display_name", "")), w) for w in results]
    score, best = max(scored, key=lambda x: x[0], default=(0.0, None))
    return best if score >= 0.85 else None


def institutions(ids: set[str]) -> dict[str, dict]:
    """Each institution's country and coordinates, one at a time (free)."""
    out: dict[str, dict] = {}
    for i in sorted(ids):
        inst = get_json(f"{OA}/institutions/{i.rsplit('/', 1)[-1]}?select=id,display_name,country_code,geo,type")
        if inst:
            out[inst["id"]] = inst
    return out


def slim(w: dict) -> dict:
    loc = w.get("primary_location") or {}
    src = (loc.get("source") or {})
    pt = w.get("primary_topic") or {}
    return {
        "openalex": w["id"],
        "doi": (w.get("doi") or "").removeprefix("https://doi.org/"),
        "title": w.get("display_name"),
        "year": w.get("publication_year"),
        "date": w.get("publication_date"),
        "type": w.get("type"),
        "cited_by": w.get("cited_by_count", 0),
        "journal": src.get("display_name"),
        "oa": (w.get("open_access") or {}).get("is_oa"),
        "topic": pt.get("display_name"),
        "subfield": (pt.get("subfield") or {}).get("display_name"),
        "field": (pt.get("field") or {}).get("display_name"),
        "topics": [t["display_name"] for t in (w.get("topics") or [])[:3]],
        "keywords": [k["display_name"] for k in (w.get("keywords") or [])[:5]],
        "authors": [
            {
                "name": a["author"]["display_name"],
                "id": a["author"]["id"],
                "position": a.get("author_position"),
                "institutions": [i["id"] for i in a.get("institutions") or []],
                "countries": a.get("countries") or [],
            }
            for a in w.get("authorships") or []
        ],
        "references": w.get("referenced_works") or [],
    }


def main(cfg: config.Config | None = None) -> None:
    global CACHE
    cfg = cfg or config.load()
    CACHE = cfg.data_dir / "cache"
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader((cfg.data_dir / "events.csv").open(encoding="utf-8", newline="")))

    # Group events by candidate key
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        key = (r["id_type"], r["id_value"] or norm(r["title"]))
        if key[1]:
            groups[key].append(r)

    works_by_key: dict[tuple[str, str], dict] = {}

    # PII and Human Kinetics pages -> DOI via Crossref, then treat as DOI
    for (t, v) in [k for k in groups if k[0] in ("pii", "hk")]:
        doi = pii_to_doi(v) if t == "pii" else hk_to_doi(v)
        if doi:
            groups[("doi", doi)].extend(groups.pop((t, v)))

    for k in [k for k in groups if k[0] == "doi"]:
        w = by_doi(k[1])
        if w:
            works_by_key[k] = w
    for k in [k for k in groups if k[0] in ("pmid", "pmcid")]:
        w = single(f"{k[0]}:{k[1]}")
        if w:
            works_by_key[k] = w
    for k in [k for k in groups if k[0] == "title"]:
        w = by_title(groups[k][0]["title"])
        if w:
            works_by_key[k] = w
    # Fallback: IDs that OpenAlex/Crossref don't know, but the page title is usable
    for k in [k for k in groups if k not in works_by_key and k[0] != "title"]:
        titles = sorted({e["title"] for e in groups[k] if e["title"]}, key=len, reverse=True)
        for t in titles[:2]:
            w = by_title(t)
            if w:
                works_by_key[k] = w
                break

    # Merge on OpenAlex ID
    papers: dict[str, dict] = {}
    unresolved = []
    for k, evs in groups.items():
        w = works_by_key.get(k)
        if not w:
            unresolved.append({"key": f"{k[0]}:{k[1]}", "title": evs[0]["title"], "visits": len(evs)})
            continue
        p = papers.setdefault(w["id"], {**slim(w), "events": []})
        p["events"].extend(
            {"time": e["time"], "source": e["source"], "host": e["host"], "seconds": int(e["seconds"])}
            for e in evs
        )

    # Flag your own papers. This check runs locally; your name is never sent anywhere.
    is_own = own_matcher(cfg)
    for p in papers.values():
        p["own"] = any(is_own(a) for a in p["authors"])
        p["events"].sort(key=lambda e: e["time"])
    own = sum(p["own"] for p in papers.values())
    if cfg.own_names and len(papers) >= 10 and own / len(papers) > 0.25:
        print(f"  warning: {own} of {len(papers)} papers match your name {cfg.own_names}. If that's too many, "
              "your surname may be common: use [you] openalex_ids instead.")

    # Crossref as a second source for citations and publication dates (OpenAlex can lag).
    # arXiv/DataCite DOIs aren't in Crossref.
    for p in papers.values():
        if p["doi"] and not p["doi"].startswith("10.48550/"):
            data = get_json(f"https://api.crossref.org/works/{urllib.parse.quote(p['doi'], safe='/:().-_;')}")
            msg = (data or {}).get("message") or {}
            p["cited_by_crossref"] = msg.get("is-referenced-by-count")
            p["date_crossref"] = crossref_date(msg)

    inst_ids = {i for p in papers.values() for a in p["authors"] for i in a["institutions"]}
    inst = institutions(inst_ids)

    out = cfg.data_dir / "papers.json"
    out.write_text(json.dumps(
        {"papers": list(papers.values()), "institutions": inst, "unresolved": unresolved},
        indent=1,
    ), encoding="utf-8")
    own = sum(p["own"] for p in papers.values())
    print(f"{len(groups)} candidates -> {len(papers)} papers ({own} own, excluded later), "
          f"{len(unresolved)} unresolved, {len(inst)} institutions -> {out}")
    if BUDGET["skipped"]:
        n = len(BUDGET["skipped"])
        # The budget starts again at midnight UTC; say when that is on this computer's clock
        reset = (datetime.now(timezone.utc) + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        print(f"  {n} {'pages' if n > 1 else 'page'} with only a title needed an OpenAlex search, and today's free budget")
        print(f"  for your network is used up, so {'they are' if n > 1 else 'it is'} left out for now:")
        for t in sorted(BUDGET["skipped"])[:5]:
            print(f"    {t[:90]}")
        print(f"  Run this again after {reset.astimezone():%H:%M} your time to add {'them' if n > 1 else 'it'},"
              " or set OPENALEX_API_KEY (free at openalex.org).")


if __name__ == "__main__":
    main()
