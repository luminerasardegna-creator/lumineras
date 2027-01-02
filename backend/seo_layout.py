"""Words, addresses and page frame of the public pages of luminerasardegna.it (no database here).

Used by seo.py (event pages, written by this server) and by sito/genera.py (fixed pages of the site)."""
import json
import re
import unicodedata
from html import escape
from pathlib import Path

from seo_zones import ZONE_TEXT, ZONES, zone_part

SITE = "https://luminerasardegna.it"
APP = "https://lumi.luminerasardegna.it"
INSTAGRAM = "https://www.instagram.com/luminerasardegna/"
EMAIL = "luminerasardegna@gmail.com"
LANGS = ["it", "en", "de", "fr", "es"]
NAMES = {"it": "Italiano", "en": "English", "de": "Deutsch", "fr": "Français", "es": "Español"}
LOCALES = {"it": "it_IT", "en": "en_GB", "de": "de_DE", "fr": "fr_FR", "es": "es_ES"}

MONTHS = {
    "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(),
    "en": "January February March April May June July August September October November December".split(),
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(),
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
}
DAYS = {
    "it": "lunedì martedì mercoledì giovedì venerdì sabato domenica".split(),
    "en": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(),
    "de": "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag".split(),
    "fr": "lundi mardi mercredi jeudi vendredi samedi dimanche".split(),
    "es": "lunes martes miércoles jueves viernes sábado domingo".split(),
}


def slugify(text: str) -> str:
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def day_text(d, lang: str, year: bool = False, weekday: bool = True) -> str:
    m = MONTHS[lang][d.month - 1]
    core = {"de": f"{d.day}. {m}", "es": f"{d.day} de {m}"}.get(lang, f"{d.day} {m}")
    if year:
        core += f" de {d.year}" if lang == "es" else f" {d.year}"
    return f"{DAYS[lang][d.weekday()]}{',' if lang == 'de' else ''} {core}" if weekday else core


# --------------------- addresses ---------------------

LIST = {"it": "eventi", "en": "events", "de": "veranstaltungen", "fr": "evenements", "es": "eventos"}
ONE = {"it": "evento", "en": "event", "de": "veranstaltung", "fr": "evenement", "es": "evento"}
WHEN = {
    "today": {"it": "oggi", "en": "today", "de": "heute", "fr": "aujourd-hui", "es": "hoy"},
    "weekend": {"it": "weekend", "en": "weekend", "de": "wochenende", "fr": "week-end", "es": "fin-de-semana"},
}
THEMES = {
    "tradition": {"it": "sagre-e-tradizioni", "en": "festivals-and-traditions", "de": "feste-und-traditionen", "fr": "fetes-et-traditions", "es": "fiestas-y-tradiciones"},
    "culture": {"it": "mostre-e-cultura", "en": "exhibitions-and-culture", "de": "ausstellungen-und-kultur", "fr": "expositions-et-culture", "es": "exposiciones-y-cultura"},
    "nightlife": {"it": "serate-e-concerti", "en": "nightlife-and-concerts", "de": "nachtleben-und-konzerte", "fr": "soirees-et-concerts", "es": "noches-y-conciertos"},
    "food": {"it": "cibo-e-vino", "en": "food-and-wine", "de": "essen-und-wein", "fr": "gastronomie-et-vin", "es": "comida-y-vino"},
    "kids": {"it": "bambini-e-famiglie", "en": "kids-and-families", "de": "kinder-und-familien", "fr": "enfants-et-familles", "es": "ninos-y-familias"},
    "wild": {"it": "sport-ed-escursioni", "en": "sport-and-hikes", "de": "sport-und-wanderungen", "fr": "sport-et-randonnees", "es": "deporte-y-excursiones"},
}
# The addresses people type, chosen by the owner (1/1/2027): Italian lists with a short address of their own. The old ones lead here (sito/genera.py)
FLAT = {"weekend": "eventi-weekend-sardegna", "provincia-sassari": "eventi-sassari", "sud-sardegna": "eventi-cagliari", "provincia-gallura": "eventi-olbia-gallura",
        "nuoro-barbagia-ogliastra": "eventi-nuoro-ogliastra", "provincia-oristano": "eventi-oristano", "sagre-e-tradizioni": "sagre-feste-sardegna",
        "serate-e-concerti": "concerti-sardegna", "mostre-e-cultura": "mostre-cultura-sardegna"}
FIXED = {
    "how": {"it": "come-funziona", "en": "how-it-works", "de": "so-funktioniert-es", "fr": "comment-ca-marche", "es": "como-funciona"},
    "about": {"it": "chi-siamo", "en": "about", "de": "ueber-uns", "fr": "a-propos", "es": "quienes-somos"},
    "feasts": {"it": "feste-in-sardegna", "en": "sardinia-festivals", "de": "feste-auf-sardinien", "fr": "fetes-en-sardaigne", "es": "fiestas-en-cerdena"},
    "publish": {"it": "segnala-evento", "en": "publish-event", "de": "veranstaltung-eintragen", "fr": "publier-un-evenement", "es": "publicar-evento"},
    "articles": {"it": "articoli", "en": "articles", "de": "artikel", "fr": "articles", "es": "articulos"},
}


def root(lang: str) -> str:
    return "" if lang == "it" else f"/{lang}"


def home(lang: str) -> str:
    return "/" if lang == "it" else f"/{lang}/"


def list_path(lang: str, part: str = "") -> str:
    if lang == "it" and part in FLAT:
        return "/" + FLAT[part]
    return f"{root(lang)}/{LIST[lang]}" + (f"/{part}" if part else "")


