"""Public event pages of luminerasardegna.it, written as plain HTML so that Google, Bing and the AI assistants can read them.

The site (Vercel, folder sito/) forwards its addresses here:
  /eventi, /en/events ...            the whole island, next 30 days
  /eventi/<part>                     oggi, weekend, a month, a genre, a province or a comune
  /evento/<title>/<id>               one event, with schema.org data
  /copertine/<lang>/<id>/<format>.jpg  pictures to share an event (event_covers.py)
  /sitemap-eventi.xml                every page above that is worth indexing
Lists with fewer than MIN_INDEX events stay visible but ask not to be indexed: thin pages would harm the whole site."""
import asyncio
import hashlib
import os
import re
import time
from datetime import date, datetime, timedelta
from urllib.parse import urlsplit

from fastapi import APIRouter, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, RedirectResponse

from comuni import COMUNI_POS
from core import db
from event_covers import FORMATS, render_cover
from memory import release
from recap import AREAS, SLUGS, TZ, _CINEMA, _NOT_EVENTS, _UNKNOWN, _dt, _same, comune_of, nice_title, slug
from seo_zones import W, ZONE_OF, ZONE_PART, ZONE_TEXT, ZONE_THEMES, ZONES, zone_part
from seo_layout import (LANGS, MONTHS, ORG, SITE, T, THEMES, WHEN, app_link, cover_path, crumbs, day_text, e, event_path, fixed_path, home, layout,
                        list_path, results_box, search_box, slugify)

router = APIRouter()
MIN_INDEX = 3      # events needed before a list is offered to the search engines
MAX_ROWS = 150
MONTHS_AHEAD = 12
KEEP_DAYS = 30     # a finished event stays indexable this long
CACHE = {"Cache-Control": "public, max-age=0, s-maxage=900, stale-while-revalidate=86400"}
_FIELDS = {"_id": 0, "id": 1, "start_datetime": 1, "end_datetime": 1, "location_name": 1, "address_complete": 1, "latitude": 1, "longitude": 1,
           "mood_ids": 1, "source_name": 1, "source_url": 1, "ticket_link": 1, "price": 1, "is_free": 1, "created_by": 1,
           **{f"{k}_{x}": 1 for k in ("title", "description") for x in LANGS}}


# --------------------- events ---------------------

def _url(value):
    v = str(value or "").strip()
    return v if re.match(r"https?://[^\s\"'<>]+$", v) else None


def tidy(d: dict):
    """An event as the pages need it, or None when it is not one (notices, films of the week, broken dates)."""
    start, end = _dt(d.get("start_datetime")), _dt(d.get("end_datetime")) if d.get("end_datetime") else None
    title = " ".join((d.get("title_it") or "").split())
    if not start or not title or not d.get("id") or _NOT_EVENTS.search(title) or _CINEMA.search(str(d.get("source_name") or "")):
        return None
    if end and end < start:
        end = None
    last = (end - timedelta(hours=6)).date() if end else start.date()   # a night out that ends at 2 is still one evening
    last = max(last, start.date())
    # 00:00 = time not given; an odd minute on a long event is the minute of the import
    no_time = (start.hour, start.minute) == (0, 0) or (last > start.date() and start.minute % 5 != 0)
    lat, lon = d.get("latitude"), d.get("longitude")
    known = isinstance(lat, (int, float)) and isinstance(lon, (int, float)) and (lat, lon) != _UNKNOWN
    return {
        "id": str(d["id"]), "title": nice_title(title), "titles": {k: nice_title(d.get(f"title_{k}") or "") for k in LANGS},
        "texts": {k: (d.get(f"description_{k}") or "").strip() for k in LANGS},
        "start": start, "end": end, "first": start.date(), "last": last, "no_time": no_time,
        "day": start.date().isoformat(), "time": "" if no_time else start.strftime("%H:%M"),
        "town": comune_of(d), "place": " ".join((d.get("location_name") or "").split()), "address": " ".join((d.get("address_complete") or "").split()),
        "pos": (lat, lon) if known else None, "moods": [m.removeprefix("mood-") for m in d.get("mood_ids") or []],
        "price": d.get("price"), "free": d.get("is_free") is True and not d.get("price"), "ticket": _url(d.get("ticket_link")), "source": _url(d.get("source_url")), "source_name": d.get("source_name") or "",
        "own": str(d["id"]).startswith("manual-") or bool(d.get("created_by")),
    }


def catalogue(docs: list, today: date) -> tuple:
    """(events not finished yet in order of day, twin id -> id of the card kept)."""
    keep, twins, near = [], {}, {}
    for ev in sorted(filter(None, map(tidy, docs)), key=lambda x: (x["start"], -len(x["title"]))):
        if ev["last"] < today:
            continue
        group = near.setdefault((ev["town"], ev["day"]), [])
        twin = next((k for k in group if _same(k, ev)), None) if ev["town"] else None
        if twin:
            twins[ev["id"]] = twin["id"]
            continue
        group.append(ev)
        keep.append(ev)
    return keep, twins


_cache = {"at": 0.0, "day": None, "data": ([], {})}


async def _events() -> tuple:
    today = datetime.now(TZ).date()
    if _cache["day"] != today or time.monotonic() - _cache["at"] > 300:
        lo = (today - timedelta(days=1)).isoformat()
        docs = await db.events.find(
            {"status": "approved", "source_name": {"$not": {"$regex": r"^(BoxOffice|Orientare)"}},
             "$or": [{"start_datetime": {"$gte": lo}}, {"end_datetime": {"$gte": lo}}]}, _FIELDS).to_list(5000)
        _cache.update(data=await run_in_threadpool(catalogue, docs, today), at=time.monotonic(), day=today)
    return today, *_cache["data"]


