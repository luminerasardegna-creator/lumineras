"""Turismo Sassari: one page per date, one week per listing page. No network, no database."""
import asyncio
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault("JWT_SECRET", "test")

import importer  # noqa: E402

SRC = next(s for s in importer.IMPORT_SOURCES if s["name"] == "Turismo Sassari")
TODAY = datetime.now(ZoneInfo("Europe/Rome")).replace(hour=18, minute=0, second=0, microsecond=0)


def _twin(monkeypatch, stored, title, start):
    class Cur:
        async def to_list(self, _):
            return stored

    class Events:
        def find(self, *_):
            return Cur()

    class Db:
        events = Events()
    monkeypatch.setattr(importer, "db", Db())
    return asyncio.run(importer._daily_twin(title, start))


def _ev(title, start, end=None, lat=40.7259, lon=8.5557):
    return {"title_it": title, "start_datetime": start.isoformat(), "end_datetime": end.isoformat() if end else None,
            "latitude": lat, "longitude": lon}


def test_links_of_every_depth_but_not_maps():
    html = ('<a href="/calendario-eventi/evento-culturale/radici-e-futuro">'
            '<a href="/calendario-eventi/evento-culturale/arte-di-strada/fuori-onda-28-dicembre">'
            '<a href="/calendario-eventi/piazza-fiume/view-map?tmpl=component">')
    assert importer._find_links(SRC, html) == ["/calendario-eventi/evento-culturale/radici-e-futuro",
                                               "/calendario-eventi/evento-culturale/arte-di-strada/fuori-onda-28-dicembre"]


def test_same_event_with_another_title():
    same, other = importer._same_name, lambda a, b: not importer._same_name(a, b)
    assert same("Laboratorio Lego - Sotto le Luci di Natale", "Laboratori LEGO in piazza Fiume a Sassari")
    assert same("Le voci di Grazia", "Voci di Grazia – all'Argentiera")
    assert same("Concerto Lumen tributo a Lucio Dalla", "Lucio Dalla e altri cantautori a lume di candela")
    assert other("Fuori Onda", "Laboratori di circo in piazza Fiume a Sassari")
    assert other("Un Canto di Natale", "Mercatini di Natale")


def test_day_inside_a_long_event_is_a_twin(monkeypatch):
    long = _ev("Laboratori LEGO in piazza Fiume a Sassari", TODAY - timedelta(days=5), TODAY + timedelta(days=5))
    assert _twin(monkeypatch, [long], "Laboratorio Lego - Sotto le Luci di Natale", TODAY + timedelta(days=1)) == "same day"


def test_new_date_of_a_past_event_is_added(monkeypatch):
    past = _ev("Il Palcoscenico delle generazioni", TODAY - timedelta(days=16))
    assert _twin(monkeypatch, [past], "Il Palcoscenico delle generazioni", TODAY) is None


def test_daily_event_keeps_two_dates(monkeypatch):
    days = [_ev("Mostra Tal dei Tali", TODAY + timedelta(days=i)) for i in (0, 1)]
    assert _twin(monkeypatch, days, "Mostra Tal dei Tali", TODAY + timedelta(days=2)) == "later"


def test_same_name_in_another_town_is_not_a_twin(monkeypatch):
    sinnai = _ev("Circo a Tre Ruote a Sinnai", TODAY, lat=39.30, lon=9.20)
    assert _twin(monkeypatch, [sinnai], "Circo a Tre Ruote - Sotto le Luci di Natale", TODAY) is None
