"""Events added by hand by Chiara (from posters she found on Instagram).

Each event has a fixed id, so it is inserted once and never duplicated; it is also skipped
if the automatic
import already has the same event (same title and day nearby).
To add more: append a dict to MANUAL_EVENTS and deploy.
Times are Italian local time (+01:00 in winter). Time "00:00" = time not given (the app shows only the day).
"""
from datetime import datetime, timedelta, timezone
import logging
import re

log = logging.getLogger("lumi.manual")

CULTURE = "mood-culture"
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
    # ---- second batch (15 Dec, late evening) ----
    {
        "id": "manual-edoardo-leo-sassari-2027",
        "title": "Edoardo Leo – Ti racconto una storia",
        "description": "Racconti semiseri e tragicomici, con le improvvisazioni musicali di Jonis Bascir. Stefano Francioni Produzioni, Vittoria Eventi.",
        "start": "2027-03-07T21:00:00+01:00", "end": None,
        "location_name": "Teatro Comunale di Sassari", "address_complete": "Sassari",
        "lat": 40.7225, "lon": 8.5600, "moods": [TRAD], "is_free": False, "price": None, "link": None,
    },
    {
        "id": "manual-galanias-tissi-2026",
        "title": "Galanias – Festival del bello",
        "description": "La nuova frontiera del turismo esperienziale: tre giorni all'ExMa e nel centro storico di Tissi. "
                       "Direzione artistica di Leonardo Onida, un progetto del Comune di Tissi.",
        "start": "2026-12-18T00:00:00+01:00", "end": "2026-12-20T23:00:00+01:00",
        "location_name": "ExMa e centro storico", "address_complete": "Tissi",
        "lat": 40.6785, "lon": 8.5610, "moods": [TRAD, FOOD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-codice-segreto-biblioteca-2026",
        "title": "Il codice segreto della biblioteca – caccia al tesoro",
        "description": "Scusorgius, scuola di magia e stregoneria del Nord Sardegna: caccia al tesoro in biblioteca dai 14 anni e per adulti. "
                       "Ultimissimi posti, info e iscrizioni 351 5616082. Natale a Sassari.",
        "start": "2026-12-17T17:30:00+01:00", "end": None,
        "location_name": "Biblioteca comunale", "address_complete": "Piazza Tola, Sassari",
        "lat": 40.7270, "lon": 8.5605, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-i-am-mai-festival-2026",
        "title": "I AM M.AI – International AI Short Films Festival",
        "description": "Festival internazionale di cortometraggi realizzati con l'intelligenza artificiale: 2896 candidature da 104 paesi e territori.",
        "start": "2026-12-18T00:00:00+01:00", "end": "2026-12-20T23:00:00+01:00",
        "location_name": "Cagliari", "address_complete": "Cagliari",
        "lat": 39.2238, "lon": 9.1217, "moods": [CINEMA], "is_free": None, "price": None, "link": None,
    },
    *[{
        "id": f"manual-poetry-slam-caats-{key}",
        "title": f"Poetry Slam – Torneo del CAATS: {label}",
        "description": "Torneo di poetry slam a Sassari (round I 23 gennaio, round II 27 febbraio, round III 20 marzo, finale 8 maggio 2027). "
                       "Call for poets, premi per tutti i partecipanti. Info e iscrizioni: info.caats@gmail.com, WhatsApp 351 731 5263.",
        "start": f"{day}T00:00:00+01:00" if day < "2027-03-28" else f"{day}T00:00:00+02:00", "end": None,
        "location_name": "CAATS", "address_complete": "Sassari",
        "lat": SASSARI[0], "lon": SASSARI[1], "moods": [TRAD], "is_free": None, "price": None, "link": None,
    } for key, label, day in [("r1", "round I", "2027-01-23"), ("r2", "round II", "2027-02-27"),
                              ("r3", "round III", "2027-03-20"), ("finale", "finale", "2027-05-08")]],
    {
        "id": "manual-landworks-mungitura-2026",
        "title": "Dalla mungitura al formaggio",
        "description": "Una mattinata alla scoperta della vita in fattoria, ospiti dell'Agriturismo La Genziana. "
                       "Landworks e Mar Argentiera, in collaborazione con Rurale APS. Prenotazione richiesta.",
        "start": "2026-12-19T00:00:00+01:00", "end": None,
        "location_name": "Agriturismo La Genziana", "address_complete": "Alghero",
        "lat": 40.6200, "lon": 8.3300, "moods": [FOOD, WILD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-landworks-vigna-2026",
        "title": "Visita in vigna e degustazione dei vini",
        "description": "Pomeriggio ospiti di Podere 45. Landworks e Mar Argentiera, in collaborazione con Rurale APS. Prenotazione richiesta.",
        "start": "2026-12-19T00:00:00+01:00", "end": None,
        "location_name": "Podere 45", "address_complete": "Nurra, Alghero",
        "lat": 40.6500, "lon": 8.2800, "moods": [FOOD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-landworks-argentiera-2026",
        "title": "Escursione all'Argentiera",
        "description": "Tra paesaggio costiero e archeologia mineraria, condotta da Khirstwolf e Matteo Spano. Landworks e Mar Argentiera. Prenotazione richiesta.",
        "start": "2026-12-20T00:00:00+01:00", "end": None,
        "location_name": "Argentiera", "address_complete": "Argentiera, Sassari",
        "lat": 40.7340, "lon": 8.1520, "moods": [WILD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-babbo-natale-vespa-sassari-2026",
        "title": "Babbo Natale in Vespa – 17ª edizione",
        "description": "I vespisti del Vespa Club Sassari vestiti da Babbo Natale portano i doni ai bambini ospiti di alcuni enti. "
                       "Sabato 19: incontro alle 14.30 in piazza d'Italia, partenza alle 15. Domenica 20: incontro alle 8.30, partenza alle 9.30. "
                       "Il club raccoglie offerte per l'acquisto dei regali.",
        "start": "2026-12-19T14:30:00+01:00", "end": "2026-12-20T13:00:00+01:00",
        "location_name": "Piazza d'Italia", "address_complete": "Piazza d'Italia, Sassari",
        "lat": 40.7253, "lon": 8.5605, "moods": [TRAD], "is_free": True, "price": None, "link": None,
    },
    {
        "id": "manual-bosa-orologio-2026",
        "title": "L'antico orologio torna a suonare",
        "description": "Dopo il restauro torna a suonare l'orologio civico di Bosa. Ore 17.30 alla Società Operaia di Mutuo Soccorso (via Efisio Cugia 10): "
                       "saluti e presentazione del restauro con la Soprintendenza e il restauratore Luca Rocca. Ore 19 alla chiesa del Santissimo Rosario "
                       "(corso Vittorio Emanuele II): attivazione dell'orologio e brindisi, poi visita guidata della Fondazione Bosa.",
        "start": "2026-12-18T17:30:00+01:00", "end": "2026-12-18T21:00:00+01:00",
        "location_name": "Società Operaia di Mutuo Soccorso", "address_complete": "Via Efisio Cugia 10, Bosa",
        "lat": 40.2985, "lon": 8.4985, "moods": [TRAD], "is_free": True, "price": None, "link": None,
    },
    {
        "id": "manual-bosa-incantata-3clowns-2026",
        "title": "Bosa Incantata: 3Clowns (Les Bleus de Travail)",
        "description": "Il Castello delle Meraviglie: spettacolo della compagnia Les Bleus de Travail con Cirko Vertigo. "
                       "Venerdì 18 dicembre ore 18.30 e sabato 19 ore 16.30 allo chapiteau di piazza Nassiriya; domenica 20 ore 14.30 al Castello di Serravalle.",
        "start": "2026-12-18T18:30:00+01:00", "end": "2026-12-20T16:30:00+01:00",
        "location_name": "Chapiteau piazza Nassiriya", "address_complete": "Piazza Nassiriya, Bosa",
        "lat": 40.2980, "lon": 8.4960, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-teatro-educatori-sassari-2027",
        "title": "Laboratorio di teatro per educatori",
        "description": "Teatro d'improvvisazione nella relazione educativa (GrAF, attestato riconosciuto MIM, Carta del docente). "
                       "Info: 347 472 8611, francesco.bianchi@progettograf.it, www.progettografroma.com.",
        "start": "2027-02-06T00:00:00+01:00", "end": "2027-02-07T20:00:00+01:00",
        "location_name": "Sassari", "address_complete": "Sassari",
        "lat": SASSARI[0], "lon": SASSARI[1], "moods": [TRAD], "is_free": False, "price": None, "link": "https://www.progettografroma.com",
    },
    {
        "id": "manual-dal-nulla-busachi-2026",
        "title": "Dal Nulla – proiezione con il regista Joe Juanne Piras",
        "description": "Proiezione del film di Joe Juanne Piras, alla presenza del regista. Natale a Busachi. Tutte le proiezioni su dalnulla.it.",
        "start": "2026-12-16T18:45:00+01:00", "end": None,
        "location_name": "Centro Servizi", "address_complete": "Via Brigata Sassari 235, Busachi",
        "lat": 40.0340, "lon": 8.8990, "moods": [CINEMA], "is_free": None, "price": None, "link": "https://dalnulla.it",
    },
    *[{
        "id": f"manual-natale-busachi-{key}",
        "title": title, "description": desc + " Natale a Busachi – Sulle vie del presepe 2026.",
        "start": start, "end": None, "location_name": place, "address_complete": "Busachi",
        "lat": 40.0340, "lon": 8.8990, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    } for key, title, desc, start, place in [
        ("villaggio", "Il piccolo villaggio di Babbo Natale", "Con Elena Ciccu.", "2026-12-21T15:00:00+01:00", "Piazza Italia"),
        ("lughe-istella", "Concerto a lume di candela \"Lughe e Istella\"", "Concerto a lume di candela.", "2026-12-21T18:45:00+01:00", "Cunventu"),
        ("gospel", "Concerto gospel di Natale – Sound of Light Singers Club", "Con il coro Sound of Light Singers Club di Cagliari.", "2026-12-27T18:45:00+01:00", "Cunventu"),
        ("dolci-nonni", "I dolci di Natale assieme ai nonni", "Laboratorio creativo per bambini.", "2026-12-28T15:00:00+01:00", "Collegiu"),
        ("vie-presepe", "Sulle vie del presepe", "Partenza dal centro Imparis, accompagnati dal coro Santa Usanna di Busachi.", "2027-01-03T15:30:00+01:00", "Centro Imparis"),
        ("befana", "Aspettando la Befana", "Intrattenimento per i bambini.", "2027-01-06T15:30:00+01:00", "Collegiu"),
    ]],
    {
        "id": "manual-lubinu-vampiri-tirrindo-2026",
        "title": "Presentazione del libro \"L'unica vera storia di vampiri\" di Paolo Lubinu",
        "description": "Rassegna Indielibri coordinata da Giovanni Fara di Catartica Edizioni: dialoga con l'autore Luana Farina Martinelli. "
                       "Seguono dibattito e cena sociale.",
        "start": "2026-12-17T18:30:00+01:00", "end": None,
        "location_name": "Circolo Tirrindò", "address_complete": "Via Masia 2, Sassari",
        "lat": 40.7268, "lon": 8.5590, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-comici-da-sbanco-2026",
        "title": "Comici da Sbanco – Facciamo la spesa con Pino e gli Anticorpi",
        "description": "Spettacolo comico tra i banchi del mercato. Ingresso libero. Con il Comune di Sassari.",
        "start": "2026-12-20T10:00:00+01:00", "end": "2026-12-20T14:00:00+01:00",
        "location_name": "Mercato Civico di Sassari", "address_complete": "Sassari",
        "lat": 40.7246, "lon": 8.5622, "moods": [TRAD, FOOD], "is_free": True, "price": None, "link": None,
    },
    # ---- third batch: Nataleinsieme #ViviCarbonia 2026 + Sassari/Olzai ----
    *[{
        "id": f"manual-carbonia-{key}",
        "title": title,
        "description": (desc + " " if desc else "") + "Nataleinsieme #ViviCarbonia 2026 (dal 4 dicembre al 6 gennaio).",
        "start": start, "end": end, "location_name": place, "address_complete": f"{place}, Carbonia",
        "lat": 39.1672, "lon": 8.5222, "moods": moods, "is_free": None, "price": None,
        "link": "https://www.carboniaturismo.it",
    } for key, title, desc, start, end, place, moods in [
        ("mercatini", "Mercatini di Natale", "Tutti i giorni dalle 10 alle 13 e dalle 16 alle 20.",
         "2026-12-08T10:00:00+01:00", "2027-01-06T20:00:00+01:00", "Via Manno", [TRAD, FOOD]),
        ("gala-sport", "Gran Galà dello Sport", "", "2026-12-18T16:00:00+01:00", None, "Teatro Centrale", [TRAD]),
        ("artisti-locali-1", "Concerto con artisti locali – prima serata",
         "Festeggiamenti per l'88° anniversario della città con un calice di spumante offerto ai presenti.",
         "2026-12-18T19:00:00+01:00", None, "Piazza Roma", [NIGHT]),
        ("tanka", "Antonio Tanka", "Spettacolo con fisarmonica e ballerine.", "2026-12-19T18:00:00+01:00", None, "Via Manno", [TRAD]),
        ("artisti-locali-2", "Concerto con artisti locali – seconda serata", "", "2026-12-19T19:00:00+01:00", None, "Piazza Roma", [NIGHT]),
        ("trenino", "Il Natale arriva nelle frazioni – trenino per bambini",
         "19 dicembre Is Gannaus, 20 dicembre Barbusi, 21 dicembre Cortoghiana, 22 dicembre Bacu Abis, 23 dicembre Serbariu.",
         "2026-12-19T00:00:00+01:00", "2026-12-23T22:00:00+01:00", "Frazioni di Carbonia", [TRAD]),
        ("candlelight", "Candlelight Ennio Morricone", "Due concerti: alle 17 e alle 20.",
         "2026-12-20T17:00:00+01:00", "2026-12-20T21:30:00+01:00", "Parrocchia di San Ponziano", [TRAD]),
        ("ride-gorilla", "Ride Gorilla", "Musica e spettacolo con Luca Martelli.", "2026-12-20T18:30:00+01:00", None, "Via Manno", [TRAD]),
        ("hercules", "Hercules – Il musical", "Imperial Dance & Fitness, 20 e 21 dicembre alle 20.30.",
         "2026-12-20T20:30:00+01:00", "2026-12-21T22:30:00+01:00", "Teatro Centrale", [TRAD]),
        ("villaggio-food", "Villaggio di Babbo Natale e Mercato del Food Europeo",
         "A cura di Top Events Group, 22 e 23 dicembre, in piazza Roma lato Torre Civica e parcheggi adiacenti.",
         "2026-12-22T00:00:00+01:00", "2026-12-23T23:00:00+01:00", "Piazza Roma", [FOOD, TRAD]),
        ("creedence", "Concerto dei Creedence Clearwater Revived feat. Johnny \"Guitar\" Williamson", "",
         "2026-12-22T20:30:00+01:00", None, "Piazza Roma", [NIGHT]),
        ("skaosss", "Concerto Skaosss", "", "2026-12-23T20:30:00+01:00", None, "Piazza Roma", [NIGHT]),
        ("christmas-day", "Christmas Day", "A cura di Angel Eventi.", "2026-12-25T17:00:00+01:00", None, "Piazza Roma", [TRAD]),
        ("gospel", "Concerto Gospel", "Maryland Gospel Voices.", "2026-12-25T19:30:00+01:00", None, "Teatro Centrale", [TRAD]),
        ("cartoon-tunz", "Cartoon Tunz", "A cura di Athena Eventi.", "2026-12-26T18:00:00+01:00", None, "Piazza Roma", [NIGHT]),
        ("elena-ciccu", "Spettacolo itinerante con Elena Ciccu", "Trampolieri, giocolieri, mangiafuoco e musica itinerante.",
         "2026-12-27T17:00:00+01:00", None, "Via Manno", [TRAD]),
        ("gipsy-kings", "Gipsy Kings Expérience – Patchay Reyes", "", "2026-12-27T20:30:00+01:00", None, "Piazza Roma", [NIGHT]),
        ("jazz", "Carbonia Jazz", "28 e 29 dicembre dalle 21.", "2026-12-28T21:00:00+01:00", "2026-12-29T23:30:00+01:00", "Teatro Centrale", [NIGHT]),
        ("capodanno", "Il Capodanno di Carbonia",
         "Radiolina Showcase, Big Mama Live Band, Claudio Cecchetto, Skin DJ set e after show con Dispe e Dancarinas.",
         "2026-12-31T21:00:00+01:00", None, "Piazza Roma", [NEWYEAR, NIGHT]),
        ("zirighiltaggia", "Concerto dei Zirighiltaggia", "", "2027-01-02T18:00:00+01:00", None, "Via Manno", [NIGHT, TRAD]),
        ("colpevoli", "Concerto de I Colpevoli – Live Music", "", "2027-01-03T18:00:00+01:00", None, "Via Manno", [NIGHT]),
        ("befana", "Festa della Befana", "In mattinata.", "2027-01-06T00:00:00+01:00", None, "Piazza Roma", [TRAD]),
        # from the programme of 16/12/2026; the site has only the second night of Hercules and the first day of the little train
        ("hercules-20", "Hercules – Il musical", "Imperial Dance & Fitness. Replica il 21 dicembre alle 20.30.", "2026-12-20T20:30:00+01:00", None, "Teatro Centrale", [TRAD]),
        ("trenino-barbusi", "Trenino di Natale a Barbusi", "Trenino per bambini.", "2026-12-20T00:00:00+01:00", None, "Barbusi", [TRAD]),
        ("trenino-cortoghiana", "Trenino di Natale a Cortoghiana", "Trenino per bambini.", "2026-12-21T00:00:00+01:00", None, "Cortoghiana", [TRAD]),
        ("trenino-bacu-abis", "Trenino di Natale a Bacu Abis", "Trenino per bambini.", "2026-12-22T00:00:00+01:00", None, "Bacu Abis", [TRAD]),
        ("trenino-serbariu", "Trenino di Natale a Serbariu", "Trenino per bambini.", "2026-12-23T00:00:00+01:00", None, "Serbariu", [TRAD]),
        ("magdaclan-circo", "MagdaClan – Circo contemporaneo", "Dal 26 al 29 dicembre: Gran Galà MagdaQueen (4 repliche), Shades of Resistance (1 replica) e concerto dal vivo.",
         "2026-12-26T00:00:00+01:00", "2026-12-29T23:59:00+01:00", "Grande Miniera di Serbariu", [TRAD]),
        ("riccardo-fogli", "Concerto di Riccardo Fogli", "", "2026-12-29T18:30:00+01:00", None, "Piazza Roma", [NIGHT]),
        ("aspettando-capodanno", "Aspettando Capodanno – Night Skinny e Brusco", "Dalle 21, con DJ set di Buster Emme e Dany P, Simonpietro e Piraz.",
         "2026-12-30T21:00:00+01:00", None, "Piazza Roma", [NIGHT]),
        ("magdaqueen-special", "Gran Galà MagdaQueen Special – edizione di Capodanno", "Circo contemporaneo con MagdaClan.",
         "2026-12-31T00:00:00+01:00", None, "Grande Miniera di Serbariu", [NEWYEAR, TRAD]),
        ("magdaclan-elogio", "MagdaClan – Elogio alla Noia", "Circo contemporaneo, 6 repliche dal 4 al 10 gennaio, escluso il 7.",
         "2027-01-04T00:00:00+01:00", "2027-01-10T23:59:00+01:00", "Grande Miniera di Serbariu", [TRAD]),
        ("schiaccianoci", "Storia di uno schiaccianoci – Batuca Dance", "", "2027-01-05T20:30:00+01:00", None, "Teatro Centrale", [TRAD]),
    ]],
    {
        "id": "manual-blitz-aperitivo-natale-2026",
        "title": "Aperitivo di Natale da Blitz",
        "description": "Degustazione vini delle Cantine Mario Bagella, degustazione dei panettoni artigianali Fiasconaro e musica dal vivo con Kya Carboni. Info 079 261050.",
        "start": "2026-12-19T17:00:00+01:00", "end": None,
        "location_name": "Blitz Home & Wedding", "address_complete": "Zona Industriale Predda Niedda, Strada 24, Sassari",
        "lat": 40.7420, "lon": 8.5250, "moods": [FOOD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-la-melina-natale-matto-2026",
        "title": "Quest'anno il Natale fa il matto – laboratorio per bambini",
        "description": "Laboratorio ludico musicale a cura di Daniela Simula per bambini e bambine dai 3 agli 8 anni: marionette parlanti, "
                       "giochi musicali e ritmici, piccole teatralizzazioni. Dalle 9 alle 13. Info e prenotazioni 351 868 2038.",
        "start": "2026-12-19T09:00:00+01:00", "end": "2026-12-19T13:00:00+01:00",
        "location_name": "La Melina – educazione in natura", "address_complete": "SV Mascrello 6, Sassari",
        "lat": 40.7350, "lon": 8.5900, "moods": [WILD, TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-aperitivi-rurali-olzai-2026",
        "title": "Aperitivi Rurali – ultima tappa a Olzai",
        "description": "Il giro degli Aperitivi Rurali del GAL BMG si chiude nella Casa Museo di Carmelo Floris: progetti da raccontare, "
                       "prodotti da assaggiare e un ultimo brindisi insieme.",
        "start": "2026-12-17T17:30:00+01:00", "end": None,
        "location_name": "Casa Museo Carmelo Floris", "address_complete": "Via S. Anastasio, Olzai",
        "lat": 40.1810, "lon": 9.1470, "moods": [FOOD, TRAD], "is_free": None, "price": None, "link": "https://galbmg.it",
    },
    # ---- fourth batch (16 Dec, night) ----
    {
        "id": "manual-zuralpark-discarica-2026",
        "title": "Zuralpark & Discarica Magazine: \"Mutate or Die\" con Rote Zora + live",
        "description": "Presentazione del libro \"Mutate or Die – In viaggio con la Mutoid Waste Company\" con l'autrice Rote Zora (Agenzia X). "
                       "A seguire live: Tenaglia (minaccia punk, Casteddu), Caino (agro oi!, Sassari), Canebot (acid, Marceddì), FCT (punk hc, Nuoro).",
        "start": "2026-12-18T19:00:00+01:00", "end": None,
        "location_name": "Bar Il Pino", "address_complete": "Via Napoli 209, Marrubiu",
        "lat": 39.7510, "lon": 8.6370, "moods": [NIGHT, TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-ratapignata-inout-2026",
        "title": "Ratapignata – Live Test",
        "description": "Anteprima in esclusiva del nuovo progetto discografico dei Ratapignata. Sardegna Concerti e Medinsard.",
        "start": "2026-12-30T21:00:00+01:00", "end": None,
        "location_name": "INOUT Musiclub", "address_complete": "Cagliari",
        "lat": 39.2238, "lon": 9.1217, "moods": [NIGHT], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-zikitikis-25-exma-2026",
        "title": "Zikitikis 25 – presentazione del doppio vinile \"Live a Cagliari\"",
        "description": "Un'occasione per incontrare i Zikitikis e presentare il doppio vinile dal vivo. Con Radio X e MIS.",
        "start": "2026-12-18T18:00:00+01:00", "end": None,
        "location_name": "Torretta di Radio X – EXMA", "address_complete": "Via San Lucifero 71, Cagliari",
        "lat": 39.2178, "lon": 9.1197, "moods": [NIGHT], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-ludica-chiaramonti-2026",
        "title": "LUDiCa 2026 – serata finale: la storia di Chiaramonti",
        "description": "Gli studenti del LUDiCa (Università di Cagliari) e della Scuola di storia digitale e pubblica dell'AIPH presentano il lavoro "
                       "svolto in paese e il portale dedicato alla storia di Chiaramonti. Incontro aperto a tutti, libero e gratuito.",
        "start": "2026-12-19T17:30:00+01:00", "end": None,
        "location_name": "Centro culturale Ciriaco Carru", "address_complete": "Via Bellini 2, Chiaramonti",
        "lat": 40.7490, "lon": 8.8180, "moods": [TRAD], "is_free": True, "price": None, "link": None,
    },
    {
        "id": "manual-om-unit-campidarte-2027",
        "title": "Samsara Beats: Om Unit – Acid Dub Studies Live",
        "description": "Om Unit con il liveset \"Acid Dub Studies\" e altri ospiti da annunciare. Ingresso gratuito.",
        "start": "2027-03-14T00:00:00+01:00", "end": None,
        "location_name": "Campidarte", "address_complete": "Agriturismo Campidarte, SS 128 km 3, Ussana", "lat": 39.3850, "lon": 9.0750, "moods": [NIGHT], "is_free": True, "price": None, "link": None,
    },
    {
        "id": "manual-campidarte-margine-2026",
        "title": "I festival hanno rotto il... margine? – Festival, territori, presìdi culturali",
        "description": "Secondo incontro su festival, territori e presìdi culturali, con pranzo. Dalle 10. Info 392 403 6094.",
        "start": "2026-12-20T10:00:00+01:00", "end": None,
        "location_name": "Campidarte", "address_complete": "Agriturismo Campidarte, SS 128 km 3, Ussana", "lat": 39.3850, "lon": 9.0750, "moods": [TRAD, FOOD], "is_free": None, "price": None, "link": "https://www.campidarte.org",
    },
    {
        "id": "manual-here-i-stay-2026",
        "title": "20 years of Here I Stay",
        "description": "Una giornata di concerti tra capannoni agricoli, murales e sculture in mezzo alla campagna: Zaatar (dj set), Peter Kernel, "
                       "Memorials, Läzar, Andrea Cherchi, Wasabi Sun, Jimmy Jaguar, Yallah, Venusbeast, Spiritual Machines e l'installazione audio/video di Nerostato.",
        "start": "2026-12-27T00:00:00+01:00", "end": None,
        "location_name": "Campidarte", "address_complete": "Agriturismo Campidarte, SS 128 km 3, Ussana", "lat": 39.3850, "lon": 9.0750, "moods": [NIGHT], "is_free": None, "price": None, "link": "https://www.campidarte.org",
    },
    {
        "id": "manual-sassari-gentrificadda-2026",
        "title": "Sassari Gentrificadda – workshop di drammaturgia e antropologia politica",
        "description": "A cura di Simone Azzu e Paolo D'Ascanio, dalle 16 alle 19. Progetto SHIP / Attraversa Menti con Fondazione di Sardegna.",
        "start": "2026-12-22T16:00:00+01:00", "end": "2026-12-22T19:00:00+01:00",
        "location_name": "Circolo Tirrindò", "address_complete": "Via Masia 2, Sassari",
        "lat": 40.7268, "lon": 8.5590, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-ebri-knight-jester-2026",
        "title": "Sardignitaly: Ebri Knight + Musalibre",
        "description": "Sardignitaly – suoni oltre confini presenta Ebri Knight, in apertura Musalibre.",
        "start": "2026-12-19T22:00:00+01:00", "end": None,
        "location_name": "Jester Club", "address_complete": "Via Roma 257, Cagliari",
        "lat": 39.2160, "lon": 9.1170, "moods": [NIGHT], "is_free": None, "price": None, "link": "https://www.instagram.com/jester_club/",
    },
    {
        "id": "manual-daytime-jetlag-castelsardo-2026",
        "title": "Daytime Jetlag a Castelsardo",
        "description": "Dalle 16 in piazza, ingresso libero. Line up: Fois – Gdifonte, Gigi Carbini, Federico Bonetti; voice Antonio Cantelmi. "
                       "Con Città di Castelsardo, Pro Loco e Black Events.",
        "start": "2026-12-27T16:00:00+01:00", "end": None,
        "location_name": "Piazza Nuova", "address_complete": "Piazza Nuova, Castelsardo",
        "lat": 40.9140, "lon": 8.7130, "moods": [NIGHT], "is_free": True, "price": None, "link": None,
    },
    {
        "id": "manual-zulu-jovine-tartaglia-cagliari-2026",
        "title": "'O Zulù & Kinky Sound con Valerio Jovine e Andrea Tartaglia",
        "description": "Due serate a Su Tzirculu (Associazione Arrexini): il 18 dicembre Tartaglia e Jovine, il 19 dicembre 'O Zulù con Jovine e Tartaglia.",
        "start": "2026-12-18T00:00:00+01:00", "end": "2026-12-19T23:30:00+01:00",
        "location_name": "Su Tzirculu", "address_complete": "Via Molise 58, Cagliari",
        "lat": 39.2390, "lon": 9.1260, "moods": [NIGHT], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-inna-one-vibe-orti-2026",
        "title": "Inna One Vibe: Mellow Mood, Lion D, Forelock, KG Man",
        "description": "Backed by DJ Papa Dome, opening act Original Sound, dj set Orto Tropicale Selection. "
                       "Alle 17.30 talk di presentazione della mostra fotografica \"Paradiso in concessione\" di Alessandro Mirai. Ingresso gratuito, dalle 17. Natale a Sassari.",
        "start": "2026-12-18T17:00:00+01:00", "end": None,
        "location_name": "Orti di San Pietro", "address_complete": "Sassari",
        "lat": 40.7330, "lon": 8.5530, "moods": [NIGHT], "is_free": True, "price": None, "link": None,
    },
    {
        "id": "manual-natale-nei-fenici-2026",
        "title": "Natale nei Fenici",
        "description": "Un viaggio tra tradizioni, cultura e territorio: l'itinerario natalizio nell'Unione dei Comuni dei Fenici, "
                       "a Palmas Arborea, Santa Giusta, Siamaggiore, Solarussa e Villaurbana.",
        "start": "2026-12-08T00:00:00+01:00", "end": "2026-12-30T23:00:00+01:00",
        "location_name": "Unione dei Comuni dei Fenici", "address_complete": "Santa Giusta",
        "lat": 39.8800, "lon": 8.6100, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-jingle-jam-sala-2026",
        "title": "Jingle Jam – jam session di Natale a S'ALA",
        "description": "La consueta jam session di fine anno aperta a tutti: danza, musica, improvvisazione e un brindisi per farsi gli auguri. "
                       "S'ALA Formazione, progetto Garage Sperimentale con Fondazione di Sardegna.",
        "start": "2026-12-20T19:00:00+01:00", "end": None,
        "location_name": "S'ALA – spazio per artisti", "address_complete": "Sassari",
        "lat": SASSARI[0], "lon": SASSARI[1], "moods": [NIGHT, TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-fiera-libro-nuoro-2026",
        "title": "Un'isola e i suoi libri – Fiera regionale del libro",
        "description": "Editori da tutta la Sardegna con l'Associazione Editori Sardi, nei nuovi spazi dell'Ex Artiglieria di Nuoro: 31 realtà editoriali e 32 appuntamenti tra incontri, laboratori e spettacoli. Tutti i giorni dalle 9:30 alle 20:30.",
        "start": "2026-12-17T10:30:00+01:00", "end": "2026-12-19T20:30:00+01:00",
        "location_name": "Ex Artiglieria", "address_complete": "Viale Sardegna, Nuoro",
        "lat": 40.3213, "lon": 9.3300, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": 'manual-capodanno-cagliari-negrita-2027', "title": 'Capodanno diffuso a Cagliari: Negrita',
        "description": 'Notte di San Silvestro in più piazze: Moses in apertura, Negrita e dj set a Largo Carlo Felice e piazza Yenne; Mr Fantasy in piazza Santa Croce, Dancalia in piazza Garibaldi, Patrick Atzori & The Crazy Slivers in piazza San Cosimo. Ingresso libero.',
        "start": '2026-12-31T21:30:00+01:00', "end": None,
        "location_name": 'Largo Carlo Felice – Piazza Yenne', "address_complete": 'Largo Carlo Felice, Cagliari',
        "lat": 39.2167, "lon": 9.111, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-roy-paci-castelsardo-2026', "title": 'Roy Paci & Aretuska a Castelsardo',
        "description": 'Concerto in piazza per il Natale e Capodanno di Castelsardo. Ingresso libero.',
        "start": '2026-12-26T22:00:00+01:00', "end": None,
        "location_name": 'Piazza del Novecentenario', "address_complete": 'Piazza del Novecentenario, Castelsardo',
        "lat": 40.914, "lon": 8.713, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-tiromancino-stintino-2026', "title": 'Tiromancino a Stintino',
        "description": 'Concerto in piazza alle 21:00, preceduto alle 20:30 dai fuochi musicali e seguito dal dj set. Ingresso libero.',
        "start": '2026-12-28T21:00:00+01:00', "end": None,
        "location_name": 'Piazza dei 45', "address_complete": 'Piazza dei 45, Stintino',
        "lat": 40.938, "lon": 8.224, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-zarrillo-la-maddalena-2026', "title": 'Michele Zarrillo a La Maddalena',
        "description": 'Concerto in piazza aspettando il Capodanno. Ingresso libero.',
        "start": '2026-12-29T22:00:00+01:00', "end": None,
        "location_name": 'Piazza Umberto I', "address_complete": 'Piazza Umberto I, La Maddalena',
        "lat": 41.214, "lon": 9.408, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-leo-gassmann-carbonia-2026', "title": 'Leo Gassmann a Carbonia',
        "description": 'Concerto in piazza la sera del 30 dicembre, aspettando il Capodanno con Skin. Ingresso libero.',
        "start": '2026-12-30T22:00:00+01:00', "end": None,
        "location_name": 'Piazza Roma', "address_complete": 'Piazza Roma, Carbonia',
        "lat": 39.167, "lon": 8.522, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-dorgali-2027', "title": 'Capodanno a Dorgali: Mr Rain',
        "description": "Concerto di Mr Rain, fuochi d'artificio e dj set per salutare il 2027. Ingresso libero.",
        "start": '2026-12-31T22:00:00+01:00', "end": None,
        "location_name": 'Arena Eventi di Mesaustu', "address_complete": 'Mesaustu, Dorgali',
        "lat": 40.292, "lon": 9.587, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-capoterra-2027', "title": 'Capodanno a Capoterra: Paolo Noise e Prezioso',
        "description": 'Festa di San Silvestro con Paolo Noise e il dj set di Prezioso. Ingresso libero.',
        "start": '2026-12-31T22:00:00+01:00', "end": None,
        "location_name": 'Piazza Liori', "address_complete": 'Piazza Liori, Capoterra',
        "lat": 39.176, "lon": 8.972, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-beers-bikes-perfugas-2026', "title": 'Beers & Bikes – Birras e bitzicletas',
        "description": "Tour in bici di circa 20 km (4 ore) nella Foresta Pietrificata dell'Anglona: chiesa di San Giorgio a Perfugas, Su Rughefissu a Bulzi, pausa caffè a Laerru, Monte Santu Selvadore e rientro con degustazione di birre artigianali. 50 € con bici propria, 75 € con e-bike a noleggio. Info: Antonio Sotgiu (guida GAE) 340 721 3116.",
        "start": '2026-12-28T09:00:00+01:00', "end": '2026-12-28T14:00:00+01:00',
        "location_name": "S'Ard Brewery – Birrifitzìu", "address_complete": 'Perfugas',
        "lat": 40.8325, "lon": 8.883, "moods": [WILD, FOOD], "is_free": False, "price": 50, "link": 'https://www.instagram.com/sard_brewery_birrifitziu/',
    },
    {
        "id": 'manual-voyage-siddi-2026', "title": 'Voyage – Quando la musica incontra il Nuraghe Sa Fogaia',
        "description": 'Il racconto del viaggio: mostra fotografica e proiezioni video dello spettacolo musicale di Cristian Marcia (Associazione Sardegna in Musica) sul Parco di Sa Fogaia e il territorio di Siddi. Ingresso libero con aperitivo finale.',
        "start": '2026-12-20T11:30:00+01:00', "end": None,
        "location_name": 'Museo Casa Steri', "address_complete": 'Siddi',
        "lat": 39.6735, "lon": 8.888, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/coopvillasilli/',
    },
    {
        "id": 'manual-futuro-interiore-sassari-2026', "title": 'Futuro interiore – mostra al Padiglione Tavolara',
        "description": 'Mostra a cura di Cristiana Collu con gli archivi di Leonardo Boscani, Giusy Calia, Aldo Contini, Pastorello e Josephine Sassu (AR/S – Arte Condivisa in Sardegna, Fondazione di Sardegna). Inaugurazione sabato 19 dicembre alle 18, aperta fino al 18 aprile 2027. Ingresso libero.',
        "start": '2026-12-19T18:00:00+01:00', "end": '2027-04-18T19:00:00+02:00',
        "location_name": 'Padiglione Tavolara – Giardini Pubblici', "address_complete": 'Giardini Pubblici, Sassari',
        "lat": 40.724, "lon": 8.564, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/contemporaneatalks/',
    },
    {
        "id": 'manual-passato-prossimo-sassari-2026', "title": 'Passato prossimo – incontro con Chiara Camoni e Cecilia Canziani',
        "description": "Incontro con l'artista e la curatrice del Padiglione Italia alla 61ª Biennale di Venezia, nell'ambito di AR/S – Arte Condivisa in Sardegna. Ingresso libero.",
        "start": '2026-12-18T18:00:00+01:00', "end": None,
        "location_name": 'Fondazione di Sardegna', "address_complete": 'Via Carlo Alberto 7, Sassari',
        "lat": 40.7262, "lon": 8.56, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/contemporaneatalks/',
    },
    {
        "id": 'manual-street-beat-cagliari-2027', "title": 'Street Beat Festival con Paolino Paperino Band',
        "description": 'Torna lo Street Beat Festival, punk e underground a Cagliari, con la Paolino Paperino Band. Ospiti e orari in aggiornamento.',
        "start": '2027-02-27T21:00:00+01:00', "end": None,
        "location_name": 'Cagliari (luogo da confermare)', "address_complete": 'Cagliari',
        "lat": 39.2238, "lon": 9.1217, "moods": [NIGHT], "is_free": False, "price": None, "link": 'https://www.instagram.com/streetbeatfestival/',
    },
    {
        "id": 'manual-mostra-janas-cagliari-2026', "title": 'JANAS – Vivere, credere, morire nella Sardegna preistorica',
        "description": 'Mostra archeologica esperienziale (CeSim, a cura di Giuseppa Tanda e Luca Doro) sulla Sardegna tra Neolitico ed Età del Bronzo, con una sezione sui diciotto monumenti del sito seriale UNESCO delle Domus de Janas. Ingresso gratuito: lunedì-giovedì 9-13, venerdì-domenica 9-13 e 16-20.',
        "start": '2026-12-12T10:00:00+01:00', "end": '2027-01-31T19:00:00+01:00',
        "location_name": "Fiera di Cagliari – Padiglione dell'Agricoltura", "address_complete": 'Viale Armando Diaz 221, Cagliari',
        "lat": 39.2085, "lon": 9.128, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/domusdejanas_unesco/',
    },
    {
        "id": 'manual-barrakkas-semestene-2027', "title": 'Barràkkas – Il rifugio del fuoco',
        "description": "Laboratorio residenziale con DEM x Foghiles: cinque giorni per costruire insieme una fornace a legna e modellare l'argilla ispirandosi alla Dea Madre. Richieste di partecipazione dal 13 dicembre al 4 gennaio (modulo al link in bio di @demdemonio).",
        "start": '2027-02-17T10:00:00+01:00', "end": '2027-02-21T18:00:00+01:00',
        "location_name": 'Semèstene', "address_complete": 'Semestene',
        "lat": 40.399, "lon": 8.724, "moods": [TRAD, WILD], "is_free": False, "price": None, "link": 'https://www.instagram.com/demdemonio/',
    },
    {
        "id": 'manual-filindeu-sassari-2026', "title": 'Filindeu: arte e tradizione sarda',
        "description": 'Incontro pratico e teorico sulla pasta più rara al mondo con Luca Floris, originario di Nuoro: dimostrazione, storia e curiosità, poi pranzo alle 13 con su filindeu. Posti limitati, prenotazione obbligatoria: WhatsApp 349 409 8352.',
        "start": '2026-12-19T10:00:00+01:00', "end": '2026-12-19T15:00:00+01:00',
        "location_name": 'La Casa del Forno – home restaurant', "address_complete": 'S.V. Badde Pedrosa 37, Sassari',
        "lat": 40.7, "lon": 8.5, "moods": [FOOD, TRAD], "is_free": False, "price": None, "link": 'https://www.instagram.com/idolcidiadri/',
    },
    {
        "id": 'manual-gheisi-fest-siris-2026', "title": 'Gheisi Fest',
        "description": 'Il tradizionale festival natalizio punk e rock di Siris: Abduction, Ahead Astern, C4, Enzo Citrulli, Collapse, Crobu, Daerke, Float, G.O.R.E., G.O.N.Z.O.L.A., The Wrestlers e dj set Les Incompedance.',
        "start": '2026-12-26T18:00:00+01:00', "end": None,
        "location_name": 'Siris', "address_complete": 'Siris',
        "lat": 39.712, "lon": 8.775, "moods": [NIGHT], "is_free": False, "price": None, "link": 'https://www.instagram.com/sa_scena/',
    },
    {
        "id": 'manual-presidio-memoria-gavoi-2026', "title": 'Presidio della memoria: per non dimenticare – inaugurazione',
        "description": 'Concorso e circuito di arti visive del CEAS Gusana Gavoi al Museo del Fiore Sardo, dove è aperta anche la mostra di Domenico Marongiu (martedì e venerdì 10-13, domenica 10-13 e 15-18). Il calendario di Natale del paese indica le 18:00: conviene verificare l\'orario.',
        "start": '2026-12-23T17:00:00+01:00', "end": None,
        "location_name": 'Museo del Fiore Sardo', "address_complete": 'Via Margherita 9, Gavoi',
        "lat": 40.1617, "lon": 9.1944, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/ccn.gavoi/',
    },
    {
        "id": 'manual-disorquestra-picaflores-sassari-2026', "title": 'Disorquestra Picaflores – un concerto tropicale',
        "description": 'Bulls and Buffaloes presenta la Disorchestra con Los Picaflores de la Isla. Ingresso 15 € + prevendita, posti limitati, biglietti su TicketSMS. Info 340 572 3819.',
        "start": '2026-12-26T20:30:00+01:00', "end": None,
        "location_name": 'Teatro Civico di Sassari', "address_complete": 'Palazzo di Città, Corso Vittorio Emanuele II, Sassari',
        "lat": 40.7268, "lon": 8.5615, "moods": [NIGHT], "is_free": False, "price": 15, "link": 'https://www.instagram.com/giusebulls/',
    },
    {
        "id": 'manual-ballate-guardie-ladri-nuoro-2026', "title": 'Ballate di guardie e ladri – Flavio Soriga e Matteo Leone',
        "description": 'Reading sulla breve storia del giallo sardo anni Zero, tra libri Made in Sardinia, Camilleri e Montalbán, con il cantautore tabarchino Matteo Leone. Dicembre Letterario. Ingresso gratuito su prenotazione (Eventbrite).',
        "start": '2026-12-17T18:30:00+01:00', "end": None,
        "location_name": 'ExMè', "address_complete": 'Piazza Mameli, Nuoro',
        "lat": 40.3205, "lon": 9.332, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/flavio_soriga/',
    },
    {
        "id": 'manual-musica-cinema-cagliari-2026', "title": 'Musica per il cinema – workshop con Stefano Caprioli',
        "description": "Workshop gratuito con il compositore Stefano Caprioli: aneddoti dal set, analisi di scene e colonne sonore, giochi d'ascolto e composizione dal vivo, con Q&A finale. Prenotazione obbligatoria su associazionefulviofo.it.",
        "start": '2026-12-19T16:00:00+01:00', "end": '2026-12-19T18:00:00+01:00',
        "location_name": 'Associazione Fulvio Fo', "address_complete": 'Via Falzarego 35, Cagliari',
        "lat": 39.229, "lon": 9.13, "moods": [CINEMA], "is_free": True, "price": None, "link": 'https://www.associazionefulviofo.it',
    },
    {
        "id": 'manual-anglona-photocontest-2026', "title": 'Anglona PhotoContest – premiazione 9ª edizione',
        "description": "Premiazione del concorso fotografico sull'Anglona: 31 partecipanti e 193 scatti, si scoprono le foto del calendario 2027. Alle 18:00. Conferma la partecipazione al 349 777 7103.",
        "start": '2026-12-18T18:00:00+01:00', "end": None,
        "location_name": 'MAP – Museo di Perfugas', "address_complete": 'Perfugas',
        "lat": 40.8325, "lon": 8.883, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/galanglonacoros/',
    },
    {
        "id": 'manual-folle-citta-cagliari-2026', "title": 'Folle città – mostra fotografica di Fiorella Sanna',
        "description": "La città fuori copione: serie fotografica tra poesia, ironia e insolite scene di quotidianità. Inaugurazione con brindisi insieme all'autrice.",
        "start": '2026-12-22T18:00:00+01:00', "end": None,
        "location_name": 'Bar Florio', "address_complete": 'Villanova, Cagliari',
        "lat": 39.219, "lon": 9.119, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/bar_florio/',
    },
    {
        "id": 'manual-dae-chentina-florinas-2026', "title": 'Dae Chentina in Chentina – XX edizione',
        "description": 'Rinviata per maltempo dal 19 al 27 dicembre, dalle 18:00: possibili variazioni di orario, verifica con gli organizzatori. Vino, tradizione e convivialità in ogni calice: festa in piazza del Popolo con i produttori locali, dj set Flowers e lo stand del comitato di San Francesco 2027 (castagne, patatine a spirale, bevande calde). In piazza Umberto apre «A sa Fiolinesa», mostra di abiti tradizionali. Servizio bus da Sassari e Usini: 391 739 9653.',
        "start": '2026-12-27T18:00:00+01:00', "end": None,
        "location_name": 'Piazza del Popolo', "address_complete": 'Florinas',
        "lat": 40.649, "lon": 8.663, "moods": [FOOD, TRAD], "is_free": False, "price": None, "link": 'https://www.instagram.com/dae_chentina_in_chentina/',
    },
    {
        "id": "manual-a-sa-fiolinesa-florinas-2026", "title": "A sa Fiolinesa – mostra di abiti tradizionali",
        "description": "Rinviata per maltempo dal 19 al 27 dicembre, dalle 18:00: possibili variazioni di orario, verifica con gli organizzatori. 2ª mostra di abiti tradizionali a cura di Daniela Mercurio e Sartoria Fois, con i costumi di Castelsardo, Dorgali, Nule e Benetutti. In occasione di Dae Chentina in Chentina. Servizio bus da Sassari e Usini: 391 739 9653.",
        "start": "2026-12-27T18:00:00+01:00", "end": None,
        "location_name": "Piazza Umberto", "address_complete": "Piazza Umberto, Florinas",
        "lat": 40.6495, "lon": 8.6625, "moods": [TRAD], "is_free": True, "price": None, "link": "https://www.instagram.com/sartoriafois/",
    },
    {
        "id": 'manual-cinnamon-rolls-sorso-2027', "title": 'Workshop Cinnamon Rolls con Manu',
        "description": 'Una mattinata slow per impastare, arrotolare e sfornare le girelle alla cannella con Manuela Piras, e gustarle ancora calde. Circa 2 ore, 40 € a persona, minimo 8 partecipanti. Prenotazioni: 340 380 0364 o in direct.',
        "start": '2027-01-16T11:00:00+01:00', "end": '2027-01-16T13:00:00+01:00',
        "location_name": 'Su Giardinu', "address_complete": 'Sorso',
        "lat": 40.799, "lon": 8.577, "moods": [FOOD], "is_free": False, "price": 40, "link": 'https://www.instagram.com/sugiardinu.experience/',
    },
    {
        "id": 'manual-dance-craze-nuoro-2026', "title": 'Dance Craze – Sardinian Ska Revival',
        "description": 'Ska natalizio a Nuoro con i Dance Craze, tributo 2 Tone. Stay rude!',
        "start": '2026-12-18T21:30:00+01:00', "end": None,
        "location_name": 'The Building', "address_complete": 'Via Gialeto 2, Nuoro',
        "lat": 40.318, "lon": 9.329, "moods": [NIGHT], "is_free": False, "price": None, "link": 'https://www.instagram.com/dancecraze2tone/',
    },
    {
        "id": 'manual-wired-paolo-mura-nuoro-2026', "title": 'WIRED – a me gli occhi! Personale di Paolo Mura',
        "description": "Sculture in filo di ferro, con incursioni di lana, ceramica, cartapesta e cemento: prima personale a Nuoro di Paolo Mura, a cura dell'Associazione Culturale Madriche. Vernissage venerdì 18 dicembre alle 17.30; aperta dal lunedì al sabato 17.30-20.30 (esclusi i festivi).",
        "start": '2026-12-18T17:30:00+01:00', "end": '2027-01-05T20:30:00+01:00',
        "location_name": 'Associazione Culturale Madriche', "address_complete": 'Piazza San Giovanni 20, Nuoro',
        "lat": 40.3215, "lon": 9.3305, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/associazionemadriche/',
    },
    {
        "id": 'manual-bazart-natale-sassari-2026', "title": 'Bazart di Natale',
        "description": 'Market natalizio di artigianə e artistə indipendenti: handmade e idee regalo, ospitato anche nello studio di Viviana Zanazzi. Dalle 10 alle 20, ingresso gratuito.',
        "start": '2026-12-19T10:00:00+01:00', "end": '2026-12-20T20:00:00+01:00',
        "location_name": 'Latob Club Cre-attivo', "address_complete": 'Via al Carmine 5A/7, Sassari',
        "lat": 40.7275, "lon": 8.559, "moods": [TRAD], "is_free": True, "price": None, "link": 'https://www.instagram.com/radici_vintage/',
    },
    {
        "id": 'manual-fascino-troppo-ilisso-2026', "title": 'Il fascino del troppo – laboratorio di sartoria con Desacrè',
        "description": 'Laboratorio per adulti ispirato alla mostra «Edina Altara. Una fantasia moderna»: una borsa kiss-lock con stoffe, merletti e passamanerie di recupero. Due lezioni da 3 ore (21 e 22 dicembre, 15.30-18.30), 40 € materiali inclusi, max 15 persone. Prenotazione obbligatoria: 0784 31551, spazioilisso@spazioilisso.it.',
        "start": '2026-12-21T15:30:00+01:00', "end": '2026-12-22T18:30:00+01:00',
        "location_name": 'Spazio Ilisso', "address_complete": 'Via Brofferio 23, Nuoro',
        "lat": 40.321, "lon": 9.33, "moods": [TRAD], "is_free": False, "price": 40, "link": 'https://www.instagram.com/spazioilisso/',
    },
    {
        "id": 'manual-barbagia-winter-comici-nuoro-2026', "title": 'Barbagia Winter Event – A Nuoro si ride',
        "description": "Serata di comicità sarda al Barbagia Winter Event: sul palco Cristiano Del Rio, Giuseppe Masia, Pino e gli Anticorpi e Benito Urgu. Presentano Giuliano Marongiu, Tangianu Bande e Longu. Ingresso libero. Area aperta dalle 15:00 all'1:30; orario dello spettacolo da confermare.",
        "start": '2026-12-27T21:00:00+01:00', "end": '2026-12-27T23:59:00+01:00',
        "location_name": 'Loc. Sa Terra Mala (Campi Neri)', "address_complete": 'Via Kandinskij / Viale Sardegna 1, Nuoro',
        "lat": 40.3275, "lon": 9.3215, "moods": [NIGHT], "is_free": True, "price": None, "link": 'https://www.instagram.com/barbagiawinterevent/',
    },
    {
        "id": "manual-barbagia-winter-ballos-cantos-nuoro-2026",
        "title": "Barbagia Winter Event – Ballos & Cantos",
        "description": "Una serata di gruppi folk da tutta la Sardegna, tra costumi, canti e balli: Orosei, Torpè, Nuoro con S'Arbore e Valledoria. "
                       "Con Ballade Ballade Bois, Fantasias de Ballos e Giampaolo Piredda alla fisarmonica. Presenta Giuliano Marongiu. "
                       "Luna park, gonfiabili, street food e bar dalle 15:00, musica e balli dalle 16:00, fino all'1:30. Ingresso libero.",
        "start": "2026-12-28T16:00:00+01:00", "end": None,
        "location_name": "Loc. Sa Terra Mala (Campi Neri)", "address_complete": "Via Kandinskij / Viale Sardegna 1, Nuoro",
        "lat": 40.3275, "lon": 9.3215, "moods": [TRAD, NIGHT], "is_free": True, "price": None,
        "link": "https://www.instagram.com/barbagiawinterevent/",
    },
    {
        "id": "manual-war-is-over-war-is-on-nuoro-2026",
        "title": "War is over, war is on. Santiago Sierra – Pratobello 1969",
        "description": "Due mostre sulla resistenza: la ricerca dell'artista Santiago Sierra incontra la memoria della rivolta pacifica di Pratobello, "
                       "a Orgosolo, nel 1969. Fotografie, video, documenti storici e testimonianze. A cura di Efisio Carbone e Ida Pisani, progetto ISRE. "
                       "Inaugurazione giovedì 17 dicembre alle 18:00; visitabile fino al 28 marzo 2027.",
        "start": "2026-12-17T18:00:00+01:00", "end": "2027-03-28T23:59:00+02:00",
        "location_name": "Museo della Vita e delle Tradizioni Popolari Sarde", "address_complete": "Via Mereu 56, Nuoro",
        "lat": 40.3166, "lon": 9.3353, "moods": [TRAD], "is_free": None, "price": None,
        "link": "https://www.instagram.com/isresardegna/",
    },
    {
        "id": 'manual-capodanno-oristano-2027', "title": 'Capodanno a Oristano: Giusy Ferreri',
        "description": 'Capodanno in piazza con il concerto di Giusy Ferreri. Ingresso libero.',
        "start": '2026-12-31T22:00:00+01:00', "end": None,
        "location_name": 'Piazza Roma', "address_complete": 'Piazza Roma, Oristano',
        "lat": 39.9036, "lon": 8.5917, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-nuoro-2027', "title": 'Capodanno a Nuoro: Zero Assoluto',
        "description": "Gli Zero Assoluto salutano il 2027 in piazza Italia, con il conto alla rovescia e il format Nostalgia '90. Dalle 22:30 alle 2:05. Ingresso libero.",
        "start": '2026-12-31T22:30:00+01:00', "end": "2027-01-01T02:05:00+01:00",
        "location_name": 'Piazza Italia', "address_complete": 'Piazza Italia, Nuoro',
        "lat": 40.3209, "lon": 9.3297, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-bosa-2027', "title": 'Capodanno a Bosa: EroCaddeo',
        "description": "Concerto di EroCaddeo, fuochi d'artificio con vista sul castello Malaspina e Share the Love Band (omaggio a Cesare Cremonini). Ingresso libero.",
        "start": '2026-12-31T22:00:00+01:00', "end": None,
        "location_name": 'Piazza Dante', "address_complete": 'Piazza Dante, Bosa',
        "lat": 40.2984, "lon": 8.498, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-tortoli-2027', "title": 'Capodanno a Tortolì: J-Ax',
        "description": 'Capodanno in piazza Rinascita con il concerto di J-Ax. Ingresso libero.',
        "start": '2026-12-31T22:00:00+01:00', "end": None,
        "location_name": 'Piazza Rinascita', "address_complete": 'Piazza Rinascita, Tortolì',
        "lat": 39.9269, "lon": 9.6577, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-barisardo-2027', "title": 'Capodanno in piazza a Bari Sardo: Fred De Palma',
        "description": 'Festa di fine anno anticipata al 27 dicembre con il concerto di Fred De Palma. Ingresso libero.',
        "start": '2026-12-27T22:00:00+01:00', "end": None,
        "location_name": 'Piazza Repubblica', "address_complete": 'Piazza Repubblica, Bari Sardo',
        "lat": 39.8417, "lon": 9.6464, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-assemini-2027', "title": 'Aspettando Capodanno ad Assemini: Fabri Fibra',
        "description": 'Concerto pre-Capodanno di Fabri Fibra allo stadio Santa Lucia. Controlla sul sito del Comune di Assemini se serve la prenotazione.',
        "start": '2026-12-29T22:00:00+01:00', "end": None,
        "location_name": 'Stadio Comunale Santa Lucia', "address_complete": 'Stadio Santa Lucia, Assemini',
        "lat": 39.2898, "lon": 8.9989, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-sassari-2027', "title": 'Capodanno a Sassari: Zucchero e Salmo',
        "description": 'Capodanno in piazzale Segni con i concerti di Zucchero e Salmo. Ingresso libero.',
        "start": '2026-12-31T22:00:00+01:00', "end": None,
        "location_name": 'Piazzale Segni', "address_complete": 'Piazzale Segni, Sassari',
        "lat": 40.7238, "lon": 8.564, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-carbonia-2027', "title": 'Capodanno a Carbonia: Claudio Cecchetto e Skin',
        "description": 'La notte di San Silvestro in piazza Roma con Claudio Cecchetto e il dj set di Skin. Ingresso libero.',
        "start": '2026-12-31T22:00:00+01:00', "end": None,
        "location_name": 'Piazza Roma', "address_complete": 'Piazza Roma, Carbonia',
        "lat": 39.1672, "lon": 8.5218, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": 'manual-capodanno-lamaddalena-2027', "title": 'Capodanno a La Maddalena: Umberto Smaila e Mania 90',
        "description": 'Grande party di Capodanno in piazza Umberto I con Umberto Smaila e Mania 90. Ingresso libero.',
        "start": '2026-12-31T22:00:00+01:00', "end": None,
        "location_name": 'Piazza Umberto I', "address_complete": 'Piazza Umberto I, La Maddalena',
        "lat": 41.2136, "lon": 9.4066, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
        "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf',
    },
    {
        "id": "manual-ugo-la-pietra-man-2026",
        "title": "Ugo La Pietra. Domus, Domo – mostra al MAN",
        "description": "Personale di Ugo La Pietra curata da Gabi Scardi: circa 80 opere dal 1960 a oggi tra acrilici, ceramiche, arazzi, installazioni, disegni e film d'artista. Orari 10-19, lunedì chiuso.",
        "start": "2026-11-27T10:00:00+01:00", "end": "2027-03-07T19:00:00+01:00",
        "location_name": "MAN – Museo d'arte provincia di Nuoro", "address_complete": "Via Sebastiano Satta 27, Nuoro",
        "lat": 40.3215, "lon": 9.3300, "moods": [TRAD], "is_free": False, "price": None,
        "link": "https://www.arte.it/calendario-arte/nuoro/mostra-ugo-la-pietra-domus-domo-104788",
    },
    {
        "id": "manual-ogulone-ottana-2027",
        "title": "S'Ogulone de Sant'Antoni – Ottana",
        "description": "Il grande falò di Sant'Antonio Abate a Ottana: benedizione del fuoco, pane votivo e prima uscita delle maschere di Boes, Merdules e Filonzana, con balli e cena in piazza.",
        "start": "2027-01-16T16:00:00+01:00", "end": "2027-01-16T23:59:00+01:00",
        "location_name": "Ottana", "address_complete": "Ottana (NU)",
        "lat": 40.2348, "lon": 9.0447, "moods": [TRAD], "is_free": True, "price": None,
        "link": "https://www.sardegnaturismo.it/it/eventi/sogulone-de-santantoni",
    },
    {
        "id": "manual-fuochi-mamoiada-2027",
        "title": "Fuochi di Sant'Antonio e prima uscita dei Mamuthones – Mamoiada",
        "description": "A Mamoiada si accendono i falò di Sant'Antonio Abate nei rioni e Mamuthones e Issohadores fanno la prima uscita dell'anno: inizia il Carnevale. Date indicative, da confermare sul programma ufficiale.",
        "start": "2027-01-16T18:00:00+01:00", "end": "2027-01-17T23:59:00+01:00",
        "location_name": "Mamoiada", "address_complete": "Mamoiada (NU)",
        "lat": 40.2148, "lon": 9.2826, "moods": [TRAD], "is_free": True, "price": None,
        "link": "https://www.sardegnaturismo.it/it/node/288041",
    },
    {
        "id": "manual-faidu-marshmallow-bag-2027",
        "title": "Workshop Marshmallow Bag con Faidu Handmade",
        "description": "Due ore di laboratorio guidato per creare una borsa soffice e d'effetto con le tue mani, scatti fotografici e una dolce merenda. "
                       "Quota 60 € (minimo 8 persone), si può regalare con un buono. Info e posti: WhatsApp Rossella 389 151 2127. "
                       "A Sorso, in una location accogliente.",
        "start": "2027-01-15T17:00:00+01:00", "end": "2027-01-15T19:00:00+01:00",
        "location_name": "Sorso", "address_complete": "Sorso",
        "lat": 40.7990, "lon": 8.5770, "moods": [TRAD], "is_free": False, "price": 60, "link": None,
    },
    *[{
        "id": f"manual-marchin-ostricas-{key}",
        "title": "The Marchin' Ostricas – banda di strada",
        "description": f"Parata musicale itinerante per le vie di Sassari con Theatre en vol e Royal Circus Ostrica: {when}. Natale a Sassari.",
        "start": start, "end": None, "location_name": place, "address_complete": f"{place}, Sassari",
        "lat": lat, "lon": lon, "moods": [TRAD, NIGHT], "is_free": True, "price": None, "link": None,
    } for key, when, start, place, lat, lon in [
        ("18dic", "partenza alle 18 da piazza d'Italia", "2026-12-18T18:00:00+01:00", "Piazza d'Italia", 40.7253, 8.5605),
        ("23dic", "partenza alle 10.30 dall'Emiciclo Garibaldi", "2026-12-23T10:30:00+01:00", "Emiciclo Garibaldi", 40.7262, 8.5588),
    ]],
    {
        "id": "manual-energie-patrimonio-cagliari-2026",
        "title": "Conferenza: Energie rinnovabili e tutela del patrimonio culturale",
        "description": "Con Barbara De Nicolo (ingegnere, Centro Studi Identità e Memoria) e Antonio Sannio (ingegnere, esperto in valutazione "
                       "di impatto sul patrimonio). Nell'ambito della mostra archeologica esperienziale \"Janas – Vivere, credere, morire nella Sardegna preistorica\".",
        "start": "2026-12-19T18:00:00+01:00", "end": None,
        "location_name": "Fiera di Cagliari – Padiglione L", "address_complete": "Viale Armando Diaz 221, Cagliari",
        "lat": 39.2085, "lon": 9.1250, "moods": [TRAD], "is_free": None, "price": None, "link": None,
    },
    {
        "id": "manual-muro-del-canto-sarroch-2026",
        "title": "Il Muro del Canto in concerto",
        "description": "Concerto in piazza a Sarroch con MIS – Made in Island Sound.",
        "start": "2026-12-26T19:00:00+01:00", "end": None,
        "location_name": "Piazza Repubblica", "address_complete": "Piazza Repubblica, Sarroch",
        "lat": 39.0670, "lon": 9.0100, "moods": [NIGHT], "is_free": None, "price": None, "link": None,
    },
    *[{
        "id": f"manual-cagliari-{key}",
        "title": title, "description": (desc + " " if desc else "") + "Natale a Cagliari, i consigli del Lazzaretto di Cagliari.",
        "start": start, "end": end, "location_name": place, "address_complete": f"{place}, Cagliari",
        "lat": lat, "lon": lon, "moods": moods, "is_free": None, "price": None, "link": "https://www.lazzarettodicagliari.it",
    } for key, title, desc, start, end, place, lat, lon, moods in [
        ("notte-gospel", "La Notte del Gospel", "", "2026-12-16T21:00:00+01:00", None, "Teatro Massimo", 39.2207, 9.1086, [TRAD]),
        ("candlelight", "Candlelight: i classici del Natale", "", "2026-12-18T19:30:00+01:00", None, "Teatro Doglio", 39.2200, 9.1115, [TRAD]),
        ("burattini", "Burattini e The Greatest Showman", "", "2026-12-19T00:00:00+01:00", None, "Centro storico", 39.2170, 9.1130, [TRAD]),
        ("arpa", "Concerto d'arpa", "", "2026-12-19T18:15:00+01:00", None, "Santa Lucia in Castello", 39.2195, 9.1160, [TRAD]),
        ("gazze", "Max Gazzè", "Dal 21 al 23 dicembre alle 21.", "2026-12-21T21:00:00+01:00", "2026-12-23T23:30:00+01:00", "Teatro Massimo", 39.2207, 9.1086, [NIGHT]),
        ("slitta-rocky", "Slitta di Babbo Natale e Rocky Horror Picture Show", "", "2026-12-22T00:00:00+01:00", None, "Centro storico", 39.2170, 9.1130, [TRAD, NIGHT]),
        ("slitta", "Slitta e animazione natalizia", "", "2026-12-23T00:00:00+01:00", None, "Centro storico", 39.2170, 9.1130, [TRAD]),
        ("schiaccianoci", "Lo Schiaccianoci – balletto", "Dal 22 al 24 dicembre.", "2026-12-22T00:00:00+01:00", "2026-12-24T23:00:00+01:00", "Teatro Lirico", 39.2235, 9.1240, [TRAD]),
        ("amy", "Amy Winehouse Tribute", "", "2026-12-26T00:00:00+01:00", None, "Jazzino", 39.2170, 9.1130, [NIGHT]),
        ("mercatini", "Mercatini e Villaggio di Natale", "Piazza Yenne, Corso Vittorio Emanuele II e Piazza del Carmine, dal 1 dicembre al 6 gennaio.",
         "2026-12-01T10:00:00+01:00", "2027-01-06T21:00:00+01:00", "Piazza Yenne", 39.2167, 9.1102, [TRAD, FOOD]),
        ("fiera", "Fiera di Natale", "Quartiere fieristico, dalle 10 alle 20 (19 e 20 dicembre).", "2026-12-19T10:00:00+01:00", "2026-12-20T20:00:00+01:00",
         "Quartiere fieristico", 39.2085, 9.1250, [TRAD, FOOD]),
        ("gavino-piana", "Ala Nord – mostra personale di Gavino Piana", "Temporary Storing, via 29 Novembre 3/5, dal 4 dicembre al 4 gennaio.",
         "2026-12-04T00:00:00+01:00", "2027-01-04T20:00:00+01:00", "Temporary Storing", 39.2215, 9.1170, [TRAD]),
    ]],
]


# Reference page for each poster event (the organiser's Instagram) when the event has no website.
IG = "https://www.instagram.com/"
SOURCE_LINKS = {
    "manual-krasa-trame-urbane-2026": IG + "il_colombre/",
    "manual-ewa-the-last-lesson-man-2026": IG + "tenteatroeliseonuoro/",
    "manual-zulu-kinky-sound-borderline-2026": IG + "sardinia_music_hub_/",
    "manual-anglona-photocontest-premiazione-2026": IG + "anglonaphotocontest/",
    "manual-a-natale-il-paese-racconta-2026": IG + "visit_anglona/",
    "manual-el-bosque-shedan-2026": IG + "shedan_theater/",
    "manual-christmas-sewing-quod-2026": IG + "quod.design/",
    "manual-double-one-concerto-natale-2026": IG + "doubleonesassari/",
    "manual-vilma-quod-2026": IG + "vilma.band/",
    "manual-dancalia-abetone-2026": IG + "abetonemusicbar/",
    "manual-packers-diana-abetone-2026": IG + "abetonemusicbar/",
    "manual-edoardo-leo-sassari-2027": IG + "ragazzeterribili/",
    "manual-galanias-tissi-2026": IG + "galanias_festival/",
    "manual-codice-segreto-biblioteca-2026": IG + "scusorgius/",
    "manual-i-am-mai-festival-2026": IG + "m.ai_festival/",
    "manual-landworks-mungitura-2026": IG + "landworks.official/",
    "manual-landworks-vigna-2026": IG + "landworks.official/",
    "manual-landworks-argentiera-2026": IG + "landworks.official/",
    "manual-babbo-natale-vespa-sassari-2026": IG + "vespaclubsassari/",
    "manual-bosa-orologio-2026": IG + "fondazione_bosa/",
    "manual-bosa-incantata-3clowns-2026": IG + "fondazione_bosa/",
    "manual-lubinu-vampiri-tirrindo-2026": IG + "catarticaedizioni/",
    "manual-comici-da-sbanco-2026": IG + "flcomunicazione.it/",
    "manual-blitz-aperitivo-natale-2026": IG + "blitz_sassari/",
    "manual-la-melina-natale-matto-2026": IG + "la_melina_educazione_in_natura/",
    "manual-zuralpark-discarica-2026": IG + "zuralpark_festival/",
    "manual-ratapignata-inout-2026": IG + "medinsard/",
    "manual-zikitikis-25-exma-2026": IG + "sikitikis_official/",
    "manual-ludica-chiaramonti-2026": IG + "comune_di_chiaramonti/",
    "manual-om-unit-campidarte-2027": IG + "samsarabeats/",
    "manual-campidarte-margine-2026": IG + "campidarte/",
    "manual-here-i-stay-2026": IG + "hereistayfestival/",
    "manual-sassari-gentrificadda-2026": IG + "simoneazzu/",
    "manual-daytime-jetlag-castelsardo-2026": IG + "jetlag_events/",
    "manual-zulu-jovine-tartaglia-cagliari-2026": IG + "sutzirculu/",
    "manual-inna-one-vibe-orti-2026": IG + "ortidisanpietro/",
    "manual-natale-nei-fenici-2026": IG + "nataleneifenici/",
    "manual-jingle-jam-sala-2026": IG + "sala.sassari/",
    "manual-fiera-libro-nuoro-2026": IG + "unisolaeisuoilibri/",
    "manual-faidu-marshmallow-bag-2027": IG + "faidu_handmade/",
    "manual-marchin-ostricas-18dic": IG + "theatrenvol_official/",
    "manual-marchin-ostricas-23dic": IG + "theatrenvol_official/",
    "manual-energie-patrimonio-cagliari-2026": IG + "domusdejanas_unesco/",
    "manual-muro-del-canto-sarroch-2026": IG + "mis_madeislandsound/",
}
for _k in ("r1", "r2", "r3", "finale"):
    SOURCE_LINKS[f"manual-poetry-slam-caats-{_k}"] = IG + "caats_ets/"
for _k in ("villaggio", "lughe-istella", "gospel", "dolci-nonni", "vie-presepe", "befana"):
    SOURCE_LINKS[f"manual-natale-busachi-{_k}"] = IG + "associazioneculturale_collegiu/"


import os
from pathlib import Path

_POSTERS = Path(__file__).parent / "static" / "posters"
_PUBLIC = (os.environ.get("RENDER_EXTERNAL_URL") or "https://lumi-backend-w4ic.onrender.com").rstrip("/")
# events that share one poster (a whole programme on one image)
MANUAL_EVENTS += [
    {
        "id": "manual-andamusu-a-sa-grutta-nulvi-2026",
        "title": "Andamusu a sa Grutta – Presepe vivente in tradizione",
        "description": "Presepe vivente con abiti e tradizioni di Nulvi, lungo un percorso enogastronomico in 10 tappe nel centro storico. "
                       "Dalle 18:00, in Piazza del Popolo, ritiro di 500 ticket gratuiti con 10 vini e 10 degustazioni; finiti i ticket, degustazioni a pagamento nei singoli stand. "
                       "Dalle 19:00 musica itinerante con Caravan Street Band, Canthendi in Sassari e The Punch. "
                       "Tra le pietanze: arrosticini di pecora, seadas o castagnole senza glutine, zuppa di ceci, pirighitti, formaggi, vin brulé e polenta. "
                       "A cura di Nulvi Project con il Comune di Nulvi.",
        "start": "2026-12-19T18:00:00+01:00", "end": None,
        "location_name": "Centro storico, ritiro ticket in Piazza del Popolo", "address_complete": "Piazza del Popolo, Nulvi",
        "lat": 40.7836, "lon": 8.7440, "moods": [TRAD, FOOD], "is_free": None, "price": None,
        "link": "https://www.instagram.com/nulviproject/",
    },
    {
        "id": "manual-contact-002-sennori-2026",
        "title": "Contact 002 Open Air – Notte bianca di Sennori",
        "description": "Musica elettronica a cielo aperto alla Scala, per la decima notte bianca sennorese \"Nadale in Carrela\". "
                       "In consolle DJ Raimondino (16:00-17:30), Fabio Foddai (17:30-19:30) e Nicola Contini (19:30-22:00), con le percussioni dal vivo di Nanni Solinas. "
                       "Area beverage di Teddy's Pub e The Sound Sennori.",
        "start": "2026-12-20T16:00:00+01:00", "end": "2026-12-20T22:00:00+01:00",
        "location_name": "La Scala", "address_complete": "Via Roma, Sennori",
        "lat": 40.7900, "lon": 8.5930, "moods": [NIGHT], "is_free": None, "price": None,
        "link": "https://www.instagram.com/comune.sennori/",
    },
]

# Pasca de Nadale 2026, Nuoro: the Comune's Christmas programme, one entry for each appointment
_NUORO = {
    "SATTA": {"location_name": "Piazza Sebastiano Satta", "address_complete": "Piazza Sebastiano Satta, Nuoro", "lat": 40.3213, "lon": 9.3306},
    "CORSO": {"location_name": "Corso Garibaldi", "address_complete": "Corso Garibaldi, Nuoro", "lat": 40.3222, "lon": 9.3325},
    "MAZZINI": {"location_name": "Piazza Mazzini", "address_complete": "Piazza Mazzini, Nuoro", "lat": 40.3225, "lon": 9.3340},
    "GRAZIE": {"location_name": "Piazza Nostra Signora delle Grazie", "address_complete": "Piazza Nostra Signora delle Grazie, Nuoro", "lat": 40.3235, "lon": 9.3290},
    "LARGO": {"location_name": "Largo IV Marzo, corso Garibaldi", "address_complete": "Corso Garibaldi, Nuoro", "lat": 40.3222, "lon": 9.3325},
}
MANUAL_EVENTS += [
    {"id": f"manual-pasca-de-nadale-{slug}-2026", "title": title, "description": f"{desc} Fa parte di Pasca de Nadale, il Natale a Nuoro curato dal Comune.",
     "start": start, "end": end, **_NUORO[where], "moods": moods, "is_free": None, "price": None,
     "link": "https://www.comune.nuoro.it/it/eventi/pasca-de-nadale"}
    for slug, title, desc, start, end, where, moods in [
        ("botteghe", "Le Botteghe di Natale",
         "Ogni giorno fino alla Vigilia: artigianato, specialità del territorio, show cooking, laboratori e dimostrazioni. Per i bambini la giostra a pedali gratuita \"L'ABiCi della gioia\".",
         "2026-12-16T00:00:00+01:00", "2026-12-24T23:59:00+01:00", "SATTA", [TRAD, FOOD]),
        ("pacchetto-rosso", "Il pacchetto rosso – laboratorio per bambini",
         "Laboratorio creativo di Bocheteatro per bambini dai 6 anni, ispirato al libro di Linda Wolfsgruber e Gino Alberti.",
         "2026-12-17T17:00:00+01:00", None, "SATTA", [TRAD]),
        ("parata", "Parata musicale di Maccabanda e Bocheteatro",
         "Festa itinerante con fiati, percussioni e artisti di strada: da via Lamarmora a corso Garibaldi, fino a piazza Satta.",
         "2026-12-18T16:30:00+01:00", None, "CORSO", [TRAD]),
        ("viva-christmas", "Viva Christmas – Superanimatori",
         "Giochi e musica con Babbo Natale e gli elfi, foto allo specchio magico e una casa di marzapane gigante.",
         "2026-12-19T16:30:00+01:00", None, "SATTA", [TRAD]),
        ("live-19", "The Carol Singer, Bette the Band e Nameless dal vivo",
         "Musica dal vivo lungo il Corso dalle 18:00. Dalle 19:30, in piazza Satta, \"Un sorso di meraviglia\": aperitivo in bicchieri di cioccolato con Ivan Deriu e Stefano Mereu.",
         "2026-12-19T18:00:00+01:00", None, "CORSO", [NIGHT, FOOD]),
        ("street-food", "Tipico Street Food e musica dal vivo in Corso",
         "Assaggi e specialità del territorio dalle 16:00, animazione con il clown Pietrosky dalle 16:30. Dalle 18:00 Over Duo, Moon Project, Stefano Galeano, Cuarto de Cuba e la Corale Femminile P. Gallisay.",
         "2026-12-20T16:00:00+01:00", None, "CORSO", [FOOD, TRAD]),
        ("live-21", "Rock in Trio e Roosty & the Reverend Trio",
         "DJ set lungo il Corso dalle 12:00, musica dal vivo dalle 18:00.",
         "2026-12-21T18:00:00+01:00", None, "CORSO", [NIGHT]),
        ("sweet-inspiration", "The Sweet Inspiration – gospel a Nuoro",
         "Concerto gospel dalle 11:00 alle 13:00.",
         "2026-12-22T11:00:00+01:00", "2026-12-22T13:00:00+01:00", "MAZZINI", [TRAD]),
        ("elfi", "Arrivano gli elfi! E musica dal vivo in Corso",
         "Spettacolo con equilibrismo, giocoleria luminosa e sculture di palloncini. Dalle 18:00 Rita Casiddu, Peppino Anfossi Duo e Old Time Queen.",
         "2026-12-22T16:30:00+01:00", None, "CORSO", [TRAD, NIGHT]),
        ("giochi-legno", "Grandi giochi in legno e Zampognari di Sardegna",
         "Giochi in legno per bambini e adulti dalle 10:00 alle 18:00, DJ set dalle 12:00, zampognari dalle 17:00 e Donna Sanna Duo dal vivo dalle 18:00.",
         "2026-12-23T10:00:00+01:00", None, "CORSO", [TRAD]),
        ("gospel-vigilia", "Nathan Mitchell & The Voices of Inspiration",
         "Concerto gospel della Vigilia dalle 11:00 alle 13:00, con brindisi finale.",
         "2026-12-24T11:00:00+01:00", "2026-12-24T13:00:00+01:00", "GRAZIE", [TRAD]),
        ("retro-christmas", "Retro Christmas – Nuoro Swing Pioneers",
         "Musica e ballo swing in largo IV Marzo, DJ set lungo il Corso. Dalle 23:00 brindisi di Natale nei locali di corso Garibaldi.",
         "2026-12-24T12:00:00+01:00", None, "LARGO", [TRAD, NIGHT]),
    ]
]

# Salude & Trigu: calendar file (.ics) downloaded by Chiara on 16/12/2026, the server cannot read it (CAPTCHA).
# Left out: what Alghero Turismo and Turismo Sassari already bring, and a TV broadcast.
MANUAL_EVENTS += [
    {"id": "manual-st-birralguer-winter-2026", "title": 'Birralguer Winter Edition – festival della birra artigianale',
     "description": 'Tre serate dalle 17:00 a mezzanotte, dal 18 al 20 dicembre, con musica e stand dei birrifici artigianali.',
     "start": '2026-12-18T17:00:00+01:00', "end": '2026-12-20T23:59:00+01:00', "location_name": 'Ex Mercato Ortofrutticolo', "address_complete": 'Ex Mercato Ortofrutticolo, Alghero',
     "lat": 40.557, "lon": 8.319, "moods": [FOOD, NIGHT], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/birralguer-sardinian-craft-beer-festival-2026-18-dicembre/", "image": 'https://saludetrigu.it/wp-content/uploads/1_2-birralguerLedda.jpg'},
    {"id": "manual-st-calangianus-19-2026", "title": 'Pasca di Natali in Carrera – Lu Ciocca, ciocca',
     "description": 'San Giuseppe e la Madonna girano per le vie del paese in cerca di alloggio. Mercatino di Natale, poi cena con piatti tipici e intrattenimento musicale.',
     "start": '2026-12-19T18:00:00+01:00', "end": None, "location_name": 'Centro storico', "address_complete": 'Centro storico, Calangianus',
     "lat": 40.921, "lon": 9.191, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/pasca-di-natali-in-carrera-2026-19-dicembre/", "image": None},
    {"id": "manual-st-voci-avvento-san-teodoro-2026", "title": "Le Voci dell'Avvento – concerto di Natale",
     "description": "Con l'Insieme Vocale Nova Euphonia e la Corale Studentesca Città di Sassari, diretti da Vincenzo Cossu. Tappa del Festival delle Bellezze 2026.",
     "start": '2026-12-19T20:00:00+01:00', "end": None, "location_name": 'Chiesa di Santa Teresa di Calcutta', "address_complete": 'Chiesa di Santa Teresa di Calcutta, San Teodoro',
     "lat": 40.773, "lon": 9.668, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/festival-delle-bellezze-2026-19-dicembre/", "image": 'https://saludetrigu.it/wp-content/uploads/bellezze22-11.jpg'},
    {"id": "manual-st-54-di-doc-2026", "title": 'Nadale in Carrela e 54 di Doc – Notte bianca di Sennori',
     "description": 'Decima edizione: street food e mercatini con produttori, cantine e frantoi, e il Moscato Doc Sorso Sennori con la Confraternita del Moscato. Area bambini con giochi, Babbo Natale e gli elfi. Spettacoli itineranti con mangiafuoco, marching band e scuola di reggaeton. Organizzano il Comune, la Pro Loco Sennori e i ragazzi del Servizio Civile. Il Comune conferma la data: in caso di maltempo cambieranno solo le postazioni.',
     "start": '2026-12-20T00:00:00+01:00', "end": None, "location_name": 'Via Roma', "address_complete": 'Via Roma, Sennori',
     "lat": 40.789, "lon": 8.593, "moods": [FOOD, TRAD], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/54-di-doc-2026-20-dicembre/", "image": 'https://saludetrigu.it/wp-content/uploads/Calice-rubino-tra-le-bancarelle-compr.jpg'},
    {"id": "manual-st-gospel-calangianus-2026", "title": 'Gospel Arthur a Calangianus – Festival Bernardo de Muro',
     "description": "Concerto gospel del Festival Bernardo de Muro 2026. Orario e luogo da verificare nella pagina dell'evento.",
     "start": '2026-12-21T00:00:00+01:00', "end": None, "location_name": 'Calangianus', "address_complete": 'Calangianus',
     "lat": 40.921, "lon": 9.191, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/festival-bernardo-de-muro-21-dicembre/", "image": None},
    {"id": "manual-st-ceremony-of-carols-2026", "title": 'A Ceremony of Carols – Lolek Vocal Ensemble e arpa',
     "description": "Le voci bianche del Lolek Vocal Ensemble, dirette da Barbara Agnello, con l'arpa di Beatrice Melis: musiche di Benjamin Britten e Folk Songs. Appuntamento del Festival Internazionale Contrasti, alle 20:00.",
     "start": '2026-12-21T20:00:00+01:00', "end": None, "location_name": 'Chiesa del Rosario', "address_complete": 'Chiesa del Rosario, Sassari',
     "lat": 40.7259, "lon": 8.5557, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/festival-internazionale-contrasti-21-dicembre/", "image": None},
    {"id": "manual-st-gospel-arzachena-2026", "title": 'Gospel Arthur ad Arzachena – Festival Bernardo de Muro',
     "description": "Concerto gospel gratuito di Arthur Gremillion & Friends in piazza, per il Festival Bernardo de Muro 2026 e Le Strade del Vermentino.",
     "start": '2026-12-22T19:00:00+01:00', "end": None, "location_name": 'Piazza Risorgimento', "address_complete": 'Piazza Risorgimento, Arzachena',
     "lat": 41.078, "lon": 9.39, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/festival-bernardo-de-muro-22-dicembre/", "image": None},
    {"id": "manual-st-natale-in-swing-2026", "title": 'Natale in Swing – Orchestra Jazz della Sardegna',
     "description": "Mercoledì 23 dicembre alle 20:30 e giovedì 24 alle 11:00: l'orchestra diretta da Gavino Mele con la cantante Joyce Elaine Yuille e il Movin' On Up Gospel Choir di Pina Muroni. Chiude i Concerti Aperitivo di (to) be in Jazz.",
     "start": '2026-12-23T20:30:00+01:00', "end": '2026-12-24T23:59:00+01:00', "location_name": 'Teatro Verdi', "address_complete": 'Teatro Verdi, Sassari',
     "lat": 40.724, "lon": 8.566, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/to-be-in-jazz-2026-23-dicembre/"},
    {"id": "manual-st-fabbrica-dei-sogni-2026", "title": 'La Fabbrica dei Sogni – musical',
     "description": 'Musical con le musiche Disney, appuntamento del Festival Bernardo de Muro 2026.',
     "start": '2026-12-23T21:00:00+01:00', "end": None, "location_name": 'Teatro comunale', "address_complete": 'Teatro comunale, Tempio Pausania',
     "lat": 40.903, "lon": 9.104, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/festival-bernardo-de-muro-23-dicembre/", "image": None},
    {"id": "manual-st-calangianus-26-2026", "title": 'Pasca di Natali in Carrera – presepio vivente',
     "description": 'Presepio vivente nella zona di Piazza Angioi, con Palazzo Corda e le sue cantine in granito: figuranti in abiti tradizionali tra vie, dimore tipiche e botteghe artigiane, la vecchia scuola e la legione romana. Punti ristoro con piatti tipici, giochi per bambini, gruppi folk, cori e concerti a fine serata.',
     "start": '2026-12-26T11:30:00+01:00', "end": None, "location_name": 'Piazza Angioi', "address_complete": 'Piazza Angioi, Calangianus',
     "lat": 40.921, "lon": 9.191, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/pasca-di-natali-in-carrera-2026-26-dicembre/", "image": None},
    {"id": "manual-st-50-anys-polifonia-2026", "title": '50 Anys en Polifonia – Coro Polifonico Algherese',
     "description": "Concerto per i cinquant'anni del Coro Polifonico Algherese, con i coristi di ieri e di oggi e un ensemble strumentale. Chiude la rassegna Estudi Polifònic. Ingresso libero e gratuito.",
     "start": '2026-12-28T20:30:00+01:00', "end": None, "location_name": 'Cattedrale di Santa Maria', "address_complete": 'Cattedrale di Santa Maria, Alghero',
     "lat": 40.5592, "lon": 8.313, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://saludetrigu.it/evento/estudi-polifonic-2026-28-dicembre/", "image": 'https://saludetrigu.it/wp-content/uploads/ESTUDI-POLIFONIC-2026-12-28-_-50-Anys-en-Polifonia-compr.jpg'},
    {"id": "manual-st-calangianus-02-2026", "title": 'Pasca di Natali in Carrera – presepio vivente',
     "description": 'Presepio vivente nella zona di Piazza Angioi, con Palazzo Corda e le sue cantine in granito: figuranti in abiti tradizionali tra vie, dimore tipiche e botteghe artigiane, la vecchia scuola e la legione romana. Punti ristoro con piatti tipici, giochi per bambini, gruppi folk, cori e concerti a fine serata.',
     "start": '2027-01-02T11:30:00+01:00', "end": None, "location_name": 'Piazza Angioi', "address_complete": 'Piazza Angioi, Calangianus',
     "lat": 40.921, "lon": 9.191, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": "https://saludetrigu.it/evento/pasca-di-natali-in-carrera-2026-2-gennaio/", "image": None},
]

# Posters sent by Chiara on 16/12/2026 (evening)
MANUAL_EVENTS += [
    {"id": "manual-belle-epoque-assemini-2026", "title": 'La Belle Époque – antico carosello ad Assemini',
     "description": 'Carosello a due piani con cavalli dipinti a mano, carrozze e mongolfiere. Inaugurazione giovedì 17 dicembre alle 15:30, poi tutti i giorni dalle 16:00 alle 21:00. Ogni giorno fino al 10 gennaio il primo giro è gratuito con i 36 biglietti numerati distribuiti in ordine di arrivo.',
     "start": '2026-12-17T15:30:00+01:00', "end": '2027-01-10T21:00:00+01:00', "location_name": 'Anfiteatro Comunale', "address_complete": 'Anfiteatro Comunale, Assemini',
     "lat": 39.2895, "lon": 9.003, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/labelleepoquecarousel/"},
    {"id": "manual-lacana-blues-sennori-2026", "title": 'Lacana Blues – Francesco Piu e Pierpaolo Vacca',
     "description": "Blues di confine tra la chitarra slide di Francesco Piu e l'organetto di Pierpaolo Vacca. Degustazioni a cura di Vinos e Margot Caffetteria. Ingresso libero e gratuito. Organizza il Comune di Sennori con la Pro Loco e Good Vibrations, per il Natale Sennorese 2026.",
     "start": '2026-12-19T21:30:00+01:00', "end": None, "location_name": 'Auditorium Comunale', "address_complete": 'Via Farina 32, Sennori',
     "lat": 40.789, "lon": 8.593, "moods": [NIGHT, FOOD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/comune.sennori/"},
    {"id": "manual-villaggio-babbo-natale-tissi-2026", "title": 'Villaggio di Babbo Natale a Tissi',
     "description": 'Dalle 16:00 apertura del villaggio, gonfiabili e stand gastronomico. Alle 19:00 musica con il gruppo Unu Sero Festende. Per grandi e bambini, a cura della Pro Loco e del Comune di Tissi.',
     "start": '2026-12-22T16:00:00+01:00', "end": None, "location_name": 'Piazza Bartolomeo Serra', "address_complete": 'Piazza Bartolomeo Serra, Tissi',
     "lat": 40.676, "lon": 8.56, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/prolocotissi2026/"},
    {"id": "manual-natale-in-frequenza-aggius-2026", "title": 'Natale in Frequenza – DJ set itinerante ad Aggius',
     "description": 'La pista cambia indirizzo ogni due ore: 13:00 Derix in Largo Andrea Vasa, 15:00 Rōra Nagasaky in Piazza Matteotti, 17:00 Mirko MC in Via Roma. Performance dal vivo a cura di Parola Bianca e proposte gastronomiche dei bar a ogni tappa. Con Ovrtime Collective e Pro Loco Aggius.',
     "start": '2026-12-24T13:00:00+01:00', "end": '2026-12-24T19:00:00+01:00', "location_name": 'Centro storico, partenza da Largo Andrea Vasa', "address_complete": 'Largo Andrea Vasa, Aggius',
     "lat": 40.93, "lon": 9.064, "moods": [NIGHT, FOOD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ovrtimecollective/"},
    {"id": "manual-jetlag-maden-alghero-2026", "title": 'Jetlag – 8 anni di Jetlag al Maden',
     "description": 'Venerdì 25 dicembre, inizio a mezzanotte (00:00). In consolle Alec, Gabby e Gigi Carbini, voce Antonio Cantelmi. Info e biglietti nel profilo Instagram degli organizzatori.',
     "start": '2026-12-25T00:00:00+01:00', "end": None, "location_name": 'Maden Club', "address_complete": 'Maden Club, Alghero',
     "lat": 40.558, "lon": 8.318, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/jetlag_events/"},
    {"id": "manual-natale-a-sassari-atrium-2026", "title": 'Natale a Sassari Vol. 3 – Atrium Club',
     "description": 'Sabato 26 dicembre dalle 00:30. DJ set di Pasquale Azzena, Giuseppe Benelli, Samuele Marras e Fabio Foddai.',
     "start": '2026-12-26T00:30:00+01:00', "end": None, "location_name": 'Atrium Club', "address_complete": 'Via Milano 40, Sassari',
     "lat": 40.718, "lon": 8.556, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/atrium_clubss/"},
    {"id": "manual-esporlatu-contro-violenza-2027", "title": 'Esporlatu contro la violenza sulle donne',
     "description": 'Annunciata la data della prossima edizione: 3 luglio 2027. Iscrizioni, orari e programma saranno comunicati dagli organizzatori.',
     "start": '2027-07-03T00:00:00+02:00', "end": None, "location_name": 'Esporlatu', "address_complete": 'Esporlatu',
     "lat": 40.386, "lon": 8.99, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/esporlatucontrolaviolenza/"},
]

# Posters sent by Chiara on 16/12/2026 (evening, second batch)
MANUAL_EVENTS += [
    {"id": "manual-carmen-fiaba-musicale-sassari-2026", "title": 'Carmen – fiaba musicale per bambini',
     "description": "Spettacolo per bambini e famiglie tra musica e narrazione, ispirato all'opera di Georges Bizet. Voce recitante Denise Gueye, chitarra Marco Carta, flauto Anna Maria Carroni, clarinetto Cristiana Nuvoli. Festival Nessun Dorma, Christmas Edition, a cura di Ars Aurelia.",
     "start": "2026-12-19T11:00:00+01:00", "end": None, "location_name": 'Museo Nazionale G. A. Sanna', "address_complete": 'Via Roma 64, Sassari',
     "lat": 40.7226, "lon": 8.5647, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/arsaurelia/"},
    {"id": "manual-magico-natale-usini-cielo-terra-2026", "title": 'Magia tra Cielo e Terra – acrobatica aerea e violino a Usini',
     "description": 'Acrobazie sospese nel vuoto accompagnate dal violino dal vivo. Fa parte di Magico Natale a Usini, a cura di AngedraS Eventi con il Comune di Usini. Ingresso gratuito.',
     "start": "2026-12-19T18:30:00+01:00", "end": None, "location_name": 'Piazza Castello', "address_complete": 'Piazza Castello, Usini',
     "lat": 40.663, "lon": 8.54, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/angedras_eventi/"},
    {"id": "manual-unu-sero-festende-bottidda-2026", "title": 'Nadale in sas Carrelas – Unu Sero Festende a Bottidda',
     "description": 'Musica itinerante lungo le vie del paese con il gruppo Unu Sero Festende, in collaborazione con Costantino Lai e Fabio Calzia.',
     "start": "2026-12-20T16:00:00+01:00", "end": None, "location_name": 'Vie del paese', "address_complete": 'Bottidda',
     "lat": 40.393, "lon": 9.009, "moods": [TRAD, NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/unuserofestende/"},
    {"id": "manual-show-cooking-tavera-sassari-2026", "title": 'Show cooking con lo chef Fausto Tavera',
     "description": 'Cucina dal vivo tra i banchi del Mercato Civico, dalle 9:00, nella mattinata di Comici da Sbanco con Pino e gli Anticorpi. Ingresso libero.',
     "start": "2026-12-20T09:00:00+01:00", "end": None, "location_name": 'Mercato Civico', "address_complete": 'Mercato Civico, Sassari',
     "lat": 40.7285, "lon": 8.559, "moods": [FOOD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/flcomunicazione.it/"},
    {"id": "manual-magico-natale-usini-danza-luce-2026", "title": 'Danza di Luce – parata delle farfalle luminose a Usini',
     "description": 'Creature luminose danzano lungo le strade del paese, poi festa di Natale in Piazza Europa e incontro dei bambini con Babbo Natale. Fa parte di Magico Natale a Usini, a cura di AngedraS Eventi con il Comune di Usini. Ingresso gratuito.',
     "start": "2026-12-22T17:30:00+01:00", "end": None, "location_name": 'Vie del paese e Piazza Europa', "address_complete": 'Piazza Europa, Usini',
     "lat": 40.663, "lon": 8.54, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/angedras_eventi/"},
    {"id": "manual-sanluri-music-festival-2026", "title": 'Sanluri Music Festival – Sayf',
     "description": 'Sayf è il primo nome annunciato della line-up. Orario e altri artisti saranno comunicati dagli organizzatori.',
     "start": "2026-12-27T00:00:00+01:00", "end": None, "location_name": "Parco Comunale S'Arei", "address_complete": "Parco Comunale S'Arei, Sanluri",
     "lat": 39.562, "lon": 8.899, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/comunedisanluri/"},
    {"id": "manual-magico-natale-usini-befana-2026", "title": 'Una Befana Frizzante – concerto gospel a Usini',
     "description": 'Concerto gospel "Note di Natale", gran finale delle feste. Fa parte di Magico Natale a Usini, a cura di AngedraS Eventi con il Comune di Usini. Ingresso gratuito.',
     "start": "2027-01-05T21:00:00+01:00", "end": None, "location_name": 'Auditorium Comunale', "address_complete": 'Auditorium Comunale, Usini',
     "lat": 40.663, "lon": 8.54, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/angedras_eventi/"},
]

# Posters sent by Chiara on 16/12/2026 (evening, third batch)
MANUAL_EVENTS += [
    {"id": "manual-lughe-istella-uta-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Uta",
     "description": 'Serata di suoni, voci e tradizione nella chiesa romanica di Santa Maria, illuminata solo dalle candele. Con Peppino Bande e Roberto Tangianu. Ingresso libero. Fa parte della Paschixedda Udesa 2026, a cura del Comune di Uta con la Pro Loco.',
     "start": '2026-12-17T19:30:00+01:00', "end": None, "location_name": 'Chiesa di Santa Maria', "address_complete": 'Chiesa di Santa Maria, Uta',
     "lat": 39.289, "lon": 8.957, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-ritorno-dei-re-cagliari-tavola-18-2026", "title": 'A tavola nel Medioevo – Mercato di Is Bingias',
     "description": 'Degustazioni con il cuoco Gianni Cannas, dalle 10:00 alle 13:00. Fa parte di Il ritorno dei Re – Il tempo delle Torri, prima edizione, a Cagliari dal 18 al 27 dicembre. Tutti gli appuntamenti sono gratuiti.',
     "start": '2026-12-18T10:00:00+01:00', "end": '2026-12-18T13:00:00+01:00', "location_name": 'Mercato di Is Bingias', "address_complete": 'Mercato di Is Bingias, Cagliari',
     "lat": 39.233, "lon": 9.135, "moods": [FOOD, TRAD], "is_free": True, "price": None,
     "link": "https://www.ilritornodeire.it/"},
    {"id": "manual-ritorno-dei-re-cagliari-tavola-19-2026", "title": 'A tavola nel Medioevo – Mercato di piazza Nazzari',
     "description": 'Degustazioni con il cuoco Gianni Cannas, dalle 10:00 alle 13:00. Fa parte di Il ritorno dei Re – Il tempo delle Torri, prima edizione, a Cagliari dal 18 al 27 dicembre. Tutti gli appuntamenti sono gratuiti.',
     "start": '2026-12-19T10:00:00+01:00', "end": '2026-12-19T13:00:00+01:00', "location_name": 'Mercato di piazza Nazzari', "address_complete": 'Piazza Nazzari, Cagliari',
     "lat": 39.213, "lon": 9.129, "moods": [FOOD, TRAD], "is_free": True, "price": None,
     "link": "https://www.ilritornodeire.it/"},
    {"id": "manual-ritorno-dei-re-cagliari-citta-2026", "title": 'La città medievale – accampamento e corteo storico',
     "description": 'Accampamento medievale, antichi mestieri, arcieri e attività per bambini. Sabato 19 dalle 15:00 alle 20:30, domenica 20 dalle 10:00 alle 20:00 con danze storiche e falconieri; corteo storico domenica alle 17:00. Fa parte di Il ritorno dei Re – Il tempo delle Torri, prima edizione, a Cagliari dal 18 al 27 dicembre. Tutti gli appuntamenti sono gratuiti.',
     "start": '2026-12-19T15:00:00+01:00', "end": '2026-12-20T20:00:00+01:00', "location_name": 'Campo di via Fara', "address_complete": 'Via Fara, Cagliari',
     "lat": 39.221, "lon": 9.112, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.ilritornodeire.it/"},
    {"id": "manual-ritorno-dei-re-cagliari-tavola-23-2026", "title": 'A tavola nel Medioevo – Mercato di via Quirra',
     "description": 'Degustazioni con il cuoco Gianni Cannas, dalle 10:00 alle 13:00. Fa parte di Il ritorno dei Re – Il tempo delle Torri, prima edizione, a Cagliari dal 18 al 27 dicembre. Tutti gli appuntamenti sono gratuiti.',
     "start": '2026-12-23T10:00:00+01:00', "end": '2026-12-23T13:00:00+01:00', "location_name": 'Mercato di via Quirra', "address_complete": 'Via Quirra, Cagliari',
     "lat": 39.238, "lon": 9.1, "moods": [FOOD, TRAD], "is_free": True, "price": None,
     "link": "https://www.ilritornodeire.it/"},
    {"id": "manual-ritorno-dei-re-cagliari-arena-2026", "title": "L'arena medievale – scherma storica e combattimenti in armatura",
     "description": 'Scherma storica, combattimenti in armatura e laboratori interattivi, dalle 10:00 alle 20:00. Fa parte di Il ritorno dei Re – Il tempo delle Torri, prima edizione, a Cagliari dal 18 al 27 dicembre. Tutti gli appuntamenti sono gratuiti.',
     "start": '2026-12-27T10:00:00+01:00', "end": '2026-12-27T20:00:00+01:00', "location_name": 'Piazza del Carmine', "address_complete": 'Piazza del Carmine, Cagliari',
     "lat": 39.2163, "lon": 9.1093, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.ilritornodeire.it/"},
    {"id": "manual-ritorno-dei-re-cagliari-voci-2026", "title": 'Voci dal Medioevo – coro Studio Canticum',
     "description": 'Esibizione del coro Studio Canticum. Fa parte di Il ritorno dei Re – Il tempo delle Torri, prima edizione, a Cagliari dal 18 al 27 dicembre. Tutti gli appuntamenti sono gratuiti.',
     "start": '2026-12-27T19:30:00+01:00', "end": None, "location_name": 'Piazza Santo Sepolcro', "address_complete": 'Piazza Santo Sepolcro, Cagliari',
     "lat": 39.2151, "lon": 9.1163, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.ilritornodeire.it/"},
    {"id": "manual-sant-antoni-siniscola-ramasinu-2027", "title": "Sant'Antoni 2027 a Siniscola – Su Ramasinu",
     "description": "'Essita de sos gàrrigos: l'uscita dei carichi, alle 15:00. Festa di Sant'Antoni 2027 a Siniscola.",
     "start": '2027-01-10T15:00:00+01:00', "end": None, "location_name": 'Siniscola', "address_complete": 'Siniscola',
     "lat": 40.574, "lon": 9.696, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/orcu_e_montiarvu/"},
    {"id": "manual-sant-antoni-siniscola-assentatura-2027", "title": "Sant'Antoni 2027 a Siniscola – Assentatura",
     "description": "Alle 10:00 i gruppi si ritrovano per sistemare sa vràsca, la frasca. Festa di Sant'Antoni 2027 a Siniscola.",
     "start": '2027-01-12T10:00:00+01:00', "end": None, "location_name": "Pratha Sant'Antoni", "address_complete": "Piazza Sant'Antonio, Siniscola",
     "lat": 40.574, "lon": 9.696, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/orcu_e_montiarvu/"},
    {"id": "manual-sant-antoni-siniscola-festa-2027", "title": "Sant'Antoni 2027 a Siniscola – su 'ocu e prima 'essita de s'Orcu",
     "description": "Dalle 17:00 Su Olone, Museo de su Carrasecare (Carrera de Sant'Antoni 36), lavorazione della terracotta con Mario Casu e suonatori di organetto. Alle 18:00 messa, benedizione del fuoco e prima uscita di s'Orcu, inizio del carnevale. Alle 19:00 cena comunitaria, dalle 19:30 organetto e chitarra, alle 21:30 concerto dei Ballade Ballade Bois, poi musica e balli in piazza e nelle corti.",
     "start": '2027-01-16T17:00:00+01:00', "end": None, "location_name": "Pratha Sant'Antoni", "address_complete": "Piazza Sant'Antonio, Siniscola",
     "lat": 40.574, "lon": 9.696, "moods": [TRAD, NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/orcu_e_montiarvu/"},
    {"id": "manual-limbara-trail-berchidda-2027", "title": 'Limbara Trail – corsa in montagna a Berchidda',
     "description": 'Tre percorsi sul Monte Limbara: Il Giro dei Laghetti (12 km, 600 m di dislivello), Sa Rocchesa Trail (20 km, 1000 m) e Giogantinu Trail (32 km, 1800 m). Iscrizioni sul portale Wedosport da sabato 19 dicembre 2026. Orari da confermare.',
     "start": '2027-03-20T00:00:00+01:00', "end": '2027-03-21T23:59:00+01:00', "location_name": 'Berchidda', "address_complete": 'Berchidda',
     "lat": 40.785, "lon": 9.166, "moods": [WILD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/limbaratrail/"},
]

MANUAL_EVENTS += [
    {"id": "manual-controvento-deledda-2026", "title": "Controvento – Cinque svolte nella vita di Grazia Deledda",
     "description": "Anteprima del vodcast dedicato a Grazia Deledda, alla Biblioteca regionale che porta il suo nome.",
     "start": "2026-12-17T17:30:00+01:00", "end": None,
     "location_name": "Bi.G, Biblioteca regionale Grazia Deledda", "address_complete": "Viale Trieste 137, Cagliari",
     "lat": 39.2215, "lon": 9.1010, "moods": [CULTURE], "is_free": None, "price": None,
     "link": "https://www.sardegnacultura.it/articolo/controvento-cinque-svolte-nella-vita-di-grazia-deledda"},
]

# Posters sent by Chiara on 16/12/2026 (night)
MANUAL_EVENTS += [
    {"id": "manual-natale-su-tzirculu-cagliari-2026", "title": 'Natale a Su Tzirculu dal sapore colombiano',
     "description": "Serata di Natale in compagnia con musica latina e cucina colombiana, insieme a Cibo Colombiano. Piatti annunciati senza glutine, con un'opzione vegetariana. Ingresso libero dalle 20:00; tavolo prenotabile in DM.",
     "start": '2026-12-25T20:00:00+01:00', "end": None, "location_name": 'Su Tzirculu', "address_complete": 'Via Molise 58, Cagliari',
     "lat": 39.237, "lon": 9.117, "moods": [FOOD, NIGHT], "is_free": True, "price": None,
     "link": "https://www.instagram.com/sutzirculu/"},
    {"id": "manual-creative-corner-market-cagliari-2026", "title": 'Creative Corner Market – Christmas Edition',
     "description": 'Artigianato, vintage, illustrazioni, design e idee regalo di piccoli progetti indipendenti, su due piani. Sabato 19 e domenica 20 dalle 11:00 alle 20:00. Punto ristoro, parcheggio esterno, linea 6 CTM. Ingresso gratuito.',
     "start": '2026-12-19T11:00:00+01:00', "end": '2026-12-20T20:00:00+01:00', "location_name": "Lazzaretto di Sant'Elia", "address_complete": "Lazzaretto di Sant'Elia, Cagliari",
     "lat": 39.196, "lon": 9.138, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/creativecornermarket/"},
    {"id": "manual-natale-bittese-zustissia-2026", "title": 'Zustìssia – film e incontro a Bitti',
     "description": "Proiezione del film, poi la testimonianza di Beniamino Zuncheddu e gli interventi dell'avvocato Mauro Trogu e del regista Francesco Piras. Fa parte del Natale bittese 2026.",
     "start": '2026-12-17T19:30:00+01:00', "end": None, "location_name": 'Cineteatro Ariston', "address_complete": 'Cineteatro Ariston, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [CINEMA], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-natale-bittese-litera-20-2026", "title": 'Iscrie una lìtera a Su Nenneddu – letterine a Babbo Natale',
     "description": "I bambini imbucano la letterina, dalle 10:00 alle 13:00. A cura dell'associazione BittArt. Fa parte del Natale bittese 2026.",
     "start": '2026-12-20T10:00:00+01:00', "end": '2026-12-20T13:00:00+01:00', "location_name": 'MagicLand', "address_complete": 'Via Cavallotti 30, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-natale-bittese-riscatto-2026", "title": 'Storia di un riscatto – film e incontro a Bitti',
     "description": 'Proiezione del film sul sequestro di Giuseppe Vinci, che incontrerà il pubblico. Appuntamento curato dal criminologo Matteo Melinu. Fa parte del Natale bittese 2026.',
     "start": '2026-12-20T18:15:00+01:00', "end": None, "location_name": 'Cineteatro Ariston', "address_complete": 'Cineteatro Ariston, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [CINEMA], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-natale-bittese-tombolata-2026", "title": 'Tombolata a Bitti',
     "description": "A cura dell'associazione culturale Akimus. Fa parte del Natale bittese 2026.",
     "start": '2026-12-26T19:30:00+01:00', "end": None, "location_name": 'Salone Parrocchiale', "address_complete": 'Salone Parrocchiale, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-natale-bittese-litera-27-2026", "title": 'Iscrie una lìtera a Su Nenneddu – lettura e premiazione',
     "description": "Lettura e premiazione delle letterine scritte a Babbo Natale, dalle 10:00 alle 13:00. A cura dell'associazione BittArt. Fa parte del Natale bittese 2026.",
     "start": '2026-12-27T10:00:00+01:00', "end": '2026-12-27T13:00:00+01:00', "location_name": 'MagicLand', "address_complete": 'Via Cavallotti 30, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-natale-bittese-danze-2026", "title": 'Stage di danze tradizionali a Bitti',
     "description": 'Danze sarde con il gruppo folk Sa Bitha, danze del nord Italia e della Francia con il gruppo Bifolc, tarantella calabrese con Giuseppe Pizzimenti. Fa parte del Natale bittese 2026.',
     "start": '2026-12-28T16:00:00+01:00', "end": None, "location_name": 'Salone Parrocchiale', "address_complete": 'Salone Parrocchiale, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-natale-bittese-equilibrio-2026", "title": 'Equilibrio – Pasquale Carzedda in concerto a Bitti',
     "description": 'Con Daniele Amatori al basso, Daniele Barbato Boe al piano e alle tastiere e Marco Cattari alla batteria. Fa parte del Natale bittese 2026.',
     "start": '2026-12-28T20:00:00+01:00', "end": None, "location_name": 'Cineteatro Ariston', "address_complete": 'Cineteatro Ariston, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-natale-bittese-concerto-2026", "title": 'Ballade Ballade Bois, Bifolc e tarantella calabrese a Bitti',
     "description": 'Concerto con Ballade Ballade Bois, il gruppo Bifolc e Giuseppe Pizzimenti con Carlo Martorano. Fa parte del Natale bittese 2026.',
     "start": '2026-12-29T18:30:00+01:00', "end": None, "location_name": 'Cineteatro Ariston', "address_complete": 'Cineteatro Ariston, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [NIGHT, TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-aspettando-cortes-bitti-2026", "title": 'Aspettando Cortes de Natale a Bitti',
     "description": 'Street food tradizionale in piazza. Alle 17:30 accensione dei fuochi, alle 18:30 discesa di Babbo Natale con doni ai bambini, alle 19:30 polentata e castagnata, alle 20:00 musica dal vivo e balli sardi con Sonos de Traditzione.',
     "start": '2026-12-30T17:30:00+01:00', "end": None, "location_name": 'Piazza Asproni', "address_complete": 'Piazza Asproni, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-cortes-de-natale-bitti-2026", "title": "Cortes de Natale a Bitti – il rito di S'Arina Capute",
     "description": "Dalle 8:00 distribuzione di S'Arina Capute in paese. Dalle 10:00 musica itinerante con il gruppo Tres di Carlo Boeddu, dalle 11:00 alle 13:00 canto a tenore Romanzesu al Museo della civiltà pastorale e contadina, dalle 12:00 punti ristoro e street food. Alle 17:00 Te Deum a San Giorgio Martire, alle 18:30 Sas Bulustrinas al Salone Parrocchiale, poi l'uscita di Su Nenneddu verso il museo.",
     "start": '2026-12-31T08:00:00+01:00', "end": '2026-12-31T20:00:00+01:00', "location_name": 'Centro storico', "address_complete": 'Piazza Asproni, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-capodanno-bitti-equipe-84-2027", "title": 'Capodanno a Bitti con gli Equipe 84',
     "description": 'Dalle 23:00 concerto degli Equipe 84, brindisi di mezzanotte e DJ set. Panini e bar a cura del Comitato San Giorgio Martire, leve 2002 e 1992.',
     "start": '2026-12-31T23:00:00+01:00', "end": None, "location_name": 'Piazza Asproni', "address_complete": 'Piazza Asproni, Bitti',
     "lat": 40.475, "lon": 9.382, "moods": [NEWYEAR, NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/in_bitti/"},
    {"id": "manual-nufactory-premiazioni-nuoro-2026", "title": 'NuFactory Festival – nomination e premiazioni',
     "description": 'Serata finale del festival con i progetti di 140 ragazzi e ragazze di Nuoro tra cinema, fotografia, musica, digital e teatro. Ingresso libero. Orario nel programma sul sito.',
     "start": '2026-12-18T00:00:00+01:00', "end": None, "location_name": 'Auditorium Giovanni Lilliu, ISRE', "address_complete": 'Auditorium Giovanni Lilliu, Nuoro',
     "lat": 40.319, "lon": 9.335, "moods": [CULTURE], "is_free": True, "price": None,
     "link": "https://www.nufactory.zone/festival/"},
    {"id": "manual-i-fiori-inout-cagliari-2026", "title": 'I Fiori 2026 – sette nuove voci dal vivo',
     "description": "Live di presentazione dell'Accademia de I Fiori di S'ard: Elisa Origa, Mara Orsini, Oxana Giulia Parodo, Elena Marongiu, Elisa Moreddu, Roberto Rundeddu e Sara Setzu. Biglietti su Sardinia Ticket.",
     "start": '2026-12-29T21:30:00+01:00', "end": None, "location_name": 'InOut Music Club', "address_complete": 'Viale Marconi 173/c, Cagliari',
     "lat": 39.23, "lon": 9.137, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://shop.sardiniaticket.com/prenota-nomapsvg.php?negozio_evento_id=1195"},
    {"id": "manual-armonie-natale-martis-pili-2026", "title": 'Alessandro Pili – XX anni di legislatura del sindaco di Scraffingiu',
     "description": "Spettacolo comico e satirico, Ethno's Music Festival. Fa parte di Armonie di Natale 2026, a Martis.",
     "start": '2026-12-18T21:00:00+01:00', "end": None, "location_name": 'Centro Polivalente V. Migaleddu', "address_complete": 'Centro Polivalente V. Migaleddu, Martis',
     "lat": 40.779, "lon": 8.807, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-armonie-natale-martis-babbo-2026", "title": 'Aspettando Babbo Natale a Martis',
     "description": 'Consegna delle letterine e foto ricordo con Babbo Natale. Fa parte di Armonie di Natale 2026, a Martis.',
     "start": '2026-12-19T17:00:00+01:00', "end": None, "location_name": 'Piazza Regina Elena', "address_complete": 'Piazza Regina Elena, Martis',
     "lat": 40.779, "lon": 8.807, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-armonie-natale-martis-commedia-2026", "title": 'Pasion Prohibida, El Niño peloso – commedia a Martis',
     "description": "Commedia di BobòScianèl, Ethno's Music Festival. Fa parte di Armonie di Natale 2026, a Martis.",
     "start": '2026-12-20T19:00:00+01:00', "end": None, "location_name": 'Centro Polivalente V. Migaleddu', "address_complete": 'Centro Polivalente V. Migaleddu, Martis',
     "lat": 40.779, "lon": 8.807, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-armonie-natale-martis-canepa-2026", "title": 'Gran Concerto di Natale a Martis – Corale Luigi Canepa',
     "description": "Concerto con l'Associazione Corale Luigi Canepa di Sassari. Fa parte di Armonie di Natale 2026, a Martis.",
     "start": '2026-12-22T19:00:00+01:00', "end": None, "location_name": 'Chiesa di San Giovanni', "address_complete": 'Chiesa di San Giovanni, Martis',
     "lat": 40.779, "lon": 8.807, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-armonie-natale-martis-nulvi-2026", "title": 'Gran Concerto di fine anno a Martis – Coro di Nulvi',
     "description": "Coro di Nulvi diretto da Fabrizio Mangatia, Ethno's Music Festival. Fa parte di Armonie di Natale 2026, a Martis.",
     "start": '2026-12-29T20:00:00+01:00', "end": None, "location_name": 'Centro Polivalente V. Migaleddu', "address_complete": 'Centro Polivalente V. Migaleddu, Martis',
     "lat": 40.779, "lon": 8.807, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-armonie-natale-martis-tombola-2026", "title": 'Tombola della Befana a Martis',
     "description": 'Tombola per tutta la popolazione. Fa parte di Armonie di Natale 2026, a Martis.',
     "start": '2027-01-06T16:00:00+01:00', "end": None, "location_name": 'Centro Polivalente V. Migaleddu', "address_complete": 'Centro Polivalente V. Migaleddu, Martis',
     "lat": 40.779, "lon": 8.807, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-pentolaccia-cavallo-benetutti-2027", "title": 'XVI Pentolaccia a Cavallo Benetuttese',
     "description": "Due giorni di carnevale a cavallo, venerdì 5 e sabato 6 febbraio, a cura dell'Associazione Ippica Benetuttese. Orari da annunciare.",
     "start": '2027-02-05T00:00:00+01:00', "end": '2027-02-06T23:59:00+01:00', "location_name": 'Benetutti', "address_complete": 'Benetutti',
     "lat": 40.457, "lon": 9.167, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.pentolacciabenetutti.it"},
    {"id": "manual-pictionary-studioitte-cagliari-2026", "title": 'Pictionary natalizio da studioITTE',
     "description": 'Gioco a squadre dalle 19:00 alle 22:00. Serve il bigliettino di iscrizione: si ritira in studio o si prenota con un messaggio.',
     "start": '2026-12-19T19:00:00+01:00', "end": '2026-12-19T22:00:00+01:00', "location_name": 'studioITTE', "address_complete": 'Via San Domenico 42, Cagliari',
     "lat": 39.218, "lon": 9.122, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/studioitte/"},
    {"id": "manual-carrasegare-ulesu-ula-tirso-2027", "title": 'Carrasegare Ulesu 2027 – carnevale di Ula Tirso',
     "description": "Il carnevale tradizionale con le maschere di s'Urtzu e sos Bardianos. Orari da annunciare.",
     "start": '2027-02-20T00:00:00+01:00', "end": None, "location_name": 'Ula Tirso', "address_complete": 'Ula Tirso',
     "lat": 40.043, "lon": 8.903, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/urtzu_e_bardianos_ula_tirso_/"},
    {"id": "manual-fantasias-de-ballos-muros-2026", "title": 'Fantasias de Ballos a Muros',
     "description": 'Serata di musica e balli sardi in piazza con il gruppo Fantasias de Ballos.',
     "start": '2026-12-18T20:30:00+01:00', "end": None, "location_name": 'Piazza Repubblica', "address_complete": 'Piazza Repubblica, Muros',
     "lat": 40.68, "lon": 8.619, "moods": [TRAD, NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/fantasiasdeballos/"},
    {"id": "manual-chirrios-de-nadale-osilo-2026", "title": 'Chirrios de Nadale – premiazione dei presepi rionali a Osilo',
     "description": 'Dalle 19:00 premiazione del contest dei presepi rionali, con la musica live dei Volume2 e Luigi Pilo DJ. A cura del Comune di Osilo.',
     "start": '2026-12-18T19:00:00+01:00', "end": None, "location_name": 'Canonico Liperi', "address_complete": 'Canonico Liperi, Osilo',
     "lat": 40.746, "lon": 8.646, "moods": [TRAD, NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/comune.osilo/"},
    {"id": "manual-resounding-christmas-assemini-2026", "title": 'Resounding Christmas – dal Magnificat di Vivaldi ai canti di Natale',
     "description": "Cori Multi Unum e Polifonica Asseminese, solisti e quintetto d'archi, diretti da Tobia Simone Tuveri. Ingresso a offerta libera, il ricavato va in beneficenza.",
     "start": '2026-12-27T19:15:00+01:00', "end": None, "location_name": 'Parrocchia Beata Vergine del Carmine', "address_complete": 'Parrocchia Beata Vergine del Carmine, Assemini',
     "lat": 39.29, "lon": 9.005, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/polifonica_asseminese/"},
    {"id": "manual-christmas-is-coming-quartu-2026", "title": "Christmas is Coming a Quartu Sant'Elena",
     "description": 'Sabato dalle 10:00 alle 23:00: Christmas Village con artigiani e personaggi steampunk, Muro dei Desideri, artisti che dipingono dal vivo e street food. Calcio 10:00-13:00 e 16:00-19:00, basket kids 16:00-19:00, laboratorio Il mio disco di Natale dai 3 anni 16:30-19:30. Alle 18:00 talk di Mototaccuino con Gli Svalvolati Bikers Cagliari e raccolta fondi per Un Sorriso per la Vita. Dalle 19:00 Sardinia Rockabilly Christmas Party con aperitivo, lezione di rock\'n\'roll, quattro concerti e DJ set.',
     "start": '2026-12-19T10:00:00+01:00', "end": '2026-12-19T23:00:00+01:00', "location_name": 'Piazza Santa Maria e Viale Colombo', "address_complete": "Piazza Santa Maria, Quartu Sant'Elena",
     "lat": 39.241, "lon": 9.184, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://christmasiscoming.eu"},
    {"id": "manual-lughe-istella-tour-loculi-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Loculi",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu, con il coro femminile Intrempas di Orosei diretto da Mina Nanni. Ingresso libero. Apre la rassegna Lùmenes di Paideia, con una testimonianza della comunità e una breve guida all\'ascolto.',
     "start": '2026-12-20T18:00:00+01:00', "end": None, "location_name": 'Chiesa di Nostra Signora della Difesa', "address_complete": 'Chiesa di Nostra Signora della Difesa, Loculi',
     "lat": 40.407, "lon": 9.612, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-escolca-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Escolca",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Luogo e orario da verificare sul profilo degli organizzatori.',
     "start": '2026-12-22T00:00:00+01:00', "end": None, "location_name": 'Escolca', "address_complete": 'Escolca',
     "lat": 39.7, "lon": 9.127, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-monti-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Monti",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero.',
     "start": '2026-12-23T18:30:00+01:00', "end": None, "location_name": 'Chiesa di San Gavino Martire', "address_complete": 'Chiesa di San Gavino Martire, Monti',
     "lat": 40.807, "lon": 9.327, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-gairo-taquisara-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Gairo Taquisara",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Luogo e orario da verificare sul profilo degli organizzatori.',
     "start": '2026-12-24T00:00:00+01:00', "end": None, "location_name": 'Gairo Taquisara', "address_complete": 'Gairo Taquisara',
     "lat": 39.81, "lon": 9.43, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-loceri-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Loceri",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Luogo e orario da verificare sul profilo degli organizzatori.',
     "start": '2026-12-24T00:00:00+01:00', "end": None, "location_name": 'Loceri', "address_complete": 'Loceri',
     "lat": 39.857, "lon": 9.584, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-gairo-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Gairo",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Luogo e orario da verificare sul profilo degli organizzatori.',
     "start": '2026-12-26T00:00:00+01:00', "end": None, "location_name": 'Gairo', "address_complete": 'Gairo',
     "lat": 39.848, "lon": 9.506, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-mogorella-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Mogorella",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Luogo e orario da verificare sul profilo degli organizzatori.',
     "start": '2026-12-27T00:00:00+01:00', "end": None, "location_name": 'Mogorella', "address_complete": 'Mogorella',
     "lat": 39.865, "lon": 8.858, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-lanusei-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Lanusei",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Luogo e orario da verificare sul profilo degli organizzatori.',
     "start": '2026-12-28T00:00:00+01:00', "end": None, "location_name": 'Lanusei', "address_complete": 'Lanusei',
     "lat": 39.879, "lon": 9.541, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-romana-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Romana",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Luogo e orario da verificare sul profilo degli organizzatori.',
     "start": '2026-12-30T00:00:00+01:00', "end": None, "location_name": 'Romana', "address_complete": 'Romana',
     "lat": 40.482, "lon": 8.585, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-onani-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Onanì",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Luogo e orario da verificare sul profilo degli organizzatori.',
     "start": '2027-01-01T00:00:00+01:00', "end": None, "location_name": 'Onanì', "address_complete": 'Onanì',
     "lat": 40.485, "lon": 9.443, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-oniferi-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Oniferi",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Luogo e orario da verificare sul profilo degli organizzatori.',
     "start": '2027-01-05T00:00:00+01:00', "end": None, "location_name": 'Oniferi', "address_complete": 'Oniferi',
     "lat": 40.27, "lon": 9.17, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
    {"id": "manual-lughe-istella-tour-ollolai-2026", "title": "Lughe 'e Istella – concerto a lume di candela a Ollolai",
     "description": 'Musica della tradizione sarda con Roberto Tangianu, Peppino Bande, Carlo Crisponi e Gianbattista Longu. Ingresso libero. Ultima data del tour.',
     "start": '2027-01-06T19:00:00+01:00', "end": None, "location_name": 'Chiesa di San Michele', "address_complete": 'Chiesa di San Michele, Ollolai',
     "lat": 40.168, "lon": 9.179, "moods": [TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/bandetangianu/"},
]

# Posters sent by Chiara on 17/12/2026
MANUAL_EVENTS += [
    {"id": "manual-first-last-dance-abetone-2026", "title": "First Last Dance live all'Abetone Music Bar",
     "description": "Serata rock con i First Last Dance, gruppo che promette di far ridere, piangere e ballare.",
     "start": "2026-12-23T21:00:00+01:00", "end": None,
     **ABETONE, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/abetonemusicbar/"},
    {"id": "manual-buona-novella-aism-sassari-2026", "title": 'La Buona Novella di De André – concerto per i 40 anni di AISM Sassari',
     "description": "Concerto di beneficenza con Carlo Doneddu, l'Ensemble e il Coro Laborintus, arrangiamenti di Gabriele Verdinelli, direzione di Daniele Manca. Durante la serata si apre il tesseramento AISM 2027. Biglietti 10 € più prevendita su Boxoffice Sardegna e alle Messaggerie Sarde.",
     "start": '2026-12-19T20:30:00+01:00', "end": None, "location_name": 'Teatro Civico', "address_complete": 'Corso Vittorio Emanuele II, Sassari',
     "lat": 40.7275, "lon": 8.5595, "moods": [NIGHT, CULTURE], "is_free": None, "price": 10.0,
     "link": "https://www.boxofficesardegna.it"},
    {"id": "manual-desteenazione-natale-olbia-2026", "title": 'Festa di Natale + Disco-desTEENazione a Olbia',
     "description": 'Giochi, musica e DJ set di Latte e Cereali, dalle 17:00 alle 20:00, nello spazio per adolescenti desTEENazione. Ingresso libero.',
     "start": '2026-12-22T17:00:00+01:00', "end": '2026-12-22T20:00:00+01:00', "location_name": 'desTEENazione Olbia', "address_complete": 'Via Perugia 3, Olbia',
     "lat": 40.921, "lon": 9.496, "moods": [NIGHT], "is_free": True, "price": None,
     "link": "https://www.instagram.com/desteenazione_ats_olbia/"},
    {"id": "manual-rockabilly-christmas-quartu-2026", "title": 'Sardinia Rockabilly Christmas Party a Quartu',
     "description": "Dalle 19:00 salto negli anni '50 con aperitivo, lezione di rock'n'roll, quattro concerti dal vivo e DJ set. Fa parte di Christmas is Coming 2026.",
     "start": '2026-12-19T19:00:00+01:00', "end": '2026-12-19T23:00:00+01:00', "location_name": 'Piazza Santa Maria', "address_complete": "Piazza Santa Maria, Quartu Sant'Elena",
     "lat": 39.241, "lon": 9.184, "moods": [NIGHT], "is_free": None, "price": None,
     "link": "https://christmasiscoming.eu"},
    {"id": "manual-bonas-festas-gavoi-deledda-2026", "title": 'Grazia Deledda la rivoluzionaria – film a Gavoi',
     "description": "Proiezione del film del 2021 di Cecilia Mangini e Paolo Pisanelli, per Il Cinema incontra le piccole comunità dell'associazione Malik. Fa parte di Bonas Festas, Natale a Gavoi 2026.",
     "start": '2026-12-19T18:00:00+01:00', "end": None, "location_name": 'Museo del Fiore Sardo', "address_complete": 'Via Margherita 9, Gavoi',
     "lat": 40.1617, "lon": 9.1944, "moods": [CINEMA, CULTURE], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccn.gavoi/"},
    {"id": "manual-bonas-festas-gavoi-visioni-22-2026", "title": 'Visioni Sarde – cortometraggi a Gavoi',
     "description": 'Proiezione di cortometraggi dalle 10:00, a cura della Biblioteca F.lli Satta. Fa parte di Bonas Festas, Natale a Gavoi 2026.',
     "start": '2026-12-22T10:00:00+01:00', "end": None, "location_name": 'Museo del Fiore Sardo', "address_complete": 'Via Margherita 9, Gavoi',
     "lat": 40.1617, "lon": 9.1944, "moods": [CINEMA], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccn.gavoi/"},
    {"id": "manual-bonas-festas-gavoi-recita-2026", "title": 'Una capanna in prestito – recita ACR a Gavoi',
     "description": "Recita di Natale dei bambini dell'ACR. Fa parte di Bonas Festas, Natale a Gavoi 2026.",
     "start": '2026-12-23T20:30:00+01:00', "end": None, "location_name": 'Salone Parrocchiale', "address_complete": 'Salone Parrocchiale, Gavoi',
     "lat": 40.1617, "lon": 9.1944, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccn.gavoi/"},
    {"id": "manual-bonas-festas-gavoi-gospel-2026", "title": 'Nathan Mitchell & The Voice of Inspiration – gospel a Gavoi',
     "description": 'Concerto gospel della vigilia di Natale. Fa parte di Bonas Festas, Natale a Gavoi 2026.',
     "start": '2026-12-24T18:30:00+01:00', "end": None, "location_name": 'Parrocchia San Gavino', "address_complete": 'Parrocchia San Gavino, Gavoi',
     "lat": 40.1617, "lon": 9.1944, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccn.gavoi/"},
    {"id": "manual-bonas-festas-gavoi-eufonia-2026", "title": 'Cantigos de Nadale – Coro Eufonia a Gavoi',
     "description": 'Canti di Natale con il Coro Eufonìa diretto da Mauro Lisei, il Coro di Nulvi, il coro Cantos de Jara di Gesturi e le voci bianche degli istituti comprensivi di Gavoi e Nuoro. Fa parte di Bonas Festas, Natale a Gavoi 2026.',
     "start": '2026-12-27T18:30:00+01:00', "end": None, "location_name": 'Parrocchia San Gavino', "address_complete": 'Parrocchia San Gavino, Gavoi',
     "lat": 40.1617, "lon": 9.1944, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccn.gavoi/"},
    {"id": "manual-bonas-festas-gavoi-tombolata-2026", "title": 'Tombolata a Gavoi',
     "description": 'Pomeriggio di tombola. Fa parte di Bonas Festas, Natale a Gavoi 2026.',
     "start": '2026-12-28T15:30:00+01:00', "end": None, "location_name": 'Salone Parrocchiale', "address_complete": 'Salone Parrocchiale, Gavoi',
     "lat": 40.1617, "lon": 9.1944, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccn.gavoi/"},
    {"id": "manual-bonas-festas-gavoi-visioni-29-2026", "title": 'Visioni Sarde e jocos de mesa per bambini a Gavoi',
     "description": 'Cortometraggi e giochi da tavolo per bambini dai 6 ai 10 anni, dalle 10:00 alle 12:00, a cura della Biblioteca F.lli Satta. Fa parte di Bonas Festas, Natale a Gavoi 2026.',
     "start": '2026-12-29T10:00:00+01:00', "end": '2026-12-29T12:00:00+01:00', "location_name": 'Museo del Fiore Sardo', "address_complete": 'Via Margherita 9, Gavoi',
     "lat": 40.1617, "lon": 9.1944, "moods": [CINEMA], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccn.gavoi/"},
    {"id": "manual-bonas-festas-gavoi-giochi-legno-2027", "title": 'Grandi Giochi di Legno a Gavoi',
     "description": "Giochi in piazza per bambini dalle 15:30 alle 18:30, con l'associazione culturale Lughené. Fa parte di Bonas Festas, Natale a Gavoi 2026.",
     "start": '2027-01-04T15:30:00+01:00', "end": '2027-01-04T18:30:00+01:00', "location_name": 'Piazza San Gavino', "address_complete": 'Piazza San Gavino, Gavoi',
     "lat": 40.1617, "lon": 9.1944, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccn.gavoi/"},
    {"id": "manual-bonas-festas-gavoi-befana-2027", "title": 'Le calze della Befana a Gavoi',
     "description": 'Consegna delle calze ai bambini dalle 16:00 alle 18:00, con Pro Loco e ACR Gavoi. Fa parte di Bonas Festas, Natale a Gavoi 2026.',
     "start": '2027-01-06T16:00:00+01:00', "end": '2027-01-06T18:00:00+01:00', "location_name": 'Piazza San Gavino', "address_complete": 'Piazza San Gavino, Gavoi',
     "lat": 40.1617, "lon": 9.1944, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccn.gavoi/"},
]

# Posters sent by Chiara on 17/12/2026 (morning)
MANUAL_EVENTS += [
    {"id": "manual-moto-epoca-cagliari-2026", "title": "Cagliari in moto nel passato – mostra di moto d'epoca",
     "description": 'Moto dal 1921 in poi, a cura del Motoclub Cagliari 1968: moto della Seconda guerra mondiale, Lambrette, Vespe con sidecar, Moto Guzzi, Gilera, Laverda, Caballero e Ciao. Aperta 10:00-17:00 il 21, 22, 23, 24 e 26 dicembre, chiusa il 25. Martedì 22 dalle 15:00 alle 17:00 incontro aperto a tutti su BMW K 100, air bag e Moto Guzzi V7. Ingresso libero.',
     "start": '2026-12-21T10:00:00+01:00', "end": '2026-12-26T17:00:00+01:00', "location_name": 'Passeggiata Coperta, Bastione di Saint Remy', "address_complete": 'Bastione di Saint Remy, Cagliari',
     "lat": 39.2159, "lon": 9.1164, "moods": [CULTURE], "is_free": True, "price": None,
     "link": "https://www.instagram.com/monumentidicagliari/"},
    {"id": "manual-aeras-festivalguer-alghero-2026", "title": 'Aéras N.2, il suono della seta – chiusura di FestivAlguer',
     "description": 'Installazione sonora di Gabriele Marangoni per corde di seta, soprano, performer e live elettronica, con Ayumi Togo ed Eleonora Steri. A seguire DJ set en travesti.',
     "start": '2026-12-20T16:30:00+01:00', "end": None, "location_name": 'Forte della Maddalena', "address_complete": 'Forte della Maddalena, Alghero',
     "lat": 40.5582, "lon": 8.316, "moods": [CULTURE, NIGHT], "is_free": None, "price": None,
     "link": "https://www.expopteatro.net"},
    {"id": "manual-rodari-natale-alghero-2026", "title": 'Rodari Club Natale – favole per bambini ad Alghero',
     "description": 'Spettacolo interattivo di e con Ignazio Chessa (Lo Teatrì) sulle Favole al telefono di Gianni Rodari. A seguire laboratorio di addobbi, truccabimbi e il saluto di Babbo Natale. Dalle 17:00 alle 19:30, per bambini e famiglie.',
     "start": '2026-12-17T17:00:00+01:00', "end": '2026-12-17T19:30:00+01:00', "location_name": "Largo Guillot, Sant'Agostino", "address_complete": 'Largo Guillot, Alghero',
     "lat": 40.5565, "lon": 8.3225, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ccnsantagostino/"},
    {"id": "manual-ville-couelle-arzachena-2026", "title": 'Ville Couëlle aperte – visite a La Grotta di Monti Mannu',
     "description": "Visite guidate gratuite alla villa dell'architetto Jacques Couëlle, futura sede del Museo della Costa Smeralda, dalle 9:30 alle 15:00. Solo su prenotazione: i posti risultano esauriti. Per le prossime aperture: ufficio turistico di Arzachena, 0789 844055.",
     "start": '2026-12-19T09:30:00+01:00', "end": '2026-12-20T15:00:00+01:00', "location_name": 'Ville Couëlle, Monti Mannu', "address_complete": 'Monti Mannu, Abbiadori, Arzachena',
     "lat": 41.085, "lon": 9.53, "moods": [CULTURE], "is_free": True, "price": None,
     "link": "https://www.olbia.it/arzachena-apertura-straordinaria-delle-ville-di-jacques-couelle"},
    {"id": "manual-tombolata-disney-tissi-2026", "title": 'Tombolata Disney a Tissi',
     "description": 'Tombola per grandi e piccini con la Biblioteca di Tissi. I bambini sotto i 6 anni vanno accompagnati. Per partecipare scrivi a tissi@corosfigulinas.it.',
     "start": '2026-12-21T17:30:00+01:00', "end": None, "location_name": 'CAS – Centro di Aggregazione Sociale', "address_complete": 'Via Municipale, Tissi',
     "lat": 40.6775, "lon": 8.5605, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/bibliotecatissi/"},
    {"id": "manual-ciak-si-legge-nuoro-2026", "title": 'Ciak si legge – dialogo tra brindisi, immagini e parole',
     "description": "Menu letterari con Gianluigi Bacchetta e Tommaso Sussarello, alla Fiera regionale del libro Un'isola e i suoi libri.",
     "start": '2026-12-18T13:00:00+01:00', "end": None, "location_name": 'Ex Artiglieria', "address_complete": 'Viale Sardegna, Nuoro',
     "lat": 40.3213, "lon": 9.33, "moods": [CULTURE], "is_free": None, "price": None,
     "link": "https://www.instagram.com/ilissoedizioni/"},
    {"id": "manual-fantasias-de-ballos-mandas-2026", "title": 'Fantasias de Ballos a Mandas',
     "description": 'Musica e balli sardi in piazza con il gruppo Fantasias de Ballos, durante Saboris Antigus.',
     "start": '2026-12-20T17:00:00+01:00', "end": None, "location_name": "Piazza 150° Unità d'Italia", "address_complete": "Piazza 150° Unità d'Italia, Mandas",
     "lat": 39.655, "lon": 9.13, "moods": [TRAD, NIGHT], "is_free": None, "price": None,
     "link": "https://www.instagram.com/fantasiasdeballos/"},
    {"id": "manual-saboris-antigus-mandas-2026", "image": "https://www.eventiinsardegna.it/wp-content/uploads/2026/09/saboris-antigus-2026.jpg", "title": 'Saboris Antigus a Mandas',
     "description": "Ultima tappa della rassegna, dalle 9:00 con bancarelle, laboratori, punti ristoro, artisti e musica itinerante in centro. Dalle 10:00 Casa di Babbo Natale, auto d'epoca e laboratori di pasta fresca; alle 10:30 e nel pomeriggio la lavorazione del formaggio. Spettacoli di magia dalle 11:00 e dalle 15:00, pranzo tipico alle 13:00. Alle 17:00 Fantasias de Ballos in piazza 150° Unità d'Italia, alle 19:00 gran finale con fuochi d'artificio al Compendio Sant'Antonio.",
     "start": '2026-12-20T09:00:00+01:00', "end": None, "location_name": 'Centro storico', "address_complete": 'Mandas',
     "lat": 39.655, "lon": 9.13, "moods": [FOOD, TRAD], "is_free": None, "price": None,
     "link": "https://www.eventiinsardegna.it/saboris-antigus-2026-calendario-date-paesi/"},
    {"id": "manual-sagra-salsiccia-villanova-tulo-2026", "title": 'Sagra della salsiccia a Villanova Tulo',
     "description": 'Terza edizione, dedicata alla salsiccia biddanoesa: degustazioni gratuite di salsiccia e di fregula con salsiccia, salsiccia alla brace, show cooking con Chef Cozzina e laboratori gastronomici. Espositori di agroalimentare e artigianato, animazione per bambini con Babbo Natale e area camper. Alle 16:30 musica con i Poesias. Ingresso gratuito. Orario di apertura da confermare con la Pro Loco: 329 071 0932.',
     "start": '2026-12-20T00:00:00+01:00', "end": None, "location_name": 'Piazza Benvenuto Lobina', "address_complete": 'Piazza Benvenuto Lobina, Villanova Tulo',
     "lat": 39.781, "lon": 9.214, "moods": [FOOD, TRAD], "is_free": True, "price": None,
     "link": "https://www.viaggiando-italia.it/sagra-della-salsiccia-a-villanova-tulo-il-20-dicembre-tra-sapori-sardi-e-tradizioni-di-natale/"},
    {"id": "manual-arte-sapori-ghilarza-2026", "title": 'Arte & Sapori a Ghilarza',
     "description": 'Artigiani, produttori ed espositori lungo corso Umberto, per una giornata dedicata alle eccellenze del territorio. Orari non indicati: verifica con gli organizzatori.',
     "start": '2026-12-20T00:00:00+01:00', "end": None, "location_name": 'Corso Umberto', "address_complete": 'Corso Umberto, Ghilarza',
     "lat": 40.12, "lon": 8.836, "moods": [FOOD, TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/tcs_telecostasmeralda/"},
    {"id": "manual-sos-furraghes-borutta-2026", "title": 'Sos Furraghes – la festa delle antiche fornaci a Borutta',
     "description": 'Tre giorni, dal 19 al 21 dicembre, sulla storia del borgo, gli antichi mestieri e le fornaci per la produzione della calce. Orari non indicati: verifica con gli organizzatori.',
     "start": '2026-12-19T00:00:00+01:00', "end": '2026-12-21T23:59:00+01:00', "location_name": 'Borutta', "address_complete": 'Borutta',
     "lat": 40.523, "lon": 8.744, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": "https://esperienzeinsardegna.it/sos-furraghes/"},
    {"id": "manual-strada-vermentino-tempio-2026", "image": "https://www.sardiniaturismo.eu/wp-content/uploads/2026/12/strada_vermentino_DOCG_gallura.png", "title": 'La Strada del Vermentino a Tempio Pausania',
     "description": 'Percorso enogastronomico della mattina con vini, liquori, olio, miele, formaggi e artigianato della Gallura.',
     "start": '2026-12-20T00:00:00+01:00', "end": None, "location_name": 'Piazza Don Minzoni', "address_complete": 'Piazza Don Minzoni, Tempio Pausania',
     "lat": 40.901, "lon": 9.104, "moods": [FOOD], "is_free": None, "price": None,
     "link": "https://www.shmag.it/eventi/14_12_2026/natale-tempio-pausania-programma-2026/"},
    {"id": "manual-cantine-aperte-contini-cabras-2026", "title": 'Cantine Aperte a Natale alla Contini 1898 di Cabras',
     "description": 'Nuove annate e vini del Sinis, musica e gastronomia, dalle 19:30 a mezzanotte. Partecipazione 20 €.',
     "start": '2026-12-18T19:30:00+01:00', "end": '2026-12-18T23:59:00+01:00', "location_name": 'Cantina Contini 1898', "address_complete": 'Via Genova 48, Cabras',
     "lat": 39.93, "lon": 8.532, "moods": [FOOD, NIGHT], "is_free": None, "price": 20.0,
     "link": "https://vinicontini.com"},
    {"id": "manual-presepe-vivente-genoni-2026", "title": 'Presepe vivente di Genoni',
     "description": 'Dalle 17:30 la Natività tra antichi mestieri, da piazza Gramsci e via San Pietro fino alla parrocchia di Santa Barbara.',
     "start": '2026-12-19T17:30:00+01:00', "end": None, "location_name": 'Piazza Antonio Gramsci', "address_complete": 'Piazza Antonio Gramsci, Genoni',
     "lat": 39.796, "lon": 9.007, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.shmag.it/eventi/13_12_2026/cosa-fare-sardegna-14-20-dicembre-2026/"},
    {"id": "manual-natale-villa-piercy-morricone-2026", "title": 'Natale in Villa Piercy – Ennio Morricone a lume di candela',
     "description": 'Visita guidata e concerto Christmas Candle Experience, con archi, pianoforte e voci. Ingresso al concerto libero e gratuito. Info 329 027 5598.',
     "start": '2026-12-19T15:30:00+01:00', "end": None, "location_name": 'Villa Piercy', "address_complete": 'Località Badde Salighes, Bolotana',
     "lat": 40.35, "lon": 8.86, "moods": [CULTURE], "is_free": True, "price": None,
     "link": "https://www.instagram.com/villapiercy/"},
    {"id": "manual-natale-villa-piercy-coro-2026", "title": "Natale in Villa Piercy – Le Voci dell'Anima",
     "description": 'Visita guidata e concerto a lume di candela con il coro polifonico Sos Lacanarzos de Su Marghine. Ingresso al concerto libero e gratuito. Info 329 027 5598.',
     "start": '2026-12-20T16:00:00+01:00', "end": None, "location_name": 'Villa Piercy', "address_complete": 'Località Badde Salighes, Bolotana',
     "lat": 40.35, "lon": 8.86, "moods": [CULTURE, TRAD], "is_free": True, "price": None,
     "link": "https://www.instagram.com/villapiercy/"},
    {"id": "manual-mercatino-casa-saddi-cagliari-2026", "title": 'Il mercatino di Natale a Casa Saddi',
     "description": 'Prodotti artigianali e alimentari, creazioni artistiche e cosmetici, il 19 e 20 dicembre dalle 10:00 alle 20:00. Domenica alle 11:00 la Corale Polifonica In Cordis Jubilo, alle 18:00 il Coro Folkloristico della Sardegna.',
     "start": '2026-12-19T10:00:00+01:00', "end": '2026-12-20T20:00:00+01:00', "location_name": 'Casa Saddi', "address_complete": 'Casa Saddi, Pirri, Cagliari',
     "lat": 39.24, "lon": 9.117, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/casasaddi/"},
]

# Posters sent by Chiara on 17/12/2026 (lunchtime)
MANUAL_EVENTS += [
    {"id": "manual-presepi-rionali-coghinas-2026", "title": 'Presepi rionali a Santa Maria Coghinas',
     "description": 'Passeggiata tra le vie del paese per scoprire i presepi preparati dai rioni, dalle 20:00. Fa parte del Natale Coghinese.',
     "start": "2026-12-18T20:00:00+01:00", "end": None, "location_name": 'Centro storico', "address_complete": 'Santa Maria Coghinas',
     "lat": 40.904, "lon": 8.864, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-natale-chiaramonti-laboratorio-2026", "title": 'Laboratorio di Natale a Chiaramonti',
     "description": 'Secondo appuntamento con il laboratorio di Natale. Fa parte di Natale a Chiaramonti, con Comune e Pro Loco. Orario e luogo non indicati: verifica con la Pro Loco.',
     "start": "2026-12-19T00:00:00+01:00", "end": None, "location_name": 'Chiaramonti', "address_complete": 'Chiaramonti',
     "lat": 40.75, "lon": 8.821, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-natale-chiaramonti-vilsait-2026", "title": 'Concerto del Gruppo strumentale Vilsait a Chiaramonti',
     "description": 'Concerto di Natale del Gruppo strumentale Vilsait. Fa parte di Natale a Chiaramonti, con Comune e Pro Loco. Orario e luogo non indicati: verifica con la Pro Loco.',
     "start": "2026-12-20T00:00:00+01:00", "end": None, "location_name": 'Chiaramonti', "address_complete": 'Chiaramonti',
     "lat": 40.75, "lon": 8.821, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-natale-chiaramonti-meritevoli-2026", "title": 'Premiazione dei meritevoli a Chiaramonti',
     "description": 'Premi a chi si è distinto nello studio e nello sport. Fa parte di Natale a Chiaramonti, con Comune e Pro Loco. Orario e luogo non indicati: verifica con la Pro Loco.',
     "start": "2026-12-22T00:00:00+01:00", "end": None, "location_name": 'Chiaramonti', "address_complete": 'Chiaramonti',
     "lat": 40.75, "lon": 8.821, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-natale-chiaramonti-tombolata-2026", "title": 'Super tombolata a Chiaramonti',
     "description": 'Tombolata di Natale aperta al paese. Fa parte di Natale a Chiaramonti, con Comune e Pro Loco. Orario e luogo non indicati: verifica con la Pro Loco.',
     "start": "2026-12-27T00:00:00+01:00", "end": None, "location_name": 'Chiaramonti', "address_complete": 'Chiaramonti',
     "lat": 40.75, "lon": 8.821, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-natale-chiaramonti-poeti-2026", "title": 'Incontro con i poeti a Chiaramonti',
     "description": 'Incontro dedicato alla poesia. Fa parte di Natale a Chiaramonti, con Comune e Pro Loco. Orario e luogo non indicati: verifica con la Pro Loco.',
     "start": "2026-12-29T00:00:00+01:00", "end": None, "location_name": 'Chiaramonti', "address_complete": 'Chiaramonti',
     "lat": 40.75, "lon": 8.821, "moods": [CULTURE, TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-natale-chiaramonti-caccia-tesoro-2027", "title": 'Caccia al tesoro a Chiaramonti',
     "description": 'La grande fabbrica delle parole: caccia al tesoro per bambini dai 6 agli 11 anni, alle 15:00, con arrivo alla comunità alloggio Le Rondini. Iscrizione obbligatoria: Caterina, 340 6201788. Fa parte di Natale a Chiaramonti, con Comune e Pro Loco.',
     "start": "2027-01-04T15:00:00+01:00", "end": None, "location_name": 'Biblioteca comunale', "address_complete": 'Biblioteca comunale, Chiaramonti',
     "lat": 40.75, "lon": 8.821, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-natale-chiaramonti-befana-2027", "title": 'Arriva la Befana a Chiaramonti',
     "description": 'La Befana chiude il programma natalizio. Fa parte di Natale a Chiaramonti, con Comune e Pro Loco. Orario e luogo non indicati: verifica con la Pro Loco.',
     "start": "2027-01-06T00:00:00+01:00", "end": None, "location_name": 'Chiaramonti', "address_complete": 'Chiaramonti',
     "lat": 40.75, "lon": 8.821, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/visit_anglona/"},
    {"id": "manual-capodanno-santantioco-2027", "title": "Capodanno a Sant'Antioco: Alfa",
     "description": "Concerto di Alfa in piazza e dj set per la notte di San Silvestro. Ingresso libero.",
     "start": "2026-12-31T22:00:00+01:00", "end": None, "location_name": "Piazza Ferralasco", "address_complete": "Piazza Ferralasco, Sant'Antioco",
     "lat": 39.066, "lon": 8.456, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
     "link": "https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf"},
]

# Siurgus Donigala, Guasila, Teulada, Alghero: posters sent on 18/12/2026
MANUAL_EVENTS += [
    {"id": 'manual-esperienza-nuragica-siurgus-2026', "title": "Vivi l'esperienza nuragica – mostra interattiva a Siurgus Donigala",
     "description": 'Aperta solo il 20, 22, 24, 26, 27 e 29 dicembre e il 2 gennaio, dalle 16:00 alle 18:00. Mostra archeologica con riproduzioni di reperti, ricostruzioni, contenuti multimediali, modelli 3D e giochi interattivi sulla civiltà nuragica. Ingresso gratuito. A cura del Comune con ANTES.',
     "start": '2026-12-20T16:00:00+01:00', "end": '2027-01-02T18:00:00+01:00', "location_name": 'Sala polivalente, via Giovanni XXIII', "address_complete": 'Sala polivalente, via Giovanni XXIII, Siurgus Donigala',
     "lat": 39.6, "lon": 9.188, "moods": [CULTURE], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/_antes_/'},
    {"id": 'manual-campidano-rewind-guasila-2026', "title": 'Campidano Rewind a Guasila – i ricordi del paese',
     "description": 'Primo incontro per costruire insieme, a partire dai ricordi, un archivio della comunità aperto e vivo. Dalle 16:30 alle 19:00. Progetto della Società Umanitaria – Cineteca Sarda con il Comune di Guasila.',
     "start": '2026-12-21T16:30:00+01:00', "end": '2026-12-21T19:00:00+01:00', "location_name": 'Sala SIC, ex Monte Granatico, piazza Municipio 1', "address_complete": 'Sala SIC, ex Monte Granatico, piazza Municipio 1, Guasila',
     "lat": 39.559, "lon": 9.046, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/campidanorewind/'},
    {"id": 'manual-teulada-villaggio-2026', "title": 'Il magico villaggio di Babbo Natale a Teulada',
     "description": 'Dalle 16:30 alle 20:00 elfi, mascotte, giochi e animazione per i bambini, con zucchero filato e popcorn offerti ai più piccoli. Dalle 17:00 si imbuca la letterina nella casetta di Babbo Natale. Fa parte di Teulada, il Borgo Incantato.',
     "start": '2026-12-23T16:30:00+01:00', "end": '2026-12-23T20:00:00+01:00', "location_name": 'Piazza Fontana', "address_complete": 'Piazza Fontana, Teulada',
     "lat": 38.968, "lon": 8.773, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitteulada/'},
    {"id": 'manual-teulada-radio-2026', "title": 'Dietro le quinte della radio – Teulada',
     "description": 'Presentazione del progetto realizzato dai ragazzi dello Spazio Giovani con Radio RCT 103.5. Dalle 19:30 alle 21:30. Fa parte di Teulada, il Borgo Incantato.',
     "start": '2026-12-23T19:30:00+01:00', "end": '2026-12-23T21:30:00+01:00', "location_name": 'Piazza Fontana', "address_complete": 'Piazza Fontana, Teulada',
     "lat": 38.968, "lon": 8.773, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitteulada/'},
    {"id": 'manual-teulada-circo-2026', "title": 'Circo a Tre Ruote a Teulada',
     "description": 'Spettacoli circensi per bambini con Fogli Volanti, dalle 16:30. Panini, friggitoria, patatine e bibite. Fa parte di Teulada, il Borgo Incantato.',
     "start": '2026-12-26T16:30:00+01:00', "end": None, "location_name": 'Piazza Fontana', "address_complete": 'Piazza Fontana, Teulada',
     "lat": 38.968, "lon": 8.773, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitteulada/'},
    {"id": 'manual-teulada-armonias-ballu-2026', "title": 'Armonias de Ballu a Teulada',
     "description": 'Musica e balli della tradizione sarda in piazza, dalle 18:30. Fa parte di Teulada, il Borgo Incantato.',
     "start": '2026-12-26T18:30:00+01:00', "end": None, "location_name": 'Piazza Fontana', "address_complete": 'Piazza Fontana, Teulada',
     "lat": 38.968, "lon": 8.773, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitteulada/'},
    {"id": 'manual-teulada-capanna-2026', "title": 'La capanna della Natività – concorso per bambini a Teulada',
     "description": "I bambini realizzano la loro capanna con l'aiuto della famiglia: consegna delle opere, giuria e premi ai primi tre. Iscrizione individuale obbligatoria presso Simona Tabacchi. Orario non indicato sulla locandina. Fa parte di Teulada, il Borgo Incantato.",
     "start": '2026-12-27T00:00:00+01:00', "end": None, "location_name": 'Piazza Fontana', "address_complete": 'Piazza Fontana, Teulada',
     "lat": 38.968, "lon": 8.773, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitteulada/'},
    {"id": 'manual-teulada-is-sinnos-2026', "title": 'Is Sinnos in concerto a Teulada',
     "description": 'Musica dal vivo in piazza alle 18:00, con panini, friggitoria e bibite. Fa parte di Teulada, il Borgo Incantato.',
     "start": '2026-12-27T18:00:00+01:00', "end": None, "location_name": 'Piazza Fontana', "address_complete": 'Piazza Fontana, Teulada',
     "lat": 38.968, "lon": 8.773, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitteulada/'},
    {"id": 'manual-musica-balconi-santagostino-alghero-2026', "title": "Musica dai balconi – Alghero, Sant'Agostino",
     "description": "Musica dal vivo dai balconi del quartiere, dalle 18:00 alle 20:00. Da un'idea di Raimondo Dore.",
     "start": '2026-12-18T18:00:00+01:00', "end": '2026-12-18T20:00:00+01:00', "location_name": "Quartiere di Sant'Agostino", "address_complete": "Quartiere di Sant'Agostino, Alghero",
     "lat": 40.556, "lon": 8.322, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://algheroturismo.eu/event/musica-dai-balconi-christmas-edition/', "image": 'https://algheroturismo.eu/wp-content/uploads/2026/11/WhatsApp-Image-2026-11-26-at-09.02.13-765x1024.jpeg'},
    {"id": 'manual-musica-balconi-centro-alghero-19-2026', "title": 'Musica dai balconi – centro storico di Alghero',
     "description": "Performance musicale itinerante tra Piazza Porta Terra, via Gilbert Ferret e Largo San Francesco, dalle 18:00 alle 20:00. Da un'idea di Raimondo Dore.",
     "start": '2026-12-19T18:00:00+01:00', "end": '2026-12-19T20:00:00+01:00', "location_name": 'Piazza Porta Terra', "address_complete": 'Piazza Porta Terra, Alghero',
     "lat": 40.559, "lon": 8.315, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://algheroturismo.eu/event/musica-dai-balconi-christmas-edition/', "image": 'https://algheroturismo.eu/wp-content/uploads/2026/11/WhatsApp-Image-2026-11-26-at-09.02.13-765x1024.jpeg'},
    {"id": 'manual-musica-balconi-centro-alghero-20-2026', "title": 'Musica dai balconi – centro storico di Alghero',
     "description": "Performance musicale itinerante tra Piazza Porta Terra, via Gilbert Ferret e Largo San Francesco, dalle 18:00 alle 20:00. Da un'idea di Raimondo Dore.",
     "start": '2026-12-20T18:00:00+01:00', "end": '2026-12-20T20:00:00+01:00', "location_name": 'Piazza Porta Terra', "address_complete": 'Piazza Porta Terra, Alghero',
     "lat": 40.559, "lon": 8.315, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://algheroturismo.eu/event/musica-dai-balconi-christmas-edition/', "image": 'https://algheroturismo.eu/wp-content/uploads/2026/11/WhatsApp-Image-2026-11-26-at-09.02.13-765x1024.jpeg'},
]

# Posters sent on 18/12/2026, second batch
MANUAL_EVENTS += [
    {"id": 'manual-agrumi-sassari-colombino-2026', "title": 'Angela Colombino – vinyl dj set da Agrumí',
     "description": "Selezione musicale tutta in vinile per l'aperitivo, dalle 19:00. Info e prenotazioni: 351 9434520.",
     "start": '2026-12-18T19:00:00+01:00', "end": None, "location_name": 'Agrumí Garden Bar, via Usai 31', "address_complete": 'Agrumí Garden Bar, via Usai 31, Sassari',
     "lat": 40.727, "lon": 8.56, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/agrumi_gardenbar/'},
    {"id": 'manual-agrumi-sassari-jazz-swing-2026', "title": 'Christmas in Jazz & Swing da Agrumí',
     "description": "I classici di Natale degli anni '50 e '60 con Silvia Ruiu alla voce e Jacopo Calvia al pianoforte, alle 20:00. Info e prenotazioni: 351 9434520.",
     "start": '2026-12-19T20:00:00+01:00', "end": None, "location_name": 'Agrumí Garden Bar, via Usai 31', "address_complete": 'Agrumí Garden Bar, via Usai 31, Sassari',
     "lat": 40.727, "lon": 8.56, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/agrumi_gardenbar/'},
    {"id": 'manual-agrumi-sassari-vinilica-2026', "title": 'Domenica Vinilica da Agrumí',
     "description": 'Porta i tuoi vinili e mettiti ai piatti: la selezione musicale si fa tutti insieme. Dalle 17:30. Info e prenotazioni: 351 9434520.',
     "start": '2026-12-20T17:30:00+01:00', "end": None, "location_name": 'Agrumí Garden Bar, via Usai 31', "address_complete": 'Agrumí Garden Bar, via Usai 31, Sassari',
     "lat": 40.727, "lon": 8.56, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/agrumi_gardenbar/'},
    {"id": 'manual-avengers-miramare-alghero-2026', "title": 'Avengers: Doomsday al Cinema Miramare',
     "description": 'Tutti i giorni fino al 23 dicembre alle 17:30 e alle 20:30, biglietto unico 8 €. Il 23 alle 20:30 versione originale con sottotitoli in italiano. Il film resta in programma fino al 30 dicembre, ma dopo il 23 gli orari possono cambiare. Il 24 il cinema è chiuso.',
     "start": '2026-12-18T17:30:00+01:00', "end": '2026-12-30T23:00:00+01:00', "location_name": 'Cinema Miramare', "address_complete": 'Cinema Miramare, Alghero',
     "lat": 40.556, "lon": 8.313, "moods": [CINEMA], "is_free": None, "price": 8,
     "link": 'https://www.liveticket.it/cinemamiramarealghero'},
    {"id": 'manual-skin-castelsardo-2026', "title": 'Skin in dj set a Castelsardo',
     "description": 'La voce degli Skunk Anansie in console tra techno, house ed elettronica, la sera prima di Capodanno. Orario e luogo esatto da verificare con il Comune.',
     "start": '2026-12-30T00:00:00+01:00', "end": None, "location_name": 'Castelsardo', "address_complete": 'Castelsardo',
     "lat": 40.914, "lon": 8.713, "moods": [NEWYEAR, NIGHT], "is_free": None, "price": None,
     "link": 'https://www.sardiniapost.it/culture/il-capodanno-di-castelsardo-prende-il-via-il-26-dicembre-sul-palco-roy-paci-jetlag-e-skin-il-31-dicembre-arriva-tommaso-paradiso/', "image": f"{_PUBLIC}/api/posters/manual-capodanno-castelsardo-2027.jpg"},
    {"id": 'manual-capodanno-castelsardo-2027', "title": "Capodanno a Castelsardo: Tommaso Paradiso e Gigi D'Agostino",
     "description": "Tommaso Paradiso in concerto, fuochi d'artificio dalle terrazze del Castello dei Doria e dj set di Gigi D'Agostino. Ingresso libero.",
     "start": '2026-12-31T22:00:00+01:00', "end": None, "location_name": 'Piazza del Novecentenario', "address_complete": 'Piazza del Novecentenario, Castelsardo',
     "lat": 40.914, "lon": 8.713, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
     "link": 'https://www.sardegnaturismo.it/sites/default/files/2026-12/capodanno27_.pdf'},
    {"id": 'manual-ballutundu-orune-2026', "title": 'Ballutundu – tela collettiva a Orune',
     "description": 'Solo il 21, 22 e 28 dicembre e il 4 gennaio. Si ricama insieme una tela collettiva con Simona Falconi. Luogo e orario non indicati: verifica sul suo profilo.',
     "start": '2026-12-21T00:00:00+01:00', "end": '2027-01-04T23:59:00+01:00', "location_name": 'Orune', "address_complete": 'Orune',
     "lat": 40.407, "lon": 9.371, "moods": [CULTURE, TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/simona.falconi/'},
    {"id": 'manual-make-sagra-laconi-2026', "title": 'Make Sagra Great Again – workshop di grafica a mano a Laconi',
     "description": 'Laboratorio con rom.laico per creare una locandina da sagra tutta fatta a mano, con carta, pennarelli, collage e stencil. Dalle 15:00 alle 18:00, massimo 15 partecipanti, 10 € per i materiali.',
     "start": '2026-12-19T15:00:00+01:00', "end": '2026-12-19T18:00:00+01:00', "location_name": 'Centro Culturale, via Don Minzoni', "address_complete": 'Centro Culturale, via Don Minzoni, Laconi',
     "lat": 39.853, "lon": 9.052, "moods": [CULTURE], "is_free": None, "price": 10,
     "link": 'https://www.eventbrite.it/e/make-sagra-great-again-tickets-2006622584166'},
    {"id": 'manual-notte-mercatini-ittiri-2026', "title": 'La Notte dei Mercatini di Natale a Ittiri',
     "description": 'Mercatini in corso Vittorio Emanuele e via Marconi dalle 19:00. Allo stand del Comitato San Giovanni formaggelle e crema di limone. Con la Pro Loco.',
     "start": '2026-12-19T19:00:00+01:00', "end": None, "location_name": 'Corso Vittorio Emanuele e via Marconi', "address_complete": 'Corso Vittorio Emanuele e via Marconi, Ittiri',
     "lat": 40.595, "lon": 8.57, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/_comitato_san_giovanni_ittiri_/'},
    {"id": 'manual-memorie-in-luce-macomer-2026', "title": 'Memorie in luce – le feste religiose di Macomer in foto',
     "description": "Mostra fotografica dell'associazione Sas Coas, fino al 5 gennaio. Inaugurazione il 28 dicembre alle 16:30. Feriali 15:30-18:30, sabato e domenica 10:00-13:00 e 15:00-19:00. Chiusa il 31 dicembre e il 1° gennaio. Ingresso libero.",
     "start": '2026-12-28T16:30:00+01:00', "end": '2027-01-05T18:30:00+01:00', "location_name": 'Ex Alas, via Cavour', "address_complete": 'Ex Alas, via Cavour, Macomer',
     "lat": 40.264, "lon": 8.776, "moods": [CULTURE, TRAD], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/associazionesascoas/'},
    {"id": 'manual-nobel26-massi-mele-nuoro-2026', "title": "Massi Mele – music selection al Nobel '26",
     "description": 'Serata con la selezione musicale di Massi Mele al caffè letterario, dalle 21:30.',
     "start": '2026-12-19T21:30:00+01:00', "end": None, "location_name": "Nobel '26 – caffè letterario", "address_complete": "Nobel '26 – caffè letterario, Nuoro",
     "lat": 40.321, "lon": 9.331, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/nobel_26_nuoro/'},
    {"id": 'manual-holiday-popup-alghero-2026', "title": 'Holiday Pop-Up – The Vintage Collective ad Alghero',
     "description": 'Temporary shop con vintage, artigianato e upcycling, dal 18 dicembre al 5 gennaio. Con Frida, Sinu-i, Soul Kitchen e Whenthepastwaspresent. Orari di apertura non indicati sulla locandina.',
     "start": '2026-12-18T00:00:00+01:00', "end": '2027-01-05T23:59:00+01:00', "location_name": 'Vicolo del Teatro 6', "address_complete": 'Vicolo del Teatro 6, Alghero',
     "lat": 40.559, "lon": 8.313, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/thevintage.collective/'},
    {"id": 'manual-romanico-bosa-2026', "title": 'Le Giornate del Romanico a Bosa – Cartografie del suono',
     "description": 'Coro di Bosa, Cuncordu di Cheremule e Cuncordu di Bulzi con Enzo Favata, alle 18:00. Con la Fondazione Sardegna Isola del Romanico.',
     "start": '2026-12-29T18:00:00+01:00', "end": None, "location_name": 'Chiesa di San Pietro extra muros', "address_complete": 'Chiesa di San Pietro extra muros, Bosa',
     "lat": 40.286, "lon": 8.514, "moods": [CULTURE, TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/corodibosa/'},
    {"id": 'manual-bosa-urban-fest-2026', "title": 'Bosa Urban Fest: MadMan e Low-Red',
     "description": 'Concerto dalle 22:00, con pre e after show di DJ 4AM, Venom, Killa Cruz e Zona Dancers. Ingresso libero.',
     "start": '2026-12-30T22:00:00+01:00', "end": None, "location_name": 'Via delle Conce', "address_complete": 'Via delle Conce, Bosa',
     "lat": 40.295, "lon": 8.499, "moods": [NEWYEAR, NIGHT], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/zona__ca/'},
    {"id": 'manual-ovestclub-xmas-oristano-2026', "title": 'Ovestclub Xmas a Oristano',
     "description": 'Notte di Natale in club con Munir Nadir, Alessio Frino, Whoarefratelli? e Reeval. Dalle 23:00.',
     "start": '2026-12-25T23:00:00+01:00', "end": None, "location_name": 'Lux Club, via Ghilarza', "address_complete": 'Lux Club, via Ghilarza, Oristano',
     "lat": 39.91, "lon": 8.59, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/alessio_frino/'},
]

# Posters sent on 18/12/2026, third batch
MANUAL_EVENTS += [
    {"id": 'manual-sagra-calamaro-stintino-2026', "title": 'Sagra del Calamaro a Stintino',
     "description": "Tre giorni di sapori di mare: il 27 e il 28 dicembre dalle 12:00, il 29 dalle 19:00. Fa parte di Naddali a l'Isthintini.",
     "start": '2026-12-27T12:00:00+01:00', "end": '2026-12-29T23:00:00+01:00', "location_name": 'Stintino', "address_complete": 'Stintino',
     "lat": 40.937, "lon": 8.225, "moods": [FOOD, TRAD], "is_free": None, "price": None,
     "link": 'https://www.shmag.it/eventi/15_12_2026/natale-stintino-2026-tiromancino-programma/'},
    {"id": 'manual-cartoons-stintino-2026', "title": 'Parata dei cartoni animati e laboratori a Stintino',
     "description": "Dalle 10:00 laboratori di lavorazione del latte, giochi e percorsi a ostacoli. Alle 16:00 parata dei personaggi dei cartoni animati e musical finale. I laboratori del latte continuano il 28 dicembre con le tumbarelle. Fa parte di Naddali a l'Isthintini.",
     "start": '2026-12-27T10:00:00+01:00', "end": None, "location_name": 'Stintino', "address_complete": 'Stintino',
     "lat": 40.937, "lon": 8.225, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.shmag.it/eventi/15_12_2026/natale-stintino-2026-tiromancino-programma/'},
    {"id": 'manual-feste-stintino-madonna-2026', "title": 'Il Cervellone e tributo a Madonna a Stintino',
     "description": "Alle 19:30 il gioco quiz Il Cervellone con Gli Amici Immaginari, alle 22:00 tributo a Madonna con Barbara Sanna. Fa parte di Naddali a l'Isthintini.",
     "start": '2026-12-29T19:30:00+01:00', "end": None, "location_name": 'Stintino', "address_complete": 'Stintino',
     "lat": 40.937, "lon": 8.225, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.shmag.it/eventi/15_12_2026/natale-stintino-2026-tiromancino-programma/'},
    {"id": 'manual-feste-stintino-depband-2026', "title": 'Tombolata collettiva e Dep-Band a Stintino',
     "description": "Tombolata alle 17:00 e musica dal vivo con la Dep-Band alle 20:00. Fa parte di Naddali a l'Isthintini.",
     "start": '2026-12-30T17:00:00+01:00', "end": None, "location_name": 'Stintino', "address_complete": 'Stintino',
     "lat": 40.937, "lon": 8.225, "moods": [TRAD, NIGHT], "is_free": None, "price": None,
     "link": 'https://www.shmag.it/eventi/15_12_2026/natale-stintino-2026-tiromancino-programma/'},
    {"id": 'manual-capodanno-sociale-stintino-2026', "title": 'Capodanno sociale a Stintino – cenone',
     "description": "Cenone di San Silvestro tutti insieme dalle 21:00. Costo, luogo e prenotazione non indicati: verifica con la Pro Loco. Fa parte di Naddali a l'Isthintini.",
     "start": '2026-12-31T21:00:00+01:00', "end": None, "location_name": 'Stintino', "address_complete": 'Stintino',
     "lat": 40.937, "lon": 8.225, "moods": [NEWYEAR, FOOD], "is_free": None, "price": None,
     "link": 'https://www.shmag.it/eventi/15_12_2026/natale-stintino-2026-tiromancino-programma/'},
    {"id": 'manual-carlo-addis-university-sassari-2026', "title": "Carlo Addis & Smailas' Band all'University",
     "description": 'Musica dal vivo dalle 22:30. Ingresso libero, prenotazioni al 393 232 0918.',
     "start": '2026-12-18T22:30:00+01:00', "end": None, "location_name": 'University Restaurant Pool Bar, via Duca degli Abruzzi 23/B', "address_complete": 'University Restaurant Pool Bar, via Duca degli Abruzzi 23/B, Sassari',
     "lat": 40.722, "lon": 8.555, "moods": [NIGHT], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/universitypoolbar/'},
    {"id": 'manual-natale-oliena-pattinaggio-2026', "title": 'Scivolando verso il Natale – pista di pattinaggio a Oliena',
     "description": "Pista di pattinaggio sul ghiaccio aperta fino all'8 gennaio. Orari e costi non indicati sulla locandina. Fa parte di Natale a Oliena 2026.",
     "start": '2026-12-18T00:00:00+01:00', "end": '2027-01-08T23:59:00+01:00', "location_name": 'Piazzetta San Giuseppe', "address_complete": 'Piazzetta San Giuseppe, Oliena',
     "lat": 40.272, "lon": 9.404, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/galaverasoliena/'},
    {"id": 'manual-natale-oliena-pensierini-2026', "title": "Pensierini sotto l'albero – idee regalo a Oliena",
     "description": 'Piccole creazioni degli hobbisti locali per i regali di Natale. Sabato 19 e domenica 20 dalle 16:00 alle 20:00. Fa parte di Natale a Oliena 2026.',
     "start": '2026-12-19T16:00:00+01:00', "end": '2026-12-20T20:00:00+01:00', "location_name": 'Piazzetta San Giuseppe', "address_complete": 'Piazzetta San Giuseppe, Oliena',
     "lat": 40.272, "lon": 9.404, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/galaverasoliena/'},
    {"id": 'manual-natale-oliena-villaggio-2026', "title": 'Il Villaggio di Natale a Oliena',
     "description": "Sapori d'inverno e sorprese in piazza dalle 15:30, a cura del Comitato San Lussorio Leva 97. Fa parte di Natale a Oliena 2026.",
     "start": '2026-12-19T15:30:00+01:00', "end": None, "location_name": 'Piazza San Giuseppe', "address_complete": 'Piazza San Giuseppe, Oliena',
     "lat": 40.272, "lon": 9.404, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/galaverasoliena/'},
    {"id": 'manual-natale-oliena-musico-loco-2026', "title": 'El musico loco – spettacolo a Oliena',
     "description": "Spettacolo interattivo tra musica e risate sull'inclusione e la bellezza di essere se stessi, alle 18:00. Fa parte di Natale a Oliena 2026.",
     "start": '2026-12-21T18:00:00+01:00', "end": None, "location_name": 'Biblioteca comunale', "address_complete": 'Biblioteca comunale, Oliena',
     "lat": 40.272, "lon": 9.404, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/galaverasoliena/'},
    {"id": 'manual-natale-oliena-gospel-2026', "title": 'Nathan Mitchell & The Voices of Inspiration – gospel a Oliena',
     "description": 'Concerto gospel alle 21:00. Fa parte di Natale a Oliena 2026.',
     "start": '2026-12-22T21:00:00+01:00', "end": None, "location_name": 'Chiesa di Santa Maria', "address_complete": 'Chiesa di Santa Maria, Oliena',
     "lat": 40.272, "lon": 9.404, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/galaverasoliena/'},
    {"id": 'manual-natale-oliena-coro-arche-2026', "title": 'Concerto di Natale del coro Archè a Oliena',
     "description": 'Concerto alle 21:00 a cura del coro Archè della Pro Loco. Fa parte di Natale a Oliena 2026.',
     "start": '2026-12-23T21:00:00+01:00', "end": None, "location_name": 'Chiesa di Santa Maria', "address_complete": 'Chiesa di Santa Maria, Oliena',
     "lat": 40.272, "lon": 9.404, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/galaverasoliena/'},
    {"id": 'manual-natale-oliena-attesa-2026', "title": "L'Attesa – spettacolo di Natale a Oliena",
     "description": 'Dalle 18:00 recita con bambini e adulti del paese, diretta da Bruno Venturi, sui momenti prima della nascita di Gesù. Anche laboratori di artigianato locale e degustazioni di prodotti tipici. A cura della Pro Loco. Fa parte di Natale a Oliena 2026.',
     "start": '2026-12-29T18:00:00+01:00', "end": None, "location_name": 'Giardini Calamida', "address_complete": 'Giardini Calamida, Oliena',
     "lat": 40.272, "lon": 9.404, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/galaverasoliena/'},
    {"id": 'manual-natale-oliena-nuovi-nati-2027', "title": 'Festa dei Nuovi Nati a Oliena',
     "description": 'Il paese festeggia i nuovi nati, alle 16:00. Fa parte di Natale a Oliena 2026.',
     "start": '2027-01-06T16:00:00+01:00', "end": None, "location_name": 'Piazzetta San Giuseppe', "address_complete": 'Piazzetta San Giuseppe, Oliena',
     "lat": 40.272, "lon": 9.404, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/galaverasoliena/'},
    {"id": 'manual-desteen-ink-carbonia-2026', "title": 'Desteen Ink – il mondo del tattoo a Carbonia',
     "description": 'Vins Micheletti e Julie Imago raccontano storia, tecnica e creatività del tatuaggio, dalle 16:00, nello spazio per adolescenti desTEENazione. Ingresso libero.',
     "start": '2026-12-29T16:00:00+01:00', "end": None, "location_name": 'Piazza Primo Maggio', "address_complete": 'Piazza Primo Maggio, Carbonia',
     "lat": 39.166, "lon": 8.523, "moods": [CULTURE], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/desteenazione.plus.carbonia/'},
    {"id": 'manual-musicanti-brema-nuoro-2026', "title": 'I musicanti di Brema – teatro per bambini a Nuoro',
     "description": 'Spettacolo de Il Crogiuolo con Carla Orrù, Valentina Sulas, Francesca Cabiddu e Andrea Vargiu, alle 16:45. Per Extra Patapùm.',
     "start": '2026-12-20T16:45:00+01:00', "end": None, "location_name": 'Teatro San Giuseppe', "address_complete": 'Teatro San Giuseppe, Nuoro',
     "lat": 40.321, "lon": 9.327, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/patapumfestival/'},
    {"id": 'manual-vogue-capodanno-castelsardo-2026', "title": 'The First Night – Capodanno al Vogue di Castelsardo',
     "description": 'Notte di San Silvestro in discoteca con Touch in Tour. Orario e biglietti non indicati: verifica sul profilo del Vogue.',
     "start": '2026-12-31T00:00:00+01:00', "end": None, "location_name": 'Vogue', "address_complete": 'Vogue, Castelsardo',
     "lat": 40.914, "lon": 8.713, "moods": [NEWYEAR, NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/voguecastelsardo/'},
    {"id": 'manual-freak-motel-cagliari-2026', "title": 'Freak Motel – talk e live a Su Tzirculu',
     "description": 'Incontro e concerto con i Freak Motel, alle 20:30.',
     "start": '2026-12-23T20:30:00+01:00', "end": None, "location_name": 'Su Tzirculu, via Molise 58', "address_complete": 'Su Tzirculu, via Molise 58, Cagliari',
     "lat": 39.23, "lon": 9.118, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/sutzirculu/'},
]

# Posters sent on 18/12/2026, fourth batch
MANUAL_EVENTS += [
    {"id": 'manual-notte-bianca-luogosanto-2026', "title": 'Notte Bianca a Luogosanto',
     "description": 'Dalle 19:00 mercatino di Natale, Città di Babbo Natale, esposizioni artigianali, street food con piatti e dolci tipici e musica dal vivo con R.A. Project. A cura di Comune e Pro Loco.',
     "start": '2026-12-19T19:00:00+01:00', "end": None, "location_name": 'Piazza Basilica', "address_complete": 'Piazza Basilica, Luogosanto',
     "lat": 41.049, "lon": 9.205, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/prolocoluogosanto/'},
    {"id": 'manual-coro-ozieri-stella-maris-2026', "title": 'Coro Città di Ozieri a Stella Maris, Porto Cervo',
     "description": "Concerto di Natale alle 19:00, dopo la Messa delle 18:00 e la Novena delle 18:30. Organizza l'associazione Mare Nostrum con il patrocinio del Comune di Arzachena. Ingresso libero.",
     "start": '2026-12-18T19:00:00+01:00', "end": None, "location_name": 'Chiesa di Stella Maris', "address_complete": 'Chiesa di Stella Maris, Porto Cervo, Arzachena',
     "lat": 41.136, "lon": 9.534, "moods": [TRAD], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/portocervofficial/'},
    {"id": 'manual-le-balentes-santantioco-2026', "title": "Le Balentes in concerto a Sant'Antioco",
     "description": "Tre voci tra tradizione sarda e contaminazioni musicali, alle 19:00. Fa parte del Natale a Sant'Antioco. Ingresso libero.",
     "start": '2026-12-18T19:00:00+01:00', "end": None, "location_name": 'Aula Consiliare', "address_complete": "Aula Consiliare, Sant'Antioco",
     "lat": 39.066, "lon": 8.455, "moods": [TRAD, NIGHT], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/natalesantantioco/'},
    {"id": 'manual-villaggio-babbo-putifigari-2026', "title": 'Il Villaggio di Babbo Natale a Putifigari',
     "description": 'Dalle 16:30 alle 19:30 musica e animazione con gli elfi, piccoli doni e merenda per i bambini, lo spettacolo clown Lulù e le sue valigie magiche e uno spettacolo di fuoco e LED. La locandina indica piazza Boyl, il testo del Comune la palestra comunale: verifica prima di andare.',
     "start": '2026-12-18T16:30:00+01:00', "end": '2026-12-18T19:30:00+01:00', "location_name": 'Piazza Boyl', "address_complete": 'Piazza Boyl, Putifigari',
     "lat": 40.561, "lon": 8.461, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_putifigari_/'},
    {"id": 'manual-mannai-quartet-marrubiu-2026', "title": 'Riccardo Mannai Quartet a Marrubiu',
     "description": "Successi italiani dagli anni '60 a oggi dalle 18:30, con seadas calde e ciambelle del Comitato Sant'Anna. Fa parte di Marrubiu, la Magia del Natale.",
     "start": '2026-12-22T18:30:00+01:00', "end": None, "location_name": 'Via Tirso, davanti alla pista di ghiaccio', "address_complete": 'Via Tirso, davanti alla pista di ghiaccio, Marrubiu',
     "lat": 39.751, "lon": 8.637, "moods": [NIGHT, TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/marrubiulamagiadelnatale/'},
]

# Posters sent on 18/12/2026, fifth batch
MANUAL_EVENTS += [
    {"id": 'manual-nanowar-quartucciu-2027', "title": 'Nanowar of Steel al Cuevarock',
     "description": 'Unica data in Sardegna della band romana di metal parodistico, alle 22:00. Biglietti su Boxol.',
     "start": '2027-04-03T22:00:00+02:00', "end": None, "location_name": 'Cuevarock', "address_complete": 'Cuevarock, Quartucciu',
     "lat": 39.252, "lon": 9.178, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://cagliarinews.it/quartucciu/nanowar-of-steel-a-quartucciu-17-dicembre-2026/'},
    {"id": 'manual-sottosuolo-fest-cagliari-2026', "title": "Sottosuolo Fest all'Exma",
     "description": "Dalle 16:00 all'1:00. Alle 16:00 talk su Radio X Social Club, alle 17:00 la mostra fotografica Palinsesto urbano di Elia Raniero Zaru, alle 18:00 workshop di improvvisazione con Space Germs e live painting, alle 20:30 Robbie Follesa e poi Mazulco + Il Pink, infine jam session. Raccolta fondi, spazi espositivi, cibo e bevande. Ingresso libero.",
     "start": '2026-12-23T16:00:00+01:00', "end": '2026-12-24T01:00:00+01:00', "location_name": 'Exma, via San Lucifero 71', "address_complete": 'Exma, via San Lucifero 71, Cagliari',
     "lat": 39.213, "lon": 9.122, "moods": [NIGHT, CULTURE], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/sottosuolofest/'},
    {"id": 'manual-sinfonie-avvento-castelsardo-2026', "title": "Sinfonie d'Avvento – serata lirico corale a Castelsardo",
     "description": "Coro di Nulvi e coro femminile Melodias di Uri diretti da Fabrizio Mangatia, Coro Gabriel di Tempio, Orchestra L'Opera Va di Sassari, il soprano Francesca Sassu e il tenore Mauro Secci. Presenta Alberto Cocco, alle 20:00.",
     "start": '2026-12-18T20:00:00+01:00', "end": None, "location_name": "Cattedrale di Sant'Antonio Abate", "address_complete": "Cattedrale di Sant'Antonio Abate, Castelsardo",
     "lat": 40.916, "lon": 8.712, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comunedicastelsardo/'},
    {"id": 'manual-fumetti-fine-anno-oristano-2026', "title": 'Fumetti di Fine Anno a Oristano',
     "description": 'Alle 16:00 il seminario Fare arte in Sardegna è impossibile con Andrea Pau e Giacomo Putzu; alle 18:00 I consigli dei vecchiacci, revisione dei portfolio per giovani disegnatori. Gratuito. Fa parte di Fumetti di Fine Anno, primo raduno del fumetto sardo, a cura di Chine Vaganti.',
     "start": '2026-12-18T16:00:00+01:00', "end": None, "location_name": 'Centro Servizi Culturali UNLA', "address_complete": 'Centro Servizi Culturali UNLA, Oristano',
     "lat": 39.904, "lon": 8.591, "moods": [CULTURE], "is_free": True, "price": None,
     "link": 'https://www.lospaziobianco.it/in-sardegna-nasce-fumetti-di-fine-anno/'},
    {"id": 'manual-fumetti-fine-anno-macomer-2026', "title": 'Fumetti di Fine Anno a Macomer',
     "description": "Alle 15:00 laboratorio di manga con Massimo Dall'Oglio (porta quaderno a quadretti, matita e gomma), alle 16:30 Ridere a vignette con Walter Leoni, alle 18:30 incontro con Leoni, Dall'Oglio ed Emiliano Longobardi. Gratuito. Fa parte di Fumetti di Fine Anno, primo raduno del fumetto sardo, a cura di Chine Vaganti.",
     "start": '2026-12-19T15:00:00+01:00', "end": None, "location_name": 'Centro Servizi Culturali UNLA', "address_complete": 'Centro Servizi Culturali UNLA, Macomer',
     "lat": 40.264, "lon": 8.776, "moods": [CULTURE], "is_free": True, "price": None,
     "link": 'https://www.lospaziobianco.it/in-sardegna-nasce-fumetti-di-fine-anno/'},
    {"id": 'manual-fumetti-fine-anno-rebeccu-2026', "title": 'Fumetti di Fine Anno a Rebeccu',
     "description": "Aperitivo alle 11:00 con Massimo Dall'Oglio, Emiliano Longobardi e gli autori di Chine Vaganti. Gratuito. Fa parte di Fumetti di Fine Anno, primo raduno del fumetto sardo, a cura di Chine Vaganti.",
     "start": '2026-12-20T11:00:00+01:00', "end": None, "location_name": 'Rebeccu Arte e Ospitalità', "address_complete": 'Rebeccu Arte e Ospitalità, Bonorva',
     "lat": 40.41, "lon": 8.79, "moods": [CULTURE], "is_free": True, "price": None,
     "link": 'https://www.lospaziobianco.it/in-sardegna-nasce-fumetti-di-fine-anno/'},
    {"id": 'manual-christmas-is-coming-quartu-18-2026', "title": "Christmas is Coming a Quartu Sant'Elena – venerdì",
     "description": 'Apertura del programma natalizio di venerdì dalle 16:00 alle 20:00. I dettagli sono sul profilo degli organizzatori.',
     "start": '2026-12-18T16:00:00+01:00', "end": '2026-12-18T20:00:00+01:00', "location_name": 'Piazza Santa Maria e viale Colombo', "address_complete": "Piazza Santa Maria e viale Colombo, Quartu Sant'Elena",
     "lat": 39.241, "lon": 9.184, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://christmasiscoming.eu'},
    {"id": 'manual-aglientu-winter-lowcountry-2026', "title": 'The Lowcountry Gospel Singers ad Aglientu',
     "description": "Gospel da Charleston, Carolina del Sud. Alle 21:30, per l'Aglientu Winter Festival. Ingresso libero.",
     "start": '2026-12-18T21:30:00+01:00', "end": None, "location_name": 'Auditorium', "address_complete": 'Auditorium, Aglientu',
     "lat": 41.08, "lon": 9.113, "moods": [NIGHT], "is_free": True, "price": None,
     "link": 'https://aglientusummerfestival.it'},
    {"id": 'manual-aglientu-winter-sbergia-2026', "title": 'Veronica Sbergia & Max De Bernardi ad Aglientu',
     "description": "Concerto del duo. Alle 21:30, per l'Aglientu Winter Festival. Ingresso libero.",
     "start": '2026-12-27T21:30:00+01:00', "end": None, "location_name": 'Auditorium', "address_complete": 'Auditorium, Aglientu',
     "lat": 41.08, "lon": 9.113, "moods": [NIGHT], "is_free": True, "price": None,
     "link": 'https://aglientusummerfestival.it'},
    {"id": 'manual-raccontare-santanna-arresi-2026', "title": "Raccontare Sant'Anna Arresi – film e musica",
     "description": 'Alle 20:30 Paesaggi sonori, con Alessandro Canè alla chitarra, a cura di Solkimusica. A seguire la versione finale del film collettivo girato dai filmmaker di AngoLazioni Film Residency 2026.',
     "start": '2026-12-22T20:30:00+01:00', "end": None, "location_name": 'Centro di Aggregazione Sociale, via Giudice Mariano', "address_complete": "Centro di Aggregazione Sociale, via Giudice Mariano, Sant'Anna Arresi",
     "lat": 39.005, "lon": 8.642, "moods": [CINEMA, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festival_angolazioni/'},
    {"id": 'manual-natale-pozzomaggiore-pattinaggio-2026', "title": 'Pista di pattinaggio a Pozzomaggiore',
     "description": 'Aperta dal venerdì alla domenica, dalle 16:30 alle 20:30, fino al 6 gennaio. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2026-12-18T16:30:00+01:00', "end": '2027-01-06T20:30:00+01:00', "location_name": 'Piazza Convento', "address_complete": 'Piazza Convento, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-villaggio-2026', "title": 'Il Villaggio di Babbo Natale a Pozzomaggiore',
     "description": 'Animazione e divertimento per i più piccoli dalle 16:30. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2026-12-18T16:30:00+01:00', "end": None, "location_name": 'Piazza Maggiore', "address_complete": 'Piazza Maggiore, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-alunni-2026', "title": 'Concerto di Natale degli alunni a Pozzomaggiore',
     "description": "Con gli alunni dell'Istituto Comprensivo Pinna Parpaglia, alle 19:00. Fa parte di Autunno e Natale a Pozzomaggiore 2026.",
     "start": '2026-12-18T19:00:00+01:00', "end": None, "location_name": 'Chiesa parrocchiale di San Giorgio', "address_complete": 'Chiesa parrocchiale di San Giorgio, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-cori-2026', "title": 'Concerto di Natale dei cori a Pozzomaggiore',
     "description": 'Coro di Pozzomaggiore, Su Cuncordu Planu de Murtas e Associazione Polifonica San Francesco di Ittiri, alle 19:00. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2026-12-19T19:00:00+01:00', "end": None, "location_name": 'Chiesa parrocchiale di San Giorgio', "address_complete": 'Chiesa parrocchiale di San Giorgio, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-dono-2026', "title": 'Il dono di Natale e serata cinema per bambini a Pozzomaggiore',
     "description": 'Alle 16:00 spettacolo-libro Il dono di Natale, alle 18:15 cinema per i più piccoli. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2026-12-20T16:00:00+01:00', "end": None, "location_name": 'Ex Croce Verde, via Sulis 20', "address_complete": 'Ex Croce Verde, via Sulis 20, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [CULTURE, CINEMA], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-gospel-2026', "title": "Movin' On Up Gospel Choir a Pozzomaggiore",
     "description": 'Concerto gospel alle 20:30. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2026-12-21T20:30:00+01:00', "end": None, "location_name": 'Chiesa parrocchiale di San Giorgio', "address_complete": 'Chiesa parrocchiale di San Giorgio, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-voci-bianche-2026', "title": 'Il presepe delle voci bianche a Pozzomaggiore',
     "description": 'Spettacolo alle 19:00. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2026-12-22T19:00:00+01:00', "end": None, "location_name": 'Chiesa parrocchiale di San Giorgio', "address_complete": 'Chiesa parrocchiale di San Giorgio, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-magia-2026', "title": 'La vera magia del Natale – letture e laboratorio a Pozzomaggiore',
     "description": 'Per bambini dai 4 ai 10 anni, alle 17:00, con la cooperativa Pintadera. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2026-12-23T17:00:00+01:00', "end": None, "location_name": 'Biblioteca comunale', "address_complete": 'Biblioteca comunale, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-bolle-2026', "title": 'Bolle Fluo a Pozzomaggiore',
     "description": 'Spettacolo di bolle giganti luminose alle 18:00. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2026-12-26T18:00:00+01:00', "end": None, "location_name": 'Piazza Maggiore', "address_complete": 'Piazza Maggiore, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-silent-disco-2026', "title": 'Silent disco a Pozzomaggiore',
     "description": 'Si balla in cuffia dalle 22:00. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2026-12-26T22:00:00+01:00', "end": None, "location_name": 'Ex Croce Verde, via Sulis 20', "address_complete": 'Ex Croce Verde, via Sulis 20, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-befana-2027', "title": 'La vera storia della Befana – laboratorio a Pozzomaggiore',
     "description": 'Lettura e laboratorio creativo per bambini dai 3 ai 9 anni, alle 17:00. Dalle 18:00 il Coro di Pozzomaggiore canta nei presepi. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2027-01-04T17:00:00+01:00', "end": None, "location_name": 'Biblioteca comunale', "address_complete": 'Biblioteca comunale, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-sa-elda-2027', "title": 'Sa Elda – canti per Sos Tres Res a Pozzomaggiore',
     "description": 'Su Cuncordu Planu de Murtas canta alle 18:00. Luogo non indicato sulla locandina. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2027-01-05T18:00:00+01:00', "end": None, "location_name": 'Centro del paese', "address_complete": 'Centro del paese, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
    {"id": 'manual-natale-pozzomaggiore-magic-show-2027', "title": "Magic show con l'organetto a Pozzomaggiore",
     "description": 'Spettacolo di magia alle 16:00. Fa parte di Autunno e Natale a Pozzomaggiore 2026.',
     "start": '2027-01-06T16:00:00+01:00', "end": None, "location_name": 'Piazza Maggiore', "address_complete": 'Piazza Maggiore, Pozzomaggiore',
     "lat": 40.397, "lon": 8.659, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_pozzomaggiore/'},
]

# Posters sent on 18/12/2026, sixth batch
MANUAL_EVENTS += [
    {"id": 'manual-tre-bottoni-quartu-2026', "title": 'Tre Bottoni e la casa con le ruote – teatro per bambini a Quartu',
     "description": 'Spettacolo di Cada Die Teatro alle 18:00, per il Natale a Quartu 2026.',
     "start": '2026-12-23T18:00:00+01:00', "end": None, "location_name": 'Teatro Tenda, Parco di Molentargius', "address_complete": "Teatro Tenda, Parco di Molentargius, Quartu Sant'Elena",
     "lat": 39.232, "lon": 9.165, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/cada_die_teatro/'},
    {"id": 'manual-notti-del-demone-teti-18-2026', "title": 'Le notti del demone a Teti – la civiltà nuragica di Abini',
     "description": "Alle 19:00 incontro con l'archeologa Anna Depalmas, modera Fabrizio Serra. In mattinata, alle 11:00, visita guidata al Museo Archeologico e al sito di S'Urbale. Fa parte di Le notti del demone.",
     "start": '2026-12-18T19:00:00+01:00', "end": None, "location_name": 'Sala polifunzionale Mulare, largo Gramsci 2', "address_complete": 'Sala polifunzionale Mulare, largo Gramsci 2, Teti',
     "lat": 40.097, "lon": 9.119, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_teti/'},
    {"id": 'manual-notti-del-demone-teti-19-2026', "title": 'Le notti del demone a Teti – i santuari della Sardegna protostorica',
     "description": "Alle 10:00 visita guidata al museo e al complesso di Abini. Alle 12:00, all'Agriturismo Abini, incontro con Nadia Canu e Pina Corraine della Soprintendenza; alle 13:00 pranzo su prenotazione. Fa parte di Le notti del demone.",
     "start": '2026-12-19T10:00:00+01:00', "end": None, "location_name": 'Museo Archeologico Comprensoriale', "address_complete": 'Museo Archeologico Comprensoriale, Teti',
     "lat": 40.097, "lon": 9.119, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_teti/'},
    {"id": 'manual-notti-del-demone-teti-20-2026', "title": 'Le notti del demone a Teti – Gianluca Medas in scena',
     "description": 'Alle 11:30 visita guidata ad Abini e al museo. Alle 18:00, nella Sala Mulare, incontro sui saperi e sapori della Barbagia con Gianluca Medas. Alle 19:00 il suo spettacolo La notte del demone incontra Passavamo sulla terra leggeri, musiche di Mauro Mibelli. Fa parte di Le notti del demone.',
     "start": '2026-12-20T11:30:00+01:00', "end": None, "location_name": 'Sala polifunzionale Mulare, largo Gramsci 2', "address_complete": 'Sala polifunzionale Mulare, largo Gramsci 2, Teti',
     "lat": 40.097, "lon": 9.119, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune_di_teti/'},
    {"id": 'manual-natale-perfugas-aperitivo-2026', "title": 'Aperitivo solidale a Perfugas',
     "description": "Con l'associazione Ci Sono Anch'io, alle 18:00. Fa parte di Eventi in rete, Natale 2026 a Perfugas.",
     "start": '2026-12-19T18:00:00+01:00', "end": None, "location_name": 'Piazza Sa Turrita', "address_complete": 'Piazza Sa Turrita, Perfugas',
     "lat": 40.833, "lon": 8.884, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visit_anglona/'},
    {"id": 'manual-natale-perfugas-presepe-ecologico-2026', "title": 'Laboratorio del presepe ecologico a Perfugas',
     "description": 'Ultimo appuntamento per bambini e famiglie, dalle 16:00 alle 18:00. Fa parte di Eventi in rete, Natale 2026 a Perfugas.',
     "start": '2026-12-21T16:00:00+01:00', "end": '2026-12-21T18:00:00+01:00', "location_name": 'Biblioteca comunale', "address_complete": 'Biblioteca comunale, Perfugas',
     "lat": 40.833, "lon": 8.884, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visit_anglona/'},
    {"id": 'manual-natale-perfugas-villaggio-2026', "title": 'Villaggio di Natale a Perfugas',
     "description": 'Dalle 16:30 alle 19:30. Fa parte di Eventi in rete, Natale 2026 a Perfugas.',
     "start": '2026-12-23T16:30:00+01:00', "end": '2026-12-23T19:30:00+01:00', "location_name": 'Piazza Mannu', "address_complete": 'Piazza Mannu, Perfugas',
     "lat": 40.833, "lon": 8.884, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visit_anglona/'},
    {"id": 'manual-natale-perfugas-gospel-2026', "title": "Movin' On Up Gospel Choir a Perfugas",
     "description": 'Concerto gospel alle 18:00. Fa parte di Eventi in rete, Natale 2026 a Perfugas.',
     "start": '2026-12-26T18:00:00+01:00', "end": None, "location_name": 'Chiesa parrocchiale', "address_complete": 'Chiesa parrocchiale, Perfugas',
     "lat": 40.833, "lon": 8.884, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visit_anglona/'},
    {"id": 'manual-natale-perfugas-corale-2026', "title": 'Rassegna corale perfughese',
     "description": 'Cori in concerto alle 18:00. Fa parte di Eventi in rete, Natale 2026 a Perfugas.',
     "start": '2026-12-30T18:00:00+01:00', "end": None, "location_name": 'Chiesa di Santa Croce', "address_complete": 'Chiesa di Santa Croce, Perfugas',
     "lat": 40.833, "lon": 8.884, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visit_anglona/'},
    {"id": 'manual-natale-perfugas-disorchestra-2027', "title": 'DisOrchestra in concerto a Perfugas',
     "description": 'Concerto della big band alle 18:00. Fa parte di Eventi in rete, Natale 2026 a Perfugas.',
     "start": '2027-01-05T18:00:00+01:00', "end": None, "location_name": 'Centro congressi', "address_complete": 'Centro congressi, Perfugas',
     "lat": 40.833, "lon": 8.884, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visit_anglona/'},
    {"id": 'manual-natale-perfugas-tombolata-2027', "title": 'Tombolata della Befana a Perfugas',
     "description": 'Tombola alle 18:00. Fa parte di Eventi in rete, Natale 2026 a Perfugas.',
     "start": '2027-01-06T18:00:00+01:00', "end": None, "location_name": 'Centro congressi', "address_complete": 'Centro congressi, Perfugas',
     "lat": 40.833, "lon": 8.884, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visit_anglona/'},
    {"id": 'manual-preimpressionisti-sassari-2026', "title": 'Pre-impressionisti francesi e maestri sardi – mostra a Sassari',
     "description": "Paesaggi dell'Ottocento, sguardi sulla natura: i maestri della Scuola di Barbizon accanto ai maestri sardi del Novecento. A cura di Alberto Bertuzzi, fino al 24 gennaio. Dalle 10:00 alle 19:00, lunedì chiuso. Info: 352 0526457.",
     "start": '2026-11-19T10:00:00+01:00', "end": '2027-01-24T19:00:00+01:00', "location_name": 'Aurea Natur, via Spano 11', "address_complete": 'Aurea Natur, via Spano 11, Sassari',
     "lat": 40.727, "lon": 8.561, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.aureanatur.com'},
    {"id": "manual-natale-osilo-libro-2026", "title": "Le parole tra noi: Albergo Savoia di Simone Azzu a Osilo",
     "description": "Alle 18:30 Simone Azzu presenta il suo romanzo d'esordio, Albergo Savoia, in conversazione con Paolo D'Ascanio. Azzu è drammaturgo, regista e performer sassarese. Con le associazioni +O e Iconica Selvatica. Ingresso libero.",
     "start": "2026-12-18T18:30:00+01:00", "end": None, "location_name": "Spazi+O", "address_complete": "Piazza San Valentino 20, Osilo",
     "lat": 40.746, "lon": 8.646, "moods": [CULTURE], "is_free": True, "price": None,
     "link": "https://www.instagram.com/comune.osilo/"},
    {"id": 'manual-natale-osilo-concerto-2026', "title": 'Concerto di Natale a Osilo',
     "description": 'A cura della parrocchia. Fa parte di Eventi Natale 26 a Osilo. Orario non indicato sulla locandina: verifica con il Comune.',
     "start": '2026-12-19T00:00:00+01:00', "end": None, "location_name": 'Chiesa Immacolata Concezione', "address_complete": 'Chiesa Immacolata Concezione, Osilo',
     "lat": 40.746, "lon": 8.646, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune.osilo/'},
    {"id": 'manual-natale-osilo-langiu-2026', "title": 'Mostra di Gavino Langiu a Osilo',
     "description": "Opere dell'artista in mostra dal 20 al 23 dicembre, con l'associazione Il Respiro dell'Arte. Fa parte di Eventi Natale 26 a Osilo. Orario non indicato sulla locandina: verifica con il Comune.",
     "start": '2026-12-20T00:00:00+01:00', "end": '2026-12-23T23:59:00+01:00', "location_name": 'La Rosa di Calliope', "address_complete": 'La Rosa di Calliope, Osilo',
     "lat": 40.746, "lon": 8.646, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune.osilo/'},
    {"id": 'manual-natale-osilo-mariglia-2026', "title": 'Torneo natalizio di mariglia a Osilo',
     "description": 'Torneo di carte dal 22 al 28 dicembre, con un appuntamento anche il 5 gennaio. Fa parte di Eventi Natale 26 a Osilo. Orario non indicato sulla locandina: verifica con il Comune.',
     "start": '2026-12-22T00:00:00+01:00', "end": '2026-12-28T23:59:00+01:00', "location_name": 'Osilo', "address_complete": 'Osilo',
     "lat": 40.746, "lon": 8.646, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune.osilo/'},
    {"id": 'manual-natale-osilo-santa-vittoria-2026', "title": 'Festa di Natale a Santa Vittoria, Osilo',
     "description": "Momento conviviale in piazza con l'amministrazione comunale, dopo la festa di Santa Vittoria. Nello stesso giorno Babbo Natale consegna i regali con l'associazione Osilmente. Fa parte di Eventi Natale 26 a Osilo. Orario non indicato sulla locandina: verifica con il Comune.",
     "start": '2026-12-23T00:00:00+01:00', "end": None, "location_name": 'Piazza Chiesa, Santa Vittoria', "address_complete": 'Piazza Chiesa, Santa Vittoria, Osilo',
     "lat": 40.746, "lon": 8.646, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune.osilo/'},
    {"id": 'manual-natale-osilo-strumenti-2026', "title": 'Strumenti musicali arcaici della Sardegna – atelier a Osilo',
     "description": "Con l'associazione Il Respiro dell'Arte. Fa parte di Eventi Natale 26 a Osilo. Orario non indicato sulla locandina: verifica con il Comune.",
     "start": '2026-12-27T00:00:00+01:00', "end": None, "location_name": 'La Rosa di Calliope', "address_complete": 'La Rosa di Calliope, Osilo',
     "lat": 40.746, "lon": 8.646, "moods": [CULTURE, TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune.osilo/'},
    {"id": 'manual-natale-osilo-befana-2027', "title": 'La Befana arriva a San Lorenzo, Osilo',
     "description": "Appuntamento dell'Epifania con l'amministrazione comunale. Fa parte di Eventi Natale 26 a Osilo. Orario non indicato sulla locandina: verifica con il Comune.",
     "start": '2027-01-06T00:00:00+01:00', "end": None, "location_name": 'San Lorenzo', "address_complete": 'San Lorenzo, Osilo',
     "lat": 40.746, "lon": 8.646, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune.osilo/'},
]

# Posters sent on 18/12/2026, seventh batch
MANUAL_EVENTS += [
    {"id": 'manual-nomadi-nurri-2026', "title": 'Nomadi in concerto a Nurri',
     "description": 'I Nomadi dal vivo in piazza alle 21:00. Ingresso gratuito.',
     "start": '2026-12-19T21:00:00+01:00', "end": None, "location_name": 'Piazza Santa Rosa', "address_complete": 'Piazza Santa Rosa, Nurri',
     "lat": 39.71, "lon": 9.233, "moods": [NIGHT], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/vadilongaandrea/'},
    {"id": 'manual-marcello-fois-barisardo-2026', "title": "Marcello Fois all'Abbarì Festival",
     "description": "Incontro con lo scrittore nuorese, Premio Campiello 2026 con L'immensa distrazione, alle 17:00. Ingresso libero fino a esaurimento posti.",
     "start": '2026-12-27T17:00:00+01:00', "end": None, "location_name": 'CST, strada comunale Sa Marina, Torre di Barì', "address_complete": 'CST, strada comunale Sa Marina, Torre di Barì, Bari Sardo',
     "lat": 39.838, "lon": 9.68, "moods": [CULTURE], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/abbarifestival/'},
    {"id": 'manual-po-pasca-de-nadale-oniferi-2026', "title": 'Po Pasca de Nadale a Oniferi',
     "description": 'Dalle 18:00 spettacolo presentato da Giuliano Marongiu con Sardinia Rock Band, Incantos, Tenore San Gavino e Sa Vargia di Oniferi, i gruppi folk di Bono, Oristano e Torpè, Cecilia Concas, Lucia Budroni, Paolo Canu e Andrea Zara.',
     "start": '2026-12-19T18:00:00+01:00', "end": None, "location_name": 'Oniferi', "address_complete": 'Oniferi',
     "lat": 40.27, "lon": 9.17, "moods": [TRAD, NIGHT], "is_free": None, "price": None,
     "link": 'https://www.sardegnalive.net/in-sardegna/nuoro/oniferi-accende-il-natale-il-19-dicembre-arriva-po-pasca-de-nadale-owusrmdy'},
    {"id": 'manual-shopping-sotto-le-stelle-dorgali-2026', "title": 'Shopping sotto le stelle – notte bianca e mercatini a Dorgali',
     "description": 'Dalle 17:00 alle 22:00 Casa di Babbo Natale, Rudolph Family, giochi, giostrina, stand e la magia del Mago Pirri. Premiazione del contest Vetrine di Natale 2026.',
     "start": '2026-12-19T17:00:00+01:00', "end": '2026-12-19T22:00:00+01:00', "location_name": 'Corso Umberto e via Lamarmora', "address_complete": 'Corso Umberto e via Lamarmora, Dorgali',
     "lat": 40.292, "lon": 9.588, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/dorgaligonone.official/'},
]

MANUAL_EVENTS += [
    {"id": "manual-sardegna-scena-aperta-cagliari-2026", "title": "Sardegna scena aperta – Raccontare l'Isola oggi",
     "description": "Incontro con Rossella Faa e il maestro Stefano Caprioli sul rapporto tra parola, musica, cinema e teatro contemporaneo. Dalle 18:00 alle 19:00.",
     "start": "2026-12-19T18:00:00+01:00", "end": "2026-12-19T19:00:00+01:00", "location_name": "Associazione Fulvio Fo", "address_complete": "Via Falzarego 35, Cagliari",
     "lat": 39.229, "lon": 9.13, "moods": [CULTURE], "is_free": None, "price": None,
     "link": "https://www.instagram.com/associazionefulviofo/"},
]

MANUAL_EVENTS += [
    {"id": "manual-syncopated-city-sala-sassari-2026", "title": "Syncopated City in concerto a S'ALA – Selva Sound",
     "description": "Il progetto di Irene Iris Salis, Stefano Casti e Maurizio Vizilio: brani originali tra jazz, neo-soul, elettronica, grunge e bossanova, con elementi della musica tradizionale sarda. Concerto alle 21:00, porte aperte dalle 20:30 per biglietti e aperitivo. Ingresso 7 €, prenotazione consigliata: info@iconicaselvatica.it. Rassegna Selva Sound di Iconica Selvatica, direzione artistica di Carlo Doneddu e Anna Destefanis.",
     "start": "2026-12-19T21:00:00+01:00", "end": None, "location_name": "S'ALA – spazio per artisti", "address_complete": "Via Asproni 17, Sassari",
     "lat": 40.727, "lon": 8.56, "moods": [NIGHT], "is_free": False, "price": 7, "link": None},
]

# Posters sent on 18/12/2026, after lunch
MANUAL_EVENTS += [
    {"id": 'manual-sulla-faccia-della-terra-sassari-2026', "title": 'Sulla faccia della terra – reading musicale da Giulio Angioni',
     "description": "Daniele Monachella legge il romanzo di Giulio Angioni, con Antonio Mastio all'organetto e Dino Madau alle pietre sonore di Sciola. Alle 17:00, prenotazione necessaria: 345 0849690.",
     "start": '2026-12-20T17:00:00+01:00', "end": None, "location_name": 'Tramandando Lab, presso Officine 41', "address_complete": 'Via Brigata Sassari 48, Sassari',
     "lat": 40.727, "lon": 8.56, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/tramandando_lab/'},
    {"id": 'manual-parole-inverno-capoterra-18-2026', "title": "Parole d'inverno a Capoterra – i giornalisti",
     "description": 'Dalle 17:30 incontri con Ciro Auriemma e Sabrina Zedda; in collegamento Federica Baioni, Gaetano Cataldo e Maggie S. Lorelli. Presenta Gianmarco Murru, musica di Anna Flame ed Ettore Sax. Piccolo buffet. Ingresso libero.',
     "start": '2026-12-18T17:30:00+01:00', "end": None, "location_name": 'Casa Melis', "address_complete": 'Casa Melis, Capoterra',
     "lat": 39.175, "lon": 8.972, "moods": [CULTURE], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/luoghi_letterari/'},
    {"id": 'manual-parole-inverno-capoterra-19-2026', "title": "Parole d'inverno a Capoterra – gli scrittori",
     "description": 'Dalle 17:30 incontri con Diego Galdino, Michela Tanfoglio e Christian Frascella; in collegamento Simona Baldelli e Paolo Restuccia. Presenta Giulio Pisano, musica degli Hbadda. Piccolo buffet. Ingresso libero.',
     "start": '2026-12-19T17:30:00+01:00', "end": None, "location_name": 'Casa Melis', "address_complete": 'Casa Melis, Capoterra',
     "lat": 39.175, "lon": 8.972, "moods": [CULTURE], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/luoghi_letterari/'},
    {"id": 'manual-gypsy-jazz-sciola-san-sperate-2026', "title": 'Manuscerìa Gypsy Jazz Band alla Casa Museo Sciola',
     "description": 'Concerto alle 11:30 per la presentazione del calendario 2027 della Fondazione Pinuccio Sciola. Con Roberto Massa e Andrea Flirst alle chitarre, Roberto Boi al contrabbasso e Giuseppe Utzeri alla tromba. Ingresso gratuito.',
     "start": '2026-12-27T11:30:00+01:00', "end": None, "location_name": 'Casa Museo Sciola', "address_complete": 'Via Enrico Marongiu 21, San Sperate',
     "lat": 39.357, "lon": 9.007, "moods": [NIGHT, CULTURE], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/manusceriajazz/'},
    {"id": 'manual-ribisound-sassari-2026', "title": 'Ribisound – suoni e parole della nuova generazione',
     "description": 'Nuova data: domenica 27 dicembre invece del 20. Alle 10:30 passeggiata storico popolare, alle 11:00 mercatino, alle 13:00 pranzo sociale, dalle 17:00 concerto con Becciu, Claudio Murgia, Bianca Frau, Manuella, Giaff, Valucre e Sneccio. Per passeggiata e pranzo serve la prenotazione. Ingresso gratuito.',
     "start": '2026-12-27T10:30:00+01:00', "end": None, "location_name": 'Quadrato Frasso', "address_complete": 'Quadrato Frasso, Sassari',
     "lat": 40.727, "lon": 8.56, "moods": [NIGHT, CULTURE], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/resistesassari/'},
    {"id": 'manual-lumi-gallura-tempio-2026', "title": 'LUMI Gallura – luci sulla chiesa di Santa Croce a Tempio',
     "description": 'Videomapping 3D di Luca Agnani sulla facciata della chiesa. Spettacolo inaugurale sabato 19 alle 19:30, poi ogni sera dalle 19:00 fino al 24 dicembre.',
     "start": '2026-12-19T19:30:00+01:00', "end": '2026-12-24T21:00:00+01:00', "location_name": 'Chiesa di Santa Croce', "address_complete": 'Chiesa di Santa Croce, Tempio Pausania',
     "lat": 40.901, "lon": 9.103, "moods": [CULTURE, TRAD], "is_free": None, "price": None,
     "link": 'https://www.shmag.it/eventi/08_12_2026/lumi-gallura-videomapping-aggius-tempio-2026/'},
    {"id": 'manual-lumi-gallura-aggius-2026', "title": 'LUMI Gallura – luci sulla chiesa del Rosario ad Aggius',
     "description": 'Videomapping 3D di Luca Agnani sulla facciata della chiesa, dalle 19:00 alle 21:00 ogni sera dal 18 al 24 dicembre.',
     "start": '2026-12-18T19:00:00+01:00', "end": '2026-12-24T21:00:00+01:00', "location_name": 'Chiesa del Rosario', "address_complete": 'Chiesa del Rosario, Aggius',
     "lat": 40.93, "lon": 9.065, "moods": [CULTURE, TRAD], "is_free": None, "price": None,
     "link": 'https://www.shmag.it/eventi/08_12_2026/lumi-gallura-videomapping-aggius-tempio-2026/'},
]

# Festande su Nadale, Nuoro (festandesunadale_nuoro, 18/12/2026)
MANUAL_EVENTS += [
    {"id": 'manual-festande-nuoro-tempos-2026', "title": 'Tempos de Nadale – canti della tradizione a Nuoro',
     "description": "I canti della tradizione raccontano il Natale e custodiscono la memoria del territorio. A cura dell'Associazione Gli Amici del Folklore. Fa parte di Festande su Nadale, il Natale di Nuoro.",
     "start": '2026-12-18T20:30:00+01:00', "end": None, "location_name": 'Antico Santuario delle Grazie', "address_complete": 'Antico Santuario delle Grazie, Nuoro',
     "lat": 40.3235, "lon": 9.329, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
    {"id": 'manual-festande-nuoro-mercatino-torri-2026', "title": 'Mercatino dei Creativi Nuoresi alle Torri',
     "description": "Idee regalo originali tra i banchi dei creativi nuoresi, tutti i giorni dalle 9:30 alle 20:30 fino al 23 dicembre. A cura dell'Associazione Creativi Nuoresi «Laura La Croce». Fa parte di Festande su Nadale, il Natale di Nuoro.",
     "start": '2026-12-16T09:30:00+01:00', "end": '2026-12-23T20:30:00+01:00', "location_name": 'Centro commerciale Le Torri', "address_complete": 'Via Don Bosco, Nuoro',
     "lat": 40.317, "lon": 9.319, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
    {"id": 'manual-festande-nuoro-rock-mountain-2026', "title": 'Rock the Mountain X – band locali dal vivo a Nuoro',
     "description": "Il festival riunisce in piazza Italia le band locali per una serata di musica dal vivo. A cura dell'APS Sardinia Rock Agency. Fa parte di Festande su Nadale, il Natale di Nuoro.",
     "start": '2026-12-19T19:00:00+01:00', "end": None, "location_name": 'Piazza Italia', "address_complete": 'Piazza Italia, Nuoro',
     "lat": 40.3209, "lon": 9.3297, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
    {"id": 'manual-festande-nuoro-cantos-de-coros-2026', "title": 'In...Cantos de Coros – concerto di Natale a Nuoro',
     "description": "Le voci dei cori celebrano il Natale con i canti popolari del territorio. A cura dell'Associazione Bendas. Fa parte di Festande su Nadale, il Natale di Nuoro.",
     "start": '2026-12-20T19:30:00+01:00', "end": None, "location_name": 'Chiesa delle Grazie', "address_complete": 'Chiesa delle Grazie, Nuoro',
     "lat": 40.3235, "lon": 9.329, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
    {"id": 'manual-festande-nuoro-ritmi-urbani-2026', "title": 'Nuoro Next Gen: Ritmi Urbani in Corso Garibaldi',
     "description": 'Quattro postazioni musicali suonano insieme lungo corso Garibaldi, tra generi e sonorità diverse, dalle 16:00 alle 19:00. A cura del Comune di Nuoro. Fa parte di Festande su Nadale, il Natale di Nuoro.',
     "start": '2026-12-24T16:00:00+01:00', "end": '2026-12-24T19:00:00+01:00', "location_name": 'Corso Garibaldi', "address_complete": 'Corso Garibaldi, Nuoro',
     "lat": 40.3222, "lon": 9.3325, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
    {"id": 'manual-festande-nuoro-barbagia-winter-26-2026', "title": 'Barbagia Winter Event – prima giornata',
     "description": "Si apre la tre giorni di festa ai Campi Neri, dal 26 al 28 dicembre: ogni giorno dalle 15:00 all'1:30. A cura dell'Associazione Vivi Nuoro. Fa parte di Festande su Nadale, il Natale di Nuoro.",
     "start": '2026-12-26T15:00:00+01:00', "end": '2026-12-27T01:30:00+01:00', "location_name": 'Loc. Sa Terra Mala (Campi Neri)', "address_complete": 'Via Kandinskij / Viale Sardegna 1, Nuoro',
     "lat": 40.3275, "lon": 9.3215, "moods": [NIGHT, TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/barbagiawinterevent/'},
    {"id": 'manual-festande-nuoro-premio-deledda-2026', "title": 'Premio letterario nazionale Grazia Deledda – 18ª edizione',
     "description": 'Nel centenario del Nobel a Grazia Deledda, la cerimonia premia figure di spicco del panorama letterario. A cura della Fondazione Premio letterario Grazia Deledda. Fa parte di Festande su Nadale, il Natale di Nuoro.',
     "start": '2026-12-27T17:00:00+01:00', "end": None, "location_name": 'Auditorium Giovanni Lilliu, ISRE', "address_complete": 'Auditorium Giovanni Lilliu, Nuoro',
     "lat": 40.319, "lon": 9.335, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
    {"id": 'manual-festande-nuoro-zola-sport-2026', "title": 'Gianfranco Zola a Nuoro – Sport sicuro e consapevole',
     "description": 'Giornata conclusiva del progetto: Gianfranco Zola partecipa alla premiazione degli sportivi meritevoli. La cerimonia è aperta a tutti. A cura del Comune di Nuoro. Fa parte di Festande su Nadale, il Natale di Nuoro.',
     "start": '2026-12-27T17:00:00+01:00', "end": None, "location_name": 'ExMè', "address_complete": 'Piazza Goffredo Mameli, Nuoro',
     "lat": 40.3205, "lon": 9.3325, "moods": [CULTURE], "is_free": True, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
    {"id": 'manual-festande-nuoro-aspettando-2027', "title": 'Aspettando il 2027 – organetti, tenore e cantadores a Nuoro',
     "description": "Organetti, canto a tenore e cantadores a chitarra salutano l'anno con la musica della tradizione sarda, dalle 16:00 alle 18:00. A cura dell'Associazione Musica Sarda. Fa parte di Festande su Nadale, il Natale di Nuoro.",
     "start": '2026-12-30T16:00:00+01:00', "end": '2026-12-30T18:00:00+01:00', "location_name": 'Casa protetta', "address_complete": 'Viale Trieste, Nuoro',
     "lat": 40.3225, "lon": 9.322, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
    {"id": 'manual-festande-nuoro-moses-concas-2026', "title": 'Moses Concas a Nuoro – Dalle voci della terra ai suoni del futuro',
     "description": 'Per il Festival Nuoro Next Gen, Moses Concas incontra le launeddas, il canto a tenore e i cori locali, tra tradizione e nuovi suoni. A cura del Comune di Nuoro. Fa parte di Festande su Nadale, il Natale di Nuoro.',
     "start": '2026-12-30T19:00:00+01:00', "end": None, "location_name": 'Piazza Sebastiano Satta', "address_complete": 'Piazza Sebastiano Satta, Nuoro',
     "lat": 40.3213, "lon": 9.3306, "moods": [NIGHT, TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
    {"id": 'manual-festande-nuoro-edina-altara-2026', "title": 'Edina Altara. Una fantasia moderna – mostra a Nuoro',
     "description": "L'universo creativo di Edina Altara (Sassari 1898 – Lanusei 1983), in una mostra curata da Giuliana Altea e aperta fino al 2 maggio 2027. Durante le feste, fino al 5 gennaio, orario 10:00-19:00. Info: 0784 31551.",
     "start": '2026-11-07T10:00:00+01:00', "end": '2027-05-02T19:00:00+02:00', "location_name": 'Spazio Ilisso', "address_complete": 'Via Brofferio 23, Nuoro',
     "lat": 40.321, "lon": 9.33, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.sardegnaturismo.it/it/node/1956029'},
    {"id": 'manual-festande-nuoro-laboratori-altara-2026', "title": 'Un Natale di fantasia – laboratori ispirati a Edina Altara',
     "description": "Laboratori di Natale per sperimentare e dare forma alla fantasia con l'arte di Edina Altara, fino al 5 gennaio. Giorni e orari vanno chiesti allo Spazio Ilisso: 0784 31551, spazioilisso@spazioilisso.it. Fa parte di Festande su Nadale, il Natale di Nuoro.",
     "start": '2026-12-14T00:00:00+01:00', "end": '2027-01-05T19:00:00+01:00', "location_name": 'Spazio Ilisso', "address_complete": 'Via Brofferio 23, Nuoro',
     "lat": 40.321, "lon": 9.33, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/festandesunadale_nuoro/'},
]

# Posters sent on 18/12/2026, afternoon
MANUAL_EVENTS += [
    {"id": 'manual-luci-natale-sassari-circo-27-2026', "title": 'Laboratori di circo in piazza Fiume a Sassari',
     "description": 'Laboratori di circo e discipline dello spettacolo dal vivo con ASD APS Multiverso. Due turni: 10:30-11:30 e 11:45-12:45. Fa parte di Sotto le Luci di Natale, a Sassari. Nuova data, dopo il rinvio per maltempo.',
     "start": '2026-12-27T10:30:00+01:00', "end": '2026-12-27T12:45:00+01:00', "location_name": 'Piazza Fiume', "address_complete": 'Piazza Fiume, Sassari',
     "lat": 40.7245, "lon": 8.5605, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-luci-natale-sassari-circo-28-2026', "title": 'Laboratori di circo in piazza Fiume a Sassari',
     "description": 'Laboratori di circo e discipline dello spettacolo dal vivo con ASD APS Multiverso. Due turni: 10:30-11:30 e 11:45-12:45. Fa parte di Sotto le Luci di Natale, a Sassari. Nuova data, dopo il rinvio per maltempo.',
     "start": '2026-12-28T10:30:00+01:00', "end": '2026-12-28T12:45:00+01:00', "location_name": 'Piazza Fiume', "address_complete": 'Piazza Fiume, Sassari',
     "lat": 40.7245, "lon": 8.5605, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-luci-natale-sassari-circo-30-2026', "title": 'Laboratori di circo in piazza Fiume a Sassari',
     "description": 'Laboratori di circo e discipline dello spettacolo dal vivo con ASD APS Multiverso. Due turni: 10:30-11:30 e 11:45-12:45. Fa parte di Sotto le Luci di Natale, a Sassari. Nuova data, dopo il rinvio per maltempo.',
     "start": '2026-12-30T10:30:00+01:00', "end": '2026-12-30T12:45:00+01:00', "location_name": 'Piazza Fiume', "address_complete": 'Piazza Fiume, Sassari',
     "lat": 40.7245, "lon": 8.5605, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-luci-natale-sassari-inchiostro-2026', "title": "Stelle d'Inchiostro – Shedan Theater",
     "description": 'Spettacolo itinerante di Shedan Theater nel centro di Sassari, con partenza da piazza Azuni. Fa parte di Sotto le Luci di Natale, a Sassari. Nuova data, dopo il rinvio per maltempo.',
     "start": '2026-12-28T17:00:00+01:00', "end": None, "location_name": 'Piazza Azuni', "address_complete": 'Piazza Azuni, Sassari',
     "lat": 40.7262, "lon": 8.5605, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-luci-natale-sassari-cosa-bolle-2026', "title": 'Cosa Bolle?!? – Tricirco',
     "description": 'Spettacolo di Tricirco, in postazione fissa in piazza Azuni. Fa parte di Sotto le Luci di Natale, a Sassari. Nuova data, dopo il rinvio per maltempo.',
     "start": '2026-12-29T17:00:00+01:00', "end": None, "location_name": 'Piazza Azuni', "address_complete": 'Piazza Azuni, Sassari',
     "lat": 40.7262, "lon": 8.5605, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-luci-natale-sassari-manovella-2026', "title": 'Storie a Manovella – CIVI',
     "description": 'Spettacolo di CIVI a cura di Tricirco, in postazione fissa in piazza del Rosario. Fa parte di Sotto le Luci di Natale, a Sassari. Nuova data, dopo il rinvio per maltempo.',
     "start": '2026-12-29T18:30:00+01:00', "end": None, "location_name": 'Piazza del Rosario', "address_complete": 'Piazza del Rosario, Sassari',
     "lat": 40.7263, "lon": 8.5615, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-el-bosque-shedan-2027', "title": 'El Bosque – Shedan Theater',
     "description": 'Spettacolo itinerante di Shedan Theater nel centro di Sassari, con partenza da largo Cavallotti. Fa parte di Sotto le Luci di Natale, a Sassari. Nuova data, dopo il rinvio per maltempo.',
     "start": '2027-01-04T18:00:00+01:00', "end": None, "location_name": 'Largo Cavallotti', "address_complete": 'Largo Cavallotti, Sassari',
     "lat": 40.7258, "lon": 8.5625, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-luci-natale-sassari-paradura-2027', "title": 'Paradura – Teatro del Sottosuolo',
     "description": 'Spettacolo itinerante del Teatro del Sottosuolo, con partenza da piazza Fiume. Fa parte di Sotto le Luci di Natale, a Sassari. Nuova data, dopo il rinvio per maltempo.',
     "start": '2027-01-03T17:30:00+01:00', "end": None, "location_name": 'Piazza Fiume', "address_complete": 'Piazza Fiume, Sassari',
     "lat": 40.7245, "lon": 8.5605, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-luci-natale-sassari-parallel-2026', "title": 'Parallel Universe – Shedan Theater',
     "description": 'Spettacolo itinerante di Shedan Theater, con partenza da piazza Fiume. Data confermata. Fa parte di Sotto le Luci di Natale, a Sassari.',
     "start": '2026-12-23T17:30:00+01:00', "end": None, "location_name": 'Piazza Fiume', "address_complete": 'Piazza Fiume, Sassari',
     "lat": 40.7245, "lon": 8.5605, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-luci-natale-sassari-lego-2026', "title": 'Laboratori LEGO in piazza Fiume a Sassari',
     "description": 'Tutti i giorni fino al 23 dicembre, dalle 16:00 alle 20:00. Poi dal 27 al 30 dicembre e dal 2 al 6 gennaio, dalle 10:00 alle 13:00 e dalle 16:00 alle 20:00. Fa parte di Sotto le Luci di Natale, a Sassari.',
     "start": '2026-12-18T16:00:00+01:00', "end": '2027-01-06T20:00:00+01:00', "location_name": 'Piazza Fiume', "address_complete": 'Piazza Fiume, Sassari',
     "lat": 40.7245, "lon": 8.5605, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-luci-natale-sassari-orestino-2026', "title": 'Orestino, il trenino delle feste, e il Duomo di notte',
     "description": 'Il trenino gira tutti i giorni, tranne quando piove. Ogni giovedì, salvo pioggia, visita notturna del Duomo: partenza e rientro in piazza Fiume, dalle 20:00 alle 21:30. Gli altri orari sono sulla pagina Identità in Vetrina. Fa parte di Sotto le Luci di Natale, a Sassari.',
     "start": '2026-12-18T16:00:00+01:00', "end": '2027-01-06T20:00:00+01:00', "location_name": 'Piazza Fiume', "address_complete": 'Piazza Fiume, Sassari',
     "lat": 40.7245, "lon": 8.5605, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/identitainvetrinasassari/'},
    {"id": 'manual-suoni-visioni-nurri-abele-2026', "title": "Abele l'abete, la star di Natale – spettacolo a Nurri",
     "description": "Spettacolo e laboratorio a cura dell'Associazione Lughenè. Fa parte del Festival Suoni e Visioni di Nurri.",
     "start": '2026-12-22T17:30:00+01:00', "end": None, "location_name": 'Sala polifunzionale Augusto Schirru', "address_complete": 'Sala polifunzionale Augusto Schirru, Nurri',
     "lat": 39.71, "lon": 9.233, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comunedinurri/'},
    {"id": 'manual-suoni-visioni-nurri-oceania-2026', "title": 'Oceania 2026 – film a Nurri',
     "description": 'Proiezione nella sala polifunzionale. Fa parte del Festival Suoni e Visioni di Nurri.',
     "start": '2026-12-23T17:30:00+01:00', "end": None, "location_name": 'Sala polifunzionale Augusto Schirru', "address_complete": 'Sala polifunzionale Augusto Schirru, Nurri',
     "lat": 39.71, "lon": 9.233, "moods": [CINEMA], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comunedinurri/'},
    {"id": 'manual-suoni-visioni-nurri-deserto-2026', "title": 'Il figlio del deserto – film a Nurri',
     "description": 'Proiezione nella sala polifunzionale. Fa parte del Festival Suoni e Visioni di Nurri.',
     "start": '2026-12-26T17:30:00+01:00', "end": None, "location_name": 'Sala polifunzionale Augusto Schirru', "address_complete": 'Sala polifunzionale Augusto Schirru, Nurri',
     "lat": 39.71, "lon": 9.233, "moods": [CINEMA], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comunedinurri/'},
    {"id": 'manual-suoni-visioni-nurri-selvaggio-2026', "title": 'Nel profondo selvaggio – film a Nurri',
     "description": 'Proiezione nella sala polifunzionale. Fa parte del Festival Suoni e Visioni di Nurri.',
     "start": '2026-12-28T21:30:00+01:00', "end": None, "location_name": 'Sala polifunzionale Augusto Schirru', "address_complete": 'Sala polifunzionale Augusto Schirru, Nurri',
     "lat": 39.71, "lon": 9.233, "moods": [CINEMA], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comunedinurri/'},
    {"id": 'manual-suoni-visioni-nurri-perdona-2026', "title": 'Che Dio perdona tutti – film a Nurri',
     "description": 'Proiezione nella sala polifunzionale. Fa parte del Festival Suoni e Visioni di Nurri.',
     "start": '2026-12-30T21:30:00+01:00', "end": None, "location_name": 'Sala polifunzionale Augusto Schirru', "address_complete": 'Sala polifunzionale Augusto Schirru, Nurri',
     "lat": 39.71, "lon": 9.233, "moods": [CINEMA], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comunedinurri/'},
    {"id": 'manual-babbo-natale-nurri-2026', "title": 'Babbo Natale a Nurri, regali a domicilio',
     "description": 'Dalle 18:00 Babbo Natale parte per consegnare i regali a casa, con la partecipazione di Beppe Matta. I genitori interessati possono contattare la Biblioteca: 0782 849005. A cura del Comune di Nurri.',
     "start": '2026-12-21T18:00:00+01:00', "end": None, "location_name": 'Nurri', "address_complete": 'Nurri',
     "lat": 39.71, "lon": 9.233, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comunedinurri/'},
    {"id": 'manual-seuinstreet-band-bosa-2026', "title": 'Seuinstreet Band a Bosa',
     "description": 'La street band porta a Bosa il suo Tour 2026, dalle 17:00. Il luogo non è indicato sulla locandina.',
     "start": '2026-12-23T17:00:00+01:00', "end": None, "location_name": 'Bosa', "address_complete": 'Bosa',
     "lat": 40.298, "lon": 8.498, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/seuinstreet_band/'},
    {"id": 'manual-natale-arbus-2026', "title": 'Natale ad Arbus: castagnata e balli in piazza',
     "description": 'Dalle 17:00 intrattenimento per bambini, dalle 18:00 canti e balli della tradizione sarda e balli di gruppo, con castagnata e brindisi di Natale. A cura della Pro Loco e del Comune di Arbus.',
     "start": '2026-12-22T17:00:00+01:00', "end": None, "location_name": 'Piazza San Lussorio', "address_complete": 'Piazza San Lussorio, Arbus',
     "lat": 39.5265, "lon": 8.6005, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/prolocoarbus/'},
    {"id": 'manual-qdk27-tempio-2026', "title": 'QDK 27: iscrizioni e costumi per il Carnevale di Tempio',
     "description": 'Quelli del Karnevale aprono le iscrizioni al gruppo, con la visione dei costumi del tema All You Can Eat. Dalle 15:00 alle 20:00, massimo 250 figuranti. La registrazione tramite app non dà precedenza.',
     "start": '2026-12-20T15:00:00+01:00', "end": '2026-12-20T20:00:00+01:00', "location_name": 'Pro Loco, piazza Gallura', "address_complete": 'Piazza Gallura, Tempio Pausania',
     "lat": 40.9005, "lon": 9.1045, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/quellidelkarnevale07_official/'},
    {"id": 'manual-carlo-doneddu-quod-2026', "title": 'Carlo Doneddu in solo: il saluto prenatalizio',
     "description": 'Come da tradizione, Carlo Doneddu passa da Quod Design con chitarra e voce per un saluto prima delle feste.',
     "start": '2026-12-20T19:30:00+01:00', "end": None, "location_name": 'Quod Design', "address_complete": 'Via Mercato 1B, Sassari',
     "lat": 40.7256, "lon": 8.5631, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/carlodoneddu/'},
    {"id": 'manual-xmas-party-kids-sorgono-2026', "title": 'Xmas Party Kids Edition a Sorgono',
     "description": "Pomeriggio di festa per i bambini: baby dance, truccabimbi, angolo fotografico, crêpes, zucchero filato e popcorn, con l'arrivo di Babbo Natale e della Befana. A cura del Comitato San Mauro 2027.",
     "start": '2026-12-26T18:00:00+01:00', "end": None, "location_name": 'ExBò', "address_complete": 'ExBò, Sorgono',
     "lat": 40.0277, "lon": 9.1036, "moods": [TRAD, FOOD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/sanmauro.sorgono/'},
    {"id": 'manual-candle-morricone-villacidro-2026', "title": "Christmas Candle Experience a Villacidro: Ennio Morricone e la Musica dell'Anima",
     "description": 'Concerto a lume di candela con voci, pianoforte e archi: le musiche di Morricone e le melodie di Natale. Due concerti, alle 18:30 e alle 20:30.',
     "start": '2026-12-23T18:30:00+01:00', "end": None, "location_name": 'Chiesa di Santa Barbara', "address_complete": 'Chiesa di Santa Barbara, Villacidro',
     "lat": 39.4576, "lon": 8.7353, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comitatosansisinnio/'},
    {"id": 'manual-noti-xena-villasalto-2026', "title": "Abetendi sa Noti 'e Xena a Villasalto: A Bratzos Tentos e DJ Alessio Lai",
     "description": 'Serata in attesa della notte di Natale con A Bratzos Tentos e, a seguire, DJ Alessio Lai. A cura del gruppo folk San Cristoforo. Orario e luogo da confermare.',
     "start": '2026-12-19T00:00:00+01:00', "end": None, "location_name": 'Villasalto', "address_complete": 'Villasalto',
     "lat": 39.494, "lon": 9.391, "moods": [TRAD, NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/gruppofolk_villasalto/'},
    {"id": 'manual-via-della-cometa-assolo-2026', "title": 'Sulla via della cometa – presepe vivente ad Assolo',
     "description": "La natività in un cammino notturno: per gli organizzatori è il presepe vivente più grande della Sardegna. A cura dell'associazione Bentu 'e Jara. Orario da confermare.",
     "start": '2026-12-27T00:00:00+01:00', "end": None, "location_name": 'Assolo', "address_complete": 'Assolo',
     "lat": 39.811, "lon": 8.917, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/bentuejara.assolo/'},
    {"id": 'manual-cantande-tenore-orgosolo-2026', "title": 'Cantande a Tenore – in amentu de Tziu Nicola Pira',
     "description": 'Orgosolo ricorda Nicola Pira, fondatore e voce storica del Tenore Untana Vona. Interventi di studiosi, poeti e amici, poi il canto di tenores di Bitti, Fonni, Lodè, Orgosolo e Orune e del Cuntrattu de Seneghe. Coordina Banne Sio.',
     "start": '2026-12-19T16:00:00+01:00', "end": None, "location_name": 'Auditorium comunale', "address_complete": 'Auditorium comunale, Orgosolo',
     "lat": 40.2046, "lon": 9.3537, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/comune.orgosolo/'},
    {"id": 'manual-natale-bariese-luna-park-2026', "title": 'Luna park natalizio a Bari Sardo',
     "description": "Villaggio con giochi dalle 15:00 alle 18:00, poi spettacolo di magia fino alle 19:00, offerto dai Feralis '76. Fa parte del Natale Bariese 2026.",
     "start": '2026-12-20T15:00:00+01:00', "end": '2026-12-20T19:00:00+01:00', "location_name": 'Piazza Repubblica', "address_complete": 'Piazza Repubblica, Bari Sardo',
     "lat": 39.8417, "lon": 9.6464, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitbarisardo/'},
    {"id": 'manual-natale-bariese-rotelle-2026', "title": 'Natale a rotelle con la Libreria di Teddy Geddu',
     "description": 'Letture, laboratorio e passeggiate con surfskate, skateboard e pattini a rotelle, dalle 15:30. Con A.S.D. Ogliastra Diving & Windsurfing. Fa parte del Natale Bariese 2026.',
     "start": '2026-12-21T15:30:00+01:00', "end": None, "location_name": 'Piazza Don Luigi del Giudice', "address_complete": 'Piazza Don Luigi del Giudice, Bari Sardo',
     "lat": 39.8417, "lon": 9.6464, "moods": [CULTURE, WILD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitbarisardo/'},
    {"id": 'manual-natale-bariese-tombolata-2026', "title": 'Mega tombolata a Bari Sardo',
     "description": 'Tombolata di Natale alle 15:00. Fa parte del Natale Bariese 2026.',
     "start": '2026-12-23T15:00:00+01:00', "end": None, "location_name": 'Centro Civico', "address_complete": 'Centro Civico, Bari Sardo',
     "lat": 39.8417, "lon": 9.6464, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitbarisardo/'},
    {"id": 'manual-natale-bariese-biblioteca-18-2026', "title": 'Aspettiamo il Natale in biblioteca a Bari Sardo',
     "description": 'Appuntamento per bambini dai 4 anni, dalle 17:00 alle 18:00. Su prenotazione: 320 798 2432. Fa parte del Natale Bariese 2026.',
     "start": '2026-12-18T17:00:00+01:00', "end": '2026-12-18T18:00:00+01:00', "location_name": 'Biblioteca comunale Berto Cara', "address_complete": 'Biblioteca comunale Berto Cara, Bari Sardo',
     "lat": 39.8417, "lon": 9.6464, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitbarisardo/'},
    {"id": 'manual-natale-bariese-biblioteca-2026', "title": 'Aspettiamo il Natale in biblioteca a Bari Sardo',
     "description": 'Appuntamento per bambini dai 4 anni, dalle 10:00 alle 11:00. Su prenotazione: 320 798 2432. Fa parte del Natale Bariese 2026.',
     "start": '2026-12-24T10:00:00+01:00', "end": '2026-12-24T11:00:00+01:00', "location_name": 'Biblioteca comunale Berto Cara', "address_complete": 'Biblioteca comunale Berto Cara, Bari Sardo',
     "lat": 39.8417, "lon": 9.6464, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitbarisardo/'},
    {"id": 'manual-natale-bariese-maratonina-2026', "title": 'Maratonina di Babbo Natale a Bari Sardo',
     "description": 'Ritrovo alle 8:30 in corso Vittorio Emanuele. A cura di A.S.D. Polisportiva. Fa parte del Natale Bariese 2026.',
     "start": '2026-12-26T08:30:00+01:00', "end": None, "location_name": 'Corso Vittorio Emanuele', "address_complete": 'Corso Vittorio Emanuele, Bari Sardo',
     "lat": 39.8417, "lon": 9.6464, "moods": [WILD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitbarisardo/'},
    {"id": 'manual-natale-bariese-cori-2026', "title": 'Coro Santanna e Coro Istelotte, concerto a Bari Sardo',
     "description": 'Il Coro Santanna di Tortolì, diretto da Gianpriamo Incollu, e il Coro Istelotte di Dorgali, diretto da Giansilvio Pinna. Fa parte del Natale Bariese 2026.',
     "start": '2026-12-26T19:30:00+01:00', "end": None, "location_name": 'Chiesa B.V. di Monserrato', "address_complete": 'Chiesa B.V. di Monserrato, Bari Sardo',
     "lat": 39.8417, "lon": 9.6464, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitbarisardo/'},
    {"id": 'manual-natale-bariese-perla-2026', "title": "Nel tuo guscio c'è una perla – concerto in chiesa a Bari Sardo",
     "description": "Concerto dell'associazione culturale Nel Mondo di Giò, direttore artistico Andrea Nulchis. Fa parte del Natale Bariese 2026.",
     "start": '2026-12-30T18:00:00+01:00', "end": None, "location_name": 'Chiesa di Bari Sardo', "address_complete": 'Chiesa di Bari Sardo, Bari Sardo',
     "lat": 39.8417, "lon": 9.6464, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitbarisardo/'},
    {"id": 'manual-natale-bariese-befana-2027', "title": 'La Befana vien... in surfskate',
     "description": 'Passeggiata lungo la litoranea con surfskate, skateboard e pattini, dalle 10:00. Con A.S.D. Ogliastra Diving & Windsurfing. Fa parte del Natale Bariese 2026.',
     "start": '2027-01-06T10:00:00+01:00', "end": None, "location_name": 'Litoranea di Bari Sardo', "address_complete": 'Litoranea di Bari Sardo, Bari Sardo',
     "lat": 39.8417, "lon": 9.6464, "moods": [WILD, TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/visitbarisardo/'},
    {"id": "manual-lercio-teatro-ussana-2027", "title": "Lercio a Teatro – comedy show a Campidarte",
     "description": "La redazione di Lercio porta sul palco le sue notizie assurde e i suoi titoli improbabili. Porte aperte dalle 19:00 con lo street food, anche con proposte veg, spettacolo alle 21:00. Ingresso gratuito, prenotazione obbligatoria dal link nel profilo Instagram di Campidarte.",
     "start": "2027-01-09T21:00:00+01:00", "end": None, "location_name": "Campidarte", "address_complete": "Agriturismo Campidarte, SS 128 km 3, Ussana",
     "lat": 39.3850, "lon": 9.0750, "moods": [NIGHT, CULTURE], "is_free": True, "price": None,
     "link": "https://www.instagram.com/campidarte/"},
    {"id": 'manual-club-del-disco-sassari-gennaio-2027', "title": 'Club del Disco – ascolto condiviso da Clip',
     "description": 'Un disco ascoltato insieme, senza fare altro: contenuti e curatori restano una sorpresa. Incontro del ciclo 2026/27 ideato da Luigi Frassetto, in collaborazione con Clip. Inizio alle 18:30. Gli appuntamenti: 13 gennaio, 17 febbraio, 17 marzo e 14 aprile.',
     "start": '2027-01-13T18:30:00+01:00', "end": None, "location_name": 'Clip', "address_complete": 'Piazza Pescheria 4/a, Sassari',
     "lat": 40.7265, "lon": 8.56, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/clubdeldisco.sassari/'},
    {"id": 'manual-club-del-disco-sassari-febbraio-2027', "title": 'Club del Disco – ascolto condiviso da Clip',
     "description": 'Un disco ascoltato insieme, senza fare altro: contenuti e curatori restano una sorpresa. Incontro del ciclo 2026/27 ideato da Luigi Frassetto, in collaborazione con Clip. Inizio alle 18:30. Gli appuntamenti: 13 gennaio, 17 febbraio, 17 marzo e 14 aprile.',
     "start": '2027-02-17T18:30:00+01:00', "end": None, "location_name": 'Clip', "address_complete": 'Piazza Pescheria 4/a, Sassari',
     "lat": 40.7265, "lon": 8.56, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/clubdeldisco.sassari/'},
    {"id": 'manual-club-del-disco-sassari-marzo-2027', "title": 'Club del Disco – ascolto condiviso da Clip',
     "description": 'Un disco ascoltato insieme, senza fare altro: contenuti e curatori restano una sorpresa. Incontro del ciclo 2026/27 ideato da Luigi Frassetto, in collaborazione con Clip. Inizio alle 18:30. Gli appuntamenti: 13 gennaio, 17 febbraio, 17 marzo e 14 aprile.',
     "start": '2027-03-17T18:30:00+01:00', "end": None, "location_name": 'Clip', "address_complete": 'Piazza Pescheria 4/a, Sassari',
     "lat": 40.7265, "lon": 8.56, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/clubdeldisco.sassari/'},
    {"id": 'manual-club-del-disco-sassari-aprile-2027', "title": 'Club del Disco – ascolto condiviso da Clip',
     "description": 'Un disco ascoltato insieme, senza fare altro: contenuti e curatori restano una sorpresa. Incontro del ciclo 2026/27 ideato da Luigi Frassetto, in collaborazione con Clip. Inizio alle 18:30. Gli appuntamenti: 13 gennaio, 17 febbraio, 17 marzo e 14 aprile.',
     "start": '2027-04-14T18:30:00+02:00', "end": None, "location_name": 'Clip', "address_complete": 'Piazza Pescheria 4/a, Sassari',
     "lat": 40.7265, "lon": 8.56, "moods": [CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/clubdeldisco.sassari/'},
    {"id": 'manual-bonayres-berchidda-2026', "title": 'Bonayres a Berchidda – Notte de Chelu',
     "description": "La tredicesima edizione di Notte de Chelu continua all'auditorium con Bonayres, 1927 · Naschid'est: una serata di solidarietà, tradizione e musica. Informazioni su nottedechelu.it.",
     "start": '2026-12-19T18:30:00+01:00', "end": None, "location_name": 'Auditorium comunale', "address_complete": 'Auditorium comunale, Berchidda',
     "lat": 40.785, "lon": 9.166, "moods": [TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/nottedechelu/'},
    {"id": 'manual-carrasciali-bassacutena-07-2027', "title": 'Carrasciali Bassacutinesu – carnevale di Bassacutena',
     "description": 'Il carnevale di Bassacutena nel 2027 è domenica 7, martedì 9 e sabato 13 febbraio. Iscrizioni aperte al gruppo Li Sbandati, a tema Up: Giuseppe 331 707 3150, Agostino 346 968 9321. Orari da confermare.',
     "start": '2027-02-07T00:00:00+01:00', "end": None, "location_name": 'Bassacutena', "address_complete": 'Bassacutena, Tempio Pausania',
     "lat": 41.106, "lon": 9.258, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/lisba_ndati/'},
    {"id": 'manual-carrasciali-bassacutena-09-2027', "title": 'Carrasciali Bassacutinesu – carnevale di Bassacutena',
     "description": 'Il carnevale di Bassacutena nel 2027 è domenica 7, martedì 9 e sabato 13 febbraio. Iscrizioni aperte al gruppo Li Sbandati, a tema Up: Giuseppe 331 707 3150, Agostino 346 968 9321. Orari da confermare.',
     "start": '2027-02-09T00:00:00+01:00', "end": None, "location_name": 'Bassacutena', "address_complete": 'Bassacutena, Tempio Pausania',
     "lat": 41.106, "lon": 9.258, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/lisba_ndati/'},
    {"id": 'manual-carrasciali-bassacutena-13-2027', "title": 'Carrasciali Bassacutinesu – carnevale di Bassacutena',
     "description": 'Il carnevale di Bassacutena nel 2027 è domenica 7, martedì 9 e sabato 13 febbraio. Iscrizioni aperte al gruppo Li Sbandati, a tema Up: Giuseppe 331 707 3150, Agostino 346 968 9321. Orari da confermare.',
     "start": '2027-02-13T00:00:00+01:00', "end": None, "location_name": 'Bassacutena', "address_complete": 'Bassacutena, Tempio Pausania',
     "lat": 41.106, "lon": 9.258, "moods": [TRAD], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/lisba_ndati/'},
    {"id": 'manual-high-school-musical-sassari-2027', "title": 'High School Musical Jr. al Teatro Comunale di Sassari',
     "description": 'Il musical Disney portato in scena dalla Popular Dance & Musical School, con la regia di Beniamino Pistidda e le coreografie di Daniela Simula. Biglietti online: intero 13 €, ridotto 11 €, palchetto 16 €. Info: 350 956 4154, info@popularschool.it.',
     "start": '2027-01-05T21:00:00+01:00', "end": None, "location_name": 'Teatro Comunale di Sassari', "address_complete": 'Sassari',
     "lat": 40.7225, "lon": 8.56, "moods": [CULTURE], "is_free": False, "price": None,
     "link": 'https://www.instagram.com/popular.asd/'},
    {"id": 'manual-ultimo-maxischermo-fonni-2026', "title": 'Ultimo, La favola per sempre – sul maxischermo a Fonni',
     "description": 'Il concerto evento di Ultimo si guarda insieme sul maxischermo del Centro Giovanile Interparrocchiale, in diretta su Rai 1. Dalle 21:30.',
     "start": '2026-12-27T21:30:00+01:00', "end": None, "location_name": 'Centro Giovanile Interparrocchiale', "address_complete": 'Centro Giovanile Interparrocchiale, Fonni',
     "lat": 40.12, "lon": 9.253, "moods": [NIGHT], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/centro_giovanile_fonni/'},
    {"id": 'manual-prentziande-sa-pompia-siniscola-2026', "title": 'Prentziande Sa Pompia – open day a Siniscola',
     "description": "Alla scoperta della filiera della pompia, l'agrume di Siniscola, con l'Istituto Professionale per l'Agricoltura Michelangelo Pira: visite guidate ai campi e laboratori di trasformazione. Orario da confermare.",
     "start": '2026-12-19T00:00:00+01:00', "end": None, "location_name": "Istituto per l'Agricoltura Michelangelo Pira", "address_complete": 'Località San Narciso, Siniscola',
     "lat": 40.585, "lon": 9.705, "moods": [FOOD, TRAD, CULTURE], "is_free": None, "price": None,
     "link": 'https://www.instagram.com/istitutoagrariosiniscola/'},
    {"id": "manual-carnevale-lanusei-2027", "title": "Carnevale Lanuseino 2027",
     "description": "Il carnevale di Lanusei è sabato 13 febbraio 2027, a cura dell'Associazione Lavori in Corso. Programma e orari saranno annunciati dagli organizzatori.",
     "start": "2027-02-13T00:00:00+01:00", "end": None, "location_name": "Lanusei", "address_complete": "Lanusei",
     "lat": 39.879, "lon": 9.541, "moods": [TRAD], "is_free": None, "price": None,
     "link": "https://www.instagram.com/asslavoriincorso/"},
    {"id": 'manual-riffo-bike-show-golfo-aranci-2026', "title": 'Riffo Bike Show – adrenalina sulla bike',
     "description": 'Spettacolo di acrobazie in bici in piazza Cossiga, alle 15:30. Fa parte di Natale del Centro 2026, a cura del CCN Golfo Aranci (su Instagram @associazione_ccn_golfoaranci). Ingresso gratuito.',
     "start": "2026-12-20T15:30:00+01:00", "end": None, "location_name": "Piazza Cossiga", "address_complete": "Piazza Cossiga, Golfo Aranci",
     "lat": 40.9976, "lon": 9.6238, "moods": [WILD], "is_free": True, "price": None,
     "link": "https://www.ccngolfoaranci.it"},
    {"id": 'manual-comic-weekend-golfo-aranci-farina-2026', "title": 'Comic Week-End: Alberto Farina',
     "description": 'Il comico di Colorado sul palco di piazza Cossiga, alle 18:00. Il 27 dicembre tocca al Duo Idea di Zelig. Fa parte di Natale del Centro 2026, a cura del CCN Golfo Aranci (su Instagram @associazione_ccn_golfoaranci). Ingresso gratuito. Aggiornamenti su ccngolfoaranci.it.',
     "start": "2026-12-26T18:00:00+01:00", "end": None, "location_name": "Piazza Cossiga", "address_complete": "Piazza Cossiga, Golfo Aranci",
     "lat": 40.9976, "lon": 9.6238, "moods": [NIGHT], "is_free": True, "price": None,
     "link": "https://www.ccngolfoaranci.it"},
    {"id": 'manual-comic-weekend-golfo-aranci-duo-idea-2026', "title": 'Comic Week-End: Il Duo Idea',
     "description": 'Il duo di Zelig sul palco di piazza Cossiga, alle 18:00, per la seconda serata del Comic Week-End. Fa parte di Natale del Centro 2026, a cura del CCN Golfo Aranci (su Instagram @associazione_ccn_golfoaranci). Ingresso gratuito. Aggiornamenti su ccngolfoaranci.it.',
     "start": "2026-12-27T18:00:00+01:00", "end": None, "location_name": "Piazza Cossiga", "address_complete": "Piazza Cossiga, Golfo Aranci",
     "lat": 40.9976, "lon": 9.6238, "moods": [NIGHT], "is_free": True, "price": None,
     "link": "https://www.ccngolfoaranci.it"},
]

# Cards already online whose date or details changed later: new values, for the code and for the stored copy
_CHANGES = {
    "manual-riffo-bike-show-golfo-aranci-2026": {"link": "https://www.instagram.com/associazione_ccn_golfoaranci/"},
    "manual-comic-weekend-golfo-aranci-farina-2026": {"link": "https://www.instagram.com/associazione_ccn_golfoaranci/"},
    "manual-comic-weekend-golfo-aranci-duo-idea-2026": {"link": "https://www.instagram.com/associazione_ccn_golfoaranci/"},
    "manual-high-school-musical-sassari-2027": {"link": "https://oooh.events/evento/high-school-musical-jr-biglietti/"},
    "manual-xmas-party-kids-sorgono-2026": {
        "title": "Xmas Party a Sorgono, con la Kids Edition",
        "description": "Festa del 26 dicembre all'ExBò, dalle 18:00. Per i bambini baby dance, truccabimbi, angolo fotografico, crêpes, zucchero filato e popcorn, con l'arrivo di Babbo Natale e della Befana. A cura del Comitato San Mauro 2027."},
    "manual-el-bosque-shedan-2026": {
        "start": "2026-12-30T18:00:00+01:00", "end": None, "lat": 40.7238, "lon": 8.5625,
        "location_name": "Largo Brigata Sassari", "address_complete": "Largo Brigata Sassari, Sassari",
        "description": "Spettacolo itinerante di Shedan Theater nel centro di Sassari, con partenza da largo Brigata Sassari. Fa parte di Sotto le Luci di Natale, a Sassari. Nuova data, dopo il rinvio per maltempo."},
    "manual-natale-perfugas-disorchestra-2027": {
        "start": "2027-01-05T19:00:00+01:00", "is_free": True,
        "description": "I grandi classici dello swing e il repertorio della big band, alle 19:00. Alle 16:00 workshop sul mondo della big band, aperto a tutti e pensato per studenti, scuole civiche e bande. Ingresso gratuito. Fa parte di Eventi in rete, Natale 2026 a Perfugas."},
    "manual-capodanno-barisardo-2027": {
        "start": "2026-12-27T21:30:00+01:00",
        "description": "Festa di fine anno anticipata al 27 dicembre: all'Abbarì Festival il concerto di Fred De Palma, con DanyDJ e Black Tie. Dalle 21:30, ingresso libero."},
}
_OLD_STARTS = {e["id"]: e["start"] for e in MANUAL_EVENTS if e["id"] in _CHANGES}
for _e in MANUAL_EVENTS:
    _e.update(_CHANGES.get(_e["id"], {}))

_POSTER_GROUPS = ("manual-comic-weekend-golfo-aranci", "manual-club-del-disco-sassari", "manual-carrasciali-bassacutena", "manual-el-bosque-shedan", "manual-luci-natale-sassari", "manual-suoni-visioni-nurri", "manual-natale-bariese", "manual-festande-nuoro", "manual-parole-inverno-capoterra", "manual-notti-del-demone-teti", "manual-natale-perfugas", "manual-natale-osilo", "manual-fumetti-fine-anno", "manual-aglientu-winter", "manual-natale-pozzomaggiore", "manual-natale-oliena", "manual-feste-stintino", "manual-agrumi-sassari", "manual-natale-chiaramonti", "manual-natale-villa-piercy", "manual-bonas-festas-gavoi", "manual-natale-bittese", "manual-armonie-natale-martis", "manual-lughe-istella-tour", "manual-ritorno-dei-re-cagliari", "manual-magico-natale-usini", "manual-poetry-slam-caats", "manual-natale-busachi", "manual-carbonia", "manual-pasca-de-nadale", "manual-marchin-ostricas", "manual-cagliari")


def _poster(e: dict):
    if e.get("image"):
        return e["image"]  # picture on the organiser's site
    eid = e["id"]
    if eid == "manual-fuori-onda-capodanno-2026":
        eid = "manual-fuori-onda-circo-teatro-2026"
    for g in _POSTER_GROUPS:
        if eid.startswith(g + "-") and not (_POSTERS / f"{eid}.jpg").exists():
            eid = g
    if not (_POSTERS / f"{eid}.jpg").exists():
        eid = _shared_cover(e)
    return f"{_PUBLIC}/api/posters/{eid}.jpg" if eid else None


# Christmas events without a poster of their own
_XMAS = r"natal|presep|gospel|carols|befana|christmas|babbo"


def _shared_cover(e: dict):
    if "capodanno27_" in (e.get("link") or ""):
        return "sardegna-capodanno-2027"  # the Region's New Year poster lists these concerts
    if "2026-12-01" <= e["start"][:10] <= "2027-01-06" and re.search(_XMAS, e["title"], re.I):
        return "lumi-natale"
    return None


async def _fix_christmas_covers(db):
    """Imported Christmas events without a picture get the Christmas cover; one of the two copies of Olbia's New Year goes."""
    await db.events.update_many(
        {"image_url": {"$in": [None, ""]}, "start_datetime": {"$gte": "2026-12-01", "$lt": "2027-01-07"},
         "$or": [{"title_it": {"$regex": _XMAS, "$options": "i"}}, {"source_name": {"$regex": "natale", "$options": "i"}}]},
        {"$set": {"image_url": f"{_PUBLIC}/api/posters/lumi-natale.jpg"}})
    twin = {"id": "f8f61941-e5e2-4176-85f4-ae80d780cb0e", "status": "approved"}
    if await db.events.find_one(twin, {"_id": 0, "id": 1}):
        await db.events.update_one({"id": "971711e9-3d70-413b-82ad-d2c4ea4961dd"}, {"$set": {"status": "rejected"}})


def _link(e: dict):
    return e.get("link") or SOURCE_LINKS.get(e["id"])


async def fix_relative_images(db) -> int:
    """Some sites give images as "/images/..." (relative): the app can't show them.
    Make them absolute using the event's source page address."""
    from urllib.parse import urljoin
    n = 0
    async for ev in db.events.find({"image_url": {"$regex": "^/"}}, {"_id": 0, "id": 1, "image_url": 1, "source_url": 1, "ticket_link": 1}):
        base = ev.get("source_url") or ev.get("ticket_link") or ""
        if base.startswith("http"):
            await db.events.update_one({"id": ev["id"]}, {"$set": {"image_url": urljoin(base, ev["image_url"])}})
            n += 1
    if n:
        log.info(f"fix_relative_images: {n}")
    return n


async def fix_placeholder_images(db) -> int:
    """Remove 'loading' animations saved as event pictures (Carbonia turismo and other lazy-loading sites).
    Carbonia events get the Carbonia programme poster instead."""
    from scraping import is_placeholder_image
    carb = _poster({"id": "manual-carbonia-x"})
    n = 0
    async for ev in db.events.find({"image_url": {"$regex": "(?i)(loading|spinner|placeholder|blank\\.gif|lazy|ajax-loader|generica)"}}, {"_id": 0, "id": 1, "image_url": 1, "source": 1, "title_it": 1}):
        if not is_placeholder_image(ev.get("image_url")):
            continue
        new = carb if carb and "carbonia" in ((ev.get("source") or "") + " " + (ev.get("title_it") or "")).lower() else None
        await db.events.update_one({"id": ev["id"]}, {"$set": {"image_url": new}})
        n += 1
    if n:
        log.info(f"fix_placeholder_images: {n}")
    return n


async def seed_manual_events(db, find_duplicate=None) -> int:
    await fix_relative_images(db)
    await fix_placeholder_images(db)
    # Mancaspazio's pages give exhibition dates without the year: old shows came in as future ones
    r = await db.events.delete_many({"source_name": "Mancaspazio Nuoro"})
    if r.deleted_count:
        log.info(f"removed Mancaspazio imports: {r.deleted_count}")
    added = 0
    now = datetime.now(timezone.utc)
    # the app's event model needs a true/false "free" flag: unknown -> false
    await db.events.update_many({"source": "manual", "is_free": None}, {"$set": {"is_free": False}})
    await db.events.update_many({"source": "manual", "price": {"$type": "string"}}, {"$set": {"price": None}})
    # v2 rules (only published site events, at least 2 shared words): forget the old skip list once
    if not await db.app_flags.find_one({"key": "manual_skipped_v3"}):
        await db.manual_skipped.delete_many({})
        await db.app_flags.insert_one({"key": "manual_skipped_v3"})
    await _recheck_skipped(db)
    await _remove_broken(db)
    await _fix_times(db)
    await _fix_christmas_covers(db)
    # site events that replaced a poster event: give them the poster if they still have no image
    by_id = {e["id"]: e for e in MANUAL_EVENTS}
    for d in await db.manual_skipped.find({}, {"_id": 0}).to_list(500):
        e = by_id.get(d.get("id"))
        if e and d.get("duplicate_of") and _poster(e):
            await db.events.update_one({"id": d["duplicate_of"], "image_url": {"$not": {"$regex": "^https?://"}}},
                                       {"$set": {"image_url": _poster(e)}})
    skipped = {d["id"] for d in await db.manual_skipped.find({}, {"_id": 0, "id": 1}).to_list(500)}
    for e in MANUAL_EVENTS:
        try:
            if e["id"] in skipped:
                continue
            old = await db.events.find_one({"id": e["id"]}, {"_id": 0, "id": 1, "ticket_link": 1, "image_url": 1, "description_it": 1, "location_name": 1, "address_complete": 1})
            if old:
                upd = {}
                if not old.get("ticket_link") and _link(e):
                    upd.update({"ticket_link": _link(e), "source_url": _link(e)})
                if _poster(e) and old.get("image_url") != _poster(e):
                    upd["image_url"] = _poster(e)
                # corrections made here later (text, place) reach the published copy too
                if old.get("description_it") != e["description"]:
                    upd.update({"description_it": e["description"], "description_en": None, "description_de": None,
                                "description_fr": None, "description_es": None})
                for k_new, k_old in (("location_name", "location_name"), ("address_complete", "address_complete")):
                    if old.get(k_old) != e[k_new]:
                        upd[k_old] = e[k_new]
                if upd:
                    await db.events.update_one({"id": e["id"]}, {"$set": upd})
                continue
            end = datetime.fromisoformat(e["end"] or e["start"])
            if not e["end"] and e["start"][11:16] == "00:00":
                end += timedelta(days=1)  # time not given: still good for the whole day
            if end < now:
                continue
            # (the generic duplicate check also matched past or far-away events with similar titles;
            #  real duplicates are removed afterwards by _drop_manual_duplicates: same days, published only)
            await db.events.insert_one({
                "id": e["id"],
                "title_it": e["title"], "title_en": None, "title_de": None, "title_fr": None, "title_es": None,
                "description_it": e["description"], "description_en": None, "description_de": None, "description_fr": None, "description_es": None,
                "start_datetime": e["start"], "end_datetime": e["end"],
                "latitude": e["lat"], "longitude": e["lon"],
                "location_name": e["location_name"], "address_complete": e["address_complete"],
                "is_free": bool(e.get("is_free")),
                # the app stores price as a number; text prices ("offerta libera", "10 € con tessera") stay in the description
                "price": e["price"] if isinstance(e.get("price"), (int, float)) else None,
                "ticket_link": _link(e), "image_url": _poster(e),
                "mood_ids": e["moods"], "time_preset": None,
                "status": "approved", "source": "manual", "source_name": "Inserito dalla redazione LUMI",
                "source_url": _link(e), "created_by": None, "created_at": now.isoformat(),
            })
            added += 1
        except Exception as ex:
            log.warning(f"manual event {e.get('id')}: {ex}")
    if added:
        log.info(f"seed_manual_events: added {added}")
    # Dorgali: our card has the programme of the 19th, the Sardegna Turismo one (8-19 December) would be a double
    if await db.events.find_one({"id": "manual-shopping-sotto-le-stelle-dorgali-2026"}, {"_id": 0, "id": 1}):
        await db.events.update_one({"id": "6c539626-19df-4801-8a62-677761ee490a"}, {"$set": {"status": "rejected"}})
    # Ribisound: moved from the 20th to the 27th, the Turismo Sassari card still has the old date
    if await db.events.find_one({"id": "manual-ribisound-sassari-2026"}, {"_id": 0, "id": 1}):
        await db.events.update_one({"id": "e146cd61-e304-422d-a344-4c4d167a8128"}, {"$set": {"status": "rejected"}})
    await _drop_manual_duplicates(db)
    return added


def _words(t: str) -> set:
    import re
    stop = {"di", "del", "della", "dei", "il", "la", "le", "lo", "i", "gli", "e", "a", "con", "per", "in", "al", "da", "de", "the"}
    return {w for w in re.findall(r"[a-zàèéìòù0-9]+", (t or "").lower()) if len(w) > 2 and w not in stop}


# Words found in many titles: alone they don't make two events the same
_GENERIC = {"babbo", "natale", "natalizio", "natalizia", "natalizi", "christmas", "nadale", "concerto", "concerti", "festa", "feste",
            "festival", "mercatino", "mercatini", "villaggio", "presepe", "presepio", "vivente", "casa", "casetta", "bambini",
            "dicembre", "gennaio", "2026", "2027", "edizione", "live", "musica", "spettacolo", "laboratorio", "mostra",
            # two-word place names counted as two shared words
            "tempio", "pausania", "santa", "maria", "presepi", "rionali", "magico", "magica",
            "befana", "presentazione", "libro", "lettura", "letture"}


def _same_title(mine: set, theirs: set) -> bool:
    """At least 2 shared words, half of the shorter title, and one of them specific (a name, a place).
    "Villaggio di Babbo Natale a Tissi" is not "Anche Babbo Natale ha bisogno di un clic!"."""
    both = mine & theirs
    if len(both) < 2 or len(both) / min(len(mine), len(theirs)) < 0.5:
        return False
    return bool(both - _GENERIC) or mine == theirs


def _is_broken(d: dict) -> bool:
    """True when a stored event can't be shown (the app answers with an error): a required field is missing or wrong."""
    def when(v):
        if isinstance(v, datetime):
            return True
        try:
            return bool(datetime.fromisoformat(str(v).replace("Z", "+00:00")))
        except ValueError:
            return False

    def num(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool)

    def text(v):
        return v is None or isinstance(v, str)
    return not (
        isinstance(d.get("title_it"), str) and isinstance(d.get("location_name"), str)
        and isinstance(d.get("description_it", ""), str) and isinstance(d.get("address_complete", ""), str)
        and when(d.get("start_datetime")) and when(d.get("created_at"))
        and (d.get("end_datetime") is None or when(d["end_datetime"]))
        and num(d.get("latitude")) and num(d.get("longitude"))
        and (d.get("price") is None or num(d["price"]))
        and isinstance(d.get("is_free", True), bool)
        and isinstance(d.get("mood_ids", []), list) and all(isinstance(m, str) for m in d.get("mood_ids", []))
        and d.get("status", "pending") in ("pending", "approved", "rejected")
        and all(text(d.get(k)) for k in ("ticket_link", "image_url", "source_name", "source_url", "created_by", "time_preset")
                + tuple(f"{f}_{g}" for f in ("title", "description") for g in ("en", "de", "fr", "es"))))


# Times given only later: the published copy changes only if it still has the old one (Chiara's own edits stay)
_TIME_FIXES = {"manual-capodanno-nuoro-2027": ("2026-12-31T22:00:00+01:00", "2026-12-31T22:30:00+01:00"),
               "manual-natale-osilo-libro-2026": ("2026-12-18T00:00:00+01:00", "2026-12-18T18:30:00+01:00"),
               "manual-natale-chiaramonti-caccia-tesoro-2027": ("2027-01-04T00:00:00+01:00", "2027-01-04T15:00:00+01:00"),
               # Florinas: put off to the 27th because of the weather (Sardegna Live, 17/12/2026)
               "manual-dae-chentina-florinas-2026": ("2026-12-19T19:00:00+01:00", "2026-12-27T18:00:00+01:00"),
               "manual-a-sa-fiolinesa-florinas-2026": ("2026-12-19T17:30:00+01:00", "2026-12-27T18:00:00+01:00"),
               "manual-st-ceremony-of-carols-2026": ("2026-12-21T00:00:00+01:00", "2026-12-21T20:00:00+01:00"),
               "manual-tiromancino-stintino-2026": ("2026-12-28T22:00:00+01:00", "2026-12-28T21:00:00+01:00"),
               "manual-saboris-antigus-mandas-2026": ("2026-12-20T00:00:00+01:00", "2026-12-20T09:00:00+01:00"),
               "manual-st-natale-in-swing-2026": ("2026-12-23T00:00:00+01:00", "2026-12-23T20:30:00+01:00"),
               "manual-carbonia-gala-sport": ("2026-12-18T00:00:00+01:00", "2026-12-18T16:00:00+01:00"),
               "manual-st-gospel-arzachena-2026": ("2026-12-22T00:00:00+01:00", "2026-12-22T19:00:00+01:00"),
               "manual-fiera-libro-nuoro-2026": ("2026-12-17T00:00:00+01:00", "2026-12-17T10:30:00+01:00"),
               # Winner – The Big Jump (Alghero Turismo): the poster says 17:00
               "54c63492-0ba8-49da-9de7-19ed59ea58ce": ("2026-12-18T16:30:00+01:00", "2026-12-18T17:00:00+01:00"),
               "manual-lughe-istella-tour-loculi-2026": ("2026-12-20T00:00:00+01:00", "2026-12-20T18:00:00+01:00"),
               "manual-lughe-istella-tour-monti-2026": ("2026-12-23T00:00:00+01:00", "2026-12-23T18:30:00+01:00"),
               "manual-lughe-istella-tour-ollolai-2026": ("2027-01-06T00:00:00+01:00", "2027-01-06T19:00:00+01:00")}


# Imported events with a wrong end: id -> (wrong end starts with, right end)
_END_FIXES = {
    # Birralguer Winter Edition (Alghero Turismo): 18-20 December, the site's field says 19 January
    "43b76d30-d968-47f0-b9cb-0624e7fb7d5b": ("2027-01-1", "2026-12-20T23:59:00+01:00"),
    # La Meraviglia di Babbo Natale, Castelsardo: open on the 20th until 19:30
    "1a3ad638-7c79-4d6b-b33e-6472178fcee2": ("2026-12-(19T23|20T00):00", "2026-12-20T19:30:00+01:00"),
}


async def _fix_times(db):
    for eid, (wrong, right) in _END_FIXES.items():
        await db.events.update_one({"id": eid, "end_datetime": {"$regex": f"^{wrong}"}}, {"$set": {"end_datetime": right}})
    # Nuoro: ends given by the Festande su Nadale programme
    await db.events.update_one({"id": "manual-fiera-libro-nuoro-2026", "end_datetime": "2026-12-19T22:00:00+01:00"},
                               {"$set": {"end_datetime": "2026-12-19T20:30:00+01:00"}})
    await db.events.update_one({"id": "manual-capodanno-nuoro-2027", "end_datetime": None},
                               {"$set": {"end_datetime": "2027-01-01T02:05:00+01:00"}})
    # the Anglona PhotoContest award had been typed twice
    await db.events.delete_one({"id": "manual-anglona-photocontest-premiazione-2026", "source": "manual"})
    # "Natale e Capodanno in piazza a Castelsardo" (Sardegna Turismo) had been placed in Alghero on the map
    await db.events.update_one({"id": "2f431cfe-b5f1-49c6-a3a3-f5ab51e86f6f", "latitude": {"$lt": 40.7}},
                               {"$set": {"latitude": 40.914, "longitude": 8.713}})
    for eid, new in _CHANGES.items():
        names = {"link": "ticket_link", "title": "title_it", "start": "start_datetime", "end": "end_datetime", "lat": "latitude", "lon": "longitude", "is_free": "is_free"}
        await db.events.update_one({"id": eid, "start_datetime": _OLD_STARTS[eid]},
                                   {"$set": {names[k]: v for k, v in new.items() if k in names}})
    for eid, (old, new) in _TIME_FIXES.items():
        await db.events.update_one({"id": eid, "start_datetime": old}, {"$set": {"start_datetime": new}})
    # Osilo, 18 December: the book and the free entry became known after the card was online
    await db.events.update_one({"id": "manual-natale-osilo-libro-2026", "title_it": {"$regex": "^Le parole tra noi –"}},
                               {"$set": {"title_it": "Le parole tra noi: Albergo Savoia di Simone Azzu a Osilo", "is_free": True,
                                         "title_en": None, "title_de": None, "title_fr": None, "title_es": None}})


async def _remove_broken(db):
    """Delete the stored copies of poster events that can't be shown: the seeding then adds them again, complete.
    Events that Chiara rejected are complete, so they are left as they are."""
    ids = [e["id"] for e in MANUAL_EVENTS]
    for d in await db.events.find({"id": {"$in": ids}}, {"_id": 0}).to_list(1000):
        if _is_broken(d):
            log.warning(f"broken poster event rebuilt: {d['id']} fields={sorted(d)} status={d.get('status')!r}")
            await db.events.delete_one({"id": d["id"]})
            await db.manual_skipped.delete_one({"id": d["id"]})


async def _recheck_skipped(db):
    """Poster events skipped as duplicates: put back those whose "twin" is gone or is a different event,
    and take our poster and link off the event that got them by mistake."""
    by_id = {e["id"]: e for e in MANUAL_EVENTS}
    for d in await db.manual_skipped.find({"duplicate_of": {"$exists": True}}, {"_id": 0}).to_list(500):
        e = by_id.get(d.get("id"))
        if not e:
            continue
        o = await db.events.find_one({"id": d["duplicate_of"]}, {"_id": 0, "id": 1, "title_it": 1, "image_url": 1, "ticket_link": 1})
        if o and _same_title(_words(e["title"]), _words(o.get("title_it"))):
            continue
        if o:
            fix = {}
            if _poster(e) and o.get("image_url") == _poster(e):
                fix["image_url"] = None
            if _link(e) and o.get("ticket_link") == _link(e):
                fix["ticket_link"] = None
            if fix:
                await db.events.update_one({"id": o["id"]}, {"$set": fix})
        await db.manual_skipped.delete_one({"id": e["id"]})
        log.info(f"manual event put back: {e['id']}")


async def _drop_manual_duplicates(db):
    """A poster event typed by hand may also arrive from a site (e.g. Carbonia Turismo):
    keep the site's copy, remove the hand-made one and remember not to add it again."""
    removed = 0
    for e in MANUAL_EVENTS:
        try:
            day, last = e["start"][:10], (e["end"] or e["start"])[:10]
            others = await db.events.find(
                # same day, any place: imported events are sometimes geocoded to the wrong town
                {"source": {"$ne": "manual"}, "status": "approved", "start_datetime": {"$gte": day, "$lte": last + "\uffff"},
                 # ticket sites (BoxOffice, Orientare) are hidden in the main list: they don't replace a poster event
                 "source_name": {"$not": {"$regex": r"^(BoxOffice|Orientare)"}}},
                {"_id": 0, "id": 1, "title_it": 1, "image_url": 1, "ticket_link": 1}).to_list(200)
            mine = _words(e["title"])
            for o in others:
                theirs = _words(o.get("title_it"))
                if _same_title(mine, theirs):
                    # the site's copy wins, but gets our poster/link when it has none
                    give = {}
                    if not str(o.get("image_url") or "").startswith("http") and _poster(e):
                        give["image_url"] = _poster(e)
                    if not o.get("ticket_link") and _link(e):
                        give["ticket_link"] = _link(e)
                    if give:
                        await db.events.update_one({"id": o["id"]}, {"$set": give})
                    r = await db.events.delete_one({"id": e["id"], "source": "manual"})
                    await db.manual_skipped.update_one({"id": e["id"]}, {"$set": {"id": e["id"], "duplicate_of": o["id"]}}, upsert=True)
                    removed += r.deleted_count
                    break
        except Exception as ex:
            log.warning(f"manual dup check {e.get('id')}: {ex}")
    if removed:
        log.info(f"manual events: removed {removed} duplicates of site events")
