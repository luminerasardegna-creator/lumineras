"""Search by words and the itinerary when the AI is slow: no server and no database needed."""
import asyncio
import re

import llm
from itinerary_plan import plan_without_ai
from search_words import search_filter, word_rx

FIELDS = ("title_it", "city")
EVENT = {"title_it": "Concerto di Capodanno", "city": "Cagliari"}


def _found(text, doc):
    return all(any(re.search(c[f]["$regex"], doc.get(f, ""), re.I) for c in cond["$or"] for f in c) for cond in search_filter(text, FIELDS))


def test_words_in_different_fields():
    assert _found("concerto cagliari", EVENT)
    assert _found("Cagliari concerti", EVENT)
    assert _found("concerto a Cagliari", EVENT)
    assert not _found("concerto sassari", EVENT)


def test_accents_apostrophes_and_symbols():
    assert _found("citta", {"title_it": "La Città che suona"})
    assert _found("sant'antioco", {"title_it": "Festa", "city": "Sant’Antioco"})
    assert search_filter("???", FIELDS) == []
    re.compile(word_rx("c++"))


def _ev(i, start, **kw):
    return {"id": i, "title_it": f"Evento {i}", "location_name": "Teatro", "latitude": 39.22, "longitude": 9.12, "start_datetime": start, **kw}


PLACES = [{"id": "st-a", "name": "Duomo", "themes": "arte, storia", "description": "Cattedrale", "latitude": 39.219, "longitude": 9.117},
          {"id": "st-b", "name": "Miniera lontana", "themes": "miniere", "description": "", "latitude": 41.0, "longitude": 9.0}]


def test_plan_without_ai():
    events = [_ev("sera", "2027-01-02T20:30:00+00:00"), _ev("domani", "2027-01-03T18:00:00+01:00"),
              _ev("mostra", "2026-11-07T10:00:00+01:00", end_datetime="2027-02-01T19:00:00+01:00")]
    plan = plan_without_ai(events, PLACES, days=2, start="2027-01-02", interests="arte, musei, chiese")
    got = [(s["day"], s["time"], s["event_id"] or s["place_id"]) for s in plan["itinerary"]]
    assert (1, "Sera", "sera") in got and (2, "Aperitivo", "domani") in got
    assert "st-a" in [x[2] for x in got if x[0] == 1]
    assert "st-b" not in [x[2] for x in got]           # too far from the rest of the day
    assert len({x[2] for x in got}) == len(got)          # nothing twice
    assert plan["summary"]


def test_plan_follows_the_interests_and_can_be_empty():
    plan = plan_without_ai([], PLACES, days=1, start="2027-01-06", interests="storia, archeologia, miniere")
    assert plan["itinerary"]
    assert plan_without_ai([], [], days=1)["itinerary"] == []


def test_slow_model_is_replaced(monkeypatch):
    asked = []

    async def fake(system, prompt, image, mime, model, interactive=False, fast=False):
        assert fast
        asked.append(model)
        if len(asked) == 1:
            await asyncio.sleep(5)
        return "ok"

    monkeypatch.setattr(llm, "GEMINI_API_KEY", "x")
    monkeypatch.setattr(llm, "GEMINI_MODEL", "gemini-flash-latest")
    monkeypatch.setattr(llm, "GEMINI_BG_MODEL", "gemini-flash-lite-latest")
    monkeypatch.setattr(llm, "_gemini_direct", fake)
    assert asyncio.run(llm.llm_ask("s", "p", session_prefix="itinerary", model="gemini-flash-lite-latest", seconds=(0.05, 1))) == "ok"
    assert asked == ["gemini-flash-lite-latest", "gemini-flash-latest"]


def test_fast_calls_do_not_wait_and_think_little(monkeypatch):
    sent = []

    class Client:
        def __init__(self, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): pass

        async def post(self, url, headers, json):
            sent.append((url, json.get("generationConfig")))
            if "lite" in url:
                return llm.httpx.Response(503, text="high demand")
            return llm.httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "ok"}]}}]})

    monkeypatch.setattr(llm, "GEMINI_API_KEY", "x")
    monkeypatch.setattr(llm, "GEMINI_MODEL", "gemini-flash-latest")
    monkeypatch.setattr(llm, "GEMINI_BG_MODEL", "gemini-flash-lite-latest")
    monkeypatch.setattr(llm.httpx, "AsyncClient", Client)
    assert asyncio.run(llm.llm_ask("s", "p", session_prefix="itinerary", model="gemini-flash-lite-latest", seconds=(1, 1))) == "ok"
    assert [c for _, c in sent] == [None, {"thinkingConfig": {"thinkingLevel": "low"}}]   # one try each
