"""Vertical image (1080x1920) to share an event in an Instagram story.

Fonts and logo live in static/story so the server always has them. The top 180 px and the bottom
340 px stay free of text (Instagram puts its own buttons there), and so does the strip under the
place: that is where the person puts the "Apri su LUMI" link sticker.
"""
import io
from pathlib import Path

W, H = 1080, 1920
TOP, TEXT_END, MARGIN = 372, 1440, 80
BG, TERRA, DARK, GREEN = "#CFE3D8", "#7A2812", "#24332C", "#629983"
ASSETS = Path(__file__).parent / "static" / "story"


def _wrap(dr, text, font, width, max_lines):
    lines, cur = [], ""
    for word in " ".join((text or "").split()).replace(" – ", "\u00a0– ").replace(" - ", "\u00a0- ").split(" "):
        test = f"{cur} {word}".strip()
        if cur and dr.textlength(test, font=font) > width:
            lines.append(cur)
            cur = word
        else:
            cur = test
    if cur:
        lines.append(cur)
    cut = len(lines) > max_lines
    lines = lines[:max_lines]
    for i, ln in enumerate(lines):
        dots = cut and i == len(lines) - 1
        if dots:
            ln += "…"
        while len(ln) > 2 and dr.textlength(ln, font=font) > width:
            ln = ln.rstrip("…")[:-1].rstrip() + "…"
        lines[i] = ln
    return lines


def _balanced(dr, text, font, width, max_lines):
    """Same number of lines, but of similar length (no single word left alone on the last one)."""
    best = _wrap(dr, text, font, width, max_lines)
    if len(best) < 2 or best[-1].endswith("…"):
        return best
    w = width
    while w > width * 0.5:
        w -= 20
        tryit = _wrap(dr, text, font, w, max_lines + 1)
        if len(tryit) != len(best) or any(ln.endswith("…") and ln not in best for ln in tryit):
            break
        best = tryit
    return best


def _dashed_box(dr, box, color, r=36, dash=16, gap=12, width=5):
    x0, y0, x1, y1 = box
    for x in range(int(x0 + r), int(x1 - r), dash + gap):
        dr.line([(x, y0), (min(x + dash, x1 - r), y0)], fill=color, width=width)
        dr.line([(x, y1), (min(x + dash, x1 - r), y1)], fill=color, width=width)
    for y in range(int(y0 + r), int(y1 - r), dash + gap):
        dr.line([(x0, y), (x0, min(y + dash, y1 - r))], fill=color, width=width)
        dr.line([(x1, y), (x1, min(y + dash, y1 - r))], fill=color, width=width)
    for cx, cy, a0 in ((x0, y0, 180), (x1 - 2 * r, y0, 270), (x1 - 2 * r, y1 - 2 * r, 0), (x0, y1 - 2 * r, 90)):
        dr.arc([cx, cy, cx + 2 * r, cy + 2 * r], a0, a0 + 90, fill=color, width=width)


def _spaced(dr, xy, text, font, fill, spacing):
    x, y = xy
    for ch in text:
        dr.text((x, y), ch, font=font, fill=fill)
        x += dr.textlength(ch, font=font) + spacing
    return x


def _spaced_len(dr, text, font, spacing):
    return sum(dr.textlength(ch, font=font) for ch in text) + spacing * (len(text) - 1)


