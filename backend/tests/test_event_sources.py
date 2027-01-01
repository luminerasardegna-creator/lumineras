"""Reading of the event sources: links, years, places and doubles. No network, no database."""
import asyncio
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault("JWT_SECRET", "test")

import importer  # noqa: E402

ROME = ZoneInfo("Europe/Rome")
NOW = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)


def src(name):
    return next(s for s in importer.IMPORT_SOURCES if s["name"] == name)


class FakeDb:
    def __init__(self, events):
        self.events, self.saved = self, events

    def find(self, *_):
        async def rows():
            for e in self.saved:
                yield e
        return rows()


def test_source_names_are_unique():
    names = [s["name"].lower() for s in importer.IMPORT_SOURCES]
    assert len(names) == len(set(names))


@pytest.mark.parametrize("name, link, url", [
    ("LinkOristano", "https://www.linkoristano.it/2026/12/28/cantigos-po-sa-gloriosa/", "https://www.linkoristano.it/2026/12/28/cantigos-po-sa-gloriosa"),
    ("LinkOristano", "https://www.linkoristano.it/eventi-oggi/", None),
    ("Cagliari Turismo", "/index.php/it/events/dicembre-2026-al-lirico", "https://cagliariturismo.comune.cagliari.it/it/events/dicembre-2026-al-lirico"),
    ("Comune di Bosa", "https://comune.bosa.or.it/evento/bosa-urban-fest/", "https://comune.bosa.or.it/evento/bosa-urban-fest"),
    ("Comune di Oristano", "/it/vivere-il-comune/eventi/evento/Teatro-Garau/?instancedate=1792175400000",
     "https://comune.oristano.it/it/vivere-il-comune/eventi/evento/Teatro-Garau"),
    ("Sardegna Tomorrow", "https://www.sardegnatomorrow.it/cagliari/eventi/quartu-musica-e-poesia/", "https://www.sardegnatomorrow.it/cagliari/eventi/quartu-musica-e-poesia"),
    ("Sardegna Tomorrow", "https://www.sardegnatomorrow.it/economia/vinitaly-2027/", None),
    ("Biblioteca Satta Nuoro", "https://www.bibliotecasatta.it/pinocchio-e-dintorni-24-novembre-2026-9-gennaio-2027/",
     "https://www.bibliotecasatta.it/pinocchio-e-dintorni-24-novembre-2026-9-gennaio-2027"),
    ("Biblioteca Satta Nuoro", "https://www.bibliotecasatta.it/festivita-2026/", None),
    ("Paradisola", "/eventi-sardegna/calendario/details/2026-12-26/4559-barbagia-winter-event-a-nuoro",
     "https://www.paradisola.it/eventi-sardegna/calendario/details/2026-12-26/4559-barbagia-winter-event-a-nuoro"),
    ("Paradisola", "/eventi-sardegna/calendario/details/2026-12-31/4569-capodanno-a-nuoro", None),
    ("mentelocale Oristano", "https://www.mentelocale.it/oristano/146243-elettra-1944.htm", "https://www.mentelocale.it/oristano/146243-elettra-1944.htm"),
    ("mentelocale Oristano", "https://www.mentelocale.it/cagliari/149357-spada-roccia.htm", None),
    ("Comune di Orosei", "/it/eventi/festa-di-sant-antonio", "https://www.comune.orosei.nu.it/it/eventi/festa-di-sant-antonio"),
])
def test_links(name, link, url):
    one_page = {k: v for k, v in src(name).items() if k != "page_param"}
    got = asyncio.run(importer._source_urls(one_page, f'<a href="{link}">x</a>'))
    assert got == ([url] if url else [])


def test_date_far_ahead_needs_its_year():
    def missing(text, *day):
        return importer._year_missing(text, datetime(*day, tzinfo=ROME), NOW)
    assert missing("26 AGOSTO: circo e teatro in strada", 2027, 8, 26)
    assert missing("MERCOLEDÌ 2 DICEMBRE Gli elfi postini ... fino al 6 gennaio 2027", 2027, 12, 2)
    assert not missing("Modà in concerto, 31 luglio 2027", 2027, 7, 31)
    assert not missing("Sabato 24/07/2027 Olbia Arena", 2027, 7, 24)
    assert not missing("Time in Jazz, agosto 2027", 2027, 8, 6)
    assert not missing("16 gennaio, Teatro Civico", 2027, 1, 16)


