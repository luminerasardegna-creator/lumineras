"""Pictures of the weekly recap for Instagram: soft colours, a small Sardinian landscape on top, the events written large.

"post" is 1080x1350: a carousel of at most MAX_PAGES pictures that opens with a cover. Instagram often cuts it to a square
when it is uploaded, so everything that must be read stays between SAFE_TOP and SAFE_END: above there is only sky, below only
the signature. In the grid of the profile a post is cut again to 3:4: of a square only the columns from GRID_X0 to GRID_X1 are
left, with the number of views written over the bottom left corner and an icon in the top right one. The cover keeps its words
clear of all that. "story" is 1080x1920 with room for Instagram's buttons and for the link sticker, and has no cover.
Fonts and logo are the ones of story_card.py.
"""
import io
import math
from datetime import date
from functools import lru_cache

from story_card import ASSETS, _balanced, _dashed_box, _wrap

SIZES = {"post": (1080, 1350), "story": (1080, 1920)}
MAX_PAGES = 10
SAFE_TOP, SAFE_END = 135, 1215  # the central square of a post
GRID_X0, GRID_X1 = 135, 945  # what the profile grid shows of that square
VIEWS = (135, 1105, 500, 1215)  # where the grid writes the number of views
ICON = (785, 175, 905, 290)  # and its icon for a post with more pictures
W, MARGIN, TIME_W = 1080, 66, 158
TEXT_W = W - MARGIN * 2 - TIME_W

CREAM, STRIPE = "#FCF4E3", "#F7ECD5"
SKY, SUN = "#D5E6E3", "#F4C95D"
HILL_FAR, HILL_MID, HILL_NEAR = "#B9D2C4", "#93BAA5", "#6FA08A"
STONE, STONE_DARK, STONE_LIGHT = "#CDB699", "#B0977A", "#E2D0B6"
ROOF, WALL_A, WALL_B, WALL_C = "#D08A6B", "#F3DFC1", "#EBC9A8", "#E6D6B8"
SEA, SEA_LIGHT = "#9CC7CB", "#BEDCDC"
BRICK, GREEN, INK, SOFT = "#B5452C", "#1F6B57", "#24332C", "#5F6F66"

MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
WEEKDAYS = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]

CITIES = {"Sassari", "Cagliari", "Nuoro", "Oristano", "Carbonia", "Iglesias", "Tempio Pausania", "Quartu Sant'Elena", "Ozieri", "Macomer"}
SEASIDE = {"Alghero", "Olbia", "Stintino", "Castelsardo", "Bosa", "La Maddalena", "Porto Torres", "Arzachena", "Palau", "Golfo Aranci", "San Teodoro",
           "Budoni", "Santa Teresa Gallura", "Tortolì", "Bari Sardo", "Baunei", "Dorgali", "Orosei", "Siniscola", "Posada", "Villasimius", "Muravera",
           "Pula", "Teulada", "Sant'Antioco", "Carloforte", "Calasetta", "Portoscuso", "Cabras", "Sorso", "Valledoria", "Badesi", "Aglientu",
           "Loiri Porto San Paolo", "Villaputzu", "Castiadas", "Domus de Maria", "Sarroch", "Capoterra", "Buggerru", "Gallura", "Ogliastra"}


@lru_cache(maxsize=64)
def _font(name: str, size: int):
    from PIL import ImageFont
    return ImageFont.truetype(str(ASSETS / name), size)


def _title_font(size):
    return _font("Gelasio-SemiBoldItalic.ttf", size)


def _bold(size):
    return _font("Poppins-Bold.ttf", size)


def _regular(size):
    return _font("Poppins-Regular.ttf", size)


def _measure():
    from PIL import Image, ImageDraw
    return ImageDraw.Draw(Image.new("RGB", (8, 8)))


# --------------------- text ---------------------

def day_label(iso):
    if not iso:
        return "Tutta la settimana"
    d = date.fromisoformat(iso)
    return f"{WEEKDAYS[d.weekday()]} {d.day} {MONTHS[d.month - 1]}"