# --------------------- lists ---------------------

def weekend_of(today: date) -> tuple:
    """From Friday to Sunday; once it has begun, from today."""
    sunday = today + timedelta(days=6 - today.weekday())
    return max(today, sunday - timedelta(days=2)), sunday


def months_from(today: date) -> list:
    n = today.year * 12 + today.month - 1
    return [((n + i) // 12, (n + i) % 12 + 1) for i in range(MONTHS_AHEAD)]


def month_part(lang: str, y: int, m: int) -> str:
    return f"{slugify(MONTHS[lang][m - 1])}-{y}"


def resolve(part: str, lang: str, today: date):
    """What a list address means: (kind, value), or None when it means nothing."""
    if not part:
        return "all", None
    for k, names in WHEN.items():
        if names[lang] == part:
            return k, None
    for k, names in THEMES.items():
        if names[lang] == part:
            return "theme", k
    for y, m in months_from(today):
        if month_part(lang, y, m) == part:
            return "month", (y, m)
    for k, names in ZONE_PART.items():
        if names[lang] == part:
            return "zone", k
    if part.startswith("provincia-") and part[10:] in AREAS:
        return "area", part[10:]
    if part in SLUGS:
        return "town", SLUGS[part]
    return None


def part_for(kind: str, value, lang: str) -> str:
    return {"all": lambda: "", "today": lambda: WHEN["today"][lang], "weekend": lambda: WHEN["weekend"][lang], "theme": lambda: THEMES[value][lang],
            "month": lambda: month_part(lang, *value), "area": lambda: f"provincia-{value}", "zone": lambda: zone_part(value, lang), "town": lambda: slug(value)}[kind]()


def _span(evs, a, b):
    return [x for x in evs if x["first"] <= b and x["last"] >= a]


def pick(evs: list, kind: str, value, today: date) -> list:
    if kind == "all":
        return _span(evs, today, today + timedelta(days=30))
    if kind == "today":
        return _span(evs, today, today)
    if kind == "weekend":
        return _span(evs, *weekend_of(today))
    if kind == "month":
        y, m = value
        return _span(evs, max(today, date(y, m, 1)), date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1))
    if kind == "theme":
        return [x for x in evs if value in x["moods"]]
    if kind == "zone":
        return [x for x in evs if x["town"] and COMUNI_POS[x["town"]][0] in ZONES[value]]
    if kind == "area":
        return [x for x in evs if x["town"] and COMUNI_POS[x["town"]][0] == value]
    return [x for x in evs if x["town"] == value]


def zone_of(kind: str, value):
    """The big zone a list is the page of, or None."""
    return value if kind == "zone" or kind == "area" and ZONES.get(value) == [value] else None


def range_text(a: date, b: date, lang: str) -> str:
    """"8-10 gennaio", "30 gennaio - 1 febbraio"."""
    if a == b or a.month != b.month:
        return " - ".join(dict.fromkeys(day_text(x, lang, weekday=False) for x in (a, b)))
    return f"{a.day}{'.' if lang == 'de' else ''}-{day_text(b, lang, weekday=False)}"


def words(text: str, lang: str) -> str:
    """A text of seo_zones with its links."""
    def link(m):
        to = m[2]
        path = (list_path(lang) if to == "all" else list_path(lang, WHEN[to][lang]) if to in WHEN else fixed_path(lang, to) if to in ("feasts", "publish")
                else list_path(lang, slug(to)))
        return f'<a href="{e(path)}">{m[1]}</a>'
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, e(text).replace("&#x27;", "'"))


def area_name(area: str, lang: str, inside: bool = False) -> str:
    """"Gallura", "Provincia di Nuoro", or how a province is called inside a sentence ("the province of Nuoro")."""
    name = AREAS[area]
    if not name.startswith("Provincia di "):
        return name
    alone, within = {"it": ("Provincia di {x}", "provincia di {x}"), "en": ("Province of {x}", "the province of {x}"), "de": ("Provinz {x}", "der Provinz {x}"),
                     "fr": ("Province de {x}", "province de {x}"), "es": ("Provincia de {x}", "la provincia de {x}")}[lang]
    return (within if inside else alone).format(x=name[13:])


def _ad(text: str, name: str) -> str:
    """Italian: "a Alghero" -> "ad Alghero"."""
    return re.sub(rf"\ba (?={re.escape(name)})", "ad ", text) if name[:1] in "Aa" else text


def heading(kind: str, value, lang: str, today: date) -> tuple:
    """(title on the page, shorter one for the search results)."""
    w = T[lang]
    if zone_of(kind, value):
        return ZONE_TEXT[lang][value][1:3]
    if kind == "today":
        return w["h_today"].format(d=day_text(today, lang)), w["t_today"]
    if kind == "weekend":
        a, b = weekend_of(today)
        x = W[lang]
        when = x["r_one"].format(a=day_text(a, lang)) if a == b else x["r_from"].format(
            a=(f"{a.day}{'.' if lang == 'de' else ''}" if a.month == b.month else day_text(a, lang, weekday=False)), b=day_text(b, lang, weekday=False))
        if lang == "it":
            when = re.sub(r"\bdal (?=(8|11)\b)", "dall’", re.sub(r"\bal (?=(8|11)\b)", "all’", when))
        return x["wk_h"].format(r=when), x["wk_t"].format(r=range_text(a, b, lang))
    if kind == "month":
        x = f"{MONTHS[lang][value[1] - 1]} {value[0]}"
        h = w["h_month"].format(x=x)
        h = _ad(h, x) if lang == "it" else h
    elif kind == "theme":
        h = w["th_" + value]
    elif kind == "area":
        h = w["h_area"].format(x=area_name(value, lang, True))
    elif kind == "town":
        h = w["h_place"].format(x=value)
        h = _ad(h, value) if lang == "it" else h
    else:
        return W[lang]["all_h"], W[lang]["all_t"].format(m=f"{MONTHS[lang][today.month - 1]} {today.year}")
    return h, W[lang]["town_t" if kind == "town" else "area_t"].format(h=h) if kind in ("town", "area") else h