def event_path(lang: str, title: str, eid: str) -> str:
    return f"{root(lang)}/{ONE[lang]}/{slugify(title)[:70].strip('-') or 'lumi'}/{eid}"


def cover_path(lang: str, eid: str, kind: str, version: str) -> str:
    """Picture to share an event: kind is one of event_covers.FORMATS."""
    return f"/copertine/{lang}/{eid}/{kind}.jpg?v={version}"


def fixed_path(lang: str, page: str) -> str:
    return f"{root(lang)}/{FIXED[page][lang]}"


# --------------------- words ---------------------

T = {
    "it": {
        "tomorrow": "Domani", "others": "Mostra altri {n}", "jump": "Da vedere subito", "th_wild": "Sport, escursioni e natura in Sardegna", "s_wild": "Sport ed escursioni", "copied_code": "Codice copiato", "zones": "Zone", "kinds": "Categorie", "submit": "Segnala un evento",
        "events": "Eventi", "today": "Oggi", "weekend": "Weekend", "feasts": "Feste dell’anno", "articles": "Articoli", "about": "Chi siamo", "publish": "Pubblica un evento",
        "open": "Apri Lumi WebApp", "home": "Lumi", "menu": "Menu principale", "language": "Lingua", "what": "Cosa", "how": "Come funziona Lumi", "rules": "Regole", "read": "Da leggere", "skip": "Vai al contenuto",
        "in_sardinia": "in Sardegna", "island": "Sardegna", "at": "a {x}", "in_area": "in {x}",
        "h_all": "Eventi in Sardegna", "h_today": "Eventi in Sardegna oggi, {d}", "h_weekend": "Eventi in Sardegna nel weekend, {d}",
        "h_month": "Eventi in Sardegna a {x}", "h_place": "Eventi a {x}", "h_area": "Eventi in {x}",
        "t_today": "Eventi in Sardegna oggi", "t_weekend": "Eventi in Sardegna questo weekend",
        "th_tradition": "Sagre, feste e tradizioni in Sardegna", "th_culture": "Mostre, musei e cultura in Sardegna", "th_nightlife": "Serate, concerti e musica in Sardegna",
        "th_food": "Eventi di cibo e vino in Sardegna", "th_kids": "Eventi per bambini e famiglie in Sardegna",
        "s_tradition": "Sagre e tradizioni", "s_culture": "Mostre e cultura", "s_nightlife": "Serate e concerti", "s_food": "Cibo e vino", "s_kids": "Bambini e famiglie",
        "n1": "1 evento", "n": "{n} eventi", "summary": "{n} in programma, con data, luogo e fonte.", "next": "Il primo in arrivo è «{t}», {d}{p}.",
        "none": "Per ora non c’è nessun evento in programma qui. Guarda tutta l’isola oppure segnalane uno: è gratis.",
        "ongoing": "In corso", "until": "fino al {d}", "from_to": "dal {a} al {b}", "updated": "Aggiornato il {d}",
        "where": "Dove", "when": "Quando", "price": "Prezzo", "source": "Fonte", "by_lumi": "redazione di Lumi", "in_app": "Apri nell’app", "official": "Vai alla fonte", "map": "Vedi sulla mappa",
        "check": "Orari e programmi possono cambiare: prima di partire controlla la fonte.", "over": "Questo evento è finito.", "more_place": "Altri eventi a {x}", "more_days": "Negli stessi giorni in Sardegna",
        "by_place": "Per paese", "by_area": "Per zona", "by_theme": "Per genere", "by_month": "Per mese", "all": "Tutti gli eventi", "gone": "Questa pagina non c’è", "gone_text": "L’evento o il luogo che cerchi non è su Lumi. Riparti da tutti gli eventi.",
        "foot": "Lumi è la mappa degli eventi in Sardegna. Gratis, in cinque lingue, tutto l’anno.", "more": "Leggi tutto alla fonte", "limit": "Qui trovi i primi {n}. Tutti gli altri sono nell’app.",
        "share": "Condividi", "copy": "Copia il link", "copied": "Link copiato", "spread": "Fai girare la voce",
        "share_how": "Manda il link a chi verrebbe con te, oppure tocca una copertina e scegli dove pubblicarla: il link si copia da solo. Nelle storie di Instagram aggiungi l’adesivo Link e incollalo lì.",
        "cover_post": "Per un post", "cover_story": "Per una storia", "paste": "Link copiato. Nella storia aggiungi l’adesivo Link e incollalo.",
        "d_list": "{h}: {n} con date, luoghi e fonti. Sagre, serate, concerti e mostre su Lumi, la mappa gratuita degli eventi dell’isola.",
    },
    "en": {
        "tomorrow": "Tomorrow", "others": "Show {n} more", "jump": "Jump to", "th_wild": "Sport, hikes and nature in Sardinia", "s_wild": "Sport and hikes", "copied_code": "Code copied", "zones": "Areas", "kinds": "Categories", "submit": "Submit an event",
        "events": "Events", "today": "Today", "weekend": "Weekend", "feasts": "Festivals of the year", "articles": "Articles", "about": "About", "publish": "Publish an event",
        "open": "Open Lumi WebApp", "home": "Lumi", "menu": "Main menu", "language": "Language", "what": "What", "how": "How Lumi works", "rules": "Rules", "read": "To read", "skip": "Skip to content",
        "in_sardinia": "in Sardinia", "island": "Sardinia", "at": "in {x}", "in_area": "in {x}",
        "h_all": "Events in Sardinia", "h_today": "Events in Sardinia today, {d}", "h_weekend": "Events in Sardinia this weekend, {d}",
        "h_month": "Events in Sardinia in {x}", "h_place": "Events in {x}, Sardinia", "h_area": "Events in {x}, Sardinia",
        "t_today": "Events in Sardinia today", "t_weekend": "Events in Sardinia this weekend",
        "th_tradition": "Village festivals and traditions in Sardinia", "th_culture": "Exhibitions, museums and culture in Sardinia", "th_nightlife": "Nightlife, concerts and music in Sardinia",
        "th_food": "Food and wine events in Sardinia", "th_kids": "Events for kids and families in Sardinia",
        "s_tradition": "Festivals and traditions", "s_culture": "Exhibitions and culture", "s_nightlife": "Nightlife and concerts", "s_food": "Food and wine", "s_kids": "Kids and families",
        "n1": "1 event", "n": "{n} events", "summary": "{n} coming up, with date, place and source.", "next": "Next up is “{t}”, {d}{p}.",
        "none": "Nothing is scheduled here at the moment. Browse the whole island, or tell us about an event: it’s free.",
        "ongoing": "On now", "until": "until {d}", "from_to": "from {a} to {b}", "updated": "Updated on {d}",
        "where": "Where", "when": "When", "price": "Price", "source": "Source", "by_lumi": "the Lumi team", "in_app": "Open in the app", "official": "Go to the source", "map": "See on the map",
        "check": "Times and programmes can change: check the source before you set off.", "over": "This event is over.", "more_place": "More events in {x}", "more_days": "Around the same days in Sardinia",
        "by_place": "By town", "by_area": "By area", "by_theme": "By type", "by_month": "By month", "all": "All events", "gone": "This page isn’t here", "gone_text": "The event or place you’re looking for isn’t on Lumi. Start again from all events.",
        "foot": "Lumi is the map of events in Sardinia. Free, in five languages, all year round.", "more": "Read more at the source", "limit": "These are the first {n}. All the others are in the app.",
        "share": "Share", "copy": "Copy the link", "copied": "Link copied", "spread": "Spread the word",
        "share_how": "Send the link to someone who’d come with you, or tap a cover and choose where to post it: the link is copied for you. In an Instagram story, add the Link sticker and paste it there.",
        "cover_post": "For a post", "cover_story": "For a story", "paste": "Link copied. In your story, add the Link sticker and paste it.",
        "d_list": "{h}: {n} with dates, places and sources. Village festivals, concerts, nights out and exhibitions on Lumi, the island’s free event map.",
    },
    "de": {
        "tomorrow": "Morgen", "others": "{n} weitere anzeigen", "jump": "Direkt zu", "th_wild": "Sport, Wanderungen und Natur auf Sardinien", "s_wild": "Sport und Wanderungen", "copied_code": "Code kopiert", "zones": "Gebiete", "kinds": "Kategorien", "submit": "Veranstaltung melden",
        "events": "Veranstaltungen", "today": "Heute", "weekend": "Wochenende", "feasts": "Feste im Jahr", "articles": "Artikel", "about": "Über uns", "publish": "Veranstaltung eintragen",
        "open": "Lumi WebApp öffnen", "home": "Lumi", "menu": "Hauptmenü", "language": "Sprache", "what": "Was", "how": "So funktioniert Lumi", "rules": "Regeln", "read": "Zum Lesen", "skip": "Zum Inhalt",
        "in_sardinia": "auf Sardinien", "island": "Sardinien", "at": "in {x}", "in_area": "in {x}",
        "h_all": "Veranstaltungen auf Sardinien", "h_today": "Veranstaltungen auf Sardinien heute, {d}", "h_weekend": "Veranstaltungen auf Sardinien am Wochenende, {d}",
        "h_month": "Veranstaltungen auf Sardinien im {x}", "h_place": "Veranstaltungen in {x}, Sardinien", "h_area": "Veranstaltungen in {x}, Sardinien",
        "t_today": "Veranstaltungen auf Sardinien heute", "t_weekend": "Veranstaltungen auf Sardinien am Wochenende",
        "th_tradition": "Dorffeste und Traditionen auf Sardinien", "th_culture": "Ausstellungen, Museen und Kultur auf Sardinien", "th_nightlife": "Nachtleben, Konzerte und Musik auf Sardinien",
        "th_food": "Veranstaltungen rund um Essen und Wein auf Sardinien", "th_kids": "Veranstaltungen für Kinder und Familien auf Sardinien",
        "s_tradition": "Feste und Traditionen", "s_culture": "Ausstellungen und Kultur", "s_nightlife": "Nachtleben und Konzerte", "s_food": "Essen und Wein", "s_kids": "Kinder und Familien",
        "n1": "1 Veranstaltung", "n": "{n} Veranstaltungen", "summary": "{n} im Programm, mit Datum, Ort und Quelle.", "next": "Als Nächstes: „{t}“, {d}{p}.",
        "none": "Zurzeit ist hier nichts geplant. Sieh dir die ganze Insel an oder melde eine Veranstaltung: Das ist kostenlos.",
        "ongoing": "Läuft gerade", "until": "bis {d}", "from_to": "{a} bis {b}", "updated": "Aktualisiert am {d}",
        "where": "Wo", "when": "Wann", "price": "Preis", "source": "Quelle", "by_lumi": "Lumi-Redaktion", "in_app": "In der App öffnen", "official": "Zur Quelle", "map": "Auf der Karte ansehen",
        "check": "Zeiten und Programme können sich ändern: Prüfe vor der Fahrt die Quelle.", "over": "Diese Veranstaltung ist vorbei.", "more_place": "Weitere Veranstaltungen in {x}", "more_days": "An denselben Tagen auf Sardinien",
        "by_place": "Nach Ort", "by_area": "Nach Gebiet", "by_theme": "Nach Art", "by_month": "Nach Monat", "all": "Alle Veranstaltungen", "gone": "Diese Seite gibt es nicht", "gone_text": "Die gesuchte Veranstaltung oder der Ort ist nicht auf Lumi. Hier geht es zu allen Veranstaltungen.",
        "foot": "Lumi ist die Karte der Veranstaltungen auf Sardinien. Kostenlos, in fünf Sprachen, das ganze Jahr.", "more": "Mehr dazu an der Quelle", "limit": "Das sind die ersten {n}. Alle anderen findest du in der App.",
        "share": "Teilen", "copy": "Link kopieren", "copied": "Link kopiert", "spread": "Weitersagen",
        "share_how": "Schick den Link an jemanden, der mitkommen würde, oder tippe auf ein Titelbild und wähle, wo du es teilst: Der Link wird automatisch kopiert. In einer Instagram-Story fügst du den Link-Sticker hinzu und setzt ihn dort ein.",
        "cover_post": "Für einen Beitrag", "cover_story": "Für eine Story", "paste": "Link kopiert. Füge in der Story den Link-Sticker hinzu und setze ihn ein.",
        "d_list": "{h}: {n} mit Datum, Ort und Quelle. Dorffeste, Konzerte, Abende und Ausstellungen auf Lumi, der kostenlosen Veranstaltungskarte der Insel.",
    },
    "fr": {
        "tomorrow": "Demain", "others": "Afficher {n} de plus", "jump": "Aller à", "th_wild": "Sport, randonnées et nature en Sardaigne", "s_wild": "Sport et randonnées", "copied_code": "Code copié", "zones": "Zones", "kinds": "Catégories", "submit": "Signaler un événement",
        "events": "Événements", "today": "Aujourd’hui", "weekend": "Week-end", "feasts": "Fêtes de l’année", "articles": "Articles", "about": "Qui sommes-nous", "publish": "Publier un événement",
        "open": "Ouvrir Lumi WebApp", "home": "Lumi", "menu": "Menu principal", "language": "Langue", "what": "Quoi", "how": "Comment marche Lumi", "rules": "Règles", "read": "À lire", "skip": "Aller au contenu",
        "in_sardinia": "en Sardaigne", "island": "Sardaigne", "at": "à {x}", "in_area": "– {x}",
        "h_all": "Événements en Sardaigne", "h_today": "Événements en Sardaigne aujourd’hui, {d}", "h_weekend": "Événements en Sardaigne ce week-end, {d}",
        "h_month": "Événements en Sardaigne en {x}", "h_place": "Événements à {x}, Sardaigne", "h_area": "Événements en Sardaigne : {x}",
        "t_today": "Événements en Sardaigne aujourd’hui", "t_weekend": "Événements en Sardaigne ce week-end",
        "th_tradition": "Fêtes de village et traditions en Sardaigne", "th_culture": "Expositions, musées et culture en Sardaigne", "th_nightlife": "Soirées, concerts et musique en Sardaigne",
        "th_food": "Événements autour de la cuisine et du vin en Sardaigne", "th_kids": "Événements pour enfants et familles en Sardaigne",
        "s_tradition": "Fêtes et traditions", "s_culture": "Expositions et culture", "s_nightlife": "Soirées et concerts", "s_food": "Cuisine et vin", "s_kids": "Enfants et familles",
        "n1": "1 événement", "n": "{n} événements", "summary": "{n} au programme, avec date, lieu et source.", "next": "Le prochain : « {t} », {d}{p}.",
        "none": "Rien n’est prévu ici pour l’instant. Parcourez toute l’île ou signalez un événement : c’est gratuit.",
        "ongoing": "En ce moment", "until": "jusqu’au {d}", "from_to": "du {a} au {b}", "updated": "Mis à jour le {d}",
        "where": "Où", "when": "Quand", "price": "Prix", "source": "Source", "by_lumi": "rédaction de Lumi", "in_app": "Ouvrir dans l’appli", "official": "Voir la source", "map": "Voir sur la carte",
        "check": "Les horaires et les programmes peuvent changer : vérifiez la source avant de partir.", "over": "Cet événement est terminé.", "more_place": "Autres événements à {x}", "more_days": "Aux mêmes dates en Sardaigne",
        "by_place": "Par commune", "by_area": "Par zone", "by_theme": "Par genre", "by_month": "Par mois", "all": "Tous les événements", "gone": "Cette page n’existe pas", "gone_text": "L’événement ou le lieu que vous cherchez n’est pas sur Lumi. Repartez de tous les événements.",
        "foot": "Lumi est la carte des événements en Sardaigne. Gratuite, en cinq langues, toute l’année.", "more": "Lire la suite à la source", "limit": "Voici les {n} premiers. Tous les autres sont dans l’appli.",
        "share": "Partager", "copy": "Copier le lien", "copied": "Lien copié", "spread": "Faites passer le mot",
        "share_how": "Envoyez le lien à quelqu’un qui viendrait avec vous, ou touchez une couverture et choisissez où la publier : le lien est copié automatiquement. Dans une story Instagram, ajoutez l’autocollant Lien et collez-le.",
        "cover_post": "Pour une publication", "cover_story": "Pour une story", "paste": "Lien copié. Dans la story, ajoutez l’autocollant Lien et collez-le.",
        "d_list": "{h} : {n} avec dates, lieux et sources. Fêtes de village, concerts, soirées et expositions sur Lumi, la carte gratuite des événements de l’île.",
    },
    "es": {
        "tomorrow": "Mañana", "others": "Mostrar {n} más", "jump": "Ir a", "th_wild": "Deporte, excursiones y naturaleza en Cerdeña", "s_wild": "Deporte y excursiones", "copied_code": "Código copiado", "zones": "Zonas", "kinds": "Categorías", "submit": "Comunica un evento",
        "events": "Eventos", "today": "Hoy", "weekend": "Fin de semana", "feasts": "Fiestas del año", "articles": "Artículos", "about": "Quiénes somos", "publish": "Publica un evento",
        "open": "Abrir Lumi WebApp", "home": "Lumi", "menu": "Menú principal", "language": "Idioma", "what": "Qué", "how": "Cómo funciona Lumi", "rules": "Normas", "read": "Para leer", "skip": "Ir al contenido",
        "in_sardinia": "en Cerdeña", "island": "Cerdeña", "at": "en {x}", "in_area": "en {x}",
        "h_all": "Eventos en Cerdeña", "h_today": "Eventos en Cerdeña hoy, {d}", "h_weekend": "Eventos en Cerdeña este fin de semana, {d}",
        "h_month": "Eventos en Cerdeña en {x}", "h_place": "Eventos en {x}, Cerdeña", "h_area": "Eventos en {x}, Cerdeña",
        "t_today": "Eventos en Cerdeña hoy", "t_weekend": "Eventos en Cerdeña este fin de semana",
        "th_tradition": "Fiestas populares y tradiciones en Cerdeña", "th_culture": "Exposiciones, museos y cultura en Cerdeña", "th_nightlife": "Noches, conciertos y música en Cerdeña",
        "th_food": "Eventos de comida y vino en Cerdeña", "th_kids": "Eventos para niños y familias en Cerdeña",
        "s_tradition": "Fiestas y tradiciones", "s_culture": "Exposiciones y cultura", "s_nightlife": "Noches y conciertos", "s_food": "Comida y vino", "s_kids": "Niños y familias",
        "n1": "1 evento", "n": "{n} eventos", "summary": "{n} en programa, con fecha, lugar y fuente.", "next": "El próximo es «{t}», {d}{p}.",
        "none": "Por ahora no hay nada programado aquí. Mira toda la isla o avísanos de un evento: es gratis.",
        "ongoing": "Ahora", "until": "hasta el {d}", "from_to": "del {a} al {b}", "updated": "Actualizado el {d}",
        "where": "Dónde", "when": "Cuándo", "price": "Precio", "source": "Fuente", "by_lumi": "redacción de Lumi", "in_app": "Abrir en la app", "official": "Ir a la fuente", "map": "Ver en el mapa",
        "check": "Los horarios y programas pueden cambiar: consulta la fuente antes de salir.", "over": "Este evento ha terminado.", "more_place": "Más eventos en {x}", "more_days": "En los mismos días en Cerdeña",
        "by_place": "Por pueblo", "by_area": "Por zona", "by_theme": "Por tipo", "by_month": "Por mes", "all": "Todos los eventos", "gone": "Esta página no existe", "gone_text": "El evento o lugar que buscas no está en Lumi. Vuelve a empezar desde todos los eventos.",
        "foot": "Lumi es el mapa de los eventos en Cerdeña. Gratis, en cinco idiomas, todo el año.", "more": "Leer más en la fuente", "limit": "Estos son los primeros {n}. Todos los demás están en la app.",
        "share": "Compartir", "copy": "Copiar el enlace", "copied": "Enlace copiado", "spread": "Corre la voz",
        "share_how": "Envía el enlace a quien vendría contigo o toca una portada y elige dónde publicarla: el enlace se copia solo. En una historia de Instagram, añade el sticker Enlace y pégalo allí.",
        "cover_post": "Para una publicación", "cover_story": "Para una historia", "paste": "Enlace copiado. En la historia, añade el sticker Enlace y pégalo.",
        "d_list": "{h}: {n} con fechas, lugares y fuentes. Fiestas populares, conciertos, noches y exposiciones en Lumi, el mapa gratuito de eventos de la isla.",
    },
}


