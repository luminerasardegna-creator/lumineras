"""Automatic event importer: scheduled scraping of Sardinian event sites (JSON-LD, iCal, AI listing, Google CSE)."""
import os
import asyncio
import functools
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
from comuni import COMUNI_POS
import comuni_web
from ai import city_coords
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
    {
        # The list has no dates: they are in the single pages, often several shows in one page
        "name": "Cagliari Turismo", "mode": "links", "url": "https://cagliariturismo.comune.cagliari.it/index.php/it/events",
        "base": "https://cagliariturismo.comune.cagliari.it",
        "link_re": r'href="((?:/index\.php)?/it/events/[a-z0-9\-]+)"', "link_sub": ("/index.php/", "/"),
        "page_param": "page", "max_pages": 3, "multi": True, "region_hint": "Cagliari",
    },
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
    # Comune di Arzachena (/vivere-il-comune/eventi) left out on 1 Jan 2027: no year in the dates, and the page still held January 2026
    # Salude & Trigu - calendario dal vivo del sito (export iCal "Iscriviti al calendario").
    # (il vecchio file .ics ospitato su Emergent è stato tolto il 16/12/2026)
    {"name": "Salude & Trigu (live)", "mode": "ical", "ics_url": "https://saludetrigu.it/tutti-gli-eventi/?ical=1", "region_hint": "Sardegna"},
    # "Nuoro App" (web.nuoroapp.it) tolta il 16/12/2026: è un'app JavaScript, il server legge una pagina vuota.
    # Nuoro ora arriva da Museo MAN Nuoro e Arte.it Nuoro.
    # "Oristano Info" tolta il 28/12/2026: la sua pagina eventi è ferma al 2023. Oristano ora arriva da LinkOristano, Comune e mentelocale.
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
    {
        "name": "Comune di Bosa", "mode": "links", "url": "https://comune.bosa.or.it/eventi", "base": "https://comune.bosa.or.it",
        "link_re": r'href="((?:https://comune\.bosa\.or\.it)?/evento/[a-z0-9\-]+)/?"', "multi": True, "region_hint": "Bosa",
    },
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

# ── Sources added on 28 Dec 2026, mostly for Nuoro and Oristano ──
# "multi": every linked page is read by the AI and can hold several events (programmes, weekend round-ups)
IMPORT_SOURCES += [
    {
        # Local newspaper: concerts, Pro Loco and village events of the whole province of Oristano
        "name": "LinkOristano", "mode": "links", "url": "https://www.linkoristano.it/eventi/", "base": "https://www.linkoristano.it",
        "link_re": r'href="((?:https://www\.linkoristano\.it)?/20[0-9]{2}/[0-9]{2}/[0-9]{2}/[a-z0-9\-]+)/?"',
        "multi": True, "region_hint": "Oristano",
    },
    {
        "name": "Comune di Oristano", "mode": "links", "url": "https://comune.oristano.it/it/", "base": "https://comune.oristano.it",
        # the home page: the page of the events is filled by the browser, the server reads it empty
        # the same page is linked once per date (?instancedate=...): read it once
        "link_re": r'href="((?:https://comune\.oristano\.it)?/it/vivere-il-comune/eventi/evento/[^"/?]+)/?(?:\?[^"]*)?"',
        "multi": True, "region_hint": "Oristano",
    },
    {
        # All Sardinia; the economy and politics sections are left out
        "name": "Sardegna Tomorrow", "mode": "links", "url": "https://www.sardegnatomorrow.it/category/eventi/", "base": "https://www.sardegnatomorrow.it",
        "link_re": r'href="((?:https://www\.sardegnatomorrow\.it)?/[a-z\-]+/(?:eventi|news)/[a-z0-9\-]+)/?"',
        "multi": True, "region_hint": "Sardegna",
    },
    {
        "name": "Biblioteca Satta Nuoro", "mode": "links", "url": "https://www.bibliotecasatta.it/attivita-culturali/", "base": "https://www.bibliotecasatta.it",
        "link_re": r'href="((?:https://www\.bibliotecasatta\.it)?/(?!chiusura|ponte-|festivita|orari)(?=[^"]*(?:presentazion|incontr|mostra|festival|festa|laborator|lettur|libr|20[0-9]{2}-))[a-z0-9\-]{12,})/?"',
        "multi": True, "region_hint": "Nuoro", "default_place": "Biblioteca Sebastiano Satta, Nuoro",
    },
    {
        # Island-wide calendar of festivals and village feasts. Christmas and New Year pages are left out: those events are already in the app
        "name": "Paradisola", "mode": "links", "url": "https://www.paradisola.it/eventi-sardegna/calendario", "base": "https://www.paradisola.it",
        "link_re": r'href="((?:https://www\.paradisola\.it)?/eventi-sardegna/calendario/details/20[0-9]{2}-[0-9]{2}-[0-9]{2}/(?![^"]*(?:natal|capodanno|natale))[a-z0-9\-]+)"',
        "multi": True, "region_hint": "Sardegna",
    },
]
# mentelocale: theatre and concerts by province, one page per date and town
for _slug, _hint in [("oristano", "Oristano"), ("nuoro", "Nuoro"), ("sassari", "Sassari"), ("cagliari", "Cagliari"), ("sud-sardegna", "Sanluri")]:
    IMPORT_SOURCES.append({
        "name": f"mentelocale {_slug.replace('-', ' ').title()}", "mode": "links", "url": f"https://www.mentelocale.it/{_slug}/",
        "base": "https://www.mentelocale.it", "region_hint": _hint,
        "link_re": rf'href="((?:https://www\.mentelocale\.it)?/{_slug}/[0-9]+-[a-z0-9\-]+\.htm)"',
        "maps_link": True,
    })