def title_of(ev: dict, lang: str) -> tuple:
    """(title, is it in this language)."""
    if lang == "it":
        return ev["title"], True
    return (ev["titles"][lang], True) if ev["titles"][lang] else (ev["title"], False)


def when_text(ev: dict, lang: str, year: bool = False) -> str:
    if ev["last"] > ev["first"]:
        return T[lang]["from_to"].format(a=day_text(ev["first"], lang, weekday=False), b=day_text(ev["last"], lang, year=year, weekday=False))
    return day_text(ev["first"], lang, year=year) + (f", {ev['time']}" if ev["time"] else "")


def where_text(ev: dict) -> str:
    place, town = ev["place"], ev["town"]
    return place if not town or town.lower() in place.lower() else f"{place}, {town}" if place else town


SHARE_ICON = ('<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="18" cy="5" r="3"/>'
              '<circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.7 13.6l6.6 3.8M15.3 6.6L8.7 10.4"/></svg>')
SHARE_JS = '<script src="/condividi.js?v=3" defer></script>'


def row(ev: dict, lang: str, today: date, text: bool = False) -> str:
    t, mine = title_of(ev, lang)
    when = T[lang]["until"].format(d=day_text(ev["last"], lang, weekday=False)) if ev["first"] < today else when_text(ev, lang)
    about = _short(ev["texts"][lang if mine and ev["texts"][lang] else "it"], 140) if text else ""
    about = f'<small{"" if mine and ev["texts"][lang] else " lang=it"}>{e(about)}</small>' if about else ""
    # untranslated events have one page only, the Italian one
    href = event_path(lang if mine else "it", t, ev["id"])
    return (f'<li><a href="{e(href)}"><strong{"" if mine else " lang=it"}>{e(t)}</strong>'
            f'<span><time datetime="{ev["day"]}">{e(when)}</time> · {e(where_text(ev))}</span>{about}</a>'
            f'<button class="gira" type="button" data-condividi="riga" data-copiato="{e(T[lang]["copied"])}" aria-label="{e(T[lang]["share"])}: {e(t)}" hidden>{SHARE_ICON}</button></li>')


FIRST_DAYS = 14
FIRST = 6     # events shown of each list: the others open with a tap, and stay readable for the search engines


def rows(evs: list, lang: str, today: date, text: bool = False) -> str:
    def box(some):
        return '<ul class="righe">' + "".join(row(x, lang, today, text) for x in some) + "</ul>"
    if len(evs) <= FIRST + 1:
        return box(evs)
    return box(evs[:FIRST]) + f'<details class="altri"><summary>{e(T[lang]["others"].format(n=len(evs) - FIRST))}</summary>{box(evs[FIRST:])}</details>'


def shortcuts(lang: str, today: date, path: str) -> str:
    """Today, tomorrow, weekend: on top of the lists of the whole island."""
    w = T[lang]
    links = [(w["today"], list_path(lang, WHEN["today"][lang])), (w["tomorrow"], f"{list_path(lang)}?quando=data&giorno={today + timedelta(days=1)}"), (w["weekend"], list_path(lang, WHEN["weekend"][lang]))]
    return f'<nav class="svelti" aria-label="{e(w["jump"])}">' + "".join(f'<a href="{e(p)}"{" aria-current=page" if p == path else ""}>{e(n)}</a>' for n, p in links) + "</nav>\n"


def _chips(name: str, links: list) -> str:
    mark = ' id="zone"' if name in [T[k]["by_area"] for k in LANGS] else ""
    return f'<div class="scelte"><h2{mark}>{e(name)}</h2><p>' + "".join(f'<a href="{e(p)}">{e(n)}{f" <small>{c}</small>" if c else ""}</a>' for n, p, c in links) + "</p></div>" if links else ""


def explore(evs: list, lang: str, today: date) -> str:
    """Links to every list worth a visit: this is how the search engines reach all the pages."""
    w, towns, areas = T[lang], {}, {}
    for x in evs:
        if x["town"]:
            towns[x["town"]] = towns.get(x["town"], 0) + 1
            a = COMUNI_POS[x["town"]][0]
            areas[a] = areas.get(a, 0) + 1
    big = sorted(((n, c) for n, c in towns.items() if c >= MIN_INDEX), key=lambda x: (-x[1], x[0]))
    return "".join([
        _chips(w["by_theme"], [(w["s_" + k], list_path(lang, s[lang]), len(pick(evs, "theme", k, today))) for k, s in THEMES.items()]),
        _chips(w["by_month"], [(f"{MONTHS[lang][m - 1]} {y}", list_path(lang, month_part(lang, y, m)), 0) for y, m in months_from(today)
                               if len(pick(evs, "month", (y, m), today)) >= MIN_INDEX]),
        _chips(w["by_area"], [(ZONE_TEXT[lang][z][0], list_path(lang, zone_part(z, lang)), sum(areas.get(a, 0) for a in zs)) for z, zs in ZONES.items()]
               + [(area_name(a, lang), list_path(lang, f"provincia-{a}"), c)
                              for a, c in sorted(areas.items(), key=lambda x: -x[1]) if not zone_of("area", a)]),
        _chips(w["by_place"], [(n, list_path(lang, slug(n)), c) for n, c in big]),
    ])


