"""The picture of an event, drawn by LUMI: the coast around its town, the lines of the sea, and the town lit with a sign that
says what kind of event it is. Photos and posters of other people are never shown.

An address depends only on town, sign and colours, so many events share a picture and it never changes: browsers can keep it."""
import os
import re
import unicodedata
import zlib
from functools import lru_cache
from threading import Lock

from fluo import island, jpeg, rgb
from comuni import COMUNI_POS

SIZE = (600, 750)
# sea, land, lines of the sea, sign
COLOURS = (
    ("#BCE1DE", "#1F5697", "#8FB2CE", "#143A68"),   # aqua and blue
    ("#F9E3E8", "#C9708A", "#E3A9B8", "#7A2C44"),   # pink
    ("#DCE9D3", "#0E7282", "#93BDB0", "#0B4A55"),   # mint and teal
    ("#CFDDEE", "#143A68", "#94AECB", "#143A68"),   # sky and night
    ("#C4E0CC", "#0D2A1F", "#7FB394", "#0D2A1F"),   # green, for luminerasardegna.it
)
APP_COLOURS, SITE_COLOURS = 4, 4   # the first four are for the app, the last one for the site
# signs of the Ionicons font (MIT), the same of the app
SIGNS = {
    "musica": 0xF469,   # musical-notes
    "canto": 0xF454,   # mic
    "cinema": 0xF2FE,   # film
    "libri": 0xF1A5,   # book
    "cibo": 0xF535,   # restaurant
    "vino": 0xF634,   # wine
    "bimbi": 0xF166,   # balloon
    "doni": 0xF337,   # gift
    "natura": 0xF622,   # walk
    "arte": 0xF27D,   # color-palette
    "festa": 0xF58C,   # sparkles
    "cultura": 0xF3B5,   # library
    "tradizione": 0xF49F,   # people
    "teatro": 0xF5DA,   # ticket
    "fuoco": 0xF313,   # flame
    "mercato": 0xF5A7,   # storefront
    "sport": 0xF196,   # bicycle
    "luci": 0xF595,   # star
}
# words of the title, first match wins; then the category of the event
_WORDS = (
    ("cinema", r"cinema|film\w*|proiezion\w*|cortometragg\w*|documentari\w*"),
    ("fuoco", r"fuoc\w*|falo|focadoni\w*|ogulones|tuvas"),
    ("doni", r"babbo natale|befana|re magi|epifania|letterin\w*|presep\w*"),
    ("mercato", r"mercatin\w*|mercato|market|fiera|villaggio|expo|cortes"),
    ("canto", r"cor[oi]|corale|gospel|cant[aiou]\w*|tenore\w*|voc[ei]|poes\w*|poet\w*|karaoke"),
    ("teatro", r"teatr\w*|commedia|spettacol\w*|circo|comic[oi]|comedy|cabaret|monolog\w*|musical|balletto|danza|lirica|opera"),
    ("musica", r"concert\w*|music\w*|live|dj|jazz|rock|blues|band|tour|orchestra|festival|tribute|sound|suon\w*|ball[ioae]\w*|disco\w*"),
    ("libri", r"libr[oi]|lettur\w*|bibliotec\w*|romanzo|autore|autrice|letterari\w*"),
    ("arte", r"mostr[ae]|art[ei]|pittur\w*|scultur\w*|fotograf\w*|laborator\w*|workshop|ceramic\w*"),
    ("vino", r"vin[oi]|cantin[ae]|birr\w*|aperitiv\w*|degustazion\w*|novello|calici"),
    ("cibo", r"sagra|cen[ae]|cenone|pranzo|cibo|gastronom\w*|castagn\w*|zippol\w*|frittell\w*|grigliata|food|sapor[ie]"),
    ("natura", r"escursion\w*|trekking|passeggiat\w*|cammin\w*|visit[ae]|natura|nuragh\w*|tour guidat\w*"),
    ("sport", r"bike|biciclett\w*|corsa|gara|maratona|sport\w*|cross|torneo"),
    ("bimbi", r"bambin[ioe]|bimb[ie]|famigli[ae]|kids|animazione|tombol\w*|gioch\w*"),
    ("luci", r"luc[ei]|luminari\w*|stell[ae]|natal\w*|nadal\w*|christmas|pasch\w*"),
    ("festa", r"capodanno|party|veglione|san silvestro|fest[ae]|carneval\w*|carrasec\w*|carraseg\w*"),
)
_MOODS = {"mood-newyear": "festa", "mood-nightlife": "musica", "mood-food": "cibo", "mood-wild": "natura", "mood-cinema": "cinema",
          "mood-kids": "bimbi", "mood-culture": "cultura", "mood-tradition": "tradizione"}


def sign_of(title: str, moods=()) -> str:
    plain = unicodedata.normalize("NFKD", title or "").encode("ascii", "ignore").decode().lower()
    if "mood-newyear" in (moods or ()):
        return "festa"
    for sign, words in _WORDS:
        if re.search(rf"\b(?:{words})\b", plain):
            return sign
    return next((_MOODS[m] for m in moods or () if m in _MOODS), "festa")


