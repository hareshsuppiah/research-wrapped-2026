"""Tests for step 1: turning URLs, tab titles and history files into paper events."""

import json
import sqlite3
from datetime import date, datetime, timezone

import pytest

import config
import harvest
from harvest import Rules, clean_doi, clean_title, extract, unproxy

YEAR = 2026
START = datetime(YEAR, 1, 1, tzinfo=timezone.utc)
END = datetime(YEAR + 1, 1, 1, tzinfo=timezone.utc)


@pytest.mark.parametrize("raw, doi", [
    ("10.1097/JSM.0000000000001234~effects-of-sleep-on", "10.1097/jsm.0000000000001234"),
    ("10.1093/sleep/zsad214/7252208", "10.1093/sleep/zsad214"),
    ("10.1080/02640414.2020.1234567/full", "10.1080/02640414.2020.1234567"),
    ("10.1007/s40279-021-01234-5.pdf", "10.1007/s40279-021-01234-5"),
    ("10.1186/s12916-020-01234-5/abc123.pdf", "10.1186/s12916-020-01234-5"),
    ("10.1186/s12916-020-01234-5/MediaObjects/12916_2020_1234_MOESM1_ESM.docx", "10.1186/s12916-020-01234-5"),
    ("10.1136%2Fbmj.n71", "10.1136/bmj.n71"),
])
def test_clean_doi(raw, doi):
    assert clean_doi(raw) == doi


@pytest.mark.parametrize("url, hit", [
    ("https://doi.org/10.1038/nature14539", ("doi.org", "doi", "10.1038/nature14539")),
    ("https://onlinelibrary.wiley.com/doi/epdf/10.1111/sms.14567", ("onlinelibrary.wiley.com", "doi", "10.1111/sms.14567")),
    ("https://arxiv.org/pdf/1706.03762v7", ("arxiv.org", "doi", "10.48550/arxiv.1706.03762")),
    ("https://pubmed.ncbi.nlm.nih.gov/31234567/", ("pubmed.ncbi.nlm.nih.gov", "pmid", "31234567")),
    ("https://pmc.ncbi.nlm.nih.gov/articles/PMC8005924/", ("pmc.ncbi.nlm.nih.gov", "pmcid", "PMC8005924")),
    ("https://www.nature.com/articles/s41586-021-03819-2", ("www.nature.com", "doi", "10.1038/s41586-021-03819-2")),
    ("https://www.sciencedirect.com/science/article/pii/S0092867412012345",
     ("www.sciencedirect.com", "pii", "S0092867412012345")),
    ("https://journals.humankinetics.com/view/journals/ijspp/aop/article-10.1123-ijspp.2023-0254/article-10.1123-ijspp.2023-0254.xml",
     ("journals.humankinetics.com", "doi", "10.1123/ijspp.2023-0254")),
    ("https://journals.humankinetics.com/view/journals/ijspp/18/10/article-p1219.xml",
     ("journals.humankinetics.com", "hk", "ijspp/18/10/1219")),
    ("https://journals-humankinetics-com.ez.library.latrobe.edu.au/downloadpdf/view/journals/ijspp/20/9/article-p1239.pdf",
     ("journals.humankinetics.com", "hk", "ijspp/20/9/1239")),
    ("https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7363280", ("papers.ssrn.com", "doi", "10.2139/ssrn.7363280")),
    ("https://download.ssrn.com/2026/8/28/7363280.pdf?response-content-disposition=attachment%3B%20filename%3Dssrn-7363280.pdf",
     ("download.ssrn.com", "doi", "10.2139/ssrn.7363280")),
    ("https://academic.oup.com/sleep/article/47/1/zsad300/7456789", ("academic.oup.com", "title", "")),
    # through a library proxy
    ("https://www-sciencedirect-com.ezproxy.example.edu/science/article/pii/S0092867412012345",
     ("www.sciencedirect.com", "pii", "S0092867412012345")),
])
def test_extract_papers(url, hit):
    assert extract(url) == hit


@pytest.mark.parametrize("url", [
    "https://www.editorialmanager.com/jsams/default.aspx",
    "https://mc.manuscriptcentral.com/rjsp?DOI=10.1080/abc",
    "https://review.frontiersin.org/review/1234567/10.3389/fspor.2026.12345",
    "https://scholar.google.com/scholar?q=10.1038/nature14539",
    "https://orcid.org/0000-0002-1825-0097",
    "https://www.youtube.com/watch?v=abc",
    "file:///Users/me/paper.pdf",
])
def test_extract_ignores(url):
    assert extract(url) is None


