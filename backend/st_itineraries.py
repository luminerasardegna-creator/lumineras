"""Itineraries published by Sardegna Turismo (sardegnaturismo.it/it/itinerari), shown as links next to
the AI itinerary. Only title + link: the texts stay on their site. lat/lon = rough centre of the area
(None = spread over the island)."""
from typing import Optional

_BASE = "https://www.sardegnaturismo.it/it/itinerari/"

ST_ITINERARIES = [
    ("Le strade del torrone", "le-strade-del-torrone", 40.02, 9.17),
    ("Le ex cattedrali della Baronìa e della Barbagia", "le-ex-cattedrali-della-baronia-e-della-barbagia", 40.30, 9.35),
    ("Trekking tra antichi rifugi nel Supramonte di Oliena", "trekking-tra-antichi-rifugi-nel-supramonte-di-oliena", 40.27, 9.40),
    ("Sorseggiando Cannonau", "sorseggiando-cannonau", 40.10, 9.40),
    ("Menhir, misteri rivolti al cielo della Sardegna", "menhir-misteri-rivolti-al-cielo-della-sardegna", 39.85, 9.05),
    ("Lo zafferano, oro rosso di Sardegna", "lo-zafferano-oro-rosso-di-sardegna", 39.55, 8.79),
    ("Preziose architetture romaniche dell'Oristanese", "preziose-architetture-romaniche-delloristanese", 39.95, 8.65),
    ("Le regge della protostoria sarda", "le-regge-della-protostoria-sarda", 39.70, 8.99),
    ("La strada della Malvasia di Bosa", "la-strada-della-malvasia-di-bosa", 40.30, 8.50),
    ("Le tombe di Giganti tra leggenda e realtà", "le-tombe-di-giganti-tra-leggenda-e-realta", None, None),
    ("La Nuoro di Salvatore Satta", "la-nuoro-di-salvatore-satta", 40.32, 9.33),
    ("Monumenti e paesaggi ai piedi della Giara", "monumenti-e-paesaggi-ai-piedi-della-giara", 39.73, 8.93),
    ("Percorsi d'arte pittorica a Cagliari", "percorsi-darte-pittorica-cagliari", 39.22, 9.12),
    ("Forme neoclassiche nel cuore di Oristano", "forme-neoclassiche-nel-cuore-di-oristano", 39.90, 8.59),
    ("Il neoclassicismo sassarese tra musica e preghiera", "il-neoclassicismo-sassarese-tra-musica-e-preghiera", 40.73, 8.56),
    ("La Sardegna di Gramsci: i luoghi della gioventù", "la-sardegna-di-gramsci-i-luoghi-della-gioventu", 40.12, 8.84),
    ("Percorsi deleddiani a Nuoro", "percorsi-deleddiani-nuoro", 40.32, 9.33),
    ("Memorie di antichi mercanti", "memorie-di-antichi-mercanti", None, None),
    ("Miniere abbandonate e villaggi fantasma", "miniere-abbandonate-e-villaggi-fantasma", 39.31, 8.53),
    ("Tra laghi e nuraghi", "tra-laghi-e-nuraghi", None, None),
    ("Domus de Janas, dimore per l'eternità", "domus-de-janas-dimore-leternita", None, None),
    ("Dove la luna si riflette sulle sacre acque", "dove-la-luna-si-riflette-sulle-sacre-acque", None, None),
    ("Costantino Nivola, un ponte tra Barbagia e America", "costantino-nivola-un-ponte-tra-barbagia-e-america", 40.25, 9.18),
    ("Da Orune a Galtellì con Grazia Deledda", "da-orune-galtelli-con-grazia-deledda", 40.38, 9.45),
    ("Forme e colori nel romanico settentrionale", "forme-e-colori-nel-romanico-settentrionale", 40.65, 8.75),
    ("Birdwatching nel regno dei fenicotteri rosa", "birdwatching-nel-regno-dei-fenicotteri-rosa", 39.23, 9.15),
    ("Immersioni alla scoperta di antichi relitti", "immersioni-alla-scoperta-di-antichi-relitti", None, None),
    ("Carasau, il pane dei pastori", "carasau-il-pane-dei-pastori", 40.15, 9.20),
    ("Fra codici antichi e preziosi affreschi", "fra-codici-antichi-e-preziosi-affreschi", None, None),
    ("Meraviglie scolpite dalla natura nel sottosuolo iglesiente", "meraviglie-scolpite-dalla-natura-nel-sottosuolo-iglesiente", 39.31, 8.53),
    ("Architettura ispanica a Cagliari", "architettura-ispanica-cagliari", 39.22, 9.12),
    ("La Gallura del mare", "la-gallura-del-mare", 41.05, 9.40),
    ("I culurgiones pieni di gusto", "i-culurgiones-pieni-di-gusto", 39.90, 9.60),
    ("I Parchi del nord ovest", "i-parchi-del-nord-ovest", 40.65, 8.25),
    ("Tra gli ulivi secolari del Coros", "tra-gli-ulivi-secolari-del-coros", 40.60, 8.60),
    ("Giardini storici della Sardegna", "giardini-storici-della-sardegna", None, None),
    ("La via de sa panada", "la-de-sa-panada", None, None),
    ("A guardia di luoghi incantevoli", "guardia-di-luoghi-incantevoli", None, None),
    ("Torri con vista sul mare aperto", "torri-con-vista-sul-mare-aperto", None, None),
    ("Sulcis-Iglesiente, tra torri e miniere", "sulcis-iglesiente-tra-torri-e-miniere", 39.20, 8.45),
    ("Il fascino misterioso della Nurra", "il-fascino-misterioso-della-nurra", 40.75, 8.30),
    ("Lungo la via di angeli, martiri e pirati", "lungo-la-di-angeli-martiri-e-pirati", None, None),
    ("Dai graniti della Gallura alle torri della Baronìa", "dai-graniti-della-gallura-alle-torri-della-baronia", 40.75, 9.60),
    ("A casa di Maria Lai, Nivola e Sciola", "casa-di-maria-lai-nivola-e-sciola", None, None),
    ("Tre giorni nei mari del sud", "tre-giorni-nei-mari-del-sud", 38.95, 8.80),
    ("L'Ogliastra a piedi, di torre in torre", "logliastra-piedi-di-torre-torre", 39.90, 9.65),
]


def st_itineraries_near(lat: Optional[float], lon: Optional[float], n: int = 3, max_km: float = 70) -> list:
    """The Sardegna Turismo itineraries closest to a point (island-wide ones fill the gaps)."""
    from core import haversine_km
    items = [{"title": t, "url": _BASE + slug, "lat": la, "lon": lo} for t, slug, la, lo in ST_ITINERARIES]
    near = []
    if lat is not None and lon is not None:
        for it in items:
            if it["lat"] is not None:
                d = haversine_km(lat, lon, it["lat"], it["lon"])
                if d <= max_km:
                    near.append((d, it))
        near.sort(key=lambda x: x[0])
    out = [it for _, it in near[:n]]
    if len(out) < n:
        import random
        rest = [it for it in items if it["lat"] is None]
        random.shuffle(rest)
        out += rest[: n - len(out)]
    return [{"title": it["title"], "url": it["url"]} for it in out]
