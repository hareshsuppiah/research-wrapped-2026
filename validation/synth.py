"""Simulated readers: fake papers.json files that stress the stats and the video.

Each profile is a different kind of researcher or an awkward edge case. No
network is needed: the records have the same shape resolve.py writes.

    uv run python validation/synth.py              # stats + sanity checks for every profile
    uv run python validation/synth.py --render     # also render each profile's cards to out/validation/

tests/test_profiles.py runs the same profiles under pytest.
"""

from __future__ import annotations

import json
import random
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

import config  # noqa: E402
import stats  # noqa: E402

FIELDS = {
    "Arts and Humanities": (["History", "Philosophy", "Literature and Literary Theory"],
                            ["Past & Present", "Journal of the History of Ideas", "Mind", None]),
    "Physics and Astronomy": (["Nuclear and High Energy Physics", "Astronomy and Astrophysics"],
                              ["Physical Review Letters", "Journal of High Energy Physics", "arXiv"]),
    "Medicine": (["Cardiology and Cardiovascular Medicine", "Oncology", "Epidemiology"],
                 ["The Lancet", "BMJ", "JAMA", "New England Journal of Medicine"]),
    "Computer Science": (["Artificial Intelligence", "Computer Vision and Pattern Recognition"],
                         ["NeurIPS", "arXiv", "Communications of the ACM"]),
    "Social Sciences": (["Sociology and Political Science", "Education"],
                        ["American Sociological Review", "Social Forces", "SSRN Electronic Journal"]),
    "Economics, Econometrics and Finance": (["Economics and Econometrics"],
                                            ["Econometrica", "NBER Working Papers", "American Economic Review"]),
    "Chemistry": (["Organic Chemistry", "Physical and Theoretical Chemistry"],
                  ["Journal of the American Chemical Society", "Chemical Science", "Angewandte Chemie"]),
    "Mathematics": (["Algebra and Number Theory", "Geometry and Topology"],
                    ["Annals of Mathematics", "Inventiones mathematicae", "arXiv"]),
}
WORDS = ("analysis evidence model network history theory memory archive structure dynamics policy trial "
         "cohort quantum field symmetry protein synthesis catalyst market labour inequality migration "
         "learning vision language algebra manifold empire reform ritual narrative").split()
NAMES = {
    "latin": ["Ada Lovelace", "Alan Turing", "Marie Curie", "Rosalind Franklin", "Emmy Noether", "Carl Sagan",
              "Grace Hopper", "Barbara McClintock", "Lise Meitner", "Max Weber", "Hannah Arendt", "Amartya Sen"],
    "intl": ["王芳", "李伟", "محمد علي", "佐藤 健", "Jürgen Müller", "Søren Kierkegaard", "José Martí",
             "Nguyễn Văn An", "Olúfẹ́mi Táíwò", "Zoë Ångström", "Πέτρος Νικολάου", "Ivan Petrović"],
}
COUNTRIES = {  # code: (lat, lon)
    "US": (40.7, -74.0), "GB": (51.5, -0.1), "DE": (52.5, 13.4), "FR": (48.9, 2.35), "CN": (39.9, 116.4),
    "JP": (35.7, 139.7), "IN": (28.6, 77.2), "BR": (-23.5, -46.6), "ZA": (-33.9, 18.4), "AU": (-37.8, 145.0),
    "CA": (43.7, -79.4), "NG": (6.5, 3.4), "EG": (30.0, 31.2), "MX": (19.4, -99.1), "SE": (59.3, 18.1),
    "CH": (46.2, 6.1), "KR": (37.6, 127.0), "AR": (-34.6, -58.4), "IT": (41.9, 12.5), "NL": (52.4, 4.9),
}