def test_extra_exclude_hosts_from_config():
    cfg = config.Config(exclude_hosts=[r"intranet\.example"])
    assert extract("https://intranet.example.org/doi/10.1038/nature14539", harvest.rules_for(cfg)) is None


@pytest.mark.parametrize("host, real", [
    ("www-sciencedirect-com.ezproxy.example.edu", "www.sciencedirect.com"),
    ("journals-lww-com.ez.library.example.edu.au", "journals.lww.com"),
    ("pubs-acs-org.libproxy.example.edu", "pubs.acs.org"),
    ("www.sciencedirect.com.ezproxy.example.edu", "www.sciencedirect.com"),
    ("journals--of-x-com.ezproxy.example.edu", "journals-of.x.com"),
    ("www.sciencedirect.com", "www.sciencedirect.com"),
    ("my-site.example.com", "my-site.example.com"),
])
def test_unproxy(host, real):
    assert unproxy(host) == real


def test_unproxy_configured_suffix():
    assert unproxy("onlinelibrary-wiley-com.eresources.example.ac.uk", ("eresources.example.ac.uk",)) == "onlinelibrary.wiley.com"


@pytest.mark.parametrize("tab, title", [
    ("Sleep and athletic performance | Sports Medicine", "Sleep and athletic performance"),
    ("Deep learning - ScienceDirect", "Deep learning"),
    ("(PDF) Sleep hygiene in elite athletes", "Sleep hygiene in elite athletes"),
    ("Just a moment...", ""),
    ("Library authentication", ""),
])
def test_clean_title(tab, title):
    assert clean_title(tab) == title


def webkit(dt: datetime) -> int:
    return int((dt.timestamp() + harvest.WEBKIT_EPOCH) * 1e6)


def test_chromium_history(tmp_path):
    db = tmp_path / "History"
    con = sqlite3.connect(db)
    con.executescript("""create table urls (id integer primary key, url text, title text);
                         create table visits (id integer primary key, url int, visit_time int, visit_duration int);""")
    con.execute("insert into urls values (1, 'https://doi.org/10.1038/nature14539', 'Deep learning | Nature')")
    con.execute("insert into urls values (2, 'https://news.example.com/', 'News')")
    con.execute("insert into visits values (1, 1, ?, 90000000)", (webkit(datetime(YEAR, 3, 1, tzinfo=timezone.utc)),))
    con.execute("insert into visits values (2, 1, ?, 0)", (webkit(datetime(YEAR - 1, 12, 31, tzinfo=timezone.utc)),))
    con.execute("insert into visits values (3, 2, ?, 0)", (webkit(datetime(YEAR, 3, 2, tzinfo=timezone.utc)),))
    con.commit()
    con.close()
    rows = harvest.history_events("chrome:Default", db, START, END, Rules())
    assert len(rows) == 1  # last year's visit and the news page are dropped
    assert rows[0]["id_value"] == "10.1038/nature14539"
    assert rows[0]["title"] == "Deep learning"
    assert rows[0]["seconds"] == 90
    # stored in local time; the same instant in UTC is 1 March
    assert datetime.fromisoformat(rows[0]["time"]).astimezone(timezone.utc).date() == date(YEAR, 3, 1)


def test_firefox_history(tmp_path):
    db = tmp_path / "places.sqlite"
    con = sqlite3.connect(db)
    con.executescript("""create table moz_places (id integer primary key, url text, title text);
                         create table moz_historyvisits (id integer primary key, place_id int, visit_date int);""")
    con.execute("insert into moz_places values (1, 'https://arxiv.org/abs/1706.03762', 'Attention Is All You Need')")
    con.execute("insert into moz_historyvisits values (1, 1, ?)", (int(datetime(YEAR, 5, 4, tzinfo=timezone.utc).timestamp() * 1e6),))
    con.commit()
    con.close()
    rows = harvest.history_events("firefox:x", db, START, END, Rules())
    assert [(r["id_type"], r["id_value"]) for r in rows] == [("doi", "10.48550/arxiv.1706.03762")]


