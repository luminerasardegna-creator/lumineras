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


def render_story(title: str, when: str, place: str, photo: bytes = None) -> bytes:
    """JPEG of the story. The poster is shown whole (never cropped)."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    font = lambda name, size: ImageFont.truetype(str(ASSETS / name), size)  # noqa: E731
    img = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(img)
    dr.polygon([(0, 1650), (190, 1540), (340, 1620), (560, 1500), (790, 1640), (920, 1580), (1080, 1660), (1080, H), (0, H)], fill="#A9CDBB")
    dr.ellipse([-500, 1640, 800, 2500], fill="#7DAF96")
    dr.ellipse([300, 1690, 1700, 2600], fill=GREEN)

    # brand band: logo + name, under Instagram's own header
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

    f_title = font("Gelasio-SemiBoldItalic.ttf", 78)
    lines = _balanced(dr, title or "LUMI", f_title, room, 3)
    if len(lines) == 3:
        f_title = font("Gelasio-SemiBoldItalic.ttf", 64)
        lines = _balanced(dr, title, f_title, room, 3)
    lh = int(f_title.size * 1.16)
    f_when, f_place = font("Poppins-Bold.ttf", 42), font("Poppins-Regular.ttf", 38)
    place_lines = _balanced(dr, place, f_place, room, 2)
    when_lines = _balanced(dr, when, f_when, room, 2)
    text_h = len(lines) * lh + 24 + len(when_lines) * 56 + len(place_lines) * 50

    y = TOP
    poster = None
    if photo:
        try:
            poster = ImageOps.exif_transpose(Image.open(io.BytesIO(photo))).convert("RGB")
        except Exception:
            poster = None
    if poster:
        box_h = TEXT_END - TOP - text_h - 44
        k = min(room / poster.width, box_h / poster.height)
        size = (max(1, round(poster.width * k)), max(1, round(poster.height * k)))
        poster = poster.resize(size, Image.LANCZOS)
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=36, fill=255)
        y += (box_h - size[1]) // 2
        img.paste(poster, ((W - size[0]) // 2, y), mask)
        y += size[1] + 44
    else:
        big = Image.open(ASSETS / "logo.png").convert("RGBA")
        big.thumbnail((420, 440))
        y = (TOP + TEXT_END - text_h - big.height - 60) // 2
        img.paste(big, ((W - big.width) // 2, y), big)
        y += big.height + 60

    for group, fnt, step, color in ((lines, f_title, lh, TERRA), (None, None, 24, None), (when_lines, f_when, 56, DARK), (place_lines, f_place, 50, DARK)):
        if group is None:
            y += step
            continue
        for ln in group:
            dr.text(((W - dr.textlength(ln, font=fnt)) / 2, y), ln, font=fnt, fill=color)
            y += step
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()
