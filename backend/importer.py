"""Automatic event importer: scheduled scraping of Sardinian event sites (JSON-LD, iCal, AI listing, Google CSE)."""
import os
import asyncio
import hashlib
import re
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from typing import Optional
from core import db, log, AI_ENABLED, GOOGLE_API_KEY, GOOGLE_CX, haversine_km
from scraping import _ai_extract_events, _build_pending_event, _geocode, _fetch_url_meta, _fetch_url_text, _clean_image_url, _find_duplicate, _image_catalog, is_public_url, was_deleted
from translate import translate_event_bg
from llm import BACKGROUND
from structured import (all_jsonld_events, find_ics_links, find_feed_links, fetch_tribe_events,
                        fetch_text, feed_item_links, trim_for_ai)

# --------------------- Automatic site event importer ---------------------


# Offices' notices that share the page with the real events; "Pasca de Nadale" is already in manual_events, day by day
_NUORO_SKIP = r"avvis|band[oi]\b|selezion|mobilit|gara d|manifestazione di interesse|borsa di studio|patentino|consiglio comunale|pasca de na"

IMPORT_SOURCES = [
    {
        "name": "Sardegna Turismo", "mode": "links", "url": "https://www.sardegnaturismo.it/it/eventi",
        "base": "https://www.sardegnaturismo.it",
        "link_re": r'href="(/it/eventi/[a-z0-9\-]+)"', "region_hint": "Sardegna",
        "page_param": "page", "max_pages": 8,  # whole regional calendar, not only the first 12
    },
    {
        "name": "Turismo Sassari", "mode": "links", "url": "https://www.turismosassari.it/calendario-eventi",
        "base": "https://www.turismosassari.it",
        # exhibitions, theatre and street shows have one more level: /evento-culturale/arte-di-strada/<slug>
        "link_re": r'href="((?:https://www\.turismosassari\.it)?/calendario-eventi(?:/[a-z0-9\-]+){2,3})"', "region_hint": "Sassari",
        # the page shows one week at a time (Monday-Sunday): read the next ones too, so Monday's events don't arrive late.
        # Every date has its own page, with JSON-LD (no AI)
        "week_param": "date", "weeks": 3, "max_new": 200, "daily_pages": True, "skip_past": True,
        "every_hours": 12, "always_on": True, "fallback": (40.7259, 8.5557),
        # "Corso Vittorio Emanuele, Sassari" was found in Nulvi (Sassari is also the province): farther results are dropped
        "max_km": 10, "default_address": "Sassari",
        "places": {"corso vittorio emanuele": (40.7276, 8.5583), "teatro civico": (40.7276, 8.5583),
                   "biblioteca francescana": (40.727, 8.552), "madonna del rosario": (40.7263, 8.5615),
                   "quod": (40.7256, 8.5631), "argentiera": (40.7393, 8.1490)},
    },
    {
        "name": "Spettacoli Sardegna", "mode": "links", "url": "https://www.spettacolisardegna.it/eventi/",
        "base": "https://www.spettacolisardegna.it",
        "link_re": r'href="(https?://[^"]*spettacolisardegna\.it/(?:events|evento)/[a-z0-9\-]+)/?"', "region_hint": "Sardegna",
    },
    {
        "name": "Sagritaly Sardegna", "mode": "links", "url": "https://sagritaly.com/regioni-sagre/sardegna/",
        "base": "https://sagritaly.com",
        "link_re": r'href="(https?://[^"]*sagritaly\.com/territorio/eventi-e-sagre/[a-z0-9\-]+)/?"', "region_hint": "Sardegna",
    },
    {
        "name": "Il Tacco di Bacco (San Pantaleo)", "mode": "links", "url": "https://iltaccodibacco.it/san-pantaleo-di-olbia/",
        "base": "https://iltaccodibacco.it",
        "link_re": r'href="(https?://iltaccodibacco\.it/sardegna/eventi/(?:[0-9]{4}-[0-9]{2}-[0-9]{2}/[a-z0-9\-]+|[0-9]+\.html))/?"', "region_hint": "San Pantaleo, Olbia",
    },
    {
        # MAN - Museo d'arte provincia di Nuoro: mostre (/event/...) e appuntamenti (/AAAA/MM/GG/...)
        "name": "Museo MAN Nuoro", "mode": "links", "url": "https://www.museoman.it/",
        "base": "https://www.museoman.it",
        "link_re": r'href="(https?://(?:www\.)?museoman\.it/(?:event/[a-z0-9\-]+|20[0-9]{2}/[0-9]{2}/[0-9]{2}/[a-z0-9\-]+))/?"', "region_hint": "Nuoro",
    },
    {
        # Museo Nivola (Orani): mostre ed eventi, pagine /mostra-evento/<slug>/ con date e anno
        "name": "Museo Nivola Orani", "mode": "links", "url": "https://museonivola.it/",
        "base": "https://museonivola.it",
        "link_re": r'href="(https?://(?:www\.)?museonivola\.it/mostra-evento/[a-z0-9\-]+)/?"', "region_hint": "Orani, Nuoro",
    },
    {
        # Il Tacco di Bacco, agenda di tutta la Sardegna (home: in evidenza e prossimi giorni)
        "name": "Il Tacco di Bacco Sardegna", "mode": "links", "url": "https://iltaccodibacco.it/sardegna/",
        "base": "https://iltaccodibacco.it",
        "link_re": r'href="(https?://iltaccodibacco\.it/sardegna/eventi/(?:[0-9]{4}-[0-9]{2}-[0-9]{2}/[a-z0-9\-]+|[0-9]+\.html))/?"', "region_hint": "Sardegna",
    },
    {
        # Arte.it, calendario mostre della provincia di Nuoro (MAN, musei, gallerie)
        "name": "Arte.it Nuoro", "mode": "links", "url": "https://www.arte.it/calendario-arte/nuoro",
        "base": "https://www.arte.it",
        "link_re": r'href="((?:https://www\.arte\.it)?/calendario-arte/nuoro/[a-z0-9\-]+-[0-9]+)"', "region_hint": "Nuoro",
    },
    {
        # Sardegna Cultura (portale della Regione): pagine /articolo/... con data, ora e luogo; fuori bandi, fiere e incontri fuori dall'isola
        "name": "Sardegna Cultura", "mode": "links", "url": "https://www.sardegnacultura.it/eventi-e-news",
        "base": "https://www.sardegnacultura.it",
        "link_re": r'href="((?:https://www\.sardegnacultura\.it)?/articolo/(?![^"]*(?:avviso|bando|pnrr|tulis|fiera-|paestum|andalas|digitale|legge-|riconoscimento))[a-z0-9\-]+)"',
        "region_hint": "Cagliari", "every_hours": 48, "skip_past": True, "add_mood": "mood-culture",
    },
    # Listing pages parsed directly with AI (multi-event extraction, origin page saved as source)
    {"name": "Porto San Paolo Turismo", "mode": "ai_listing", "url": "https://www.portosanpaoloturismo360.it/news/", "region_hint": "Porto San Paolo, Olbia"},
    {"name": "Cagliari Turismo", "mode": "ai_listing", "url": "https://cagliariturismo.comune.cagliari.it/index.php/it/events", "region_hint": "Cagliari"},
    # Natale a Cagliari (programma del Comune, 1 dic - 6 gen): un'unica pagina con tutti gli
    # appuntamenti in testo, senza link ne' dati strutturati -> AI, una lettura al giorno
    {"name": "Natale a Cagliari", "mode": "ai_listing", "url": "https://www.nataleacagliari.it/calendario/", "region_hint": "Cagliari", "every_hours": 24, "from_today": True},
    # Hello Olbia - Natale (28 nov - 6 gen) e Capodanno a Molo Brin: pagine con il programma in
    # testo/tabella, senza link ai singoli eventi -> AI, una lettura al giorno
    {"name": "Olbia Citta del Natale", "mode": "ai_listing", "url": "https://www.helloolbia.com/natale/", "region_hint": "Olbia", "every_hours": 24},
    {"name": "Capodanno Olbiese", "mode": "ai_listing", "url": "https://www.helloolbia.com/capodanno-olbiese/", "region_hint": "Olbia", "every_hours": 24},
    # Comune di Arzachena: comunicato del Capodanno 2027 (Pinguini Tattici Nucleari, stadio Biagio Pirina)
    # + pagina eventi del Comune (aggiornata di rado -> ogni 3 giorni)
    {"name": "Capodanno Arzachena", "mode": "ai_listing", "url": "https://www.comune.arzachena.ss.it/novita/comunicato-stampa/i-pinguini-tattici-nucleari-grandi-protagonisti-del-concerto-di-capodanno-2027-ad-arzachena", "region_hint": "Arzachena", "every_hours": 24},
    {"name": "Comune di Arzachena", "mode": "ai_listing", "url": "https://www.comune.arzachena.ss.it/vivere-il-comune/eventi", "region_hint": "Arzachena", "every_hours": 72},
    # Salude & Trigu - calendario dal vivo del sito (export iCal "Iscriviti al calendario").
    # (il vecchio file .ics ospitato su Emergent è stato tolto il 16/12/2026)
    {"name": "Salude & Trigu (live)", "mode": "ical", "ics_url": "https://saludetrigu.it/tutti-gli-eventi/?ical=1", "region_hint": "Sardegna"},
    # "Nuoro App" (web.nuoroapp.it) tolta il 16/12/2026: è un'app JavaScript, il server legge una pagina vuota.
    # Nuoro ora arriva da Museo MAN Nuoro e Arte.it Nuoro.
    {"name": "Oristano Info", "mode": "ai_listing", "url": "https://www.oristanoinfo.it/", "region_hint": "Oristano"},
    # CeDAC: circuito teatrale regionale (stagioni in ~20 comuni). Le date in pagina non hanno l'anno:
    # si leggono solo i prossimi spettacoli in home, una volta al giorno.
    {"name": "CeDAC Sardegna (teatro)", "mode": "ai_listing", "url": "https://www.cedacsardegna.it/", "region_hint": "Sardegna", "every_hours": 24},
    # Musei del Nuorese senza elenco con link fissi: lettura AI ogni 3 giorni (solo se la pagina cambia)
    {"name": "Spazio Ilisso Nuoro", "mode": "ai_listing", "url": "https://spazioilisso.it/", "region_hint": "Nuoro", "every_hours": 72},
    {"name": "Stazione dell'Arte Ulassai", "mode": "ai_listing", "url": "https://www.stazionedellarte.it/", "region_hint": "Ulassai, Nuoro", "every_hours": 72},
    {"name": "Fondazione Pula Cultura", "mode": "ai_listing", "url": "https://www.fondazionepulacultura.it", "region_hint": "Pula, Cagliari"},
    {"name": "Ecomuseo Seulo", "mode": "ai_listing", "url": "https://www.ecomuseoseulo.it/", "region_hint": "Seulo, Nuoro"},
    {"name": "Orientare Biglietti", "mode": "ai_listing", "url": "https://ticket.orientare.it/biglietti/", "region_hint": "Sardegna"},
    # ── New sources (Jun 2026) ──
    {"name": "Florinas in Giallo", "mode": "ai_listing", "url": "https://florinasingiallo.com/", "region_hint": "Florinas, Sassari"},
    # Municipal events page: updated rarely (monthly programmes) -> checked every 3 days, AI only if changed
    {"name": "Comune di Castelsardo", "mode": "ai_listing", "url": "https://www.comune.castelsardo.ss.it/it/vivere/eventi", "region_hint": "Castelsardo", "every_hours": 72},
    # Hello Olbia (official tourism portal): event pages linked from the home page, without dates
    # in the listing -> each event page is read once (JSON-LD if present, otherwise AI once)
    {
        "name": "Hello Olbia", "mode": "links", "url": "https://www.helloolbia.com/",
        "base": "https://www.helloolbia.com",
        "link_re": r'href="(https://www\.helloolbia\.com/(?!wp-|en/|de/|fr/|es/|contatt|privacy|cookie|chi-siamo|feed|category|tag/|info-utili|mobilita|meteo|spiagge|luoghi|cucina|esperienze|matrimoni|portorotondo|sanpantaleo|mappa|aeroporto|porto-isola|iscriviti|newsletter|sagre-feste-olbia|natale|capodanno)[a-z0-9_\-]+/?)"',
        "region_hint": "Olbia",
    },
    {"name": "Comune di Ozieri", "mode": "ai_listing", "url": "https://comune.ozieri.ss.it/eventi", "region_hint": "Ozieri", "every_hours": 72},
    {"name": "Comune di Ittiri", "mode": "ai_listing", "url": "https://www.comune.ittiri.ss.it/it/events", "region_hint": "Ittiri", "every_hours": 72},
    {"name": "Comune di Sorso", "mode": "ai_listing", "url": "https://www.comune.sorso.ss.it/", "region_hint": "Sorso", "every_hours": 72},
    {"name": "Comune di Nuoro", "mode": "ai_listing", "url": "https://www.comune.nuoro.it/it/vivere/eventi", "region_hint": "Nuoro", "every_hours": 72, "skip_re": _NUORO_SKIP},
    # ISRE: the Eventi and Mostre pages have no dates, the appointments are in the News
    {"name": "ISRE Nuoro", "mode": "ai_listing", "url": "https://www.isresardegna.org/category/news/", "region_hint": "Nuoro", "every_hours": 72, "skip_re": _NUORO_SKIP},
    {"name": "Comune di Bosa", "mode": "ai_listing", "url": "https://www.comune.bosa.or.it/", "region_hint": "Bosa", "every_hours": 72},
    # WordPress "The Events Calendar": read through its API, no AI (structured.fetch_tribe_events)
    {"name": "Alghero Turismo", "mode": "ai_listing", "url": "https://algheroturismo.eu/eventi-alghero/", "region_hint": "Alghero", "every_hours": 24},
    {"name": "Cinema Miramare Alghero", "mode": "ai_listing", "url": "https://cinemamiramarealghero.it/", "region_hint": "Alghero", "force_mood": "mood-cinema"},
    {"name": "NuoroApp Cinema Multiplex", "mode": "ai_listing", "url": "https://web.nuoroapp.it/eventi-nuoro-2/c/0/i/61753844/cinema-nuoro-multiplex-programmazione-settimanale-2023", "region_hint": "Nuoro", "force_mood": "mood-cinema"},
    {"name": "Cityplex Moderno (Cinema)", "mode": "ai_listing", "url": "https://cityplexmoderno.it/", "region_hint": "Sassari", "force_mood": "mood-cinema"},
    {"name": "Organica Museo", "mode": "ai_listing", "url": "https://www.organicamuseo.it/", "region_hint": "Sardegna"},
    {"name": "Musica sulle Bocche", "mode": "ai_listing", "url": "https://www.musicasullebocche.it/calendario-eventi/", "region_hint": "Santa Teresa Gallura", "force_mood": "mood-tradition"},
    {"name": "Eventi Sardegna (Google Sheet)", "mode": "gsheet", "url": "https://docs.google.com/spreadsheets/d/1Q-K9WSnAqLYpbT0rZRpXAK6ppsqWnxmEaIXkSxHW-LQ/edit?gid=1320240910#gid=1320240910", "region_hint": "Sardegna"},
    {"name": "Eventi Sardegna (Drive)", "mode": "gdrive", "url": "https://drive.google.com/file/d/19EQbSENIM2k9GuaxKMMFn5sxzGd162zW/view", "region_hint": "Sardegna"},
]

