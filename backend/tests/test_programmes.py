"""The poster of a single day wins over the programme of several days."""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from programmes import covers, runs, use_single_posters  # noqa: E402

TODAY = date(2026, 12, 21)
DAYS = ["2026-12-26", "2026-12-27", "2026-12-28"]


def card(title, day, place="Campi Neri", days=(), text="", town="Nuoro"):
    return {"title": title, "text": text, "place": place, "town": town, "date": day, "end_date": days[-1] if days else None, "days": list(days),
            "time": "15:00", "end_time": None, "warnings": []}


def programme():
    return card("Inverno Barbaricino", DAYS[0], days=DAYS, text="26 musica con Tazenda 27 cabaret A Nuoro si ride 28 Ballos e Cantos")


def dates(cards):
    return [(c["title"], c["date"], c["end_date"]) for c in cards]


def test_only_the_programme_stays_as_it_is():
    p = programme()
    assert use_single_posters([p], [], TODAY) == [p]


def test_programme_only_for_the_day_without_a_poster():
    a, b = card("Tazenda", DAYS[0]), card("Ballos e Cantos", DAYS[2], place="")
    out = use_single_posters([programme(), a, b], [], TODAY)
    assert dates(out) == [("Inverno Barbaricino", DAYS[1], None), ("Tazenda", DAYS[0], None), ("Ballos e Cantos", DAYS[2], None)]
    assert out[0]["time"] is None  # 15:00 was the time of the first day


def test_poster_of_the_middle_day_splits_the_programme():
    out = use_single_posters([programme(), card("A Nuoro si ride", DAYS[1])], [], TODAY)
    assert dates(out)[:2] == [("Inverno Barbaricino", DAYS[0], None), ("Inverno Barbaricino", DAYS[2], None)]


def test_every_day_has_its_poster_also_with_events_already_online():
    online = {**card("Ballos e Cantos", DAYS[2]), "id": "x", "end_date": DAYS[2]}
    out = use_single_posters([programme(), card("Tazenda", DAYS[0]), card("A Nuoro si ride", DAYS[1])], [online], TODAY)
    assert out[0]["covered"] and out[0]["posters_online"] == ["x"]


def test_another_event_of_the_same_town_does_not_count():
    assert not covers(card("Spettacolo pirotecnico", DAYS[1], place="Porto"), programme())
    assert not covers(card("Tazenda", "2026-12-30"), programme())
    assert not covers(card("Tazenda", DAYS[0], town="Sassari"), programme())


def test_runs():
    assert runs(DAYS, [DAYS[0], DAYS[1]]) == [DAYS[:2]]
    assert runs(["2026-12-02", "2026-12-08"], ["2026-12-02", "2026-12-08"]) == [["2026-12-02", "2026-12-08"]]
