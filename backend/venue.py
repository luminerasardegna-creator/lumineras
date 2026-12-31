"""The picture of a Sa Mesa venue: a LUMI drawing chosen by the kind of place.
Free photos of single restaurants practically do not exist, and the nearest Wikipedia photo shows
something else (a park, a church), so it must never stand in for the venue."""
import re
import unicodedata
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

_DIR = Path(__file__).resolve().parent.parent / "frontend" / "assets" / "images" / "mesa"  # same files as the app

# first match wins: a "Bar Gelateria" is drawn as an ice cream shop, a "Bar Pizzeria" as a pizzeria
_WORDS = (
    ("pizzeria", r"pizz\w*"),
    ("gelateria", r"gelat\w*|ice[ _]cream|yogurteria|pasticc\w*|pastry|dolci"),
    ("ristorante", r"ristorant\w*|restaurant|trattoria|osteria|agriturismo|braceria|hosteria|fast[ _]food"),
    ("caffe", r"caff\w*|cafe\w*|coffee|pancaf\w*|panetteria|panificio|bakery|torrefazione|bistrot?"),
    ("bar", r"bar|pub|birr\w*|biergarten|beer|brewery|enoteca|wine|cocktail|lounge|vineria"),
)


def _find(text: Optional[str]) -> Optional[str]:
    plain = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    for kind, words in _WORDS:
        if re.search(rf"\b(?:{words})\b", plain):
            return kind
    return None


def venue_kind(name: str, declared: Optional[str] = None) -> str:
    """caffe, bar, pizzeria, gelateria or ristorante. The map's category counts, but maps file most
    pizzerias and ice cream shops under "restaurant" or "cafe": there the name knows better."""
    named = _find(name)
    if named in ("pizzeria", "gelateria"):
        return named
    return _find(declared) or named or "ristorante"


def own_photo(url: Optional[str]) -> Optional[str]:
    """The stored photo, unless it is one of the nearby Wikimedia photos saved automatically in the past."""
    host = (urlparse(url or "").hostname or "").lower()
    if not url or host.endswith(("wikimedia.org", "wikipedia.org")):
        return None
    return url


def drawing(kind: str) -> Optional[bytes]:
    try:
        return (_DIR / f"{kind}.webp").read_bytes()
    except OSError:
        return None
