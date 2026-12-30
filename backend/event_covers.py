"""Covers of an event of luminerasardegna.it, to share it: preview of the link (1200x630), post (1080x1350) and story (1080x1920).

Same look as the covers of the articles (sito/copertine.py): the lines of the sea run around the poster, or around the island
with the town lit when there is no poster. Drawn here, and not with a browser, because events change every day.
In the story the strip under the address stays free: that is where the Link sticker of Instagram goes."""
import io
import math
from functools import lru_cache

from fluo import _coast, _field, font, jpeg, rgb

INK, SEA, SOFT, PALE, LAMP = "#0d2a1f", "#5fa884", "#8cc2a0", "#e6f2e4", "#fff0a6"
GROUND = "#dff0e0"
SITE_NAME = "luminerasardegna.it"
FORMATS = {   # width, height, margins (top, side, bottom), title (largest, smallest, lines), date, place
    "link": (1200, 630, (44, 52, 44), (96, 40, 4), 28, 24),
    "post": (1080, 1350, (60, 60, 60), (112, 60, 3), 40, 32),
    "story": (1080, 1920, (250, 72, 390), (120, 64, 3), 42, 34),
}


def _title(size):
    return font("LumiTitoli-Black.ttf", size)


def _text(size):
    return font("SplineSansMono-Medium.ttf", size)


@lru_cache(maxsize=2)
def _glyphs(name):
    from fluo import ASSETS
    from PIL import ImageFont
    f = ImageFont.truetype(str(ASSETS / name), 40)
    return f, bytes(f.getmask("\uffff")), f.getlength("\uffff")


def _clean(text: str) -> str:
    """Without the signs the title font does not have (emoji), which would come out as empty boxes."""
    f, empty, width = _glyphs("LumiTitoli-Black.ttf")
    return " ".join("".join(c for c in text or "" if c.isspace() or not (f.getlength(c) == width and bytes(f.getmask(c)) == empty)).split())


def _wrap(text: str, f, width: float) -> list:
    lines = []
    for word in text.split():
        if lines and f.getlength(f"{lines[-1]} {word}") <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def _cut(lines: list, f, width: float, most: int) -> list:
    if len(lines) > most:
        lines = lines[:most]
        lines[-1] += "…"
    out = []
    for ln in lines:
        while f.getlength(ln) > width and len(ln) > 2:
            ln = ln.rstrip("…")[:-1].rstrip() + "…"
        out.append(ln)
    return out


def _fit(text: str, make, width: float, largest: int, smallest: int, most: int) -> tuple:
    """(font, lines): the largest letters that keep the title within `most` lines."""
    for size in range(largest, smallest - 1, -4):
        f = make(size)
        lines = _wrap(text, f, width)
        if len(lines) <= most and all(f.getlength(ln) <= width for ln in lines):
            break
    lines = _cut(lines, f, width, most)
    # lines of similar length, no word left alone on the last one
    w = width
    while 1 < len(lines) and not lines[-1].endswith("…") and w > width * 0.5:
        w -= 16
        other = _wrap(text, f, w)
        if len(other) != len(lines) or any(f.getlength(ln) > w for ln in other):
            break
        lines = other
    return f, lines


def _ground(size, dist, gap):
    """Pale green with soft patches of sea, and lines that leave the figure and get wavier and wider apart."""
    import numpy as np
    from PIL import Image
    w, h = size
    y, x = np.mgrid[0:60, 0:60].astype(np.float32) / 59
    a = np.empty((60, 60, 3), np.float32)
    a[:] = rgb(GROUND)
    for cx, cy, rx, ry, colour in ((0.1, 0.24, 0.42, 0.24, SEA), (0.88, 0.56, 0.42, 0.28, SOFT), (0.3, 0.97, 0.36, 0.17, SEA)):
        k = np.clip(1.25 - np.hypot((x - cx) / rx, (y - cy) / ry), 0, 1)[..., None]
        k = k * k * (3 - 2 * k)
        a += (np.array(rgb(colour), np.float32) - a) * k
    a = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    wave = np.sin(x / 83 + y / 131) * 0.5 + np.sin(y / 47 - x / 109) * 0.33 + np.sin(x / 29 + y / 41) * 0.11
    d = dist + wave * np.clip(dist / 5, 0, 26)
    grow = 0.12
    t = np.log1p(np.maximum(d, 0) * grow / gap) / math.log1p(grow)
    gy, gx = np.gradient(t)
    near = np.abs(t - np.round(t)) / np.maximum(np.hypot(gx, gy), 0.45 / (gap + np.maximum(d, 0) * grow))   # in pixels: every line equally thick
    ink = np.clip(1.3 - near + 0.5, 0, 1) * (np.round(t) >= 1) * 0.82
    a += (np.array(rgb(INK), np.float32) - a) * ink[..., None]
    return Image.fromarray(a.astype(np.uint8), "RGB")