# Local sites: each event or announcement has its own page
IMPORT_SOURCES += [
    {
        "name": "ViviSassari", "mode": "links", "url": "https://www.vivisassari.it/eventi/", "base": "https://www.vivisassari.it",
        "link_re": r'href="((?:https://www\.vivisassari\.it)?/eventi/(?!page/|feed)(?!pranzo-d)[a-z0-9\-]{8,})/?"',
        "more_urls": [f"https://www.vivisassari.it/eventi/page/{n}/" for n in range(2, 6)], "multi": True, "region_hint": "Sassari",
    },
    {
        "name": "Gallura Oggi", "mode": "links", "url": "https://www.galluraoggi.it/tutti-gli-eventi-gallura/", "base": "https://www.galluraoggi.it",
        "link_re": r'href="((?:https://www\.galluraoggi\.it)?/eventi-gallura/(?!page/)[a-z0-9\-]{8,})/?"', "multi": True, "region_hint": "Sardegna",
    },
    {
        # Medio Campidano: San Gavino, Sardara, Collinas, Villacidro, Sanluri... (licence Creative Commons BY)
        "name": "San Gavino Monreale . Net", "mode": "links", "url": "https://www.sangavinomonreale.net/category/news/eventi-san-gavino/",
        "base": "https://www.sangavinomonreale.net", "max_new": 15, "multi": True, "region_hint": "San Gavino Monreale",
        "link_re": r'href="((?:https://www\.sangavinomonreale\.net)?/20[0-9]{2}/[0-9]{2}/[0-9]{2}/[a-z0-9\-%]+)/?"',
    },
    {
        "name": "La Provincia del Sulcis Iglesiente", "mode": "links", "url": "https://www.laprovinciadelsulcisiglesiente.com/category/spettacolo/eventi/",
        "base": "https://www.laprovinciadelsulcisiglesiente.com", "max_new": 15, "multi": True, "region_hint": "Carbonia",
        "link_re": r'href="((?:https://www\.laprovinciadelsulcisiglesiente\.com)?/20[0-9]{2}/[0-9]{2}/[a-z0-9\-%]{12,})/?"',
    },
    {
        # Same publisher as Gallura Oggi: Sassari, Sorso, Castelsardo, Bonorva
        "name": "Sassari Oggi", "mode": "links", "url": "https://www.sassarioggi.it/eventi/", "base": "https://www.sassarioggi.it",
        "link_re": r'href="((?:https://www\.sassarioggi\.it)?/eventi-sassari/(?!page/)[a-z0-9\-]{8,})/?"',
        "more_urls": ["https://www.sassarioggi.it/eventi/?fo_events_page_85=2"], "multi": True, "region_hint": "Sassari",
    },
    {
        "name": "Sardegna Ieri Oggi Domani", "mode": "links", "url": "https://www.sardegnaierioggidomani.com/category/eventi/",
        "base": "https://www.sardegnaierioggidomani.com", "max_new": 15, "multi": True, "region_hint": "Sardegna",
        "link_re": r'href="((?:https://www\.sardegnaierioggidomani\.com)?/eventi/(?!page/|feed)(?![^"]*(?:cent-?anni|poste-italiane|cala-il-sipario))[a-z0-9\-]{8,})/?"',
    },
    {
        "name": "Jazzino Cagliari", "mode": "links", "url": "https://www.jazzino.it/it-IT/jazzino-eventi", "base": "https://www.jazzino.it",
        "link_re": r'href="((?:https://www\.jazzino\.it)?/it-IT/dettaglio-evento-jazzino/[a-z0-9]+)"', "region_hint": "Cagliari",
    },
    {
        "name": "Visit Sant'Antioco", "mode": "links", "url": "https://visitsantantioco.info/eventi/", "base": "https://visitsantantioco.info",
        "link_re": r'href="((?:https://visitsantantioco\.info)?/eventi/(?!cibo-vino/mercato)[a-z\-]+/[a-z0-9\-]{8,})/?"', "region_hint": "Sant'Antioco",
    },
    {
        # Running and trail races of the year, one table with date, town and name
        "name": "Atletica Sardegna", "mode": "ai_listing", "url": f"https://atleticasardegna.altervista.org/calendario-{datetime.now().year}/",
        "region_hint": "Sardegna", "every_hours": 72, "no_times": True,
    },
    {
        "name": "Musei Civici Cagliari", "mode": "ai_listing", "url": "https://sistemamuseale.museicivicicagliari.it/",
        "region_hint": "Cagliari", "every_hours": 72,
    },
    # not added: sardiniaticket.com (ticket office of the clubs of Cagliari) and shmag.it refuse the server
]
# Town councils: the event pages linked from the list. Two web platforms: /it/vivere/eventi and /it/events
for _town, _url in [("Orosei", "https://www.comune.orosei.nu.it/it/vivere/eventi"), ("Mamoiada", "https://www.comune.mamoiada.nu.it/it/vivere/eventi"),
                    ("Siniscola", "https://www.comune.siniscola.nu.it/it/vivere/eventi"), ("Tortolì", "https://comune.tortoli.og.it/it/events"),
                    ("Cabras", "https://www.comune.cabras.or.it/it/events")]:
    IMPORT_SOURCES.append({
        "name": f"Comune di {_town}", "mode": "links", "url": _url, "base": _url.split("/it/")[0], "region_hint": _town, "multi": True,
        "link_re": r'href="((?:https://[a-z.]+)?/it/(?:eventi|events)/[a-z0-9\-]+)"', "every_hours": 48, "skip_re": _NUORO_SKIP,
    })

# BoxOffice Sardegna (ticketing) — 4 category listing pages, shared detail-link pattern
_BOXOFFICE_LINK_RE = r'href="(/it/[a-z0-9\-]+\?occurrence=[0-9]+&(?:amp;)?event=[0-9]+)"'
for _cat in ["concerto", "teatro", "danza", "festival"]:
    IMPORT_SOURCES.append({
        "name": f"BoxOffice Sardegna ({_cat})", "mode": "links",
        "url": f"https://boxofficesardegna.it/it/{_cat}",
        "base": "https://boxofficesardegna.it",
        "link_re": _BOXOFFICE_LINK_RE, "region_hint": "Sardegna",
    })

_BOXOFFICE_MONTHS = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()


def _boxoffice_facts(text: str) -> Optional[dict]:
    """Day, time and "venue, town" as written on a BoxOffice page or listing card: the AI lost the town
    ("Palazzo Civico - Sassari" became the one in Cagliari). None when they are not there."""
    m = re.search(rf"(\d{{1,2}}) ({'|'.join(_BOXOFFICE_MONTHS)}) (20\d\d)"
                  r"(?: Orario (\d{1,2})[:.](\d\d))?(?: Luogo)? (\S.{2,80}?) - ([A-ZÀ-Ü][\w'’À-ÿ. ]{2,30}?) (?:Acquista|Info\b|Home\b)", text)
    if not m:
        return None
    day, month, year, hh, mm, venue, town = m.groups()
    return {"start": datetime(int(year), _BOXOFFICE_MONTHS.index(month) + 1, int(day), int(hh or 0), int(mm or 0), tzinfo=ZoneInfo("Europe/Rome")),
            "has_time": hh is not None, "venue": venue.strip(), "town": town.strip()}


def _boxoffice_cards(html: str) -> dict:
    """Shows of a BoxOffice listing page: address of the show page -> its title, day, venue and town."""
    import html as _h
    cards = {}
    for block in html.split('<div class="entry event')[1:]:
        link, title = re.search(_BOXOFFICE_LINK_RE, block), re.search(r"<h2>([\s\S]*?)</h2>", block)
        facts = _boxoffice_facts(_clean_html_text(block[block.find(">") + 1:]))
        if link and title and facts:
            cards["https://boxofficesardegna.it" + _h.unescape(link.group(1))] = {**facts, "title": _clean_html_text(title.group(1))}
    return cards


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
            return (False, None)
    return (False, None)


_FREE_TEXT = r"gratuit|\bgratis\b|(?:ingresso|entrata|accesso|partecipazione) (?:è )?liber|offerta libera"


def _says_free(text: str) -> bool:
    """The page itself says it is free. A page that doesn't talk about the price is not "Gratis"."""
    return bool(re.search(_FREE_TEXT, text or "", re.I))



# --------------------- AI saving: caches and per-source frequency ---------------------
# Events read from the configured sites are published right away (AUTO_APPROVE_IMPORTS=0 sends
# them to Moderazione instead). Google web-search results always stay in Moderazione.
IMPORT_STATUS = "approved" if os.environ.get("AUTO_APPROVE_IMPORTS", "1") == "1" else "pending"

SCHEDULER_TICK_HOURS = 1          # the scheduler wakes up every hour and runs only the sources that are due
DEFAULT_EVERY_HOURS = 24          # most listing pages: once a day
SLOW_EVERY_HOURS = 168            # museums, permanent collections: once a week
EMPTY_RUNS_BEFORE_SLOWDOWN = 6    # a source that brings 0 new events 6 times in a row is read less often...
EMPTY_EVERY_HOURS = 72            # ...every 3 days (it was weekly: events published late were missed)
AI_PAGE_CHARS = 16000             # text of a page sent to the AI (it was 6000: long programmes were cut)
YEAR_CHECK_DAYS = 100             # a date this far ahead must have its year written in the page
SEEN_URL_DAYS = 14                # an event page already processed is not re-read for 14 days
SAME_PAGE_MAX_DAYS = 3            # an unchanged page is skipped, but re-checked at least every 3 days

