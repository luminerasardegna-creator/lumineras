"""From the text of a screenshot (lines with their position) to the data of the event: no AI, only rules.

The phone reads the text (frontend/public/ocr/worker.js); here we look for day, time, place and title.
What is not sure goes in "warnings" and is checked by the admin before publishing.
"""
import re
import unicodedata
from datetime import date, timedelta

COMUNI = """Abbasanta|Aggius|Aglientu|Aidomaggiore|Albagiara|Ales|Alghero|Allai|Alà dei Sardi|Anela|Arborea|Arbus|Ardara|Ardauli|Aritzo|
Armungia|Arzachena|Arzana|Assemini|Assolo|Asuni|Atzara|Austis|Badesi|Ballao|Banari|Baradili|Baratili San Pietro|Baressa|
Bari Sardo|Barrali|Barumini|Bauladu|Baunei|Belvì|Benetutti|Berchidda|Bessude|Bidonì|Birori|Bitti|Bolotana|Bonarcado|Bonnanaro|
Bono|Bonorva|Boroneddu|Borore|Bortigali|Bortigiadas|Borutta|Bosa|Bottidda|Buddusò|Budoni|Buggerru|Bultei|Bulzi|Burcei|Burgos|
Busachi|Cabras|Cagliari|Calangianus|Calasetta|Capoterra|Carbonia|Cardedu|Cargeghe|Carloforte|Castelsardo|Castiadas|Cheremule|
Chiaramonti|Codrongianos|Collinas|Cossoine|Cuglieri|Curcuris|Decimomannu|Decimoputzu|Desulo|Dolianova|Domus de Maria|
Domusnovas|Donori|Dorgali|Dualchi|Elini|Elmas|Erula|Escalaplano|Escolca|Esporlatu|Esterzili|Florinas|Fluminimaggiore|Flussio|
Fonni|Fordongianus|Furtei|Gadoni|Gairo|Galtellì|Gavoi|Genoni|Genuri|Gergei|Gesico|Gesturi|Ghilarza|Giave|Giba|Girasole|
Golfo Aranci|Goni|Gonnesa|Gonnoscodina|Gonnosfanadiga|Gonnosnò|Gonnostramatza|Guamaggiore|Guasila|Guspini|Iglesias|Ilbono|
Illorai|Irgoli|Isili|Ittireddu|Ittiri|Jerzu|La Maddalena|Laconi|Laerru|Lanusei|Las Plassas|Lei|Loceri|Loculi|Lodine|Lodè|
Loiri Porto San Paolo|Lotzorai|Lula|Lunamatrona|Luogosanto|Luras|Macomer|Magomadas|Mamoiada|Mandas|Mara|Maracalagonis|
Marrubiu|Martis|Masainas|Masullas|Meana Sardo|Milis|Modolo|Mogorella|Mogoro|Monastir|Monserrato|Monteleone Rocca Doria|Monti|
Montresta|Mores|Morgongiori|Muravera|Muros|Musei|Narbolia|Narcao|Neoneli|Noragugume|Norbello|Nughedu San Nicolò|
Nughedu Santa Vittoria|Nule|Nulvi|Nuoro|Nurachi|Nuragus|Nurallao|Nuraminis|Nureci|Nurri|Nuxis|Olbia|Oliena|Ollastra|Ollolai|
Olmedo|Olzai|Onanì|Onifai|Oniferi|Orani|Orgosolo|Oristano|Orosei|Orotelli|Orroli|Ortacesus|Ortueri|Orune|Oschiri|Osidda|Osilo|
Osini|Ossi|Ottana|Ovodda|Ozieri|Pabillonis|Padria|Padru|Palau|Palmas Arborea|Pattada|Pau|Pauli Arbarei|Paulilatino|
Perdasdefogu|Perdaxius|Perfugas|Pimentel|Piscinas|Ploaghe|Pompu|Porto Torres|Portoscuso|Posada|Pozzomaggiore|Pula|Putifigari|
Quartu Sant'Elena|Quartucciu|Riola Sardo|Romana|Ruinas|Sadali|Sagama|Samassi|Samatzai|Samugheo|San Basilio|
San Gavino Monreale|San Giovanni Suergiu|San Nicolò Gerrei|San Nicolò d'Arcidano|San Sperate|San Teodoro|San Vero Milis|
San Vito|Sanluri|Sant'Andrea Frius|Sant'Anna Arresi|Sant'Antioco|Sant'Antonio di Gallura|Santa Giusta|Santa Maria Coghinas|
Santa Teresa Gallura|Santadi|Santu Lussurgiu|Sardara|Sarroch|Sarule|Sassari|Scano di Montiferro|Sedilo|Sedini|Segariu|
Selargius|Selegas|Semestene|Seneghe|Senis|Sennariolo|Sennori|Senorbì|Serdiana|Serramanna|Serrenti|Serri|Sestu|
Settimo San Pietro|Setzu|Seui|Seulo|Siamaggiore|Siamanna|Siapiccia|Siddi|Silanus|Siligo|Siliqua|Silius|Simala|Simaxis|Sindia|
Sini|Siniscola|Sinnai|Siris|Siurgus Donigala|Soddì|Solarussa|Soleminis|Sorgono|Sorradile|Sorso|Stintino|Suelli|Suni|Tadasuni|
Talana|Telti|Tempio Pausania|Tergu|Terralba|Tertenia|Teti|Teulada|Thiesi|Tiana|Tinnura|Tissi|Tonara|Torpè|Torralba|Tortolì|
Tramatza|Tratalias|Tresnuraghes|Triei|Trinità d'Agultu e Vignola|Tuili|Tula|Turri|Ulassai|Ulà Tirso|Uras|Uri|Urzulei|Usellus|
Usini|Ussana|Ussaramanna|Ussassai|Uta|Valledoria|Vallermosa|Viddalba|Villa San Pietro|Villa Sant'Antonio|Villa Verde|
Villacidro|Villagrande Strisaili|Villamar|Villamassargia|Villanova Monteleone|Villanova Truschedu|Villanova Tulo|
Villanovaforru|Villanovafranca|Villaperuccio|Villaputzu|Villasalto|Villasimius|Villasor|Villaspeciosa|Villaurbana|Zeddiani|
Zerfaliu""".replace("\n", "").split("|")
# How people write them, or villages that are not a municipality
ALSO = {"Quartu": "Quartu Sant'Elena", "Tempio": "Tempio Pausania", "Santa Teresa": "Santa Teresa Gallura", "Potuvigàri": "Putifigari",
        "Thiniscole": "Siniscola", "Porto Cervo": "Arzachena", "Fertilia": "Alghero", "Li Punti": "Sassari", "Poggio dei Pini": "Capoterra",
        "Porto Rotondo": "Olbia", "San Pantaleo": "Olbia", "Platamona": "Sorso", "Villanovaforru": "Villanovaforru", "Pirri": "Cagliari"}