# The search box, the same on the home and on the events page. "js" goes to sito/ricerca.js
SEARCH = {
    "it": {"lights": "Ogni luce è un evento, ogni filo un’azienda del territorio. Toccane uno e scopri cosa succede, paese per paese.", "hint": "Evento o paese", "label": "Cerca un paese o un evento", "go": "Cerca", "any": "Tutto", "anywhere": "Tutta l’isola", "when": {"oggi": "Oggi", "weekend": "Weekend", "mese": "30 giorni", "tutto": "Tutto", "data": "Scegli una data"}, "day": "Che giorno?", "clear": "Azzera i filtri", "more": "Mostra altri eventi", "js": {"forse": "Forse cercavi: ", "loc": "it-IT", "umori": {"tradition": "Tradizioni", "culture": "Cultura e storia", "nightlife": "Nightlife", "food": "Enogastronomia", "kids": "Kids e famiglie", "cinema": "Cinema", "wild": "Wild & Active", "newyear": "Capodanno"}, "fino": "fino a ", "oggi": "oggi", "uno": "evento", "piu": "eventi", "fin": {"oggi": "oggi", "weekend": "nel weekend", "mese": "in 30 giorni", "tutto": "in programma"}, "nessuno": "Nessun evento con questi filtri. Prova un periodo più lungo.", "carico": "Carico gli eventi…", "momento": "un momento…", "errore": "Gli eventi non si sono caricati. Li trovi tutti su Lumi.", "isola": "Sardegna"}},
    "en": {"lights": "Every light is an event, every thread a local business. Tap one to see what’s on, village by village.", "hint": "Event or town", "label": "Search for a town or an event", "go": "Search", "any": "Everything", "anywhere": "Whole island", "when": {"oggi": "Today", "weekend": "Weekend", "mese": "30 days", "tutto": "All", "data": "Pick a date"}, "day": "Which day?", "clear": "Clear filters", "more": "Show more events", "js": {"forse": "Did you mean: ", "loc": "en-GB", "umori": {"tradition": "Traditions", "culture": "Culture & history", "nightlife": "Nightlife", "food": "Food & wine", "kids": "Kids & families", "cinema": "Cinema", "wild": "Wild & active", "newyear": "New Year’s Eve"}, "fino": "until ", "oggi": "today", "uno": "event", "piu": "events", "fin": {"oggi": "today", "weekend": "this weekend", "mese": "in 30 days", "tutto": "coming up"}, "nessuno": "No events match these filters. Try a longer period.", "carico": "Loading events…", "momento": "one moment…", "errore": "The events didn’t load. You’ll find them all on Lumi.", "isola": "Sardinia"}},
    "de": {"lights": "Jedes Licht ist ein Event, jeder Faden ein Betrieb der Region. Tippe etwas an und entdecke, was los ist, Dorf für Dorf.", "hint": "Event oder Ort", "label": "Nach einem Ort oder Event suchen", "go": "Suchen", "any": "Alles", "anywhere": "Ganze Insel", "when": {"oggi": "Heute", "weekend": "Wochenende", "mese": "30 Tage", "tutto": "Alle", "data": "Datum wählen"}, "day": "Welcher Tag?", "clear": "Filter löschen", "more": "Mehr Events zeigen", "js": {"forse": "Meintest du: ", "loc": "de-DE", "umori": {"tradition": "Traditionen", "culture": "Kultur & Geschichte", "nightlife": "Nachtleben", "food": "Essen & Wein", "kids": "Kinder & Familien", "cinema": "Kino", "wild": "Wild & aktiv", "newyear": "Silvester"}, "fino": "bis ", "oggi": "heute", "uno": "Event", "piu": "Events", "fin": {"oggi": "heute", "weekend": "am Wochenende", "mese": "in 30 Tagen", "tutto": "geplant"}, "nessuno": "Keine Events mit diesen Filtern. Versuche einen längeren Zeitraum.", "carico": "Events werden geladen…", "momento": "einen Moment…", "errore": "Die Events konnten nicht geladen werden. Du findest sie alle auf Lumi.", "isola": "Sardinien"}},
    "fr": {"lights": "Chaque lumière est un événement, chaque fil une entreprise du territoire. Touches-en un et découvre l’île, village par village.", "hint": "Événement, lieu", "label": "Chercher une commune ou un événement", "go": "Chercher", "any": "Tout", "anywhere": "Toute l’île", "when": {"oggi": "Aujourd’hui", "weekend": "Week-end", "mese": "30 jours", "tutto": "Tout", "data": "Choisir une date"}, "day": "Quel jour ?", "clear": "Effacer les filtres", "more": "Afficher plus d’événements", "js": {"forse": "Vous cherchiez peut-être : ", "loc": "fr-FR", "umori": {"tradition": "Traditions", "culture": "Culture et histoire", "nightlife": "Vie nocturne", "food": "Gastronomie et vin", "kids": "Enfants et familles", "cinema": "Cinéma", "wild": "Nature et sport", "newyear": "Réveillon"}, "fino": "jusqu’au ", "oggi": "aujourd’hui", "uno": "date", "piu": "dates", "fin": {"oggi": "aujourd’hui", "weekend": "ce week-end", "mese": "en 30 jours", "tutto": "à venir"}, "nessuno": "Aucun événement avec ces filtres. Essaie une période plus longue.", "carico": "Chargement des événements…", "momento": "un instant…", "errore": "Les événements ne se sont pas chargés. Tu les trouves tous sur Lumi.", "isola": "Sardaigne"}},
    "es": {"lights": "Cada luz es un evento, cada hilo una empresa del territorio. Toca una y descubre qué pasa, pueblo a pueblo.", "hint": "Evento o pueblo", "label": "Buscar un pueblo o un evento", "go": "Buscar", "any": "Todo", "anywhere": "Toda la isla", "when": {"oggi": "Hoy", "weekend": "Finde", "mese": "30 días", "tutto": "Todo", "data": "Elegir fecha"}, "day": "¿Qué día?", "clear": "Quitar filtros", "more": "Mostrar más eventos", "js": {"forse": "Quizá buscabas: ", "loc": "es-ES", "umori": {"tradition": "Tradiciones", "culture": "Cultura e historia", "nightlife": "Vida nocturna", "food": "Gastronomía y vino", "kids": "Niños y familias", "cinema": "Cine", "wild": "Naturaleza activa", "newyear": "Nochevieja"}, "fino": "hasta el ", "oggi": "hoy", "uno": "evento", "piu": "eventos", "fin": {"oggi": "hoy", "weekend": "este finde", "mese": "en 30 días", "tutto": "próximos"}, "nessuno": "No hay eventos con estos filtros. Prueba un periodo más largo.", "carico": "Cargando los eventos…", "momento": "un momento…", "errore": "Los eventos no se han cargado. Los encuentras todos en Lumi.", "isola": "Cerdeña"}},
}