def make(name: str, *, n: int, year: int, fields: list[str], seed: int, pub_years=(1950, None),
         authors=(1, 6), no_affil=0.1, mega=0, hidden_share=0.0, own=0, own_name="Müller",
         names="latin", repeat_days=(1, 4), blank=0.0, utc_offset=10, long_titles=False) -> dict:
    """Build one simulated reader. Returns {papers, institutions, config, expect}."""
    rng = random.Random(seed)
    tz = timezone(timedelta(hours=utc_offset))
    insts = {}
    for code, (lat, lon) in COUNTRIES.items():
        for k in range(3):
            iid = f"https://openalex.org/I{code}{k}"
            insts[iid] = {"id": iid, "display_name": f"University {k + 1} of {code}", "country_code": code,
                          "geo": {"latitude": lat + rng.uniform(-3, 3), "longitude": lon + rng.uniform(-3, 3)}}
    hidden_inst = "https://openalex.org/IHIDDEN"
    insts[hidden_inst] = {"id": hidden_inst, "display_name": "Home University", "country_code": "AU",
                          "geo": {"latitude": -37.7, "longitude": 145.0}}
    inst_ids = [i for i in insts if i != hidden_inst]
    pool = [(f"https://openalex.org/A{name[:3].upper()}{i}", rng.choice(NAMES[names]) + f" {chr(65 + i % 26)}{i}"
             if names == "latin" else NAMES[names][i % len(NAMES[names])]) for i in range(40)]
    consortium = [(f"https://openalex.org/ACMS{i}", f"Consortium Member {i}") for i in range(2500)]
    colleagues = [(f"https://openalex.org/ACOL{i}", f"Colleague {i}") for i in range(15)]  # people at the hidden institution

    def author(aid, aname, hidden=False):
        if hidden:
            ins = [hidden_inst]
        elif rng.random() < no_affil:
            ins = []
        else:
            ins = [rng.choice(inst_ids)]
        return {"name": aname, "id": aid, "position": "middle", "institutions": ins,
                "countries": [insts[i]["country_code"] for i in ins]}

    papers = []
    for i in range(n):
        field = rng.choice(fields)
        subfields, journals = FIELDS[field]
        hi = pub_years[1] or year
        pub_year = rng.randint(pub_years[0], hi) if rng.random() > 0.25 else rng.randint(max(pub_years[0], hi - 1), hi)
        pub = date(pub_year, rng.randint(1, 12), rng.randint(1, 28))
        is_hidden = i < int(n * hidden_share)
        is_own = i >= n - own
        if i < mega:
            auths = [author(a, nm) for a, nm in consortium]
            auths[0]["name"] = "CMS Collaboration"
        else:
            k = rng.randint(*authors)
            auths = [author(a, nm) for a, nm in rng.sample(pool, k)]
            if is_hidden:  # one of your colleagues is on it
                auths[0] = author(*rng.choice(colleagues), hidden=True)
        if is_own:
            auths.append({"name": own_name, "id": "https://openalex.org/AME", "position": "last",
                          "institutions": [], "countries": []})
        words = rng.sample(WORDS, rng.randint(3, 9))
        title = " ".join(words).capitalize()
        if long_titles and i % 3 == 0:
            title = (title + ": " + " ".join(rng.choices(WORDS, k=30))).capitalize()
        if names == "intl" and i % 2:
            title = rng.choice(["量子场论中的对称性", "الذاكرة والأرشيف في التاريخ", "Über die Theorie der Symmetrie",
                                "記憶と歴史の物語"])
        cites = int(rng.lognormvariate(2.5, 2)) if pub_year < year else rng.randint(0, 3)
        blank_meta = rng.random() < blank
        # reading days: first read after publication, inside the year
        first = max(date(year, 1, 1), pub + timedelta(days=rng.randint(0, 40)))
        if first.year > year:
            first = date(year, 12, rng.randint(1, 28))
        days = sorted({first + timedelta(days=rng.randint(0, 200)) for _ in range(rng.randint(*repeat_days))} | {first})
        days = [d for d in days if d.year == year] or [first]
        events = [{"time": datetime(d.year, d.month, d.day, rng.randint(0, 23), rng.randint(0, 59), tzinfo=tz).isoformat(),
                   "source": "chrome:Default", "host": "doi.org", "seconds": rng.randint(0, 600)}
                  for d in days for _ in range(rng.randint(1, 3))]
        papers.append({
            "openalex": f"https://openalex.org/W{name}{i}", "doi": f"10.9999/{name}.{i}",
            "title": None if blank_meta and i % 2 else title,
            "year": None if blank_meta else pub_year,
            "date": None if blank_meta else (f"{pub_year}-01-01" if i % 7 == 0 else pub.isoformat()),
            "type": rng.choice(["article", "article", "review", "book-chapter", "preprint"]),
            "cited_by": cites, "cited_by_crossref": None, "date_crossref": None,
            "journal": None if blank_meta else rng.choice(journals),
            "oa": rng.random() < 0.5,
            "topic": None if blank_meta else f"{rng.choice(subfields)} topic", "subfield": None if blank_meta else rng.choice(subfields),
            "field": None if blank_meta else field, "topics": [], "keywords": [],
            "authors": [] if blank_meta else auths, "references": [], "events": events, "own": is_own,
        })
    return {"papers": papers, "institutions": insts, "unresolved": [],
            "config": {"year": year, "hide": [hidden_inst] if hidden_share else []}}