_SLOW_HINTS = ("muse", "organica", "ecomuseo")


def source_every_hours(src: dict, state: Optional[dict] = None) -> int:
    if state and state.get("consecutive_empty", 0) >= EMPTY_RUNS_BEFORE_SLOWDOWN and not src.get("always_on"):
        return max(EMPTY_EVERY_HOURS, int(src.get("every_hours") or 0))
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
    # a site that did not answer is not "without new events"
    empty = 0 if created > 0 else st.get("consecutive_empty", 0) + (channel != "unreachable")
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


async def _source_urls(src: dict, listing: str) -> list:
    """Every event page linked by a "links" source: coming weeks and further pages included, no repeats."""
    raw = _find_links(src, listing)
    for more in src.get("more_urls") or []:  # the next pages of the list
        raw = list(dict.fromkeys(raw + _find_links(src, await _http_get(more) or "")))
    if src.get("week_param"):
        raw = list(dict.fromkeys(await _listing_weeks(src) + raw))
    # paginated listings ("Mostra altro"): follow ?page=1,2,... until a page adds no new links
    if src.get("page_param"):
        for pn in range(1, int(src.get("max_pages", 6))):
            sep = "&" if "?" in src["url"] else "?"
            more = await _http_get(f"{src['url']}{sep}{src['page_param']}={pn}")
            new_links = [l for l in _find_links(src, more or "") if l not in raw]
            if not new_links:
                break
            raw.extend(new_links)
    urls = []
    for l in raw:
        if src.get("link_sub"):
            l = l.replace(*src["link_sub"])
        full = (l if l.startswith("http") else src["base"].rstrip("/") + l).replace("&amp;", "&").split("#")[0].rstrip("/")
        # skip the listing/base itself
        if full not in (src["url"].rstrip("/"), src["base"].rstrip("/")) and full not in urls:
            urls.append(full)
    return urls


async def _fresh_urls(src: dict, urls: list, limit: int) -> list:
    fresh = []
    for u in urls:
        if src.get("multi"):
            # several events share this address: only the date of the last reading counts
            new = not await _seen_lately(u)
        else:
            new = (await _refresh_if_stale(u)) or not await _url_recently_seen(u)
        if new:
            fresh.append(u)
        if len(fresh) >= limit:
            break
    return fresh


async def _import_page(url: str, src: dict, moods: list, admin_id: Optional[str]) -> int:
    """Read one event page of a "links" source, and remember it unless it failed for a temporary reason
    (AI busy, site down): before, failed pages were skipped for 14 days and whole sources stayed empty."""
    LAST_SKIP.pop(url, None)
    created = 0
    if src.get("multi"):
        html = await _http_get(url)
        if html:
            meta = await _fetch_url_meta(url, max_chars=60000, html=html)
            if src.get("sure_year") and not comuni_web.worth_reading(meta.get("text") or "", datetime.now(ZoneInfo("Europe/Rome")).date()):
                _skip(url, "only past dates")
                await _mark_url_seen(url)
                return 0
            try:
                created = await _ai_store_from_text(meta.get("text") or "", {**src, "source_url": url}, moods, admin_id,
                                                    meta.get("image"), meta.get("images"))
            except Exception as e:
                _skip(url, f"AI error: {str(e)[:80]}", transient=True)
        else:
            _skip(url, "page not reachable", transient=True)
    else:
        created = int(bool(await _import_one(url, src, moods, admin_id)))
    if created or not (LAST_SKIP.get(url) or {}).get("transient"):
        await _mark_url_seen(url)
    return created


async def debug_links_source(name: str, limit: int = 4) -> dict:
    """Diagnostics for one source (real import). "links": links found on the listing, how many are new, and what
    happened with the first few new ones. "ai_listing": the events read in the page and what happened to each."""
    src = next((x for x in IMPORT_SOURCES if x["name"].lower() == name.lower()), None)
    if not src or src.get("mode") not in ("links", "ai_listing"):
        return {"error": "source not found, or it is a calendar file/sheet"}
    BACKGROUND.set(True)  # same model/lane as the automatic import
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    LAST_READ.pop(src["name"], None)
    if src["mode"] == "ai_listing":
        created = await _import_listing_ai({**src, "force": True}, moods, None)
        return {"name": src["name"], "channel": LAST_CHANNEL.get(src["name"]), "created": created,
                "events_read": LAST_READ.get(src["name"], [])}
    listing = await _http_get(src["url"])
    if not listing:
        return {"name": src["name"], "listing": "unreachable"}
    links = await _source_urls(src, listing)
    fresh = await _fresh_urls(src, links, 200)
    tried = []
    for u in fresh[:limit]:
        n = await _import_page(u, src, moods, None)
        tried.append({"url": u, "created": n, **(LAST_SKIP.get(u) or {})})
    return {"name": src["name"], "listing_chars": len(listing), "links_found": len(links),
            "new_links": len(fresh), "tried": tried, "events_read": LAST_READ.get(src["name"], [])}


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
    return await _seen_lately(url)


async def _seen_lately(url: str) -> bool:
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


# what the AI read in the last run of each source: [{"title", "start", "result"}] (shown by /api/health/source-test)
LAST_READ: dict = {}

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
_WEAK_WORDS = set("""vivo scena voci voce canto canti coro cori serata notte giornata giornate grande nuovo nuova nuove weekend programma
    storia storie arte cultura natura mare bambini famiglia famiglie amore vita mondo tempo sardo sarda sardi gospel orchestra
    gratuito gratuita aperto aperte stagione prima seconda terza show tour party befana epifania
    presepe presepi mostra mostre mercatini mercatino villaggio""".split())


def _key_words(title: str) -> set:
    title = re.sub(r"\b(?:\w\.){3,}\w?", lambda m: m.group().replace(".", ""), title or "")  # S.I.N.G.O.L.A.R.E.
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


def _year_missing(text: str, start: Optional[datetime], now: Optional[datetime] = None) -> bool:
    """A date far ahead whose year is not written in the page. "26 AGOSTO" read in December is last summer's event,
    but the AI picks the next August: 40 past events were in the app with next year's date."""
    if start is None or start < (now or datetime.now(timezone.utc)) + timedelta(days=YEAR_CHECK_DAYS):
        return False
    d, y, low = start.date(), start.year, (text or "").lower()
    month, any_month = _IT_MONTHS[d.month - 1], "|".join(m[:3] for m in _IT_MONTHS)
    return not re.search(
        rf"\b0?{d.day}[°º]?\s*(?:{month}|{month[:3]}\b)(?:(?!\b(?:{any_month}))[\s\S]){{0,40}}?\b{y}\b"
        rf"|\b(?:{month}|{month[:3]})\.?\s+(?:del\s+)?{y}\b"
        rf"|\b0?{d.day}\s?[/.\-]\s?0?{d.month}\s?[/.\-]\s?(?:{y}|{y % 100:02d})\b|\b{d.isoformat()}", low)


def _no_accents(t: Optional[str]) -> str:
    import unicodedata
    t = (t or "").replace("’", "'")
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))