# --------------------- page frame ---------------------

def e(text) -> str:
    return escape(str(text or ""), quote=True)


def ld(data) -> str:
    """JSON-LD that cannot close its own script tag, whatever an event title contains."""
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/ld+json">' + raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026") + "</script>"


ORG = {"@type": "Organization", "@id": f"{SITE}/#lumineras", "name": "Lumineras", "alternateName": ["Lumi", "LUMI", "Luminera Sardegna"], "url": f"{SITE}/",
       "logo": f"{SITE}/img/icona.png", "email": EMAIL, "sameAs": [INSTAGRAM], "areaServed": {"@type": "AdministrativeArea", "name": "Sardegna"}}


def crumbs(items: list) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": SITE + p} for i, (n, p) in enumerate(items, 1)]}


def app_link(lang: str, path: str = "/") -> str:
    return e(f"{APP}{path}" + ("" if lang == "it" else f"?lang={lang}"))


def add_button(lang: str) -> str:
    """The pink "+" of the web app, on every page of the site: opens the form to add an event.
    On a touch screen the first tap shows the words, the second one follows the link (sito/piu.js, sito/piu.css)."""
    return (f'<span class="posto"><a class="piu" href="{app_link(lang, "/create-event")}" aria-label="{e(T[lang]["submit"])}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v16M4 12h16"/></svg>'
            f'<span>{e(T[lang]["submit"])}</span></a></span><script src="/piu.js?v=1" defer></script>')


