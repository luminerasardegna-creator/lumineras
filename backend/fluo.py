"""Colours, fonts and maps of the Instagram pictures: pale pink and aqua, thin lines, and the island with its lights.

The sea is drawn like in the app and on luminerasardegna.it, with lines that follow the coast; every light is a town with events.
"""
import io
import json
import math
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).parent / "static" / "story"

BLUE, LINE, AQUA, TEAL, PINK = "#1F5697", "#1F5697", "#BCE1DE", "#0E7282", "#FCEFF2"
ROSE, FOAM, WAVE, FOOT = "#E691A8", "#F8F6F2", "#8FB2CE", "#E4F2F1"  # thin lines, sea near the coast, lines of the sea, foot
NIGHT, PAPER, LAMP, WHITE = "#143A68", "#FFFCFB", "#FFF0A6", "#FFFFFF"  # strong text, page, lights
SOFT, RULE = "#4A5F80", "#EADFE2"

K = math.cos(math.radians(40))
CENTRE = (40.07, 8.98)
AREA_VIEWS = {  # latitude, longitude and height in degrees of what the picture shows
    "sassari": (40.68, 8.75, 1.3), "gallura": (40.98, 9.35, 1.1), "nuoro": (40.3, 9.4, 1.3), "ogliastra": (39.85, 9.55, 0.95),
    "oristano": (39.98, 8.65, 1.2), "medio-campidano": (39.55, 8.75, 0.95), "sulcis": (39.2, 8.5, 1.0), "cagliari": (39.35, 9.2, 1.1),
}


def rgb(c: str) -> tuple:
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


@lru_cache(maxsize=96)
def font(name: str, size: int):
    from PIL import ImageFont
    return ImageFont.truetype(str(ASSETS / name), size)


def title(size):
    return font("LumiElegante-SemiBold.ttf", size)


def bold(size):
    return font("LumiTesto-SemiBold.ttf", size)


def accent(size):
    """Headings inside a picture: italic, while the main title is upright."""
    return font("LumiCorsivo-SemiBold.ttf", size)


def motto(size):
    """The words beside the logo, as in the app."""
    return font("LumiMotto-Italic.ttf", size)


def regular(size):
    return font("LumiTesto-Regular.ttf", size)


def jpeg(img, quality=92) -> bytes:
    out = io.BytesIO()
    img.save(out, "JPEG", quality=quality, subsampling=0)  # full colour: coloured letters blur otherwise
    return out.getvalue()


@lru_cache(maxsize=1)
def _coast():
    return json.loads((ASSETS / "coast.json").read_text())


def _field(w, h, px):
    """Distance from the coast in pixels, worked out on a small grid. px turns longitude and latitude into pixels."""
    import numpy as np
    from PIL import Image
    step = max(w, h) / 90
    gw, gh = max(2, round(w / step)), max(2, round(h / step))
    pts = []
    for ring in _coast():
        last = None
        for lon, lat in ring:
            p = px(lat, lon)
            if last is None or abs(p[0] - last[0]) + abs(p[1] - last[1]) > step * 0.7:
                pts.append(p)
                last = p
    p = np.array(pts, dtype=np.float32)
    far = max(w, h) * 0.9
    p = p[(p[:, 0] > -far) & (p[:, 0] < w + far) & (p[:, 1] > -far) & (p[:, 1] < h + far)]
    gx, gy = np.linspace(0, w, gw, dtype=np.float32), np.linspace(0, h, gh, dtype=np.float32)
    out = np.empty((gh, gw), np.float32)
    dx2 = (gx[:, None] - p[None, :, 0]) ** 2
    for j, y in enumerate(gy):
        out[j] = np.sqrt((dx2 + (y - p[None, :, 1]) ** 2).min(1))
    return np.asarray(Image.fromarray(out).resize((w, h), Image.BICUBIC))


