"""Weekly recap (no backend needed): pytest tests/test_recap.py"""
import io
import os
import sys
from datetime import datetime

import pytest

os.environ.setdefault("MONGO_URL", "mongodb://localhost")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault("JWT_SECRET", "test")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from recap import COMUNI_POS, TZ, comune_of, dates_label, in_zone, nice_title, week_of  # noqa: E402
from recap import AREAS, slug  # noqa: E402
from recap_card import GRID_X0, GRID_X1, ICON, MAX_PAGES, SAFE_END, SAFE_TOP, SIZES, VIEWS, _cover, _head_h, pages_of, render_page, tags_of  # noqa: E402

NOW = datetime(2026, 12, 25, 19, 40, tzinfo=TZ)


def ev(title, start, end=None, place="Teatro", address="Sassari", **more):
    return {"id": title, "title_it": title, "start_datetime": start, "end_datetime": end, "location_name": place,
            "address_complete": address, "latitude": 40.558, "longitude": 8.318, **more}


@pytest.mark.parametrize("address, place, title, town", [
    ("Via Lido 20, Alghero", "Rafel", "Concerto", "Alghero"),
    ("Miramare, 1, l'Alguer/Alghero, Tàttari/Sassari, Sardigna/Sardegna", "Cinema", "Film", "Alghero"),
    ("Via Sassari 3, Nuoro", "Bar", "Festa", "Nuoro"),
    ("Sardegna (da verificare)", "Via Principe Umberto", "Mercatini di Natale a Olbia", "Olbia"),
    ("Sanluri", "Sanluri", "Natale a Porto Cervo", "Arzachena"),
    ("Sardegna (da verificare)", "Varie località", "Gospel", None),  # unknown place: the default coordinates do not count
])
def test_town(address, place, title, town):
    assert comune_of(ev(title, "2026-12-26T18:00:00+01:00", place=place, address=address)) == town


def test_week():
    got = week_of([
        ev("Ieri", "2026-12-24T21:00:00+01:00"),
        ev("Stasera", "2026-12-25T21:00:00+01:00"),
        ev("Notte lunga", "2026-12-26T23:00:00+01:00", "2026-12-27T04:00:00+01:00"),
        ev("Mostra Rossi", "2026-11-01T10:00:00+01:00", "2027-01-06T20:00:00+01:00"),
        ev("Senza orario", "2026-12-27T00:00:00+01:00"),
        ev("Ultimo giorno", "2026-12-31T22:00:00+01:00"),
        ev("Dopo", "2027-01-01T18:00:00+01:00"),
        ev("Un film", "2026-12-26T18:00:00+01:00", source_name="Cityplex Moderno (Cinema)"),
    ], NOW)
    assert [(e["title"], e["day"], e["time"], e["until"]) for e in got] == [
        ("Stasera", "2026-12-25", "21:00", None), ("Notte lunga", "2026-12-26", "23:00", None),
        ("Senza orario", "2026-12-27", "", None), ("Ultimo giorno", "2026-12-31", "22:00", None),
        ("Mostra Rossi", None, "", "2027-01-06")]


def test_same_event_twice():
    got = week_of([ev("FRANCO126", "2026-12-26T19:00:00+01:00", address="Burcei"),
                   ev("Franco126 a Burcei", "2026-12-26T19:00:00+01:00", address="Burcei"),
                   ev("Un altro concerto jazz", "2026-12-26T19:00:00+01:00", address="Burcei")], NOW)
    assert len(got) == 2


def test_titles_zones_dates():
    assert nice_title("ENRICO RUGGERI") == "Enrico Ruggeri"
    assert nice_title("Laboratori di circo a Sassari", "Sassari") == "Laboratori di circo"
    assert dates_label(NOW.date()) == "25 – 31 dicembre"
    assert len(COMUNI_POS) == 377
    assert in_zone([], "quartu-sant-elena")[0] == "Quartu Sant'Elena"
    assert in_zone([], "nessuno")[0] is None


