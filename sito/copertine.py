"""Disegna le copertine degli articoli in img/copertine: anteprima del link, post e storia di Instagram, in cinque lingue.

    pip install pillow    (serve anche Google Chrome)
    python3 sito/copertine.py [articolo ...]

Si rilancia solo quando cambia una copertina; poi genera.py le copia nel sito."""
import base64
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

from PIL import Image

QUI = Path(__file__).parent
sys.path[:0] = [str(QUI), str(QUI.parent / "backend")]
from articoli import ARTICOLI, FORMATI, copertina, lingue  # noqa: E402
from seo_layout import SITE, e  # noqa: E402

INK, CHIARO, LUCE = "#0d2a1f", "#e6f2e4", "#fff0a6"


# --------------------- la mappa della home, con le sue luci ---------------------

@cache
def mappa(formato):
    """La mappa vera della home (sito.js, gli stessi eventi), fotografata senza comandi e senza la scritta grande."""
    k = 2 if formato == "link" else 1     # l'isola piccola si disegna in grande, altrimenti le luci la coprono
    w, h, cx, cy, s = (k * x for x in (*MISURE[formato][0], *MISURE[formato][1]))
    js = (QUI / "sito.js").read_text(encoding="utf-8")
    for vecchio, nuovo in (("base0={S,CX,CY};inquadra();", f"[S,CX,CY]=[{s},{cx},{cy}];base0={{S,CX,CY}};inquadra();"),   # dove sta l'isola
                           ("Math.min(DPR,1.5)", "DPR"),                                                                # mare nitido
                           ("new ResizeObserver(()=>{misura();chiudi();avanti()}).observe(testa);", "setTimeout(()=>{misura();aggiorna();onde(8);disegna(8)},2500);")):   # un ultimo disegno, a dati arrivati
        assert js.count(vecchio) == 1, vecchio
        js = js.replace(vecchio, nuovo)
    html = re.sub(r'(href|src)="/(?!/)', r'\1="', (QUI / "pubblico" / "index.html").read_text(encoding="utf-8"))   # la home già generata: ha anche la ricerca, che serve a sito.js
    eventi = (QUI / "data" / "eventi.json").read_text(encoding="utf-8").replace("</", "<\\/")
    html = html.replace((QUI / "origine" / "lingua.html").read_text(encoding="utf-8"), "")   # niente passaggio alla lingua del telefono
    html = re.sub(r'<script src="[^"]*"[^>]*></script>', "", html).replace("<head>", f'<head><base href="{(QUI / "pubblico").as_uri()}/">', 1)
    html = html.replace("</body>", f"<style>header>:not(canvas),nav{{visibility:hidden!important}}html{{overflow:hidden}}#mappa{{height:{h}px!important;min-height:0!important}}</style>"
                        f"<script>window.fetch=u=>/eventi.json/.test(u)?Promise.resolve(new Response({json.dumps(eventi)})):Promise.reject()</script><script>{(QUI / 'ricerca.js').read_text(encoding='utf-8')}</script><script>{js}</script></body>")
    im = foto(html, w, h, 2 // k, "--virtual-time-budget=6000", "--use-angle=swiftshader", "--enable-unsafe-swiftshader")
    scuri = im.crop([int(2 // k * v) for v in (cx - s * .5, cy - s, cx + s * .5, cy + s)]).resize((50, 100)).convert("L").point(lambda v: v < 50).histogram()[1]
    assert scuri > 1500, f"manca l'isola: {scuri}"
    return im


def foto(html, w, h, densita, *opzioni):
    """Fotografa una pagina: w e h sono in punti, densita dice quanti pixel per punto."""
    chrome = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chrome"))))
    with tempfile.TemporaryDirectory() as tmp:
        pagina, png = Path(tmp) / "c.html", Path(tmp) / "c.png"
        pagina.write_text(html, encoding="utf-8")
        subprocess.run([chrome, "--headless", "--no-sandbox", "--hide-scrollbars", f"--force-device-scale-factor={densita}", f"--user-data-dir={tmp}/p", f"--window-size={w},{h}", *opzioni,
                        f"--screenshot={png}", pagina.as_uri()], check=True, capture_output=True, timeout=60)
        with Image.open(png) as im:
            assert im.size == (densita * w, densita * h), im.size
            return im.convert("RGB")


# --------------------- pagina ---------------------

# misure in punti (l'immagine ne ha il doppio): larghezza e altezza; centro dell'isola e scala; margini alto, lato, basso; larghezza e corpo massimo del titolo; data, testo e larghezza del testo
MISURE = {
    "link": ((600, 315), (482, 157, 113), (22, 26, 20), (350, 50), (15, 12, 290)),
    "post": ((540, 675), (374, 432, 182), (30, 30, 30), (480, 70), (21, 16, 210)),
    "storia": ((540, 960), (366, 556, 196), (118, 34, 150), (472, 72), (22, 17, 208)),
}


def pagina(nome, lang, formato):
    (w, h), _, (su, lato, giu), (largo, t1), (t2, t3, colonna) = MISURE[formato]
    titolo, quando, sotto = ARTICOLI[nome]["copertina"][lang]
    # sempre due righe, divise nel punto piu' equilibrato
    p = titolo.split()
    righe = min(((" ".join(p[:k]), " ".join(p[k:])) for k in range(1, len(p))), key=lambda r: max(map(len, r)))
    t1 = min(t1, int(largo / (max(map(len, righe)) * .53)))
    f = (QUI / "fonts").as_uri()
    sito = SITE.split("//")[1]
    return f"""<!DOCTYPE html><html lang="{lang}"><meta charset="utf-8"><style>
@font-face{{font-family:B;src:url({f}/big-shoulders-900.woff2);font-weight:900;size-adjust:118%}}@font-face{{font-family:M;src:url({f}/spline-sans-mono-latin-wght-normal.woff2);font-weight:300 700}}
*{{box-sizing:border-box;margin:0}}body{{width:{w}px;height:{h}px;position:relative;overflow:hidden;background:url(mappa.png) 0 0/100% 100%;color:{INK};font:500 {t3}px/1.4 M}}
.t,.b{{position:absolute;left:{lato}px;display:flex;flex-direction:column;align-items:flex-start}}.t{{top:{su}px}}.b{{bottom:{giu}px;gap:{t3*.6:.0f}px;max-width:{colonna}px}}
.logo{{font:900 {t2*1.5:.0f}px/1 B;background:{INK};color:{CHIARO};border-radius:8px;padding:2px 10px}}
h1{{font:900 {t1}px/1 B;margin:{t2*.5:.0f}px 0 {t1*.2:.0f}px;white-space:nowrap;text-shadow:0 0 {t1*.06:.0f}px #dff0e0,0 0 {t1*.12:.0f}px #dff0e0,0 0 {t1*.2:.0f}px #dff0e0}}
.d{{background:{LUCE};border:1.5px solid {INK};border-radius:10px;padding:{t2*.35:.0f}px {t2*.6:.0f}px;font-size:{t2}px;line-height:1.15}}
.c{{background:{CHIARO};border-radius:8px;padding:{t3*.45:.0f}px {t3*.7:.0f}px}}.u{{background:{INK};color:{CHIARO};font-size:{t3*.94:.1f}px;white-space:nowrap}}
</style><div class="t"><span class="logo">LUMI</span><h1>{'<br>'.join(map(e, righe))}</h1><span class="d">{e(quando)}</span></div>
<div class="b"><span class="c">{e(sotto)}</span><span class="c u">{e(sito)}</span></div></html>"""


def fai(nome, lang, formato):
    (w, h) = MISURE[formato][0]
    dati = io.BytesIO()
    mappa(formato).save(dati, "PNG")
    html = pagina(nome, lang, formato).replace("mappa.png", "data:image/png;base64," + base64.b64encode(dati.getvalue()).decode())
    foto(html, w, h, 2).save(QUI / copertina(nome, lang, formato).lstrip("/"), quality=86, optimize=True, progressive=True)


def main():
    for f in FORMATI:
        mappa(f)
    with ThreadPoolExecutor(3) as gruppo:
        list(gruppo.map(lambda x: fai(*x), [(n, k, f) for n in sys.argv[1:] or ARTICOLI for k in lingue(n) for f in FORMATI]))


if __name__ == "__main__":
    main()
