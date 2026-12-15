"""Events added by hand by Chiara (from posters she found on Instagram).

Each event has a fixed id, so it is inserted once and never duplicated; it is also skipped
if the automatic import already has the same event (same title and day nearby).
To add more: append a dict to MANUAL_EVENTS and deploy.
Times are Italian local time (+01:00 in winter). Time "00:00" = time not given (the app shows only the day).
"""
from datetime import datetime, timezone
import logging

log = logging.getLogger("lumi.manual")

TRAD, WILD, FOOD, NIGHT, CINEMA, NEWYEAR = "mood-tradition", "mood-wild", "mood-food", "mood-nightlife", "mood-cinema", "mood-newyear"

SASSARI = (40.7259, 8.5557)
QUOD = {"location_name": "Quod Design", "address_complete": "Via Mercato 1B, Sassari", "lat": 40.7256, "lon": 8.5631}
ABETONE = {"location_name": "Abetone Music Bar", "address_complete": "Viale Italia 1, Sassari", "lat": 40.7232, "lon": 8.5600}

MANUAL_EVENTS = [
    {
        "id": "manual-krasa-trame-urbane-2026",
        "title": "Trame Urbane: Krasa \"Immaginare nuove abitudini\"",
        "description": "Linee di incontri tra musica, teatro e narrazioni sugli autobus ATP di Sassari. "
                       "Sulla Linea 3, partenza dal capolinea di via Saragat: Krasa, fusion, soundtracks to explore thoughts. "
                       "Programma completo su www.atpsassari.it, info 351 5616082. A cura de Il Colombre.",
        "start": "2026-12-19T18:00:00+01:00", "end": None,
        "location_name": "Linea 3 ATP, capolinea di via Saragat", "address_complete": "Via Saragat, Sassari",
        "lat": 40.7140, "lon": 8.5350, "moods": [NIGHT, TRAD], "is_free": True, "price": None,
        "link": "https://www.atpsassari.it",
    },
    {
        "id": "manual-ewa-the-last-lesson-man-2026",
        "title": "EWA – The Last Lesson al MAN",
        "description": "Per la rassegna \"Drammaturgie del destino\" arriva al MAN il film di Andrea Mura e Federico Savonitto "
                       "su una vita dedicata al teatro. A cura di TEN Teatro Eliseo Nuoro.",
        "start": "2026-12-18T17:30:00+01:00", "end": None,
        "location_name": "Isola di MAN – Museo d'Arte Provincia di Nuoro", "address_complete": "Via Sebastiano Satta 27, Nuoro",
        "lat": 40.3213, "lon": 9.3306, "moods": [CINEMA, TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-zulu-kinky-sound-borderline-2026",
        "title": "'O Zulù (99 Posse) & Kinky Sound + Natura Morta",
        "description": "Live al C.C.S. Borderline con Sardinia Music Hub. Ingresso 10 € con tessera ARCI; "
                       "per i non tesserati 16 € con tessera ARCI inclusa.",
        "start": "2026-12-20T20:00:00+01:00", "end": None,
        "location_name": "C.C.S. Borderline", "address_complete": "Via Rockefeller 16/C, Sassari",
        "lat": 40.7186, "lon": 8.5485, "moods": [NIGHT], "is_free": False, "price": "10 € con tessera ARCI (16 € con tessera inclusa)",
        "link": None,
    },
    {
        "id": "manual-anglona-photocontest-premiazione-2026",
        "title": "Anglona Photocontest 9ª edizione – Premiazione",
        "description": "Premiazione degli scatti scelti dalla giuria al MAP di Perfugas. "
                       "Conferma la partecipazione entro mercoledì 16 dicembre al 349 7777103.",
        "start": "2026-12-18T18:00:00+01:00", "end": None,
        "location_name": "MAP – Perfugas", "address_complete": "Perfugas",
        "lat": 40.8327, "lon": 8.8836, "moods": [TRAD], "is_free": True, "price": None, "link": None,
    },
    {
        "id": "manual-a-natale-il-paese-racconta-2026",
        "title": "A Natale il paese racconta il Natale",
        "description": "Proverbi, storie, parole in dialetto e tradizioni natalizie dei paesi dell'Anglona: "
                       "vieni a raccontarli in biblioteca per costruire il catalogo natalizio Sbangl. "
                       "Sistema bibliotecario dell'Unione dei Comuni dell'Anglona e della Bassa Valle del Coghinas.",
        "start": "2026-12-16T00:00:00+01:00", "end": "2026-12-24T23:00:00+01:00",
        "location_name": "Biblioteche dell'Anglona", "address_complete": "Anglona",
        "lat": 40.8327, "lon": 8.8836, "moods": [TRAD], "is_free": True, "price": None, "link": None,
    },
    {
        "id": "manual-el-bosque-shedan-2026",
        "title": "El Bosque – Shedan Theater",
        "description": "Spettacolo di Shedan Theater a Sassari, 20 e 21 dicembre.",
        "start": "2026-12-20T00:00:00+01:00", "end": "2026-12-21T23:00:00+01:00",
        "location_name": "Shedan Theater", "address_complete": "Sassari",
        "lat": SASSARI[0], "lon": SASSARI[1], "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-christmas-sewing-quod-2026",
        "title": "Christmas Sewing con Simona Giuga",
        "description": "Laboratorio creativo di cucito natalizio da Quod Design. Per iscriverti: corsicreativiquod@gmail.com.",
        "start": "2026-12-18T00:00:00+01:00", "end": None,
        **QUOD, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-double-one-concerto-natale-2026",
        "title": "Double One – Concerto di Natale (canto e chitarra)",
        "description": "La scuola di musica Double One presenta il concerto di Natale degli allievi di canto e chitarra.",
        "start": "2026-12-20T17:00:00+01:00", "end": None,
        **QUOD, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-vilma-quod-2026",
        "title": "Vilma live",
        "description": "La band Vilma suona \"a casa\", da Quod Design.",
        "start": "2026-12-23T00:00:00+01:00", "end": None,
        **QUOD, "moods": [NIGHT], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-dancalia-abetone-2026",
        "title": "Dancalia live",
        "description": "Dancalia, gruppo che sperimenta tra synthpop, dance-punk e new wave, live all'Abetone Music Bar.",
        "start": "2026-12-19T22:00:00+01:00", "end": None,
        **ABETONE, "moods": [NIGHT], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-packers-diana-abetone-2026",
        "title": "Packers + Diana live",
        "description": "Friday night all'Abetone Music Bar: Packers (alternative punk da Pesaro) e Diana (pop punk da Sassari). Ingresso libero.",
        "start": "2026-12-18T21:30:00+01:00", "end": None,
        **ABETONE, "moods": [NIGHT], "is_free": True, "price": None, "link": None,
    },
    {
        "id": "manual-natale-del-sole-porto-torres-2026",
        "title": "Il Natale del Sole – Mito, luce e rinascita alle Domus de Janas",
        "description": "Evento alle Domus de Janas di Porto Torres per il solstizio d'inverno. Info e prenotazioni 334 7062913.",
        "start": "2026-12-20T00:00:00+01:00", "end": None,
        "location_name": "Domus de Janas – Porto Torres", "address_complete": "Porto Torres",
        "lat": 40.8226, "lon": 8.3994, "moods": [TRAD, WILD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-fuori-onda-circo-teatro-2026",
        "title": "Fuori Onda – circo teatro sotto il tendone",
        "description": "Spettacolo di circo teatro di Theatre en vol e Circo Krom: dieci artisti internazionali tra teatro fisico, "
                       "acrobatica, equilibrismo, clownerie e musica live. Tendone riscaldato. "
                       "Repliche: 23 dic ore 21; 26 dic 18.30 e 21 + concerto; 27 dic 16 e 18.30; 28 dic 18.30; 29 dic 16 e 18.30; "
                       "30 dic 18.30 e 21; 31 dic ore 21 e festa; 2 gen 18.30 e 21; 3 e 4 gen 16 e 18.30; 5 gen 18.30 e 21 + concerto; 6 gen 16 e 18.30. "
                       "Ingresso a offerta libera e consapevole, prenotazione obbligatoria al 328 2984086. Parcheggio gratuito, fermata linea MA.",
        "start": "2026-12-23T21:00:00+01:00", "end": "2027-01-06T20:00:00+01:00",
        "location_name": "Spazio TEV", "address_complete": "Via Giuseppe De Martini 5, Sassari",
        "lat": 40.7150, "lon": 8.5420, "moods": [TRAD], "is_free": True, "price": "Offerta libera", "link": "https://www.theatrenvol.org",
    },
    {
        "id": "manual-fuori-onda-capodanno-2026",
        "title": "Capodanno al circo: Fuori Onda + brindisi e concerto",
        "description": "Festeggia il Capodanno con Theatre en vol e Circo Krom: spettacolo Fuori Onda alle 21, poi brindisi e concerto. "
                       "Tendone riscaldato, ingresso a offerta libera, prenotazione obbligatoria al 328 2984086.",
        "start": "2026-12-31T21:00:00+01:00", "end": None,
        "location_name": "Spazio TEV", "address_complete": "Via Giuseppe De Martini 5, Sassari",
        "lat": 40.7150, "lon": 8.5420, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": "Offerta libera", "link": "https://www.theatrenvol.org",
    },
]


async def seed_manual_events(db, find_duplicate=None) -> int:
    added = 0
    now = datetime.now(timezone.utc)
    for e in MANUAL_EVENTS:
        try:
            if await db.events.find_one({"id": e["id"]}, {"_id": 0, "id": 1}):
                continue
            end = datetime.fromisoformat(e["end"] or e["start"])
            if end < now:
                continue
            if find_duplicate and await find_duplicate(e["title"], e["start"], e["lat"], e["lon"]):
                continue
            await db.events.insert_one({
                "id": e["id"],
                "title_it": e["title"], "title_en": None, "title_de": None, "title_fr": None, "title_es": None,
                "description_it": e["description"], "description_en": None, "description_de": None, "description_fr": None, "description_es": None,
                "start_datetime": e["start"], "end_datetime": e["end"],
                "latitude": e["lat"], "longitude": e["lon"],
                "location_name": e["location_name"], "address_complete": e["address_complete"],
                "is_free": e.get("is_free"), "price": e.get("price"),
                "ticket_link": e.get("link"), "image_url": None,
                "mood_ids": e["moods"], "time_preset": None,
                "status": "approved", "source": "manual", "source_name": "Inserito dalla redazione LUMI",
                "source_url": None, "created_by": None, "created_at": now.isoformat(),
            })
            added += 1
        except Exception as ex:
            log.warning(f"manual event {e.get('id')}: {ex}")
    if added:
        log.info(f"seed_manual_events: added {added}")
    return added