def test_takeout_formats(tmp_path):
    browser = tmp_path / "BrowserHistory.json"
    browser.write_text(json.dumps({"Browser History": [
        {"title": "Deep learning", "url": "https://www.nature.com/articles/nature14539",
         "time_usec": int(datetime(YEAR, 2, 1, tzinfo=timezone.utc).timestamp() * 1e6)},
    ]}))
    activity = tmp_path / "MyActivity.json"
    activity.write_text(json.dumps([
        {"header": "Chrome", "title": "Visited Attention Is All You Need",
         "titleUrl": "https://www.google.com/url?q=https://arxiv.org/abs/1706.03762&usg=x",
         "time": f"{YEAR}-06-01T10:00:00.000Z"},
    ]))
    a = harvest.takeout_events(browser, START, END, Rules())
    b = harvest.takeout_events(activity, START, END, Rules())
    assert a[0]["id_value"] == "10.1038/nature14539"
    assert b[0]["id_value"] == "10.48550/arxiv.1706.03762"
    assert b[0]["title"] == "Attention Is All You Need"


def _takeout_zip(path, folder="My Activity", name="MyActivity.json"):
    """A Takeout ZIP as Google sends it: My Activity's Chrome visits, plus a Chrome file that isn't history."""
    import zipfile
    visits = [{"header": "Chrome", "title": "Visited Deep learning",
               "titleUrl": "https://www.nature.com/articles/nature14539", "time": f"{YEAR}-01-20T08:00:00.000Z"}]
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(f"Takeout/{folder}/Chrome/{name}", json.dumps(visits))
        z.writestr("Takeout/Chrome/Settings.json", json.dumps({"Settings": [{"name": "x"}]}))
        z.writestr("Takeout/archive_browser.html", "<html></html>")
    return path


def test_takeout_zip_is_read_without_unzipping(tmp_path):
    z = _takeout_zip(tmp_path / "takeout-20261210T103656Z-1-001.zip")
    rows = harvest.takeout_events(z, START, END, Rules())
    assert [(r["id_value"], r["time"][:10]) for r in rows] == [("10.1038/nature14539", f"{YEAR}-01-20")]


def test_takeout_zip_in_another_language(tmp_path):
    # Folder and file names follow the account's language; the product folder stays "Chrome"
    z = _takeout_zip(tmp_path / "takeout-1.zip", folder="Meine Aktivitäten", name="MeineAktivitäten.json")
    assert len(harvest.takeout_events(z, START, END, Rules())) == 1


def test_google_export_found_in_downloads(tmp_path):
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    import zipfile
    with zipfile.ZipFile(downloads / "takeout-photos.zip", "w") as z:  # an export of something else
        z.writestr("Takeout/Google Photos/x.json", "{}")
    assert harvest.find_google_exports(tmp_path) == []
    z = _takeout_zip(downloads / "takeout-20261210T103656Z-1-001.zip")
    assert harvest.find_google_exports(tmp_path) == [z]


def test_no_google_export_stops_with_the_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(harvest, "find_google_exports", lambda home=None: [])
    cfg = config.Config(browsers=[], downloads=False, data_dir=tmp_path, source=tmp_path / "config.toml")
    with pytest.raises(SystemExit) as stop:
        harvest.main(cfg)
    assert "takeout.google.com" in str(stop.value) and "Downloads" in str(stop.value)


def test_takeout_with_only_synced_tabs(tmp_path, capsys):
    # Newer Chrome exports can have no history, only each synced device's open tabs
    when = int(datetime(YEAR, 11, 3, 9, tzinfo=timezone.utc).timestamp() * 1000)
    f = tmp_path / "History.json"
    f.write_text(json.dumps({"Browser History": [], "Typed Url": [], "Session": [
        {"session_tag": "phone", "tab": {"navigation": [
            {"virtual_url": "https://www.nature.com/articles/nature14539", "title": "Deep learning",
             "timestamp_msec": str(when)},
            {"virtual_url": "https://www.google.com/search?q=sleep", "title": "sleep - Google Search",
             "timestamp_msec": str(when + 1000)},
        ]}},
        {"session_tag": "laptop"},  # a device with no tabs
    ]}))
    rows = harvest.takeout_events(f, START, END, Rules())
    assert [(r["id_value"], r["time"][:10]) for r in rows] == [("10.1038/nature14539", f"{YEAR}-11-03")]
    assert "no browsing history" in capsys.readouterr().out


