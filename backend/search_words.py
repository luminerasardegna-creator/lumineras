"""Search by words: every word must be found, in any field and in any order.
"concerto cagliari" finds a concert whose town is Cagliari: looking for the whole sentence found nothing."""
import re
import unicodedata

_SAME = {"a": "aàáâä", "e": "eèéêë", "i": "iìíîï", "o": "oòóôö", "u": "uùúûü", "c": "cç", "n": "nñ"}
_SKIP = {"a", "ad", "al", "alla", "allo", "ai", "alle", "da", "dal", "di", "del", "della", "dei", "delle", "e", "ed", "il", "la", "lo", "i", "gli", "le",
         "in", "nel", "nella", "su", "sul", "sulla", "per", "con", "un", "una", "l", "d", "dell", "all", "nell", "the", "of", "at"}


def plain(text: str) -> str:
    """Lower case, no accents."""
    return "".join(c for c in unicodedata.normalize("NFD", (text or "").lower()) if not unicodedata.combining(c))


def words_of(text: str) -> list:
    found = re.findall(r"\w+", plain(text))[:8]
    return [w for w in found if w not in _SKIP] or found


def word_rx(word: str) -> str:
    """One word as a pattern: accents do not matter, and singular and plural are the same (mostra, mostre)."""
    many = word[-1] in "aeio" and (len(word) >= 6 or word in ("sagra", "sagre", "festa", "feste"))
    body = word[:-1] if many else word
    return "".join(f"[{_SAME[c]}]" if c in _SAME else re.escape(c) for c in body) + ("[aeioàèìò]" if many else "")


def search_filter(text: str, fields: tuple) -> list:
    """Conditions for MongoDB, to put inside "$and"."""
    return [{"$or": [{f: {"$regex": word_rx(w), "$options": "i"}} for f in fields]} for w in words_of(text)]