def chosen(evs: list, lang: str, n: int = 3) -> str:
    """A few dates to name in the text on top: our own cards first, each in another zone. Empty when there are fewer than two."""
    out, seen = [], set()
    for x in sorted((x for x in evs if x["town"] and title_of(x, lang)[1]), key=lambda x: (not x["own"], "tradition" not in x["moods"], x["start"])):
        z = ZONE_OF[COMUNI_POS[x["town"]][0]]
        if z not in seen and len(out) < n and len(x["title"]) < 80:
            seen.add(z)
            out.append(x)
    return ", ".join(f'<a href="{e(event_path(lang, title_of(x, lang)[0], x["id"]))}">{e(title_of(x, lang)[0])}</a> ({e(x["town"])}, {e(day_text(x["first"], lang, weekday=False))})'
                     for x in sorted(out, key=lambda x: x["start"])) if len(out) > 1 else ""


def _by_day(evs: list, lang: str, today: date) -> str:
    days = {}
    for x in evs:
        days.setdefault(x["first"], []).append(x)
    def head(d):   # the number of the day is written large
        return re.sub(rf"\b{d.day}\b", f"<b>{d.day}</b>", e(day_text(d, lang, year=d.year != today.year)), count=1)
    parts = [f'<section class="dia"><h2 class="giorno">{head(d)}</h2><div>{rows(mine, lang, today)}</div></section>\n' for d, mine in days.items()]
    if len(parts) <= FIRST_DAYS + 2:
        return "".join(parts)
    later = sum(len(mine) for mine in list(days.values())[FIRST_DAYS:])
    return "".join(parts[:FIRST_DAYS]) + f'<details class="altri giorni"><summary>{e(T[lang]["others"].format(n=later))}</summary>{"".join(parts[FIRST_DAYS:])}</details>'


def _by_zone(evs: list, lang: str, today: date) -> str:
    """The weekend, zone by zone."""
    x, out = W[lang], []
    for z, areas in ZONES.items():
        mine = [v for v in evs if v["town"] and COMUNI_POS[v["town"]][0] in areas]
        if mine:
            out.append(f'<h2>{e(ZONE_TEXT[lang][z][4])}</h2>' + rows(mine, lang, today, True)
                       + f'<p><a href="{list_path(lang, zone_part(z, lang))}">{e(x["wk_all"].format(x=ZONE_TEXT[lang][z][0]))}</a></p>')
    rest = [v for v in evs if not v["town"]]
    return "".join(out) + (f'<h2>{e(x["wk_other"])}</h2>' + rows(rest, lang, today, True) if rest else "")