def _comuni_in(text: str) -> list:
    """Sardinian towns named in a place ("Chiesa di Santa Maria, Abbasanta"), as (name, lat, lon)."""
    found, text = [], _no_accents(text)
    # "Via Carloforte 74, Cagliari" is in Cagliari
    text = re.sub(r"(?<!\w)(?:via|viale|vico|corso|largo)\s+[^,(]*", lambda m: " ".join(m.group().split()[2:]) if re.search(r",|\(", text) else m.group(), text, flags=re.I)
    for name, (_, lat, lon) in COMUNI_POS.items():
        short = "|Quartu" if name == "Quartu Sant'Elena" else ""
        if re.search(rf"(?<!\w)(?:{re.escape(_no_accents(name))}{short})(?!\w)", text):
            # the main towns: the position of the centre, not of the middle of the territory
            found.append((name, *(city_coords(name) or (lat, lon))))
    # "Santa Giusta" also contains "Giusta": longer names first, then drop what is inside them
    found.sort(key=lambda c: -len(c[0]))
    return [c for i, c in enumerate(found) if not any(c[0] in o[0] for o in found[:i])]


# Theatres whose sites don't write the town (or whose name is not on the map)
_VENUE_TOWNS = {"oriana fallaci": "Ozieri", "scolopi": "Sanluri", "s. gavino monreale": "San Gavino Monreale", "teatro garau": "Oristano",
                "teatro doglio": "Cagliari", "teatro massimo": "Cagliari", "teatro delle saline": "Cagliari", "teatro eliseo": "Nuoro"}
_PROVINCES = {"Oristano", "Nuoro", "Sassari", "Cagliari", "Olbia"}


@functools.lru_cache(maxsize=5000)  # looking for the towns in a text is slow: once per name
def _venue_key(place: Optional[str]) -> str:
    """"Teatro Massimo, Cagliari" and "TEATRO MASSIMO (Cagliari)" are the same venue. Empty when it is too generic."""
    t = _no_accents(re.split(r"[,(]", place or "")[0])
    for name, *_ in _comuni_in(t):
        t = re.sub(rf"\s*(?:\bdi\s+)?\b{re.escape(_no_accents(name))}\b", " ", t)
    words = [w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in {"il", "lo", "la", "i", "gli", "le", "l"}]
    return " ".join(words) if len(words) >= 2 else ""


async def _known_venue(place: str, towns: list) -> Optional[dict]:
    """Position of this venue on another card of the same town: the map service often doesn't answer."""
    key = _venue_key(place)
    if not key or not towns:
        return None
    spots: dict = {}
    async for e in db.events.find({"status": "approved"}, {"_id": 0, "location_name": 1, "address_complete": 1, "latitude": 1, "longitude": 1}):
        lat, lon = e.get("latitude"), e.get("longitude")
        if lat is None or lon is None or _venue_key(e.get("location_name")) != key:
            continue
        near = [t for t in towns if haversine_km(lat, lon, t[1], t[2]) <= 6]
        if near and all(haversine_km(lat, lon, t[1], t[2]) > 0.05 for t in near):  # not the town centre
            spot = spots.setdefault((lat, lon), [0, e.get("address_complete") or place])
            spot[0] += 1
    if not spots:
        return None
    (lat, lon), (_, addr) = max(spots.items(), key=lambda x: x[1][0])
    return {"lat": lat, "lon": lon, "display_name": addr}


async def _locate(place: str, region_hint: str = "Sardegna") -> Optional[dict]:
    """Position of a place in Sardinia. A result far from the town named with it is wrong (streets with the same
    name): then the centre of that town, or of the source's town, is used."""
    if not _comuni_in(place):
        venue = next((t for v, t in _VENUE_TOWNS.items() if v in (place or "").lower()), None)
        place = f"{place}, {venue}" if venue else place
    towns = _comuni_in(place) or _comuni_in(region_hint)
    query = ", ".join(x for x in [place, "" if _comuni_in(place) or region_hint == "Sardegna" else region_hint, "Sardegna"] if x)
    known = await _known_venue(place, towns)
    if known:
        return known
    geo = await _geocode(query) if place else None
    await asyncio.sleep(1.0)  # respect Nominatim rate limit
    if geo and 38.8 <= geo["lat"] <= 41.4 and 8.0 <= geo["lon"] <= 9.9 and (
            not towns or any(haversine_km(geo["lat"], geo["lon"], la, lo) <= 20 for _, la, lo in towns)):
        return geo
    if not towns:
        return None
    # "Abbasanta, Oristano": the town, not the province
    name, la, lo = next((t for t in towns if t[0] not in _PROVINCES), towns[0])
    return {"lat": la, "lon": lo, "display_name": f"{name}, Sardegna"}


async def _twin_nearby(title: str, start: datetime, lat: float, lon: float, end: Optional[datetime] = None) -> Optional[str]:
    """Title of an event already in the app that is the same as this one: similar name, that day, same area.
    Needed between different sites: another title ("Nicola Piovani - Note a Margine"), often without the time."""
    rome = ZoneInfo("Europe/Rome")

    def day(v):
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return (d.replace(tzinfo=rome) if d.tzinfo is None else d.astimezone(rome)).date()

    def plain(t):  # "Natale a Oristano" must not be the twin of every event that names Oristano
        towns, t = _comuni_in(t), _no_accents(t)
        for name, *_ in towns:
            t = t.replace(_no_accents(name), " ")
        return t
    mine, name = day(start.isoformat()), plain(title)
    mine_last = day(end.isoformat()) if end else mine
    async for c in db.events.find({"status": {"$in": ["pending", "approved"]}},
                                  {"_id": 0, "title_it": 1, "start_datetime": 1, "end_datetime": 1, "latitude": 1, "longitude": 1}):
        try:
            first = day(c["start_datetime"])
            last = day(c["end_datetime"]) if c.get("end_datetime") else first
            run = mine_last > mine and last > first  # both last some days: a run at the theatre, an exhibition
            both = run and min(last, mine_last) >= max(first, mine) and (last - first).days >= 3  # an exhibition, with another first day
            if not (first <= mine <= last or both or run and last == mine_last) or haversine_km(lat, lon, c["latitude"], c["longitude"]) > 20:
                continue
            other = plain(c.get("title_it") or "")
            if run and (first == mine or last == mine_last):
                # same first or last day: "Lisistrata, con Lella Costa" is "Lisistrata - Aristofane"
                a, b = _key_words(name), _key_words(other)
                if _same_name(name, other) and (len(a & b) >= 2 or (first, last) == (mine, mine_last) and (a & b) - _WEAK_WORDS):
                    return c["title_it"]
            if (last - first).days >= 3:
                # one day inside a long exhibition or festival: a shared word is not enough ("Pinocchio" the show and the exhibition)
                a, b = _key_words(name), _key_words(other)
                shown = re.search(r"\bmostra\b", title, re.I) and len((a & b) - _WEAK_WORDS) >= 2  # "Mostra su Lindsay Kemp" on one of its days
                same = bool(shown) or bool(a and b) and len(a & b) / len(a | b) >= 0.5 or name.strip().lower() == other.strip().lower()
            else:
                same = _same_name(name, other)
                if same and len(_key_words(name) & _key_words(other)) == 1:
                    # one word in common: it must be a telling one ("Piovani"), not "dal vivo" or "in scena"
                    same = not (_key_words(name) & _key_words(other)) & _WEAK_WORDS
                    # but two "Befana" at the same hour in the same town are one
                    begins = _rome(c["start_datetime"])
                    feast = (_key_words(name) & _key_words(other)) <= {"befana", "epifania"}  # never "dal vivo"
                    if not same and feast and begins and (begins.hour or begins.minute) and begins == start:
                        same = haversine_km(lat, lon, c["latitude"], c["longitude"]) <= 3
            if same:
                return c["title_it"]
        except Exception:
            continue
    return None