# BoxOffice Sardegna (ticketing) — 4 category listing pages, shared detail-link pattern
_BOXOFFICE_LINK_RE = r'href="(/it/[a-z0-9\-]+\?occurrence=[0-9]+&(?:amp;)?event=[0-9]+)"'
for _cat in ["concerto", "teatro", "danza", "festival"]:
    IMPORT_SOURCES.append({
        "name": f"BoxOffice Sardegna ({_cat})", "mode": "links",
        "url": f"https://boxofficesardegna.it/it/{_cat}",
        "base": "https://boxofficesardegna.it",
        "link_re": _BOXOFFICE_LINK_RE, "region_hint": "Sardegna",
    })

MAX_PER_SOURCE = 12
MAX_NEW_LINKS = 30      # new event pages read per "links" source per run
MAX_AI_EVENTS = 60      # events kept from one AI read of a listing page (no extra AI cost)
IMPORT_INTERVAL_HOURS = 6
_import_state = {"running": False, "last_run": None, "last_result": None}

_BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
}


async def _http_get(url: str) -> str:
    """Download a page. Second attempt with a longer timeout and a simpler client identity:
    some sites (e.g. cinema sites) refuse fast or browser-mimicking automated requests."""
    import httpx
    if not is_public_url(url):
        return ""
    attempts = [(_BROWSER_HEADERS, 12.0), ({"User-Agent": "Mozilla/5.0 (compatible; LUMI/1.0)",
                                            "Accept-Language": "it-IT,it;q=0.9"}, 25.0)]
    for i, (headers, timeout) in enumerate(attempts):
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as h:
                r = await h.get(url)
            if r.status_code == 200:
                body = r.text
                # reject only obvious anti-bot challenge pages (short body mentioning captcha)
                if len(body) < 2500 and "captcha" in body.lower():
                    log.warning(f"http_get {url}: captcha page")
                    return ""
                return body
            log.warning(f"http_get {url}: HTTP {r.status_code} (attempt {i + 1})")
        except Exception as e:
            log.warning(f"http_get {url}: {type(e).__name__} {str(e)[:80]} (attempt {i + 1})")
    return ""


def _parse_event_jsonld(html: str) -> Optional[dict]:
    import json
    blocks = re.findall(r'<script[^>]+application/ld\+json[^>]*>([\s\S]*?)</script>', html, re.I)
    for b in blocks:
        try:
            data = json.loads(b.strip())
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        expanded = []
        for it in items:
            expanded.append(it)
            if isinstance(it, dict) and isinstance(it.get("@graph"), list):
                expanded.extend(it["@graph"])
        for it in expanded:
            if not isinstance(it, dict):
                continue
            typ = it.get("@type")
            if typ == "Event" or (isinstance(typ, list) and "Event" in typ):
                return it
    return None


def _guess_moods(text: str) -> list:
    t = (text or "").lower()
    moods = []
    # Cinema (film screenings) — dedicated category, checked FIRST
    if any(k in t for k in ["cinema", "film", "proiezione", "pellicola", "multisala", "multiplex", "cineteatro", "rassegna cinematografica", "cortometraggio", "the space", "cityplex", "miramare"]):
        moods.append("mood-cinema")
    # Tradition & culture: concerts, theatre, dance, exhibitions, festivals
    if any(k in t for k in ["concerto", "concert", "teatro", "theatre", "theater", "danza", "dance", "balletto", "mostra", "museo", "cultura", "tradizion", "storia", "arte", "festival", "rassegna", "folklor", "processione", "sfilata", "archeolog", "libro", "poesia", "classica", "lirica", "opera", "jazz", "coro", "spettacolo", "notte bianca", "notte dei", "falò", "sagra"]):
        moods.append("mood-tradition")
    # Food & wine
    if any(k in t for k in ["sagra", "degustazion", "enogastro", "vino", "wine", "cibo", " food", "gastronom", "cucina", "cena", "pranzo", "birra", "beer", "street food", "cantina", "olio", "formaggio", "dolci", "sapori", "vernaccia"]):
        moods.append("mood-food")
    # Wild & active
    if any(k in t for k in ["trekking", "escursion", "kayak", "canoa", "naturalist", "spiaggia", "bici", "ciclo", " sport", "cammin", "passeggiat", "outdoor", " vela", "diving", "snorkel", "arrampic", "sentiero", " gita", "grotta", "immersion"]):
        moods.append("mood-wild")
    # Nightlife: only explicit party / club terms
    if any(k in t for k in ["dj set", "discoteca", "after party", "clubbing", "serata danzante", "silent disco", "aperitivo in musica", "beach party"]):
        moods.append("mood-nightlife")
    # dedupe preserving order
    seen = []
    for m in moods:
        if m not in seen:
            seen.append(m)
    return seen[:2] or ["mood-tradition"]