def _around_box(size, box, r):
    import numpy as np
    w, h = size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x0, y0, x1, y1 = box
    qx = np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2 + r
    qy = np.abs(y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - r


def _open(photo):
    from PIL import Image, ImageOps
    if not photo:
        return None
    try:
        im = Image.open(io.BytesIO(photo))
        if im.width * im.height > 60_000_000 or min(im.size) < 120:
            return None
        im.draft("RGB", (1600, 1600))
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            page = Image.new("RGBA", im.size, "white")
            im = Image.alpha_composite(page, im)
        return im.convert("RGB")
    except Exception:
        return None


def _figure(size, area, poster, spot, gap):
    """The ground with the poster shown whole in `area`, or the island with the town lit."""
    import numpy as np
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = area
    if poster:
        k = min((x1 - x0) / poster.width, (y1 - y0) / poster.height)
        pw, ph = max(1, round(poster.width * k)), max(1, round(poster.height * k))
        px, py = round((x0 + x1 - pw) / 2), round((y0 + y1 - ph) / 2)
        img = _ground(size, _around_box(size, (px, py, px + pw, py + ph), 22), gap)
        mask = Image.new("L", (pw * 2, ph * 2), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw * 2 - 1, ph * 2 - 1], radius=44, fill=255)
        ImageDraw.Draw(img).rounded_rectangle([px - 3, py - 3, px + pw + 2, py + ph + 2], radius=25, fill=INK)
        img.paste(poster.resize((pw, ph), Image.LANCZOS), (px, py), mask.resize((pw, ph), Image.LANCZOS))
        return img
    lat0, lat1, lon0, lon1, k = 38.86, 41.31, 8.13, 9.83, math.cos(math.radians(40))
    s = min((y1 - y0) / (lat1 - lat0), (x1 - x0) / ((lon1 - lon0) * k)) * 0.94
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    def px(lat, lon):
        return cx + (lon - (lon0 + lon1) / 2) * k * s, cy - (lat - (lat0 + lat1) / 2) * s

    img = _ground(size, _field(*size, px), gap)
    mask = Image.new("L", (size[0] * 2, size[1] * 2), 0)
    d = ImageDraw.Draw(mask)
    for ring in _coast():
        d.polygon([(a * 2, b * 2) for a, b in (px(lat, lon) for lon, lat in ring)], fill=255)
    img.paste(rgb(INK), (0, 0), mask.resize(size, Image.LANCZOS))
    if spot:
        a, (sx, sy) = np.asarray(img, np.float32), px(*spot)
        y, x = np.mgrid[0:size[1], 0:size[0]].astype(np.float32)
        q = np.hypot(x - sx, y - sy)
        glow = np.maximum(np.clip(1 - q / (s * 0.42), 0, 1) ** 2 * 0.85, np.clip(s * 0.05 - q + 0.5, 0, 1))[..., None]
        img = Image.fromarray((a + (np.array(rgb(LAMP), np.float32) - a) * glow).astype(np.uint8), "RGB")
    return img


def _chip(dr, x, y, lines, f, fill, colour, edge=None):
    """Words on a small plate; returns where it ends."""
    size = f.size
    lh, px, py = round(size * 1.3), round(size * 0.6), round(size * 0.34)
    w, h = max(f.getlength(ln) for ln in lines) + 2 * px, lh * len(lines) + 2 * py
    dr.rounded_rectangle([x, y, x + w, y + h], radius=14, fill=fill, outline=edge, width=3 if edge else 0)
    for i, ln in enumerate(lines):
        dr.text((x + px, y + py + lh * (i + 0.5)), ln, font=f, fill=colour, anchor="lm")
    return y + h