async def _enough_dates(src_url: str, title: str, start: datetime, geo: Optional[dict]) -> bool:
    """This title of this page is already in the app: that day, or for MAX_DATES_PER_TITLE coming dates in the same town.
    Before, the first date of a tour (Cagliari) kept out the others (Nuoro, Oristano, Olbia...)."""
    coming, today = 0, datetime.now(ZoneInfo("Europe/Rome")).date()
    async for c in db.events.find({"source_url": src_url, "title_it": title, "status": {"$ne": "rejected"}},
                                  {"_id": 0, "start_datetime": 1, "end_datetime": 1, "latitude": 1, "longitude": 1}):
        if geo and c.get("latitude") is not None and haversine_km(geo["lat"], geo["lon"], c["latitude"], c["longitude"]) > 20:
            continue
        first = _rome(c.get("start_datetime"))
        last = _rome(c.get("end_datetime")) or first
        if first is None or first.date() <= start.date() <= last.date():
            return True
        coming += last.date() >= today
    return coming >= MAX_DATES_PER_TITLE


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
    today = now.astimezone(ZoneInfo("Europe/Rome")).date()
    if ld and html and allow_ai and not ld.get("endDate"):
        first = _rome(ld.get("startDate"))
        if first is None or first.astimezone(ZoneInfo("Europe/Rome")).date() < today:
            ld = None  # some sites give the day of publication as the date: the real one is in the text
    if not ld and not allow_ai:
        return _skip(url, "no structured data")

    title = desc = ""
    start_dt = None
    end_dt = None
    image = None
    lat = lon = None
    addr = ""
    loc_name = ""
    place = ""  # what to look for on the map, when it is more precise than loc_name
    page_text = ""
    is_free = False  # only when the page says so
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
        is_free = is_free or price is None and _says_free(f"{title} {desc}")
        moods_ids = _guess_moods(f"{title} {desc}")
    else:
        # no structured data: use AI extraction on visible text + og:image
        text = _clean_html_text(_re.sub(r"<(script|style)[\s\S]*?</\1>", " ", html))[:6000]
        if len(text) < 60:
            return _skip(url, "page almost empty")
        page_text = text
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
        place = p.get("location_query") or ""
        if src.get("maps_link"):  # the town is only in the link to Google Maps
            from urllib.parse import unquote_plus
            gm = re.search(r'href="https?://[^"]*(?:google\.[a-z.]+/maps|maps\.google\.)[^"]*?(?:[?&](?:q|query|daddr)=|/search/|/place/)([^"&/]+)', html, re.I)
            if gm:
                place = unquote_plus(_clean_html_text(gm.group(1)))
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
        facts = _boxoffice_facts(page_text) if "boxofficesardegna.it/" in url else None
        if facts:  # written on the page: no need to trust the AI
            loc_name, place = facts["venue"], f"{facts['venue']}, {facts['town']}"
            start_dt = facts["start"] if facts["has_time"] or start_dt is None else start_dt
        pr = p.get("price")
        is_free = not pr and _says_free(page_text)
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
    if page_text and _year_missing(page_text, start_dt, now):
        return _skip(url, "the year is not written: probably a past event")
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
    if start_dt is None:
        return _skip(url, "no date found (not an event)")
    if end_dt is None:
        # before, a past event without an end date was saved as if it started now
        first = start_dt.astimezone(ZoneInfo("Europe/Rome"))
        if first.date() < today:
            return _skip(url, "event already past")
        if first.date() == today and first.hour == first.minute == 0:
            end_dt = first.replace(hour=23, minute=59)  # today, time unknown: visible until midnight

    # geocode if coordinates missing
    if lat is None:
        known = next((c for k, c in (src.get("places") or {}).items() if k in loc_name.lower()), None)
        if known:
            lat, lon = known
            addr = addr or src.get("default_address", "")
    if lat is None and not src.get("fallback"):
        geo = await _locate(place or ", ".join(x for x in [loc_name, addr] if x), src.get("region_hint", "Sardegna"))
        if geo:
            lat, lon = geo["lat"], geo["lon"]
            addr = geo["display_name"] if not addr or addr.strip() in {*_PROVINCES, "Sud Sardegna"} else addr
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
    if await was_deleted(title, start_dt, end_dt, lat, lon, url=url):
        return _skip(url, "deleted in the app")
    if not src.get("daily_pages"):
        twin = await _twin_nearby(title, start_dt, lat, lon, end_dt)
        if twin:
            return _skip(url, f"already in the app: {twin}")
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
        "ticket_link": url, "image_url": None,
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
        if start_dt is None or (end_dt is None and start_dt < now - timedelta(hours=6)):
            continue

        geo = await _locate(location, src.get("region_hint", "Sardegna"))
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
            "is_free": _says_free(f"{title} {desc}"), "price": None,
            "ticket_link": url or None, "image_url": None,
            "mood_ids": _guess_moods(f"{title} {desc}"), "time_preset": None,
            "status": IMPORT_STATUS, "source": "site_import",
            "source_name": src["name"], "source_url": url or src.get("ics_url"),
            "created_by": admin_id, "created_at": now.isoformat(),
        }
        if is_excluded(title, src["name"]):
            continue
        if await was_deleted(title, start_dt, end_dt, lat, lon):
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