def _place(e: dict, kind: str) -> str:
    place, town = e.get("place") or "", e.get("town") or ""
    if kind == "comune":
        for tail in (f", {town}", f" - {town}"):
            if place.lower().endswith(tail.lower()):
                place = place[: -len(tail)]
        place = "" if place.lower() == town.lower() else place
    elif town and town.lower() not in place.lower():
        place = f"{place}, {town}" if place else town
    place = place[:1].upper() + place[1:]
    if e.get("day") and e.get("until"):
        d = date.fromisoformat(e["until"])
        place = f"{place} · fino al {d.day} {MONTHS[d.month - 1]}".strip(" ·")
    return place


F_DAY, F_EV, F_TIME, F_PLACE = 54, 41, 38, 30
LH_DAY, LH_EV, LH_PLACE, GAP, GAP_DAY = 78, 50, 42, 24, 22


def _event_block(dr, e: dict, kind: str) -> dict:
    lines = _balanced(dr, e["title"], _bold(F_EV), TEXT_W, 2)
    place = _place(e, kind)
    place = _wrap(dr, place, _regular(F_PLACE), TEXT_W, 1)[0] if place else ""
    until = None
    if not e.get("day") and e.get("until"):
        d = date.fromisoformat(e["until"])
        until = f"{d.day} {MONTHS[d.month - 1][:3]}"
    return {"type": "event", "time": e.get("time") or "", "until": until, "lines": lines, "place": place, "instagram": e.get("instagram") or [],
            "h": len(lines) * LH_EV + (LH_PLACE if place else 0) + GAP}


def _head_h(kind: str, first: bool) -> int:
    if kind == "post":
        return 312
    return 572 if first else 370


def _bottom(kind: str) -> int:
    return SIZES[kind][1] - 420 if kind == "story" else SAFE_END - 8


def _paginate(dr, data: dict, size: str, per_day: int) -> list:
    pages, cur, y = [], [], _head_h(size, True)
    days = {}
    for e in data["events"]:
        days.setdefault(e["day"], []).append(e)

    def new_page():
        nonlocal cur, y
        pages.append(cur)
        cur, y = [], _head_h(size, False)

    for day, evs in days.items():
        shown = evs
        if len(evs) > per_day:  # the ones with a poster of their own first, then back in the order of the day
            best = sorted(range(len(evs)), key=lambda i: (not evs[i].get("image_url"), i))[:per_day]
            shown = [evs[i] for i in sorted(best)]
        head = {"type": "day", "text": day_label(day), "h": LH_DAY}
        blocks = [_event_block(dr, e, data["kind"]) for e in shown]
        rest = len(evs) - len(shown)
        if rest:
            blocks.append({"type": "more", "text": f"+ altri {rest} su LUMI" if rest > 1 else "+ un altro su LUMI", "h": 62})
        if cur and y + GAP_DAY + LH_DAY + blocks[0]["h"] > _bottom(size):
            new_page()
        if cur:
            y += GAP_DAY
            head = {**head, "gap": GAP_DAY}
        cur.append(head)
        y += LH_DAY
        for b in blocks:
            if y + b["h"] - GAP > _bottom(size):
                new_page()
                cur.append({"type": "day", "text": day_label(day), "h": LH_DAY})
                y += LH_DAY
            cur.append(b)
            y += b["h"]
    if cur:
        pages.append(cur)
    return pages


def pages_of(data: dict, size: str) -> list:
    """The events laid out on pictures, after the cover in a post.
    When they are too many, every day keeps its first ones and says how many are left."""
    if not data["events"]:
        return []
    cover = [[{"type": "cover", "h": 0}]] if size == "post" else []
    room = MAX_PAGES - len(cover)
    dr = _measure()
    most = max((sum(1 for x in data["events"] if x["day"] == d) for d in {e["day"] for e in data["events"]}), default=0)
    pages = _paginate(dr, data, size, max(most, 1))
    if len(pages) <= room:
        return cover + pages
    lo, hi = 1, most  # the most events a day can keep
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if len(_paginate(dr, data, size, mid)) <= room:
            lo = mid
        else:
            hi = mid
    return cover + _paginate(dr, data, size, lo)


def tags_of(pages: list) -> list:
    """For each picture, the Instagram profiles of the events drawn on it."""
    return [list(dict.fromkeys(h for b in page for h in b.get("instagram", []))) for page in pages]


# --------------------- landscape ---------------------

