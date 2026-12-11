"""Step 1: find every visit to a research paper in your local reading traces.

Reads local files only: browser history databases, optional Google Takeout
exports, optional DOI lists and (on macOS) PDFs in ~/Downloads.
Writes <data_dir>/events.csv: one row per visit that points at a paper,
with the identifier we could pull out of the URL (DOI, PMID, PMCID, PII)
or, failing that, the page title.

Run: uv run python pipeline/harvest.py [--config config.toml]
"""

from __future__ import annotations

import contextlib
import csv
import json
import os
import plistlib
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import config

# ---------------------------------------------------------------------------
# Where browsers keep their history. Chromium browsers share one format.

# Relative to each OS's app-data folder (see app_dirs). Chromium browsers share one format.
CHROMIUM = {
    "chrome": {"darwin": "Google/Chrome", "linux": "google-chrome", "win32": "Google/Chrome/User Data"},
    "chromium": {"darwin": "Chromium", "linux": "chromium", "win32": "Chromium/User Data"},
    "edge": {"darwin": "Microsoft Edge", "linux": "microsoft-edge", "win32": "Microsoft/Edge/User Data"},
    "brave": {"darwin": "BraveSoftware/Brave-Browser", "linux": "BraveSoftware/Brave-Browser",
              "win32": "BraveSoftware/Brave-Browser/User Data"},
    "arc": {"darwin": "Arc/User Data"},
    "vivaldi": {"darwin": "Vivaldi", "linux": "vivaldi", "win32": "Vivaldi/User Data"},
}