def test_pdf_list_from_another_mac(tmp_path):
    # scripts/list-downloaded-pdfs.sh writes the download time in UTC and the web addresses
    f = tmp_path / "pdfs-from-old-mac.csv"
    f.write_text('downloaded,url,referrer,title\n'
                 f'"{YEAR}-03-04T22:30:00+00:00","https://link.springer.com/content/pdf/10.1007/s40279-023-01234-5.pdf","",""\n'
                 f'"{YEAR}-05-01T01:00:00+00:00","https://cdn.example.com/receipt.pdf","https://shop.example.com/","Receipt"\n'
                 f'"{YEAR}-06-01T01:00:00+00:00","https://www.editorialmanager.com/x/download.pdf","",""\n'
                 f'"{YEAR}-07-01T01:00:00+00:00","https://pmc.ncbi.nlm.nih.gov/articles/PMC1234567/pdf/x.pdf","",""\n')
    rows = harvest.doi_file_events(f, YEAR, Rules())
    assert [(r["id_type"], r["id_value"]) for r in rows] == [("doi", "10.1007/s40279-023-01234-5"), ("pmcid", "PMC1234567")]
    assert datetime.fromisoformat(rows[0]["time"]) == datetime(YEAR, 3, 4, 22, 30, tzinfo=timezone.utc)


def test_doi_file_zotero_style(tmp_path):
    f = tmp_path / "zotero.csv"
    f.write_text('"Title","DOI","Date Added"\n'
                 f'"Deep learning","10.1038/nature14539","{YEAR}-04-02 09:15:00"\n'
                 f'"Old","10.1000/old","{YEAR - 1}-04-02 09:15:00"\n'
                 '"No DOI","",""\n')
    rows = harvest.doi_file_events(f, YEAR)
    assert [(r["id_value"], r["time"][:10]) for r in rows] == [("10.1038/nature14539", f"{YEAR}-04-02")]


def test_doi_file_real_zotero_export(tmp_path):
    # A real Zotero CSV has "Date" (when the paper came out, in any format) as well as "Date Added"
    f = tmp_path / "zotero.csv"
    f.write_text('"Key","Item Type","Publication Year","Title","DOI","Date","Date Added","Date Modified"\n'
                 f'"A1","journalArticle","2019","Deep learning","10.1038/nature14539","May 2019","{YEAR}-04-02 09:15:00","{YEAR}-04-03 10:00:00"\n'
                 f'"A2","journalArticle","2015","Old save","10.1000/old","2015-05-28","{YEAR - 1}-06-01 12:00:00",""\n')
    rows = harvest.doi_file_events(f, YEAR)
    assert [r["id_value"] for r in rows] == ["10.1038/nature14539"]
    # Date Added is UTC in Zotero
    assert datetime.fromisoformat(rows[0]["time"]).astimezone(timezone.utc) == datetime(YEAR, 4, 2, 9, 15, tzinfo=timezone.utc)


def test_doi_file_unreadable_date_is_skipped(tmp_path):
    f = tmp_path / "list.csv"
    f.write_text("doi,date\n10.1038/nature14539,spring\n10.1136/bmj.n71,\n")
    rows = harvest.doi_file_events(f, YEAR)
    assert [(r["id_value"], r["time"][:10]) for r in rows] == [("10.1136/bmj.n71", f"{YEAR}-01-01")]


def test_dedupe_across_sources():
    base = dict(host="doi.org", id_type="doi", id_value="10.1038/nature14539", title="", seconds=0, url="")
    local = {**base, "source": "chrome:Default", "time": f"{YEAR}-03-01T09:12:44.123456+00:00", "seconds": 95}
    takeout = {**base, "source": "takeout:BrowserHistory.json", "time": f"{YEAR}-03-01T09:12:44.123000+00:00"}
    later = {**base, "source": "chrome:Default", "time": f"{YEAR}-03-02T10:00:00+00:00"}
    assert harvest.dedupe([local, takeout, later]) == [local, later]
    titled = {**takeout, "title": "Deep learning", "seconds": 120}
    assert harvest.dedupe([local, titled])[0] | {} == {**local, "title": "Deep learning", "seconds": 120}
