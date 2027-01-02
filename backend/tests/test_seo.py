"""Public event pages (no backend needed): pytest tests/test_seo.py"""
import json
import os
import re
import sys
from datetime import date, datetime

os.environ.setdefault("MONGO_URL", "mongodb://localhost")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault("JWT_SECRET", "test")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import seo  # noqa: E402
from seo_layout import FLAT, LANGS, SITE, T, list_path  # noqa: E402
from seo_zones import W, ZONE_TEXT, ZONES  # noqa: E402

TODAY = date(2026, 12, 30)


def ev(eid, title, start, end=None, address="Alghero", **more):
    return {"id": eid, "title_it": title, "start_datetime": start, "end_datetime": end, "location_name": "Teatro", "address_complete": address,
            "latitude": 40.56, "longitude": 8.32, "source_name": "Sito", "source_url": "https://example.org/a", **more}


def ld(html):
    return [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]


DOCS = [
    ev("a", "Concerto di Natale", "2026-12-30T21:00:00+01:00", title_en="Christmas concert", price=10),
    ev("b", "Concerto di Natale", "2026-12-30T21:00:00+01:00"),
    ev("c", "Mostra di foto", "2026-12-01T10:17:00+01:00", "2027-01-20T19:00:00+01:00", mood_ids=["mood-culture"]),
    ev("d", "Finito", "2026-12-20T21:00:00+01:00"),
    ev("e", "Fuochi </script><img src=x>", "2027-01-16T00:00:00+01:00", address="Mamoiada", description_it="parola " * 200),
    ev("f", "Film", "2026-12-31T21:00:00+01:00", source_name="Cinema Miramare"),
]
EVS, TWINS = seo.catalogue(DOCS, TODAY)
BY = {x["id"]: x for x in EVS}


def test_catalogue():
    assert set(BY) == {"a", "c", "e"} and TWINS == {"b": "a"}


def test_every_language_word_is_there():
    assert all(set(T[k]) == set(T["it"]) for k in LANGS)


def test_addresses_go_back_to_the_same_list():
    for k in LANGS:
        for kind, value in [("all", None), ("today", None), ("weekend", None), ("theme", "food"), ("month", (2027, 3)), ("area", "gallura"), ("town", "Alghero")]:
            assert seo.resolve(seo.part_for(kind, value, k), k, TODAY) == (kind, value)
    assert seo.resolve("pippo", "it", TODAY) is None


def test_weekend():
    assert seo.weekend_of(date(2027, 1, 3)) == (date(2027, 1, 3),) * 2     # Sunday
    assert seo.weekend_of(TODAY) == (date(2027, 1, 1), date(2027, 1, 3))     # from Friday
    assert seo.weekend_of(date(2027, 1, 2)) == (date(2027, 1, 2), date(2027, 1, 3))
    html = seo.list_page(EVS, "weekend", None, "it", date(2027, 1, 7))
    assert "tutti gli appuntamenti dall’8 al 10 gennaio</h1>" in html and "(8-10 gennaio)" in html
    html = seo.list_page(EVS, "weekend", None, "it", date(2027, 1, 14))
    assert "<h2>Eventi a Nuoro, in Barbagia e in Ogliastra questo weekend</h2>" in html and "<small" in html


def test_big_zones():
    assert all(set(W[k]) == set(W["it"]) and set(ZONE_TEXT[k]) == set(ZONES) for k in LANGS)
    from comuni import COMUNI_POS
    links = {m for k in LANGS for z in ZONES for p in ZONE_TEXT[k][z][5] for m in re.findall(r"\]\(([^)]+)\)", p)} - {"weekend", "feasts"}
    assert links <= set(COMUNI_POS)
    for k in LANGS:
        for z in ZONES:
            kind, value = seo.resolve(seo.zone_part(z, k), k, TODAY)
            assert seo.zone_of(kind, value) == z
            assert ZONE_TEXT[k][z][1].replace("’", "’") in seo.list_page(EVS, kind, value, k, TODAY)
    assert [x["id"] for x in seo.pick(EVS, "zone", "nuoro", TODAY)] == ["e"] and seo.pick(EVS, "zone", "sud", TODAY) == []


def test_short_addresses():
    assert seo.list_path("it", "weekend") == "/eventi-weekend-sardegna" and seo.list_path("en", "weekend") == "/en/events/weekend"
    from analytics import parse_site
    assert parse_site("/eventi-cagliari") == ("site-list", "sud-sardegna") and parse_site("/segnala-evento") == ("site-publish", None)
    rules = json.load(open(os.path.join(os.path.dirname(__file__), "../../sito/pubblico/vercel.json")))
    for old, new in FLAT.items():
        assert {"source": f"/eventi/{old}", "destination": f"/{new}", "permanent": True} in rules["redirects"]
        assert any(r["source"] == f"/{new}" and r["destination"].endswith(f"/it/lista/{old}") for r in rules["rewrites"])
        assert seo.resolve(old, "it", TODAY)


