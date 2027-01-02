"""The symbols of Sa Mesa, in little squares as on the looms of Sardinia, and its small icons, as drawn with a marker.

`python3 frontend/scripts/mesa-art.py` (needs Pillow, and Chrome for the icons) writes frontend/assets/images/mesa/*.webp: the band of the
header and one picture for each theme or kind of venue. Every symbol is written here as rows of squares:
"#" is the first colour, "o" the second. A name ending in "|" is half a symbol: the other half is its mirror.
"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets/images/mesa"
G, L, P, C, M, I, W = "#0E4B3D", "#FFD23F", "#FFB3C7", "#FF7A59", "#BDEBD0", "#0B332B", "#FFFFFF"

HALF = {
    "calice": ".#..... .#..... .#ooooo .#ooooo .#ooooo .##oooo ..##ooo ...#### .....## ......# ......# ......# ...####",
    "rombo": "......# .....## ....#oo ...#oo# ..#oo## .#oo##o #oo##oo .#oo##o ..#oo## ...#oo# ....#oo .....## ......#",
    "fiore": "......# ..#..## ..##.#o ...##oo .#..##o .####oo #ooo### .####oo .#..##o ...##oo ..##.#o ..#..## ......#",
    "sole": "......# .#....# ..#.... ....### ...#ooo ...#ooo ##.#ooo ...#ooo ...#ooo ....### ..#.... .#....# ......#",
    "foglia": "......# .....## .....## .##...# ####..# .####.# ...#### .##...# ####..# .####.# ...#### ......# ......#",
    "libro": "######.. #ooooo#. #o###oo# #oooooo# #o###oo# #oooooo# #o###oo# #oooooo# ######o# .....###",
}
WHOLE = {
    "pavoncella": "#.#......... ###.......#. .##......### #o##....#### .###...##o## .########o#. .##oo#oo###. ..#o#o#o##.. ..########.. ...######... ....#..#.... ...##.##....",
    "nota": "....######### ....######### ....#.......# ....#.......# ....#.......# ....#.......# .####....#### #####...##### #####...##### .###.....###.",
    "voce": "..#########.. .#ooooooooo#. #ooooooooooo# #oo#######oo# #ooooooooooo# #oo#####oooo# #ooooooooooo# .#ooooooooo#. ..##oo#####.. ...#o#....... ...##........",
    "uva": "......oo... .....oo.... .....o..... ..#o#.#o#.. ..###.###.. ........... #o#.#o#.#o# ###.###.### ........... ..#o#.#o#.. ..###.###.. ........... ....#o#.... ....###....",
    "monte": "......#.......... .....#o#......... ....#ooo#........ ...#ooooo#...#... ..##o#o#o##.###.. .###############. ################# ................. #.#.#.#.#.#.#.#.#",
    "pizza": "....#####.... ..##ooooo##.. .#oo##ooooo#. .#oo##oo##o#. #ooooooo##oo# #oo##ooooooo# #oo##ooo##oo# .#oooooo##o#. .#ooo##oooo#. ..##o##oo##.. ....#####....",
    "gelato": "...#####... ..#ooooo#.. .#ooooooo#. .#ooooooo#. ########### .##o#o#o##. ..#o#o#o#.. ..##o#o##.. ...#o#o#... ...##o##... ....#o#.... ....###.... .....#.....",
    "dado": "########### #ooooooooo# #o##ooo##o# #o##ooo##o# #ooooooooo# #oooo#oooo# #ooooooooo# #o##ooo##o# #o##ooo##o# #ooooooooo# ###########",
    "barca": "......#...... ......##..... ....#.#o#.... ...##.#oo#... ..#o#.#ooo#.. .#oo#.#oooo#. #####.####### ......#...... ############# .#ooooooooo#. ..#########..",
    "tazza": "...#..#..... ..#..#...... ...#..#..... ............ #########... #ooooooo###. #ooooooo#.## #ooooooo#.## #ooooooo###. .#ooooo#.... ..#####..... ............ ###########.",
}


# the small icons, one path each on a 100 x 100 sheet: uneven on purpose, like a quick sketch (shown in one colour by the app)
DOODLES = {
    "luogo": "M50 91C35 70 19 54 20 36C21 18 35 9 51 9C69 10 81 21 80 38C79 55 63 70 52 90M50 26C41 26 37 32 37 38C38 46 44 50 51 49C59 48 63 43 62 36C61 30 56 26 48 27",
    "persona": "M49 9C26 10 9 28 10 51C11 75 29 91 51 90C75 89 91 71 90 49C88 25 71 8 46 10M35 38L34 47M64 37L65 46M29 60C37 76 62 77 72 58",
    "voci": "M42 12C20 13 8 25 9 39C10 50 17 57 27 61L22 79L42 65C64 66 77 55 76 38C75 22 62 11 39 13M83 43C93 52 93 68 81 75L84 91L67 79C59 80 52 78 47 75M28 33L57 32M29 45L48 45",
    "biglietto": "M10 30L89 25L91 41C80 43 80 57 92 59L91 76L12 78L9 62C21 60 21 46 9 45L11 28M61 30L62 38M63 47L63 55M63 64L64 73",
    "giorno": "M13 23C36 20 64 19 87 21C89 42 89 65 87 86C62 89 37 89 14 87C11 65 11 43 14 21M12 42L88 40M32 10L33 29M67 9L67 28M31 58L39 58M56 57L65 57M32 72L40 72",
    "sedia": "M29 9C27 31 27 41 29 56L73 55L75 91M29 56L26 92M29 56L72 57M30 24L63 22C65 34 65 44 64 54M29 40L63 38M62 21L60 9C50 7 39 7 28 10",
    "brindisi": "M12 24L41 14C47 32 44 46 34 49C23 52 14 42 11 22M34 49L43 79M31 84L55 76M88 24L59 14C53 32 56 46 66 49C77 52 86 42 89 22M66 49L57 79M69 84L47 77M50 3L50 9M34 4L37 8M66 4L63 8M15 34L44 28M85 34L56 28",
    "spesa": "M13 30C38 27 64 26 86 29C89 48 89 66 86 84C61 87 37 87 14 85C11 66 11 48 13 29M13 30L66 12L72 27M89 47L67 47C58 49 58 66 68 67L89 66M71 56L72 58",
    "mappa": "M9 24L36 12L64 25L91 13L90 77L65 89L36 76L10 87L9 22M36 13L37 76M64 26L64 88",
    "attesa": "M26 10L75 9M25 91L76 90M31 11C31 33 44 41 48 50C43 60 31 68 31 90M69 11C69 32 57 41 52 50C58 60 69 69 69 89M41 30L60 29M42 80C47 72 53 72 59 80",
}


def doodles():
    with tempfile.TemporaryDirectory() as tmp:
        for name, line in DOODLES.items():
            page = Path(tmp) / "a.html"
            page.write_text(f'<body style="margin:0"><svg width="500" height="500" viewBox="-2 -2 104 104"><path d="{line}" fill="none" stroke="#000" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>', "utf-8")
            subprocess.run(["google-chrome", "--headless", "--no-sandbox", "--hide-scrollbars", "--default-background-color=00000000", "--window-size=500,500", f"--screenshot={tmp}/a.png", page.as_uri()], check=True, capture_output=True)
            Image.open(f"{tmp}/a.png").convert("RGBA").resize((120, 120), Image.LANCZOS).save(OUT / f"segno-{name}.webp", lossless=True, method=6)


def rows(name):
    return [r + r[-2::-1] for r in HALF[name].split()] if name in HALF else WHOLE[name].split()


def square(d, x, y, u, f):
    d.rounded_rectangle([round(x), round(y), round(x + u * .88), round(y + u * .88)], radius=u * .14, fill=f)


def symbol(d, name, x, y, u, a, b):
    r = rows(name)
    assert len({len(k) for k in r}) == 1, name
    for j, line in enumerate(r):
        for i, ch in enumerate(line):
            if ch != ".":
                square(d, x + (i - len(line) / 2) * u, y + (j - len(r) / 2) * u, u, a if ch == "#" else b)


def band(d, y, u, w, f):
    """A zigzag from side to side, the same on the left and on the right."""
    for i in range(-int(w / u / 2) - 1, int(w / u / 2) + 2):
        square(d, w / 2 + (i - .5) * u, y + abs(i % 8 - 4) * u, u, f)


def picture(name, w, h, bg, line, symbols):
    k = 2   # drawn twice as big, then made small: clean edges
    im = Image.new("RGB", (w * k, h * k), bg)
    d, u = ImageDraw.Draw(im), h * k / 46
    band(d, h * k * .03, u, w * k, line)
    band(d, h * k * .87, u, w * k, line)
    for s, x, size, a, b in symbols:
        symbol(d, s, w * k * x, h * k * (.51 if name == "apertura" else .54), (size if name == "apertura" else size * .92) * h * k, a, b)
    im = im.resize((w, h), Image.LANCZOS)
    path = OUT / f"tavola-{name}.webp"
    im.save(path, lossless=True, method=6)
    print(name, path.stat().st_size)


def three(name, bg, a, b, left, mid, right, line=None):
    picture(name, 1170, 600, bg, line or a, [(left, .225, .037, a, b), (mid, .5, .043, a, b), (right, .775, .037, a, b)])


if __name__ == "__main__":
    picture("apertura", 1400, 700, G, L, [("calice", .11, .0285, L, C), ("rombo", .305, .0285, P, L), ("pavoncella", .5, .037, W, P), ("fiore", .695, .0285, P, W), ("nota", .89, .0285, L, M)])
    three("sarda", L, G, C, "rombo", "pavoncella", "calice")
    three("vino", G, L, P, "uva", "calice", "uva")
    picture("lingue", 1170, 600, P, I, [("voce", .33, .045, I, W), ("voce", .69, .045, G, L)])
    picture("cammini", 1170, 600, M, G, [("sole", .205, .035, G, L), ("monte", .5, .035, G, L), ("foglia", .795, .035, G, L)])
    three("musica", C, I, L, "nota", "fiore", "nota")
    picture("libri", 1170, 600, L, G, [("rombo", .19, .033, G, C), ("libro", .5, .04, G, W), ("rombo", .81, .033, G, C)])
    three("giochi", G, P, I, "dado", "rombo", "dado", L)
    three("arrivi", P, G, L, "sole", "barca", "foglia")
    three("caffe", P, G, W, "fiore", "tazza", "rombo")
    three("pizzeria", C, I, L, "calice", "pizza", "foglia")
    three("gelateria", M, G, P, "gelato", "gelato", "gelato")
    doodles()