def _rome(v) -> Optional[datetime]:
    """ISO date from the AI, in Italian time when it has no offset."""
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=ZoneInfo("Europe/Rome"))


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
    if not src.get("force") and await _page_unchanged(page_key, page_hash):
        log.info(f"import: {src.get('name')} unchanged, AI skipped")
        return 0
    if src.get("from_today"):
        text = _cut_from_today(text)
    catalog = _image_catalog(images)
    valid_imgs = {i["url"] for i in (images or [])}
    try:
        parsed_list = await _ai_extract_events(
            trim_for_ai(text, AI_PAGE_CHARS) + f"\n\nRegione: {src.get('region_hint', 'Sardegna')}\nURL: {url}" + catalog,
            moods, multiple=True,
        )
    except Exception as e:
        log.warning(f"ai store extract {url}: {e}")
        raise  # caller marks the run as "ai error" so it is retried, not counted as empty
    await _remember_page(page_key, page_hash)  # only after a successful AI read
    created = 0
    now = datetime.now(timezone.utc)
    report = LAST_READ.setdefault(src.get("name", ""), [])
    del report[:-100]
    for parsed in (parsed_list or [])[:src.get("max_events", MAX_AI_EVENTS)]:
        try:
            title = (parsed.get("title_it") or "").strip()
            row = {"title": title, "start": parsed.get("start_datetime"), "place": parsed.get("location_query"), "result": "not saved"}
            report.append(row)
            if not title or not parsed.get("start_datetime"):
                row["result"] = "no date"
                continue  # no date -> tourist info, not an event
            if src.get("skip_re") and re.search(src["skip_re"], title, re.I):
                row["result"] = "notice, not an event"
                continue
            start, end = _rome(parsed["start_datetime"]), _rome(parsed.get("end_datetime"))
            if start is None:
                row["result"] = "date not valid"
                continue
            if src.get("no_times"):  # the page has only the days: no invented "08:00"
                start = start.replace(hour=0, minute=0)
                end = end.replace(hour=0, minute=0) if end else None
                parsed["end_datetime"] = end.isoformat() if end else None
            parsed["start_datetime"] = start.isoformat()
            if end and end - start > timedelta(days=400):
                end = parsed["end_datetime"] = None  # "31/12/2031" is the expiry of the web page, not of the event
            if _year_missing(text, start, now):
                row["result"] = "the year is not written: probably a past event"
                continue
            if src.get("sure_year") and not comuni_web.year_is_sure(text, start, now.astimezone(ZoneInfo("Europe/Rome")).date()):
                row["result"] = "the year is not sure"
                continue
            # a date without time counts until the end of that day
            over = end or (start + timedelta(days=1) if start.hour == start.minute == 0 else start + timedelta(hours=6))
            if over < now:
                row["result"] = "already over"
                continue
            if await _same_event_exists(title, parsed.get("start_datetime")):
                row["result"] = "already in the app"
                continue
            place = parsed.get("location_query") or parsed.get("location_name") or src.get("default_place", "")
            geo = await _locate(place, src.get("region_hint", "Sardegna"))
            if not geo and src.get("multi"):
                row["result"] = "place not found"
                continue  # better no event than a pin in the wrong town
            if await _enough_dates(src_url, title, start, geo):
                row["result"] = "already in the app"
                continue
            twin = await _twin_nearby(title, start, geo["lat"], geo["lon"], end) if geo else None
            if twin:
                row["result"] = f"already in the app: {twin}"
                continue
            # keep AI-chosen image only if it is a real image URL from this page
            img = _clean_image_url(parsed.get("image_url"))
            if img and valid_imgs and img not in valid_imgs:
                img = None
            parsed["image_url"] = img
            doc = await _build_pending_event(parsed, moods, admin_id, fallback_image, skip_deleted=True, geo=geo)
            if not doc:
                row["result"] = "deleted in the app"
                continue
            upd = {"status": IMPORT_STATUS, "source": "site_import",
                   "source_name": src["name"], "source_url": src_url}
            if src.get("force_mood"):
                upd["mood_ids"] = [src["force_mood"]]
            await db.events.update_one({"id": doc["id"]}, {"$set": upd})
            asyncio.create_task(translate_event_bg(doc["id"], doc["title_it"], doc.get("description_it", "")))
            created += 1
            row["result"] = "added"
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
    if not html:
        LAST_CHANNEL[name] = "unreachable"
        return 0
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
    meta = await _fetch_url_meta(url, max_chars=60000, html=html)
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
        recorded = set()

        async def record():
            """After each source, not at the end: a restart in the middle doesn't lose what was read."""
            for name, info in per_source.items():
                if name in recorded:
                    continue
                recorded.add(name)
                if "error" not in str(info.get("note", "")):  # AI/quota error: not a real "empty" run, retry at the next tick
                    await _record_source_run(name, int(info.get("created", 0) or 0), now, info.get("channel") or info.get("mode"))
        for src in all_sources:
            await record()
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
                per_source[src["name"]] = {"created": 0, "note": "unreachable", "channel": "unreachable"}
                continue
            urls = await _source_urls(src, listing)
            # take the NEW links first: before, only the first 12 links of the page were ever
            # considered, and once seen the source brought 0 events every day (e.g. Turismo Sassari
            # lists ~120 events a week)
            for u in await _fresh_urls(src, urls, int(src.get("max_new", MAX_NEW_LINKS))):
                try:
                    created += await _import_page(u, src, moods, admin_id)
                except Exception as e:
                    log.warning(f"import_page {u}: {e}")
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
        await record()
        result = {"total": total, "per_source": per_source, "at": now.isoformat(),
                  "skipped_not_due": skipped_not_due}
        await db.import_runs.insert_one({"id": str(uuid.uuid4()), **result})
        _import_state["last_run"] = now.isoformat()
        _import_state["last_result"] = result
        log.info(f"Site import done: {result}")
        return result
    finally:
        _import_state["running"] = False


async def _read_towns() -> int:
    """A few town websites (comuni_web). Returns how many are still waiting."""
    BACKGROUND.set(True)
    moods = await db.moods.find({}, {"_id": 0}).to_list(50)
    admin = await db.users.find_one({"email": "admin@lumi.app"}) or {}
    custom = await db.import_sources.find({}, {"_id": 0, "name": 1}).to_list(200)
    own = {t for s in IMPORT_SOURCES + custom for t in comuni_web.SITES if s["name"].lower() == f"comune di {t}".lower()}
    res = await comuni_web.read_towns(db, moods, admin.get("id"), own, _http_get, _import_page, _seen_lately)
    return res["left"]


async def _import_scheduler():
    try:
        await fix_boxoffice_once()
        await hide_doubles_once()
        await tidy_races_once()
        await hide_endless_once()
        await tidy_first_night_once()
        await hide_seulo_once()
        await read_again_once()
        await tidy_theatre_cards_once()
        await fix_alghero_pins_once()
    except Exception as e:
        log.warning(f"fix_alghero_pins_once: {type(e).__name__} {e}")
        LAST_SKIP["fix_alghero_pins"] = {"reason": f"{type(e).__name__} {e}"[:200], "transient": True}
    await asyncio.sleep(60)  # let startup + seeding settle
    while True:
        towns_left = 0
        try:
            # wakes up hourly; each source has its own interval (see source_every_hours)
            await run_site_import(due_only=True)
            towns_left = await _read_towns()
            await tag_new_year_events()
            await tag_kids_events()
            await remove_excluded_events()
            await tag_culture_events()
        except Exception as e:
            log.warning(f"import scheduler error: {e}")
        # the first tour of the 377 town sites goes on without waiting for the next hour
        await asyncio.sleep(300 if towns_left else SCHEDULER_TICK_HOURS * 3600)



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


# Sources that write "26 AGOSTO" without the year: past events were saved with next year's date
_NO_YEAR_SOURCES = ["Porto San Paolo Turismo", "Natale a Cagliari", "Ecomuseo Seulo", "Oristano Info", "NuoroApp Teatro", "NuoroApp Mostre"]
_NO_YEAR_URLS = ["https://www.sardegnaturismo.it/it/eventi/marmillibri", "https://www.sardegnaturismo.it/it/eventi/bookolica-0",
                 "https://www.helloolbia.com/siscuru"]


async def hide_wrong_year_once():
    """One-off (28 Dec 2026): hide the past events shown with next year's date. Hidden, not deleted: status and
    hidden_reason can be set back."""
    if await db.app_flags.find_one({"key": "wrong_year_v1"}):
        return
    res = await db.events.update_many(
        {"source": "site_import", "status": "approved", "start_datetime": {"$gte": "2027-04-01", "$lt": "2028-01-01"}, "created_at": {"$lt": "2026-12-28"},
         "$or": [{"source_name": {"$in": _NO_YEAR_SOURCES}}, {"source_url": {"$in": _NO_YEAR_URLS}}]},
        {"$set": {"status": "rejected", "hidden_reason": "past event saved with next year's date"}})
    # two links saved by the diagnostics with "&amp;" in the address
    async for e in db.events.find({"source_url": {"$regex": "&amp;"}}, {"_id": 0, "id": 1, "source_url": 1, "ticket_link": 1}):
        await db.events.update_one({"id": e["id"]}, {"$set": {"source_url": e["source_url"].replace("&amp;", "&"),
                                                              "ticket_link": (e.get("ticket_link") or "").replace("&amp;", "&") or None}})
    await db.app_flags.insert_one({"key": "wrong_year_v1", "at": datetime.now(timezone.utc).isoformat(), "hidden": res.modified_count})
    log.info(f"hide_wrong_year_once: {res.modified_count} events hidden")