def _clean_html_text(s: str) -> str:
    import html as _h
    s = re.sub(r"<[^>]+>", " ", str(s or ""))
    s = _h.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def _ld_image(ld: dict) -> Optional[str]:
    img = ld.get("image")
    if isinstance(img, list) and img:
        img = img[0]
    if isinstance(img, str):
        return img
    if isinstance(img, dict):
        return img.get("url")
    return None


def _ld_price(ld: dict):
    offers = ld.get("offers")
    if isinstance(offers, list) and offers:
        offers = offers[0]
    if isinstance(offers, dict):
        p = offers.get("price")
        try:
            pv = float(str(p).replace(",", "."))
            return (pv <= 0, pv if pv > 0 else None)  # (is_free, price)
        except Exception:
            return (True, None)
    return (True, None)



# --------------------- AI saving: caches and per-source frequency ---------------------
# Events read from the configured sites are published right away (AUTO_APPROVE_IMPORTS=0 sends
# them to Moderazione instead). Google web-search results always stay in Moderazione.
IMPORT_STATUS = "approved" if os.environ.get("AUTO_APPROVE_IMPORTS", "1") == "1" else "pending"

SCHEDULER_TICK_HOURS = 1          # the scheduler wakes up every hour and runs only the sources that are due
DEFAULT_EVERY_HOURS = 24          # most listing pages: once a day
SLOW_EVERY_HOURS = 168            # museums, permanent collections, unproductive sources: once a week
EMPTY_RUNS_BEFORE_SLOWDOWN = 6    # a source that brings 0 new events 6 times in a row is read weekly
SEEN_URL_DAYS = 14                # an event page already processed is not re-read for 14 days
SAME_PAGE_MAX_DAYS = 3            # an unchanged page is skipped, but re-checked at least every 3 days

_SLOW_HINTS = ("muse", "organica", "ecomuseo")


def source_every_hours(src: dict, state: Optional[dict] = None) -> int:
    if state and state.get("consecutive_empty", 0) >= EMPTY_RUNS_BEFORE_SLOWDOWN and not src.get("always_on"):
        return SLOW_EVERY_HOURS
    if src.get("every_hours"):
        return int(src["every_hours"])
    if src.get("mode") == "ical":
        return 24                 # once a day is enough (Chiara, Dec 2026)
    if src.get("mode") in ("gsheet", "gdrive"):
        return 24
    if src.get("force_mood") == "mood-cinema":
        return 24                 # cinema programmes change daily
    if any(h in (src.get("name", "") + src.get("url", "")).lower() for h in _SLOW_HINTS):
        return SLOW_EVERY_HOURS
    return DEFAULT_EVERY_HOURS


async def _source_due(src: dict, now: datetime) -> bool:
    st = await db.import_source_state.find_one({"name": src["name"]}, {"_id": 0}) or {}
    last = st.get("last_run_at")
    if not last:
        return True
    try:
        last_dt = datetime.fromisoformat(last)
    except ValueError:
        return True
    return now - last_dt >= timedelta(hours=source_every_hours(src, st) - 0.25)


async def _record_source_run(name: str, created: int, now: datetime, channel: Optional[str] = None):
    st = await db.import_source_state.find_one({"name": name}, {"_id": 0}) or {}
    empty = 0 if created > 0 else st.get("consecutive_empty", 0) + 1
    await db.import_source_state.update_one(
        {"name": name},
        {"$set": {"name": name, "last_run_at": now.isoformat(), "consecutive_empty": empty,
                  "last_created": created, "channel": channel}},
        upsert=True)


def _find_links(src: dict, html: str) -> list:
    """Event links on a listing page. Absolute links to the same site are made relative first,
    so a link_re written for "/it/eventi/..." also matches "https://site/it/eventi/..."."""
    import re as _re
    html = html or ""
    found = _re.findall(src["link_re"], html, _re.I)
    base = (src.get("base") or "").rstrip("/")
    if base:
        rel = html
        alt = base.replace("https://www.", "https://") if "://www." in base else base.replace("https://", "https://www.")
        for b in (base, alt):
            rel = rel.replace(f'href="{b}/', 'href="/').replace(f"href='{b}/", "href='/")
        if rel != html:
            found += _re.findall(src["link_re"], rel, _re.I)
    # patterns written for absolute links still match the original page; keep order, no repeats
    return list(dict.fromkeys(found))


async def debug_links_source(name: str, limit: int = 4) -> dict:
    """Diagnostics for one "links" source: links found on the listing, how many are new,
    and what happened importing the first few new ones (real import)."""
    src = next((x for x in IMPORT_SOURCES if x["name"].lower() == name.lower()), None)
    if not src or src.get("mode") != "links":
        return {"error": "source not found or not a links source"}
    listing = await _http_get(src["url"])
    if not listing:
        return {"name": src["name"], "listing": "unreachable"}
    links = []
    found = _find_links(src, listing)
    if src.get("week_param"):
        found = list(dict.fromkeys(await _listing_weeks(src) + found))
    for l in found:
        full = (l if l.startswith("http") else src["base"] + l).split("#")[0].rstrip("/")
        if full.rstrip("/") not in (src["url"].rstrip("/"), src["base"].rstrip("/")) and full not in links:
            links.append(full)
    fresh = [u for u in links if (await _refresh_if_stale(u)) or not await _url_recently_seen(u)]
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    from llm import BACKGROUND
    BACKGROUND.set(True)  # same model/lane as the automatic import
    tried = []
    for u in fresh[:limit]:
        LAST_SKIP.pop(u, None)
        eid = await _import_one(u, src, moods, None)
        if eid or not (LAST_SKIP.get(u) or {}).get("transient"):
            await _mark_url_seen(u)
        tried.append({"url": u, "created": bool(eid), **(LAST_SKIP.get(u) or {})})
    return {"name": src["name"], "listing_chars": len(listing), "links_found": len(links),
            "new_links": len(fresh), "tried": tried}


async def _refresh_if_stale(url: str) -> bool:
    """A page still listed by its source whose event no longer shows in the app (start passed
    and no end date, or end passed) is read again. Typical case: long exhibitions/festivals
    imported without an end date, which disappeared the day after import."""
    ev = await db.events.find_one({"source_url": url, "source": "site_import"}, {"_id": 0, "id": 1, "start_datetime": 1, "end_datetime": 1})
    if not ev:
        return False
    now = datetime.now(timezone.utc)
    try:
        start = datetime.fromisoformat(ev["start_datetime"])
        end = datetime.fromisoformat(ev["end_datetime"]) if ev.get("end_datetime") else None
    except Exception:
        return False
    stale = (end is not None and end < now) or (end is None and start < now - timedelta(hours=12))
    if not stale:
        return False
    await db.events.delete_one({"id": ev["id"]})
    await db.import_seen.delete_one({"url": url})
    return True


async def reset_seen_once():
    """One-off cleanup: pages marked "seen" whose import failed were never retried.
    Forget them (pages that became events stay skipped via events.source_url)."""
    flag = await db.app_flags.find_one({"key": "seen_reset_v1"})
    if flag:
        return
    r = await db.import_seen.delete_many({})
    await db.import_page_cache.delete_many({})
    await db.app_flags.insert_one({"key": "seen_reset_v1", "at": datetime.now(timezone.utc).isoformat(), "removed": r.deleted_count})
    log.info(f"reset_seen_once: forgot {r.deleted_count} seen pages")


async def _url_recently_seen(url: str) -> bool:
    """True if this event page was already imported or processed in the last SEEN_URL_DAYS."""
    if await db.events.find_one({"source_url": url}, {"_id": 1}):
        return True
    seen = await db.import_seen.find_one({"url": url}, {"_id": 0, "at": 1})
    if seen:
        try:
            return datetime.now(timezone.utc) - datetime.fromisoformat(seen["at"]) < timedelta(days=SEEN_URL_DAYS)
        except Exception:
            return False
    return False


