"""Themed routes for the Itinerari page: each theme gathers Sardegna Turismo itineraries, the places of
st_places.py and links to Sardegna Cultura (the Region's culture portal). Only titles, links and our own
short notes: texts and photos stay on their sites."""
from st_itineraries import ST_ITINERARIES, _BASE
from st_places import ST_PLACES

_SC = "https://www.sardegnacultura.it/"
_ST = "https://www.sardegnaturismo.it/it/"

# theme -> slugs of the Sardegna Turismo itineraries (one can be in more than one theme)
ROUTES = {
    "wild": ["trekking-tra-antichi-rifugi-nel-supramonte-di-oliena", "logliastra-piedi-di-torre-torre", "i-parchi-del-nord-ovest",
             "meraviglie-scolpite-dalla-natura-nel-sottosuolo-iglesiente", "birdwatching-nel-regno-dei-fenicotteri-rosa",
             "immersioni-alla-scoperta-di-antichi-relitti", "il-fascino-misterioso-della-nurra", "monumenti-e-paesaggi-ai-piedi-della-giara"],
    "letterari": ["percorsi-deleddiani-nuoro", "da-orune-galtelli-con-grazia-deledda", "la-nuoro-di-salvatore-satta",
                  "la-sardegna-di-gramsci-i-luoghi-della-gioventu"],
    "storia": ["le-regge-della-protostoria-sarda", "domus-de-janas-dimore-leternita", "le-tombe-di-giganti-tra-leggenda-e-realta",
               "dove-la-luna-si-riflette-sulle-sacre-acque", "menhir-misteri-rivolti-al-cielo-della-sardegna", "tra-laghi-e-nuraghi",
               "memorie-di-antichi-mercanti", "lungo-la-di-angeli-martiri-e-pirati", "miniere-abbandonate-e-villaggi-fantasma",
               "sulcis-iglesiente-tra-torri-e-miniere", "monumenti-e-paesaggi-ai-piedi-della-giara"],
    "arte": ["casa-di-maria-lai-nivola-e-sciola", "costantino-nivola-un-ponte-tra-barbagia-e-america", "percorsi-darte-pittorica-cagliari",
             "architettura-ispanica-cagliari", "forme-e-colori-nel-romanico-settentrionale", "preziose-architetture-romaniche-delloristanese",
             "fra-codici-antichi-e-preziosi-affreschi", "le-ex-cattedrali-della-baronia-e-della-barbagia",
             "forme-neoclassiche-nel-cuore-di-oristano", "il-neoclassicismo-sassarese-tra-musica-e-preghiera", "giardini-storici-della-sardegna"],
    "sapori": ["sorseggiando-cannonau", "la-strada-della-malvasia-di-bosa", "le-strade-del-torrone", "carasau-il-pane-dei-pastori",
               "i-culurgiones-pieni-di-gusto", "la-de-sa-panada", "lo-zafferano-oro-rosso-di-sardegna", "tra-gli-ulivi-secolari-del-coros"],
    "mare": ["la-gallura-del-mare", "tre-giorni-nei-mari-del-sud", "torri-con-vista-sul-mare-aperto", "guardia-di-luoghi-incantevoli",
             "dai-graniti-della-gallura-alle-torri-della-baronia", "logliastra-piedi-di-torre-torre", "immersioni-alla-scoperta-di-antichi-relitti"],
}

# theme -> words used in the "themes" field of the places
PLACE_WORDS = {
    "wild": {"natura", "trekking", "panorami", "montagna"}, "letterari": {"libri"},
    "storia": {"archeologia", "storia", "miniere"}, "arte": {"arte", "musei"},
    "sapori": {"sapori", "vino"}, "mare": {"mare"},
}

# theme -> pages to read more
LINKS = {
    "wild": [("Parchi e giardini", _SC + "categoria/luoghi/paesaggio/parchi-e-giardini")],
    "letterari": [("Pagine di Sardegna: i luoghi dei romanzi", _ST + "pagine-di-sardegna"),
                  ("I festival letterari", _ST + "la-sardegna-sorprendente-dei-festival-letterari"),
                  ("Viaggiatori dell'Ottocento", _SC + "categoria/arti/letteratura/viaggiatori-dell-ottocento"),
                  ("Viaggiatori del Novecento", _SC + "categoria/arti/letteratura/postunitaria-letteratura/viaggiatori-del-novecento"),
                  ("Scrittori contemporanei", _SC + "categoria/arti/letteratura/contemporanea-letteratura/scrittori-contemporanei")],
    "storia": [("Le Domus de Janas", _SC + "articolo/le-domus-de-janas"), ("La civiltà nuragica", _SC + "categoria/storia/nuragico"),
               ("Siti archeologici", _SC + "categoria/luoghi/siti-archeologici"),
               ("Archeologia industriale", _SC + "categoria/luoghi/archeologia-industriale"), ("Storia della Sardegna", _SC + "categoria/storia")],
    "arte": [("Monumenti architettonici", _SC + "categoria/luoghi/monumenti-architettonici"), ("Musei", _SC + "categoria/luoghi/musei"),
             ("Artigianato", _SC + "categoria/tradizioni/artigianato")],
    "sapori": [("Vino", _SC + "categoria/tradizioni/gastronomia/vino"), ("Pani", _SC + "categoria/tradizioni/gastronomia/pani"),
               ("Dolci", _SC + "categoria/tradizioni/gastronomia/dolci"), ("Formaggio", _SC + "categoria/tradizioni/gastronomia/formaggio")],
    "mare": [],
}


def _source(url: str) -> str:
    return "Sardegna Cultura" if url.startswith(_SC) else "Sardegna Turismo"


def percorsi() -> list:
    title = {slug: name for name, slug, _, _ in ST_ITINERARIES}
    out = []
    for theme, slugs in ROUTES.items():
        words = PLACE_WORDS[theme]
        places = [p for p in ST_PLACES if words & {w.strip() for w in p["themes"].split(",")}]
        if theme == "letterari":
            places.sort(key=lambda p: not p["source_url"].endswith("pagine-di-sardegna"))  # the writers' towns first
        out.append({
            "id": theme,
            "routes": [{"title": title[s], "url": _BASE + s} for s in slugs],
            "places": [{k: p[k] for k in ("id", "name", "city", "description", "source_name", "source_url")} for p in places],
            "links": [{"title": t, "url": u, "source": _source(u)} for t, u in LINKS[theme]],
        })
    return out