def list_page(evs: list, kind: str, value, lang: str, today: date) -> str:
    w, mine = T[lang], pick(evs, kind, value, today)
    h, short = heading(kind, value, lang, today)
    count = w["n1"] if len(mine) == 1 else w["n"].format(n=len(mine))
    path = list_path(lang, part_for(kind, value, lang))
    coming, ongoing = [x for x in mine if x["first"] >= today], [x for x in mine if x["first"] < today]
    intro = w["summary"].format(n=count) if mine else w["none"]
    if coming:
        nx = coming[0]
        town = w["at"].format(x=nx["town"]) if nx["town"] else ""
        town = _ad(town, nx["town"]) if lang == "it" and town else town
        intro += " " + w["next"].format(t=title_of(nx, lang)[0], d=when_text(nx, lang), p=f", {town}" if town and kind != "town" else "")
    x, zone = W[lang], zone_of(kind, value)
    top, description = f'<p class="intro">{e(intro)}</p>\n', w["d_list"].format(h=h, n=count)
    if kind == "weekend":
        some = chosen(coming, lang)
        top, description = f'<p class="intro">{e(x["wk_intro"].format(n=count))}{" " + x["wk_top"].format(x=some) if some else ""}</p>\n', x["wk_d"]
    elif kind == "all":
        some = chosen(coming, lang)
        about = f'<p>{x["all_top"].format(x=some)}</p>\n' if some else ""
    elif kind in ("town", "area", "zone") and mine:
        top += f'<p>{e(x["now"].format(a=len(pick(mine, "today", None, today)), b=len(pick(mine, "weekend", None, today))))}</p>\n'
    about = ""
    if zone:    # the first lines on top, the rest of the presentation after the events
        first, *rest = [f"<p>{words(p, lang)}</p>\n" for p in ZONE_TEXT[lang][zone][5]]
        top, about = first.replace("<p>", '<p class="intro">', 1) + top.replace(' class="intro"', ""), "".join(rest)
        description = ZONE_TEXT[lang][zone][3]
    parts = [(_by_zone if kind == "weekend" else _by_day)(coming[:MAX_ROWS], lang, today)]
    if len(coming) > MAX_ROWS:
        parts.append(f'<p>{e(w["limit"].format(n=MAX_ROWS))} <a href="{app_link(lang)}">{e(w["open"])}</a></p>')
    if ongoing:
        parts.append(f'<h2 class="giorno">{e(w["ongoing"])}</h2>' + rows(sorted(ongoing, key=lambda x: x["last"])[:MAX_ROWS], lang, today))
    if zone:
        for k in ("tradition", "nightlife", "culture"):
            some = [v for v in coming if k in v["moods"]][:6]
            if len(some) >= MIN_INDEX:
                parts.append(f'<h2>{e(ZONE_THEMES.get(lang, {}).get(zone, {}).get(k) or w["s_" + k] + ": " + ZONE_TEXT[lang][zone][0])}</h2>' + rows(some, lang, today))
    if kind == "all":
        parts.append(f'<h2>{e(x["all_h2"])}</h2>' + about + "".join(f"<p>{words(p, lang)}</p>" for p in x["all_p"]))
    if zone and about:
        parts.append(f'<h2>{e(ZONE_TEXT[lang][zone][0])}</h2>{about}')
    if kind == "weekend":
        parts.append(f'<h2>{e(x["wk_org"])}</h2><p>{e(x["wk_org_p"])}</p><p class="tasti"><a class="tasto" href="{fixed_path(lang, "publish")}">{e(x["wk_org_b"])}</a></p>')
    trail = [(w["home"], home(lang)), (w["events"], list_path(lang))] + ([(ZONE_TEXT[lang][zone][0] if zone else w["t_weekend"] if kind == "weekend" else h, path)] if kind != "all" else [])
    items = {"@context": "https://schema.org", "@type": "CollectionPage", "name": h, "url": SITE + path, "inLanguage": lang, "publisher": {"@id": ORG["@id"]},
             "mainEntity": {"@type": "ItemList", "numberOfItems": len(mine), "itemListElement": [
                 {"@type": "ListItem", "position": i, "name": title_of(x, lang)[0],
                  "url": SITE + event_path(lang if title_of(x, lang)[1] else "it", title_of(x, lang)[0], x["id"])} for i, x in enumerate((coming + ongoing)[:30], 1)]}}
    body = ('<p class="briciole">' + " / ".join(f'<a href="{e(p)}">{e(n)}</a>' for n, p in trail[:-1]) + f'</p>\n<h1>{e(h)}</h1>\n'
            + (shortcuts(lang, today, path) if kind in ("all", "today", "weekend") else "")
            + (search_box(lang) + results_box(lang) + '<div id="calendario">\n' if kind == "all" else "") + f'{top}'
            f'<p class="nota">{e(w["updated"].format(d=day_text(today, lang, year=True, weekday=False)))}</p>\n' + "".join(parts) + explore(evs, lang, today) + ("</div>\n" if kind == "all" else "") + SHARE_JS)
    return layout(lang, f"{short} | Lumi", description, path, {k: list_path(k, part_for(kind, value, k)) for k in LANGS}, body,
                  [{"@context": "https://schema.org", **ORG}, items, crumbs(trail)], "" if len(mine) >= MIN_INDEX else "noindex,follow")


# --------------------- one event ---------------------

def _short(text: str, n: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0].rstrip(" ,;:.–-") + "…"


