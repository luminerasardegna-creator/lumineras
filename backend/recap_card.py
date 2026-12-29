"""Pictures of the weekly recap for Instagram: bright colour blocks, the island with its lights, the events written large.

"post" is 1080x1350: a carousel of at most MAX_PAGES pictures that opens with a cover. Instagram often cuts it to a square
when it is uploaded, so everything that must be read stays between SAFE_TOP and SAFE_END: above there is only colour, below only
the signature. In the grid of the profile a post is cut again to 3:4: of a square only the columns from GRID_X0 to GRID_X1 are
left, with the number of views written over the bottom left corner and an icon in the top right one. The cover keeps its words
clear of all that. "story" is 1080x1920 with room for Instagram's buttons and for the link sticker, and has no cover.
Colours, fonts and maps are in fluo.py.
"""
from datetime import date

from fluo import (CYAN, FUCHSIA, GREEN, LAMP, LIME, NIGHT, PAPER, RULE, SOFT, VIOLET, WHITE, bold as _bold, bulbs, island, jpeg, lights_of,
                  regular as _regular, seal, title as _title_font, zone_view)
from story_card import _balanced, _dashed_box, _wrap

SIZES = {"post": (1080, 1350), "story": (1080, 1920)}
MAX_PAGES = 10
SAFE_TOP, SAFE_END = 135, 1215  # the central square of a post
GRID_X0, GRID_X1 = 135, 945  # what the profile grid shows of that square
VIEWS = (135, 1105, 500, 1215)  # where the grid writes the number of views
ICON = (785, 175, 905, 290)  # and its icon for a post with more pictures
W, MARGIN, TIME_W = 1080, 66, 158
TEXT_W = W - MARGIN * 2 - TIME_W

DAY_COLORS = [FUCHSIA, VIOLET, GREEN]

MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
WEEKDAYS = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]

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


F_DAY, F_EV, F_TIME, F_PLACE = 48, 41, 38, 30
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


# --------------------- cover ---------------------

PANEL = 762  # where the block with the words ends and the map begins


def _cover_scene(data: dict, festive: bool):
    """The cover without words: a lime block on top, then the map of the zone with a light for every town with events."""
    from PIL import Image
    w, h = SIZES["post"]
    img = Image.new("RGB", (w, h), LIME)
    view, star = zone_view(data)
    whole = data["name"] == "Sardegna"
    if whole:
        view = (view[0], view[1], 2.9)
    m = island((w, h - PANEL), (view[0], view[1], view[2] * (1 if whole else 0.8)), lights_of(data.get("lights") or data["events"]), star,
               at=(0.5, 0.44 if star or whole else 0.5))
    img.paste(m, (0, PANEL))
    img.paste(VIOLET, (0, PANEL - 8, w, PANEL))
    if festive:
        bulbs(img, 8)
    return img