@pytest.mark.parametrize("size", ["post", "story"])
def test_pictures(size):
    from PIL import Image
    docs = [ev(f"Concerto numero {w} con un titolo piuttosto lungo {i}", f"2026-12-{26 + i % 5}T{10 + i % 12}:00:00+01:00")
            for i, w in enumerate(f"parola{n}" for n in range(150))]
    name, events = in_zone(week_of(docs, NOW), "sassari")
    data = {"name": name, "kind": "comune", "first": NOW.date(), "dates": dates_label(NOW.date()), "events": events}
    pages = pages_of(data, size)
    assert 1 < len(pages) <= MAX_PAGES
    assert {b["text"] for p in pages for b in p if b["type"] == "day"} >= {"Sabato 26 dicembre", "Mercoledì 30 dicembre"}
    assert (pages[0][0]["type"] == "cover") == (size == "post")  # only the carousel opens with a cover
    for i in range(len(pages)):
        assert Image.open(io.BytesIO(render_page(data, pages, i, size))).size == SIZES[size]


@pytest.mark.parametrize("zone", ["sardegna", "sassari", "alghero", "bitti", "loiri-porto-san-paolo", "provincia-sassari"])
def test_cover_in_the_square(zone):
    """Instagram cuts a post to the central square: the events must stay inside it."""
    name, _ = in_zone([], zone)
    events = in_zone(week_of([ev(f"Concerto {w}", "2026-12-26T18:00:00+01:00") for w in ("rosso", "verde", "giallo")], NOW), "sassari")[1]
    data = {"name": name, "kind": "comune", "first": NOW.date(), "dates": dates_label(NOW.date()), "events": events}
    pages = pages_of(data, "post")
    assert len(pages) == 2 and all(b["type"] != "cover" for b in pages[1])
    assert _head_h("post", False) + sum(b["h"] for b in pages[1]) <= SAFE_END
    assert render_page(data, pages, 0)
    assert pages_of({**data, "events": []}, "post") == []


def test_cover_in_the_profile_grid(monkeypatch):
    """The grid cuts the square again to 3:4 and writes over two corners: no word of the cover may end up there, for any zone."""
    import recap_card
    from PIL import Image
    monkeypatch.setattr(recap_card, "_cover_scene", lambda *_: Image.new("RGB", SIZES["post"]))
    apart = lambda a, b: a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]  # noqa: E731
    for zone in ["sardegna"] + [f"provincia-{a}" for a in AREAS] + [slug(n) for n in COMUNI_POS]:
        name, boxes = in_zone([], zone)[0], []
        _cover({"name": name, "dates": "28 settembre – 4 ottobre", "events": [{}] * 128}, True, boxes)
        for b in boxes:
            assert GRID_X0 + 15 <= b[0] and b[2] <= GRID_X1 - 15 and SAFE_TOP + 60 <= b[1] and b[3] <= SAFE_END - 10, (name, b)
            assert apart(b, VIEWS) and apart(b, ICON), (name, b)
        for i, a in enumerate(boxes):
            assert all(apart(a, b) for b in boxes[i + 1:]), name


def test_instagram_tags():
    ig = "https://www.instagram.com/"
    got = week_of([
        ev("Coro a Bosa", "2026-12-26T18:00:00+01:00", ticket_link=ig + "CorodiBosa/", source_url=ig + "corodibosa?igsh=x"),
        ev("Mercatini", "2026-12-27T18:00:00+01:00", ticket_link=ig + "p/DABC123/", source_url="https://example.com/instagram.com/no"),
        ev("Tombolata", "2026-12-28T18:00:00+01:00", source_url=ig + "luminerasardegna/"),
        ev("Tombolata in piazza", "2026-12-28T18:00:00+01:00", source_url=ig + "proloco_x"),
    ], NOW)
    assert {e["title"]: e["instagram"] for e in got} == {"Coro a Bosa": ["corodibosa"], "Mercatini": [], "Tombolata in piazza": ["proloco_x"]}
    data = {"name": "Sassari", "kind": "comune", "zone": "sassari", "first": NOW.date(), "dates": "", "events": got}
    pages = pages_of(data, "story")
    tags = tags_of(pages)
    assert len(tags) == len(pages) and sorted(sum(tags, [])) == ["corodibosa", "proloco_x"]