MONTHS = {"gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8, "settembre": 9,
          "ottobre": 10, "novembre": 11, "dicembre": 12, "gen": 1, "feb": 2, "mar": 3, "apr": 4, "mag": 5, "giu": 6, "lug": 7, "ago": 8,
          "set": 9, "sett": 9, "ott": 10, "nov": 11, "dic": 12, "nadale": 12, "bennalzu": 1, "ghennarzu": 1, "frealzu": 2}
WEEKDAYS = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]
_WD = r"(?:lun(?:ed[iì])?|mar(?:ted[iì])?|mer(?:coled[iì])?|gio(?:ved[iì])?|ven(?:erd[iì])?|sab(?:ato)?|dom(?:enica)?)"
_MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
_DAY = r"(?:0?[1-9]|[12]\d|3[01])"
_YEAR = r"(?:20[2-4]\d)"
_SEP = r"\s*[-./|]\s*"
_TIME = r"(?:[01]?\d|2[0-4])(?:\s*[:.,]\s*[0-5]\d)?"

# Instagram's own words around the poster
_UI = re.compile(
    r"^(segui( gi[aà])?|seaui|suggerit[ei] per te|sponsorizzato.*|mostra tutti|post|foto|per te|la tua storia|visita profilo.*|invia messaggio.*|"
    r"scorri verso l.alto.*|ti interessa questo post.*|x? ?non mi interessa|mi interessa|ricordamelo|prenota il tuo tavolo|rispondi|"
    r"avvia la conversazione.*|cosa ne pensi.*|vedi traduzione|informazioni ia.*|account seguito da.*|piace a .*|\d+ (minut[oi]|or[ae]|giorn[oi]|settiman[ae]) fa.*|"
    r"\+?[\d.,]+ ?(mila|mln)|\d ?/ ?\d|.*audio origina.*|(\S+ ){0,2}\d+ ?[hg]|mer, .* cet|[^\w]*|[^\d])$", re.I)
_COUNTS = re.compile(r"^[QVODqo0-9 .,∇]{1,9}$")
_HANDLE = re.compile(r"^@?([a-z0-9][a-z0-9._]{3,40})\.{0,3}( e ([a-z0-9._]{3,}\.*|altri \d+)| \d+ ?[hg]| \W{1,2}| [O0o©])?:?$")
_SPONSOR = re.compile(r"sardegna$|fondazione|regione|comune di|comunu de|assessorato|patrocini|contributo|sostegno|organizza|collaborazione|unpli|"
                      r"^pro ?loco$|turismo|repubblica|unione europea|info|prenota|tel\.?\b|www\.|@|https?:|\.(it|com)\b|whatsapp|seguici|partner|"
                      r"ingresso|entry|ticket|biglietti|direttore|a cura|scopri|promo|programma|line ?up|edizione|obbligatori", re.I)
_STREET = re.compile(r"\b(via|viale|v\.le|piazza|p\.zza|piazzale|piazzetta|corso|c\.so|largo|vicolo|lungomare|scalette|salita|localit[aà]|loc\.|strada|"
                     r"zona industriale|s\.?s\.? ?\d+)\s+[\w'’.]", re.I)
_VENUE = re.compile(r"\b(teatro|cine ?teatro|cinema|chiesa|cattedrale|basilica|parrocchia|sala|salone|auditorium|uditorium|museo|muséo|biblioteca|centro|palazzo|"
                    r"castello|spazio|piazza|piazzale|piazzetta|parco|palestra|palazzetto|anfiteatro|arena|club|caf[eé]|bar|pub|ristorante|agriturismo|"
                    r"cantina|birrificio|circolo|fattoria|villa|hotel|libreria|galleria|mercato|lido|chiosco|exm[aà]|tendone|chapiteau|porto)\b", re.I)
_PLAIN = {"centro storico", "auditorium", "biblioteca", "biblioteca comunale", "auditorium comunale", "teatro comunale", "chiesa parrocchiale",
          "salone parrocchiale", "piazza", "centro", "cinema", "teatro", "museo", "sala comunale", "atrio comunale", "cattedrale", "daisy", "view", "clip"}


def fold(t: str) -> str:
    """Lower case, no accents, single spaces: only to compare."""
    t = unicodedata.normalize("NFD", (t or "").lower().replace("’", "'").replace("`", "'"))
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