def test_feasts_come_back():
    old = seo.tidy(ev("s1", "Sagra del carciofo 2026", "2026-03-08T10:00:00+01:00", address="Uri", mood_ids=["mood-tradition"], is_free=True))
    page = seo.event_page(old, EVS, "it", TODAY)
    assert "Edizione 2026 conclusa" in page and "noindex" not in page and "Sagra del carciofo 2026 a Uri</h1>" in page
    assert seo.moved(old, EVS, "it", TODAY) is None
    new = seo.tidy(ev("s2", "Sagra del carciofo", "2027-03-14T10:00:00+01:00", address="Uri", mood_ids=["mood-tradition"]))
    assert seo.moved(old, [*EVS, new], "it", TODAY) == "/evento/sagra-del-carciofo/s2"
    assert seo.full_title(new, "it") == "Sagra del carciofo 2027 a Uri" and "sagra-del-carciofo-uri" in seo.names_of(new)
    once = seo.tidy(ev("s3", "Concerto", "2026-10-08T21:00:00+01:00"))
    assert seo.moved(once, EVS, "it", TODAY) == "/eventi/alghero" and seo.moved(seo.tidy(DOCS[3]), EVS, "it", TODAY) is None
    assert ld(page)[0]["offers"]["price"] == 0 and "Gratuito" in page and "offers" not in ld(seo.event_page(new, EVS, "it", TODAY))[0]


def test_list():
    html = seo.list_page(EVS, "town", "Alghero", "it", TODAY)
    assert "<h1>Eventi ad Alghero</h1>" in html and "noindex" in html            # two events only
    assert "noindex" not in seo.list_page(EVS, "all", None, "it", TODAY)
    en = seo.list_page(EVS, "all", None, "en", TODAY)
    assert "/en/event/christmas-concert/a" in en and 'href="/evento/mostra-di-foto/c"' in en  # not translated: the Italian page
    assert f'hreflang="de" href="{SITE}{list_path("de")}"' in en


def test_event_data():
    a = ld(seo.event_page(BY["a"], EVS, "it", TODAY))[0]
    assert a["startDate"] == "2026-12-30T21:00:00+01:00" and a["offers"]["price"] == 10 and a["location"]["address"]["addressLocality"] == "Alghero"
    c = ld(seo.event_page(BY["c"], EVS, "it", TODAY))[0]
    assert (c["startDate"], c["endDate"]) == ("2026-12-01", "2027-01-20")        # the minute of the import is not a time
    page = seo.event_page(BY["e"], EVS, "it", TODAY)
    e = ld(page)[0]
    assert e["startDate"] == "2027-01-16" and "offers" not in e and "<img src=x>" not in page and "</script><img" not in page
    assert page.count("parola") < 120                                            # texts of other sites are only quoted


def test_languages_twins_and_old_events():
    assert 'hreflang="en"' in seo.event_page(BY["a"], EVS, "it", TODAY).split("</head>")[0]
    german = seo.event_page(BY["a"], EVS, "de", TODAY).split("</head>")[0]
    assert "hreflang" not in german and f'canonical" href="{SITE}/evento/concerto-di-natale/a"' in german
    twin = seo.event_page(seo.tidy(DOCS[1]), EVS, "it", TODAY, BY["a"])
    assert f'canonical" href="{SITE}/evento/concerto-di-natale/a"' in twin
    old = seo.tidy(DOCS[3])
    assert T["it"]["over"] in seo.event_page(old, EVS, "it", TODAY) and "noindex" in seo.event_page(old, EVS, "it", date(2027, 3, 1))


def test_sitemap():
    xml = seo.sitemap(EVS, TODAY)
    assert f"<loc>{SITE}/eventi</loc>" in xml and "/b<" not in xml and "/eventi/alghero<" not in xml


def test_naive_dates():
    assert seo.tidy(ev("n", "Senza fuso", "2027-01-05T18:00:00"))["start"] == datetime(2027, 1, 5, 18, tzinfo=seo.TZ)


def test_crawlers_may_ask_only_the_headers():
    """HEAD used to answer 405: some crawlers and link checkers read that as a broken page."""
    assert all({"GET", "HEAD"} <= r.methods for r in seo.router.routes)


def test_share():
    page = seo.event_page(BY["a"], EVS, "en", TODAY)
    v = seo.cover_version(BY["a"], "en")
    assert f'og:image" content="{SITE}/copertine/en/a/link.jpg?v={v}"' in page
    assert f'data-url="{SITE}/en/event/christmas-concert/a"' in page and f"/copertine/en/a/story.jpg?v={v}" in page
    assert v != seo.cover_version({**BY["a"], "place": "Piazza"}, "en")
    assert "/copertine/it/d/post" not in seo.event_page(seo.tidy(DOCS[3]), EVS, "it", TODAY)      # finished: only the link
    assert seo.list_page(EVS, "all", None, "it", TODAY).count('data-condividi="riga"') == len(EVS)