def search_box(lang: str, on_map: bool = False) -> str:
    """Search by words, then What, Where and When as in the web app. It works as a plain form too: the events page reads the filters from its address."""
    w, x = T[lang], SEARCH[lang]
    when = "".join(f'<option value="{k}"{" selected" if k == "mese" else ""}>{e(v)}</option>' for k, v in x["when"].items())
    picks = "".join(f'<label><span>{e(n)}</span><select name="{k}" aria-label="{e(n)}">{o}</select></label>' for k, n, o in (
        ("cosa", w["what"], f'<option value="">{e(x["any"])}</option>' + "".join(f'<option value="{k}">{e(v)}</option>' for k, v in x["js"]["umori"].items())),
        ("dove", w["where"], f'<option value="">{e(x["anywhere"])}</option>'), ("quando", w["when"], when)))
    words = json.dumps({**x["js"], "evento": f"{root(lang)}/{ONE[lang]}/"}, ensure_ascii=False).replace("<", "\\u003c")
    return (f'<form class="ricerca" role="search" action="{list_path(lang)}">\n' + (f'<p>{e(x["lights"])}</p>\n' if on_map else "")
            + '<div class="campo"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>'
            + f'<input name="q" type="search" placeholder="{e(x["hint"])}" aria-label="{e(x["label"])}" list="paesi" autocomplete="off" enterkeyhint="search"><button>{e(x["go"])}</button></div>\n'
            + f'<datalist id="paesi"></datalist>\n<div class="filtri3">{picks}<label class="giorno" hidden>{e(x["day"])} <input name="giorno" type="date" disabled></label></div>\n'
            + (f'<a class="apri" href="{app_link(lang)}">{e(w["open"])}</a>\n' if on_map else "")
            + f'</form>\n<script id="testi-ricerca" type="application/json">{words}</script>\n')