def _hills(d, y, amp, color, w, h, seed, k):
    pts = [(0, h)]
    for x in range(0, w + 1, 8 * k):
        t = x / w
        pts.append((x, y + amp * (math.sin(t * 5.1 + seed) * 0.6 + math.sin(t * 11.3 + seed * 2.1) * 0.3)))
    d.polygon(pts + [(w, h)], fill=color)


def _nuraghe(d, cx, base, s):
    """A nuraghe: a truncated cone of dry stones, with its low door."""
    top, bot, hh = 62 * s, 104 * s, 150 * s
    d.polygon([(cx - bot, base), (cx - top, base - hh), (cx + top, base - hh), (cx + bot, base)], fill=STONE)
    d.polygon([(cx + 26 * s, base), (cx + 20 * s, base - hh), (cx + top, base - hh), (cx + bot, base)], fill=STONE_DARK)
    rows = 7
    for r in range(rows):
        y0 = base - hh * (r + 1) / rows
        half = bot - (bot - top) * (r + 1) / rows
        d.line([(cx - half, y0), (cx + half, y0)], fill=STONE_LIGHT, width=max(1, int(2.4 * s)))
        step = half * 2 / 6
        for i in range(1, 6):
            x = cx - half + step * (i + (0.5 if r % 2 else 0))
            if x < cx + half - 4 * s:
                d.line([(x, y0), (x, y0 + hh / rows)], fill=STONE_LIGHT, width=max(1, int(2 * s)))
    d.rectangle([cx - top - 8 * s, base - hh - 14 * s, cx + top + 8 * s, base - hh], fill=STONE_DARK)
    d.polygon([(cx - 20 * s, base), (cx - 13 * s, base - 48 * s), (cx + 13 * s, base - 48 * s), (cx + 20 * s, base)], fill="#6E5B47")