def event_data(ev: dict, lang: str, path: str, text: str) -> dict:
    """schema.org Event. Only what we know: no invented times, prices or organisers."""
    def stamp(d, day):
        return day.isoformat() if ev["no_time"] else d.isoformat()
    address = {"@type": "PostalAddress", "addressRegion": "Sardegna", "addressCountry": "IT"}
    if ev["address"] and "da verificare" not in ev["address"] and ev["address"] not in (ev["town"], ev["place"]):
        address["streetAddress"] = ev["address"]
    if cap := re.search(r"\b0[789]\d{3}\b", ev["address"]):
        address["postalCode"] = cap[0]
    if ev["town"]:
        address["addressLocality"] = ev["town"]
    place = {"@type": "Place", "name": ev["place"] or ev["town"] or "Sardegna", "address": address}
    if ev["pos"]:
        place["geo"] = {"@type": "GeoCoordinates", "latitude": ev["pos"][0], "longitude": ev["pos"][1]}
    out = {"@context": "https://schema.org", "@type": "Event", "name": title_of(ev, lang)[0], "url": SITE + path, "startDate": stamp(ev["start"], ev["first"]),
           "eventStatus": "https://schema.org/EventScheduled", "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "location": place}
    if ev["end"]:
        out["endDate"] = stamp(ev["end"], ev["last"])
    elif ev["no_time"]:
        out["endDate"] = ev["last"].isoformat()
    if text:
        out["description"] = _short(text, 500 if ev["own"] else 300)
    out["image"] = [SITE + cover_path(lang, ev["id"], "link", cover_version(ev, lang))]
    if isinstance(ev["price"], (int, float)) and ev["price"] > 0:
        out["offers"] = {"@type": "Offer", "price": ev["price"], "priceCurrency": "EUR", "url": ev["ticket"] or SITE + path}
    elif ev["free"]:
        out["isAccessibleForFree"] = True
        out["offers"] = {"@type": "Offer", "price": 0, "priceCurrency": "EUR", "url": ev["ticket"] or SITE + path}
    return out


def cover_version(ev: dict, lang: str) -> str:
    """Changes with what the covers say, so that a corrected event gets new pictures."""
    return hashlib.md5(repr(("2", title_of(ev, lang)[0], when_text(ev, lang), where_text(ev), ev["town"])).encode()).hexdigest()[:8]


def share_box(ev: dict, lang: str, path: str, over: bool) -> str:
    w, v = T[lang], cover_version(ev, lang)
    name = slugify(title_of(ev, lang)[0])[:50].strip("-") or "evento"
    covers = "" if over else '<div class="copertine">' + "".join(
        f'<a href="{e(cover_path(lang, ev["id"], k, v))}" download="lumi-{name}-{k}.jpg"><img src="{e(cover_path(lang, ev["id"], k, v))}" width="1080" height="{FORMATS[k][1]}" alt="" loading="lazy">{e(w["cover_" + k])}</a>'
        for k in ("post", "story")) + "</div>\n"
    how = "" if over else f'<p>{e(w["share_how"])}</p>\n'
    return (f'<section class="condividi" data-url="{SITE}{e(path)}" data-copiato="{e(w["copied"])}" data-incolla="{e(w["paste"])}">\n<h2>{e(w["spread"])}</h2>\n{how}'
            f'<p class="tasti"><button class="tasto" type="button" data-condividi hidden>{e(w["share"])}</button><button class="tasto chiaro" type="button" data-copia hidden>{e(w["copy"])}</button></p>\n'
            f'<p class="nota" role="status"></p>\n{covers}</section>\n')


def full_title(ev: dict, lang: str) -> str:
    """Name, year for what comes back every year, and town: "Sagra del carciofo 2027 a Uri". Nothing is repeated."""
    t, town = title_of(ev, lang)[0].rstrip(" ."), ev["town"]
    if "tradition" in ev["moods"] and ev["first"].year == ev["last"].year and not re.search(r"\b(19|20)\d\d\b", t) and not (town and slug(town) in slug(t)):
        t += f" {ev['first'].year}"
    if town and slug(town) not in slug(t):
        t = _ad(W[lang]["in_town"].format(t=t, x=town), town) if lang == "it" else W[lang]["in_town"].format(t=t, x=town)
    return t


def names_of(ev: dict) -> set:
    """Short names an event answers to: with and without the year, with the town."""
    full = f"{ev['title']} {ev['town'] or ''}"
    return {slugify(x) for x in (ev["title"], full, full_title(ev, "it"), re.sub(r"\b(19|20)\d\d\b", "", full), re.sub(r"\b(19|20)\d\d\b", "", full_title(ev, "it")))}


def same_feast(ev: dict, evs: list):
    """The next edition of a feast that is over: same name and town, in another year."""
    def name(x):
        return slug(re.sub(r"\b(19|20)\d\d\b", "", x["title"]))
    return next((x for x in evs if ev["town"] and x["town"] == ev["town"] and (x["first"] - ev["last"]).days > 200 and name(x) == name(ev)), None)


def moved(ev: dict, evs: list, lang: str, today: date):
    """Where the address of an old event leads: the new edition of the feast, or the events of the town. None while it stays."""
    if ev["last"] >= today:
        return None
    new = same_feast(ev, evs)
    if new:
        t, mine = title_of(new, lang)
        return event_path(lang if mine else "it", t, new["id"])
    if ev["last"] < today - timedelta(days=KEEP_DAYS) and "tradition" not in ev["moods"]:
        return list_path(lang, slug(ev["town"])) if ev["town"] and any(x["town"] == ev["town"] for x in evs) else list_path(lang)
    return None


def in_paragraphs(text: str) -> list:
    """Long texts often arrive in one block: they are broken at their own lines, or every few sentences. Same rule in the web app (event/[id].tsx)."""
    out = []
    for p in filter(None, (x.strip() for x in re.split(r"\n+", text))):
        if len(p) < 420:
            out.append(p)
            continue
        new = [""]
        for s in re.split(r"(?<=[a-zà-ú0-9»”\")][.!?…])\s+(?=[A-ZÀ-Ú«“\"])", p):
            if len(new[-1]) > 260:
                new.append(s)
            else:
                new[-1] = f"{new[-1]} {s}".strip()
        if len(new) > 1 and len(new[-1]) < 90:
            new[-2:] = [" ".join(new[-2:])]
        out += new
    return out


def badge_box(ev: dict, lang: str, path: str) -> str:
    x = W[lang]
    code = f'<a href="{SITE}{path}"><img src="{SITE}/img/badge-{lang}.png" width="240" height="72" alt="{x["badge_alt"]}"></a>'
    return (f'<details class="badge"><summary>{e(x["badge"])}</summary>\n<p>{e(x["badge_p"])}</p>\n<p><img src="/img/badge-{lang}.png" width="240" height="72" alt="{e(x["badge_alt"])}" loading="lazy"></p>\n'
            f'<textarea readonly rows="4" aria-label="{e(x["badge_b"])}" onclick="this.select()">{e(code)}</textarea>\n'
            f'<p><button class="tasto chiaro" type="button" data-codice data-copiato="{e(T[lang]["copied_code"])}" hidden>{e(x["badge_b"])}</button></p></details>\n')


def event_page(ev: dict, evs: list, lang: str, today: date, twin: dict = None) -> str:
    w, x = T[lang], W[lang]
    title, translated = title_of(ev, lang)
    path = event_path(lang, title, ev["id"])
    text = ev["texts"][lang] or ev["texts"]["it"]
    text_lang = lang if ev["texts"][lang] else "it"
    # texts found on other sites are only quoted, with the link to read them there
    shown = text if ev["own"] else _short(text, 300)
    paragraphs = "".join(f"<p>{e(p)}</p>" for p in in_paragraphs(shown))
    source = ev["source"] or ev["ticket"]
    if not ev["own"] and source and len(shown) < len(" ".join(text.split())):
        paragraphs += f'<p><a href="{e(source)}" rel="noopener">{e(w["more"])}</a></p>'
    town = ev["town"]
    area = COMUNI_POS[town][0] if town else None
    zone = ZONE_OF[area] if area else None
    zone_link = [(ZONE_TEXT[lang][zone][0], list_path(lang, zone_part(zone, lang)))] if zone else []
    facts = [(w["when"], e(when_text(ev, lang, year=True))),
             (w["where"], e(where_text(ev)) + (f"<br>{e(ev['address'])}" if ev["address"] and "da verificare" not in ev["address"] and ev["address"] not in (town, ev["place"], where_text(ev)) else ""))]
    if isinstance(ev["price"], (int, float)) and ev["price"] > 0:
        facts.append((x["entry"], f"{ev['price']:g} €"))
    elif ev["free"]:
        facts.append((x["entry"], e(x["free"])))
    name = ev["source_name"]
    if ev["own"]:       # the card is ours, the page it links is not: name that site
        name = re.sub(r"^www\.", "", urlsplit(source).netloc) if source else w["by_lumi"]
    if name:
        facts.append((w["source"], f'<a href="{e(source)}" rel="noopener">{e(name)}</a>' if source else e(name)))
    over = ev["last"] < today
    buttons = f'<a class="tasto" href="{app_link(lang, "/event/" + ev["id"])}">{e(w["in_app"])}</a>'
    buttons += f'<button class="tasto luce" type="button" data-condividi hidden>{SHARE_ICON}{e(w["share"])}</button>'
    if source:
        buttons += f'<a class="tasto chiaro" href="{e(source)}" rel="noopener">{e(w["official"])}</a>'
    way = ""
    if ev["pos"]:
        way = f'<a class="tasto chiaro" href="https://www.openstreetmap.org/?mlat={ev["pos"][0]}&amp;mlon={ev["pos"][1]}#map=16/{ev["pos"][0]}/{ev["pos"][1]}" rel="noopener">{e(w["map"])}</a>'
        way += f'<a class="tasto chiaro" href="https://www.google.com/maps/dir/?api=1&amp;destination={ev["pos"][0]},{ev["pos"][1]}" rel="noopener">{e(x["route"])}</a>'
    others = [v for v in evs if v["id"] != ev["id"] and v["town"] == town][:6] if town else []
    ids = {v["id"] for v in others} | {ev["id"]}
    days = [v for v in evs if v["id"] not in ids and abs((v["first"] - ev["first"]).days) <= 2]
    days = sorted(days, key=lambda v: not v["town"] or ZONE_OF[COMUNI_POS[v["town"]][0]] != zone)[:6]    # the same zone first
    town_link = [(town, list_path(lang, slug(town)))] if town else []
    trail = [(w["home"], home(lang)), (w["events"], list_path(lang))] + zone_link + town_link + [(title, path)]
    more = w["more_place"].format(x=town) if town else ""
    more = _ad(more, town) if lang == "it" and town else more
    main = twin or ev
    canonical = event_path(lang, title_of(main, lang)[0], main["id"]) if title_of(main, lang)[1] else event_path("it", main["title"], main["id"])
    body = ('<p class="briciole">' + " / ".join(f'<a href="{e(p)}">{e(n)}</a>' for n, p in trail[:-1]) + "</p>\n"
            + f'<article class="scheda{"" if paragraphs else " sola"}">\n<h1{"" if translated else " lang=it"}>{e(full_title(ev, lang))}</h1>\n'
            + (f'<p class="finito">{e(x["again"].format(y=ev["last"].year) if "tradition" in ev["moods"] else w["over"])}</p>\n' if over else "")
            + f'<div class="dati"><h2 class="colpo">{e(x["glance"])}</h2>\n' + "<dl>" + "".join(f"<div><dt>{e(k)}</dt><dd>{v}</dd></div>" for k, v in facts) + "</dl>\n"
            + f'<p class="tasti">{buttons}{way}</p>\n<p class="nota">{e(w["check"])}</p></div>\n'
            + (f'<div class="testo"><h2>{e(x["what"])}</h2>\n<div{"" if text_lang == lang else " lang=it"}>{paragraphs}</div></div>\n' if paragraphs else "")
            + "</article>\n"
            + share_box(ev, lang, path, over) + (f"<h2>{e(more)}</h2>{rows(others, lang, today)}" if others else "") + (f'<h2>{e(w["more_days"])}</h2>{rows(days, lang, today)}' if days else "")
            + '<div class="scelte"><p>' + "".join(f'<a href="{e(p)}">{e(n)}</a>' for n, p in
                                                  [(_ad(x["more_in"].format(x=n), n) if lang == "it" else x["more_in"].format(x=n), p) for n, p in town_link]
                                                  + zone_link + [(x["more_wk"], list_path(lang, WHEN["weekend"][lang]))]) + "</p></div>\n"
            + ("" if over else badge_box(ev, lang, canonical)) + SHARE_JS)
    alternates = {k: event_path(k, title_of(ev, k)[0], ev["id"]) for k in LANGS if title_of(ev, k)[1]}
    old = ev["last"] < today - timedelta(days=KEEP_DAYS) and "tradition" not in ev["moods"]    # feasts come back: their page waits
    where = where_text(ev)
    description = _short(f"{when_text(ev, lang, year=True)}, {where}. {text}", 155)
    dates = day_text(ev["first"], lang, year=True, weekday=False) if ev["first"] == ev["last"] else range_text(ev["first"], ev["last"], lang)
    seo_title = f"{_short(full_title(ev, lang), 70)}: {dates}" + (f", {x['tail']}" if len(full_title(ev, lang)) < 40 else "") + " | Lumi"
    return layout(lang, seo_title, description, path, alternates if translated and not twin else {}, body,
                  [event_data(ev, lang, path, text), crumbs(trail)], "noindex,follow" if old else "",
                  SITE + cover_path(lang, ev["id"], "link", cover_version(ev, lang)), canonical, "article")


def gone_page(lang: str) -> str:
    w = T[lang]
    return layout(lang, f"{w['gone']} | Lumi", w["gone_text"], list_path(lang), {},
                  f'<h1>{e(w["gone"])}</h1><p class="intro">{e(w["gone_text"])}</p><p><a class="tasto" href="{list_path(lang)}">{e(w["all"])}</a></p>', robots="noindex,follow")


# --------------------- sitemap ---------------------

def sitemap(evs: list, today: date) -> str:
    groups = [[("all", None)], [("today", None), ("weekend", None)], [("theme", k) for k in THEMES], [("month", m) for m in months_from(today)],
              [("zone", z) for z in ZONE_PART] + [("area", a) for a in AREAS], [("town", t) for t in sorted({x["town"] for x in evs if x["town"]})]]
    pages = [{k: list_path(k, part_for(kind, v, k)) for k in LANGS} for g in groups for kind, v in g if len(pick(evs, kind, v, today)) >= MIN_INDEX]
    pages += [{k: event_path(k, title_of(x, k)[0], x["id"]) for k in LANGS if title_of(x, k)[1]} for x in evs]
    out = []
    for alt in pages:
        links = "".join(f'<xhtml:link rel="alternate" hreflang="{k}" href="{SITE}{e(p)}"/>' for k, p in alt.items()) if len(alt) > 1 else ""
        out += [f"<url><loc>{SITE}{e(p)}</loc>{links}</url>" for p in alt.values()]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(out) + "\n</urlset>\n")