def results_box(lang: str) -> str:
    """Where sito/ricerca.js writes the events found."""
    x = SEARCH[lang]
    return (f'<section id="risultati" hidden>\n<div class="trovati"><h2 role="status"></h2><button type="button" data-azzera>{e(x["clear"])}</button></div>\n<ul class="righe"></ul>\n<p class="forse" hidden></p>\n'
            f'<p><button class="tasto" type="button" data-altri hidden>{e(x["more"])}</button></p>\n</section>\n<script src="/ricerca.js?v=4" defer></script>\n')


AZIENDE = ("Partner del territorio", "/aziende")   # among the categories of the menu and of the footer, Italian only: pages written by sito/aziende.py
BUSINESS = {"it": "Partner", "en": "Partners", "de": "Partner", "fr": "Partenaires", "es": "Partners"}   # in every menu; the owner wants "Partner", not "Aziende" (2/1/2027)
MAP = {"it": "Mappa", "en": "Map", "de": "Karte", "fr": "Carte", "es": "Mapa"}
MANIFESTO = {"it": "Manifesto", "en": "Manifesto", "de": "Manifest", "fr": "Manifeste", "es": "Manifiesto"}
ALL_ARTICLES = {"it": "Tutti gli articoli", "en": "All articles", "de": "Alle Artikel", "fr": "Tous les articles", "es": "Todos los artículos"}
# language -> [title, address] of the articles for the footer. Written by sito/genera.py from sito/articoli.py: this server does not see that folder
ARTICLES = json.loads((Path(__file__).parent / "articoli_menu.json").read_text(encoding="utf-8"))
LUOGHI = ("Luoghi accesi", "/luoghi-accesi")   # in the menu and in the footer, Italian only until the translations are approved