def app_dirs() -> dict[str, list[Path]]:
    """Where each OS keeps per-user app data (Linux snaps keep their own copy)."""
    home = Path.home()
    return {
        "darwin": [home / "Library/Application Support"],
        "linux": [Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config"), home / "snap/chromium/common"],
        "win32": [Path(os.environ.get("LOCALAPPDATA") or home / "AppData/Local")],
    }


def firefox_dirs() -> list[Path]:
    home = Path.home()
    return {
        "darwin": [home / "Library/Application Support/Firefox/Profiles"],
        "linux": [home / ".mozilla/firefox", home / ".config/mozilla/firefox", home / "snap/firefox/common/.mozilla/firefox"],
        "win32": [Path(os.environ.get("APPDATA") or home / "AppData/Roaming") / "Mozilla/Firefox/Profiles"],
    }.get(sys.platform, [])


WEBKIT_EPOCH = 11644473600  # seconds between 1601-01-01 (Chromium's epoch) and 1970-01-01

# ---------------------------------------------------------------------------
# What counts as a paper.

# Never count these as reading. Manuscripts in peer review and submission systems
# are confidential, and logins, profiles and proofs are not reading.
EXCLUDE_HOSTS = [
    r"review\.", r"submission\.", r"editorialmanager", r"manuscriptcentral", r"scholarone",
    r"ejournalpress", r"loop\.frontiersin", r"myfrontiers", r"research-topic-management-app",
    r"proofcentral", r"oauth", r"login\.", r"id\.elsevier", r"orcid\.org", r"scienceconnect\.io",
    r"covidence",
]
EXCLUDE_PATH = re.compile(r"/(review|reviewer|submission|login|signin|oauth|authorize)\b", re.I)

# Journal pages with no ID in the URL, known to be one paper per page
TITLE_HOSTS = {
    "academic.oup.com": r"/article",
    "bjsm.bmj.com": r"/content/\d+",
    "journals.humankinetics.com": r"/view/journals/.+/article",
    "www.researchgate.net": r"/publication/\d+",
    "www.semanticscholar.org": r"/paper/",
    "sportrxiv.org": r"/preprint/view/",
    "www.sciencedirect.com": r"/science/article/",
    "journals.lww.com": r"/.+/(fulltext|abstract)/",
    "www.tandfonline.com": r"/doi/",
    "journals.sagepub.com": r"/doi/",
    "onlinelibrary.wiley.com": r"/doi/",
    "link.springer.com": r"/(article|chapter)/",
    "www.mdpi.com": r"/\d{4}-\d{3}[\dX]/\d+/\d+/\d+",
    "journals.plos.org": r"/article",
    "www.nature.com": r"/articles/",
    "europepmc.org": r"/article/",
    "papers.ssrn.com": r"abstract",
    # field-specific indexes and preprint servers
    "ideas.repec.org": r"^/[abchp]/",
    "econpapers.repec.org": r"/(RePEc:|article/|paper/|bookchap/)",
    "zbmath.org": r"^/(\d+|\?q=an:)",
    "inspirehep.net": r"^/literature/\d+",
    "osf.io": r"^/(preprints/[a-z]+/)?[a-z0-9]{5}(/|$)",
    "jglobal.jst.go.jp": r"^/(detail|public/\d+|en/detail)",
    "cds.cern.ch": r"^/record/\d+",
    "dergipark.org.tr": r"/(download/article-file|pub/[^/]+/(issue|article))",
    "doaj.org": r"^/article/[0-9a-f]{20,}",
}

# Every other site: pages with no identifier in the URL can still be one paper; then the tab title is
# looked up by title. Rather than list every journal in the world, use two signals:
# a scholarly-looking site AND an article-looking path. The title match in
# resolve.py (85% similar) stops a stray news page from becoming a paper.
SCHOLARLY_HOST = re.compile(
    r"journal|revista|revue|zeitschrift|ojs|repositor|dspace|eprint|digitalcommons|scholar|librar|"
    r"\.edu(\.|$)|\.ac\.|univ|academ|acta|pubs?\.|publish|press|scielo|cnki|cqvip|jst\.go|nii\.ac|"
    r"kci\.go|airiti|kstudy|cyberleninka|elibrary|hal\.|archives-ouvertes|muse\.jhu|jstor|ieee|acm\.org|"
    r"sciencedirect|springer|wiley|tandfonline|sagepub|cambridge\.org|oup\.com|mdpi|frontiersin|plos|"
    r"hindawi|dovepress|biorxiv|medrxiv|osf\.io|ssrn|repec|nber|semanticscholar|researchgate|europepmc|"
    r"openreview|aclanthology|proceedings|thecvf|neurips|pmlr|bmj|nejm|thelancet|jamanetwork|cell\.com|"
    r"nature\.com|science\.org|pnas|annualreviews|iop\.org|aps\.org|rsc\.org|acs\.org|degruyter|brill|"
    r"karger|thieme|liebertpub|emerald|igi-global|worldscientific|ingentaconnect|bioone|ahajournals|"
    r"physiology\.org|humankinetics|lww\.com|ovid|ebsco|proquest|zenodo|figshare|peerj|elifesciences|"
    r"f1000|cureus|biomedcentral|scirp|ajol|redalyc|dialnet|persee|cairn|erudit|openedition|core\.ac|"
    r"publications?\.|bepress|commons|scholarworks|scholarship|(^|[.-])(lib|bib)\w*\.|adsabs|inspirehep|"
    r"thaijo|garuda|neliti|sinta|jstage|j-stage|koreascience|dbpia|riss\.kr|ndl\.go|mathnet",
    re.I,
)
ARTICLE_PATH = re.compile(
    r"/(articles?|papers?|publications?|records?|items?|details?|abstracts?|abs|full|fulltext|doi|content|"
    r"documents?|stable|handle|bitstream|download|view|chapters?|pdf|preprints?|eprints?|kcms|naid|theses|"
    r"thesis|qk|a)[/._-][^/]|arti(cle)?_?view|view_?arti(cle)?|viewcontent|viewfile|getfile|getft|"
    r"bwmeta1\.element|/[a-z0-9]+-\d{8}(v\d+)?(/|$|\.)|\.pdf$|/pdf$|-fulltext-article-|/hal-\d+",
    re.I,
)
NOT_ARTICLE = re.compile(
    r"/(news|events?|blog|stories|search|login|signin|account|cart|subscribe|toc|issues?|about|authors?|"
    r"submit|submissions|guides?|people|staff|profiles?|courses?|calendar|library-services|d2l|webapps|"
    r"moodle|mod|ultra|portal|publish(ing)?|create|new|edit|upload|settings|help|support|faq|polic(y|ies)|"
    r"guidelines|careers|jobs)(/|$)|overview|configurable|cookie",
    re.I,
)
# University systems that are not reading: course sites, mail, sign-in, portals
NOT_SCHOLARLY_HOST = re.compile(
    r"^(lms|canvas|moodle|blackboard|learn|d2l|brightspace|echo360|mail|webmail|outlook|portal|intranet|"
    r"my|sso|login|auth|idp|calendar|timetable|students?|staff|apply|admissions|events|news|shop|store|"
    r"polic(y|ies)|help|support|docs|alumni|search|discover|primo|catalog(ue)?|ebookcentral|careers|jobs|giving)[.-]",
    re.I,
)
# Open Journal Systems, used by tens of thousands of journals on their own domains
OJS_PATH = re.compile(r"/index\.php/[^/]+/(article|preprint|catalog)/(view|download|viewFile)/\d+", re.I)
# Digital Commons (/collection/123) and EPrints (/12345/) repositories
REPO_HOST = re.compile(r"digitalcommons|scholarworks|scholars?\.|bepress|scholarship|commons|repositor|eprints", re.I)
REPO_PATH = re.compile(r"^/([\w-]+/){1,2}\d+/?$|^/\d+/?$")
# Persistent-link services that always point at one document
PID_HOSTS = {"hdl.handle.net", "urn.kb.se", "nbn-resolving.org", "nbn-resolving.de", "id.nii.ac.jp"}

# Scripts written without spaces between words (Chinese, Japanese, Thai...)
NO_SPACES = re.compile(r"[\u0E00-\u0E7F\u3040-\u30FF\u3400-\u9FFF\uF900-\uFAFF]")


def lookup_title(t: str) -> bool:
    """Is a tab title specific enough to find one paper by? Three words and 25 characters,
    or eight characters in a script written without spaces."""
    return len(NO_SPACES.findall(t)) >= 8 or (len(t.split()) >= 3 and len(t) >= 25)


def article_page(host: str, path: str) -> bool:
    pat = TITLE_HOSTS.get(host)
    if pat:
        return bool(re.search(pat, path))
    if host in PID_HOSTS or OJS_PATH.search(path) or (host == "openreview.net" and path in ("/forum", "/pdf")):
        return True
    if REPO_HOST.search(host) and REPO_PATH.match(path) and not NOT_SCHOLARLY_HOST.match(host):
        return True
    return bool(SCHOLARLY_HOST.search(host) and not NOT_SCHOLARLY_HOST.match(host)
                and ARTICLE_PATH.search(path) and not NOT_ARTICLE.search(path))


DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s?#&\"'<>]+)", re.I)
HK_DOI_RE = re.compile(r"article-(10\.\d{4,9})-([a-z]+\.\d{4}-\d{4})", re.I)  # Human Kinetics URLs
DOI_TAIL = re.compile(
    r"(/(full|abstract|pdf|epdf|pdfdirect|fulltext|summary|meta|figures|references|"
    r"tables|metrics|suppl(ementary)?|info|citedby|reader|html|xml|[0-9a-f]{6,}\.pdf|"
    r"[^/]*\.pdf)|\.pdf|\.full|\.abstract|\.long|;.*|\)$|\.$|,$)$",
    re.I,
)
PROXY_LABEL = r"(?:ezproxy|ezp|ez|libproxy|proxy)\d*"


@dataclass(frozen=True)
class Rules:
    exclude_host: re.Pattern = re.compile(r"(^|\.)(" + "|".join(EXCLUDE_HOSTS) + ")")
    proxy_suffixes: tuple[str, ...] = ()


def rules_for(cfg: config.Config) -> Rules:
    return Rules(
        exclude_host=re.compile(r"(^|\.)(" + "|".join(EXCLUDE_HOSTS + cfg.exclude_hosts) + ")"),
        proxy_suffixes=tuple(cfg.proxy_suffixes),
    )


def unproxy(host: str, suffixes: tuple[str, ...] = ()) -> str:
    """Undo library proxy (EZproxy) host rewriting.

    www-sciencedirect-com.ezproxy.uni.edu -> www.sciencedirect.com
    www.sciencedirect.com.ezproxy.uni.edu -> www.sciencedirect.com
    """
    host = host.lower()
    inner = next((host[: -len(s) - 1] for s in suffixes if host.endswith("." + s)), None)
    if inner is None:
        m = re.match(rf"^([a-z0-9-]+-[a-z]{{2,4}})\.(?:[a-z0-9-]+\.)*?{PROXY_LABEL}\.", host)
        if m:
            inner = m.group(1)
        else:
            m = re.match(rf"^(.+?\.(?:com|org|net|edu|gov|io|int))\.{PROXY_LABEL}\.", host)
            return m.group(1) if m else host
    if "." in inner:
        return inner
    # EZproxy writes "." as "-" and a real "-" as "--"
    return inner.replace("--", "\0").replace("-", ".").replace("\0", "-")


def clean_doi(doi: str) -> str:
    doi = unquote(doi).strip()
    # LWW appends "~title-slug"; search URLs append "+more+words"; supplements add /MediaObjects
    doi = re.split(r"[~+]|/mediaobjects", doi, flags=re.I)[0].rstrip(".,;)")
    if doi.lower().endswith(".pdf") and doi.count("/") == 1:  # Springer ".../10.1007/s123.pdf"
        doi = doi[:-4]
    for _ in range(4):
        new = DOI_TAIL.sub("", doi)
        if new == doi:
            break
        doi = new
    # bioRxiv/medRxiv: 10.1101/2020.01.01.123456v2 -> drop the version
    if doi.startswith("10.1101/"):
        doi = re.sub(r"v\d+$", "", doi, flags=re.I)
    # OUP style ".../10.1093/sleep/zsad214/7252208": drop the trailing numeric page id
    if doi.startswith("10.1093/"):
        parts = doi.split("/")
        if len(parts) > 3 and parts[-1].isdigit():
            doi = "/".join(parts[:-1])
    return doi.rstrip("/").split("#")[0].lower()


def extract(url: str, rules: Rules = Rules()) -> tuple[str, str, str] | None:
    """Return (host, id_type, id_value) if the URL looks like a paper, else None.

    id_type is doi, pmid, pmcid, pii, hk (a Human Kinetics journal/volume/issue/page), or
    title (no ID in the URL, but the page title should name the paper).
    """
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https"):
        return None
    host = unproxy(parts.hostname or "", rules.proxy_suffixes)
    path = unquote(parts.path)
    if rules.exclude_host.search(host) or EXCLUDE_PATH.search(path):
        return None
    if host.startswith("scholar.google"):
        return None  # searches, not reading
    qs = parse_qs(parts.query)

    m = HK_DOI_RE.search(path)
    if m:
        return host, "doi", f"{m.group(1)}/{m.group(2)}".lower()
    m = DOI_RE.search(path) or DOI_RE.search(unquote(parts.query))
    if m:
        doi = clean_doi(m.group(1))
        if len(doi) > 8:
            return host, "doi", doi
    if host.endswith("ncbi.nlm.nih.gov"):
        m = re.search(r"(PMC\d+)", path, re.I)
        if m:
            return host, "pmcid", m.group(1).upper()
        m = re.match(r"^/(\d{6,9})/?$", path)
        if host.startswith("pubmed") and m:
            return host, "pmid", m.group(1)
    if "pmid" in qs:
        return host, "pmid", qs["pmid"][0]
    if host in ("arxiv.org", "export.arxiv.org"):
        m = re.search(r"/(?:abs|pdf|html)/(\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})", path)
        if m:
            return host, "doi", f"10.48550/arxiv.{m.group(1)}".lower()
    if host.endswith("ncbi.nlm.nih.gov"):
        m = re.match(r"^/pubmed/(\d{6,9})/?$", path)  # old-style PubMed links
        if m:
            return host, "pmid", m.group(1)
    if host == "europepmc.org":
        m = re.search(r"/(?:article|abstract)/(?:MED|med)/(\d+)", path)
        if m:
            return host, "pmid", m.group(1)
        m = re.search(r"/(?:article/PMC/)?(PMC\d+)", path, re.I)
        if m:
            return host, "pmcid", m.group(1).upper()
    derived = [  # sites whose URLs carry the DOI in another form
        ("elifesciences.org", r"^/articles/(\d+)", "10.7554/elife.{}"),
        ("www.nber.org", r"^/(?:papers|system/files/working_papers)/(w\d+)", "10.3386/{}"),
        ("aclanthology.org", r"^/(\d{4}\.[a-z-]+\.\d+|[A-Z]\d{2}-\d{4})", "10.18653/v1/{}"),
        ("pubs.rsc.org", r"/articlelanding/\d{4}/[a-z]+/([a-z]\d[a-z0-9]{5,})", "10.1039/{}"),
    ]
    for site, rx, fmt in derived:
        m = re.search(rx, path, re.I) if host == site else None
        if m:
            return host, "doi", fmt.format(m.group(1)).lower()
    if host == "www.nature.com":
        m = re.search(r"/articles/([a-z0-9.-]+?)(?:\.pdf)?$", path)
        if m:
            return host, "doi", f"10.1038/{m.group(1)}".lower()
    if host.endswith("sciencedirect.com"):
        m = re.search(r"/pii/(S?[0-9X][0-9A-Z]{14,16})", path, re.I)
        if m:
            return host, "pii", m.group(1).upper()
    if host == "pdf.sciencedirectassets.com":
        m = re.search(r"/1-s2\.0-(S?[0-9X][0-9A-Z]{14,16})/main\.pdf", path, re.I)
        if m:
            return host, "pii", m.group(1).upper()
    if host.endswith(("cell.com", "thelancet.com")):  # Elsevier PII written as S0092-8674(06)00976-7
        m = re.search(r"PII(S\d{4}-\d{3}[\dX]\(\d{2}\)\d{5}-[\dX])", path, re.I) or \
            re.search(r"/(S\d{4}-\d{3}[\dX]\(\d{2}\)\d{5}-[\dX])", path, re.I)
        if m:
            return host, "pii", re.sub(r"[-()]", "", m.group(1)).upper()
    if host.endswith("ssrn.com"):  # abstract_id=7363280, or a download named 7363280.pdf / ssrn-7363280.pdf
        m = re.fullmatch(r"\d{5,9}", (qs.get("abstract_id") or qs.get("abstractId") or [""])[0]) \
            or re.search(r"ssrn[-_](?:id)?(\d{5,9})", path + " " + unquote(parts.query), re.I) \
            or (re.search(r"/(\d{5,9})\.pdf$", path) if host == "download.ssrn.com" else None)
        if m:
            return host, "doi", f"10.2139/ssrn.{m.group(m.lastindex or 0)}"
    if host == "journals.humankinetics.com":  # /view/journals/ijspp/18/10/article-p1219.xml, or its PDF
        m = re.search(r"/journals/([a-z]+)/(\d+)/(\d+)/article-p(\d+)\.(?:xml|pdf)$", path)
        if m:
            return host, "hk", "/".join(m.groups())
    if article_page(host, path):
        return host, "title", ""
    return None


TITLE_JUNK = re.compile(
    r"(\s*[|\-–—:]\s*(Request PDF|PDF|ResearchGate|Semantic Scholar|ScienceDirect|"
    r"PubMed|PMC|Taylor & Francis Online|SAGE Journals|Wiley Online Library|"
    r"SpringerLink|Springer|Nature|Oxford Academic|British Journal of Sports Medicine|"
    r"Human Kinetics|SportRxiv|MDPI|Frontiers|PLOS ONE|Europe PMC|SSRN|IEEE Xplore|IEEE Journals.*|"
    r"ACM Digital Library|Cambridge Core|JSTOR|Project MUSE|OpenReview|bioRxiv|medRxiv|arXiv|HAL|SciELO.*)\b.*$)|"
    r"\s+on JSTOR$|^Item - |(\s+-\s+[^-]+)?\s+-\s+Figshare$|"
    r"^\((PDF)\)\s*|^\[PDF\]\s*|^\d{3,5}\s+(?=[A-Z])",
    re.I,
)
BAD_TITLE = re.compile(
    r"^(just a moment|library authentication|loading|403 forbidden|access denied|error\b|"
    r"attention required|redirecting|sign in|log in|untitled|\d+_\d+_.*esm|unsubscribe|human verification|"
    r"pii:|\S+\.(pdf|docx?|pptx?|xlsx?|xml|html?)$|proquest ebook central)",
    re.I,
)


def clean_title(t: str) -> str:
    """Turn a browser tab title into a paper title, or "" if it is not one."""
    t = (t or "").strip()
    # Tab titles look like "Paper title | Journal" or LWW "Paper title... : Journal"
    t = re.split(r"\s+\|\s+|\.\.\.\s*:\s+|\s+:\s+(?=[A-Z][a-z]+ (?:of|&|and) )|\s+in:\s+", t)[0]
    for _ in range(3):
        t = TITLE_JUNK.sub("", t).strip()
    t = t.rstrip(". …")
    return "" if BAD_TITLE.match(t) else t


# ---------------------------------------------------------------------------
# Sources. Each returns events: dicts with the columns of events.csv.


def event(source: str, ts: datetime, url: str, title: str, seconds: float, rules: Rules) -> dict | None:
    hit = extract(url, rules)
    if not hit:
        return None
    host, id_type, id_value = hit
    if id_type == "title" and not lookup_title(clean_title(title)):
        return None  # no ID and no usable title ("PROSPERO", "merrill23b.pdf"): nothing to look up
    return dict(source=source, time=ts.astimezone().isoformat(), host=host, id_type=id_type, id_value=id_value,
                title=clean_title(title), seconds=round(seconds or 0), url=url[:300])


def find_histories(cfg: config.Config) -> list[tuple[str, Path]]:
    """(label, path) for every browser history database we can find."""
    names = [*CHROMIUM, "firefox"] if cfg.browsers == "auto" else list(cfg.browsers)
    found = []
    for name in names:
        if name == "firefox":
            for base in firefox_dirs():
                for db in sorted(base.glob("*/places.sqlite")):
                    found.append((f"firefox:{db.parent.name}", db))
            continue
        if name not in CHROMIUM:
            print(f"  unknown browser {name!r}; known: {', '.join([*CHROMIUM, 'firefox'])}")
            continue
        rel = CHROMIUM[name].get(sys.platform)
        for base in app_dirs().get(sys.platform, []) if rel else []:
            root = base / rel
            for profile in [root / "Default", *sorted(root.glob("Profile *"))]:
                if (profile / "History").exists():
                    found.append((f"{name}:{profile.name}", profile / "History"))
    found += [(f"file:{p.name}", p) for p in cfg.history_files]
    return found


def history_events(label: str, db: Path, start: datetime, end: datetime, rules: Rules) -> list[dict]:
    """Read one Chromium History or Firefox places.sqlite file (copied first: browsers lock it)."""
    rows = []
    # Windows can't delete a file that is still open, so close the copy before the folder goes
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        tmp = Path(td) / db.name
        try:
            shutil.copy2(db, tmp)
            wal = db.with_name(db.name + "-wal")
            if wal.exists():
                shutil.copy2(wal, tmp.with_name(tmp.name + "-wal"))
        except PermissionError:
            # Windows won't let anyone read the file while the browser has it open
            print(f"  {label}: can't read the history file while the browser is open. Quit it and run again.")
            return []
        with contextlib.closing(sqlite3.connect(tmp)) as con:
            try:
                tables = {r[0] for r in con.execute("select name from sqlite_master where type = 'table'")}
            except sqlite3.DatabaseError:
                print(f"  {label}: {db} isn't a history database I can read, skipping it")
                return []
            if "moz_places" in tables:  # Firefox: microseconds since 1970, no visit duration
                q = """select v.visit_date, 0, p.url, p.title from moz_historyvisits v
                       join moz_places p on p.id = v.place_id
                       where v.visit_date >= ? and v.visit_date < ? order by v.visit_date"""
                lo, hi, offset = int(start.timestamp() * 1e6), int(end.timestamp() * 1e6), 0
            else:  # Chromium: microseconds since 1601
                q = """select v.visit_time, v.visit_duration, u.url, u.title from visits v
                       join urls u on u.id = v.url
                       where v.visit_time >= ? and v.visit_time < ? order by v.visit_time"""
                lo = int((start.timestamp() + WEBKIT_EPOCH) * 1e6)
                hi = int((end.timestamp() + WEBKIT_EPOCH) * 1e6)
                offset = WEBKIT_EPOCH
            for t, dur, url, title in con.execute(q, (lo, hi)):
                ts = datetime.fromtimestamp(t / 1e6 - offset, tz=timezone.utc)
                e = event(label, ts, url, title, (dur or 0) / 1e6, rules)
                if e:
                    rows.append(e)
    return rows


def is_chrome_history(data) -> bool:
    """My Activity's list of Chrome visits, or Chrome's own export ("Browser History", "Session")."""
    if isinstance(data, dict):
        return "Browser History" in data or "Session" in data
    return isinstance(data, list) and any(isinstance(i, dict) and ("titleUrl" in i or "time" in i) for i in data[:50])


def takeout_sources(path: Path) -> list[tuple[str, object]]:
    """The Chrome history in a Google export, as (name, parsed JSON): a .json file, or the Takeout
    ZIP itself, read without unzipping. Folder names inside the ZIP follow the account's language,
    but the product folder is always "Chrome", so any JSON file in it that holds visits counts."""
    if path.suffix.lower() != ".zip":
        return [(path.name, json.loads(path.read_text(encoding="utf-8")))]
    found = []
    with zipfile.ZipFile(path) as z:
        for member in z.namelist():
            folders = [f.lower() for f in member.split("/")[:-1]]
            if not member.lower().endswith(".json") or "chrome" not in folders:
                continue
            try:
                data = json.loads(z.read(member).decode("utf-8"))
            except ValueError:
                continue
            if is_chrome_history(data):
                found.append((member.rsplit("/", 1)[-1], data))
    return found


def find_google_exports(home: Path | None = None) -> list[Path]:
    """The newest Google Takeout ZIP with Chrome history in Downloads or on the Desktop, or an
    unzipped one there. Only one, so a second export of the same history isn't counted twice."""
    home = home or Path.home()
    for folder in (home / "Downloads", home / "Desktop"):
        if not folder.is_dir():
            continue
        zips = sorted(folder.glob("takeout-*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
        for z in zips:
            try:
                with zipfile.ZipFile(z) as f:
                    names = f.namelist()
            except (OSError, zipfile.BadZipFile):
                continue
            if any(n.lower().endswith(".json") and "chrome" in [x.lower() for x in n.split("/")[:-1]] for n in names):
                return [z]
        unzipped = []
        for j in folder.glob("Takeout*/**/*.json"):
            if j.parent.name.lower() != "chrome":
                continue
            with contextlib.suppress(OSError, ValueError):
                if is_chrome_history(json.loads(j.read_text(encoding="utf-8"))):
                    unzipped.append(j)
        if unzipped:
            return unzipped
    return []


NEED_GOOGLE = """
Research Wrapped needs Google's copy of your Chrome history, so your video covers the whole year.
It couldn't find one in your Downloads folder.

1. Check Google has it: open https://myactivity.google.com and filter by Chrome.
   You should see visits from early this year.
2. Go to https://takeout.google.com and click "Deselect all". Tick "My Activity".
   Under "All activity data included", keep only "Chrome". Under "Multiple formats", choose JSON.
   Click through to "Create export".
3. When the email arrives (a few minutes to a few hours), download the ZIP into your
   Downloads folder. There's no need to unzip it.
4. Run this again.

If Google doesn't have your Chrome history, change require_google_export = true to false
in config.toml. The video then covers only about the last 3 months.
"""


def takeout_events(path: Path, start: datetime, end: datetime, rules: Rules) -> list[dict]:
    """Google Takeout: My Activity's MyActivity.json or Chrome/History.json (once BrowserHistory.json),
    or the Takeout ZIP that holds them.

    A Chrome export can have no browsing history at all, only the tabs open on each synced
    device ("Session"). Each of those tabs keeps the pages visited in it, with times, so they
    count too. Visits your browser also has are merged later by dedupe().
    """
    sources = takeout_sources(path)
    if not sources:
        print(f"  {path.name} has no Chrome history in it.")
    rows = []
    for name, data in sources:
        rows += takeout_rows(name, data, start, end, rules)
    return rows


def takeout_rows(name: str, data, start: datetime, end: datetime, rules: Rules) -> list[dict]:
    items = list(data.get("Browser History") or []) if isinstance(data, dict) else data
    if isinstance(data, dict):
        if not items:
            print(f"  {name} has no browsing history, only the tabs open on your synced devices.")
            print("  A My Activity export goes back further: see '1. Get your Chrome history from Google' in the README.")
        for s in data.get("Session") or []:
            for nav in (s.get("tab") or {}).get("navigation") or []:
                if str(nav.get("timestamp_msec") or "").isdigit():
                    items.append({"url": nav.get("virtual_url"), "title": nav.get("title"),
                                  "time_usec": int(nav["timestamp_msec"]) * 1000})
    rows = []
    for it in items:
        url = it.get("url") or it.get("titleUrl") or ""
        if "google." in url and "/url?" in url:  # My Activity wraps links in a Google redirect
            url = parse_qs(urlsplit(url).query).get("q", [url])[0]
        if "time_usec" in it:
            ts = datetime.fromtimestamp(it["time_usec"] / 1e6, tz=timezone.utc)
        elif "time" in it:
            ts = datetime.fromisoformat(it["time"].replace("Z", "+00:00"))
        else:
            continue
        if not (start <= ts < end):
            continue
        title = re.sub(r"^Visited ", "", it.get("title") or "")
        e = event(f"takeout:{name}", ts, url, title, 0, rules)
        if e:
            rows.append(e)
    return rows


# Date columns in a DOI file, most specific first. A Zotero export also has "Date", which is
# when the paper came out (often written like "May 2019"), so "Date Added" has to win.
DATE_COLUMNS = ("downloaded", "date added", "date read", "read", "time", "date")


def file_date(r: dict, year: int) -> datetime | None:
    """When a row in a DOI file was read. None if it has dates but none is readable."""
    found = [(k, r[k]) for k in DATE_COLUMNS if r.get(k)]
    if not found:
        return datetime(year, 1, 1).astimezone()
    for column, value in found:
        try:
            ts = datetime.fromisoformat(value.replace(" ", "T", 1))  # keeps a time zone if there is one
        except ValueError:
            try:
                ts = datetime.fromisoformat(value[:19].replace(" ", "T"))
            except ValueError:
                continue
        if ts.tzinfo is None and column == "date added":
            ts = ts.replace(tzinfo=timezone.utc)  # Zotero writes Date Added in UTC
        return ts.astimezone()  # other dates without a zone: your local time
    return None


def doi_file_events(path: Path, year: int, rules: Rules = Rules()) -> list[dict]:
    """A CSV with a DOI column and, ideally, a date column (a Zotero export works).

    It can also be a list of web addresses with dates, such as the list of PDFs downloaded on
    another Mac (see docs/details.md): rows with a url or referrer column that leads to a paper.
    """
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            m = DOI_RE.search(r.get("doi", ""))
            hit = ("file", "doi", clean_doi(m.group(1))) if m else next(
                (h for k in ("url", "referrer") if r.get(k) and (h := extract(r[k], rules)) and h[1] != "title"), None)
            if not hit:
                continue
            ts = file_date(r, year)
            if ts is None or ts.year != year:
                continue
            rows.append(dict(source=f"file:{path.name}", time=ts.isoformat(), host=hit[0], id_type=hit[1],
                             id_value=hit[2], title=r.get("title", ""), seconds=0, url=""))
    return rows


def download_events(start: datetime, end: datetime, rules: Rules) -> list[dict]:
    """macOS only: PDFs in ~/Downloads remember the URL they came from (Spotlight metadata)."""
    rows = []
    q = f'kMDItemContentType == "com.adobe.pdf" && kMDItemFSCreationDate >= $time.iso({start:%Y-%m-%d})'
    files = subprocess.run(["mdfind", "-onlyin", str(Path.home() / "Downloads"), q],
                           capture_output=True, text=True).stdout.splitlines()
    for f in files:
        out = subprocess.run(["mdls", "-plist", "-", "-name", "kMDItemWhereFroms", "-name",
                              "kMDItemFSCreationDate", "-name", "kMDItemUsedDates", f], capture_output=True).stdout
        try:
            meta = plistlib.loads(out)
        except Exception:
            continue
        hit = next((h for u in meta.get("kMDItemWhereFroms") or [] if (h := extract(u, rules))), None)
        if not hit or hit[1] == "title":
            continue
        host, id_type, id_value = hit
        dates = {d for d in [meta.get("kMDItemFSCreationDate"), *(meta.get("kMDItemUsedDates") or [])] if d}
        for d in dates:
            d = (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone()
            if start <= d < end:
                rows.append(dict(source="downloads", time=d.isoformat(), host=host, id_type=id_type,
                                 id_value=id_value, title=Path(f).stem, seconds=0, url=""))
    return rows


def dedupe(rows: list[dict]) -> list[dict]:
    """Keep one event per paper per minute.

    Opening one paper often logs several visits (doi.org redirect, publisher page,
    PDF), and a Takeout export repeats your local history. Earlier sources win,
    because local history records how long the tab was open."""
    kept: dict[tuple, dict] = {}
    for r in rows:
        key = (r["id_type"], r["id_value"] or r["title"], r["time"][:16])
        if key not in kept:
            kept[key] = dict(r)
        else:  # keep the most useful details from each copy
            k = kept[key]
            k["title"] = k["title"] or r["title"]
            k["seconds"] = max(k["seconds"], r["seconds"])
    out = list(kept.values())
    if len(out) < len(rows):
        print(f"  merged {len(rows) - len(out)} repeat events (redirects, reloads, overlapping sources)")
    return out


# ---------------------------------------------------------------------------


def main(cfg: config.Config | None = None) -> None:
    cfg = cfg or config.load()
    rules = rules_for(cfg)
    # Times are kept in your computer's time zone, so a 9 am read counts on the right day
    start = datetime(cfg.year, 1, 1).astimezone()
    end = datetime(cfg.year + 1, 1, 1).astimezone()

    rows: list[dict] = []
    for label, db in find_histories(cfg):
        got = history_events(label, db, start, end, rules)
        print(f"  {label:28} {len(got):5} paper visits")
        rows += got
    for p in cfg.takeout_files:
        if not p.exists():
            print(f"  Can't find {p} (listed after takeout_files in {cfg.source.name}).")
    exports = [p for p in cfg.takeout_files if p.exists()] or find_google_exports()
    if not exports and cfg.require_google_export:
        sys.exit(NEED_GOOGLE)
    for p in exports:
        got = takeout_events(p, start, end, rules)
        print(f"  takeout:{p.name:20} {len(got):5} paper visits")
        rows += got
    for p in cfg.doi_files:
        got = doi_file_events(p, cfg.year, rules)
        print(f"  file:{p.name:23} {len(got):5} rows")
        rows += got
    if cfg.downloads and sys.platform == "darwin":
        got = download_events(start, end, rules)
        print(f"  {'downloads':28} {len(got):5} PDFs")
        rows += got

    rows = dedupe(rows)
    out = cfg.data_dir / "events.csv"
    if not rows:
        sys.exit(f"No paper visits found for {cfg.year}. Check [sources] in {cfg.source}.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    by_type: dict[str, set] = {}
    for r in rows:
        by_type.setdefault(r["id_type"], set()).add(r["id_value"] or r["title"])
    span = sorted(r["time"] for r in rows)
    print(f"{len(rows)} paper events, {span[0][:10]} to {span[-1][:10]} -> {out}")
    for k, v in sorted(by_type.items()):
        print(f"  {k:6} {len(v):4} distinct")


if __name__ == "__main__":
    main()