def _locate(monkeypatch, found, place, hint):
    monkeypatch.setattr(importer, "db", FakeDb([]))
    async def geocode(_):
        return found

    async def no_wait(_):
        return None
    monkeypatch.setattr(importer, "_geocode", geocode)
    monkeypatch.setattr(importer.asyncio, "sleep", no_wait)
    return asyncio.run(importer._locate(place, hint))


def test_place_in_the_wrong_town_falls_back_to_the_right_one(monkeypatch):
    nulvi = {"lat": 40.784, "lon": 8.744, "display_name": "Corso Vittorio Emanuele, Nulvi"}
    assert _locate(monkeypatch, nulvi, "Corso Vittorio Emanuele, Oristano", "Oristano")["display_name"] == "Oristano, Sardegna"
    assert _locate(monkeypatch, None, "Chiesa di Santa Maria, Abbasanta, Oristano", "Oristano")["display_name"] == "Abbasanta, Sardegna"
    assert _locate(monkeypatch, None, "Teatro sconosciuto", "Sardegna") is None


def test_good_place_is_kept(monkeypatch):
    church = {"lat": 40.126, "lon": 8.819, "display_name": "Santa Maria, Abbasanta"}
    assert _locate(monkeypatch, church, "Chiesa di Santa Maria, Abbasanta", "Oristano") is church


def _twin(monkeypatch, saved, title, start, lat, lon):
    monkeypatch.setattr(importer, "db", FakeDb(saved))
    return asyncio.run(importer._twin_nearby(title, start, lat, lon))


def _ev(title, start, lat, lon, end=None):
    return {"title_it": title, "start_datetime": start.isoformat(), "end_datetime": end and end.isoformat(), "latitude": lat, "longitude": lon}


def test_same_show_from_another_site(monkeypatch):
    piovani = _ev("Nicola Piovani", datetime(2026, 12, 30, 20, 30, tzinfo=ROME), 39.217, 9.113)
    day = datetime(2026, 12, 30, tzinfo=ROME)
    assert _twin(monkeypatch, [piovani], "Nicola Piovani - Note a Margine", day, 39.22, 9.12)
    assert not _twin(monkeypatch, [piovani], "Nicola Piovani - Note a Margine", day + timedelta(days=1), 39.22, 9.12)
    assert not _twin(monkeypatch, [piovani], "Nicola Piovani - Note a Margine", day, 40.56, 8.32)


def test_town_festival_is_not_the_twin_of_everything_in_town(monkeypatch):
    natale = _ev("Natale a Oristano", datetime(2026, 12, 1, tzinfo=ROME), 39.904, 8.592, datetime(2027, 1, 6, tzinfo=ROME))
    assert not _twin(monkeypatch, [natale], "Coro PopCor a Oristano", datetime(2026, 12, 29, 19, tzinfo=ROME), 39.904, 8.592)


def test_show_during_an_exhibition_on_the_same_theme(monkeypatch):
    shown = _ev("Mostra: Le traduzioni di Pinocchio nel mondo", datetime(2026, 11, 24, tzinfo=ROME), 40.32, 9.33, datetime(2027, 1, 9, tzinfo=ROME))
    day = datetime(2027, 1, 8, 16, 30, tzinfo=ROME)
    assert not _twin(monkeypatch, [shown], "The Black Pinocchio", day, 40.32, 9.33)
    assert _twin(monkeypatch, [shown], "Le traduzioni di Pinocchio", day, 40.32, 9.33)


def test_one_generic_word_does_not_make_a_twin(monkeypatch):
    day = datetime(2026, 12, 29, 19, 30, tzinfo=ROME)
    other = _ev("I Fiori 2026 – sette nuove voci dal vivo", day, 39.217, 9.113)
    assert not _twin(monkeypatch, [other], "StarBeatQuintet dal vivo", day, 39.217, 9.113)


