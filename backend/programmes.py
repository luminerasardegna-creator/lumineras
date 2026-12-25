"""Programmes of several days ("26, 27 e 28 dicembre") next to the posters of the single days.

The rule asked by the admin: the poster of a day wins over the programme; the programme stays for the days that have no
poster of their own; when there is only the programme, it stays as it is.

A card is a programme when it names at least two days. Cards and stored events are read through the same keys:
title, text, place, town, date, end_date, days.
"""
import re
from datetime import date

from manual_events import _GENERIC, _words
from poster_text import fold

_SMALL = {"dell", "della", "delle", "dello", "nell", "nella", "alla", "alle", "sulla", "dalla", "ogni", "fino"}


def is_programme(card: dict) -> bool:
    return len(card.get("days") or []) >= 2


def _key(t) -> str:
    return re.sub(r"[^a-z0-9]", "", fold(t or ""))


def _special(card: dict) -> set:
    return {w for w in _words(card.get("title")) - _GENERIC - _words(card.get("town")) if len(w) >= 4 and w not in _SMALL}


def _written_in(card: dict, text: str) -> bool:
    """The title of the card is in the text. One short common word is not enough."""
    words = _special(card)
    if not words or (len(words) == 1 and len(next(iter(words))) < 6):
        return False
    have, glued = _words(text), _key(text)
    found = [w for w in words if w in have or (len(w) >= 6 and _key(w) in glued)]
    return len(found) / len(words) >= 0.6


def _same_place(a: dict, b: dict) -> bool:
    x, y, towns = _key(a.get("place")), _key(b.get("place")), {_key(a.get("town")), _key(b.get("town"))}
    return min(len(x), len(y)) >= 6 and not {x, y} & towns and (x in y or y in x)


def covers(single: dict, programme: dict) -> bool:
    """The single poster is one of the days of the programme."""
    if is_programme(single) or not single.get("date") or single["date"] not in programme["days"]:
        return False
    if single.get("end_date") and single["end_date"] != single["date"]:
        return False
    if single.get("town") and programme.get("town") and single["town"] != programme["town"]:
        return False
    return (_same_place(single, programme) or _written_in(single, f"{programme.get('title')} {programme.get('text')}")
            or _written_in(programme, f"{single.get('title')} {single.get('text')}"))


def runs(days: list, left: list) -> list:
    """The days left, in groups without a removed day in the middle: 26 27 28 without 27 -> [26], [28]."""
    out, open_ = [], False
    for d in sorted(days):
        if d not in left:
            open_ = False
        elif open_:
            out[-1].append(d)
        else:
            out.append([d])
            open_ = True
    return out


def short(days: list) -> str:
    names = [f"{date.fromisoformat(d).day}/{date.fromisoformat(d).month}" for d in sorted(days)]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " e " + names[-1]


def use_single_posters(cards: list, stored: list, today: date) -> list:
    """The cards with the programmes shortened to the days without a poster. `stored`: the events LUMI already has."""
    out = []
    for c in cards:
        if not is_programme(c):
            out.append(c)
            continue
        singles = [s for s in cards if s is not c and covers(s, c)]
        online = [s for s in stored if covers(s, c)]
        taken = {s["date"] for s in singles + online}
        if not taken:
            out.append(c)
            continue
        left = [d for d in c["days"] if d not in taken and d >= today.isoformat()]
        c["posters_online"] = [s["id"] for s in online]
        warnings = [w for w in c["warnings"] if not w.startswith("Più date")]
        if not left:
            out.append({**c, "covered": True, "warnings": warnings + ["Ogni giornata ha già la sua locandina"]})
            continue
        for run in runs(c["days"], left):
            new = {**c, "days": run, "date": run[0], "end_date": run[-1] if len(run) > 1 else None, "warnings": list(warnings)}
            if run[0] != c["days"][0]:  # the time read on the programme is the one of its first day
                new.update(time=None, end_time=None)
                if "Manca l'orario" not in new["warnings"]:
                    new["warnings"].append("Manca l'orario")
            new["warnings"].append(f"Elenco usato solo per {short(run)}: per {short(list(taken))} c'è la locandina singola")
            out.append(new)
    return out