def test_covers():
    import io

    from event_covers import FORMATS, render_cover
    from PIL import Image
    for kind, (w, h, *_) in FORMATS.items():
        for title in ("Festa 🎉", "Una parola lunghissima " * 12, "X" * 90, "🎉"):
            with Image.open(io.BytesIO(render_cover(kind, title, "sabato 2 gennaio", "Teatro comunale, San Nicolò d’Arcidano " * 3, (40.56, 8.32)))) as im:
                assert im.size == (w, h) and im.format == "JPEG"
    assert render_cover("post", "Senza luogo", "sabato 2 gennaio", "")


def test_covers_are_drawn_one_at_a_time(monkeypatch):
    import asyncio
    import threading
    import time
    busy, most, lock = [0], [0], threading.Lock()

    def draw(*_):
        with lock:
            busy[0] += 1
            most[0] = max(most[0], busy[0])
        time.sleep(0.02)
        with lock:
            busy[0] -= 1
        return b"jpg"

    async def find(_):
        return TODAY, EVS, BY["a"], None

    monkeypatch.setattr(seo, "render_cover", draw)
    monkeypatch.setattr(seo, "_find", find)

    async def many():
        return await asyncio.gather(*(seo.seo_cover("it", "a", "post.jpg") for _ in range(6)))
    assert [r.body for r in asyncio.run(many())] == [b"jpg"] * 6
    assert most[0] == 1


def test_python_of_the_server():
    """Render runs Python 3.11: newer f-strings stop the deploy (1 January 2027). When 3.11 is not here the check is skipped."""
    import glob
    import shutil
    import subprocess

    import pytest
    py = shutil.which("python3.11")
    if not py:
        pytest.skip("no python3.11")
    here = os.path.join(os.path.dirname(__file__), "..")
    code = "import sys\nfor f in sys.argv[1:]: compile(open(f, encoding='utf-8').read(), f, 'exec')"
    assert subprocess.run([py, "-c", code, *glob.glob(here + "/*.py")]).returncode == 0


def test_lists_are_short_and_the_rest_opens_with_a_tap():
    many = [{**EVS[0], "id": f"x{i}"} for i in range(20)]
    html = seo.rows(many, "it", TODAY)
    assert html.count("<li>") == 20 and "<summary>Mostra altri 14</summary>" in html
    assert "<details" not in seo.rows(many[:7], "it", TODAY)


def test_menu_has_the_five_of_the_home():
    html = seo.list_page(EVS, "all", None, "de", TODAY)
    assert [x in html for x in ('href="/de/"', 'href="/de/#samesa"', 'href="/de/#manifesto"')] == [True] * 3 and 'class="svelti"' in html


def test_long_texts_are_broken_in_paragraphs():
    one = "Questa è una frase lunga il giusto per provare. " * 20
    got = seo.in_paragraphs(one)
    assert len(got) > 2 and " ".join(got) == one.strip()
    assert seo.in_paragraphs("Prima riga.\nSeconda riga.") == ["Prima riga.", "Seconda riga."]


def test_twins_of_the_web_app():
    from twins import one_card_each
    def ev(i, title, place, start, text=""):
        return {"id": i, "title_it": title, "location_name": place, "start_datetime": start, "description_it": text}
    film = ev("a", "Dune Parte Tre", "Cinema Miramare", "2027-01-05T20:00:00+00:00", "trama")
    got = one_card_each([film, ev("b", "Dune Parte Tre - Cinema Miramare Alghero", "Cinema Miramare", "2027-01-05T20:00:00+00:00"),
                         ev("c", "Dune Parte Tre", "Cityplex Moderno Sassari", "2027-01-05T20:00:00+00:00"), ev("d", "Aquaman", "Cinema Miramare", "2027-01-05T20:00:00+00:00"),
                         ev("e", "Dune Parte Tre", "Cinema Miramare", "2027-01-05T17:00:00+00:00")], "2027-01-02T10:00:00+00:00")
    assert [x["id"] for x in got] == ["a", "c", "d", "e"]


def test_footer_groups_open_and_close():
    """Events, Lumi, Articles, Areas, Categories: closed until someone opens them, in every language."""
    import re
    import seo_layout as L
    for lang in L.LANGS:
        html = L.footer(lang, L.home(lang), {})
        w = L.T[lang]
        assert re.findall(r"<details><summary><h2>(.*?)</h2></summary>", html) == [L.e(x) for x in (w["events"], "Lumi", w["articles"], w["zones"], w["kinds"])]
        assert html.count(f'href="{L.fixed_path(lang, "articles")}"') == 1 and len(L.ARTICLES[lang]) >= 6
        assert all(f'href="{p}"' in html for _, p in L.ARTICLES[lang])