def _tight(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", fold(t))


_TOWNS = {}
for _n in COMUNI:
    _TOWNS[fold(_n)] = _n
for _k, _n in ALSO.items():
    _TOWNS[fold(_k)] = _n
_TOWN_RX = re.compile(r"(?<![a-z0-9'])(" + "|".join(sorted((re.escape(k) for k in _TOWNS), key=len, reverse=True)) + r")(?![a-z0-9])")
# Names that are also everyday words: they count only when written like a place ("..., Mara")
_ALSO_WORDS = {"mara", "lei", "pau", "romana", "monti", "musei", "bono", "sini", "uri", "ales", "giave", "tula", "nule", "sagama", "palau", "ardara",
               "villa verde", "muros", "teti", "uras", "bosa"} - {"palau", "bosa"}


def _digits(t: str) -> str:
    """0 read as O, 1 read as I, inside numbers and in "GENNAI0"."""
    t = re.sub(r"(?<=\d)[OoQ](?=[\dOo:. ]|$)|(?<![A-Za-z])[Oo](?=\d)|(?<=[:.])[Oo](?=[\dOo])", "0", t)
    t = re.sub(r"(?<=[:.]\d)[Oo]", "0", t)
    t = re.sub(r"(?<=\d)[Il|](?=[:.]\d)", "1", t)
    return re.sub(r"(?<=[A-Za-zì])0\b", "O", t)


def _rows(lines: list) -> list:
    """Lines side by side on the poster become one row, rows go from top to bottom."""
    rows = []
    for ln in sorted(lines, key=lambda x: (x["box"][1] + x["box"][3]) / 2):
        y1, y2 = ln["box"][1], ln["box"][3]
        for r in rows[-3:]:
            same = min(y2, r["y2"]) - max(y1, r["y1"])
            free = all(ln["box"][0] >= o["box"][2] - 12 or ln["box"][2] <= o["box"][0] + 12 for o in r["lines"])
            if free and same > 0.55 * min(y2 - y1, r["y2"] - r["y1"]):
                r["lines"].append(ln)
                r["y1"], r["y2"] = min(r["y1"], y1), max(r["y2"], y2)
                break
        else:
            rows.append({"y1": y1, "y2": y2, "lines": [ln]})
    for r in rows:
        r["lines"].sort(key=lambda x: x["box"][0])
        r["text"] = " ".join(x["text"] for x in r["lines"])
    return rows


_POST_END = re.compile(r"\baltro$|^\d+ (minut|or[ae]|giorn|settiman)|^(visualizza|vedi traduzione)", re.I)
_WORD_ALONE = re.compile(r"\W*(piazza|piazzetta|piazzale|via|viale|corso|largo|teatro|chiesa|auditorium|palazzo)\W*", re.I)


def _header_name(lines: list, width: int, height: int):
    """The line with the profile's name. When the end of the previous post is still visible above, the name is the lower one."""
    best = None
    for ln in lines:
        y1, y2 = ln["box"][1], ln["box"][3]
        if not (_HANDLE.match(ln["text"]) and ln["box"][0] < width * 0.25 and y1 < height * 0.55 and y2 - y1 < height * 0.03):
            continue
        if best is None:
            if y1 < height * 0.42:
                best = ln
            continue
        near = height * 0.024 < y1 - best["box"][1] < height * 0.07 and ln["box"][0] > width * 0.1
        ended = any(best["box"][1] < o["box"][1] < y1 and _POST_END.search(o["text"]) for o in lines)
        if (near and y1 < height * 0.42) or ended:
            best = ln
    return best


def _join_places(lines: list) -> list:
    """"PIAZZA" over "MANNU" -> "PIAZZA MANNU"."""
    out = list(lines)
    for ln in lines:
        if ln not in out or not _WORD_ALONE.fullmatch(ln["text"]):
            continue
        x1, y1, x2, y2 = ln["box"]
        below = [o for o in out if o is not ln and 0 < o["box"][1] - y1 and o["box"][1] - y2 < 0.8 * (y2 - y1)
                 and min(x2, o["box"][2]) - max(x1, o["box"][0]) > 0.5 * min(x2 - x1, o["box"][2] - o["box"][0])
                 and 0.6 < (o["box"][3] - o["box"][1]) / max(1, y2 - y1) < 1.6 and re.fullmatch(r"[^\W\d]{2}[^\d]{1,30}", o["text"])]
        if below:
            o = min(below, key=lambda k: k["box"][1])
            both = {**ln, "text": f"{ln['text']} {o['text']}", "box": [min(x1, o["box"][0]), y1, max(x2, o["box"][2]), o["box"][3]]}
            out = [both if k is ln else k for k in out if k is not o]
    return out


def split_screen(lines: list, width: int, height: int) -> dict:
    """Separates poster, caption and Instagram's own writing."""
    lines = sorted(({**ln, "text": _digits(ln["text"].strip())} for ln in lines if ln["text"].strip()), key=lambda x: x["box"][1])
    lines = [ln for ln in lines if height * 0.045 < ln["box"][1] < height * 0.905]
    account, cut, top, header = None, False, 0, []
    ln = _header_name(lines, width, height)
    if ln:
        m = _HANDLE.match(ln["text"])
        account, top = m.group(1).rstrip("."), ln["box"][3]
        # "the_90s...": the name is longer. With "name e other..." the first name is whole
        cut = not m.group(2) and (m.group(1).endswith(".") or ln["text"].rstrip(": ").endswith("..."))
    if account:
        # second line under the name: the place, the song or "Suggeriti per te"
        for ln in lines:
            if 0 < ln["box"][3] - top <= height * 0.028 and ln["box"][3] - ln["box"][1] < height * 0.024:
                header.append(ln)
        if header:
            top = max(ln["box"][3] for ln in header)
        top += int(height * 0.004)
    bottom, caption_from = height * 0.905, None
    for ln in lines:
        y = ln["box"][1]
        if y < max(top, height * 0.3):
            continue
        t = ln["text"]
        icons = _COUNTS.match(t) and ln["box"][0] < width * 0.13 and "Q" in t.upper()
        words = re.match(r"^(piace a |account seguito da|visita profilo|invia messaggio|ti interessa questo|suggerit[ei] per te$|ricordamelo$)", t, re.I)
        own = account and fold(t).startswith(account) and ln["box"][0] < width * 0.1
        counts = _COUNTS.match(t) and ln["box"][0] > width * 0.08 and y > height * 0.5 and sum(
            1 for o in lines if abs(o["box"][1] - y) < 40 and _COUNTS.match(o["text"])) >= 3
        if icons or words or own or counts:
            bottom = y - int(height * 0.006)
            caption_from = ln["box"][1]
            break
    # long texts opened in full: no poster above them
    poster = [ln for ln in lines if ln["box"][1] >= top - 6 and ln["box"][3] <= bottom + 14 and not _UI.match(ln["text"])]
    caption = []
    if caption_from is not None:
        for ln in lines:
            if ln["box"][1] < caption_from:
                continue
            t = ln["text"]
            if re.match(r"^\d+ (minut|or[ae]|giorn|settiman)", t) or re.match(r"^(suggerit[ei] per te|mostra tutti)$", t, re.I):
                if caption:
                    break
                continue
            if re.match(rf"^{_DAY} ({_MONTH})( {_YEAR})?$", fold(t)) and len(caption) and re.search(r"altro$", caption[-1]["text"]):
                break  # day of the post, not of the event
            if _UI.match(t) or _COUNTS.match(t) or len(t) < 3:
                continue
            if _HANDLE.match(t) and account and t.startswith(account):
                continue
            if _HANDLE.match(t) and caption:
                break  # next post
            caption.append(ln)
    if account and caption:
        first = caption[0]["text"]
        if fold(first).startswith(account):
            caption[0] = {**caption[0], "text": first[len(account):].strip()}
    return {"account": account, "profile": None if cut else account, "header": [h for h in header if not _UI.match(h["text"])], "poster": _join_places(poster), "caption": caption,
            "crop": [int(top), int(bottom)]}


# --------------------- Link ---------------------

_SITE = re.compile(r"(?:https?://)?(?:www\.)?((?:[a-z0-9][a-z0-9-]*\.)+(?:it|com|org|net|eu))\b(/[a-z0-9_./?=&%-]*)?", re.I)
_NOT_THE_EVENT = re.compile(r"(^|\.)(facebook|instagram|tiktok|whatsapp|youtube|google|gmail|sardegnaturismo|unpli)\.|^(comune|regione|provincia)\.|"
                            r"^(eventbrite|ticketone|diyticket|vivaticket|mailticket|boxofficesardegna)\.\w+$")


def profile_link(name: str) -> str:
    return f"https://www.instagram.com/{name}/"


def find_links(profile, lines: list) -> tuple:
    """(address for the event or None, all the ones found). The website written on the poster comes
    first, then the profile that published the post (a screenshot does not carry the address of the post itself)."""
    own, sites, names = [], [], []
    for ln in lines:
        if ln.get("score", 1) < 0.85 or re.match(r"^(piace a|account seguito da)", ln["text"], re.I):
            continue
        t = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", " ", ln["text"])  # e-mail addresses
        names += [m.rstrip(".").lower() for m in re.findall(r"(?<!\w)@([A-Za-z0-9_][A-Za-z0-9_.]{2,29})", t)]
        found = list(_SITE.finditer(re.sub(r"@[\w.]+", " ", t)))
        for m in found:
            path = (m[2] or "").rstrip("./")
            if not _NOT_THE_EVENT.search(m[1].lower() + ("" if not path else "/")):
                www = "www." if re.search(r"www\.", m[0], re.I) else ""
                # several sites on one line are partners or ticket shops
                (own if len(found) == 1 else sites).append(f"https://{www}{m[1].lower()}{path}")
        story = re.search(r"per accedere a @([\w.]{3,30})$", t)  # opened from a story
        profile = profile or (story and story[1].lower())
    first = [profile_link(profile)] if profile else []
    # a @name in the text may be a guest or whoever drew the poster: only to choose from
    best = (own + first + sites + [None])[0]
    return best, list(dict.fromkeys(own + first + sites + [profile_link(n) for n in names]))[:5]


# --------------------- Day and time ---------------------

def _make_day(d, m, y, today: date, weekday=None):
    try:
        if y:
            y = int(y)
            return date(y + 2000 if y < 100 else y, int(m), int(d))
        best = None
        for year in (today.year, today.year + 1):
            c = date(year, int(m), int(d))
            if weekday is not None and c.weekday() == weekday and abs((c - today).days) < 300:
                return c
            if best is None and c >= today - timedelta(days=60):
                best = c
        return best
    except ValueError:
        return None


def find_days(text: str, today: date) -> tuple:
    """All the days written in the text, as [(first, last, position)], and the text without them."""
    t = fold(text)
    out, used = [], [False] * len(t)

    def take(m, first, last=None):
        if not first or any(used[m.start():m.end()]):
            return
        if last and last < first:
            last = _make_day(last.day, last.month, first.year + 1, today) if last.month < first.month else None
        for i in range(m.start(), m.end()):
            used[i] = True
        out.append((first, last or first, m.start()))

    for m in re.finditer(rf"\b({_DAY}){_SEP}(0?[1-9]|1[0-2]){_SEP}({_YEAR}|2[4-9]|3\d)\b", t):
        take(m, _make_day(m[1], m[2], m[3], today))
    for m in re.finditer(r"\b(\d\d)[./-](\d\d)(2[4-9])\b", t):  # 02.0127
        take(m, _make_day(m[1], m[2], m[3], today))
    wd = rf"(?:({_WD})[.,]?\s+)?"
    # dal 4 al 9 febbraio, 23 dicembre - 6 gennaio 2027
    for m in re.finditer(rf"\b(?:da|dal|dall'|from)\s*{wd}({_DAY})\s*(?:({_MONTH})\.?)?\s*({_YEAR})?\s*(?:al|all'|a|fino al|-|–)\s*{wd}({_DAY})\s*({_MONTH})\b\.?\s*({_YEAR})?", t):
        last = _make_day(m[6], MONTHS[m[7]], m[8], today)
        if last:
            first = _make_day(m[2], MONTHS[m[3]] if m[3] else last.month, m[4], today)
            if first and first > last:
                first = first.replace(year=first.year - 1)
            take(m, first, last)
    for m in re.finditer(rf"\b(?:sino|fino)\s+al(?:l')?\s*({_DAY})\s*({_MONTH})\b\s*({_YEAR})?", t):
        last = _make_day(m[1], MONTHS[m[2]], m[3], today)
        if last and last >= today:
            take(m, today, last)
    # 26, 27 e 28 dicembre
    for m in re.finditer(rf"\b((?:{_DAY}\s*,\s*)*{_DAY}\s*(?:e|ed|&|-|–)\s*)({_DAY})\s+({_MONTH})\b\.?\s*({_YEAR})?", t):
        last = _make_day(m[2], MONTHS[m[3]], m[4], today)
        ds = [_make_day(x, MONTHS[m[3]], last.year if last else None, today) for x in re.findall(r"\d+", m[1])] + [last]
        if all(ds):
            if (ds[-1] - ds[0]).days == len(ds) - 1:
                take(m, ds[0], ds[-1])
            else:
                take(m, ds[0])
                out.extend((d, d, m.start()) for d in ds[1:])
    for m in re.finditer(rf"{wd}\b({_DAY})\s*(?:°|º)?\s*(?:de\s+|di\s+)?({_MONTH})\b\.?\s*(?:'?({_YEAR}|2[6-9])\b(?!\s*[:.]|\s+\d\d\b(?!\s*[:.])|\s+(?:{_MONTH})\b))?", t):
        take(m, _make_day(m[2], MONTHS[m[3]], m[4], today, WEEKDAYS.index(m[1][:3]) if m[1] else None))
    # "DICEMBRE / 23 MERCOLEDI / 24 GIOVEDI"
    for mm in re.finditer(rf"\b({_MONTH})\b", t):
        for m in re.finditer(rf"\b({_DAY})\s+({_WD})\b", t):
            d = _make_day(m[1], MONTHS[mm[1]], None, today)
            if d and d.weekday() == WEEKDAYS.index(m[2][:3]):
                take(m, d)
    if not out:  # 26.12
        for m in re.finditer(r"(?<![\d.,/])(0?[1-9]|[12]\d|3[01])\s*[./]\s*(1[0-2]|0?[1-9])(?![\d.,/:€]| ?€)", t):
            if not re.search(r"(ore|h|dalle|alle|start|euro|€|-|>|san|via .*)\s*$", t[max(0, m.start() - 12):m.start()]) and len(m[2]) == 2:
                take(m, _make_day(m[1], m[2], None, today))
    if not out:  # "24" and "DICEMBRE" not next to each other, "ven 26" without the month
        for m in re.finditer(rf"\b({_WD})\s+({_DAY})\b(?!\s*[:.]\d)", t):
            for k in range(0, 60):
                d = today + timedelta(days=k)
                if d.day == int(m[2]) and d.weekday() == WEEKDAYS.index(m[1][:3]):
                    take(m, d)
                    break
    if len(out) == 1 and out[0][0] == out[0][1]:  # "26 DICEMBRE / 27 / 28"
        d, pos = out[0][0], max(i for i, u in enumerate(used) if u) + 1
        while True:
            m = re.match(r"\s*[-–,e]?\s*(\d{1,2})(?=\s|$)(?!\s*[:.])", t[pos:])
            if not m or int(m[1]) != (d + timedelta(days=1)).day:
                break
            d, pos = d + timedelta(days=1), pos + m.end()
        out = [(out[0][0], d, out[0][2])]
    rest = "".join(" " if used[i] else c for i, c in enumerate(t))
    return out, rest


def day_from_layout(lines: list, today: date):
    """The day is a big number and the month a word somewhere near it: "22" over "dicembre", "26 27 28" beside "DICEMBRE"."""
    months = [(ln, m) for ln in lines for m in [re.fullmatch(rf"\W*({_MONTH})\W*({_YEAR})?\W*", fold(ln["text"]))] if m]
    numbers = [ln for ln in lines if re.fullmatch(rf"\W*{_DAY}\W*", ln["text"]) and ln.get("score", 1) >= 0.6]
    if not months or not numbers:
        return None
    ln, m = max(months, key=lambda x: x[0]["box"][3] - x[0]["box"][1])
    h = ln["box"][3] - ln["box"][1]
    size = lambda o: o["box"][3] - o["box"][1]  # noqa: E731
    near = [o for o in numbers if size(o) >= 0.75 * h and max(o["box"][1] - ln["box"][3], ln["box"][1] - o["box"][3]) < 1.5 * max(size(o), h)]
    if not near:
        return None
    big = max(size(o) for o in near)
    year = next((y[1] for o in lines for y in [re.fullmatch(rf"({_YEAR})", o["text"].strip())] if y), None)
    days = sorted({int(re.sub(r"\D", "", o["text"])) for o in near if size(o) >= 0.75 * big})
    if days[-1] - days[0] != len(days) - 1:
        days = [int(re.sub(r"\D", "", max(near, key=size)["text"]))]
    first, last = (_make_day(d, MONTHS[m[1]], m[2] or year, today) for d in (days[0], days[-1]))
    return (first, last, 0) if first and last else None


def _hm(s: str):
    m = re.match(r"^(\d{1,2})(?:\s*[:.,]\s*(\d\d))?$", s.strip())
    if not m or int(m[1]) > 24 or int(m[2] or 0) > 59:
        return None
    t = f"{int(m[1]) % 24:02d}:{int(m[2] or 0):02d}"
    return "23:59" if t == "00:00" else t  # in LUMI 00:00 means "time not given", and midnight belongs to the evening before


def find_times(rest: str) -> tuple:
    """(start, end) from the text without the days: "ore 21", "dalle 13 alle 17", "18:00 > 02:00", "start 22:00", "h19"."""
    t = re.sub(r"\+?\d[\d ]{7,}\d", " ", rest)          # phone numbers
    t = re.sub(r"(€|euro)\s*\d+([.,]\d+)?|\d+([.,]\d+)?\s*(€|euro)", " ", t)
    cands = []
    for m in re.finditer(rf"\b(?:dalle|da)(?: ore)?\s*({_TIME})\s*(?:alle|all'|a|fino alle|>|-|–)(?: ore)?\s*'?\s*({_TIME})(?!\s*(?:anni|\d))", t):
        cands.append((3, m.start(), _hm(m[1]), _hm(m[2])))
    for m in re.finditer(r"(\d{1,2}\s*[:.]\s*\d\d)\s*(?:>|-|–|/|alle)\s*(\d{1,2}(?:\s*[:.]\s*\d\d)?)\b", t):
        cands.append((3, m.start(), _hm(m[1]), _hm(m[2])))
    for m in re.finditer(rf"\b(?:start|inizio|si comincia|dalle|dae sas|ore|h|orario|a partire dalle|alle)(?: ore| alle)*\s*[:.]?\s*({_TIME})(?![\d%€])", t):
        before = t[max(0, m.start() - 34):m.start()]
        weak = re.search(r"(porte|fino|entro|promo|chiusura|ingresso (uomo|donna)[^.]*|free entry.*|bigliett\w+|prenot\w+|cena)\s*(si aprono |alle )?$", before)
        strong = m[0].startswith(("start", "inizio", "si comincia"))
        cands.append((4 if strong else 0 if weak else 2, m.start(), _hm(m[1]), None))
    for m in re.finditer(r"(?<![\d.,:/])([01]?\d|2[0-3])\s*[:.]\s*([0-5]\d)(?![\d.,:/]?\d)", t):
        cands.append((1, m.start(), _hm(f"{m[1]}:{m[2]}"), None))
    if re.search(r"\bsas ses de sero\b", t):
        cands.append((2, 0, "18:00", None))
    cands = [c for c in cands if c[2]]
    if not cands:
        return None, None
    every = cands
    top = max(c[0] for c in cands)
    if top >= 2:
        cands = [c for c in cands if c[0] >= min(top, 2)] if top < 4 else [c for c in cands if c[0] == 4]
    best = min(cands, key=lambda c: c[1])
    twin = next((c for c in every if c[2] == best[2] and c[3]), None)
    return best[2], (twin or best)[3]


# --------------------- Place ---------------------

def find_town(rows: list, header: list, caption: str, account=None) -> tuple:
    """(town, sure?) - the town written like an address or a date line counts more than one inside a sentence."""
    score = {}

    def add(name, pts):
        score[name] = score.get(name, 0) + pts

    for h in header:
        m = _TOWN_RX.fullmatch(re.sub(r",.*$", "", fold(h["text"])))
        if m:
            add(_TOWNS[m[1]], 6)
    for r in rows:
        t = fold(r["text"])
        for m in _TOWN_RX.finditer(t):
            k, name = m[1], _TOWNS[m[1]]
            before, after = t[:m.start()].rstrip(), t[m.end():]
            alone = len(re.sub(r"[^a-z]", "", t)) <= len(re.sub(r"[^a-z]", "", k)) + 3
            street = bool(_STREET.search(before)) or bool(re.search(r"\b\d+[a-z]?[,\s-]*(\d{5}[,\s-]*)?$", before))
            placed = before.endswith((",", "-", "/", "|", "·", "("))
            if k in _ALSO_WORDS and not (street or placed):
                continue
            pts = 5 if street else 4 if placed or alone else 3 if re.match(r"\s*[-,(|/]|\s*$", after) and len(t) < 40 else 1
            if re.search(r"\b(a|ad)$", before):
                pts = 4
            if re.search(r"(comune|comunu|citta|coro|corale|gruppo|maschere|associazione|provincia|loco)\b.{0,40}$", before):
                pts = 1 if not re.search(r"(comune|comunu|citta) (di|de)$", before) else 2
            add(name, pts)
    for m in _TOWN_RX.finditer(fold(caption)):
        if m[1] not in _ALSO_WORDS:
            before = fold(caption)[:m.start()].rstrip()
            add(_TOWNS[m[1]], 3 if before.endswith((",", " a", " ad")) else 1)
    if not score:
        for k in sorted(_TOWNS, key=len, reverse=True):  # fabrikcagliari, view_castelsardo
            if len(k) >= 4 and k not in _ALSO_WORDS and _tight(account or "").endswith(_tight(k)) and len(account) > len(k) + 2:
                return _TOWNS[k], True
        return None, False
    order = sorted(score.items(), key=lambda x: -x[1])
    return order[0][0], order[0][1] >= 3 and (len(order) == 1 or order[0][1] > order[1][1])


def town_of(address: str):
    """Town at the end of a stored address ("Via Lido 20, Alghero")."""
    found = [_TOWNS[m[1]] for m in _TOWN_RX.finditer(fold(re.sub(r"\([A-Z]{2}\)|\d{5}", "", address or "")))]
    return found[-1] if found else None


def _plain(t: str) -> str:
    return " " + re.sub(r"[^a-z0-9]+", " ", fold(t)).strip() + " "


def prepare_places(docs: list) -> list:
    """Places of the events already in LUMI, ready to be looked for in a text. First come first kept."""
    out, seen = [], set()
    for d in docs:
        name = _plain(d.get("location_name"))
        address = d.get("address_complete") or ""
        town = town_of(address) or town_of(d.get("location_name"))
        if (name, town) in seen or len(name) < 6 or name.strip() in _TOWNS or not town:
            continue
        seen.add((name, town))
        m = re.match(r"^((?:via|viale|corso|piazza|largo|vicolo|scalette|lungomare|piazzale)\s+[^,\d]{4,}?)\s*,?\s*(\d+)?(?:[/ ]?[a-z])?\s*(?:,|$)", fold(address))
        out.append({**d, "town": town, "_name": name, "_tight": _tight(name),
                    "_plain": name.strip() in _PLAIN or bool(re.match(r" (piazza|via|corso|largo|viale|piazzale|piazzetta) ", name)),
                    "_street": f"{_plain(m[1]).split()[-1]} {m[2]} " if m and m[2] else None})
    return out


def find_known_place(text: str, places: list, town, account=None):
    """A place LUMI already knows (from past events): its address is in the text, or its name is."""
    t, tight, acc = _plain(text), _tight(text), _tight(account or "")
    best, best_pts = None, 0
    for p in places:
        name, short, plain, pts = p["_name"], p["_tight"], p["_plain"], 0
        if name in t or (len(short) >= 9 and short in tight):
            pts = 3 if plain or len(short) < 6 else 6
        elif len(acc) >= 7 and not plain and len(short) >= 5 and (short in acc or acc in short):
            pts = 4
        if p["_street"] and " " + p["_street"] in t:
            pts += 5
        if not pts or (plain and p["town"] != town):
            continue
        if town:
            pts += 1 if p["town"] == town else -5
        pts += min(len(short), 30) / 100
        if pts > best_pts and pts >= 3:
            best, best_pts = p, pts
    return best


def find_address(rows: list):
    for r in rows:
        for part in [r["text"]] + [ln["text"] for ln in r["lines"]]:
            m = _STREET.search(part)
            if m and (m.start() < 14 or part[:m.start()].rstrip().endswith((",", "-", "–", "·", "|", ":"))):
                a = part[m.start():]
                a = re.split(r"\s+[-–·|]\s+(?=ingresso|tel|info|\d+ ?euro)|\s+(?:ingresso|info|tel|dalle|dalle ore|ore)\b", a, flags=re.I)[0]
                if " " not in a.strip(" .,-·|"):
                    continue  # "PIAZZA dalle 15": no name
                return re.sub(r"\s+", " ", a).strip(" .,-·|")[:80]
    return None


# --------------------- Title ---------------------

def nice(t: str) -> str:
    """CAPITALS -> normal writing, only when everything is in capitals."""
    t = re.sub(r"\s+", " ", re.sub(r"[★*•_~°|]+", " ", t)).strip(" -–·.,:;\"“”")
    letters = [c for c in t if c.isalpha()]
    if not letters or sum(c.isupper() for c in letters) < 0.8 * len(letters):
        return t
    small = {"di", "del", "della", "delle", "dei", "degli", "e", "a", "al", "alla", "alle", "in", "con", "per", "la", "le", "il", "lo", "i", "gli", "un",
             "una", "de", "sa", "su", "sos", "sas", "da", "dal", "dalle", "nel", "nella", "ed", "the", "of", "and"}
    words = t.lower().split(" ")
    out = []
    for i, w in enumerate(words):
        if re.fullmatch(r"dj|ss|ii|iii|iv|vi|vii|viii|ix|xx|xxiii|xxiv|xxv", w.strip(",.")):
            out.append(w.upper())
        elif i and w in small:
            out.append(w)
        else:
            out.append(re.sub(r"(^|['’(\-/&])([a-zà-ù])", lambda m: m[1] + m[2].upper(), w))
    return " ".join(out)


def _title_rows(rows: list, today: date, place_words: list) -> list:
    keep = []
    for r in rows:
        ls = [ln for ln in r["lines"] if ln.get("score", 1) >= 0.75]
        if not ls:
            continue
        text = " ".join(x["text"] for x in ls)
        f = fold(text)
        days, rest = find_days(text, today)
        rest = re.sub(rf"\b({_WD}|{_MONTH}|{_YEAR}|ore|start|dalle|alle|h)\b|[\d:.,>/|-]", " ", rest)
        letters = len(re.sub(r"[^a-z]", "", rest))
        if letters < 3 or _SPONSOR.search(text) or (_STREET.search(text) and not re.search(r"piazza$", f)):
            continue
        if (days and letters < 14) or re.search(r"\b(ore|h|start|tappa)\s*\d|\d{1,2}[:.]\d\d\b|\baltro$", f):
            continue
        if re.sub(r"\s*\([a-z]{2}\)$|^a ", "", f) in _TOWNS or f.endswith(("restaurant", "restaurant-club")) or any(_tight(f) == w for w in place_words):
            continue
        if re.fullmatch(r"(live|music|dj ?set|live music|free|special guest|sabato|domani!?|promemoria.*|questa sera|save the date|dal \w+ alla? \w+|sino al.*|fino al.*|"
                        r"presenta(no)?|visite? guidat[ae].*)", f):
            continue
        h = max(min(x["box"][3] - x["box"][1], (x["box"][2] - x["box"][0]) / max(2, len(x["text"])) * 2.6) for x in ls)
        keep.append({"text": text, "h": h, "y1": r["y1"], "y2": r["y2"]})
    return keep


def find_title(rows: list, today: date, place_words: list) -> str:
    """The biggest writing of the poster, with the lines of similar size next to it."""
    keep = _title_rows(rows, today, place_words)
    if not keep:
        return ""
    big = max(range(len(keep)), key=lambda i: keep[i]["h"] * min(1.0, 0.55 + len(keep[i]["text"]) / 30))
    group = [big]
    for step in (-1, 1):
        i = big + step
        while 0 <= i < len(keep) and len(group) < 4:
            near = keep[group[-1] if step == 1 else group[0]]
            gap = keep[i]["y1"] - near["y2"] if step == 1 else near["y1"] - keep[i]["y2"]
            if keep[i]["h"] < 0.55 * keep[big]["h"] or gap > 1.3 * max(keep[i]["h"], near["h"]):
                break
            group = group + [i] if step == 1 else [i] + group
            i += step
    text = " ".join(keep[i]["text"] for i in group)
    if len(text) < 7 and len(keep) > 1:  # "BAZ", "GIUDA": the next biggest line says more
        rest = [k for i, k in enumerate(keep) if i not in group and len(k["text"]) >= 5]
        if rest:
            text = f'{nice(text)} – {nice(max(rest, key=lambda k: k["h"])["text"])}'
    return nice(text)[:120]


# --------------------- Everything together ---------------------

def read_poster(lines: list, width: int, height: int, today: date, places: list = ()) -> dict:
    s = split_screen(lines, width, height)
    poster, caption = s["poster"], s["caption"]
    rows = _rows(poster)
    ptext = "\n".join(r["text"] for r in rows)
    ctext = re.sub(r"\s*\.{2,} ?altro$|\baltro$", "", " ".join(x["text"] for x in caption)).strip()
    warnings = []

    days, rest = find_days(ptext, today)
    cdays, crest = find_days(ctext, today)
    layout = None if days and len(days) > 1 else day_from_layout(poster, today)
    if layout and (not days or (days[0][0] == days[0][1] and (layout[0] <= days[0][0] <= layout[1]
                                or (layout[0].month, layout[0].year) == (days[0][0].month, days[0][0].year)))):
        days = [layout]
    # the caption, when it is open in full, is easier to read than the poster
    long_caption = len(ctext) > 220
    if (long_caption and cdays) or not days:
        days = cdays or days
    start = end = None
    named = set()  # the days written one by one, or a range short enough to be a programme
    if days:
        for a, b, _ in days:
            if (b - a).days <= 4:
                named |= {(a + timedelta(days=k)).isoformat() for k in range((b - a).days + 1)}
        first = days[0][0] if len({d[0] for d in days}) == 1 else min(d[0] for d in days)
        last = max(d[1] for d in days)
        start, end = first, last if last != first else None
        starts = sorted({d[0] for d in days})
        if len(starts) > 1 and not any(d[1] > d[0] for d in days):
            warnings.append("Più date: " + ", ".join(f"{d.day}/{d.month}" for d in starts[:8]))
    else:
        m = re.search(r"\bquesto weekend\b", fold(ptext + " " + ctext))
        if m:
            start = today + timedelta(days=(5 - today.weekday()) % 7 if today.weekday() < 6 else 0)
            end = start + timedelta(days=1) if start.weekday() == 5 else None
            warnings.append("Data ricavata da \"questo weekend\"")
        else:
            warnings.append("Manca la data")
    t1, t2 = find_times(rest)
    ct1, ct2 = find_times(crest)
    if (long_caption and ct1) or not t1:
        t1, t2 = ct1 or t1, ct2 if ct1 else t2
    if start and not t1:
        warnings.append("Manca l'orario")

    town, sure = find_town(rows, s["header"], ctext, s["account"])
    alltext = ptext + "\n" + ctext + "\n" + "\n".join(h["text"] for h in s["header"])
    known = find_known_place(alltext, places, town if sure else None, s["account"])
    address = find_address(rows) or find_address(_rows(caption))
    lat = lon = None
    if known:
        town = known.get("town") or town
        place, address = known["location_name"], known.get("address_complete") or address or town
        lat, lon = known.get("latitude"), known.get("longitude")
    else:
        place = None
        for r in rows + _rows(caption):
            for ln in r["lines"]:
                m = _VENUE.search(ln["text"])
                if m and len(ln["text"]) <= 60 and not _SPONSOR.search(ln["text"]) and not re.match(r"^\W*(dal|il|la|una?|nel)\b.{35,}", fold(ln["text"])):
                    place = re.split(r"\s*[|·]\s*(?=ore)|\s+-\s+(?=via|viale|piazza)|,\s*(?=via|viale)", ln["text"], flags=re.I)[0]
                    place = nice(re.sub(rf"\s*[-–·|,(]*\s*\b{re.escape(town or '§')}\b.*$", "", place, flags=re.I) or place)
                    break
            if place:
                break
        if not place:
            h = next((h["text"] for h in s["header"] if fold(h["text"]) not in _TOWNS and len(_tight(h["text"])) >= 4
                      and _tight(h["text"]) not in _tight(s["account"] or "").replace(_tight(town or "§"), "") + "sardegna" and "·" not in h["text"] and not h["text"].startswith(("I", "♫"))), None)
            place = h or address or town or ""
        if address and town and fold(town) not in fold(address):
            address = f"{address}, {town}"
        address = address or (f"{place}, {town}" if town and place and place != town else town or "")
    if re.search(r"candidat|cerchiamo .{0,20}(collaborator|volontar|personale)|\bbando\b", fold(alltext)):
        warnings.append("Sembra un annuncio, non un evento")
    if not town:
        warnings.append("Manca il paese")
    elif not sure and not known:
        warnings.append("Controlla il luogo")

    if place and town and fold(place) != fold(town):
        place = re.sub(rf"^{re.escape(town)}\s+|\s*[-–·|,(]+\s*{re.escape(town)}\b.*$", "", place, flags=re.I) or place
    place = re.sub(r"\s*\((ss|ca|nu|or|su|ot|og|vs|ci)\)", "", place or "", flags=re.I).strip() or town or ""  # "(SS)"
    place, address = nice(place), nice(address or "")
    ignore = [_tight(place), _tight(s["account"] or "")] + [_tight(h["text"]) for h in s["header"]]
    title = find_title(rows, today, [w for w in ignore if len(w) > 3])
    if not title:
        title = find_title(rows, today, [])
    if not title and ctext:
        title = nice(re.split(r"[.!?\n]", ctext)[0])[:90]
    if not title:
        warnings.append("Manca il titolo")

    low = fold(alltext)
    free = bool(re.search(r"ingresso (libero|gratuito)|free entry|ingressu liberu|entrata libera|gratuit[oa]\b", low)) and not re.search(r"lezione\s+di prova", low)
    price = None
    m = re.search(r"(?:ticket|ingresso|biglietto|euro|€)\s*(?:a |da )?(\d{1,3}(?:[.,]\d\d)?)\s*(?:€|euro)|(?:ticket|ingresso|biglietto)[^\d\n]{0,12}(?:€|euro)\s*(\d{1,3}(?:[.,]\d\d)?)", low)
    if m and not free:
        price = float((m[1] or m[2]).replace(",", "."))

    # writing to choose from when the title is wrong, biggest first
    options, seen = [], {_tight(title)}
    for r in sorted(_title_rows(rows, today, []), key=lambda k: -k["h"])[:12]:
        n = nice(r["text"])
        if _tight(n) not in seen and len(n) > 3:
            seen.add(_tight(n))
            options.append(n[:90])
    if long_caption:
        description = re.sub(r"\s*(#[\w]+\s*)+$", "", ctext)
    else:
        good = [ln["text"] for r in rows for ln in r["lines"]
                if ln.get("score", 1) >= 0.9 and len(ln["text"]) >= 9 and " " in ln["text"] and not re.search(
                    r"regione|con il (contributo|sostegno)|fondazione|comune di|assessorato|unpli|di sardegna$|pro loco$", ln["text"], re.I)]
        description = ". ".join(nice(x).rstrip(".") for x in good)
    # only this post: the screenshot can also show the end of the one before
    link, links = find_links(s["profile"], s["poster"] + s["caption"] if s["account"] else [ln for ln in lines if ln["box"][1] > height * 0.045])
    return {
        "title": title, "title_options": options[:8], "description": description[:1200].strip(),
        "date": start.isoformat() if start else None, "end_date": end.isoformat() if end else None,
        "time": t1, "end_time": t2, "place": place or "", "address": address or "", "town": town,
        "days": sorted(named) if len(named) > 1 else [],
        "latitude": lat, "longitude": lon, "is_free": free, "price": price, "account": s["account"],
        "link": link, "links": links,
        "crop": s["crop"], "has_poster": s["crop"][1] - s["crop"][0] > height * 0.25 and len(poster) > 0, "warnings": warnings,
        "text": (ptext + "\n" + ctext).strip()[:4000],
    }