def _houses(d, x0, base, s, count, seed=0):
    walls, x = [WALL_A, WALL_B, WALL_C], x0
    for i in range(count):
        w, h = (58 + (i * 37 + seed * 11) % 34) * s, (70 + (i * 53 + seed * 17) % 74) * s
        d.rectangle([x, base - h, x + w, base], fill=walls[(i + seed) % 3])
        d.polygon([(x - 6 * s, base - h), (x + w / 2, base - h - 24 * s), (x + w + 6 * s, base - h)], fill=ROOF)
        for r in range(int(h // (38 * s))):
            for c in (0.28, 0.72):
                wx, wy = x + w * c, base - h + 16 * s + r * 36 * s
                d.rectangle([wx - 6 * s, wy, wx + 6 * s, wy + 17 * s], fill="#8FA79B")
        x += w + 3 * s
    return x


def _houses_width(s, count, seed=0):
    return sum((58 + (i * 37 + seed * 11) % 34) * s + 3 * s for i in range(count))


def _dome(d, cx, base, s):
    d.rectangle([cx - 70 * s, base - 120 * s, cx + 70 * s, base], fill=WALL_A)
    d.rectangle([cx - 46 * s, base - 160 * s, cx + 46 * s, base - 120 * s], fill=WALL_C)
    d.pieslice([cx - 52 * s, base - 218 * s, cx + 52 * s, base - 104 * s], 180, 360, fill="#8DB3A0")
    d.rectangle([cx - 9 * s, base - 238 * s, cx + 9 * s, base - 214 * s], fill=WALL_C)
    d.line([(cx, base - 262 * s), (cx, base - 238 * s)], fill=STONE_DARK, width=int(4 * s))
    d.line([(cx - 8 * s, base - 253 * s), (cx + 8 * s, base - 253 * s)], fill=STONE_DARK, width=int(4 * s))
    for c in (-42, 0, 42):
        d.pieslice([cx + (c - 12) * s, base - 88 * s, cx + (c + 12) * s, base - 64 * s], 180, 360, fill="#8FA79B")
        d.rectangle([cx + (c - 12) * s, base - 76 * s, cx + (c + 12) * s, base - 36 * s], fill="#8FA79B")


def _boat(d, x, y, s):
    d.polygon([(x - 34 * s, y), (x + 34 * s, y), (x + 22 * s, y + 15 * s), (x - 24 * s, y + 15 * s)], fill=ROOF)
    d.polygon([(x - 2 * s, y - 6 * s), (x - 2 * s, y - 74 * s), (x - 32 * s, y - 6 * s)], fill="#FFFDF6")
    d.polygon([(x + 4 * s, y - 6 * s), (x + 4 * s, y - 60 * s), (x + 28 * s, y - 6 * s)], fill="#F6E3C6")


def _lights(d, w, y, k):
    """A string of small party lights, for the Christmas weeks."""
    cols = [SUN, "#E08A6A", "#FFFDF6", "#7FB39B"]
    spans, i = 4, 0
    for s in range(spans):
        x0, x1 = w * s / spans, w * (s + 1) / spans
        pts = [(x0 + (x1 - x0) * t / 24, y + 46 * k * math.sin(math.pi * t / 24)) for t in range(25)]
        d.line(pts, fill="#7E9A8D", width=int(2.5 * k), joint="curve")
        for t in range(3, 24, 6):
            x, yy = pts[t]
            d.rectangle([x - 4 * k, yy, x + 4 * k, yy + 8 * k], fill="#7E9A8D")
            d.ellipse([x - 9 * k, yy + 6 * k, x + 9 * k, yy + 28 * k], fill=cols[i % 4])
            i += 1


def _olive(d, w, k):
    """An olive branch hanging from the top right corner."""
    x0, y0, x1, y1 = w + 10 * k, -10 * k, w - 250 * k, 84 * k
    d.line([(x0, y0), ((x0 + x1) / 2, 26 * k), (x1, y1)], fill="#8A7A5C", width=int(5 * k), joint="curve")
    for i in range(11):
        t = i / 11
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 12 * k * math.sin(t * 3)
        for side in (-1, 1):
            a = math.radians(160 + side * 48)
            ex, ey = x + math.cos(a) * 46 * k, y - math.sin(a) * 46 * k
            nx, ny = -math.sin(a) * 8 * k, -math.cos(a) * 8 * k
            mx, my = (x + ex) / 2, (y + ey) / 2
            d.polygon([(x, y), (mx + nx, my + ny), (ex, ey), (mx - nx, my - ny)], fill="#7FA083" if side > 0 else "#98B596")


def _scene(name: str, h: int, first: bool, festive: bool, top: int):
    """The band at the top of a picture, drawn double size and reduced so that the edges are smooth."""
    from PIL import Image, ImageDraw
    k = 2
    w, hh = W * k, h * k
    img = Image.new("RGB", (w, hh), SKY)
    d = ImageDraw.Draw(img)
    base = hh - 40 * k
    s = k * (1.0 if first else 0.62)
    r = 118 * s
    sx, sy = w - (330 if first else 250) * k, base - (225 if first else 120 if top else 165) * k
    d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=SUN)
    _hills(d, base - 66 * s, 34 * s, HILL_FAR, w, hh, 0.6, k)
    if name in SEASIDE:
        d.rectangle([0, base - 34 * s, w, hh], fill=SEA)
        for i in range(9):
            x = (i * 263 + 60) % 1080 * k
            y = base - 22 * s + (i % 3) * 13 * s
            d.line([(x, y), (x + 74 * k, y)], fill=SEA_LIGHT, width=int(3 * k))
        _hills(d, base - 8 * s, 18 * s, HILL_MID, int(w), hh, 2.4, k)
        _houses(d, w - 330 * s / 1.0, base + 12 * s, s, 3, 1)
        _nuraghe(d, w - 78 * s, base + 16 * s, s * 0.8)
        _boat(d, w - 470 * s, base - 22 * s, s)
    elif name in CITIES:
        _hills(d, base - 24 * s, 20 * s, HILL_MID, w, hh, 1.9, k)
        x = _houses(d, w - 480 * s, base + 16 * s, s, 3, 2)
        _houses(d, x + 118 * s, base + 16 * s, s, 2, 4)
        _dome(d, x + 62 * s, base + 16 * s, s)
    else:
        _hills(d, base - 30 * s, 30 * s, HILL_MID, w, hh, 1.2, k)
        _nuraghe(d, w - 190 * s, base + 16 * s, s * 1.25)
    _hills(d, base + 6 * k, 12 * k, HILL_NEAR, w, hh, 3.4, k)
    _hills(d, base + 22 * k, 9 * k, CREAM, w, hh, 0.9, k)
    if first and festive:
        _lights(d, w, (top + 4) * k, k)
    elif first:
        _olive(d, w, k)
    return img.resize((W, h), Image.LANCZOS)


def _cover_scene(name: str, festive: bool):
    """The whole cover: a wide sky for the words and, below them, the landscape of the zone, with its symbol in the middle."""
    from PIL import Image, ImageDraw
    k = 2
    w, h = W * k, SIZES["post"][1] * k
    img = Image.new("RGB", (w, h), SKY)
    d = ImageDraw.Draw(img)
    s, base, mid = 1.2 * k, 1066 * k, w / 2
    sx, sy, r = mid + 150 * k, 905 * k, 150 * k
    d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=SUN)
    _hills(d, base - 88 * s, 34 * s, HILL_FAR, w, h, 0.6, k)
    if name in SEASIDE:
        d.rectangle([0, base - 62 * s, w, h], fill=SEA)
        for i in range(12):
            x, y = (i * 263 + 60) % 1080 * k, base - 50 * s + (i % 4) * 13 * s
            d.line([(x, y), (x + 84 * k, y)], fill=SEA_LIGHT, width=4 * k)
        _hills(d, base - 2 * s, 14 * s, HILL_MID, w, h, 2.4, k)
        _boat(d, 270 * k, base - 34 * s, s * 1.4)
        _boat(d, 70 * k, base - 46 * s, s * 0.8)
        _houses(d, 455 * k, base + 14 * s, s * 1.1, 4, 1)
        _nuraghe(d, 885 * k, base + 18 * s, s * 0.8)
    elif name in CITIES:
        _hills(d, base - 40 * s, 24 * s, HILL_MID, w, h, 1.9, k)
        side = 74 * s  # half of the church
        _houses(d, mid - side - _houses_width(s, 5, 2), base + 16 * s, s, 5, 2)
        _houses(d, mid + side + 3 * s, base + 16 * s, s, 5, 4)
        _dome(d, mid, base + 16 * s, s)
    else:
        _hills(d, base - 40 * s, 30 * s, HILL_MID, w, h, 1.2, k)
        _houses(d, 150 * k, base + 14 * s, s * 0.8, 3, 1)
        _nuraghe(d, mid + 40 * k, base + 18 * s, s * 1.45)
        _houses(d, 785 * k, base + 14 * s, s * 0.7, 2, 4)
    _hills(d, base + 12 * k, 14 * k, HILL_NEAR, w, h, 3.4, k)
    _hills(d, base + 44 * k, 10 * k, GREEN, w, h, 0.9, k)
    if festive:
        _lights(d, w, 18 * k, k)
        _lights(d, w, (SAFE_TOP + 6) * k, k)
    else:
        _olive(d, w, k * 1.5)
    return img.resize(SIZES["post"], Image.LANCZOS)


