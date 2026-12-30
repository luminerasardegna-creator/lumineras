"""Figures of the admin visits page (no backend needed): pytest tests/test_visit_stats.py"""
import os
import sys
from datetime import date, datetime, timedelta, timezone

os.environ.setdefault("MONGO_URL", "mongodb://localhost")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault("JWT_SECRET", "test")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from analytics import action_of, browser_of, language_of, system_of, visit_source  # noqa: E402
from visit_stats import by_weekday, sessions_of, summary, totals  # noqa: E402

T0 = datetime(2026, 12, 30, 9, 0, tzinfo=timezone.utc)
LATER = T0 + timedelta(hours=5)


def view(visitor, minute, screen, **more):
    at = T0 + timedelta(minutes=minute)
    return {"at": at, "day": "2026-12-30", "hour": 10, "visitor": visitor, "screen": screen, **more}


# a: site, then the app, then out. b: only the site, one page. c: app, back after an hour
DOCS = [
    view("a", 0, "site-home", entry=True, source="Google", seconds=30, scroll=50, actions=["Web app Lumi"]),
    view("a", 1, "discover", entry=True, source="luminerasardegna.it", seconds=60),
    view("a", 2, "event", item="x", seconds=120, actions=["WhatsApp"], errors=2),
    view("b", 0, "site-home", entry=True, source="ChatGPT", seconds=5, scroll=20),
    view("c", 0, "discover", entry=True, source="Diretto", load_ms=1000),
    view("c", 60, "map", load_ms=5000),
]


def row(rows, key):
    return next(r for r in rows if r["key"] == key)


def test_a_visit_ends_after_half_an_hour():
    assert sorted(len(v) for v in sessions_of(DOCS)) == [1, 1, 1, 3]
    # a page being read for 40 minutes does not split the visit
    assert len(sessions_of([view("d", 0, "map", seconds=2400), view("d", 45, "event")])) == 1


def test_site_and_app_are_counted_apart():
    visits = sessions_of(DOCS)
    t = totals(DOCS, visits, "all")
    assert (t["visitors"], t["site"], t["app"], t["to_app"], t["to_site"], t["visits"], t["opens"]) == (3, 2, 2, 1, 0, 4, 2)
    site, app = totals(DOCS, visits, "site"), totals(DOCS, visits, "app")
    assert (site["visitors"], site["views"], site["visits"], site["single"]) == (2, 2, 2, 50)
    assert (app["visitors"], app["views"], app["visits"]) == (2, 4, 3)
    assert t["seconds"] == round((240 + 5) / 2)      # visits whose time is unknown are left out


def test_where_people_leave():
    everything = summary(DOCS, "all", {}, LATER)["leaving"]
    assert (row(everything, "event")["left"], row(everything, "discover")["percent"]) == (1, 50)
    site = row(summary(DOCS, "site", {}, LATER)["leaving"], "site-home")
    assert (site["visits"], site["left"], site["percent"], site["scroll"]) == (2, 1, 50, 35)   # "a" went on to the app
    # whoever is still here has not left
    assert sum(r["left"] for r in summary(DOCS, "all", {}, T0 + timedelta(minutes=3))["leaving"]) == 0


def test_lists():
    s = summary(DOCS, "all", {}, LATER)
    assert row(s["channels"], "Assistenti AI")["count"] == 1
    assert row(s["flows"], "site-home>discover")["count"] == 1
    assert row(s["actions"], "WhatsApp")["count"] == 1 and s["problems"][0]["key"] == "event"
    assert s["loading"] == {"seconds": 3.0, "slow": 50, "count": 2}
    assert [x["count"] for x in summary(DOCS, "site", {}, LATER)["steps"]] == [2, 0, 1]
    assert [x["count"] for x in summary(DOCS, "app", {}, LATER)["steps"]] == [2, 1, 1, 0]
    assert row(summary(DOCS, "app", {}, LATER)["sources"], "Sito Lumi")["count"] == 1


def test_no_visits():
    t = totals([], [], "all")
    assert t["visitors"] == 0 and t["seconds"] is None and t["single"] is None
    assert summary([], "app", {}, LATER)["leaving"] == []


def test_weekdays_are_averages():
    rows = by_weekday(DOCS, date(2026, 12, 23), date(2026, 12, 30))      # two Wednesdays, one of each other day
    assert rows[2] == {"key": "2", "visitors": 1.5, "views": 3.0} and rows[0]["visitors"] == 0


def test_browser_source_and_links():
    iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1"
    assert (browser_of(iphone), system_of(iphone)) == ("Safari", "iPhone e iPad")
    assert language_of("de-DE,de;q=0.9") == "de" and language_of("") == "" and language_of("*") == ""
    for address, name in (("https://chatgpt.com/", "ChatGPT"), ("https://gemini.google.com/", "Gemini"), ("https://www.google.it/", "Google"),
                          ("https://luminerasardegna.it/", "Sito Lumi"), ("https://t.co/x", "X"), ("https://www.sardegnaturismo.it/", "sardegnaturismo.it")):
        assert visit_source(address, "", iphone) == name
    assert action_of("link", "wa.me") == "WhatsApp" and action_of("link", "www.boxol.it") == "boxol.it"
    assert action_of("link", "non un sito") is None and action_of("share", "") == "Condivisione"
