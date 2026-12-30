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
import logging
import os
import re
import time
from datetime import date, datetime, timedelta
from urllib.parse import urljoin, urlsplit

import httpx
from fastapi import APIRouter, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse

from comuni import COMUNI_POS
from core import db
from event_covers import FORMATS, render_cover
from memory import release
from recap import AREAS, SLUGS, TZ, _CINEMA, _NOT_EVENTS, _UNKNOWN, _dt, _same, comune_of, nice_title, slug
from scraping import is_placeholder_image, is_public_url
from seo_layout import (LANGS, MONTHS, ORG, SITE, T, THEMES, WHEN, app_link, cover_path, crumbs, day_text, e, event_path, home, layout,
                        list_path, slugify)

router = APIRouter()
API_BASE = (os.environ.get("PUBLIC_API_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "https://lumi-backend-w4ic.onrender.com").rstrip("/")
MIN_INDEX = 3      # events needed before a list is offered to the search engines
MAX_ROWS = 150
MONTHS_AHEAD = 6
KEEP_DAYS = 30     # a finished event stays indexable this long
CACHE = {"Cache-Control": "public, max-age=0, s-maxage=900, stale-while-revalidate=86400"}
_FIELDS = {"_id": 0, "id": 1, "start_datetime": 1, "end_datetime": 1, "location_name": 1, "address_complete": 1, "latitude": 1, "longitude": 1,
           "image_url": 1, "mood_ids": 1, "source_name": 1, "source_url": 1, "ticket_link": 1, "price": 1, "created_by": 1,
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
    img = d.get("image_url")
    img = None if is_placeholder_image(img) else img
    if img and img.startswith("/"):
        img = API_BASE + img
    lat, lon = d.get("latitude"), d.get("longitude")
    known = isinstance(lat, (int, float)) and isinstance(lon, (int, float)) and (lat, lon) != _UNKNOWN
    return {
        "id": str(d["id"]), "title": nice_title(title), "titles": {k: nice_title(d.get(f"title_{k}") or "") for k in LANGS},
        "texts": {k: (d.get(f"description_{k}") or "").strip() for k in LANGS},
        "start": start, "end": end, "first": start.date(), "last": last, "no_time": no_time,
        "day": start.date().isoformat(), "time": "" if no_time else start.strftime("%H:%M"),
        "town": comune_of(d), "place": " ".join((d.get("location_name") or "").split()), "address": " ".join((d.get("address_complete") or "").split()),
        "pos": (lat, lon) if known else None, "image": _url(img), "moods": [m.removeprefix("mood-") for m in d.get("mood_ids") or []],
        "price": d.get("price"), "ticket": _url(d.get("ticket_link")), "source": _url(d.get("source_url")), "source_name": d.get("source_name") or "",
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
    sat = today + timedelta(days=(5 - today.weekday()) % 7)
    return (today, today) if today.weekday() == 6 else (sat, sat + timedelta(days=1))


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
    if part.startswith("provincia-") and part[10:] in AREAS:
        return "area", part[10:]
    if part in SLUGS:
        return "town", SLUGS[part]
    return None


def part_for(kind: str, value, lang: str) -> str:
    return {"all": lambda: "", "today": lambda: WHEN["today"][lang], "weekend": lambda: WHEN["weekend"][lang], "theme": lambda: THEMES[value][lang],
            "month": lambda: month_part(lang, *value), "area": lambda: f"provincia-{value}", "town": lambda: slug(value)}[kind]()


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
    if kind == "area":
        return [x for x in evs if x["town"] and COMUNI_POS[x["town"]][0] == value]
    return [x for x in evs if x["town"] == value]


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
    if kind == "today":
        return w["h_today"].format(d=day_text(today, lang)), w["t_today"]
    if kind == "weekend":
        a, b = weekend_of(today)
        d = day_text(b, lang, weekday=False) if a == b else f"{day_text(a, lang, weekday=False)} – {day_text(b, lang, weekday=False)}"
        return w["h_weekend"].format(d=d), w["t_weekend"]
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
        h = w["h_all"]
    return h, h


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
SHARE_JS = '<script src="/condividi.js?v=2" defer></script>'


def row(ev: dict, lang: str, today: date) -> str:
    t, mine = title_of(ev, lang)
    when = T[lang]["until"].format(d=day_text(ev["last"], lang, weekday=False)) if ev["first"] < today else when_text(ev, lang)
    # untranslated events have one page only, the Italian one
    href = event_path(lang if mine else "it", t, ev["id"])
    return (f'<li><a href="{e(href)}"><strong{"" if mine else " lang=it"}>{e(t)}</strong>'
            f'<span><time datetime="{ev["day"]}">{e(when)}</time> · {e(where_text(ev))}</span></a>'
            f'<button class="gira" type="button" data-condividi="riga" data-copiato="{e(T[lang]["copied"])}" aria-label="{e(T[lang]["share"])}: {e(t)}" hidden>{SHARE_ICON}</button></li>')


def rows(evs: list, lang: str, today: date) -> str:
    return '<ul class="righe">' + "".join(row(x, lang, today) for x in evs) + "</ul>"


def _chips(name: str, links: list) -> str:
    return f'<div class="scelte"><h2>{e(name)}</h2><p>' + "".join(f'<a href="{e(p)}">{e(n)}{f" <small>{c}</small>" if c else ""}</a>' for n, p, c in links) + "</p></div>" if links else ""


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
        _chips(w["by_area"], [(area_name(a, lang), list_path(lang, f"provincia-{a}"), c)
                              for a, c in sorted(areas.items(), key=lambda x: -x[1])]),
        _chips(w["by_place"], [(n, list_path(lang, slug(n)), c) for n, c in big]),
    ])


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
    shown = coming[:MAX_ROWS]
    parts, day = [], None
    for x in shown:
        if x["first"] != day:
            if day:
                parts.append("</ul>")
            day = x["first"]
            parts.append(f'<h2 class="giorno">{e(day_text(day, lang, year=day.year != today.year))}</h2><ul class="righe">')
        parts.append(row(x, lang, today))
    if day:
        parts.append("</ul>")
    if len(coming) > MAX_ROWS:
        parts.append(f'<p>{e(w["limit"].format(n=MAX_ROWS))} <a href="{app_link(lang)}">{e(w["open"])}</a></p>')
    if ongoing:
        parts.append(f'<h2 class="giorno">{e(w["ongoing"])}</h2>' + rows(sorted(ongoing, key=lambda x: x["last"])[:MAX_ROWS], lang, today))
    trail = [(w["home"], home(lang)), (w["events"], list_path(lang))] + ([(short, path)] if kind != "all" else [])
    items = {"@context": "https://schema.org", "@type": "CollectionPage", "name": h, "url": SITE + path, "inLanguage": lang, "publisher": {"@id": ORG["@id"]},
             "mainEntity": {"@type": "ItemList", "numberOfItems": len(mine), "itemListElement": [
                 {"@type": "ListItem", "position": i, "name": title_of(x, lang)[0],
                  "url": SITE + event_path(lang if title_of(x, lang)[1] else "it", title_of(x, lang)[0], x["id"])} for i, x in enumerate((coming + ongoing)[:30], 1)]}}
    body = ('<p class="briciole">' + " / ".join(f'<a href="{e(p)}">{e(n)}</a>' for n, p in trail[:-1]) + f'</p>\n<h1>{e(h)}</h1>\n<p class="intro">{e(intro)}</p>\n'
            f'<p class="nota">{e(w["updated"].format(d=day_text(today, lang, year=True, weekday=False)))}</p>\n' + "".join(parts) + explore(evs, lang, today) + SHARE_JS)
    return layout(lang, f"{short} | Lumi", w["d_list"].format(h=short, n=count), path, {k: list_path(k, part_for(kind, value, k)) for k in LANGS}, body,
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
    if ev["image"]:
        out["image"] = [ev["image"]]
    if isinstance(ev["price"], (int, float)) and ev["price"] > 0:
        out["offers"] = {"@type": "Offer", "price": ev["price"], "priceCurrency": "EUR", "url": ev["ticket"] or SITE + path}
    return out


def cover_version(ev: dict, lang: str) -> str:
    """Changes with what the covers say, so that a corrected event gets new pictures."""
    return hashlib.md5(repr(("1", title_of(ev, lang)[0], when_text(ev, lang), where_text(ev), ev["image"], ev["town"])).encode()).hexdigest()[:8]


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


def event_page(ev: dict, evs: list, lang: str, today: date, twin: dict = None) -> str:
    w = T[lang]
    title, translated = title_of(ev, lang)
    path = event_path(lang, title, ev["id"])
    text = ev["texts"][lang] or ev["texts"]["it"]
    text_lang = lang if ev["texts"][lang] else "it"
    # texts found on other sites are only quoted, with the link to read them there
    shown = text if ev["own"] else _short(text, 300)
    paragraphs = "".join(f"<p>{e(p.strip())}</p>" for p in re.split(r"\n+", shown) if p.strip())
    source = ev["source"] or ev["ticket"]
    if not ev["own"] and source and len(shown) < len(" ".join(text.split())):
        paragraphs += f'<p><a href="{e(source)}" rel="noopener">{e(w["more"])}</a></p>'
    town = ev["town"]
    facts = [(w["when"], e(when_text(ev, lang, year=True))),
             (w["where"], e(where_text(ev)) + (f"<br>{e(ev['address'])}" if ev["address"] and "da verificare" not in ev["address"] and ev["address"] not in (town, ev["place"], where_text(ev)) else ""))]
    if isinstance(ev["price"], (int, float)) and ev["price"] > 0:
        facts.append((w["price"], f"{ev['price']:g} €"))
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
    if ev["pos"]:
        buttons += f'<a class="tasto chiaro" href="https://www.openstreetmap.org/?mlat={ev["pos"][0]}&amp;mlon={ev["pos"][1]}#map=16/{ev["pos"][0]}/{ev["pos"][1]}" rel="noopener">{e(w["map"])}</a>'
    others = [x for x in evs if x["id"] != ev["id"] and x["town"] == town][:6] if town else []
    ids = {x["id"] for x in others} | {ev["id"]}
    days = [x for x in evs if x["id"] not in ids and abs((x["first"] - ev["first"]).days) <= 2][:6]
    town_link = [(town, list_path(lang, slug(town)))] if town else []
    trail = [(w["home"], home(lang)), (w["events"], list_path(lang))] + town_link + [(title, path)]
    more = w["more_place"].format(x=town) if town else ""
    more = _ad(more, town) if lang == "it" and town else more
    body = ('<p class="briciole">' + " / ".join(f'<a href="{e(p)}">{e(n)}</a>' for n, p in trail[:-1]) + "</p>\n"
            + f'<article class="scheda">\n<div><h1{"" if translated else " lang=it"}>{e(title)}</h1>\n'
            + (f'<p class="finito">{e(w["over"])}</p>\n' if over else "")
            + "<dl>" + "".join(f"<div><dt>{e(k)}</dt><dd>{v}</dd></div>" for k, v in facts) + "</dl>\n"
            + f'<div{"" if text_lang == lang else " lang=it"}>{paragraphs}</div>\n<p class="tasti">{buttons}</p>\n<p class="nota">{e(w["check"])}</p></div>\n'
            + (f'<img src="{e(ev["image"])}" alt="{e(title)}" referrerpolicy="no-referrer" onerror="this.remove()">\n' if ev["image"] else "") + "</article>\n"
            + share_box(ev, lang, path, over) + (f"<h2>{e(more)}</h2>{rows(others, lang, today)}" if others else "") + (f'<h2>{e(w["more_days"])}</h2>{rows(days, lang, today)}' if days else "") + SHARE_JS)
    alternates = {k: event_path(k, title_of(ev, k)[0], ev["id"]) for k in LANGS if title_of(ev, k)[1]}
    main = twin or ev
    canonical = event_path(lang, title_of(main, lang)[0], main["id"]) if title_of(main, lang)[1] else event_path("it", main["title"], main["id"])
    old = ev["last"] < today - timedelta(days=KEEP_DAYS)
    where = where_text(ev)
    description = _short(f"{when_text(ev, lang, year=True)}, {where}. {text}", 155)
    seo_title = _short(title, 60) + (f", {town}" if town and town.lower() not in title.lower() else "") + f" – {day_text(ev['first'], lang, year=True, weekday=False)} | Lumi"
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
              [("area", a) for a in AREAS], [("town", t) for t in sorted({x["town"] for x in evs if x["town"]})]]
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
    if not found:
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
    return HTMLResponse(await run_in_threadpool(event_page, ev, evs, lang, today, twin), headers=CACHE)


async def _photo(url: str):
    """The poster of an event, or None. Every hop is checked: addresses come from other sites."""
    try:
        async with httpx.AsyncClient(timeout=8) as cx:
            for _ in range(4):
                if not await run_in_threadpool(is_public_url, url):
                    return None
                async with cx.stream("GET", url, headers={"User-Agent": "Mozilla/5.0 (compatible; LUMI/1.0)"}) as r:
                    if r.is_redirect:
                        url = urljoin(url, r.headers.get("location", ""))
                        continue
                    if r.status_code != 200:
                        return None
                    data = b""
                    async for part in r.aiter_bytes():
                        data += part
                        if len(data) > 12_000_000:
                            return None
                    return data
    except Exception as x:
        logging.getLogger(__name__).info(f"poster not read: {x}")
    return None


_covers = asyncio.Semaphore(2)     # a poster can be 12 MB: at most two are kept while they wait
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
    async with _covers:
        photo = await _photo(ev["image"]) if ev["image"] else None
        spot = COMUNI_POS[ev["town"]][1:3] if ev["town"] else ev["pos"]
        async with _drawing:
            jpg = await run_in_threadpool(_draw, kind, title_of(ev, lang)[0], when_text(ev, lang), where_text(ev), photo, spot)
    # without a poster that should be there, try again soon
    keep = "public, max-age=86400, s-maxage=604800" if photo or not ev["image"] else "public, max-age=300, s-maxage=600"
    return Response(jpg, media_type="image/jpeg", headers={"Cache-Control": keep})
