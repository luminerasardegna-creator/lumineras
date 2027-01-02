"""Il disegno di Sa Mesa: una tavola apparecchiata, a linee come fatta a mano (stile scelto da Lumi, 2/1/2027).

`python3 sito/tavolata.py` (serve Chrome) scrive:
- `sito/img/sa-mesa.webp`, per la home del sito (linee chiare sul color vino);
- `backend/static/story/sa-mesa.png`, per la copertina dei tavoli condivisi (linee blu sul rosa della web app).
Ogni tratto è calcolato qui: nessuna immagine di altri.
"""
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).parent
W, H = 1000, 900
SITO = dict(fondo="#6f1f33", linea="#fdeee6", vino="#f0a39a", fiamma="#fff0a6", fiore="#f0a39a")
APP = dict(fondo="#FCEFF2", linea="#143A68", vino="#E691A8", fiamma="#FFD95E", fiore="#E691A8")


class Foglio:
    """Un foglio su cui si disegna a pennino: il tratto trema un poco, si ingrossa e si assottiglia."""

    def __init__(self, colori):
        self.c, self.s, self.r = colori, [], random.Random(11)

    def curva(self, punti, chiusa=False, passi=8):
        p = list(punti)
        n = len(p)
        if n == 2 and not chiusa:
            (a, b), (c, d) = p
            return [(a + (c - a) * i / passi, b + (d - b) * i / passi) for i in range(passi + 1)]
        prendi = (lambda i: p[i % n]) if chiusa else (lambda i: p[max(0, min(n - 1, i))])
        out = []
        for i in range(n if chiusa else n - 1):
            a, b, c, d = (prendi(i + k) for k in (-1, 0, 1, 2))
            for j in range(passi):
                t = j / passi
                out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
        return out + [out[0] if chiusa else p[-1]]

    def _path(self, q, colore):
        self.s.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in q)}Z" fill="{colore}"/>')

    def piena(self, punti, colore=None, dritta=False):
        self._path(punti if dritta else self.curva(punti, True), colore or self.c["fondo"])

    def tratto(self, punti, w=5.0, chiusa=False, dritta=False, trema=1.1):
        q = list(punti) if dritta else self.curva(punti, chiusa)
        if dritta:
            q = [pt for a, b in zip(q, q[1:]) for pt in self.curva((a, b))[:-1]] + [q[-1]]
        f1, f2, f3 = (self.r.uniform(0, 6.28) for _ in range(3))
        lung, sx, dx = 0.0, [], []
        tot = sum(math.dist(a, b) for a, b in zip(q, q[1:])) or 1
        for i, (x, y) in enumerate(q):
            a, b = q[max(0, i - 1)], q[min(len(q) - 1, i + 1)]
            if i:
                lung += math.dist(q[i - 1], q[i])
            vx, vy = b[0] - a[0], b[1] - a[1]
            m = math.hypot(vx, vy) or 1
            nx, ny = -vy / m, vx / m
            o = trema * (math.sin(lung / 23 + f1) + 0.6 * math.sin(lung / 9.5 + f2))
            g = w * (0.82 + 0.3 * math.sin(lung / 47 + f3)) / 2
            if not chiusa:
                g *= min(1, 0.4 + lung / 16, 0.4 + (tot - lung) / 16)
            sx.append((x + nx * (o + g), y + ny * (o + g)))
            dx.append((x + nx * (o - g), y + ny * (o - g)))
        self._path(sx + dx[::-1], self.c["linea"])

    def forma(self, punti, w=5.0, colore=None, dritta=False):
        """Una figura chiusa: copre quello che ha dietro, poi il contorno."""
        self.piena(punti, colore, dritta)
        self.tratto(punti + [punti[0]] if dritta else punti, w, chiusa=not dritta, dritta=dritta)

    def ovale(self, x, y, a, b, w=5.0, da=0, fino=360, pieno=True, colore=None):
        giro = fino - da
        n = max(5, round(giro / 24))
        pt = [(x + a * math.cos(math.radians(da + giro * i / n)), y + b * math.sin(math.radians(da + giro * i / n))) for i in range(n + (giro < 360))]
        if giro < 360:
            self.tratto(pt, w)
        elif pieno:
            self.forma(pt, w, colore)
        else:
            self.tratto(pt, w, chiusa=True)


