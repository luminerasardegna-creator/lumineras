"""The drawings of Sa Mesa: the big table in the header and one scene for each theme or kind of venue.

`python3 frontend/scripts/mesa-art.py` (needs Chrome and Pillow) writes frontend/assets/images/mesa/*.webp.
Every shape is written here: no picture, and no real person, comes from elsewhere.
"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "assets/images/mesa"
VINO, SCURO, CORALLO, ROSA, ZAFF, CREMA, MARE, OLIVA, NOTTE, BIANCO = (
    "#7B1E3A", "#551229", "#E4523C", "#F7A99B", "#F9B934", "#FFF1E0", "#17807F", "#73822F", "#2C2456", "#FFFFFF")
PANE, CROSTA, LEGNO = "#F3CF8E", "#D99A4A", "#A85E36"


def g(x, y, *parts, s=1.0, r=0):
    return f'<g transform="translate({x} {y}) rotate({r}) scale({s})">{"".join(parts)}</g>'


def p(d, f="none", st=None, w=0, extra=""):
    return f'<path d="{d}" fill="{f}"' + (f' stroke="{st}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"' if st else "") + f" {extra}/>"


def c(x, y, r, f, ry=None, extra=""):
    return f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r if ry is None else ry}" fill="{f}" {extra}/>'


def box(x, y, w, h, f, r=0, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" {extra}/>'


# ---- the woven band: diamonds and little hens, as on Sardinian blankets and breads
def rombo(x, y, a, b, f, dentro):
    return p(f"M{x} {y-b}L{x+a} {y}L{x} {y+b}L{x-a} {y}Z", f) + p(f"M{x} {y-b*.45}L{x+a*.45} {y}L{x} {y+b*.45}L{x-a*.45} {y}Z", dentro)


def pavoncella(x, y, f, s=1.0, flip=False):
    k = -s if flip else s
    return (f'<g transform="translate({x} {y}) scale({k} {s})">'
            + p("M-30 -22L-12 -4Q4 2 12 -12Q14 -26 26 -24L36 -17L27 -13Q28 20 0 22Q-26 20 -30 -22Z", f)
            + p("M-4 22L-7 32M8 21L8 32", st=f, w=3.5) + p("M20 -25L18 -33M24 -25L25 -34M28 -23L32 -31", st=f, w=3) + "</g>")


def fascia(y, w, f1, f2, dentro, passo=150):
    out = [p(f"M0 {y-44}H{w}M0 {y+44}H{w}", st=f1, w=5)]
    n = int(w / passo) + 2
    for i in range(n):
        x = i * passo
        out += [rombo(x, y, 30, 32, f1, dentro), pavoncella(x + passo / 2, y, f2, .95, i % 2 == 1)]
    return "".join(out)


# ---- what stands on the table (0,0 is where it touches the cloth)
def ombra(r, ry=9):
    return c(r * .18, 2, r, "#000000", ry, 'opacity=".16"')


def bicchiere(f=CORALLO, vetro="#FFFFFF"):
    return ombra(34) + p("M-4 -2L-4 -78H4L4 -2Z", vetro, extra='opacity=".85"') + c(0, -2, 30, vetro, 7, 'opacity=".85"') + \
        p("M-40 -176Q-46 -78 0 -74Q46 -78 40 -176Z", vetro, extra='opacity=".45"') + p("M-42 -138Q-40 -80 0 -78Q40 -80 42 -138Z", f) + \
        c(0, -138, 42, f, 8) + c(0, -138, 42, BIANCO, 8, 'opacity=".22"') + p("M-28 -160Q-30 -120 -20 -100", st=BIANCO, w=5, extra='opacity=".7"')


def bottiglia(f=SCURO, et=CREMA, seg=CORALLO):
    return ombra(48, 10) + p("M-40 0V-178Q-40 -214 -17 -234V-306H17V-234Q40 -214 40 -178V0Q40 6 34 6H-34Q-40 6 -40 0Z", f) + \
        box(-20, -312, 40, 50, seg, 6) + box(-40, -152, 80, 96, et) + rombo(0, -104, 24, 30, seg, et) + \
        p("M-27 -186V-30", st=BIANCO, w=6, extra='opacity=".25"')


def piatto(r=120, f=BIANCO, bordo=MARE):
    return ombra(r, 20) + c(0, -8, r, f, r * .24) + c(0, -11, r * .97, bordo, r * .215) + c(0, -11, r * .88, f, r * .19) + c(0, -9, r * .66, "#F4E7D8", r * .13)


def culurgiones():
    def uno(x, y, r):
        return g(x, y, p("M-44 6Q-40 -30 0 -33Q40 -30 46 4Q30 20 0 20Q-32 20 -44 6Z", PANE), p("M-44 6Q-32 20 0 20Q30 20 46 4Q30 12 0 12Q-30 12 -44 6Z", CROSTA),
                 p("M-36 -6L-22 -24L-14 -8L0 -29L10 -8L24 -24L36 -4", st=CROSTA, w=5), r=r)
    return piatto(150) + uno(-58, -32, -6) + uno(56, -30, 7) + uno(0, -60, 0) + uno(2, -22, 2) + \
        p("M-70 -14Q-20 6 40 -4Q80 -8 84 -20Q50 -16 10 -18Q-40 -20 -70 -14Z", CORALLO) + g(4, -90, foglie(MARE), s=.55)


def foglie(f=OLIVA):
    return p("M0 0Q-34 -8 -44 -40Q-8 -40 0 0Z", f) + p("M0 0Q34 -8 44 -40Q8 -40 0 0Z", f) + p("M0 0Q-18 -34 0 -64Q18 -34 0 0Z", f)


def carasau():
    fogli = [c(6 - i * 4, -14 - i * 15, 122, ("#EFC57D", "#F7DCA6")[i % 2], 24) + p(f"M{-112-i*4} {-10-i*15}Q{6-i*4} {24-i*15} {126-i*4} {-10-i*15}", st=CROSTA, w=3) for i in range(5)]
    bolle = "".join(c(x, y, r, CROSTA, r * .4, 'opacity=".6"') for x, y, r in ((-60, -78, 14), (-10, -66, 18), (40, -80, 13), (70, -70, 10), (-20, -86, 9)))
    return ombra(126, 22) + "".join(fogli) + bolle


def brocca(f=MARE, dec=CREMA):
    return ombra(66, 12) + p("M58 -130Q112 -128 96 -76Q86 -46 52 -40", st=f, w=15) + p("M-46 0Q-84 -60 -52 -118Q-36 -144 -40 -184L44 -184Q36 -146 54 -118Q84 -60 46 0Z", f) + \
        p("M-40 -184L-58 -196L44 -190V-178H-40Z", f) + p("M-64 -76L-48 -56L-32 -76L-16 -56L0 -76L16 -56L32 -76L48 -56L64 -76", st=dec, w=6) + p("M-60 -98H62M-62 -38H60", st=dec, w=5)


def fiori():
    def uno(x, y, r, f, cu):
        return g(x, y, *[c(0, -r * .62, r * .36, f, r * .5, f'transform="rotate({k*60})"') for k in range(6)], c(0, 0, r * .3, cu))
    steli = p("M0 0Q-10 -60 -62 -92M0 0Q0 -70 4 -130M0 0Q14 -60 70 -84M0 0Q-24 -40 -96 -44M0 0Q30 -30 100 -36", st=OLIVA, w=6)
    return steli + g(-92, -46, foglie(), s=.7, r=-60) + g(98, -36, foglie(), s=.7, r=62) + g(-22, -130, foglie(), s=.6, r=-20) + uno(-62, -98, 46, CORALLO, ZAFF) + uno(6, -140, 50, ROSA, VINO) + uno(72, -92, 44, ZAFF, VINO) + uno(8, -58, 40, BIANCO, ZAFF)


def uva(f=VINO, l="#A83A5C"):
    a = [(-44, -70), (-14, -74), (16, -74), (46, -68), (-30, -46), (0, -48), (30, -45), (-16, -22), (16, -22), (62, -42), (0, -2)]
    return ombra(60) + "".join(c(x, y - 14, 19, f) + c(x - 6, y - 20, 5, l) for x, y in a) + p("M4 -98Q8 -118 26 -126", st=LEGNO, w=7) + g(-8, -98, foglie(), s=.8, r=-50)


def formaggio():
    return ombra(92, 14) + p("M-90 0V-56L70 -84Q96 -66 96 -44V0Z", "#F7D277") + p("M-90 -56L70 -84Q96 -66 96 -44Z", "#FBE6AC") + p("M-90 0V-10H96V0Z", LEGNO) + c(-40, -30, 11, "#E2B04C") + c(20, -42, 8, "#E2B04C") + c(56, -24, 12, "#E2B04C")


def candela(f=CREMA):
    return ombra(26, 7) + c(0, -2, 30, ZAFF, 8) + box(-10, -128, 20, 126, f, 4) + c(0, -152, 34, ZAFF, 34, 'opacity=".28"') + p("M0 -178Q20 -150 0 -132Q-20 -150 0 -178Z", ZAFF) + p("M0 -158Q9 -144 0 -136Q-9 -144 0 -158Z", BIANCO)


def libro(w, f, d, y):
    return box(-w / 2, y - 34, w, 34, f, 6) + box(-w / 2 + 12, y - 28, w - 12, 22, "#FBF1E2") + p(f"M{-w/2+12} {y-17}H{w/2}", st="#E0CDB3", w=2) + box(-w / 2, y - 34, 15, 34, f, 5) + box(-w / 2 + 34, y - 34, 12, 34, d)


def tazza(f=BIANCO, d=CORALLO, fumo=True):
    return ombra(74, 12) + c(0, -4, 76, f, 14) + c(0, -7, 62, "#EAD9C6", 9) + p("M50 -70Q92 -72 82 -42Q74 -22 42 -24", st=f, w=11) + p("M-54 -88H54Q54 -10 0 -10Q-54 -10 -54 -88Z", f) + c(0, -88, 54, f, 13) + c(0, -87, 46, "#5B2E1C", 9) + \
        p("M-53 -66L-36 -50L-18 -66L0 -50L18 -66L36 -50L53 -66", st=d, w=6) + (not fumo and " " or p("M-16 -112Q-30 -132 -14 -150Q2 -168 -12 -188M18 -112Q4 -132 20 -150Q36 -168 22 -188", st=BIANCO, w=7, extra='opacity=".6"'))


def fumetto(w, h, f, righe, punta=1):
    x = w / 2
    return p(f"M{-x+30} {-h}H{x-30}Q{x} {-h} {x} {-h+30}V-30Q{x} 0 {x-30} 0H{24*punta+14}L{46*punta} 42L{24*punta-22} 0H{-x+30}Q{-x} 0 {-x} -30V{-h+30}Q{-x} {-h} {-x+30} {-h}Z", f) + righe


# ---- people: nobody in particular
def persona(x, y, pelle, cap, maglia, stile, s=1.0, r=0, dec=CREMA, occ="arco"):
    dietro = {"lungo": p("M-64 -196Q-70 -292 0 -294Q70 -292 66 -196Q66 -110 82 -74H-82Q-62 -110 -64 -196Z", cap),
              "ricci": "".join(c(a, b, 36, cap) for a, b in ((-54, -214), (-60, -176), (56, -214), (62, -176), (-38, -252), (0, -268), (38, -252), (-56, -140), (58, -140))),
              "chignon": c(0, -300, 32, cap)}.get(stile, "")
    sopra = {"lungo": p("M-58 -196Q-56 -274 4 -274Q58 -272 58 -196Q44 -238 6 -248Q-30 -240 -58 -196Z", cap),
             "ricci": "".join(c(a, b, 23, cap) for a, b in ((-44, -236), (-16, -252), (16, -252), (44, -236))),
             "corto": p("M-60 -186Q-70 -282 6 -284Q68 -280 60 -186L52 -214Q22 -222 -6 -238Q-34 -222 -52 -214Z", cap),
             "chignon": p("M-59 -190Q-64 -280 0 -280Q64 -280 59 -190Q48 -234 0 -244Q-48 -234 -59 -190Z", cap),
             "barba": p("M-60 -190Q-66 -282 0 -282Q66 -282 60 -190L52 -222Q0 -246 -52 -222Z", cap) + p("M-57 -184Q-56 -108 0 -106Q56 -108 57 -184Q46 -158 24 -160Q0 -168 -24 -160Q-46 -158 -57 -184Z", cap),
             "velo": p("M-66 -170Q-84 -290 0 -292Q84 -290 66 -170Q60 -236 0 -246Q-60 -236 -66 -170Z", cap)}[stile]
    occhi = p("M-34 -188Q-25 -199 -16 -188M16 -188Q25 -199 34 -188", st="#3A1A1A", w=5) if occ == "arco" else c(-24, -190, 5.5, "#3A1A1A") + c(24, -190, 5.5, "#3A1A1A")
    viso = c(-60, -184, 11, pelle, 15) + c(60, -184, 11, pelle, 15) + c(0, -192, 59, pelle, 68)
    return g(x, y, dietro, p("M-24 -146H24V-84Q0 -62 -24 -84Z", pelle), p("M-24 -128Q0 -104 24 -128V-112Q0 -92 -24 -112Z", "#000", extra='opacity=".12"'),
             p("M-132 40Q-136 -72 -60 -94L-26 -104Q0 -74 26 -104L60 -94Q136 -72 132 40Z", maglia), p("M-32 -102Q0 -64 32 -102", st=dec, w=8),
             viso, sopra, occhi, c(-37, -166, 11, CORALLO, 8, 'opacity=".4"') + c(37, -166, 11, CORALLO, 8, 'opacity=".4"'),
             p("M-22 -158Q0 -130 22 -158Q0 -152 -22 -158Z", BIANCO, "#3A1A1A", 3.5), p("M0 -186Q-7 -172 2 -170", st="#3A1A1A", w=3.5, extra='opacity=".5"'), s=s, r=r)


def braccio(x1, y1, qx, qy, x2, y2, maglia, pelle, f=CORALLO, r=0, s=.62):
    """An arm that raises a glass."""
    mx, my = (x1 + 2 * qx + x2) / 4, (y1 + 2 * qy + y2) / 4
    return p(f"M{x1} {y1}Q{qx} {qy} {x2} {y2}", st=pelle, w=30) + p(f"M{x1} {y1}Q{(x1+qx)/2} {(y1+qy)/2} {mx} {my}", st=maglia, w=46) + \
        g(x2, y2 + 34, bicchiere(f).replace(ombra(34), ""), s=s, r=r) + c(x2, y2, 19, pelle, 16)


def scena(nome, fondo, sole, tovaglia, f1, f2, *cose, alto=None, w=1200, h=720, piano=470):
    """A flat wall with a big sun, a cloth with its woven band, and the things on the table."""
    return nome, w, h, "".join([box(0, 0, w, h, fondo), sole, alto or "", box(0, piano, w, h - piano, tovaglia), box(0, piano, w, 16, "#000", extra='opacity=".10"'), fascia(h - 82, w, f1, f2, tovaglia), *cose])


def hero():
    w, h, piano = 1400, 700, 470
    gente = [
        persona(210, 470, "#E9B48E", "#2A1A18", MARE, "ricci", r=-3),
        persona(455, 455, "#F4CBA8", "#B8612B", ZAFF, "barba", r=2, dec=VINO),
        persona(700, 445, "#8C5636", "#1E1413", BIANCO, "chignon", dec=CORALLO),
        persona(945, 455, "#F1C29C", "#D8D2CC", "#2F5FA3", "corto", r=-2),
        persona(1190, 470, "#DFA47A", "#4A2418", ROSA, "lungo", r=3, dec=VINO),
    ]
    sfondo = box(0, 0, w, h, CORALLO) + c(700, 420, 560, "#F0694B") + c(700, 420, 400, "#F8875F")
    luci = p("M0 40Q350 130 700 60M700 60Q1050 130 1400 40", st=VINO, w=5) + c(700, 58, 9, VINO) + "".join(g(x, y, c(0, 16, 30, ZAFF, extra='opacity=".35"'), c(0, 16, 15, "#FFE9A8")) for x, y in ((120, 66), (290, 86), (460, 84), (620, 64), (790, 64), (950, 84), (1120, 84), (1290, 64)))
    tavola = p(f"M0 {piano}Q700 {piano-50} 1400 {piano}V{h}H0Z", VINO) + p(f"M0 {piano}Q700 {piano-50} 1400 {piano}V{piano+14}Q700 {piano-36} 0 {piano+14}Z", "#000", extra='opacity=".14"')
    return "apertura", w, h, sfondo + luci + "".join(gente) + tavola + fascia(h - 62, w, ROSA, ZAFF, VINO) + \
        braccio(300, 455, 345, 400, 330, 330, MARE, "#E9B48E", "#A31D42", r=10) + braccio(375, 450, 400, 400, 398, 340, ZAFF, "#F4CBA8", ZAFF, r=-8) + \
        braccio(1030, 455, 1070, 400, 1046, 336, "#2F5FA3", "#F1C29C", "#A31D42", r=8) + braccio(1105, 458, 1100, 400, 1112, 346, ROSA, "#DFA47A", ZAFF, r=-8) + \
        g(150, 560, carasau(), s=.85) + g(400, 560, culurgiones(), s=.82) + g(700, 565, brocca(MARE), s=.62) + g(700, 455, fiori(), s=.72) + g(830, 560, bicchiere(ZAFF), s=.7) + g(575, 560, bicchiere(CORALLO), s=.7) + \
        g(1010, 560, formaggio(), s=.9) + g(1190, 565, uva("#8E3F8A", "#C27ABF"), s=.85) + g(1310, 560, candela(), s=.8)


def tema_sarda():
    return scena("sarda", CORALLO, c(600, 430, 330, "#F47B58"), VINO, ROSA, ZAFF,
                 g(255, 545, carasau(), s=1.25), g(905, 520, bottiglia("#3E4A1E", CREMA, CORALLO), s=1.15), g(1060, 545, bicchiere(ZAFF), s=1.15), g(600, 560, culurgiones(), s=1.5))


def tema_vino():
    colline = p("M0 470V350Q180 250 380 350Q560 240 800 340Q1000 250 1200 330V470Z", "#A63355") + p("M0 470V420Q260 330 560 420Q860 340 1200 420V470Z", "#8E2647")
    return scena("vino", "#F59C8A", c(880, 230, 120, ZAFF), SCURO, ROSA, ZAFF,
                 g(470, 545, bottiglia("#2B0C18", CREMA, CORALLO), s=1.35), g(670, 560, bicchiere("#A31D42"), s=1.55), g(850, 545, bicchiere("#F6C65B"), s=1.45), g(260, 560, uva("#8E3F8A", "#C27ABF"), s=1.35), g(1040, 555, formaggio(), s=1.05), alto=colline)


def tema_lingue():
    def t(x, y, s, f, n=46):
        return f'<text x="{x}" y="{y}" font-family="Playfair Display,Georgia,serif" font-weight="700" font-size="{n}" fill="{f}" text-anchor="middle">{s}</text>'
    return scena("lingue", "#136C74", c(600, 440, 340, "#1E8A8A"), ZAFF, VINO, CORALLO,
                 g(275, 385, fumetto(290, 130, CORALLO, t(0, -46, "Ajò!", BIANCO, 64))), g(600, 190, fumetto(250, 112, BIANCO, t(0, -38, "Ciao!", VINO, 54), -1)), g(925, 385, fumetto(300, 130, ROSA, t(0, -46, "Hello!", SCURO, 60), -1)),
                 g(330, 560, tazza(BIANCO, CORALLO, False), s=1.15), g(880, 560, tazza(ROSA, VINO, False), s=1.15), g(605, 560, brocca(VINO, ROSA), s=.95), g(605, 388, fiori(), s=.82))


def tema_cammini():
    monti = p("M0 470V330L170 190L300 300L470 130L660 320L800 220L980 350L1080 290L1200 360V470Z", "#8FA04A") + p("M470 130L540 200L500 214L470 190L436 212L410 190Z", CREMA) + p("M0 470V410Q300 330 620 410Q900 350 1200 420V470Z", OLIVA)
    zaino = ombra(96, 14) + p("M-50 -190Q0 -256 50 -190", st=SCURO, w=14) + p("M-88 0V-120Q-88 -206 0 -206Q88 -206 88 -120V0Q88 8 78 8H-78Q-88 8 -88 0Z", CORALLO) + box(-60, -88, 120, 78, "#C23A28", 16) + p("M-88 -128H88", st=VINO, w=10) + box(-14, -142, 28, 34, ZAFF, 6) + box(-98, -214, 196, 40, ZAFF, 20)
    panino = ombra(90, 12) + p("M-88 -40Q-84 -96 0 -98Q84 -96 88 -40Z", CROSTA) + p("M-96 -40Q-72 -24 -48 -38Q-24 -22 0 -38Q24 -22 48 -38Q72 -24 96 -40L90 -50H-90Z", "#8FB04A") + box(-88, -34, 176, 14, CORALLO, 7) + box(-86, -22, 172, 24, PANE, 12)
    borr = ombra(36) + box(-34, -170, 68, 170, MARE, 16) + box(-20, -200, 40, 36, CREMA, 8) + p("M-34 -96L-17 -80L0 -96L17 -80L34 -96", st=CREMA, w=6)
    return scena("cammini", "#FBD38A", c(930, 170, 92, CORALLO), "#FFF1E0", CORALLO, MARE, g(330, 560, zaino, s=1.35), g(650, 560, panino, s=1.25), g(835, 555, borr, s=1.15), g(1020, 560, uva("#4E3B8C", "#8C78CF"), s=1.1), alto=monti)


def tema_musica():
    def nota(x, y, s, f, r=0):
        return g(x, y, c(-30, 0, 20, f, 15, 'transform="rotate(-18 -30 0)"'), c(42, -12, 20, f, 15, 'transform="rotate(-18 42 -12)"'), p("M-13 -4V-92L59 -106V-16", st=f, w=9), p("M-13 -78L59 -92", st=f, w=16), s=s, r=r)
    chit = ombra(120, 14) + g(0, -84, box(-17, -330, 34, 260, "#5B2E1C", 6), box(-27, -392, 54, 76, SCURO, 10), p("M-62 -116Q-106 -100 -84 -40Q-130 -10 -106 48Q-80 100 0 100Q80 100 106 48Q130 -10 84 -40Q106 -100 62 -116Q30 -126 0 -106Q-30 -126 -62 -116Z", CORALLO), p("M-62 -116Q-106 -100 -84 -40Q-130 -10 -106 48Q-80 100 0 100Q80 100 106 48Q130 -10 84 -40Q106 -100 62 -116Q30 -126 0 -106Q-30 -126 -62 -116Z", st=ZAFF, w=7), c(0, -16, 34, SCURO), box(-40, 46, 80, 14, SCURO, 5), p("M-8 -380V50M0 -380V50M8 -380V50", st=CREMA, w=2.5))
    luci = p("M0 60Q300 150 600 70Q900 150 1200 60", st="#5C4E96", w=5) + "".join(c(x, y, 34, ZAFF, extra='opacity=".28"') + c(x, y, 15, "#FFE08A") for x, y in ((120, 98), (300, 122), (470, 110), (730, 110), (900, 122), (1080, 98)))
    return scena("musica", NOTTE, c(600, 430, 320, "#43347E"), CORALLO, ZAFF, NOTTE, nota(240, 330, 1.25, ROSA, -8), nota(960, 300, 1.4, ZAFF, 8), g(600, 565, chit, s=1.08, r=0), g(300, 560, bicchiere(ZAFF), s=1.25), g(410, 575, bicchiere("#C22E52"), s=1.25), g(880, 565, culurgiones(), s=1.0), g(1080, 555, candela(), s=1.15), alto=luci)


def tema_libri():
    pila = ombra(150, 16) + libro(290, VINO, ZAFF, 0) + libro(250, MARE, CREMA, -34) + libro(270, CORALLO, NOTTE, -68) + libro(210, OLIVA, ZAFF, -102)
    aperto = ombra(170, 16) + p("M0 -12Q-80 -46 -172 -22V-112Q-80 -134 0 -98Q80 -134 172 -112V-22Q80 -46 0 -12Z", VINO) + p("M0 -22Q-80 -56 -162 -34V-122Q-76 -142 0 -106Z", BIANCO) + p("M0 -22Q80 -56 162 -34V-122Q76 -142 0 -106Z", "#F7E9D6") + "".join(p(f"M-140 {-104+i*18}Q-76 {-120+i*18} -22 {-92+i*18}M140 {-104+i*18}Q76 {-120+i*18} 22 {-92+i*18}", st="#D9B9A0", w=4) for i in range(4))
    return scena("libri", "#F7A48F", c(600, 420, 310, "#FBC0A8"), MARE, CREMA, ZAFF, g(290, 555, pila, s=1.25), g(290, 385, candela(CREMA), s=.95), g(660, 565, aperto, s=1.3), g(985, 560, tazza(ZAFF, VINO), s=1.35))


def tema_giochi():
    def carta(x, y, r, f):
        return g(x, y, box(-62, -176, 124, 176, BIANCO, 14), box(-50, -164, 100, 152, CREMA, 8), rombo(0, -88, 34, 46, f, CREMA), s=1.2, r=r)
    def dado(f, pt, punti):
        return ombra(56, 10) + box(-50, -100, 100, 100, f, 20) + "".join(c(a, b - 50, 9.5, pt) for a, b in punti)
    cinque = ((-25, -25), (25, -25), (0, 0), (-25, 25), (25, 25))
    def ped(f):
        return ombra(34, 8) + p("M-36 0Q-34 -34 -14 -60H14Q34 -34 36 0Z", f) + c(0, -80, 29, f) + c(-9, -88, 8, BIANCO, extra='opacity=".35"')
    return scena("giochi", ZAFF, c(600, 440, 330, "#FFD36B"), MARE, CREMA, ROSA, carta(500, 500, -24, CORALLO), carta(590, 480, -4, VINO), carta(685, 500, 17, MARE), g(300, 560, dado(CORALLO, BIANCO, cinque), s=1.35, r=-8), g(465, 582, dado(BIANCO, VINO, ((-22, 22), (0, 0), (22, -22))), s=.95, r=9), g(790, 575, ped(VINO), s=1.25), g(890, 560, ped("#F4805F"), s=1.25), g(1040, 560, bicchiere("#C22E52"), s=1.35), g(130, 560, carasau(), s=.7))


def tema_arrivi():
    mare = box(0, 330, 1200, 150, "#1E8A8A") + p("M0 372Q50 356 100 372T200 372T300 372T400 372T500 372T600 372T700 372T800 372T900 372T1000 372T1100 372T1200 372M0 424Q50 408 100 424T200 424T300 424T400 424T500 424T600 424T700 424T800 424T900 424T1000 424T1100 424T1200 424", st="#62B7B0", w=6) + p("M720 330Q800 250 900 290Q1010 220 1200 300V330Z", "#6D2A52")
    barca = p("M-130 0H130Q104 62 60 62H-64Q-106 62 -130 0Z", BIANCO) + p("M-124 14H124", st=CORALLO, w=12) + p("M0 0V-176", st=LEGNO, w=9) + p("M10 -172Q112 -100 110 -16H10Z", CORALLO) + p("M-10 -146Q-84 -84 -86 -16H-10Z", CREMA)
    valigia = ombra(120, 14) + p("M-36 -150V-182H36V-150", st=SCURO, w=13) + box(-118, -152, 236, 156, VINO, 18) + box(-82, -152, 20, 156, ZAFF) + box(62, -152, 20, 156, ZAFF) + rombo(0, -74, 32, 40, ROSA, VINO)
    return scena("arrivi", "#FF9E7A", c(430, 300, 130, ZAFF), "#FFF1E0", CORALLO, MARE, g(300, 560, valigia, s=1.3), g(640, 565, piatto(130), p("M-86 -18Q-60 -78 0 -74Q70 -74 88 -38L122 -62V4L88 -20Q50 6 0 2Q-60 2 -86 -18Z", "#5FA9C4"), c(-50, -40, 6, NOTTE), p("M-22 -62Q-8 -36 -22 -8M8 -58Q20 -36 8 -12", st="#BFE3EC", w=5), s=1.25), g(900, 560, bicchiere("#F6C65B"), s=1.35), g(1020, 560, bicchiere(CORALLO), s=1.35), alto=mare + g(800, 330, barca, s=.95))


def tema_caffe():
    corn = ombra(90, 12) + p("M-96 -6Q-104 -62 -40 -84Q30 -104 78 -60Q110 -30 92 0Q60 -24 30 -22Q-30 -28 -96 -6Z", CROSTA) + p("M-58 -74Q-50 -44 -66 -18M-14 -90Q-10 -54 -20 -26M34 -84Q30 -50 26 -24", st="#B9762C", w=7)
    return scena("caffe", "#F7A48F", c(600, 430, 320, "#FBC0A8"), VINO, ROSA, ZAFF, g(430, 560, tazza(BIANCO, CORALLO), s=1.7), g(740, 560, corn, s=1.5), g(985, 560, tazza(ZAFF, VINO), s=1.25), g(190, 555, brocca(MARE), s=.85), g(190, 400, fiori(), s=.75))


def tema_pizzeria():
    pz = ombra(190, 30) + c(0, -18, 196, LEGNO, 50) + c(0, -32, 180, CROSTA, 46) + c(0, -38, 160, CORALLO, 37) + "".join(c(a, b, 27, CREMA, 9) for a, b in ((-90, -46), (-20, -62), (60, -54), (100, -34), (10, -28), (-60, -24))) + "".join(g(a, b, foglie(OLIVA), s=.42) for a, b in ((-46, -40), (40, -36), (-4, -42), (86, -44)))
    return scena("pizzeria", MARE, c(600, 430, 330, "#2A9A95"), ZAFF, VINO, CORALLO, g(560, 575, pz, s=1.6), g(960, 555, bottiglia("#3E4A1E", CREMA, CORALLO), s=1.1), g(1080, 565, bicchiere(ZAFF), s=1.15), g(145, 555, candela(), s=1.3))


def tema_gelateria():
    def cono(a, b, d):
        return p("M-52 -150L0 0L52 -150Z", CROSTA) + p("M-34 -100L24 -70M-20 -60L14 -40M34 -100L-24 -70", st="#B9762C", w=5) + c(-28, -170, 42, a) + c(30, -170, 42, b) + c(0, -222, 44, d) + c(-12, -236, 10, BIANCO, extra='opacity=".5"')
    cop = ombra(70, 12) + p("M-10 -60H10V-10H-10Z", CREMA) + c(0, -6, 46, CREMA, 11) + c(-36, -128, 40, ROSA) + c(36, -128, 40, "#BBD08A") + c(0, -160, 42, CREMA) + p("M-84 -124H84Q74 -54 0 -52Q-74 -54 -84 -124Z", MARE) + p("M10 -196L46 -262", st=CORALLO, w=12)
    return scena("gelateria", ROSA, c(600, 430, 320, "#FBC7BC"), CORALLO, CREMA, ZAFF, g(330, 560, cono("#F4805F", CREMA, VINO), s=1.45, r=-9), g(510, 560, cono("#BBD08A", ZAFF, BIANCO), s=1.45, r=8), g(790, 560, cop, s=1.5), g(1010, 560, tazza(BIANCO, VINO), s=1.1))


if __name__ == "__main__":
    for nome, w, h, corpo in (hero(), tema_sarda(), tema_vino(), tema_lingue(), tema_cammini(), tema_musica(), tema_libri(), tema_giochi(), tema_arrivi(), tema_caffe(), tema_pizzeria(), tema_gelateria()):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.html").write_text(f'<body style="margin:0"><svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{corpo}</svg>', "utf-8")
            subprocess.run(["google-chrome", "--headless", "--no-sandbox", "--hide-scrollbars", f"--window-size={w},{h}", f"--screenshot={d}/a.png", f"file://{d}/a.html"], check=True, capture_output=True)
            im = Image.open(f"{d}/a.png").convert("RGB")
            im.save(OUT / f"tavola-{nome}.webp", quality=82, method=6)
            print(nome, im.size, (OUT / f"tavola-{nome}.webp").stat().st_size)