def _cover(data: dict, festive: bool, words: list = None):
    """The picture that opens the carousel: where, when, how many events, and the invitation to swipe.
    `words`, if given, receives the box of everything written, for the tests."""
    from PIL import ImageDraw
    img = _cover_scene(data, festive)
    dr = ImageDraw.Draw(img)
    boxes = words if words is not None else []
    mid, room = W / 2, GRID_X1 - GRID_X0 - 60

    def write(y, text, font, fill):
        boxes.append(dr.textbbox((mid, y), text, font=font, anchor="mm"))
        dr.text((mid, y), text, font=font, fill=fill, anchor="mm")

    y = SAFE_TOP + 112
    write(y, "Eventi della settimana", _bold(41), VIOLET)  # short: the icon of the grid is on its right
    size = 236
    while size > 60:  # on one line if it stays large, otherwise on two
        lines = _wrap(dr, data["name"], _title_font(size), room, 3)
        if not any(ln.endswith("…") for ln in lines) and (len(lines) == 1 and size >= 112 or len(lines) == 2 and size <= 106):
            break
        size -= 4
    f, y = _title_font(size), y + 56 - (6 if len(lines) == 2 else 0)
    for ln in _balanced(dr, data["name"], f, room, 2):
        write(y + size * 0.56, ln, f, NIGHT)
        y += size * (1.21 if len(lines) == 2 else 1.0)
    y += size * 0.16 + 60
    fd = _bold(48)
    half = dr.textlength(data["dates"], font=fd) / 2 + 36
    dr.rounded_rectangle([mid - half, y - 44, mid + half, y + 44], radius=44, fill=FUCHSIA)
    write(y, data["dates"], fd, WHITE)
    n = len(data["events"])
    write(y + 82, f"{n} appuntamenti" if n > 1 else "1 appuntamento", _bold(42), NIGHT)

    # the arrow stays on the right: on the left the grid writes the views
    cy, x1, ft = 1160, GRID_X1 - 30, _bold(36)
    x0 = x1 - dr.textlength("Scorri", font=ft) - 136
    boxes.append((x0, cy - 38, x1, cy + 38))
    dr.rounded_rectangle([x0, cy - 38, x1, cy + 38], radius=38, fill=FUCHSIA)
    dr.text((x0 + 34, cy), "Scorri", font=ft, fill=WHITE, anchor="lm")
    ax = x1 - 34
    dr.line([(ax - 48, cy), (ax, cy)], fill=WHITE, width=6)
    dr.line([(ax - 18, cy - 17), (ax, cy), (ax - 18, cy + 17)], fill=WHITE, width=6, joint="curve")

    # signature: only in the whole picture
    cy, fs = 1276, _bold(32)
    x0 = mid - (100 + dr.textlength("@luminerasardegna", font=fs)) / 2
    dr.rounded_rectangle([x0 - 8, cy - 44, x0 + 132 + dr.textlength("@luminerasardegna", font=fs), cy + 44], radius=44, fill=WHITE)
    seal(img, x0 + 40, cy, 40)
    dr.text((x0 + 100, cy), "@luminerasardegna", font=fs, fill=NIGHT, anchor="lm")
    return img


# --------------------- one picture ---------------------