# --------------------- addresses ---------------------

@router.api_route("/pagine/sitemap.xml", include_in_schema=False, methods=["GET", "HEAD"])
async def seo_sitemap():
    today, evs, _ = await _events()
    return Response(await run_in_threadpool(sitemap, evs, today), media_type="application/xml", headers=CACHE)


@router.api_route("/pagine/{lang}/lista", response_class=HTMLResponse, include_in_schema=False, methods=["GET", "HEAD"])
@router.api_route("/pagine/{lang}/lista/{part}", response_class=HTMLResponse, include_in_schema=False, methods=["GET", "HEAD"])
async def seo_list(lang: str, part: str = ""):
    lang = lang if lang in LANGS else "it"
    today, evs, _ = await _events()
    found = resolve(part.lower(), lang, today)
    if not found:   # /eventi/sagra-del-carciofo-uri: an address easy to say leads to the card of the coming edition
        named = next((x for x in evs if part.lower() in names_of(x)), None) if lang == "it" else None
        if named:
            return RedirectResponse(event_path("it", named["title"], named["id"]), 302, headers=CACHE)
        return HTMLResponse(gone_page(lang), 404, headers=CACHE)
    return HTMLResponse(await run_in_threadpool(list_page, evs, *found, lang, today), headers=CACHE)