def island(size, view, lights=(), star=None, sea=AQUA, land=BLUE, line=WAVE, at=(0.5, 0.5), gap=None):
    """A map as large as `size`. view: latitude, longitude and height in degrees; `at` is where that point falls in the picture.
    lights: (latitude, longitude, how many events); star: the place the picture talks about, lit more than all."""
    import numpy as np
    from PIL import Image, ImageDraw
    w, h = size
    s = h / view[2]

    def px(lat, lon):
        return (w * at[0] + (lon - view[1]) * K * s, h * at[1] + (view[0] - lat) * s)

    dist = _field(w, h, px)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    gap = gap or max(w, h) / 15
    # the lines leave the coast following it and get wavier further out
    wave = np.sin(x / 71 + y / 143) * 0.5 + np.sin(y / 53 - x / 97) * 0.35 + np.sin(x / 31 + y / 37) * 0.12
    t = dist / gap + wave * np.clip(dist / gap, 0, 2) * 0.16
    near = np.abs(t - np.round(t)) * gap
    thick = max(1.6, max(w, h) / 560)
    ink = np.clip(thick - near + 0.5, 0, 1) * (np.round(t) >= 1)
    depth = np.clip(1 - dist / (gap * 2.3), 0, 1)[..., None]
    a = np.array(rgb(sea), np.float32) * (1 - depth * 0.75) + np.array(rgb(FOAM), np.float32) * depth * 0.75
    a = a * (1 - ink[..., None]) + np.array(rgb(line), np.float32) * ink[..., None]
    img = Image.fromarray(a.astype(np.uint8), "RGB")
    mask = Image.new("L", (w * 2, h * 2), 0)
    d = ImageDraw.Draw(mask)
    for ring in _coast():
        d.polygon([(a_ * 2, b_ * 2) for a_, b_ in (px(lat, lon) for lon, lat in ring)], fill=255)
    img.paste(rgb(land), (0, 0), mask.resize((w, h), Image.LANCZOS))

    glow = np.zeros((h, w), np.float32)
    unit = max(w, h) / 1100 * (0.62 if len(lights) > 60 else 1)  # many towns: smaller lights, the island stays readable
    spots = [(px(lat, lon), (5 + 2.2 * math.sqrt(n)) * unit * 1.25) for lat, lon, n in lights]
    if star:
        spots.append((px(*star), 26 * unit))
    for (cx, cy), r in spots:
        big = r * 6.5
        x0, x1, y0, y1 = int(max(0, cx - big)), int(min(w, cx + big)), int(max(0, cy - big)), int(min(h, cy + big))
        if x1 > x0 and y1 > y0:
            q = np.hypot(x[y0:y1, x0:x1] - cx, y[y0:y1, x0:x1] - cy) / big
            glow[y0:y1, x0:x1] = 1 - (1 - glow[y0:y1, x0:x1]) * (1 - 0.8 * np.clip(1 - q, 0, 1) ** 2.2)
    a = np.asarray(img, np.float32)
    a = a + (np.array(rgb(LAMP), np.float32) - a) * glow[..., None]
    img = Image.fromarray(a.astype(np.uint8), "RGB")
    # the lamps, smooth
    top = Image.new("L", (w * 2, h * 2), 0)
    d = ImageDraw.Draw(top)
    for (cx, cy), r in spots:
        d.ellipse([(cx - r) * 2, (cy - r) * 2, (cx + r) * 2, (cy + r) * 2], fill=255)
    img.paste(rgb("#FFF8B8"), (0, 0), top.resize((w, h), Image.LANCZOS))
    return img


def zone_view(data: dict) -> tuple:
    """(view, star) for the map of a recap: the whole island, a province or a town."""
    from comuni import COMUNI_POS
    name, zone = data["name"], data.get("zone") or ""
    if zone.startswith("provincia-") and zone[10:] in AREA_VIEWS:
        return AREA_VIEWS[zone[10:]], None
    if name in COMUNI_POS:
        _, lat, lon = COMUNI_POS[name][:3]
        return (lat, lon, 0.62), (lat, lon)
    return (CENTRE[0], CENTRE[1], 2.75), None


def lights_of(events: list) -> list:
    from comuni import COMUNI_POS
    n = {}
    for e in events:
        if e.get("town") in COMUNI_POS:
            n[e["town"]] = n.get(e["town"], 0) + 1
    return [(*COMUNI_POS[t][1:3], c) for t, c in n.items()]


def bulbs(img, y, k=1.0):
    """A string of coloured party lights across the picture, for the Christmas weeks."""
    from PIL import Image, ImageDraw
    w, big = img.width, 2
    h = int(110 * k)
    layer = Image.new("RGBA", (w * big, h * big), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cols, spans, i = [BLUE, LAMP, ROSE, WHITE], 4, 0
    for s in range(spans):
        x0, x1 = w * s / spans, w * (s + 1) / spans
        pts = [((x0 + (x1 - x0) * t / 24) * big, (4 + 44 * k * math.sin(math.pi * t / 24)) * big) for t in range(25)]
        d.line(pts, fill=LINE, width=int(2 * k * big), joint="curve")
        for t in range(3, 24, 6):
            x, yy = pts[t]
            r = 11 * k * big
            d.rectangle([x - r * 0.4, yy, x + r * 0.4, yy + r * 0.8], fill=LINE)
            d.ellipse([x - r, yy + r * 0.6, x + r, yy + r * 2.9], fill=cols[i % 4], outline=LINE, width=int(2 * big))
            i += 1
    layer = layer.resize((w, h), Image.LANCZOS)
    img.paste(layer, (0, int(y)), layer)


def seal(img, cx, cy, r, disc=WHITE):
    """The logo on a light disc, readable on any colour."""
    from PIL import Image, ImageDraw
    m = Image.new("L", (r * 4, r * 4), 0)
    ImageDraw.Draw(m).ellipse([0, 0, r * 4 - 1, r * 4 - 1], fill=255)
    img.paste(rgb(disc), (int(cx - r), int(cy - r)), m.resize((r * 2, r * 2), Image.LANCZOS))
    logo = Image.open(ASSETS / "logo.png").convert("RGBA")
    logo.thumbnail((int(r * 1.62), int(r * 1.62)), Image.LANCZOS)
    img.paste(logo, (int(cx - logo.width / 2), int(cy - logo.height / 2)), logo)
