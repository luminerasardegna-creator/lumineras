"""Disegna le copertine degli articoli in img/copertine: anteprima del link, post e storia di Instagram, in cinque lingue.

    pip install shapely pillow    (serve anche Google Chrome)
    python3 sito/copertine.py [articolo ...]

Si rilancia solo quando cambia una copertina; poi genera.py le copia nel sito."""
import math
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

QUI = Path(__file__).parent
sys.path[:0] = [str(QUI), str(QUI.parent / "backend")]
from articoli import ARTICOLI, FORMATI, copertina  # noqa: E402
from seo_layout import FIXED, LANGS, SITE, e, root  # noqa: E402

INK, MARE, CHIARO, LUCE = "#0d2a1f", "#5fa884", "#e6f2e4", "#fff0a6"


# --------------------- figure, in un quadrato da -100 a 100 ---------------------

def _curva(p0, *tratti, n=24):
    """Contorno chiuso fatto di curve di Bezier cubiche."""
    out, a = [], p0
    for b, c, d in tratti:
        out += [tuple((1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * b[i] + 3 * (1 - t) * t * t * c[i] + t ** 3 * d[i] for i in (0, 1)) for t in (k / n for k in range(n))]
        a = d
    return Polygon(out).buffer(0)


def fuoco():
    f = _curva((0, 100), ((-52, 100), (-74, 62), (-66, 24)), ((-60, -4), (-42, -14), (-42, -44)), ((-26, -34), (-20, -20), (-18, -8)),
               ((-4, -34), (-14, -70), (8, -104)), ((10, -66), (36, -52), (40, -18)), ((48, -28), (50, -38), (48, -50)), ((72, -16), (78, 20), (68, 50)), ((58, 82), (34, 100), (0, 100)))
    dentro = _curva((2, 84), ((-24, 84), (-36, 62), (-28, 40)), ((-22, 22), (-4, 18), (-2, -8)), ((18, 8), (34, 32), (30, 54)), ((26, 74), (16, 84), (2, 84)))
    return f.difference(dentro), [(-52, 40), (-46, 8), (-34, 72), (2, -52), (22, -28), (52, 10), (54, 48), (36, 80), (4, 50), (-10, 62), (16, 34), (-30, -60), (34, -78), (-8, -112), (62, -62)]


def stella():
    punti = [((100 if k % 2 == 0 else 44) * math.sin(k * math.pi / 5), -(100 if k % 2 == 0 else 44) * math.cos(k * math.pi / 5)) for k in range(10)]
    s = Polygon(punti).buffer(-5).buffer(5).difference(Point(0, 0).buffer(17))
    return s, [(x * .8, y * .8) for x, y in punti[::2]] + [(x * .72, y * .72) for x, y in punti[1::2]] + [(0, 0), (-70, 66 - 120), (78, -70), (0, 78)]


def maschera():
    viso = _curva((0, 100), ((-24, 100), (-32, 70), (-40, 34)), ((-46, 6), (-44, -26), (0, -26)), ((44, -26), (46, 6), (40, 34)), ((32, 70), (24, 100), (0, 100)))
    corno = []
    for t in (k / 30 for k in range(31)):   # il corno si assottiglia verso la punta
        a = math.radians(100 + 150 * t)
        corno.append(Point(-34 + 46 * math.cos(a) - 14, -46 - 46 * math.sin(a) + 18 - 34 * t * t).buffer(12 * t + 2))
    c = unary_union([a.union(b).convex_hull for a, b in zip(corno, corno[1:])])
    c = c.union(LineString([(-58, -30), (-22, -8)]).buffer(12))
    orecchia = affinity.rotate(affinity.scale(Point(-54, 6).buffer(1), 17, 7), 20)
    occhio = affinity.rotate(affinity.scale(Point(-18, 16).buffer(1), 10, 6), 18)
    naso = [affinity.scale(Point(x, 76).buffer(1), 3.4, 5) for x in (-9, 9)]
    lato = unary_union([c, orecchia])
    m = unary_union([viso, lato, affinity.scale(lato, -1, 1, origin=(0, 0))])
    buchi = unary_union([occhio, affinity.scale(occhio, -1, 1, origin=(0, 0)), LineString([(-13, 89), (13, 89)]).buffer(1.6), *naso])
    return m.difference(buchi), [(-18, 16), (18, 16), (0, -10), (0, 44), (-26, 48), (26, 48), (-46, -28), (46, -28), (0, 64)]


def quadro():
    """Una cornice con dentro un'onda, i monti e il sole."""
    fuori = Polygon([(-88, -78), (88, -78), (88, 84), (-88, 84)]).buffer(7)
    gancio = LineString([(-34, -82), (0, -118), (34, -82)]).buffer(3.5)
    dentro = Polygon([(-68, -58), (68, -58), (68, 64), (-68, 64)])
    monti = Polygon([(-68, 64), (-68, 34), (-34, -14), (-10, 20), (18, -30), (52, 18), (68, 4), (68, 64)])
    mare = LineString([(x, 46 + 5 * math.sin(x / 9)) for x in range(-60, 61, 3)]).buffer(2.6)
    sole = Point(-32, -34).buffer(10)
    return unary_union([fuori.difference(dentro), gancio, monti.difference(mare), sole]), [(-32, -34), (18, -30), (-34, -14), (-78, -68), (78, -68), (-78, 74), (78, 74), (0, -116), (52, 18), (30, 22), (-46, 24)]


def segnaposto():
    """Il punto sulla mappa, con una stella al centro."""
    goccia = _curva((0, 104), ((-14, 66), (-70, 30), (-70, -30)), ((-70, -70), (-38, -100), (0, -100)), ((38, -100), (70, -70), (70, -30)), ((70, 30), (14, 66), (0, 104)))
    punti = [((40 if k % 2 == 0 else 17) * math.sin(k * math.pi / 5), -30 - (40 if k % 2 == 0 else 17) * math.cos(k * math.pi / 5)) for k in range(10)]
    return goccia.difference(Polygon(punti)), [(0, -30)] + [(1.32 * x, -30 + 1.32 * (y + 30)) for x, y in punti[::2]] + [(0, 80), (-30, 30), (30, 30)]


def lanterna():
    """La lampada delle processioni, con la fiamma."""
    anello = Point(0, -98).buffer(15).difference(Point(0, -98).buffer(8))
    tetto = Polygon([(-14, -84), (14, -84), (52, -48), (-52, -48)]).buffer(3)
    corpo = Polygon([(-46, -48), (46, -48), (38, 74), (-38, 74)]).difference(Polygon([(-35, -38), (35, -38), (29, 64), (-29, 64)]))
    base = Polygon([(-52, 74), (52, 74), (58, 92), (-58, 92)]).buffer(3)
    candela = Polygon([(-11, 26), (11, 26), (11, 66), (-11, 66)])
    fiamma = _curva((0, 20), ((-16, 18), (-14, -2), (0, -24)), ((14, -2), (16, 18), (0, 20)))
    return unary_union([anello, tetto, corpo, base, candela, fiamma]), [(0, 4), (0, -14), (-42, -44), (42, -44), (-50, 84), (50, 84), (0, -70), (0, 84)]


FIGURE = {"fuochi": fuoco, "sartiglia": stella, "carnevale": maschera, "mostre": quadro, "lumi": segnaposto, "settimana": lanterna}


def _linea(poly, mosso, seme):
    """Un contorno come le linee del mare della home: morbido e un po' tremolante."""
    r, out = random.Random(seme), []
    fasi = [(r.uniform(.03, .11), r.uniform(0, 6.3), r.uniform(.3, 1)) for _ in range(5)]
    for g in getattr(poly, "geoms", [poly]):
        giro, n = g.exterior.length, max(60, int(g.exterior.length / 2.2))
        pts = []
        for i in range(n):
            p = g.exterior.interpolate(i / n * giro)
            x, y = p.x, p.y
            pts.append((x + mosso * sum(a * math.sin(f * y + s) for f, s, a in fasi) / 2, y + mosso * sum(a * math.cos(f * x + s) for f, s, a in fasi) / 2))
        out.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z")
    return "".join(out)


def _piena(poly):
    return "".join("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in ring.coords) + "Z" for g in getattr(poly, "geoms", [poly]) for ring in (g.exterior, *g.interiors))


def disegno(nome, w, h, cx, cy, scala):
    forma, luci = FIGURE[nome]()
    sagoma = unary_union([Polygon(g.exterior) for g in getattr(forma, "geoms", [forma])])
    linee, d, passo = "", 9, 11
    while d * scala < math.hypot(w, h):
        linee += f'<path d="{_linea(sagoma.buffer(d).simplify(.3), min(1 + d / 22, 6), nome + str(int(d)))}"/>'
        d, passo = d + passo, passo * 1.13
    r = random.Random(nome)
    punti = "".join(f'<circle cx="{x}" cy="{y}" r="{(k := r.uniform(2.1, 4))*4.2:.1f}" fill="url(#alone)"/><circle cx="{x}" cy="{y}" r="{k:.1f}" fill="{LUCE}"/>' for x, y in luci)
    return (f'<svg width="{w}" height="{h}"><defs><radialGradient id="alone"><stop offset="0" stop-color="#ffe98a" stop-opacity=".85"/><stop offset="1" stop-color="#ffe98a" stop-opacity="0"/></radialGradient></defs>'
            f'<g transform="translate({cx} {cy}) scale({scala})"><g fill="none" stroke="{INK}" stroke-width="{2.6/scala:.2f}" stroke-opacity=".85">{linee}</g>'
            f'<path d="{_piena(forma)}" fill="{INK}" fill-rule="evenodd"/>{punti}</g></svg>')


# --------------------- pagina ---------------------

# larghezza, altezza, centro e scala della figura, margini (alto, lato, basso), titolo, data, testo
MISURE = {
    "link": (1200, 630, 925, 315, 2.35, (44, 52, 44), 108, 34, 25),
    "post": (1080, 1350, 540, 826, 2.45, (64, 64, 64), 140, 46, 34),
    "storia": (1080, 1920, 540, 1095, 2.7, (250, 72, 310), 156, 50, 38),
}


def pagina(nome, lang, formato):
    w, h, cx, cy, s, (su, lato, giu), t1, t2, t3 = MISURE[formato]
    titolo, quando, sotto = ARTICOLI[nome]["copertina"][lang]
    largo = 660 if formato == "link" else w - 2 * lato
    # sempre due righe, divise nel punto piu' equilibrato: con tre il titolo finisce sulla figura
    p = titolo.split()
    righe = min(((" ".join(p[:k]), " ".join(p[k:])) for k in range(1, len(p))), key=lambda r: max(map(len, r)))
    t1 = min(t1, int(largo / (max(map(len, righe)) * .58)))
    f = (QUI / "fonts").as_uri()
    sito = SITE.split("//")[1] + f"{root(lang)}/{FIXED['articles'][lang]}"
    return f"""<!DOCTYPE html><html lang="{lang}"><meta charset="utf-8"><style>
@font-face{{font-family:B;src:url({f}/big-shoulders-900.woff2);font-weight:900;size-adjust:118%}}@font-face{{font-family:M;src:url({f}/spline-sans-mono-latin-wght-normal.woff2);font-weight:300 700}}
*{{box-sizing:border-box;margin:0}}body{{width:{w}px;height:{h}px;position:relative;overflow:hidden;background:#dff0e0;color:{INK};font:500 {t3}px/1.35 M}}
.m{{position:absolute;border-radius:50%;filter:blur({int(w*.05)}px)}}svg{{position:absolute;inset:0}}
.t{{position:absolute;left:{lato}px;top:{su}px;width:{largo}px;display:flex;flex-direction:column;align-items:flex-start}}
.b{{position:absolute;left:{lato}px;right:{lato}px;bottom:{giu}px;display:flex;flex-direction:column;align-items:flex-start;gap:{int(t3*.6)}px}}
.logo{{font:900 {int(t2*1.55)}px/1 B;background:{INK};color:{CHIARO};border-radius:14px;padding:4px 18px}}
h1{{font:900 {t1}px/1 B;margin:{int(t2*.6)}px 0 {int(t2*.5)}px;white-space:nowrap}}
.d{{background:{LUCE};box-shadow:0 0 0 2.5px {INK};border-radius:14px;padding:{int(t2*.3)}px {int(t2*.55)}px;font-size:{t2}px;line-height:1.15}}
.c{{background:{CHIARO};border-radius:12px;padding:{int(t3*.35)}px {int(t3*.6)}px;max-width:{560 if formato == 'link' else largo}px}}.u{{background:{INK};color:{CHIARO}}}
</style><i class="m" style="background:{MARE};width:60%;height:34%;left:-18%;top:8%"></i><i class="m" style="background:#8cc2a0;width:62%;height:40%;right:-16%;top:38%"></i><i class="m" style="background:{MARE};width:56%;height:24%;left:4%;bottom:-6%;opacity:.8"></i>
{disegno(nome, w, h, cx, cy, s)}
<div class="t"><span class="logo">LUMI</span><h1>{'<br>'.join(map(e, righe))}</h1><span class="d">{e(quando)}</span></div>
<div class="b"><span class="c">{e(sotto)}</span><span class="c u">{e(sito)}</span></div></html>"""


def fai(nome, lang, formato):
    chrome = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chrome"))))
    w, h = MISURE[formato][:2]
    with tempfile.TemporaryDirectory() as tmp:
        html, png = Path(tmp) / "c.html", Path(tmp) / "c.png"
        html.write_text(pagina(nome, lang, formato), encoding="utf-8")
        subprocess.run([chrome, "--headless", "--no-sandbox", "--hide-scrollbars", f"--user-data-dir={tmp}/p", f"--window-size={w},{h}", f"--screenshot={png}", html.as_uri()], check=True, capture_output=True)
        with Image.open(png) as im:
            assert im.size == (w, h)
            im.convert("RGB").save(QUI / copertina(nome, lang, formato).lstrip("/"), quality=84, optimize=True, progressive=True)


def main():
    with ThreadPoolExecutor(3) as gruppo:
        list(gruppo.map(lambda x: fai(*x), [(n, k, f) for n in sys.argv[1:] or ARTICOLI for k in LANGS for f in FORMATI]))


if __name__ == "__main__":
    main()