def business_path(lang: str) -> str:
    """The page of the businesses: on the site in Italian, for now in the web app for the other languages."""
    return AZIENDE[1] if lang == "it" else app_link(lang, "/aziende")


def footer(lang: str, path: str, alternates: dict) -> str:
    """The bottom of every page of the site, home included: links in groups that open and close (asked by Lumi, 2/1/2027). Its style is sito/fondo.css."""
    w = T[lang]

    def group(head: str, links: list) -> str:
        rows = "".join(f'<li><a href="{e(p)}"{" aria-current=page" if p == path else ""}>{e(n)}</a></li>' for n, p in links)
        return f'<details><summary><h2>{e(head)}</h2></summary><ul>{rows}</ul></details>\n'

    when = [(w["all"], list_path(lang)), (w["today"], list_path(lang, WHEN["today"][lang])), (w["weekend"], list_path(lang, WHEN["weekend"][lang])), (w["feasts"], fixed_path(lang, "feasts"))]
    lumi = [(w["how"], fixed_path(lang, "how")), (w["about"], fixed_path(lang, "about")), (w["submit"], fixed_path(lang, "publish")), ("Instagram", INSTAGRAM)]
    if LUOGHI and lang == "it":
        lumi.insert(2, LUOGHI)
    if lang != "it":   # in Italian it is among the categories
        lumi.insert(1, (BUSINESS[lang], f"{APP}/aziende?lang={lang}"))
    articles = [(ALL_ARTICLES[lang], fixed_path(lang, "articles"))] + [tuple(a) for a in ARTICLES[lang]]
    zones = [(ZONE_TEXT[lang][z][0], list_path(lang, zone_part(z, lang))) for z in ZONES]
    themes = [(w["s_" + k], list_path(lang, s[lang])) for k, s in THEMES.items()] + ([AZIENDE] if AZIENDE and lang == "it" else [])
    langs = "".join(f'<li><a href="{e(alternates.get(k) or list_path(k))}" hreflang="{k}" lang="{k}"{" aria-current=true" if k == lang else ""}>{NAMES[k]}</a></li>' for k in LANGS)
    return (f'<footer>\n<p class="grande">Lumineras</p>\n<p class="motto">{e(w["foot"])}</p>\n<nav class="gruppi" aria-label="Lumineras">\n'
            + group(w["events"], when) + group("Lumi", lumi) + group(w["articles"], articles) + group(w["zones"], zones) + group(w["kinds"], themes)
            + f'<div class="lingue"><h2>{e(w["language"])}</h2><ul>{langs}</ul></div>\n</nav>\n'
            + f'<p class="note"><a href="{root(lang)}/privacy.html">Privacy</a><a href="{root(lang)}/regole.html">{e(w["rules"])}</a></p>\n</footer>')