def calice(f, x, y, k=1.0, vino=True):
    P = lambda *q: [(x + a * k, y + b * k) for a, b in q]
    f.ovale(x, y, 36 * k, 9 * k, 4.5)
    f.forma(P((-4, -3), (-3, -50), (-5, -92), (5, -92), (3, -50), (4, -3)), 3.6)
    coppa = P((-36, -210), (-43, -170), (-36, -120), (0, -92), (36, -120), (43, -170), (36, -210))
    f.piena(f.curva(coppa), dritta=True)
    if vino:
        f.piena(f.curva(P((-42, -160), (-36, -120), (0, -92), (36, -120), (42, -160))), f.c["vino"], dritta=True)
    f.tratto(coppa, 5)
    f.ovale(x, y - 210 * k, 36 * k, 8 * k, 4)
    if vino:
        f.ovale(x, y - 160 * k, 41 * k, 8 * k, 3.6, colore=f.c["vino"])
    f.tratto(P((-27, -190), (-32, -172)), 3)


def piatto(f, x, y, a, b):
    f.ovale(x, y + b * .2, a, b, 5)
    f.ovale(x, y, a, b, 5)
    f.ovale(x, y + 1, a * .68, b * .64, 3.8)


def rametto(f, punti, n=5, l=24, w=3.8, bacche=False):
    q = f.curva(punti)
    f.tratto(punti, w)
    for i in range(1, n + 1):
        j = int(len(q) * (0.25 + 0.72 * i / n)) - 1
        x, y = q[j]
        a = math.atan2(q[j][1] - q[j - 3][1], q[j][0] - q[j - 3][0])
        for s in (-1, 1):
            g = a + s * 0.85
            ux, uy = math.cos(g), math.sin(g)
            if bacche and i % 2:
                f.tratto([(x, y), (x + ux * l * .7, y + uy * l * .7)], 3)
                f.ovale(x + ux * l, y + uy * l, l * .3, l * .3, 3, colore=f.c["fiore"])
            else:
                f.forma([(x, y), (x + ux * l * .55 - uy * l * .24, y + uy * l * .55 + ux * l * .24), (x + ux * l * 1.15, y + uy * l * 1.15), (x + ux * l * .55 + uy * l * .24, y + uy * l * .55 - ux * l * .24)], 3.2)


def margherita(f, x, y, r, giro=0.0, n=9):
    for i in range(n):
        a = giro + i * 2 * math.pi / n
        ux, uy = math.cos(a), math.sin(a)
        f.forma([(x + ux * r * .25, y + uy * r * .25), (x + ux * r * .75 - uy * r * .24, y + uy * r * .75 + ux * r * .24), (x + ux * r * 1.05, y + uy * r * 1.05), (x + ux * r * .75 + uy * r * .24, y + uy * r * .75 - ux * r * .24)], 3.6)
    f.ovale(x, y, r * .3, r * .28, 3.6, colore=f.c["fiamma"])


def papavero(f, x, y, r, giro=0.0):
    """Visto di fronte: quattro petali larghi, il cuore e i pistilli."""
    for i in (0, 2, 1, 3):
        a = giro + i * math.pi / 2
        ux, uy = math.cos(a), math.sin(a)
        P = lambda u, v: (x + (ux * u - uy * v) * r, y + (uy * u + ux * v) * r)
        f.forma([P(.05, 0), P(.3, .55), P(.75, .68), P(1, .3), P(.93, 0), P(1.02, -.32), P(.72, -.68), P(.3, -.55)], 4.2, f.c["fiore"])
        f.tratto([P(.5, .1), P(.78, .16)], 2.8)
        f.tratto([P(.5, -.14), P(.74, -.24)], 2.8)
    f.ovale(x, y, r * .25, r * .24, 4, colore=f.c["linea"])
    for i in range(9):
        a = i * 2 * math.pi / 9
        f.ovale(x + math.cos(a) * r * .42, y + math.sin(a) * r * .42, 2, 2, 2.4, colore=f.c["linea"])


def spiga(f, punti):
    f.tratto(punti, 3.6)
    q = f.curva(punti)
    for i in range(6):
        x, y = q[-1 - i * 2]
        a = math.atan2(q[-1][1] - q[-6][1], q[-1][0] - q[-6][0])
        for s in (-1, 1):
            g = a + s * .5
            f.forma([(x, y), (x + math.cos(g) * 12 - math.sin(g) * 5, y + math.sin(g) * 12 + math.cos(g) * 5), (x + math.cos(g) * 25, y + math.sin(g) * 25), (x + math.cos(g) * 12 + math.sin(g) * 5, y + math.sin(g) * 12 - math.cos(g) * 5)], 2.8)


def candela(f, x, y, alta):
    f.ovale(x, y, 40, 11, 4.6)
    f.ovale(x + 49, y - 4, 11, 9, 4, pieno=False)
    f.forma([(x - 17, y - 4), (x - 14, y - 32), (x + 14, y - 32), (x + 17, y - 4)], 4.4, dritta=True)
    f.forma([(x - 9, y - 30), (x - 8, y - alta), (x + 8, y - alta), (x + 9, y - 30)], 4.4, dritta=True)
    f.tratto([(x + 8, y - alta + 4), (x + 12, y - alta + 26), (x + 8, y - alta + 42)], 3.4)
    f.tratto([(x, y - alta), (x + 1, y - alta - 12)], 3.4)
    f.forma([(x, y - alta - 8), (x - 9, y - alta - 22), (x + 1, y - alta - 50), (x + 9, y - alta - 22)], 3.8, f.c["fiamma"])