# Each profile: a kind of reader, and the parameters that make it awkward.
PROFILES = {
    "historian": dict(n=40, year=2025, fields=["Arts and Humanities"], seed=1, pub_years=(1820, None),
                      authors=(1, 2), no_affil=0.7, utc_offset=-5),
    "particle-physicist": dict(n=60, year=2026, fields=["Physics and Astronomy", "Mathematics"], seed=2,
                               pub_years=(1964, None), mega=8, authors=(2, 12), utc_offset=1),
    "clinician": dict(n=120, year=2026, fields=["Medicine"], seed=3, pub_years=(1990, None), authors=(4, 20),
                      hidden_share=0.3, own=6, utc_offset=11),
    "economist": dict(n=50, year=2024, fields=["Economics, Econometrics and Finance", "Social Sciences"], seed=4,
                      pub_years=(1936, None), authors=(1, 4), utc_offset=-8),
    "chemist-multilingual": dict(n=70, year=2026, fields=["Chemistry", "Computer Science"], seed=5,
                                 pub_years=(2000, None), names="intl", long_titles=True, utc_offset=8),
    "tiny-reader": dict(n=3, year=2026, fields=["Computer Science"], seed=6, pub_years=(2026, 2026),
                        repeat_days=(1, 1), authors=(1, 2)),
    "heavy-reader": dict(n=2500, year=2026, fields=list(FIELDS), seed=7, pub_years=(1900, None), repeat_days=(1, 6),
                         utc_offset=13),
    "all-hidden": dict(n=20, year=2026, fields=["Medicine"], seed=8, hidden_share=1.0),
    "missing-metadata": dict(n=25, year=2026, fields=["Social Sciences"], seed=9, blank=0.6, no_affil=1.0),
}


def run_profile(name: str, out_dir: Path) -> tuple[dict, list[str]]:
    """Write the profile's papers.json, run stats on it, return (wrapped, problems)."""
    sim = make(name, **PROFILES[name])
    d = out_dir / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "papers.json").write_text(json.dumps({k: sim[k] for k in ("papers", "institutions", "unresolved")}), encoding="utf-8")
    cfg = config.Config(year=sim["config"]["year"], hide_institutions=sim["config"]["hide"], genres={},
                        data_dir=d, out=d / "wrapped.json", locale="en-GB")
    out, problems = stats.main(cfg)
    return out, problems


def render(name: str, wrapped: Path, dest: Path) -> None:
    """Render every card of one profile to a single image, using the AllCards composition."""
    video = ROOT / "video"
    live = video / "src" / "data" / "wrapped.json"
    backup = live.with_suffix(".json.bak")
    if live.exists():
        shutil.copy2(live, backup)
    try:
        shutil.copy2(wrapped, live)
        subprocess.run(["npx", "remotion", "still", "src/index.ts", "AllCards", str(dest), "--image-format=jpeg",
                        "--log=error"], cwd=video, check=True)
    finally:
        if backup.exists():
            shutil.move(backup, live)


if __name__ == "__main__":
    out_dir = ROOT / "data" / "validation"
    failed = 0
    for name in PROFILES:
        print(f"\n== {name} ==")
        out, problems = run_profile(name, out_dir)
        failed += bool(problems)
        if "--render" in sys.argv:
            dest = ROOT / "out" / "validation" / f"{name}.jpg"
            dest.parent.mkdir(parents=True, exist_ok=True)
            render(name, out_dir / name / "wrapped.json", dest)
            print(f"  cards -> {dest}")
    print(f"\n{len(PROFILES) - failed}/{len(PROFILES)} profiles passed every sanity check")
    sys.exit(1 if failed else 0)