def render_story(title: str, when: str, place: str, photo: bytes = None) -> bytes:
    """JPEG of the story, in the look of the app's home: sage page, cards with a thin terracotta
    border, the green logo header, Gelasio italic titles. The poster is shown whole (never cropped).
    Under the card there is a dashed spot where the person puts the "Apri su LUMI" link sticker."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    font = lambda name, size: ImageFont.truetype(str(ASSETS / name), size)  # noqa: E731
    PAGE, CARD, LINE, GV, INK, CHIP, CHIP_TXT = "#E3EBE5", "#E9F0EB", "#7A2812", "#238659", "#24332C", "#F6DCCF", "#9A3A22"
    img = Image.new("RGB", (W, H), PAGE)
    dr = ImageDraw.Draw(img)
    X0, X1 = 56, W - 56

    # header card, like the app: logo + spaced "MAPPA DIGITALE" / "DEGLI EVENTI IN SARDEGNA"
    hy0, hy1 = 196, 392
    dr.rounded_rectangle([X0, hy0, X1, hy1], radius=40, fill=CARD, outline=LINE, width=3)
    logo = Image.open(ASSETS / "logo.png").convert("RGBA")
    logo.thumbnail((150, 150))
    f_sp, f_b = font("Poppins-Bold.ttf", 34), font("Poppins-Bold.ttf", 34)
    l1, l2 = "MAPPA DIGITALE", "DEGLI EVENTI IN SARDEGNA"
    tw = max(_spaced_len(dr, l1, f_sp, 9), dr.textlength(l2, font=f_b))
    bx = (W - logo.width - 30 - tw) / 2
    img.paste(logo, (int(bx), int((hy0 + hy1 - logo.height) / 2)), logo)
    tx = bx + logo.width + 30
    _spaced(dr, (tx, (hy0 + hy1) / 2 - 46), l1, f_sp, GV, 9)
    dr.text((tx, (hy0 + hy1) / 2 + 4), l2, font=f_b, fill=GV)

    # event card
    cy0, cy1 = 428, 1392
    dr.rounded_rectangle([X0, cy0, X1, cy1], radius=44, fill=CARD, outline=LINE, width=3)
    pad = 44
    room = X1 - X0 - 2 * pad
    f_title = font("Gelasio-SemiBoldItalic.ttf", 72)
    lines = _balanced(dr, title or "LUMI", f_title, room, 3)
    if len(lines) == 3:
        f_title = font("Gelasio-SemiBoldItalic.ttf", 60)
        lines = _balanced(dr, title or "LUMI", f_title, room, 3)
    lh = int(f_title.size * 1.18)
    f_chip, f_place = font("Poppins-Bold.ttf", 34), font("Poppins-Regular.ttf", 36)
    when_lines = _wrap(dr, when, f_chip, room - 70, 2)
    place_lines = _wrap(dr, place, f_place, room - 56, 2)
    chip_h = 30 + 46 * len(when_lines)
    text_h = len(lines) * lh + 26 + chip_h + 26 + len(place_lines) * 50

    y = cy0 + pad
    poster = None
    if photo:
        try:
            poster = ImageOps.exif_transpose(Image.open(io.BytesIO(photo))).convert("RGB")
        except Exception:
            poster = None
    box_h = cy1 - pad - text_h - 36 - y
    if poster:
        k = min(room / poster.width, box_h / poster.height)
        size = (max(1, round(poster.width * k)), max(1, round(poster.height * k)))
        poster = poster.resize(size, Image.LANCZOS)
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=30, fill=255)
        img.paste(poster, ((W - size[0]) // 2, int(y + (box_h - size[1]) / 2)), mask)
    else:
        dr.rounded_rectangle([X0 + pad, y, X1 - pad, y + box_h], radius=30, fill="#D6E6DC")
        big = Image.open(ASSETS / "logo.png").convert("RGBA")
        big.thumbnail((min(360, box_h - 60), min(360, box_h - 60)))
        img.paste(big, ((W - big.width) // 2, int(y + (box_h - big.height) / 2)), big)
    y = cy1 - pad - text_h
    tx = X0 + pad
    for ln in lines:  # centred under the poster
        dr.text(((W - dr.textlength(ln, font=f_title)) / 2, y), ln, font=f_title, fill=LINE)
        y += lh
    y += 26
    # date chip (like the "eventi questa settimana" chip of the home)
    cw = max(dr.textlength(ln, font=f_chip) for ln in when_lines) + 70 + 34
    tx = (W - cw) / 2
    dr.rounded_rectangle([tx, y, tx + cw, y + chip_h], radius=min(chip_h // 2, 40), fill=CHIP)
    cx, cyy = tx + 40, y + chip_h / 2
    dr.rounded_rectangle([cx - 15, cyy - 14, cx + 15, cyy + 16], radius=5, outline=CHIP_TXT, width=4)
    dr.line([(cx - 15, cyy - 4), (cx + 15, cyy - 4)], fill=CHIP_TXT, width=4)
    for i, ln in enumerate(when_lines):
        dr.text((tx + 70, y + 14 + i * 46), ln, font=f_chip, fill=CHIP_TXT)
    y += chip_h + 26
    for i, ln in enumerate(place_lines):  # centred, pin before the first line
        lw = dr.textlength(ln, font=f_place)
        lx = (W - lw + (50 if i == 0 else 0)) / 2
        if i == 0:
            px, py = lx - 34, y + 26
            dr.ellipse([px - 15, py - 22, px + 15, py + 8], fill=GV)
            dr.polygon([(px - 13, py - 2), (px + 13, py - 2), (px, py + 20)], fill=GV)
            dr.ellipse([px - 6, py - 13, px + 6, py - 1], fill=CARD)
        dr.text((lx, y), ln, font=f_place, fill=INK)
        y += 50

    # spot for the link sticker
    # spot for the mention sticker
    _dashed_box(dr, (310, 1414, W - 310, 1494), "#8FB8A3", r=40, width=4)
    f_m = font("Poppins-Bold.ttf", 28)
    _spaced(dr, ((W - _spaced_len(dr, "@ MENZIONI", f_m, 5)) / 2, 1436), "@ MENZIONI", f_m, "#8FB8A3", 5)
    f_cta = font("Poppins-Bold.ttf", 32)
    cta = "Tocca il link e unisciti al tavolo" if (title or "").startswith("Sa Mesa") else "Tocca il link e apri l'evento su LUMI"
    dr.text(((W - dr.textlength(cta, font=f_cta)) / 2, 1516), cta, font=f_cta, fill=GV)
    _dashed_box(dr, (250, 1568, W - 250, 1688), GV)
    f_in = font("Poppins-Bold.ttf", 28)
    _spaced(dr, ((W - _spaced_len(dr, "LINK A LUMI", f_in, 6)) / 2, 1610), "LINK A LUMI", f_in, "#8FB8A3", 6)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()


def render_itinerary_story(city: str, subtitle: str, steps: list, days: int = 1) -> bytes:
    """Story (1080x1920) of an itinerary, drawn like the app: a timeline of stops with time and title.
    steps: list of dicts with day, time, title, kind ("event", "place" or "")."""
    from PIL import Image, ImageDraw, ImageFont
    font = lambda name, size: ImageFont.truetype(str(ASSETS / name), size)  # noqa: E731
    img = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(img)
    dr.polygon([(0, 1650), (190, 1540), (340, 1620), (560, 1500), (790, 1640), (920, 1580), (1080, 1660), (1080, H), (0, H)], fill="#A9CDBB")
    dr.ellipse([-500, 1640, 800, 2500], fill="#7DAF96")
    dr.ellipse([300, 1690, 1700, 2600], fill=GREEN)

    dr.rectangle([0, 0, W, 336], fill=TERRA)
    logo = Image.open(ASSETS / "logo.png").convert("RGBA")
    logo.thumbnail((128, 136))
    f_brand = font("Poppins-Bold.ttf", 34)
    brand = ["MAPPA DIGITALE", "DEGLI EVENTI IN SARDEGNA"]
    bx = (W - logo.width - 28 - dr.textlength(brand[1], font=f_brand)) / 2
    img.paste(logo, (int(bx), 182), logo)
    for i, ln in enumerate(brand):
        dr.text((bx + logo.width + 28, 202 + i * 46), ln, font=f_brand, fill="#8CC7AA")

    room = W - 2 * MARGIN
    y = 372
    f_kick = font("Poppins-Bold.ttf", 34)
    kick = "IL MIO ITINERARIO"
    dr.text(((W - dr.textlength(kick, font=f_kick)) / 2, y), kick, font=f_kick, fill=GREEN)
    y += 56
    f_title = font("Gelasio-SemiBoldItalic.ttf", 84)
    for ln in _balanced(dr, city or "Sardegna", f_title, room, 2):
        dr.text(((W - dr.textlength(ln, font=f_title)) / 2, y), ln, font=f_title, fill=TERRA)
        y += 96
    f_sub = font("Poppins-Regular.ttf", 36)
    dr.text(((W - dr.textlength(subtitle, font=f_sub)) / 2, y), subtitle, font=f_sub, fill=DARK)
    y += 76

    # white card with the timeline
    card_top, card_bottom = y, 1470
    dr.rounded_rectangle([MARGIN - 20, card_top, W - MARGIN + 20, card_bottom], radius=40, fill="#F4F8F5")
    f_time, f_step, f_day = font("Poppins-Bold.ttf", 30), font("Poppins-Regular.ttf", 36), font("Poppins-Bold.ttf", 32)
    x_dot, x_text = MARGIN + 34, MARGIN + 90
    text_w = W - MARGIN - x_text
    y = card_top + 40
    shown, last_day = 0, None
    centers = []
    for s in steps:
        need = 46 + 2 * 46 + 26 + (54 if days > 1 and s.get("day") != last_day else 0)
        if y + need > card_bottom - 70:
            break
        if days > 1 and s.get("day") != last_day:
            last_day = s.get("day")
            dr.text((x_dot - 14, y), f"GIORNO {last_day}", font=f_day, fill=GREEN)
            y += 54
        color = TERRA if s.get("kind") == "place" else GREEN
        cy = y + 22
        centers.append((cy, color))
        label = (s.get("time") or "").upper()
        if s.get("kind") == "event":
            label += " · EVENTO"
        elif s.get("kind") == "place":
            label += " · LUOGO"
        dr.text((x_text, y), label, font=f_time, fill=color)
        y += 46
        for ln in _wrap(dr, s.get("title") or "", f_step, text_w, 2):
            dr.text((x_text, y), ln, font=f_step, fill=DARK)
            y += 46
        y += 26
        shown += 1
    # line and dots of the timeline
    if len(centers) > 1:
        dr.line([(x_dot, centers[0][0]), (x_dot, centers[-1][0])], fill="#B9D3C5", width=6)
    for cy, color in centers:
        dr.ellipse([x_dot - 20, cy - 20, x_dot + 20, cy + 20], fill=color)
        dr.ellipse([x_dot - 7, cy - 7, x_dot + 7, cy + 7], fill="#FFFFFF")
    rest = len(steps) - shown
    if rest > 0:
        more = f"+ altre {rest} tappe nell'app" if rest > 1 else "+ un'altra tappa nell'app"
        f_more = font("Poppins-Bold.ttf", 30)
        dr.text(((W - dr.textlength(more, font=f_more)) / 2, card_bottom - 62), more, font=f_more, fill=GREEN)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()


def render_today_story(title: str, subtitle: str, events: list, more: int = 0) -> bytes:
    """Story (1080x1920) listing today's events of an area: small poster, time, title, town.
    events: dicts with time, title, town, photo (bytes or None)."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    font = lambda name, size: ImageFont.truetype(str(ASSETS / name), size)  # noqa: E731
    img = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(img)
    dr.polygon([(0, 1650), (190, 1540), (340, 1620), (560, 1500), (790, 1640), (920, 1580), (1080, 1660), (1080, H), (0, H)], fill="#A9CDBB")
    dr.ellipse([-500, 1640, 800, 2500], fill="#7DAF96")
    dr.ellipse([300, 1690, 1700, 2600], fill=GREEN)
    dr.rectangle([0, 0, W, 300], fill=TERRA)
    logo = Image.open(ASSETS / "logo.png").convert("RGBA")
    logo.thumbnail((116, 124))
    f_brand = font("Poppins-Bold.ttf", 32)
    brand = ["MAPPA DIGITALE", "DEGLI EVENTI IN SARDEGNA"]
    bx = (W - logo.width - 26 - dr.textlength(brand[1], font=f_brand)) / 2
    img.paste(logo, (int(bx), 160), logo)
    for i, ln in enumerate(brand):
        dr.text((bx + logo.width + 26, 178 + i * 44), ln, font=f_brand, fill="#8CC7AA")

    y = 330
    f_kick = font("Poppins-Bold.ttf", 34)
    kick = "OGGI IN AGENDA"
    dr.text(((W - dr.textlength(kick, font=f_kick)) / 2, y), kick, font=f_kick, fill=GREEN)
    y += 52
    f_title = font("Gelasio-SemiBoldItalic.ttf", 74)
    for ln in _balanced(dr, title, f_title, W - 2 * MARGIN, 2):
        dr.text(((W - dr.textlength(ln, font=f_title)) / 2, y), ln, font=f_title, fill=TERRA)
        y += 86
    f_sub = font("Poppins-Regular.ttf", 34)
    dr.text(((W - dr.textlength(subtitle, font=f_sub)) / 2, y + 4), subtitle, font=f_sub, fill=DARK)
    y += 70

    card_top, card_bottom = y, 1480
    dr.rounded_rectangle([MARGIN - 30, card_top, W - MARGIN + 30, card_bottom], radius=40, fill="#F4F8F5")
    f_time, f_ev, f_town = font("Poppins-Bold.ttf", 28), font("Poppins-Bold.ttf", 33), font("Poppins-Regular.ttf", 27)
    thumb = 132
    x_img, x_txt = MARGIN - 6, MARGIN - 6 + thumb + 28
    text_w = W - MARGIN + 10 - x_txt
    ry = card_top + 30
    row_h = thumb + 26
    palette = ["#7A2812", "#3F7A62", "#5B4B8A", "#3A6B8C", "#8A5A1F"]
    shown = 0
    for i, ev in enumerate(events):
        if ry + thumb > card_bottom - (60 if more or len(events) - i > 1 else 20):
            break
        box = Image.new("RGB", (thumb, thumb), palette[i % len(palette)])
        if ev.get("photo"):
            try:
                ph = Image.open(io.BytesIO(ev["photo"])).convert("RGB")
                box = ImageOps.fit(ph, (thumb, thumb), method=Image.LANCZOS, centering=(0.5, 0.3))
            except Exception:
                pass
        mask = Image.new("L", (thumb, thumb), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, thumb, thumb], radius=20, fill=255)
        img.paste(box, (x_img, ry), mask)
        ty = ry + 2
        dr.text((x_txt, ty), (ev.get("time") or "").upper(), font=f_time, fill=GREEN)
        ty += 38
        for ln in _wrap(dr, ev.get("title") or "", f_ev, text_w, 2):
            dr.text((x_txt, ty), ln, font=f_ev, fill=DARK)
            ty += 40
        if ev.get("town"):
            dr.text((x_txt, ty + 2), _wrap(dr, ev["town"], f_town, text_w, 1)[0], font=f_town, fill="#5B6B63")
        ry += row_h
        shown += 1
        if i < len(events) - 1 and ry + thumb <= card_bottom - 60:
            dr.line([(x_txt, ry - 14), (W - MARGIN, ry - 14)], fill="#D5E2DA", width=2)
    rest = more + (len(events) - shown)
    if rest > 0:
        txt = f"+ altri {rest} eventi nell'app" if rest > 1 else "+ un altro evento nell'app"
        f_more = font("Poppins-Bold.ttf", 30)
        dr.text(((W - dr.textlength(txt, font=f_more)) / 2, card_bottom - 52), txt, font=f_more, fill=TERRA)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=88)
    return out.getvalue()


