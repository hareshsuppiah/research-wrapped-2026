"""Talking to OpenAlex and Crossref: pacing, retries, and when to give up."""

import io
import json
import urllib.error

import pytest

import resolve


class Response(io.BytesIO):
    def __init__(self, body, headers=None):
        super().__init__(json.dumps(body).encode())
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def too_many(url, headers):
    return urllib.error.HTTPError(url, 429, "Too Many Requests", headers, None)


@pytest.fixture
def fake(tmp_path, monkeypatch):
    monkeypatch.setattr(resolve, "CACHE", tmp_path)
    monkeypatch.setattr(resolve.time, "sleep", lambda s: None)
    monkeypatch.setattr(resolve, "GAP", {"api.openalex.org": 0.15, "api.crossref.org": 1.0})
    monkeypatch.setattr(resolve, "NOTED", set())
    monkeypatch.setattr(resolve, "BUDGET", {"out": False, "skipped": set()})
    calls = []

    def install(*replies):
        it = iter(replies)

        def urlopen(req, timeout=30):
            calls.append(req.full_url)
            r = next(it)
            if isinstance(r, Exception):
                raise r
            return r
        monkeypatch.setattr(resolve.urllib.request, "urlopen", urlopen)
        return calls
    return install


def test_crossref_busy_then_answers(fake):
    url = "https://api.crossref.org/works/10.1/x"
    calls = fake(too_many(url, {"retry-after": "1", "x-rate-limit-limit": "1", "x-rate-limit-interval": "1s"}),
                 Response({"message": {"ok": 1}}))
    assert resolve.get_json(url) == {"message": {"ok": 1}}
    assert len(calls) == 2


def test_crossref_stays_busy_run_carries_on(fake, capsys):
    url = "https://api.crossref.org/works/10.1/y"
    fake(*[too_many(url, {}) for _ in range(5)])
    assert resolve.get_json(url) is None
    assert "busy" in capsys.readouterr().out


def test_openalex_budget_used_up_skips_paid_requests_without_stopping(fake, monkeypatch):
    monkeypatch.setattr(resolve, "BUDGET", {"out": False, "skipped": set()})
    url = "https://api.openalex.org/works?search=sleep&per-page=5"
    calls = fake(too_many(url, {"x-ratelimit-remaining": "8", "x-ratelimit-credits-required": "10",
                                "retry-after": "84430"}))
    assert resolve.get_json(url) is None  # no exit, no hour-long wait
    assert resolve.BUDGET["out"] and len(calls) == 1


def test_title_searches_skipped_once_the_budget_is_out(fake, monkeypatch):
    monkeypatch.setattr(resolve, "BUDGET", {"out": True, "skipped": set()})
    calls = fake(Response({"message": {"items": []}}))  # Crossref (free) is still asked
    assert resolve.by_title("A Paper Crossref Has Never Heard Of, About Sleep") is None
    assert len(resolve.BUDGET["skipped"]) == 1 and not any("search=" in c for c in calls)


def test_openalex_unreachable_stops_with_a_clear_message(fake):
    url = "https://api.openalex.org/works/doi:10.1/x"
    fake(*[OSError("network down") for _ in range(5)])
    with pytest.raises(SystemExit, match="Can't reach OpenAlex"):
        resolve.get_json(url)


def test_works_and_institutions_are_fetched_one_at_a_time(fake):
    """Single lookups cost nothing from the shared daily budget; lists and searches do."""
    calls = fake(Response({"id": "W1"}), Response({"id": "I1", "country_code": "AU"}))
    resolve.by_doi("10.1038/nature14539")
    resolve.institutions({"https://openalex.org/I1"})
    assert calls[0].startswith("https://api.openalex.org/works/doi:10.1038/nature14539?")
    assert calls[1].startswith("https://api.openalex.org/institutions/I1?")
    assert not any("filter=" in c or "search=" in c for c in calls)


def test_openalex_burst_limit_is_retried(fake):
    url = "https://api.openalex.org/works?filter=doi:10.1/w"
    calls = fake(too_many(url, {"x-ratelimit-remaining": "512", "retry-after": "1"}), Response({"results": []}))
    assert resolve.get_json(url) == {"results": []}
    assert len(calls) == 2


def test_pace_follows_crossref_headers(fake):
    url = "https://api.crossref.org/works/10.1/v"
    fake(Response({"message": {}}, {"x-rate-limit-limit": "5", "x-rate-limit-interval": "1s"}))
    resolve.get_json(url)
    assert resolve.GAP["api.crossref.org"] == pytest.approx(0.21)


def test_answers_are_cached(fake):
    url = "https://api.openalex.org/works/W1"
    calls = fake(Response({"id": "W1"}))
    assert resolve.get_json(url) == resolve.get_json(url) == {"id": "W1"}
    assert len(calls) == 1


def test_title_found_through_crossref_without_an_openalex_search(fake):
    """A translated title: Crossref lists the Spanish one, OpenAlex shows the English one."""
    title = "Predicción de la calidad del sueño en estudiantes universitarios"
    calls = fake(Response({"message": {"items": [{"DOI": "10.1234/example.2024.5077",
                                                   "title": ["Prediction of sleep quality in university students", title]}]}}),
                 Response({"id": "https://openalex.org/W1", "display_name": "Prediction of sleep quality in university students"}))
    work = resolve.by_title(title)
    assert work["id"] == "https://openalex.org/W1"
    assert "api.crossref.org" in calls[0] and "/works/doi:10.1234/example" in calls[1]
    assert not any("search=" in c for c in calls)  # the costly OpenAlex search never ran


def test_title_unknown_to_crossref_falls_back_to_openalex_search(fake):
    title = "A Paper Crossref Has Never Heard Of, About Sleep"
    calls = fake(Response({"message": {"items": [{"DOI": "10.1/x", "title": ["Something else entirely"]}]}}),
                 Response({"results": [{"id": "W2", "display_name": title}]}))
    assert resolve.by_title(title)["id"] == "W2"
    assert "search=" in calls[1]


def test_human_kinetics_page_found_by_volume_issue_and_page(fake):
    """Only the item matching the journal, volume, issue and first page is used."""
    calls = fake(Response({"message": {"items": [
        {"DOI": "10.1123/jab.2023-0001", "volume": "18", "issue": "10", "page": "1219-1225"},  # another journal
        {"DOI": "10.1123/ijspp.2023-0200", "volume": "18", "issue": "10", "page": "1300-1310"},  # another page
        {"DOI": "10.1123/IJSPP.2023-0109", "volume": "18", "issue": "10", "page": "1219-1224"},
    ]}}))
    assert resolve.hk_to_doi("ijspp/18/10/1219") == "10.1123/ijspp.2023-0109"
    assert "api.crossref.org" in calls[0] and "prefix:10.1123" in calls[0]