async def hide_arzachena_2026_once():
    """One-off (1 Jan 2027): the events of 2026 on the page of the Comune di Arzachena were shown in 2027. Hidden, not deleted."""
    if await db.app_flags.find_one({"key": "wrong_year_arzachena_v1"}):
        return
    res = await db.events.update_many(
        {"source": "site_import", "status": "approved", "source_name": "Comune di Arzachena", "start_datetime": {"$gte": "2027-01-01"}},
        {"$set": {"status": "rejected", "hidden_reason": "past event saved with next year's date"}})
    await db.app_flags.insert_one({"key": "wrong_year_arzachena_v1", "at": datetime.now(timezone.utc).isoformat(), "hidden": res.modified_count})
    log.info(f"hide_arzachena_2026_once: {res.modified_count} events hidden")


async def remove_test_cards_once():
    """One-off (28 Dec 2026): cards added this evening by the diagnostics, before the checks on past dates and doubles.
    Must run before seed_manual_events, which then puts back the poster cards that these had replaced."""
    if await db.app_flags.find_one({"key": "test_cards_v1"}):
        return
    again = ["https://www.museoman.it/2026/12/15/film-documentario-ewa-the-last-lesson",
             "https://www.museoman.it/2026/12/10/grazia-deledda-e-giuseppe-biasi-la-verita-essenziale",
             "https://www.helloolbia.com/jova-summer-party", "https://iltaccodibacco.it/sardegna/eventi/335338.html",
             "https://www.spettacolisardegna.it/evento/benji-e-fede-castelsardo-29-dicembre"]
    doubles = ["https://www.museoman.it/2026/12/28/eia-mater-martedi-29-dicembre-ore-1730",
               "https://iltaccodibacco.it/sardegna/eventi/340221.html",
               "https://www.spettacolisardegna.it/evento/michele-zarrillo-la-maddalena-29-dicembre",
               "https://www.spettacolisardegna.it/evento/giusy-ferreri-capodanno-oristano",
               "https://www.spettacolisardegna.it/evento/zero-assoluto-capodanno-nuoro"]
    res = await db.events.delete_many({"source": "site_import", "source_url": {"$in": again + doubles}, "created_at": {"$gte": "2026-12-28T17:"}})
    await db.import_seen.delete_many({"url": {"$in": again}})
    await db.app_flags.insert_one({"key": "test_cards_v1", "at": datetime.now(timezone.utc).isoformat(), "removed": res.deleted_count})


async def tidy_theatre_cards_once():
    """One-off (28 Dec 2026): ticketed shows were marked "Gratis" when the page didn't give the price; shows in San Gavino
    were in Sanluri, and the cards of mentelocale named the province instead of the town."""
    if await db.app_flags.find_one({"key": "theatre_cards_v1"}):
        return
    paid = moved = 0
    async for e in db.events.find({"source": "site_import", "source_name": {"$regex": "^(mentelocale|Spettacoli Sardegna|Il Tacco di Bacco)"}}, {"_id": 0}):
        upd = {}
        if e.get("is_free") and not e.get("price") and not _says_free(f"{e.get('title_it')} {e.get('description_it')}"):
            upd["is_free"] = False
            paid += 1
        if e["source_name"].startswith("mentelocale") and (e.get("address_complete") or "").strip() in {*_PROVINCES, "Sud Sardegna"}:
            place = e.get("location_name") or ""
            venue = next((t for v, t in _VENUE_TOWNS.items() if v in place.lower()), None)
            town = _comuni_in(place) or _comuni_in(venue) or _comuni_in(e["address_complete"])
            if town:
                name, lat, lon = next((t for t in town if t[0] not in _PROVINCES), town[0])
                upd["address_complete"] = f"{name}, Sardegna"
                if haversine_km(e["latitude"], e["longitude"], lat, lon) > 5:
                    upd.update(latitude=lat, longitude=lon)
                    moved += 1
        if upd:
            await db.events.update_one({"id": e["id"]}, {"$set": upd})
    await db.app_flags.insert_one({"key": "theatre_cards_v1", "at": datetime.now(timezone.utc).isoformat(), "paid": paid, "moved": moved})


async def hide_seulo_once():
    """One-off (28 Dec 2026): two feasts of April and July 2026, read again with next year's date."""
    if await db.app_flags.find_one({"key": "seulo_year_v1"}):
        return
    res = await db.events.update_many({"source": "site_import", "source_name": "Ecomuseo Seulo", "status": "approved",
                                       "start_datetime": {"$gte": "2027-04-01", "$lt": "2028-01-01"}, "created_at": {"$gte": "2026-12-28"}},
                                      {"$set": {"status": "rejected", "hidden_reason": "past event saved with next year's date"}})
    await db.app_flags.insert_one({"key": "seulo_year_v1", "at": datetime.now(timezone.utc).isoformat(), "hidden": res.modified_count})


async def tidy_first_night_once():
    """One-off (29 Dec 2026): doubles left by the first night of the new sources (hidden, not deleted), and venues put in the
    town centre although another card has their position."""
    if await db.app_flags.find_one({"key": "first_night_v1"}):
        return
    hidden = moved = 0
    for source, title in [("Cagliari Turismo", "^Oltre il confine$"), ("Cagliari Turismo", "S\\.I\\.N\\.G\\.O\\.L"),
                          ("Cagliari Turismo", "^Mercatini di Natale - Il Grande"), ("Cagliari Turismo", "^Villaggio di Natale - Piazza del Carmine"),
                          ("mentelocale Cagliari", "^Onora i Padri"), ("mentelocale Cagliari", "^Lisistrata"),
                          ("mentelocale Cagliari", "^La Cosmicomica"), ("mentelocale Cagliari", "^Come Mandela")]:
        res = await db.events.update_many({"source": "site_import", "source_name": source, "title_it": {"$regex": title}, "status": "approved"},
                                          {"$set": {"status": "rejected", "hidden_reason": "double of another card"}})
        hidden += res.modified_count
    async for e in db.events.find({"source": "site_import", "status": "approved", "source_name": {"$regex": "^(mentelocale|Cagliari Turismo)"}}, {"_id": 0}):
        towns = _comuni_in(e.get("address_complete"))
        if not any(haversine_km(e["latitude"], e["longitude"], t[1], t[2]) <= 0.05 for t in towns):
            continue
        spot = await _known_venue(e.get("location_name"), towns)
        if spot:
            await db.events.update_one({"id": e["id"]}, {"$set": {"latitude": spot["lat"], "longitude": spot["lon"], "address_complete": spot["display_name"]}})
            moved += 1
    await db.app_flags.insert_one({"key": "first_night_v1", "at": datetime.now(timezone.utc).isoformat(), "hidden": hidden, "moved": moved})


async def hide_endless_once():
    """One-off (1 Jan 2027): a concert of Oliena that the web page "ended" in 2031."""
    if await db.app_flags.find_one({"key": "endless_v1"}):
        return
    res = await db.events.update_many({"source": "site_import", "source_name": "Comune di Oliena", "end_datetime": {"$gte": "2031"}},
                                      {"$set": {"status": "rejected", "hidden_reason": "past event without a real end"}})
    await db.app_flags.insert_one({"key": "endless_v1", "at": datetime.now(timezone.utc).isoformat(), "hidden": res.modified_count})