def _chip_height(lines, size):
    return round(size * 1.3) * len(lines) + 2 * round(size * 0.34)


def _width(area, ratio) -> float:
    """How wide a figure of this shape comes out inside the area."""
    return min(area[2] - area[0], (area[3] - area[1]) * ratio)


def render_cover(kind: str, title: str, when: str, place: str, photo: bytes = None, spot: tuple = None) -> bytes:
    """JPEG of one of FORMATS. spot: latitude and longitude of the town, lit on the island when there is no poster."""
    from PIL import ImageDraw
    w, h, (top, side, foot), (largest, smallest, most), s_date, s_place = FORMATS[kind]
    wide = kind == "link"
    room = 620 if wide else w - 2 * side
    gap = round(s_place * 0.55)
    poster = _open(photo)
    f_date, f_place, f_logo = _text(s_date), _text(s_place), _title(round(s_date * 1.6))
    inner = room - round(s_date * 1.2)
    dates = _cut(_wrap(when, f_date, inner), f_date, inner, 2)
    places = _cut(_wrap(place, f_place, room - round(s_place * 1.2)), f_place, room - round(s_place * 1.2), 2) if place else []
    y_site = h - foot - _chip_height([""], s_place)
    y_place = y_site - gap - _chip_height(places, s_place) if places else y_site
    logo_h, date_h = round(s_date * 1.9), _chip_height(dates, s_date)
    y_title = top + logo_h + round(gap * 1.3)
    while True:     # in the wide cover the title shares its column with everything else: smaller until it fits
        f_title, lines = _fit(_clean(title) or "LUMI", _title, room, largest, smallest, most)
        lh = round(f_title.size * 1.04)
        y_date = y_title + lh * len(lines) + round(gap * 1.1)
        end_date = y_date + date_h
        if not wide or end_date + gap <= y_place or largest <= smallest:
            break
        largest = max(smallest, min(largest, f_title.size) - 4)
    area = (side + room + 56, 56, w - 56, h - 56) if wide else (side, end_date + 40, w - side, y_place - 40)
    if not wide:
        # a tall figure is larger on the right, down to the foot, with place and address in a column beside it
        narrow = 380
        column = _cut(_wrap(place, f_place, narrow), f_place, narrow, 4) if place else []
        across = max(f_place.getlength(x) for x in [*column, SITE_NAME]) + round(s_place * 1.2)
        beside = (side + round(across) + 36, area[1], w - side, h - foot)
        ratio = poster.width / poster.height if poster else 0.56
        if _width(beside, ratio) > _width(area, ratio) * 1.08:
            shown = _width(beside, ratio)
            area = (w - side - round(shown), *beside[1:])
            places, y_place = column, y_site - gap - _chip_height(column, s_place) if column else y_site
    img = _figure((w, h), area, poster, spot, 24 if wide else 30)

    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([side, top, side + f_logo.getlength("LUMI") + s_date, top + logo_h], radius=14, fill=INK)
    dr.text((side + s_date / 2, top + logo_h / 2 + f_logo.getbbox("LUMI", anchor="ls")[1] / -2), "LUMI", font=f_logo, fill=PALE, anchor="ls")
    for i, ln in enumerate(lines):
        # a pale edge keeps the letters readable over the lines of the sea
        dr.text((side, y_title + lh * (i + 0.5)), ln, font=f_title, fill=INK, anchor="lm", stroke_width=5, stroke_fill="#cfe6d4")
    for i, ln in enumerate(lines):
        dr.text((side, y_title + lh * (i + 0.5)), ln, font=f_title, fill=INK, anchor="lm")
    _chip(dr, side, y_date, dates, f_date, LAMP, INK, INK)
    if places:
        _chip(dr, side, y_place, places, f_place, PALE, INK)
    _chip(dr, side, y_site, [SITE_NAME], f_place, INK, PALE)
    return jpeg(img, 86)
