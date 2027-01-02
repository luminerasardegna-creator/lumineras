"""Breaks a long text into paragraphs, for the event pages of the site (seo.py) and of the web app (server.py).

Many sites send title, date, place and price in one line without full stops ("... | ore 18.00 Luogo: Tendostruttura Ingresso libero
Domenica 3 gennaio ..."). The breaks go before the words that start such a piece and at the end of the sentences.
Only spaces become line breaks: no word is ever removed or changed."""
import re

LONG = 300       # shorter texts stay as they are
FULL = 420       # a paragraph does not grow past this, when it can be helped
_UP = "A-ZÀ-ÖØ-Ý"
_DAYS = r"(?:Luned|Marted|Mercoled|Gioved|Venerd)[iì]|Sabato|Domenica"
_MONTHS = r"(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)"
# what starts a new piece even without a full stop before it; capitals matter: "a cura di" inside a sentence is left alone
_START = (
    rf"(?:{_DAYS}) \d{{1,2}}°? {_MONTHS}|(?:Dal|Da|Dall['’])\s?(?:(?:luned|marted|mercoled|gioved|venerd)[iì]|sabato|domenica|\d{{1,2}}) "
    r"|A cura (?:di|del|dell|della|dello|dei|degli|delle)\b|A (?:seguire|SEGUIRE):|Ore \d|A chi è rivolto\b"
    r"|(?:Ingresso|Entrata) (?:libero|libera|gratuito|gratuita|a pagamento|con)\b|Luogo:|Dove:|Dove (?=Via|Piazza|Viale|Corso)|Quando:|Orari?:|Orario ordinario\b|Aperture solo\b"
    r"|(?:Mattina|Pomeriggio|Sera):|Programma(?=:| \d)|Costi\b(?=:| )|Biglietti (?=Intero|Ridotto|Posto)|Organizzato da\b|Sito web:|Contatti\b|Telefono:|Tel\.|E-?mail:|Info(?: e prenotazioni| e contatti)?:|Info e prenotazion[ei]\b|Per (?:info|informazioni)\b"
    r"|Come partecipare\b|Regia(?: di|:)|Drammaturgia:|[–-] Per gli? "
    r"|Curated by\b|Free (?:entry|admission)\b|(?:Location|Venue|Place):|Followed by:|Kuratiert von\b|Eintritt frei\b|Freier Eintritt\b|Ort:|Entrée (?:libre|gratuite)\b|Lieu ?:"
    r"|Entrada (?:libre|gratuita)\b|Lugar:|A cargo de\b"
)
_PIECE = re.compile(rf"(?<=[^\s,;:(«“\"'’|/–-]) (?=(?:{_START}))")
# "Ingresso libero Domenica è ...": what follows a closed formula starts a piece too
_AFTER = re.compile(rf"((?:Ingresso|Entrata) (?:liber[oa]|gratuit[oa])(?: (?:[–-] )?su prenotazione| fino a esaurimento(?: dei)? posti)?) (?=[{_UP}])")
_HOUR = re.compile(rf"(?<=[.;]) (?=\d{{1,2}}[.:]\d{{2}} [{_UP}a-z])")
_SENTENCE = re.compile(rf"([a-zà-ÿ0-9»”\")]\s?[.!?…]) +(?=[{_UP}«“\"]|\d{{1,2}}[.:]\d{{2}} )")


def _sentences(p: str) -> list:
    out = [""]
    for s in _SENTENCE.sub(r"\1\n", p).split("\n"):
        now = out[-1]
        if now and (len(now) > 260 or (len(now) > 120 and len(now) + len(s) >= FULL)):
            out.append(s)
        else:
            out[-1] = f"{now} {s}" if now else s
    if len(out) > 1 and len(out[-1]) < 60:
        out[-2:] = [" ".join(out[-2:])]
    return out


def in_paragraphs(text: str) -> list:
    out = []
    for p in filter(None, (" ".join(x.split()) for x in re.split(r"\n+", text or ""))):
        if len(p) >= LONG:
            p = _HOUR.sub("\n", _AFTER.sub(r"\1\n", _PIECE.sub("\n", p)))
        for piece in p.split("\n"):
            out += _sentences(piece) if len(piece) >= FULL else [piece]
    return [x.strip() for x in out if x.strip()]


def with_breaks(event: dict) -> dict:
    """The same event with its long texts already on more lines."""
    return {k: "\n".join(in_paragraphs(v)) if k.startswith("description_") and isinstance(v, str) else v for k, v in event.items()}