async def hide_doubles_once():
    """One-off (1 Jan 2027): two doubles of the first round of the local sites."""
    if await db.app_flags.find_one({"key": "doubles_v2"}):
        return
    res = await db.events.update_many({"source": "site_import", "status": "approved", "$or": [
        {"source_name": "ViviSassari", "title_it": {"$regex": "^Mostra su Lindsay Kemp"}},
        {"source_name": "Comune di Sanluri", "title_it": "Festa dell'Epifania a Sanluri"}]},
        {"$set": {"status": "rejected", "hidden_reason": "double of another card"}})
    await db.app_flags.insert_one({"key": "doubles_v2", "at": datetime.now(timezone.utc).isoformat(), "hidden": res.modified_count})


async def tidy_races_once():
    """One-off (1 Jan 2027): the races had an invented "08:00"; two doubles from the new sources."""
    if await db.app_flags.find_one({"key": "races_v1"}):
        return
    async for e in db.events.find({"source_name": "Atletica Sardegna", "start_datetime": {"$regex": "T08:00"}}, {"_id": 0, "id": 1, "start_datetime": 1, "end_datetime": 1}):
        upd = {k: _rome(e[k]).replace(hour=0, minute=0).isoformat() for k in ("start_datetime", "end_datetime") if e.get(k)}
        await db.events.update_one({"id": e["id"]}, {"$set": upd})
    res = await db.events.update_many({"source": "site_import", "status": "approved", "$or": [
        {"source_name": "Sassari Oggi", "title_it": {"$regex": "^(Tutankhamon|Concerto Lumen)"}},
        {"source_name": "Jazzino Cagliari", "title_it": {"$regex": "^STEFANO RAPONE"}}]},
        {"$set": {"status": "rejected", "hidden_reason": "double of another card"}})
    await db.app_flags.insert_one({"key": "races_v1", "at": datetime.now(timezone.utc).isoformat(), "hidden": res.modified_count})


async def fix_boxoffice_once():
    """One-off (1 Jan 2027): BoxOffice shows were in the wrong town (Alghero, or Cagliari for Sassari), and one had moved
    to another day with a new page. Day, venue and town are taken again from the listing pages."""
    if await db.app_flags.find_one({"key": "boxoffice_v1"}):
        return
    cards: dict = {}
    for src in IMPORT_SOURCES:
        if src["name"].startswith("BoxOffice"):
            cards.update(_boxoffice_cards(await _http_get(src["url"]) or ""))
    if not cards:
        return  # site not answering: tried again at the next start
    fixed = []
    events = await db.events.find({"source": "site_import", "status": "approved", "source_name": {"$regex": "^BoxOffice"}}, {"_id": 0}).to_list(500)
    used = {e.get("source_url") for e in events}
    for e in events:
        url, upd = e.get("source_url"), {}
        if url not in cards:  # a new page for the same show in the same town
            new = [u for u, c in cards.items() if u not in used and _title_words(c["title"]) == _title_words(e["title_it"])
                   and c["town"].lower() in f"{e.get('location_name')} {e.get('address_complete')}".lower()]
            if len(new) != 1:
                continue
            url = new[0]
            upd = {"source_url": url, "ticket_link": url}
        card, old = cards[url], _rome(e["start_datetime"]).astimezone(ZoneInfo("Europe/Rome"))
        if old.date() != card["start"].date():
            upd["start_datetime"] = card["start"].replace(hour=old.hour, minute=old.minute).isoformat()
            upd["end_datetime"] = None
        town = _comuni_in(card["town"])
        if town and haversine_km(e["latitude"], e["longitude"], town[0][1], town[0][2]) > 8:
            geo = await _locate(f"{card['venue']}, {card['town']}", card["town"])
            if geo:
                upd.update(latitude=geo["lat"], longitude=geo["lon"], address_complete=geo["display_name"])
        if upd:
            await db.events.update_one({"id": e["id"]}, {"$set": upd})
            fixed.append({"id": e["id"], "before": {k: e.get(k) for k in upd}})  # to put them back if needed
    await db.app_flags.insert_one({"key": "boxoffice_v1", "at": datetime.now(timezone.utc).isoformat(), "fixed": fixed})


async def read_again_once():
    """One-off (28 Dec 2026): pages read by the diagnostics before the last fixes, to be read again: the talks of the
    Satta library (one was taken for a double), the Comuni, and the CeDAC tours (only the first town was kept)."""
    if await db.app_flags.find_one({"key": "read_again_v1"}):
        return
    hosts = r"^https?://(www\.)?(bibliotecasatta\.it|comune\.(orosei|mamoiada|siniscola)\.nu\.it|comune\.oristano\.it)/"
    seen = await db.import_seen.delete_many({"url": {"$regex": hosts}})
    cache = await db.import_page_cache.delete_many({"key": {"$regex": "cedacsardegna"}})
    await db.app_flags.insert_one({"key": "read_again_v1", "at": datetime.now(timezone.utc).isoformat(),
                                   "pages": seen.deleted_count, "cached": cache.deleted_count})


_NO_PLACE = (40.5580, 8.3180)  # where events whose place was not found used to go: in Alghero


async def fix_alghero_pins_once():
    """One-off (28 Dec 2026): imported events of other towns were shown in Alghero, because their address was not found
    on the map. Move them to their address, or to the centre of their town."""
    if await db.app_flags.find_one({"key": "alghero_pins_v1"}):
        return
    hints = {x["name"]: x.get("region_hint", "") for x in IMPORT_SOURCES}
    hints.update({c["name"]: c.get("region_hint", "") for c in await db.import_sources.find({}, {"_id": 0}).to_list(200)})
    todo, errors = [], []
    for e in await db.events.find({"source": {"$ne": "manual"}, "status": "approved", "latitude": _NO_PLACE[0], "longitude": _NO_PLACE[1]},
                                  {"_id": 0}).to_list(1000):
        unknown = "da verificare" in (e.get("address_complete") or "")
        addr, name = "" if unknown else e.get("address_complete") or "", e.get("location_name") or ""
        source = e.get("source_name") or ""
        known = [_comuni_in(t) for t in (addr, name, e.get("title_it"), hints.get(source), source)]
        in_text = _comuni_in(e.get("description_it"))
        town = next((t for t in known if t), in_text if len(in_text) == 1 else None)
        if not town or town[0][0] == "Alghero":
            continue
        # the town first (at once), the address later: the map service is slow
        upd = {"latitude": town[0][1], "longitude": town[0][2]}
        if not addr:
            upd["address_complete"] = f"{town[0][0]}, Sardegna"
        await db.events.update_one({"id": e["id"]}, {"$set": upd})
        todo.append((e["id"], addr or name, town[0][0]))
    for eid, place, town in todo:
        try:
            geo = await _locate(place, town)
            if geo:
                await db.events.update_one({"id": eid}, {"$set": {"latitude": geo["lat"], "longitude": geo["lon"]}})
        except Exception as ex:
            errors.append(str(ex)[:100])
    # saved in Sassari and shown twice because of the wrong town
    await db.events.update_many({"source": "site_import", "location_name": "Teatro Comunale Oriana Fallaci"},
                                {"$set": {"latitude": 40.586, "longitude": 9.001, "address_complete": "Teatro Civico Oriana Fallaci, Ozieri"}})
    await db.events.delete_many({"source": "site_import", "source_name": "Capodanno Olbiese", "title_it": "Il Capodanno Olbiese 2027 – Irama e Anna"})
    await db.app_flags.insert_one({"key": "alghero_pins_v1", "at": datetime.now(timezone.utc).isoformat(), "moved": len(todo), "errors": errors[:5]})
    log.info(f"fix_alghero_pins_once: {len(todo)} events moved")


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