async def _find(event_id: str) -> tuple:
    """(today, all the events, this one or None, the card kept in its place when it is a twin)."""
    today, evs, twins = await _events()
    ev = next((x for x in evs if x["id"] == event_id), None)
    if not ev:  # finished, a twin of another card, or left out of the lists
        doc = await db.events.find_one({"id": event_id, "status": "approved"}, _FIELDS)
        ev = tidy(doc) if doc else None
    return today, evs, ev, next((x for x in evs if x["id"] == twins.get(event_id)), None)


@router.api_route("/pagine/{lang}/evento/{name}/{event_id}", response_class=HTMLResponse, include_in_schema=False, methods=["GET", "HEAD"])
async def seo_event(lang: str, name: str, event_id: str):
    lang = lang if lang in LANGS else "it"
    today, evs, ev, twin = await _find(event_id)
    if not ev:
        return HTMLResponse(gone_page(lang), 404, headers=CACHE)
    to = None if twin else moved(ev, evs, lang, today)
    if to:
        return RedirectResponse(to, 301, headers=CACHE)
    return HTMLResponse(await run_in_threadpool(event_page, ev, evs, lang, today, twin), headers=CACHE)


_drawing = asyncio.Lock()          # a picture takes over 100 MB while it is drawn: one at a time


def _draw(*what) -> bytes:
    try:
        return render_cover(*what)
    finally:
        release()


@router.api_route("/pagine/{lang}/copertina/{event_id}/{file}", include_in_schema=False, methods=["GET", "HEAD"])
async def seo_cover(lang: str, event_id: str, file: str):
    kind = file.removesuffix(".jpg")
    ev = (await _find(event_id))[2] if lang in LANGS and kind in FORMATS else None
    if not ev:
        return Response(status_code=404, headers={"Cache-Control": "public, max-age=0, s-maxage=60"})
    spot = COMUNI_POS[ev["town"]][1:3] if ev["town"] else ev["pos"]
    async with _drawing:
        jpg = await run_in_threadpool(_draw, kind, title_of(ev, lang)[0], when_text(ev, lang), where_text(ev), spot)
    return Response(jpg, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400, s-maxage=604800"})