async def _mark_url_seen(url: str):
    await db.import_seen.update_one({"url": url}, {"$set": {"url": url, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)


def _text_hash(text: str) -> str:
    # ignore whitespace differences so trivial changes do not trigger a new AI read
    return hashlib.sha256(re.sub(r"\s+", " ", text or "").strip().encode("utf-8")).hexdigest()


async def _page_unchanged(key: str, h: str) -> bool:
    c = await db.import_page_cache.find_one({"key": key}, {"_id": 0})
    if not c or c.get("hash") != h:
        return False
    try:
        return datetime.now(timezone.utc) - datetime.fromisoformat(c["at"]) < timedelta(days=SAME_PAGE_MAX_DAYS)
    except Exception:
        return False


async def _remember_page(key: str, h: str):
    await db.import_page_cache.update_one({"key": key}, {"$set": {"key": key, "hash": h, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)


# why the last _import_one(url) did not create an event; transient=True means "try again later"
LAST_SKIP: dict = {}


def _skip(url: str, reason: str, transient: bool = False):
    LAST_SKIP[url] = {"reason": reason, "transient": transient}
    if len(LAST_SKIP) > 2000:
        LAST_SKIP.clear()
    return None


# Words that don't identify an event in Turismo Sassari's titles
_COMMON_WORDS = set("""alla alle allo agli anche come con dal dalla dalle degli dei del dell della delle dello due gli nel nella nelle per
    sotto sulla sulle tra una uno the and
    luci natale natalizio natalizi capodanno feste festa dicembre gennaio
    2026 2027 edizione inaugurazione mostra mostre laboratorio laboratori concerto concerti spettacolo spettacoli teatro musica
    biglietti disponibili sold out evento eventi festival rassegna tributo presentazione libro incontro conferenza visita guidata live film
    piazza piazzale largo via corso palazzo chiesa biblioteca museo centro sala sassari sardegna""".split())
MAX_DATES_PER_TITLE = 2


def _key_words(title: str) -> set:
    return {w for w in re.findall(r"\w+", (title or "").lower()) if len(w) > 2 and w not in _COMMON_WORDS}


def _same_name(a: str, b: str) -> bool:
    """Same event with another title: "Laboratorio Lego - Sotto le Luci di Natale" is our "Laboratori LEGO in piazza Fiume"."""
    x, y = _key_words(a), _key_words(b)
    if not x or not y:
        return _clean_html_text(a).lower() == _clean_html_text(b).lower()
    return len(x & y) / min(len(x), len(y)) >= 0.5


async def _daily_twin(title: str, start: datetime) -> Optional[str]:
    """For sites with one page per date (Turismo Sassari). "same day": an event with this name is already in the app
    and that day falls within its dates (hidden ones count too). "later": MAX_DATES_PER_TITLE coming dates of this
    title are already there, e.g. an exhibition repeated every day."""
    rome = ZoneInfo("Europe/Rome")

    def day(v):
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return (d.replace(tzinfo=rome) if d.tzinfo is None else d.astimezone(rome)).date()
    mine, today, coming = day(start.isoformat()), datetime.now(rome).date(), 0
    for c in await db.events.find({}, {"_id": 0, "title_it": 1, "start_datetime": 1, "end_datetime": 1, "latitude": 1, "longitude": 1}).to_list(5000):
        if not _same_name(title, c.get("title_it")):
            continue
        try:
            if haversine_km(c["latitude"], c["longitude"], 40.7259, 8.5557) > 45:
                continue  # another town (45 km takes in the Argentiera; some of our cards are placed in Alghero by mistake)
            first = day(c["start_datetime"])
            last = day(c["end_datetime"]) if c.get("end_datetime") else first
        except (KeyError, TypeError, ValueError):
            continue
        if first <= mine <= last:
            return "same day"
        if last >= today and _clean_html_text(title).lower() == _clean_html_text(c["title_it"]).lower():
            coming += 1
    return "later" if coming >= MAX_DATES_PER_TITLE else None


async def _listing_weeks(src: dict) -> list:
    """Links of the coming weeks, for calendars that show one week per page (?date=YYYY-MM-DD)."""
    links = []
    today = datetime.now(ZoneInfo("Europe/Rome")).date()
    for w in range(int(src.get("weeks", 1))):
        page = await _http_get(f"{src['url']}?{src['week_param']}={today + timedelta(days=7 * w)}")
        links += [l for l in _find_links(src, page or "") if l not in links]
    return links


async def _import_one(url: str, src: dict, moods: list, admin_id: Optional[str],
                      html: Optional[str] = None, ld: Optional[dict] = None,
                      allow_ai: bool = True) -> Optional[str]:
    """Build & insert an event from a detail page. Returns event id or None.
    - ld: an already-parsed schema.org Event (from a listing page, calendar API...): no download, no AI
    - allow_ai=False: only structured data is used (no AI fallback), e.g. for RSS items"""
    if ld is None:
        if html is None:
            html = await _http_get(url)
        if not html:
            return _skip(url, "page not reachable", transient=True)
        ld = _parse_event_jsonld(html)
    html = html or ""
    now = datetime.now(timezone.utc)
    if not ld and not allow_ai:
        return _skip(url, "no structured data")

    title = desc = ""
    start_dt = None
    end_dt = None
    image = None
    lat = lon = None
    addr = ""
    loc_name = ""
    is_free = True
    price = None

    # og:image fallback
    import re as _re
    ogm = _re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html, _re.I)
    og_image = ogm.group(1) if ogm else None

    if ld:
        title = _clean_html_text(ld.get("name", ""))
        desc = _clean_html_text(ld.get("description", ""))
        image = _ld_image(ld) or og_image
        for key, target in (("startDate", "start"), ("endDate", "end")):
            v = ld.get(key)
            if v:
                try:
                    dt = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
                    if target == "start":
                        start_dt = dt
                    else:
                        end_dt = dt
                except Exception:
                    pass
        loc = ld.get("location")
        if isinstance(loc, list) and loc:
            loc = loc[0]
        if isinstance(loc, dict):
            loc_name = _clean_html_text(loc.get("name", ""))
            geo = loc.get("geo") or {}
            if isinstance(geo, dict):
                try:
                    lat = float(geo.get("latitude"))
                    lon = float(geo.get("longitude"))
                except Exception:
                    lat = lon = None
            a = loc.get("address")
            if isinstance(a, dict):
                addr = ", ".join([str(a.get(k)) for k in ["streetAddress", "addressLocality", "addressRegion"] if a.get(k)])
            elif isinstance(a, str):
                addr = _clean_html_text(a)
        is_free, price = _ld_price(ld)
        moods_ids = _guess_moods(f"{title} {desc}")
    else:
        # no structured data: use AI extraction on visible text + og:image
        text = _clean_html_text(_re.sub(r"<(script|style)[\s\S]*?</\1>", " ", html))[:6000]
        if len(text) < 60:
            return _skip(url, "page almost empty")
        text = f"{text}\n\nURL: {url}"
        try:
            parsed_list = await _ai_extract_events(text, moods, multiple=False)
        except Exception as e:
            return _skip(url, f"AI error: {str(e)[:80]}", transient=True)
        if not parsed_list:
            # empty answer is usually the AI being busy/over quota, not "no event": retry later
            return _skip(url, "AI gave no answer", transient=True)
        p = parsed_list[0]
        if not p or not p.get("start_datetime"):
            # no date -> not an event (tourist info: transport, places, beaches, activities...)
            return _skip(url, "no date found (not an event)")
        title = (p.get("title_it") or "").strip()
        desc = (p.get("description_it") or "").strip()
        image = _clean_image_url(p.get("image_url")) or _clean_image_url(og_image)
        loc_name = p.get("location_name") or p.get("location_query") or ""
        sd = p.get("start_datetime")
        if sd:
            try:
                start_dt = datetime.fromisoformat(str(sd).replace("Z", "+00:00"))
            except Exception:
                start_dt = None
        ed = p.get("end_datetime")
        if ed:
            try:
                end_dt = datetime.fromisoformat(str(ed).replace("Z", "+00:00"))
            except Exception:
                end_dt = None
        is_free = bool(p.get("is_free", True))
        pr = p.get("price")
        price = float(pr) if pr and not is_free else None
        valid = {m["id"] for m in moods}
        moods_ids = [x for x in (p.get("mood_ids") or []) if x in valid][:2] or _guess_moods(f"{title} {desc}")

    if not title or len(title) < 3:
        return _skip(url, "no title")
    # source may force a specific category (e.g. cinema listing pages)
    if src.get("force_mood"):
        moods_ids = [src["force_mood"]]
    if src.get("add_mood") and src["add_mood"] not in moods_ids:
        moods_ids = [src["add_mood"], *moods_ids][:3]
    # normalize any timezone-naive parsed datetimes to Europe/Rome (avoids naive/aware compare errors)
    if start_dt is not None and start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=ZoneInfo("Europe/Rome"))
    if end_dt is not None and end_dt.tzinfo is None:
        end_dt = end_dt.replace(tzinfo=ZoneInfo("Europe/Rome"))
    if end_dt is not None and start_dt is not None and end_dt <= start_dt:
        end_dt = None  # "until midnight" written as 00:00 of the same day
    # skip only if we KNOW the event already ended
    if end_dt is not None and end_dt < now - timedelta(hours=6):
        return _skip(url, "event already ended")
    # sites that keep the pages of past events: no end date and already started = it is over
    if src.get("skip_past") and start_dt is not None and end_dt is None and start_dt < now - timedelta(hours=6):
        return _skip(url, "event already past")
    if src.get("skip_past") and end_dt is not None and end_dt < now:
        return _skip(url, "event already ended")
    # Turismo Sassari's price field says 0 also when the cost is only written in the text
    if src.get("daily_pages") and is_free and re.search(r"a pagamento|€\s*[1-9]|[1-9][0-9,.]*\s*(€|euro\b)", desc, re.I):
        is_free = False
    if src.get("daily_pages") and start_dt is not None:
        twin = await _daily_twin(title, start_dt)
        if twin:
            # "later": enough dates of this event are already in the app, this one is tried again when they are over
            return _skip(url, f"already in the app ({twin})", transient=twin == "later")
    # ongoing / long-running events (exhibitions, festivals) may have a past start date:
    # clamp to now so they still surface in the discovery feed
    real_start = start_dt
    if start_dt is None:
        start_dt = now + timedelta(days=1)
    elif start_dt < now:
        start_dt = now + timedelta(hours=1)

    # geocode if coordinates missing
    if lat is None:
        known = next((c for k, c in (src.get("places") or {}).items() if k in loc_name.lower()), None)
        if known:
            lat, lon = known
            addr = addr or src.get("default_address", "")
    if lat is None:
        query = ", ".join([x for x in [loc_name or addr, src.get("region_hint", ""), "Sardegna"] if x])
        geo = await _geocode(query)
        await asyncio.sleep(1.0)  # respect Nominatim rate limit
        if geo and src.get("max_km") and haversine_km(geo["lat"], geo["lon"], *src["fallback"]) > src["max_km"]:
            geo = None
        if geo:
            lat, lon = geo["lat"], geo["lon"]
            addr = addr or geo["display_name"]
        else:
            lat, lon = src.get("fallback") or (40.5580, 8.3180)  # Sardinia fallback
            addr = addr or src.get("default_address", "")

    if is_excluded(title, src["name"]):
        return _skip(url, "removed by hand")
    if await was_deleted(title, real_start or start_dt, end_dt, lat, lon, url=url):
        return _skip(url, "deleted in the app")
    # daily_pages: already checked above, day by day (this check also matches the same title on past days)
    dup = None if src.get("daily_pages") else await _find_duplicate(title, start_dt.isoformat(), lat, lon)
    if dup:
        return _skip(url, "duplicate of an event already in the app")

    eid = str(uuid.uuid4())
    doc = {
        "id": eid,
        "title_it": title, "title_en": None, "title_de": None, "title_fr": None, "title_es": None,
        "description_it": desc, "description_en": None, "description_de": None, "description_fr": None, "description_es": None,
        "start_datetime": start_dt.isoformat(),
        "end_datetime": end_dt.isoformat() if end_dt else None,
        "latitude": lat, "longitude": lon,
        "location_name": loc_name or src["name"], "address_complete": addr,
        "is_free": is_free, "price": price,
        "ticket_link": url, "image_url": (__import__("urllib.parse").parse.urljoin(url, image) if image and not str(image).startswith("http") else image),
        "mood_ids": moods_ids, "time_preset": None,
        "status": IMPORT_STATUS, "source": "site_import",
        "source_name": src["name"], "source_url": url,
        "created_by": admin_id, "created_at": now.isoformat(),
    }
    await db.events.insert_one(dict(doc))
    asyncio.create_task(translate_event_bg(eid, title, desc))
    return eid


def _ical_unescape(s: str) -> str:
    return (s or "").replace("\\n", " ").replace("\\N", " ").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\").strip()


async def _import_ical(src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Fetch an .ics (iCal) feed by URL and import its VEVENTs as approved events."""
    txt = await _http_get(src["ics_url"])
    if not txt:
        return 0
    return await _import_ical_text(txt, src, moods, admin_id)


async def _import_ical_text(txt: str, src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Parse raw .ics (iCal) text and import VEVENTs as approved events."""
    import re as _re
    if not txt:
        return 0
    # unfold folded lines (continuation lines start with space or tab)
    txt = txt.replace("\r\n", "\n").replace("\n ", "").replace("\n\t", "")
    blocks = _re.findall(r"BEGIN:VEVENT([\s\S]*?)END:VEVENT", txt)
    now = datetime.now(timezone.utc)
    tz_rome = ZoneInfo("Europe/Rome")
    created = 0

    def field(block: str, name: str) -> str:
        m = _re.search(rf"^{name}(?:;[^:\n]*)?:(.*)$", block, _re.M)
        return m.group(1).strip() if m else ""

    def parse_dt(raw: str):
        if not raw:
            return None
        raw = raw.strip()
        try:
            if raw.endswith("Z"):
                return datetime.strptime(raw, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            if "T" in raw:
                return datetime.strptime(raw, "%Y%m%dT%H%M%S").replace(tzinfo=tz_rome)
            return datetime.strptime(raw, "%Y%m%d").replace(tzinfo=tz_rome)
        except Exception:
            return None

    for block in blocks[:60]:
        title = _ical_unescape(field(block, "SUMMARY"))
        if not title or len(title) < 3:
            continue
        desc_raw = _ical_unescape(field(block, "DESCRIPTION"))
        location = _ical_unescape(field(block, "LOCATION"))
        url = field(block, "URL")
        start_dt = parse_dt(field(block, "DTSTART"))
        end_dt = parse_dt(field(block, "DTEND"))

        # extract location from description if missing (format "📍 Place")
        if not location and desc_raw:
            m = _re.search(r"📍\s*([^\n]+)", desc_raw)
            if m:
                location = m.group(1).strip()
        # clean description of emoji lines for a nicer text
        desc = _re.sub(r"[📅📍🕒🎟️]", "", desc_raw).strip()

        if end_dt is not None and end_dt < now - timedelta(hours=6):
            continue
        real_start = start_dt
        if start_dt is None:
            start_dt = now + timedelta(days=1)
        elif start_dt < now:
            start_dt = now + timedelta(hours=1)

        query = ", ".join([x for x in [location, src["region_hint"], "Sardegna"] if x])
        geo = await _geocode(query)
        await asyncio.sleep(1.0)
        if geo:
            lat, lon = geo["lat"], geo["lon"]
            addr = geo["display_name"]
        else:
            lat, lon, addr = 40.5580, 8.3180, location

        dup = await _find_duplicate(title, start_dt.isoformat(), lat, lon)
        if dup:
            continue

        eid = str(uuid.uuid4())
        doc = {
            "id": eid,
            "title_it": title, "title_en": None, "title_de": None, "title_fr": None, "title_es": None,
            "description_it": desc, "description_en": None, "description_de": None, "description_fr": None, "description_es": None,
            "start_datetime": start_dt.isoformat(),
            "end_datetime": end_dt.isoformat() if end_dt else None,
            "latitude": lat, "longitude": lon,
            "location_name": location or src["name"], "address_complete": addr,
            "is_free": True, "price": None,
            "ticket_link": url or None, "image_url": None,
            "mood_ids": _guess_moods(f"{title} {desc}"), "time_preset": None,
            "status": IMPORT_STATUS, "source": "site_import",
            "source_name": src["name"], "source_url": url or src.get("ics_url"),
            "created_by": admin_id, "created_at": now.isoformat(),
        }
        if is_excluded(title, src["name"]):
            continue
        if await was_deleted(title, real_start or start_dt, end_dt, lat, lon):
            continue
        await db.events.insert_one(dict(doc))
        asyncio.create_task(translate_event_bg(eid, title, desc))
        created += 1
    return created


GOOGLE_QUERIES = [
    "eventi Sardegna",
    "concerti Sardegna",
    "sagre e feste Sardegna",
    "festival Sardegna",
    "eventi Cagliari",
    "eventi Sassari",
    "eventi Olbia",
    "eventi Alghero",
]
GOOGLE_MAX_PAGES_PER_QUERY = 3   # result links to open per query
GOOGLE_MAX_EVENTS_PER_PAGE = 4   # events to extract per page


async def _google_search(q: str, num: int = 5) -> list:
    """Query the Google Custom Search JSON API. Returns [{title,link,snippet}].
    No-ops (returns []) when GOOGLE_API_KEY / GOOGLE_CX are not configured."""
    if not (GOOGLE_API_KEY and GOOGLE_CX):
        return []
    import httpx
    params = {
        "q": q, "cx": GOOGLE_CX, "key": GOOGLE_API_KEY,
        "num": max(1, min(10, num)), "start": 1,
        "dateRestrict": "m3", "gl": "it", "hl": "it", "lr": "lang_it", "safe": "active",
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as h:
            r = await h.get("https://www.googleapis.com/customsearch/v1", params=params)
        if r.status_code != 200:
            log.warning(f"google search {r.status_code} for '{q}'")
            return []
        body = r.json()
        if "error" in body:
            log.warning(f"google search error for '{q}'")
            return []
        return [
            {"title": it.get("title"), "link": it.get("link"), "snippet": it.get("snippet")}
            for it in body.get("items", []) if it.get("link")
        ]
    except Exception as e:
        log.warning(f"google search exception '{q}': {e}")
        return []


async def _import_google(moods: list, admin_id: Optional[str]) -> int:
    """Discover Sardinia events via Google, AI-extract them, store as PENDING
    with the origin page saved as source. Skips gracefully without API keys."""
    if not (GOOGLE_API_KEY and GOOGLE_CX and AI_ENABLED):
        log.info("Google import skipped: missing GOOGLE_API_KEY/GOOGLE_CX or LLM key")
        return 0
    from urllib.parse import urlparse
    created = 0
    seen_urls: set = set()
    for q in GOOGLE_QUERIES:
        results = await _google_search(q, num=5)
        for item in results[:GOOGLE_MAX_PAGES_PER_QUERY]:
            url = item.get("link")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            # skip pages we already imported before
            if await db.events.find_one({"source_url": url}, {"_id": 1}):
                continue
            meta = await _fetch_url_meta(url)
            text = meta.get("text") or item.get("snippet") or ""
            if not text or len(text) < 40:
                continue
            try:
                parsed_list = await _ai_extract_events(text + "\n\nURL: " + url, moods, multiple=True)
            except Exception as e:
                log.warning(f"google AI extract {url}: {e}")
                continue
            domain = urlparse(url).netloc.replace("www.", "")
            for parsed in parsed_list[:GOOGLE_MAX_EVENTS_PER_PAGE]:
                try:
                    if not parsed.get("title_it"):
                        continue
                    doc = await _build_pending_event(parsed, moods, admin_id, meta.get("image"), skip_deleted=True)
                    if not doc:
                        continue
                    await db.events.update_one(
                        {"id": doc["id"]},
                        {"$set": {"status": IMPORT_STATUS, "source": "google_import", "source_name": f"Google · {domain}", "source_url": url}},
                    )
                    asyncio.create_task(translate_event_bg(doc["id"], doc["title_it"], doc.get("description_it", "")))
                    created += 1
                except Exception as e:
                    log.warning(f"google build event: {e}")
    log.info(f"Google import created {created} events ({IMPORT_STATUS})")
    return created


_IT_MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
              "agosto", "settembre", "ottobre", "novembre", "dicembre"]


def _cut_from_today(text: str) -> str:
    """Long day-by-day programmes (e.g. Natale a Cagliari): start the text at today's date
    (or the next date found within 10 days), so the AI reads upcoming events, not past ones."""
    low = text.lower()
    today = datetime.now(timezone.utc).date()
    for d in range(0, 11):
        day = today + timedelta(days=d)
        m = re.search(rf"\b0?{day.day}\s+{_IT_MONTHS[day.month - 1]}\b", low)
        if m:
            return text[max(0, m.start() - 80):]
    return text


async def _ai_store_from_text(text: str, src: dict, moods: list, admin_id: Optional[str], fallback_image: Optional[str] = None, images: Optional[list] = None) -> int:
    """Extract multiple events from raw text with AI and store them as APPROVED.
    Origin page saved as source; honours src['force_mood'] when set.
    `images` (list of {url, alt}) lets the AI assign a per-event image from the source site."""
    if not AI_ENABLED:
        return 0
    text = (text or "").strip()
    if len(text) < 60:
        return 0
    url = src.get("url", "")
    src_url = src.get("source_url") or url
    page_key = f"{src.get('name', '')}|{src_url}"
    page_hash = _text_hash(text)
    if await _page_unchanged(page_key, page_hash):
        log.info(f"import: {src.get('name')} unchanged, AI skipped")
        return 0
    if src.get("from_today"):
        text = _cut_from_today(text)
    catalog = _image_catalog(images)
    valid_imgs = {i["url"] for i in (images or [])}
    try:
        parsed_list = await _ai_extract_events(
            trim_for_ai(text, 6000) + f"\n\nRegione: {src.get('region_hint', 'Sardegna')}\nURL: {url}" + catalog,
            moods, multiple=True,
        )
    except Exception as e:
        log.warning(f"ai store extract {url}: {e}")
        raise  # caller marks the run as "ai error" so it is retried, not counted as empty
    await _remember_page(page_key, page_hash)  # only after a successful AI read
    created = 0
    for parsed in (parsed_list or [])[:src.get("max_events", MAX_AI_EVENTS)]:
        try:
            title = (parsed.get("title_it") or "").strip()
            if not title or not parsed.get("start_datetime"):
                continue  # no date -> tourist info, not an event
            if src.get("skip_re") and re.search(src["skip_re"], title, re.I):
                continue
            if await db.events.find_one({"source_url": src_url, "title_it": title}, {"_id": 1}):
                continue
            if await _same_event_exists(title, parsed.get("start_datetime")):
                continue
            # keep AI-chosen image only if it is a real image URL from this page
            img = _clean_image_url(parsed.get("image_url"))
            if img and valid_imgs and img not in valid_imgs:
                img = None
            parsed["image_url"] = img
            doc = await _build_pending_event(parsed, moods, admin_id, fallback_image, skip_deleted=True)
            if not doc:
                continue
            upd = {"status": IMPORT_STATUS, "source": "site_import",
                   "source_name": src["name"], "source_url": src_url}
            if src.get("force_mood"):
                upd["mood_ids"] = [src["force_mood"]]
            await db.events.update_one({"id": doc["id"]}, {"$set": upd})
            asyncio.create_task(translate_event_bg(doc["id"], doc["title_it"], doc.get("description_it", "")))
            created += 1
        except Exception as e:
            log.warning(f"ai store build {url}: {e}")
    return created


# Sources removed on 2026-12-14 to save AI (see git history to restore):
#  - NuoroApp Teatro/Mostre/Musica/Cinema/Convegni/Feste: same site as "Nuoro App" (kept, with NuoroApp Cinema Multiplex)
#  - Musei Sardegna, Cinema Teatro Olbia, The Space Quartucciu: block the server ("unreachable")
#    (Cityplex Moderno re-added with the slower second download attempt)

# Seasonal sources added from the app: paused out of season (skipped, not deleted).
# Remove a name from this set to read it again (e.g. Autunno in Barbagia in September).
PAUSED_SOURCES = {"autunno in barbagia", "sardegna turismo autunno in barbagia"}

# Summer sources: not read from November to March (they publish nothing in winter).
WINTER_PAUSED = {"il tacco di bacco (san pantaleo)", "musica sulle bocche"}


def is_paused(name: str, when: Optional[datetime] = None) -> bool:
    n = (name or "").strip().lower()
    if n in PAUSED_SOURCES:
        return True
    m = (when or datetime.now(timezone.utc)).month
    return n in WINTER_PAUSED and m in (11, 12, 1, 2, 3)

# which channel each source used in its last run (shown in /api/health/sources)
LAST_CHANNEL: dict = {}


async def _store_ld_list(lds: list, page_url: str, src: dict, moods: list, admin_id: Optional[str]) -> int:
    created = 0
    for ld in lds[:MAX_PER_SOURCE * 2]:
        ev_url = ld.get("url") if isinstance(ld.get("url"), str) and ld.get("url", "").startswith("http") else page_url
        key = ev_url if ev_url != page_url else f"{page_url}#{ld.get('name')}|{ld.get('startDate')}"
        if await _url_recently_seen(key):
            continue
        await _mark_url_seen(key)
        try:
            if await _import_one(ev_url, src, moods, admin_id, ld=ld):
                created += 1
        except Exception as e:
            log.warning(f"structured store {src['name']}: {e}")
    return created


async def _import_listing_ai(src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Import a listing page. Machine-readable data is tried first (no AI cost):
    WordPress events API -> iCal link -> schema.org JSON-LD -> RSS items with JSON-LD.
    Only when none of these exists the page text goes to the AI (trimmed to the date lines)."""
    name, url = src["name"], src["url"]
    html = await _http_get(url)
    if html:
        tribe = await fetch_tribe_events(url, html)
        if tribe:
            LAST_CHANNEL[name] = "tribe"
            return await _store_ld_list(tribe, url, src, moods, admin_id)
        for ics in find_ics_links(html, url):
            txt = await fetch_text(ics)
            if "BEGIN:VEVENT" in txt:
                LAST_CHANNEL[name] = "ics"
                return await _import_ical_text(txt, {**src, "ics_url": ics}, moods, admin_id)
        lds = all_jsonld_events(html)
        if lds:
            LAST_CHANNEL[name] = "jsonld"
            return await _store_ld_list(lds, url, src, moods, admin_id)
        for feed in find_feed_links(html, url):
            items = feed_item_links(await fetch_text(feed))
            if not items:
                continue
            created, any_structured = 0, False
            for link in items:
                if await _url_recently_seen(link):
                    any_structured = True  # already handled in an earlier run
                    continue
                page = await _http_get(link)
                if page and _parse_event_jsonld(page):
                    any_structured = True
                    await _mark_url_seen(link)
                    if await _import_one(link, src, moods, admin_id, html=page, allow_ai=False):
                        created += 1
            if any_structured:
                LAST_CHANNEL[name] = "rss"
                return created
    if not AI_ENABLED:
        LAST_CHANNEL[name] = "none"
        return 0
    LAST_CHANNEL[name] = "ai"
    meta = await _fetch_url_meta(url, max_chars=60000)
    return await _ai_store_from_text(meta.get("text") or "", src, moods, admin_id, meta.get("image"), meta.get("images"))


async def _import_gsheet(src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Read a public Google Sheet as CSV and AI-extract events from its rows."""
    import httpx
    m = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", src["url"])
    if not m:
        return 0
    sid = m.group(1)
    gid_m = re.search(r"[#&?]gid=(\d+)", src["url"])
    gid = gid_m.group(1) if gid_m else "0"
    csv_url = f"https://docs.google.com/spreadsheets/d/{sid}/export?format=csv&gid={gid}"
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as h:
            r = await h.get(csv_url, headers={"User-Agent": "Mozilla/5.0 (compatible; LUMI/1.0)"})
            if r.status_code != 200:
                return 0
            text = r.text
    except Exception as e:
        log.warning(f"gsheet {src['url']}: {e}")
        return 0
    return await _ai_store_from_text(text, {**src, "source_url": src["url"]}, moods, admin_id)


async def _import_gdrive(src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Download a public Google Drive file; AI-extract if it is text/CSV."""
    import httpx
    m = re.search(r"/file/d/([a-zA-Z0-9-_]+)", src["url"]) or re.search(r"[?&]id=([a-zA-Z0-9-_]+)", src["url"])
    if not m:
        return 0
    fid = m.group(1)
    dl = f"https://drive.google.com/uc?export=download&id={fid}"
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as h:
            r = await h.get(dl, headers={"User-Agent": "Mozilla/5.0 (compatible; LUMI/1.0)"})
            if r.status_code != 200:
                return 0
            ct = (r.headers.get("content-type") or "").lower()
            if not any(x in ct for x in ["text", "csv", "json", "html"]):
                return 0  # binary (pdf/xlsx) not reliably parseable as text
            text = r.text
    except Exception as e:
        log.warning(f"gdrive {src['url']}: {e}")
        return 0
    return await _ai_store_from_text(text, {**src, "source_url": src["url"]}, moods, admin_id)


class _NotDue(Exception):
    pass


async def run_site_import(due_only: bool = False) -> dict:
    """Run the importer. due_only=True (scheduler): only sources whose interval has elapsed.
    Manual runs read every source, but unchanged pages and known events still skip the AI."""
    if _import_state["running"]:
        return {"skipped": "already running"}
    _import_state["running"] = True
    BACKGROUND.set(True)  # cheaper model + background lane for every AI call of this run
    import re as _re
    now = datetime.now(timezone.utc)
    admin = await db.users.find_one({"email": "admin@lumi.app"})
    admin_id = admin["id"] if admin else None
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    custom_sources = await db.import_sources.find({}, {"_id": 0}).to_list(200)
    all_sources = IMPORT_SOURCES + [
        {"name": c["name"], "mode": "ai_listing", "url": c["url"], "region_hint": c.get("region_hint", "Sardegna")}
        for c in custom_sources
    ]
    per_source = {}
    total = 0
    try:
        skipped_not_due = 0
        for src in all_sources:
            created = 0
            if is_paused(src["name"], now):
                continue
            if due_only and not await _source_due(src, now):
                skipped_not_due += 1
                continue
            if src.get("mode") == "ical":
                try:
                    created = await _import_ical(src, moods, admin_id)
                    per_source[src["name"]] = {"created": created, "mode": "ical"}
                except Exception as e:
                    log.warning(f"ical import {src['name']}: {e}")
                    per_source[src["name"]] = {"created": 0, "note": "ical error"}
                total += created
                continue
            if src.get("mode") == "ai_listing":
                try:
                    created = await _import_listing_ai(src, moods, admin_id)
                    per_source[src["name"]] = {"created": created, "mode": "ai_listing",
                                               "channel": LAST_CHANNEL.get(src["name"], "ai")}
                except Exception as e:
                    log.warning(f"ai_listing import {src['name']}: {e}")
                    per_source[src["name"]] = {"created": 0, "note": "ai error"}
                total += created
                continue
            if src.get("mode") in ("gsheet", "gdrive"):
                try:
                    if src["mode"] == "gsheet":
                        created = await _import_gsheet(src, moods, admin_id)
                    else:
                        created = await _import_gdrive(src, moods, admin_id)
                    per_source[src["name"]] = {"created": created, "mode": src["mode"]}
                except Exception as e:
                    log.warning(f"{src['mode']} import {src['name']}: {e}")
                    per_source[src["name"]] = {"created": 0, "note": f"{src['mode']} error"}
                total += created
                continue
            listing = await _http_get(src["url"])
            if not listing:
                per_source[src["name"]] = {"created": 0, "note": "unreachable"}
                continue
            raw_links = _find_links(src, listing)
            if src.get("week_param"):
                raw_links = list(dict.fromkeys(await _listing_weeks(src) + raw_links))
            # paginated listings ("Mostra altro"): follow ?page=1,2,... until a page adds no new links
            if src.get("page_param"):
                for pn in range(1, int(src.get("max_pages", 6))):
                    sep = "&" if "?" in src["url"] else "?"
                    more = await _http_get(f"{src['url']}{sep}{src['page_param']}={pn}")
                    new_links = [l for l in _find_links(src, more or "") if l not in raw_links]
                    if not new_links:
                        break
                    raw_links.extend(new_links)
            urls = []
            seen = set()
            for l in raw_links:
                full = l if l.startswith("http") else (src["base"] + l)
                full = full.replace("&amp;", "&").split("#")[0].rstrip("/")
                # skip the listing/base itself
                if full.rstrip("/") == src["url"].rstrip("/") or full.rstrip("/") == src["base"].rstrip("/"):
                    continue
                if full not in seen:
                    seen.add(full)
                    urls.append(full)
            # take the NEW links first: before, only the first 12 links of the page were ever
            # considered, and once seen the source brought 0 events every day (e.g. Turismo Sassari
            # lists ~120 events a week)
            fresh = []
            for u in urls:
                if await _refresh_if_stale(u) or not await _url_recently_seen(u):
                    fresh.append(u)
                if len(fresh) >= int(src.get("max_new", MAX_NEW_LINKS)):
                    break
            for u in fresh:
                try:
                    LAST_SKIP.pop(u, None)
                    eid = await _import_one(u, src, moods, admin_id)
                    if eid:
                        created += 1
                    # remember the page unless it failed for a temporary reason (AI busy, site down):
                    # before, failed pages were skipped for 14 days and whole sources stayed empty
                    if eid or not (LAST_SKIP.get(u) or {}).get("transient"):
                        await _mark_url_seen(u)
                except Exception as e:
                    log.warning(f"import_one {u}: {e}")
            per_source[src["name"]] = {"created": created, "found": len(urls), "channel": "links"}
            total += created
        # Google Custom Search discovery (imported as PENDING; gated on API keys), once a day
        try:
            g_src = {"name": "Google", "mode": "google", "every_hours": 24}
            if due_only and not await _source_due(g_src, now):
                raise _NotDue()
            g_created = await _import_google(moods, admin_id)
            if GOOGLE_API_KEY and GOOGLE_CX:
                per_source["Google"] = {"created": g_created, "mode": "google"}
            total += g_created
        except _NotDue:
            pass
        except Exception as e:
            log.warning(f"google import: {e}")
        for name, info in per_source.items():
            if "error" in str(info.get("note", "")):
                continue  # AI/quota error: not a real "empty" run, retry at the next tick
            await _record_source_run(name, int(info.get("created", 0) or 0), now, info.get("channel") or info.get("mode"))
        result = {"total": total, "per_source": per_source, "at": now.isoformat(),
                  "skipped_not_due": skipped_not_due}
        await db.import_runs.insert_one({"id": str(uuid.uuid4()), **result})
        _import_state["last_run"] = now.isoformat()
        _import_state["last_result"] = result
        log.info(f"Site import done: {result}")
        return result
    finally:
        _import_state["running"] = False


async def _import_scheduler():
    await asyncio.sleep(60)  # let startup + seeding settle
    while True:
        try:
            # wakes up hourly; each source has its own interval (see source_every_hours)
            await run_site_import(due_only=True)
            await tag_new_year_events()
            await tag_kids_events()
            await remove_excluded_events()
            await tag_culture_events()
        except Exception as e:
            log.warning(f"import scheduler error: {e}")
        await asyncio.sleep(SCHEDULER_TICK_HOURS * 3600)



KIDS_RX = (r"bambin|\bbimb[ie]\b|\bkids?\b|per famiglie|in famiglia|tutta la famiglia|famiglie con|"
           r"per i (pi[uù] )?piccoli|burattin|marionett|\bfiab[ae]\b|letture animate|ludoteca|infanzia|"
           r"teatro ragazzi|per ragazzi|babbo natale|befana|giocoleria|truccabimbi|gonfiabil")


# Events removed by hand that the importers must not bring back: (source name contains, title regex).
EXCLUDED_EVENTS = [
    # CagliariToday / SassariToday: private newspapers, no posters; their events are replaced by official sources
    ("cagliaritoday", r"."),
    ("sassaritoday", r"."),
    # the Aurea Natur exhibition, already in manual_events.py as "Pre-impressionisti francesi e maestri sardi"
    ("turismo sassari", r"paesaggi dell.ottocento"),
    # ticket listings that repeat New Year's Eve concerts already in the app from official sources
    ("spettacoli sardegna", r"^\s*(zucchero|bresh|alfa)\s*$"),
    # Carbonia, Christmas 2026: every date of the programme has its own card (manual_events.py), these pages repeat them
    # ("tutti gli eventi", New Year's Eve and Riccardo Fogli came in again and again, as events lasting until 6 January)
    ("carbonia turismo", r"^nataleinsieme 26|^riccardo fogli in concerto|^il natale a carbonia continua|^capodanno 2027 a carbonia|i colpevoli"),
    ("sardegna turismo", r"^\s*natale a carbonia\s*$"),
    ("sagritaly", r"^mercatini di natale carbonia"),
    # not confirmed by the town, see manual_events.py
    ("sardegna turismo", r"gassmann.*carbonia|carbonia.*gassmann"),
]


def is_excluded(title: str, source_name: str) -> bool:
    t, s = (title or "").lower(), (source_name or "").lower()
    return any(src in s and re.search(rx, t) for src, rx in EXCLUDED_EVENTS)


async def remove_excluded_events() -> int:
    n = 0
    for src, rx in EXCLUDED_EVENTS:
        r = await db.events.delete_many({"source_name": {"$regex": src, "$options": "i"}, "title_it": {"$regex": rx, "$options": "i"}})
        n += r.deleted_count
    return n


async def tag_kids_events() -> int:
    """Add the "Kids" category (mood-kids) to events for children and families, keeping the others."""
    try:
        rx = {"$regex": KIDS_RX, "$options": "i"}
        q = {"mood_ids": {"$ne": "mood-kids"}, "$or": [{"title_it": rx}, {"description_it": rx}]}
        res = await db.events.update_many(q, {"$addToSet": {"mood_ids": "mood-kids"}})
        if res.modified_count:
            log.info(f"tag_kids_events: {res.modified_count} events tagged Kids")
        return res.modified_count
    except Exception as e:
        log.warning(f"tag_kids_events: {e}")
        return 0


# "Cultura & Storia": exhibitions, museums, books, archaeology, talks, guided tours, historical re-enactments
CULTURE_TITLE_RX = (r"\bmostr[ae]\b(?! mercato)|\bmuse[oi]\b|\blibr[oi]\b|letterari|letteratura|\bpoe(sia|sie|ti|ta|try)\b|archeolog|nuragh|nuragic|"
                    r"domus de janas|conferenza|convegno|\bpresentazione\b|bibliotec|visit[ae] guidat|rievocazione|mediev|medioevo|"
                    r"deledda|gramsci|lingua sarda|patrimonio|storia del(la|l'|lo)? ")
CULTURE_TEXT_RX = (r"presentazione del (libro|volume|romanzo|nuovo libro)|presenta il (suo )?(libro|romanzo)|mostra (fotografica|d'arte|personale|collettiva)|"
                   r"visit[ae] guidat[ae]|rievocazione storica|sito archeologico|parco archeologico")


async def tag_culture_events() -> int:
    """Add the "Cultura & Storia" category (mood-culture), keeping the others. Cinema screenings stay out."""
    try:
        title = {"$regex": CULTURE_TITLE_RX, "$options": "i"}
        # matched by a word in the text, but they are a reggae night and a food tasting
        wrong = ["manual-inna-one-vibe-orti-2026", "manual-aperitivi-rurali-olzai-2026"]
        await db.events.update_many({"id": {"$in": wrong}}, {"$pull": {"mood_ids": "mood-culture"}})
        q = {"id": {"$nin": wrong}, "mood_ids": {"$nin": ["mood-culture", "mood-cinema"]}, "$or": [
            {"title_it": title},
            {"description_it": {"$regex": CULTURE_TEXT_RX, "$options": "i"}},
            {"location_name": {"$regex": r"\bmuse[oi]\b|bibliotec|pinacoteca", "$options": "i"}},
            {"source_name": "Sardegna Cultura"},
        ]}
        res = await db.events.update_many(q, {"$addToSet": {"mood_ids": "mood-culture"}})
        if res.modified_count:
            log.info(f"tag_culture_events: {res.modified_count} events tagged Cultura")
        return res.modified_count
    except Exception as e:
        log.warning(f"tag_culture_events: {e}")
        return 0


async def tag_new_year_events() -> int:
    """Add the "Capodanno" category (mood-newyear) to New Year's Eve events, keeping their other
    categories: titles that talk about it, or events on the night of 31 Dec -> 1 Jan."""
    try:
        year = datetime.now(timezone.utc).year
        years = [year - 1, year] if datetime.now(timezone.utc).month == 1 else [year]
        title_rx = {"$regex": r"capodanno|san silvestro|veglione|ultimo dell.anno|fine anno|new year|silvester|nochevieja|r[ée]veillon|countdown", "$options": "i"}
        night = [{"start_datetime": {"$gte": f"{y}-12-31T15:00", "$lt": f"{y + 1}-01-01T08:00"}} for y in years]
        window = [{"start_datetime": {"$gte": f"{y}-12-29", "$lt": f"{y + 1}-01-02"}} for y in years]
        q = {"mood_ids": {"$ne": "mood-newyear"}, "$or": [
            {"title_it": title_rx},
            *night,
            {"$and": [{"$or": window}, {"description_it": {"$regex": r"capodanno|san silvestro|veglione", "$options": "i"}}]},
        ]}
        res = await db.events.update_many(q, {"$addToSet": {"mood_ids": "mood-newyear"}})
        if res.modified_count:
            log.info(f"tag_new_year_events: {res.modified_count} events tagged Capodanno")
        return res.modified_count
    except Exception as e:
        log.warning(f"tag_new_year_events: {e}")
        return 0


async def approve_pending_site_imports() -> int:
    """With auto-approve on, publish upcoming events from the configured sites that were
    still waiting in Moderazione (imported before this setting existed)."""
    if IMPORT_STATUS != "approved":
        return 0
    res = await db.events.update_many(
        {"status": "pending", "source": {"$in": ["site_import", "google_import", "social_import"]},
         "start_datetime": {"$gte": datetime.now(timezone.utc).isoformat()}},
        {"$set": {"status": "approved"}})
    if res.modified_count:
        log.info(f"auto-approve: published {res.modified_count} pending site-import events")
    return res.modified_count


async def sources_report() -> list:
    """Per-source status for /api/health/sources (public: only public site names/URLs)."""
    custom = await db.import_sources.find({}, {"_id": 0}).to_list(200)
    srcs = IMPORT_SOURCES + [{"name": c["name"], "mode": "ai_listing", "url": c["url"]} for c in custom]
    states = {d["name"]: d for d in await db.import_source_state.find({}, {"_id": 0}).to_list(500)}
    out = []
    for s_ in srcs:
        st = states.get(s_["name"], {})
        out.append({
            "name": s_["name"], "mode": s_.get("mode"), "url": s_.get("url") or s_.get("ics_url"),
            "channel": st.get("channel"), "every_hours": source_every_hours(s_, st),
            "last_run_at": st.get("last_run_at"), "last_created": st.get("last_created"),
            "consecutive_empty": st.get("consecutive_empty", 0),
            "paused": is_paused(s_["name"]),
        })
    return out


async def detect_channel(src: dict) -> dict:
    """Dry run for diagnostics: which machine-readable channel a source offers. No import, no AI."""
    mode = src.get("mode")
    if mode in ("ical", "gsheet", "gdrive"):
        return {"channel": mode, "ai_needed": mode != "ical"}
    url = src.get("url", "")
    html = await _http_get(url)
    if not html:
        return {"channel": "unreachable", "ai_needed": False}
    if mode == "links":
        links = list(dict.fromkeys(_find_links(src, html)))[:3]
        with_ld = 0
        for l in links:
            full = l if l.startswith("http") else src.get("base", "") + l
            page = await _http_get(full)
            if page and _parse_event_jsonld(page):
                with_ld += 1
        return {"channel": "links+jsonld" if with_ld else "links+ai", "ai_needed": with_ld == 0,
                "sampled": len(links), "with_jsonld": with_ld}
    if await fetch_tribe_events(url, html, limit=3):
        return {"channel": "tribe", "ai_needed": False}
    for ics in find_ics_links(html, url):
        if "BEGIN:VEVENT" in await fetch_text(ics):
            return {"channel": "ics", "ai_needed": False, "ics": ics}
    n = len(all_jsonld_events(html))
    if n:
        return {"channel": "jsonld", "ai_needed": False, "events_on_page": n}
    feeds = find_feed_links(html, url)
    return {"channel": "ai", "ai_needed": True, "feeds": feeds,
            "wordpress": "wp-content" in html}


# Hello Olbia info pages (transport, beaches, places, experiences...) that were imported as events
_HELLO_OLBIA_INFO_RE = (r"helloolbia\.com/(info-utili|mobilita|meteo|spiagge|luoghi|cucina|esperienze|"
                        r"matrimoni|portorotondo|sanpantaleo|mappa|aeroporto|porto-isola|iscriviti|newsletter|sagre-feste-olbia)")


async def remove_non_event_imports() -> int:
    """Delete events created from tourist-info pages (not real events)."""
    res = await db.events.delete_many({"source": "site_import", "source_url": {"$regex": _HELLO_OLBIA_INFO_RE, "$options": "i"}})
    # municipal notices read as events (e.g. "Chiusura temporanea del cimitero")
    r2 = await db.events.delete_many({"source": "site_import",
                                      "title_it": {"$regex": r"^\W*(chiusura|avviso|ordinanza|sospensione|interruzione|lavori)\b", "$options": "i"}})
    # demo events with fixed text re-dated at every restart (Cala Brandinchi, Museo Sanna...)
    r3 = await db.events.delete_many({"id": {"$regex": "^ref-"}})
    if r2.deleted_count or r3.deleted_count:
        log.info(f"cleanup: removed {r2.deleted_count} notices and {r3.deleted_count} demo events")
    try:
        await remove_duplicate_upcoming()
    except Exception as e:
        log.warning(f"cleanup duplicates: {e}")
    if res.deleted_count:
        log.info(f"cleanup: removed {res.deleted_count} non-event imports (Hello Olbia info pages)")
    return res.deleted_count


_STOP = {"il", "lo", "la", "i", "gli", "le", "un", "una", "di", "a", "da", "in", "con", "su", "per", "e", "del", "della", "al", "alla", "the"}


_TITLE_NOISE = {"anteprima", "long", "movie", "film", "concerto", "spettacolo", "evento", "presenta",
                "rassegna", "cinematografica", "edizione", "2026", "2027", "live", "vo", "3d"}


def _title_words(t: str) -> set:
    import re as _re
    return {w for w in _re.findall(r"\w+", (t or "").lower()) if w not in _STOP and (len(w) > 1 or w.isdigit())}


def _titles_match(a: str, b: str) -> bool:
    wa, wb = _title_words(a), _title_words(b)
    if not wa or not wb:
        return False
    if len(wa & wb) / len(wa | wb) >= 0.75:
        return True
    small, big = (wa, wb) if len(wa) <= len(wb) else (wb, wa)
    if not small <= big:
        return False
    # one title contains the other: same event if the shorter one is specific enough, or the
    # extra words are just labels ("Dune Parte 2" vs "Dune Parte Tre" stay different)
    return len(small) >= 4 or (big - small) <= _TITLE_NOISE


async def _same_event_exists(title: str, start_iso: Optional[str]) -> bool:
    """Same (or very similar) title starting the same day and hour: e.g. "AVENGERS: DOOMSDAY"
    and "Avengers: Doomsday (Anteprima)" read from two pages of the same cinema."""
    if not start_iso:
        return False
    try:
        d = datetime.fromisoformat(str(start_iso).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=ZoneInfo("Europe/Rome"))
    except Exception:
        return False
    lo = (d - timedelta(hours=1)).astimezone(timezone.utc).isoformat()
    hi = (d + timedelta(hours=1)).astimezone(timezone.utc).isoformat()
    # start_datetime is stored with different offsets: compare on a wide string window, then exactly
    cands = await db.events.find({"status": {"$in": ["pending", "approved"]},
                                  "start_datetime": {"$gte": (d - timedelta(days=1)).date().isoformat(),
                                                     "$lte": (d + timedelta(days=2)).date().isoformat()}},
                                 {"_id": 0, "title_it": 1, "start_datetime": 1}).to_list(500)
    for c in cands:
        try:
            cd = datetime.fromisoformat(str(c["start_datetime"]).replace("Z", "+00:00"))
            if cd.tzinfo is None:
                cd = cd.replace(tzinfo=ZoneInfo("Europe/Rome"))
        except Exception:
            continue
        if abs((cd - d).total_seconds()) <= 3600 and _titles_match(title, c.get("title_it", "")):
            return True
    return False


async def remove_duplicate_upcoming() -> int:
    """One pass over upcoming events: keep the first of each group of same-title, same-time events."""
    now = datetime.now(timezone.utc)
    docs = await db.events.find({"status": {"$in": ["pending", "approved"]},
                                 "start_datetime": {"$gte": (now - timedelta(days=1)).date().isoformat()}},
                                {"_id": 0, "id": 1, "title_it": 1, "start_datetime": 1, "source": 1}).to_list(5000)
    kept, drop = [], []
    for e in docs:
        try:
            d = datetime.fromisoformat(str(e["start_datetime"]).replace("Z", "+00:00"))
            if d.tzinfo is None:
                d = d.replace(tzinfo=ZoneInfo("Europe/Rome"))
        except Exception:
            continue
        dup = any(abs((d - kd).total_seconds()) <= 3600 and _titles_match(e.get("title_it", ""), kt)
                  for kd, kt in kept)
        if dup and e.get("source") == "site_import":
            drop.append(e["id"])
        else:
            kept.append((d, e.get("title_it", "")))
    if drop:
        await db.events.delete_many({"id": {"$in": drop}})
        log.info(f"cleanup: removed {len(drop)} duplicate events")
    return len(drop)