def _fit_name(dr, name: str, width: int, size: int):
    """The name of the zone as large as it fits, on one line or two."""
    while size > 44:
        f = _title_font(size)
        lines = _wrap(dr, name, f, width, 3)
        if (len(lines) == 1 or (len(lines) == 2 and size <= 88 and width < 640)) and all(dr.textlength(ln, font=f) <= width and not ln.endswith("…") for ln in lines):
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
        return jpeg(_cover(data, festive))
    img = Image.new("RGB", (width, height), PAPER)
    dr = ImageDraw.Draw(img)
    band = _head_h(size, first) - 34
    dr.rectangle([0, 0, width, band], fill=LIME)
    view, star = zone_view(data)
    x_map = 660 if first else 736
    img.paste(island((width - x_map, band), view, lights_of(data["events"]), star, at=(0.5, 0.6 if story else 0.72 if star else 0.6)), (x_map, 0))
    dr.rectangle([x_map - 6, 0, x_map, band], fill=VIOLET)
    dr.rectangle([0, band - 6, width, band], fill=VIOLET)

    # heading
    y = top + (92 if first else 58) if story else SAFE_TOP + 11
    if first:
        dr.text((MARGIN, y), "Gli eventi della settimana", font=_bold(34), fill=VIOLET)
        f, lines = _fit_name(dr, data["name"], 560, 150)
        y += 44
        for ln in lines:
            dr.text((MARGIN, y), ln, font=f, fill=NIGHT)
            y += int(f.size * 1.02)
        y += 26 if len(lines) == 1 else 20
        fd = _bold(36)
        dr.rounded_rectangle([MARGIN, y, MARGIN + dr.textlength(data["dates"], font=fd) + 56, y + 68], radius=34, fill=FUCHSIA)
        dr.text((MARGIN + 28, y + 34), data["dates"], font=fd, fill=WHITE, anchor="lm")
    else:
        f, lines = _fit_name(dr, data["name"], 640, 82 if story else 74)
        dr.text((MARGIN, y), " ".join(lines), font=f, fill=NIGHT)
        dr.text((MARGIN, y + int(f.size * 1.1) + 4), data["dates"], font=_bold(30), fill=VIOLET)

    # events
    y = _head_h(size, first)
    x_txt = MARGIN + TIME_W
    blocks = pages[index]
    named = list(dict.fromkeys(b["text"] for p in pages for b in p if b["type"] == "day"))
    color_of = lambda text: DAY_COLORS[named.index(text) % len(DAY_COLORS)]  # noqa: E731
    # a picture that is not full spreads its events a little, instead of leaving all the space at the end
    free = _bottom(size) - y - sum(b["h"] + b.get("gap", 0) for b in blocks) + GAP
    air = 0 if story else max(0, min(26, free // max(len(blocks) - 1, 1)))
    for i, b in enumerate(blocks):
        if b["type"] == "day":
            y += b.get("gap", 0)
            fd = _title_font(F_DAY)
            dr.rounded_rectangle([MARGIN - 18, y - 2, MARGIN + dr.textlength(b["text"], font=fd) + 22, y + 64], radius=18, fill=color_of(b["text"]))
            dr.text((MARGIN, y + 31), b["text"], font=fd, fill=WHITE, anchor="lm")
        elif b["type"] == "more":
            dr.text((x_txt, y), b["text"], font=_bold(32), fill=FUCHSIA)
        else:
            if b["time"]:
                dr.text((MARGIN, y + 3), b["time"], font=_bold(F_TIME), fill=FUCHSIA)
            elif b["until"]:
                dr.text((MARGIN, y + 1), "fino al", font=_regular(26), fill=SOFT)
                dr.text((MARGIN, y + 32), b["until"], font=_bold(34), fill=FUCHSIA)
            else:
                dr.ellipse([MARGIN + 6, y + 20, MARGIN + 24, y + 38], fill=FUCHSIA)
            yy = y
            for ln in b["lines"]:
                dr.text((x_txt, yy), ln, font=_bold(F_EV), fill=NIGHT)
                yy += LH_EV
            if b["place"]:
                dr.text((x_txt, yy + 2), b["place"], font=_regular(F_PLACE), fill=SOFT)
            if not story and i + 1 < len(blocks) and blocks[i + 1]["type"] != "day":
                ly = y + b["h"] - GAP // 2 + air // 2
                dr.line([(x_txt, ly), (W - MARGIN, ly)], fill=RULE, width=2)
        y += b["h"] + (air if b["type"] != "day" else 0)

    # a last picture that is almost empty invites to save the post and to pass it on
    if not story and index == len(pages) - 1 and SAFE_END - y > 330:
        y0, y1 = SAFE_END - 222, SAFE_END - 22
        dr.rounded_rectangle([MARGIN, y0, W - MARGIN, y1], radius=40, fill=VIOLET)
        dr.text((W / 2, y0 + 68), "Salva il post per la settimana", font=_bold(42), fill=WHITE, anchor="mm")
        dr.text((W / 2, y0 + 130), "e mandalo a chi viene con te", font=_bold(36), fill=LAMP, anchor="mm")

    # foot
    n = f"{index + 1}/{len(pages)}" if len(pages) > 1 else ""
    if story:
        fy = height - 392
        dr.rectangle([0, fy, W, height], fill=CYAN)
        dr.rectangle([0, fy, W, fy + 6], fill=VIOLET)
        dr.text((W / 2, fy + 44), "Tutti gli eventi su LUMI", font=_bold(36), fill=NIGHT, anchor="mm")
        dr.rounded_rectangle([270, fy + 76, W - 270, fy + 176], radius=36, fill=WHITE)
        _dashed_box(dr, (270, fy + 76, W - 270, fy + 176), FUCHSIA)
        dr.text((W / 2, fy + 126), "LINK A LUMI", font=_bold(28), fill=FUCHSIA, anchor="mm")
        seal(img, MARGIN + 46, fy + 126, 46)
        dr.text((W - MARGIN, fy + 126), n, font=_title_font(46), fill=NIGHT, anchor="rm")
    else:
        fy = height - 114
        dr.rectangle([0, fy, W, height], fill=CYAN)
        dr.rectangle([0, fy, W, fy + 6], fill=VIOLET)
        seal(img, MARGIN + 42, fy + 60, 42)
        dr.text((MARGIN + 104, fy + 42), "Tutti gli eventi su LUMI", font=_bold(30), fill=NIGHT, anchor="lm")
        dr.text((MARGIN + 104, fy + 80), "@luminerasardegna", font=_regular(26), fill=NIGHT, anchor="lm")
        dr.text((W - MARGIN, fy + 60), n, font=_title_font(50), fill=NIGHT, anchor="rm")
    return jpeg(img)