def _cover(data: dict, festive: bool, words: list = None):
    """The picture that opens the carousel: where, when, how many events, and the invitation to swipe.
    `words`, if given, receives the box of everything written, for the tests."""
    from PIL import Image, ImageDraw
    img = _cover_scene(data["name"], festive)
    dr = ImageDraw.Draw(img)
    boxes = words if words is not None else []
    mid, room = W / 2, GRID_X1 - GRID_X0 - 60

    def write(y, text, font, fill):
        boxes.append(dr.textbbox((mid, y), text, font=font, anchor="mm"))
        dr.text((mid, y), text, font=font, fill=fill, anchor="mm")

    y = SAFE_TOP + 112
    write(y, "Eventi della settimana", _bold(41), GREEN)  # short: the icon of the grid is on its right
    size = 200
    while size > 60:  # on one line if it stays large, otherwise on two
        lines = _wrap(dr, data["name"], _title_font(size), room, 3)
        if not any(ln.endswith("…") for ln in lines) and (len(lines) == 1 and size >= 112 or len(lines) == 2 and size <= 124):
            break
        size -= 4
    f, y = _title_font(size), y + 40 + (12 if len(lines) == 2 else 0)
    for ln in _balanced(dr, data["name"], f, room, 2):
        write(y + size * 0.58, ln, f, BRICK)
        y += size * 1.06
    y += size * 0.16 + 60
    fd = _bold(48)
    half = dr.textlength(data["dates"], font=fd) / 2 + 36
    dr.rounded_rectangle([mid - half, y - 44, mid + half, y + 44], radius=44, fill=BRICK)
    write(y, data["dates"], fd, CREAM)
    n = len(data["events"])
    write(y + 82, f"{n} appuntamenti" if n > 1 else "1 appuntamento", _bold(42), INK)

    # the arrow stays on the right: on the left the grid writes the views
    cy, x1, ft = 1160, GRID_X1 - 30, _bold(36)
    x0 = x1 - dr.textlength("Scorri", font=ft) - 136
    boxes.append((x0, cy - 38, x1, cy + 38))
    dr.rounded_rectangle([x0, cy - 38, x1, cy + 38], radius=38, fill=SUN)
    dr.text((x0 + 34, cy), "Scorri", font=ft, fill=INK, anchor="lm")
    ax = x1 - 34
    dr.line([(ax - 48, cy), (ax, cy)], fill=INK, width=6)
    dr.line([(ax - 18, cy - 17), (ax, cy), (ax - 18, cy + 17)], fill=INK, width=6, joint="curve")

    # signature: only in the whole picture
    logo = Image.open(ASSETS / "logo.png").convert("RGBA")
    logo.thumbnail((58, 58))
    cy, fs = 1276, _bold(32)
    x0 = mid - (100 + dr.textlength("@luminerasardegna", font=fs)) / 2
    dr.ellipse([x0, cy - 40, x0 + 80, cy + 40], fill=CREAM)
    img.paste(logo, (int(x0 + 40 - logo.width / 2), int(cy - logo.height / 2)), logo)
    dr.text((x0 + 100, cy), "@luminerasardegna", font=fs, fill=CREAM, anchor="lm")
    return img