def test_every_town_of_a_tour_is_added(monkeypatch):
    def there(events, day, lat, lon):
        monkeypatch.setattr(importer, "db", FakeDb(events))
        return asyncio.run(importer._enough_dates("u", "Don Chisciotte", day, {"lat": lat, "lon": lon}))
    first = (datetime.now(ROME) + timedelta(days=9)).replace(hour=20, minute=30)
    cagliari = _ev("Don Chisciotte", first, 39.217, 9.113)
    assert there([cagliari], first, 39.217, 9.113)
    assert not there([cagliari], first + timedelta(days=1), 39.217, 9.113)
    assert not there([cagliari], first, 40.32, 9.33)
    second = _ev("Don Chisciotte", first + timedelta(days=1), 39.217, 9.113)
    assert there([cagliari, second], first + timedelta(days=2), 39.217, 9.113)


def test_free_only_when_the_page_says_so():
    assert importer._ld_price({}) == (False, None)
    assert importer._ld_price({"offers": {"price": "0"}}) == (True, None)
    assert importer._says_free("Ingresso libero fino a esaurimento posti")
    assert not importer._says_free("Mario Biondi in concerto")


def test_theatre_without_its_town(monkeypatch):
    assert _locate(monkeypatch, None, "Teatro Comunale Oriana Fallaci", "Sassari")["display_name"] == "Ozieri, Sardegna"


def test_show_on_tour_is_not_a_duplicate(monkeypatch):
    import scraping

    class Events:
        def find(self, *_):
            return self

        async def to_list(self, _):
            return [{"id": "1", **_ev("Geografie Mistiche", datetime(2027, 1, 11, 20, 30, tzinfo=ROME), 39.217, 9.113)}]
    monkeypatch.setattr(scraping, "db", type("Db", (), {"events": Events()}))

    def dup(day, lat, lon):
        return asyncio.run(scraping._find_duplicate("Geografie Mistiche", datetime(2027, 1, day, 20, 30, tzinfo=ROME).isoformat(), lat, lon))
    assert dup(13, 39.904, 8.592) is None
    assert dup(11, 39.22, 9.12)


def test_towns_in_a_text():
    def names(t):
        return [c[0] for c in importer._comuni_in(t)]
    assert names("Auditorium Comunale Onani") == ["Onanì"]
    assert names("Quartu") == ["Quartu Sant'Elena"]
    assert names("Piazza Italia, Sant’Antioco") == ["Sant'Antioco"]
    assert names("Teatro Centrale") == []


def _import(monkeypatch, ld):
    saved = []

    class Events(FakeDb):
        async def insert_one(self, doc):
            saved.append(doc)

    async def nothing(*_, **__):
        return None

    async def no(*_, **__):
        return False

    async def town(*_):
        return {"lat": 40.32, "lon": 9.33, "display_name": "Nuoro, Sardegna"}
    monkeypatch.setattr(importer, "db", type("Db", (), {"events": Events([])}))
    for name, fake in (("_find_duplicate", nothing), ("translate_event_bg", nothing), ("was_deleted", no), ("_locate", town)):
        monkeypatch.setattr(importer, name, fake)
    s = {"name": "x", "region_hint": "Nuoro"}
    asyncio.run(importer._import_one("https://example.org/e", s, [], None, ld={"name": "Concerto di prova", **ld}))
    return saved


def test_past_event_without_end_is_not_moved_to_today(monkeypatch):
    today = datetime.now(ROME).date()
    assert _import(monkeypatch, {"startDate": (today - timedelta(days=10)).isoformat()}) == []
    assert _import(monkeypatch, {}) == []


def test_running_exhibition_and_todays_event_are_kept(monkeypatch):
    today = datetime.now(ROME).date()
    began = (today - timedelta(days=10)).isoformat()
    show = _import(monkeypatch, {"startDate": began, "endDate": (today + timedelta(days=30)).isoformat()})
    assert show[0]["start_datetime"][:10] == began and show[0]["latitude"] == 40.32
    assert _import(monkeypatch, {"startDate": today.isoformat()})[0]["end_datetime"][11:16] == "23:59"


def test_spring_feast_without_the_year():
    now = datetime(2026, 12, 28, 19, 0, tzinfo=ROME)
    assert importer._year_missing("18 19 APR S'Orrosa 'e Padenti © 2026", datetime(2027, 4, 18, 9, 0, tzinfo=ROME), now)
    assert not importer._year_missing("18 aprile 2027 S'Orrosa", datetime(2027, 4, 18, 9, 0, tzinfo=ROME), now)