def slug(town: str) -> str:
    plain = unicodedata.normalize("NFKD", town or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")


_TOWNS = {slug(n): p[1:3] for n, p in COMUNI_POS.items()}


def cover_name(event_id: str, title: str, moods=(), town: str = None, site: bool = False) -> str:
    """File name of the picture: town (or "sardegna" when it is not known), sign, colours."""
    return f"{slug(town) if town in COMUNI_POS else 'sardegna'}_{sign_of(title, moods)}_{SITE_COLOURS if site else zlib.crc32(event_id.encode()) % APP_COLOURS}.jpg"


def draw(name: str):
    """JPEG of a name made by cover_name, or None when the name means nothing."""
    from PIL import Image, ImageDraw
    from fluo import font
    m = re.fullmatch(r"([a-z0-9-]+)_([a-z]+)_(\d)\.jpg", name)
    if not m or m[2] not in SIGNS or int(m[3]) >= len(COLOURS) or (m[1] != "sardegna" and m[1] not in _TOWNS):
        return None
    sea, land, line, ink = COLOURS[int(m[3])]
    w, h = SIZE
    if m[1] == "sardegna":
        spot, view, at, gap = (40.05, 9.0), (40.07, 8.98, 3.0), (0.5, 0.5), 40
    else:
        spot = _TOWNS[m[1]]
        # each town is seen from a slightly different height, wide enough to meet the sea
        view, at, gap = (*spot, 1.25 + zlib.crc32(m[1].encode()) % 5 * 0.08), (0.5, 0.5), 46
    img = island(SIZE, view, sea=sea, land=land, line=line, at=at, gap=gap)
    k, r, cx, cy = 3, 104, w / 2, h / 2
    import numpy as np
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    q = np.clip(1 - np.maximum(np.hypot(x - cx, y - cy) - r, 0) / 210, 0, 1)[..., None] ** 2 * 0.72
    a = np.asarray(img, np.float32)
    img = Image.fromarray((a + (np.array(rgb("#FFF0A6"), np.float32) - a) * q).astype(np.uint8), "RGB")
    disc = Image.new("L", (r * 2 * k, r * 2 * k), 0)
    ImageDraw.Draw(disc).ellipse([0, 0, r * 2 * k - 1, r * 2 * k - 1], fill=255)
    img.paste(rgb("#FFF8CF"), (round(cx - r), round(cy - r)), disc.resize((r * 2, r * 2), Image.LANCZOS))
    ImageDraw.Draw(img).text((cx, cy), chr(SIGNS[m[2]]), font=font("Ionicons.ttf", 116), fill=ink, anchor="mm")
    return jpeg(img, 84)


# --------------------- which picture goes with what ---------------------

API_BASE = (os.environ.get("PUBLIC_API_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "https://lumi-backend-w4ic.onrender.com").rstrip("/")
_PLACE_SIGNS = {"museum": "cultura", "attraction": "cultura", "restaurant": "cibo", "beach": "natura", "cove": "natura", "viewpoint": "natura"}


@lru_cache(maxsize=6000)
def _town(address, place, title, source, text, lat, lon):
    from recap import comune_of
    return comune_of({"address_complete": address, "location_name": place, "title_it": title, "source_name": source,
                      "description_it": text, "latitude": lat, "longitude": lon})


def event_cover(d: dict, site: bool = False) -> str:
    town = _town(d.get("address_complete"), d.get("location_name"), d.get("title_it") or d.get("title"), d.get("source_name"),
                 d.get("description_it"), d.get("latitude"), d.get("longitude"))
    return cover_name(str(d.get("id") or ""), d.get("title_it") or d.get("title") or "", tuple(d.get("mood_ids") or ()), town, site)


def event_picture(d: dict) -> str:
    """Address of the picture of an event: always ours, whatever address was stored with it."""
    return f"{API_BASE}/api/copertine/{event_cover(d)}"


def place_picture(d: dict) -> str:
    """The same for a museum, a monument or a beach."""
    lat, lon = d.get("latitude"), d.get("longitude")
    town = _town(d.get("city"), None, None, None, None, lat, lon)
    sign = _PLACE_SIGNS.get(d.get("kind"), "cultura")
    return f"{API_BASE}/api/copertine/{slug(town) if town in COMUNI_POS else 'sardegna'}_{sign}_{zlib.crc32(str(d.get('id')).encode()) % APP_COLOURS}.jpg"


_lock = Lock()


@lru_cache(maxsize=250)     # about 60 KB each
def _drawn(name: str):
    return draw(name)


def picture(name: str):
    """JPEG, or None. One at a time: the server has little memory."""
    with _lock:
        return _drawn(name)


def event_photo(d: dict) -> bytes:
    """The picture itself, for the images to share."""
    return picture(event_cover(d))