def posata(f, x, y, giro, tipo):
    def P(*q):
        a = math.radians(giro)
        return [(x + u * math.cos(a) - v * math.sin(a), y + (u * math.sin(a) + v * math.cos(a)) * .8) for u, v in q]
    if tipo == "forchetta":
        f.forma(P((-5, 75), (-3, -8), (-15, -30), (-15, -42), (15, -42), (15, -30), (3, -8), (5, 75)), 4)
        for u in (-14, -5, 5, 14):
            f.tratto(P((u, -38), (u, -76)), 4)
    elif tipo == "coltello":
        f.forma(P((-5, 75), (-5, -5), (-7, -70), (2, -82), (10, -50), (6, -5), (5, 75)), 4)
        f.tratto(P((-5, 0), (6, 0)), 3)
    else:
        f.forma(P((-4, 75), (-3, -14), (3, -14), (4, 75)), 3.8)
        f.forma(P((0, -12), (-15, -34), (-11, -62), (0, -70), (11, -62), (15, -34)), 4)


def disegno(colori):
    f = Foglio(colori)
    # la tavola: tovaglia che cade a pieghe, bordo ricamato a rombi e pavoncelle, piano
    orlo = lambda t: (500 + 468 * math.cos(t), 560 + 178 * math.sin(t))
    giu = [orlo(math.pi * i / 16) for i in range(17)]
    fondo = [(500 + (x - 500) * 1.0, y + 132 + 9 * math.cos(i * math.pi)) for i, (x, y) in enumerate(giu)]
    f.tratto([(32, 566)] + fondo[::-1] + [(968, 566)], 5)
    for i in range(1, 16):
        x, y = giu[i]
        f.tratto([(x, y + 8), (x + (1 if i % 2 else -2), y + 30 + 12 * (i % 3))], 3)
    for dy in (58, 112):
        f.tratto([(x, y + dy) for x, y in giu], 3)
    for i in range(2, 17):
        x, y = orlo(math.pi * i / 18)
        y += 85
        k = max(.45, math.sin(math.pi * i / 18))
        if i % 2:
            f.forma([(x, y - 18), (x + 17 * k, y), (x, y + 18), (x - 17 * k, y)], 3.4, dritta=True)
            f.ovale(x, y, 4 * k, 4, 2.6, colore=f.c["fiore"])
        else:
            v = k if i < 9 else -k
            f.forma([(x + a * v, y + b) for a, b in ((-20, 4), (-27, -16), (-16, -9), (-11, -19), (-4, -7), (7, -7), (11, -18), (19, -19), (30, -10), (20, -6), (17, 7), (4, 14), (-10, 13))], 3, f.c["fiore"], dritta=True)
            f.tratto([(x - 2, y + 13), (x - 2, y + 20)], 2.6)
            f.tratto([(x + 4, y + 13), (x + 4, y + 20)], 2.6)
    f.ovale(500, 560, 468, 178, 5.5)

    # dietro: bottiglia, candele, brocca con i fiori di campo
    b = lambda *q: [(238 + u, 505 + v) for u, v in q]
    f.forma(b((-34, -4), (-35, -120), (-26, -150), (-12, -172), (-12, -232), (12, -232), (12, -172), (26, -150), (35, -120), (34, -4), (0, 6)), 5)
    f.forma(b((-13, -214), (-14, -240), (14, -240), (13, -214)), 4, f.c["linea"], dritta=True)
    f.forma(b((-34, -100), (34, -100), (34, -38), (-34, -38)), 3.8, dritta=True)
    f.forma(b((0, -90), (15, -69), (0, -48), (-15, -69)), 3, f.c["vino"], dritta=True)
    candela(f, 336, 486, 176)
    candela(f, 694, 476, 214)

    gambi = [(500, 330), (500, 250)]
    for cima in ((392, 190), (610, 200), (440, 96), (566, 100), (500, 150), (380, 270), (626, 282)):
        f.tratto([gambi[0], ((cima[0] + 500) / 2, (cima[1] + 300) / 2 - 4), cima], 3.8)
    rametto(f, [(490, 330), (440, 220), (372, 110)], 6, 25, bacche=True)
    rametto(f, [(510, 330), (560, 210), (636, 112)], 6, 25, bacche=True)
    rametto(f, [(490, 340), (430, 306), (376, 282)], 4, 25)
    rametto(f, [(510, 340), (576, 312), (634, 306)], 4, 25)
    spiga(f, [(498, 330), (490, 190), (478, 60)])
    spiga(f, [(504, 330), (524, 180), (530, 44)])
    margherita(f, 440, 118, 40, .2)
    margherita(f, 576, 128, 42, .5)
    papavero(f, 508, 160, 44, 0.3)
    papavero(f, 402, 208, 42, 0.6)
    papavero(f, 608, 222, 44, 0.1)
    margherita(f, 462, 244, 44, .1)
    margherita(f, 552, 254, 42, .35)
    papavero(f, 506, 306, 40, 0.5)
    rametto(f, [(470, 340), (440, 326), (404, 332)], 3, 22)
    rametto(f, [(530, 340), (566, 330), (602, 344)], 3, 22)
    v = lambda *q: [(504 + a, 500 + c) for a, c in q]
    f.tratto(v((52, -128), (104, -126), (98, -66), (58, -44)), 5)
    f.tratto(v((52, -114), (88, -112), (84, -74), (62, -58)), 4)
    f.forma(v((-46, -162), (-36, -138), (-62, -84), (-56, -30), (-36, 0), (0, 7), (36, 0), (56, -30), (62, -84), (36, -138), (46, -162), (0, -152)), 5.2)
    for dy in (-96, -44):
        f.tratto(v((-60, dy), (0, dy + 11), (60, dy)), 3.6)
    for i in range(-2, 3):
        f.tratto(v((i * 21 - 9, -60 + 2 - abs(i) * 3), (i * 21, -78 - abs(i) * 3), (i * 21 + 9, -60 + 2 - abs(i) * 3)), 3.4)

    # in mezzo: pane carasau e formaggio, con i posti ai lati
    for i in range(5):
        f.ovale(772 + (3, -4, 5, -2, 0)[i], 548 - i * 9, 88, 23, 4)
    for x, y, a in ((730, 508, 13), (772, 517, 17), (812, 508, 12), (768, 501, 9)):
        f.ovale(x, y, a, a * .3, 2.8)
    f.forma([(350, 534), (352, 574), (402, 590), (452, 574), (454, 534)], 4.8)
    f.ovale(402, 534, 52, 15, 4.4)
    f.tratto([(402, 534), (448, 542)], 3.4)
    f.tratto([(402, 534), (416, 549), (417, 586)], 3.4)
    piatto(f, 168, 582, 102, 31)
    piatto(f, 846, 604, 98, 30)
    rametto(f, [(128, 588), (168, 580), (208, 578)], 4, 15, 3)
    rametto(f, [(806, 608), (846, 602), (884, 602)], 4, 15, 3)
    calice(f, 110, 530, .86)
    calice(f, 898, 540, .86)

    # davanti: il posto apparecchiato per chi arriva
    piatto(f, 500, 654, 138, 42)
    f.forma([(458, 664), (468, 628), (540, 630), (532, 667)], 4, dritta=True)
    f.tratto([(468, 628), (482, 622), (551, 625), (540, 630)], 3.2, dritta=True)
    f.tratto([(551, 625), (545, 660), (532, 667)], 3.2, dritta=True)
    f.tratto([(482, 647), (494, 641), (505, 648), (519, 643)], 3)
    calice(f, 292, 648, .98)
    calice(f, 664, 628, .98)
    posata(f, 324, 690, 12, "forchetta")
    posata(f, 672, 692, -12, "coltello")
    posata(f, 710, 684, -16, "cucchiaio")
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">{"".join(f.s)}</svg>'


def png(svg: str, dove: Path, largo: int):
    from PIL import Image
    chrome = "google-chrome" if sys.platform != "darwin" else "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    with tempfile.TemporaryDirectory() as t:
        pagina, foto = Path(t) / "p.html", Path(t) / "p.png"
        pagina.write_text(f'<body style="margin:0">{svg.replace("<svg ", f"<svg width={W*2} height={H*2} style=display:block ", 1)}', encoding="utf-8")
        subprocess.run([chrome, "--headless", "--no-sandbox", "--hide-scrollbars", "--default-background-color=00000000", f"--window-size={W*2},{H*2}",
                        f"--screenshot={foto}", pagina.as_uri()], check=True, capture_output=True)
        im = Image.open(foto).convert("RGBA").resize((largo, round(largo * H / W)), Image.LANCZOS)
        if dove.suffix == ".webp":
            im.save(dove, quality=80, method=6)
        else:
            im.quantize(256, method=Image.Quantize.FASTOCTREE).save(dove, optimize=True)


if __name__ == "__main__":
    png(disegno(SITO), QUI / "img" / "sa-mesa.webp", 1200)
    png(disegno(APP), QUI.parent / "backend" / "static" / "story" / "sa-mesa.png", 1000)