def layout(lang: str, title: str, description: str, path: str, alternates: dict, body: str, data: list = (), robots: str = "",
           image: str = None, canonical: str = None, og_type: str = "website") -> str:
    """alternates: language -> path of the same page; the Italian one is the default for everybody else."""
    w = T[lang]
    alt = "".join(f'<link rel="alternate" hreflang="{k}" href="{SITE}{e(p)}">\n' for k, p in alternates.items())
    if alternates:
        # someone who reads none of the five languages gets English when there is one
        alt += f'<link rel="alternate" hreflang="x-default" href="{SITE}{e(alternates.get("en") or alternates.get("it") or path)}">\n'
    def link(name, p):
        return f'<a href="{p}"{" aria-current=page" if p == path else ""}>{e(name)}</a>'
    zones = "".join(link(ZONE_TEXT[lang][z][0], list_path(lang, zone_part(z, lang))) for z in ZONES)
    themes = "".join(link(w["s_" + k], list_path(lang, s[lang])) for k, s in THEMES.items()) + (link(*AZIENDE) if AZIENDE and lang == "it" else "")
    lists = "".join(f'<details name="menu"><summary>{e(n)}</summary><div>{x}</div></details>' for n, x in ((w["zones"], zones), (w["kinds"], themes)))
    # the same five of the bar of the home, in the same order, then the lists; the weekend is among the shortcuts on top of the lists
    menu = (link(MAP[lang], home(lang)) + link(w["events"], list_path(lang)) + link(BUSINESS[lang], business_path(lang)) + link("Sa Mesa", home(lang) + "#samesa") + link(MANIFESTO[lang], home(lang) + "#manifesto")) + lists + (link(LUOGHI[0], LUOGHI[1]) if LUOGHI and lang == "it" else "")   # to publish an event there is the "+", "about" is in the footer
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>{e(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{e(description)}">
<meta name="robots" content="{robots or 'index,follow,max-image-preview:large,max-snippet:-1'}">
<link rel="canonical" href="{SITE}{e(canonical or path)}">
{alt}<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Lumi">
<meta property="og:locale" content="{LOCALES[lang]}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{SITE}{e(canonical or path)}">
<meta property="og:image" content="{e(image or SITE + '/img/anteprima.jpg')}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#5fa884">
<link rel="icon" href="/img/icona.png">
<script src="/visite.js?v=2" defer></script>
<link rel="stylesheet" href="/pagine.css?v=15">
{''.join(ld(d) for d in data)}
</head>
<body>
<a class="salta" href="#testo">{e(w['skip'])}</a>
<div class="cima" role="banner">
<a class="logo" href="{home(lang)}"><img src="/img/logo.webp" width="112" height="120" alt="Lumi"></a>
<nav aria-label="{e(w['menu'])}">{menu}</nav>
{add_button(lang)}
<a class="apri" href="{app_link(lang)}">{e(w['open'])}</a>
</div>
<main id="testo">
{body}
</main>
{footer(lang, path, alternates)}
</body>
</html>
"""