def test_same_run_with_another_title(monkeypatch):
    d = lambda m, day, h=20: datetime(2027, m, day, h, tzinfo=ROME)
    run = _ev("Lisistrata, spettacolo con Lella Costa e la regia di Serena", d(2, 10, 0), 39.224, 9.122, d(2, 14))
    twin = lambda saved, title, start, end: (monkeypatch.setattr(importer, "db", FakeDb([saved])),
                                             asyncio.run(importer._twin_nearby(title, start, 39.224, 9.122, end)))[1]
    assert twin(run, "Lisistrata - Aristofane", d(2, 10), d(2, 14))
    show = _ev("Oltre il confine – mostra alla Galleria Comunale", datetime(2026, 12, 26, tzinfo=ROME), 39.224, 9.122, d(1, 17))
    assert twin(show, "Oltre il confine", datetime(2026, 7, 17, 10, tzinfo=ROME), d(1, 17))
    dotted = _ev("S.I.N.G.O.L.A.R.E. – mostra al Ghetto", datetime(2026, 11, 25, tzinfo=ROME), 39.224, 9.122, d(1, 27))
    assert twin(dotted, "Mostra S.I.N.G.O.L.A.R.E.", datetime(2026, 11, 25, 10, tzinfo=ROME), d(1, 27))
    crib = _ev("Presepe di Sant'Efisio", datetime(2026, 12, 8, tzinfo=ROME), 39.224, 9.122, d(1, 6))
    assert not twin(crib, "Presepe dei Cappuccini", datetime(2026, 12, 8, tzinfo=ROME), d(1, 6))


def test_venue_position_from_another_card(monkeypatch):
    cards = [{"location_name": "Teatro Massimo", "latitude": 39.2189, "longitude": 9.1048, "address_complete": "Viale Trento"},
             {"location_name": "Auditorium Comunale", "latitude": 39.292, "longitude": 9.002}]
    monkeypatch.setattr(importer, "db", FakeDb(cards))
    towns = importer._comuni_in("Cagliari")
    assert asyncio.run(importer._known_venue("TEATRO MASSIMO, Cagliari", towns))["lat"] == 39.2189
    assert asyncio.run(importer._known_venue("Auditorium Comunale", towns)) is None  # that one is in Assemini


def test_same_befana_and_same_exhibition(monkeypatch):
    day = datetime(2027, 1, 5, 17, 0, tzinfo=ROME)
    assert _twin(monkeypatch, [_ev("Arriva la Befana in piazza", day, 40.0, 9.0)], "Aspettando la Befana con le calze", day, 40.0, 9.0)
    assert not _twin(monkeypatch, [_ev("Arriva la Befana in piazza", day.replace(hour=10), 40.0, 9.0)], "Aspettando la Befana con le calze", day, 40.0, 9.0)
    show = _ev("Lindsay Kemp – For You! Un sogno verso l'Oriente", day - timedelta(days=3), 40.73, 8.56, day + timedelta(days=30))
    assert _twin(monkeypatch, [show], "Mostra su Lindsay Kemp a Palazzo Ducale", day, 40.73, 8.56)


def test_street_named_after_a_town():
    assert [t[0] for t in importer._comuni_in("Jazzino, Via Carloforte 74, 09123 Cagliari")] == ["Cagliari"]
    assert [t[0] for t in importer._comuni_in("Corso Umberto, Olbia")] == ["Olbia"]
    assert [t[0] for t in importer._comuni_in("Teatro Comunale, Oristano")] == ["Oristano"]
    assert [t[0] for t in importer._comuni_in("via Roma 12 Sassari")] == ["Sassari"]


def test_same_exhibition_with_another_first_day(monkeypatch):
    day = datetime(2026, 12, 5, 10, 0, tzinfo=ROME)
    known = _ev("Tutankhamon – la tomba, il tesoro, la scoperta a Sassari", day, 40.72, 8.56, day + timedelta(days=180))
    title = "Tutankhamon. La tomba, il tesoro, la scoperta"
    monkeypatch.setattr(importer, "db", FakeDb([known]))
    start, end = day - timedelta(days=4), day + timedelta(days=200)
    assert asyncio.run(importer._twin_nearby(title, start, 40.73, 8.56, end))
    assert not asyncio.run(importer._twin_nearby("Paesaggi dell'Ottocento", start, 40.73, 8.56, end))
