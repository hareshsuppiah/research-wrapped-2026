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
import urllib.parse
import urllib.request
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import config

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


def get_json(url: str) -> dict | None:
    """GET a JSON API response, cached on disk by URL."""
    key = hashlib.sha1(url.encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if f.exists():
        return json.loads(f.read_text())
    for attempt in range(3):
        try:
            req = urllib.request.Request(with_auth(url), headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read())
            f.write_text(json.dumps(data))
            time.sleep(0.15)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                f.write_text("null")
                return None
            if e.code == 429 and attempt == 2:
                sys.exit("OpenAlex/Crossref daily limit reached. Set OPENALEX_API_KEY (free at "
                         "openalex.org) or rerun tomorrow: finished requests are cached.")
            time.sleep(2 * (attempt + 1))
        except Exception:
            time.sleep(2 * (attempt + 1))
    return None


def batch_dois(dois: list[str]) -> dict[str, dict]:
    found: dict[str, dict] = {}
    for i in range(0, len(dois), 40):
        chunk = dois[i : i + 40]
        filt = "|".join(f"https://doi.org/{urllib.parse.quote(d, safe='/:().-_;')}" for d in chunk)
        url = f"{OA}/works?filter=doi:{filt}&per-page=50&select={SELECT}"
        data = get_json(url) or {}
        for w in data.get("results", []):
            if w.get("doi"):
                found[w["doi"].lower().removeprefix("https://doi.org/")] = w
    return found


def single(path: str) -> dict | None:
    return get_json(f"{OA}/works/{path}?select={SELECT}")


def pii_to_doi(pii: str) -> str | None:
    data = get_json(f"https://api.crossref.org/works?filter=alternative-id:{pii}&rows=1&select=DOI")
    items = (data or {}).get("message", {}).get("items", [])
    return items[0]["DOI"].lower() if items else None


def crossref_date(msg: dict) -> str | None:
    """Earliest full (year-month-day) date Crossref has for when the work came out."""
    days = []
    for key in ("published-online", "published-print", "published", "issued", "posted"):
        for parts in (msg.get(key) or {}).get("date-parts") or []:
            if parts and len(parts) == 3 and all(parts):
                days.append(f"{parts[0]:04d}-{parts[1]:02d}-{parts[2]:02d}")
    return min(days) if days else None


def norm(t: str) -> str:
    return re.sub(r"[^\w ]", "", (t or "").lower()).strip()


def by_title(title: str) -> dict | None:
    if len(title) < 25:
        return None
    words = re.sub(r"[^\w\s-]", " ", title).split()
    q = urllib.parse.quote(" ".join(words)[:250])
    results = (get_json(f"{OA}/works?search={q}&per-page=5&select={SELECT}") or {}).get("results", [])
    # Second attempt: exact title-word match on the first 12 words
    q2 = urllib.parse.quote(" ".join(words[:12]))
    results += (get_json(f"{OA}/works?filter=title.search:{q2}&per-page=5&select={SELECT}") or {}).get("results", [])
    best, score = None, 0.0
    for w in results:
        s = SequenceMatcher(None, norm(title), norm(w.get("display_name", ""))).ratio()
        # Page titles are often truncated: allow prefix matches
        prefix = norm(title)[:60]
        if len(prefix) >= 20 and norm(w.get("display_name", "")).startswith(prefix):
            s = max(s, 0.9)
        if s > score:
            best, score = w, s
    return best if score >= 0.85 else None


def institutions(ids: set[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    ids_l = sorted(ids)
    for i in range(0, len(ids_l), 50):
        chunk = "|".join(x.rsplit("/", 1)[-1] for x in ids_l[i : i + 50])
        data = get_json(
            f"{OA}/institutions?filter=openalex:{chunk}&per-page=50"
            "&select=id,display_name,country_code,geo,type"
        ) or {}
        for inst in data.get("results", []):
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
    rows = list(csv.DictReader((cfg.data_dir / "events.csv").open()))

    # Group events by candidate key
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        key = (r["id_type"], r["id_value"] or norm(r["title"]))
        if key[1]:
            groups[key].append(r)

    works_by_key: dict[tuple[str, str], dict] = {}

    # PII -> DOI via Crossref, then treat as DOI
    for (t, v) in [k for k in groups if k[0] == "pii"]:
        doi = pii_to_doi(v)
        if doi:
            groups[("doi", doi)].extend(groups.pop((t, v)))

    doi_keys = [k for k in groups if k[0] == "doi"]
    found = batch_dois([v for _, v in doi_keys])
    for k in doi_keys:
        w = found.get(k[1]) or single(f"doi:{k[1]}")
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
    own_name = re.compile(r"\b(" + "|".join(map(re.escape, cfg.own_names)) + r")\b", re.I) if cfg.own_names else None
    own_ids = {i.rsplit("/", 1)[-1] for i in cfg.own_ids}
    for p in papers.values():
        p["own"] = any(
            (own_name and own_name.search(a["name"])) or (a["id"] or "").lower().rsplit("/", 1)[-1] in own_ids
            for a in p["authors"]
        )
        p["events"].sort(key=lambda e: e["time"])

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
    ))
    own = sum(p["own"] for p in papers.values())
    print(f"{len(groups)} candidates -> {len(papers)} papers ({own} own, excluded later), "
          f"{len(unresolved)} unresolved, {len(inst)} institutions -> {out}")


if __name__ == "__main__":
    main()