# --------------------- one picture ---------------------

def _fit_name(dr, name: str, width: int, size: int):
    """The name of the zone as large as it fits, on one line or two."""
    while size > 44:
        f = _title_font(size)
        lines = _wrap(dr, name, f, width, 3)
        if (len(lines) == 1 or (len(lines) == 2 and size <= 76)) and all(dr.textlength(ln, font=f) <= width and not ln.endswith("…") for ln in lines):
            return f, lines
        size -= 4
    return _title_font(size), _wrap(dr, name, _title_font(size), width, 2)


def render_page(data: dict, pages: list, index: int, size: str = "post") -> bytes:
    from PIL import Image, ImageDraw
    width, height = SIZES[size]
    first, story = index == 0, size == "story"
    top = 120 if story else 0
    day0 = data["first"]
    festive = day0.month == 12 or (day0.month == 1 and day0.day <= 6)
    if pages[index][0]["type"] == "cover":
        return _jpeg(_cover(data, festive))
    img = Image.new("RGB", (width, height), CREAM)
    dr = ImageDraw.Draw(img)
    for x in range(-height, width, 34):  # thin slanting lines, like paper
        dr.line([(x, height), (x + height * 2, 0)], fill=STRIPE, width=3)
    band = _head_h(size, first) - 34
    img.paste(_scene(data["name"], band, first, festive, top), (0, 0))

    # heading
    y = top + (92 if first else 58) if story else SAFE_TOP + 11
    if first:
        dr.text((MARGIN, y), "Gli eventi della settimana", font=_bold(34), fill=GREEN)
        f, lines = _fit_name(dr, data["name"], 560, 104)
        y += 44
        for ln in lines:
            dr.text((MARGIN, y), ln, font=f, fill=BRICK)
            y += int(f.size * 1.08)
        y += 14
        dr.rectangle([MARGIN, y, MARGIN + 210, y + 7], fill=BRICK)
        dr.text((MARGIN, y + 16), data["dates"], font=_bold(38), fill=INK)
    else:
        f, lines = _fit_name(dr, data["name"], 640, 56 if story else 50)
        dr.text((MARGIN, y), " ".join(lines), font=f, fill=BRICK)
        dr.text((MARGIN, y + int(f.size * (1.25 if story else 1.16))), data["dates"], font=_bold(28), fill=INK)

    # events
    y = _head_h(size, first)
    x_txt = MARGIN + TIME_W
    blocks = pages[index]
    # a picture that is not full spreads its events a little, instead of leaving all the space at the end
    free = _bottom(size) - y - sum(b["h"] + b.get("gap", 0) for b in blocks) + GAP
    air = 0 if story else max(0, min(26, free // max(len(blocks) - 1, 1)))
    for i, b in enumerate(blocks):
        if b["type"] == "day":
            y += b.get("gap", 0)
            dr.text((MARGIN, y), b["text"], font=_title_font(F_DAY), fill=BRICK)
        elif b["type"] == "more":
            dr.text((x_txt, y), b["text"], font=_bold(32), fill=BRICK)
        else:
            if b["time"]:
                dr.text((MARGIN, y + 3), b["time"], font=_bold(F_TIME), fill=INK)
            elif b["until"]:
                dr.text((MARGIN, y + 1), "fino al", font=_regular(26), fill=SOFT)
                dr.text((MARGIN, y + 32), b["until"], font=_bold(34), fill=INK)
            else:
                dr.ellipse([MARGIN + 6, y + 20, MARGIN + 24, y + 38], fill=SUN)
            yy = y
            for ln in b["lines"]:
                dr.text((x_txt, yy), ln, font=_bold(F_EV), fill=GREEN)
                yy += LH_EV
            if b["place"]:
                dr.text((x_txt, yy + 2), b["place"], font=_regular(F_PLACE), fill=SOFT)
            if not story and i + 1 < len(blocks) and blocks[i + 1]["type"] != "day":
                ly = y + b["h"] - GAP // 2 + air // 2
                dr.line([(x_txt, ly), (W - MARGIN, ly)], fill="#EBDDC2", width=2)
        y += b["h"] + (air if b["type"] != "day" else 0)

    # a last picture that is almost empty invites to save the post and to pass it on
    if not story and index == len(pages) - 1 and SAFE_END - y > 330:
        y0, y1 = SAFE_END - 222, SAFE_END - 22
        dr.rounded_rectangle([MARGIN, y0, W - MARGIN, y1], radius=40, fill=GREEN)
        dr.text((W / 2, y0 + 68), "Salva il post per la settimana", font=_bold(42), fill=CREAM, anchor="mm")
        dr.text((W / 2, y0 + 130), "e mandalo a chi viene con te", font=_bold(36), fill=SUN, anchor="mm")

    # foot
    n = f"{index + 1}/{len(pages)}" if len(pages) > 1 else ""
    logo = Image.open(ASSETS / "logo.png").convert("RGBA")
    logo.thumbnail((78, 82))
    if story:
        fy = height - 392
        dr.rectangle([MARGIN, fy, W - MARGIN, fy + 4], fill="#E3C9A6")
        cta = "Tutti gli eventi su LUMI"
        dr.text(((W - dr.textlength(cta, font=_bold(34))) / 2, fy + 18), cta, font=_bold(34), fill=GREEN)
        _dashed_box(dr, (270, fy + 76, W - 270, fy + 176), GREEN)
        hint = "LINK A LUMI"
        dr.text(((W - dr.textlength(hint, font=_bold(28))) / 2, fy + 107), hint, font=_bold(28), fill="#8FB8A3")
        img.paste(logo, (MARGIN, fy + 84), logo)
        dr.text((W - MARGIN - dr.textlength(n, font=_bold(32)), fy + 104), n, font=_bold(32), fill=BRICK)
    else:
        fy = height - 108
        dr.rectangle([MARGIN, fy, W - MARGIN, fy + 4], fill="#E3C9A6")
        img.paste(logo, (MARGIN, fy + 15), logo)
        dr.text((MARGIN + 96, fy + 16), "Tutti gli eventi su LUMI", font=_bold(30), fill=GREEN)
        dr.text((MARGIN + 96, fy + 55), "@luminerasardegna", font=_regular(26), fill=SOFT)
        dr.text((W - MARGIN - dr.textlength(n, font=_bold(34)), fy + 32), n, font=_bold(34), fill=BRICK)
    return _jpeg(img)


def _jpeg(img) -> bytes:
    out = io.BytesIO()
    img.save(out, "JPEG", quality=92)
    return out.getvalue()