TODAY_THEMES = {
    "classico": {"bg": "#F6EBDD", "pill": TERRA, "pill_txt": "#F6EBDD", "kick": GREEN, "title": TERRA, "date": DARK,
                 "more": TERRA, "badge": "#F2B33D", "badge_txt": "#3B2600", "dots": None, "box": TERRA, "box_fill": "#FFFFFF"},
    "natale": {"bg": "#B3121F", "pill": "#FFFFFF", "pill_txt": "#B3121F", "kick": "#FFD45C", "title": "#FFFFFF", "date": "#FFE9C7",
               "more": "#FFFFFF", "badge": "#FFD45C", "badge_txt": "#5A0A10", "dots": "#FFFFFF", "box": "#FFD45C", "box_fill": "#8E0D18"},
    "fluo": {"bg": "#1B1036", "pill": "#FFE600", "pill_txt": "#1B1036", "kick": "#39FF88", "title": "#FF3EA5", "date": "#FFFFFF",
             "more": "#39FF88", "badge": "#39FF88", "badge_txt": "#0B2A16", "dots": "#FF3EA5", "box": "#FFE600", "box_fill": "#2A1A52"},
}


def render_today_grid(zone_label: str, date_label: str, events: list, more: int = 0,
                      kicker: str = "Oggi a", more_suffix: str = "oggi su LUMI",
                      theme: str = "classico", sticker: bool = False) -> bytes:
    """Story (1080x1920): today's events of an area as a board of six posters,
    each with its time and title. events: dicts with time, title, town, photo (bytes or None)."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    font = lambda name, size: ImageFont.truetype(str(ASSETS / name), size)  # noqa: E731
    T = TODAY_THEMES.get(theme, TODAY_THEMES["classico"])
    YELLOW = T["badge"]
    img = Image.new("RGB", (W, H), T["bg"])
    dr = ImageDraw.Draw(img)
    if T["dots"]:
        import random
        rnd = random.Random(7)
        for _ in range(140):
            x, yy, r = rnd.randint(0, W), rnd.randint(0, H), rnd.choice([3, 4, 5, 7])
            if 230 < yy < 470 or 1440 < yy < 1720:
                continue
            dr.ellipse([x - r, yy - r, x + r, yy + r], fill=T["dots"] if rnd.random() < 0.55 else T["kick"])
    # brand pill
    logo = Image.open(ASSETS / "logo.png").convert("RGBA")
    logo.thumbnail((64, 68))
    f_pill = font("Poppins-Bold.ttf", 26)
    pill_txt = "LUMI · EVENTI IN SARDEGNA"
    pw = 24 + logo.width + 14 + int(dr.textlength(pill_txt, font=f_pill)) + 30
    px = (W - pw) // 2
    dr.rounded_rectangle([px, 128, px + pw, 128 + 84], radius=42, fill=T["pill"])
    img.paste(logo, (px + 22, 128 + 8), logo)
    dr.text((px + 24 + logo.width + 14, 128 + 25), pill_txt, font=f_pill, fill=T["pill_txt"])
    # title
    f_kick = font("Poppins-Bold.ttf", 40)
    f_title = font("Gelasio-SemiBoldItalic.ttf", 92)
    f_date = font("Poppins-Regular.ttf", 34)
    y = 252
    kick = kicker
    dr.text(((W - dr.textlength(kick, font=f_kick)) / 2, y), kick, font=f_kick, fill=T["kick"])
    y += 50
    lines = _balanced(dr, zone_label, f_title, W - 120, 2)
    for ln in lines:
        dr.text(((W - dr.textlength(ln, font=f_title)) / 2, y), ln, font=f_title, fill=T["title"])
        y += 100
    dr.text(((W - dr.textlength(date_label, font=f_date)) / 2, y + 2), date_label, font=f_date, fill=T["date"])
    y += 66
    # grid of posters
    gap, side = 26, 60
    cols, rows = 2, 3
    tw = (W - 2 * side - gap) // cols
    avail = (1420 if sticker else 1560) - y
    th = min(360, (avail - gap * (rows - 1)) // rows)
    palette = ["#7A2812", "#3F7A62", "#5B4B8A", "#3A6B8C", "#8A5A1F", "#8A3B5B"]
    f_time = font("Poppins-Bold.ttf", 26)
    f_ev = font("Poppins-Bold.ttf", 30)
    f_town = font("Poppins-Regular.ttf", 23)
    shown = 0
    for i, ev in enumerate(events[: cols * rows]):
        cx = side + (i % cols) * (tw + gap)
        cy = y + (i // cols) * (th + gap)
        tile = Image.new("RGB", (tw, th), palette[i % len(palette)])
        has_photo = False
        if ev.get("photo"):
            try:
                ph = Image.open(io.BytesIO(ev["photo"])).convert("RGB")
                tile = ImageOps.fit(ph, (tw, th), method=Image.LANCZOS, centering=(0.5, 0.2))
                has_photo = True
            except Exception:
                pass
        # darken the lower part so the caption reads on any poster
        shade = Image.new("L", (tw, th), 0)
        sd = ImageDraw.Draw(shade)
        top = int(th * 0.42)
        for yy in range(top, th):
            sd.line([(0, yy), (tw, yy)], fill=int(235 * min(1, 1.3 * (yy - top) / (th - top))))
        tile = Image.composite(Image.new("RGB", (tw, th), "#101615"), tile, shade)
        td = ImageDraw.Draw(tile)
        if not has_photo:
            sx, sy, r1, r2 = tw / 2, th * 0.3, 46, 12
            td.polygon([(sx, sy - r1), (sx + r2, sy - r2), (sx + r1, sy), (sx + r2, sy + r2), (sx, sy + r1),
                        (sx - r2, sy + r2), (sx - r1, sy), (sx - r2, sy - r2)], fill="#F6EBDD")
        # caption
        lines = _wrap(td, ev.get("title") or "", f_ev, tw - 36, 2)
        town = _wrap(td, ev.get("town") or "", f_town, tw - 36, 1)[0] if ev.get("town") else ""
        ty = th - 22 - (30 if town else 0) - 38 * len(lines)
        for ln in lines:
            td.text((18, ty), ln, font=f_ev, fill="#FFFFFF")
            ty += 38
        if town:
            td.text((18, ty + 4), town, font=f_town, fill="#E6EDE9")
        # time badge
        t = (ev.get("time") or "").upper()
        if t:
            bw = int(td.textlength(t, font=f_time)) + 32
            td.rounded_rectangle([14, 14, 14 + bw, 14 + 48], radius=24, fill=YELLOW)
            td.text((30, 22), t, font=f_time, fill=T["badge_txt"])
        mask = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw, th], radius=28, fill=255)
        img.paste(tile, (cx, cy), mask)
        shown += 1
    gy = y + ((shown + cols - 1) // cols) * (th + gap)
    rest = more + max(0, len(events) - shown)
    if rest > 0:
        f_more = font("Poppins-Bold.ttf", 34)
        txt = f"+ altri {rest} eventi {more_suffix}" if rest > 1 else f"+ un altro evento {more_suffix}"
        dr.text(((W - dr.textlength(txt, font=f_more)) / 2, gy + 6), txt, font=f_more, fill=T["more"])
    if sticker:
        # a framed spot for Instagram's link sticker, above the reply bar
        f_cta = font("Poppins-Bold.ttf", 34)
        cta = "Tocca qui e scopri tutti gli eventi"
        by = max(gy + 70, 1470)
        dr.text(((W - dr.textlength(cta, font=f_cta)) / 2, by), cta, font=f_cta, fill=T["more"])
        ax, ay = W // 2, by + 58
        dr.polygon([(ax - 22, ay), (ax + 22, ay), (ax, ay + 24)], fill=T["box"])
        bx0, by0, bx1, by1 = 230, ay + 38, W - 230, ay + 38 + 130
        dr.rounded_rectangle([bx0, by0, bx1, by1], radius=40, fill=T["box_fill"])
        # dashed border
        step, dash = 26, 14
        for x in range(bx0 + 40, bx1 - 40, step):
            dr.line([(x, by0), (x + dash, by0)], fill=T["box"], width=5)
            dr.line([(x, by1), (x + dash, by1)], fill=T["box"], width=5)
        for yy in range(by0 + 40, by1 - 40, step):
            dr.line([(bx0, yy), (bx0, yy + dash)], fill=T["box"], width=5)
            dr.line([(bx1, yy), (bx1, yy + dash)], fill=T["box"], width=5)
        for cx0, cy0, a0 in ((bx0, by0, 180), (bx1 - 80, by0, 270), (bx1 - 80, by1 - 80, 0), (bx0, by1 - 80, 90)):
            dr.arc([cx0, cy0, cx0 + 80, cy0 + 80], a0, a0 + 90, fill=T["box"], width=5)
        f_in = font("Poppins-Bold.ttf", 30)
        hint = "LINK A LUMI"
        dr.text(((W - dr.textlength(hint, font=f_in)) / 2, (by0 + by1) / 2 - 20), hint, font=f_in, fill=T["box"])
    out = io.BytesIO()
    img.save(out, "JPEG", quality=88)
    return out.getvalue()
