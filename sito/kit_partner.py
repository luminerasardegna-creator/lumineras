"""Il kit di un'azienda partner: anteprima, post Instagram, email e WhatsApp.
  python3 sito/kit_partner.py <id> [--app foto-della-web-app.png] [--a Nome] [--foto foto-per-il-post.jpg] [--idea "Titolo: testo" ...]
Prima: la scheda in frontend/src/data/aziende.json e `python3 sito/genera.py`. Il kit finisce in /tmp/kit-<id>, non nel sito.
`python3 sito/kit_partner.py --banner` rifà i banner «Partner di Lumi» in sito/img/partner.
Non invia niente: email e messaggio si fanno approvare a Lumi."""
import argparse
import base64
import functools
import http.server
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from playwright.sync_api import sync_playwright  # noqa: E402

from aziende import AZIENDE, percorso_azienda, trattino
from seo_layout import APP, SITE, e

QUI = Path(__file__).parent
PUB = QUI / "pubblico"


def dentro(p: Path, tipo: str) -> str:
    return f"data:{tipo};base64," + base64.b64encode(p.read_bytes()).decode()


STILE = ("@font-face{font-family:D;src:url(%s)}@font-face{font-family:M;src:url(%s);font-weight:300 700}*{box-sizing:border-box;margin:0}body{font-family:M;color:#0d2a1f}"
         ".trattino{display:block;overflow:visible}.trattino path{fill:none;stroke:#fff0a6;stroke-width:5;stroke-linecap:round}.trattino .luce{stroke-width:24;opacity:.16}.trattino circle{fill:#fff}.trattino text{fill:#e6f2e4;font:500 19px M}"
         % (dentro(QUI / "fonts/big-shoulders-900.woff2", "font/woff2"), dentro(QUI / "fonts/spline-sans-mono-latin-wght-normal.woff2", "font/woff2")))
LOGO = dentro(QUI / "img/logo.webp", "image/webp")


def scatta(b, html: str, largo: int, alto: int, dove: Path, scala: float = 1):
    g = b.new_page(viewport={"width": largo, "height": alto}, device_scale_factor=scala)
    g.set_content(f"<style>{STILE}</style>{html}")
    g.evaluate("document.fonts.ready")
    g.wait_for_timeout(200)
    g.screenshot(path=str(dove), omit_background=True)
    g.close()


def banner(b):
    for nome, fondo, testo, forte in (("scuro", "#0d2a1f", "#e6f2e4", "#fff0a6"), ("chiaro", "#e6f2e4", "#0d2a1f", "#0d2a1f")):
        scatta(b, f'<body style="background:none"><div style="width:320px;height:96px;border-radius:18px;background:{fondo};color:{testo};display:flex;align-items:center;gap:16px;padding:0 18px;{"border:2px solid #0d2a1f" if nome == "chiaro" else ""}">'
                  f'<img src="{LOGO}" style="width:64px;height:64px;border-radius:12px;background:#e6f2e4;object-fit:contain"><div><div style="font:500 14px/1.3 M">Siamo partner di</div><div style="font:900 34px/1 D;color:{forte}">Lumi</div><div style="font:500 12px/1.4 M">Eventi in Sardegna</div></div></div>',
               320, 96, QUI / "img" / "partner" / f"partner-di-lumi-{nome}.png", 2)


def post(b, a: dict, dove: Path, foto: str = ""):
    corpo = len(a["name"])
    if foto:   # una foto dell'azienda sopra, nome e filo sotto
        tipo = {"jpg": "jpeg"}.get(Path(foto).suffix[1:].lower(), Path(foto).suffix[1:].lower())
        scatta(b, f'<body style="width:1080px;height:1350px;background:#0d2a1f;color:#e6f2e4;display:flex;flex-direction:column">'
                  f'<img src="{dentro(Path(foto), "image/" + tipo)}" style="width:1080px;height:780px;object-fit:cover;object-position:50% 72%;display:block">'
                  f'<div style="flex:1;padding:44px 64px 52px;min-height:0;display:flex;flex-direction:column"><h1 style="font:900 {min(150, round(2050 / corpo))}px/1 D;color:#fff0a6;white-space:nowrap">{e(a["name"])}</h1>'
                  f'<div style="flex:1;display:flex;gap:40px;min-height:0"><div style="flex:1;display:flex;flex-direction:column"><p style="font:500 32px/1.4 M;margin-top:14px">{e(a["kind"])}<br>{e(a["town"])}</p>'
                  f'<div style="margin-top:auto;display:flex;align-items:center;gap:22px;font:500 27px/1.4 M"><img src="{LOGO}" style="flex:none;width:92px;height:92px;border-radius:18px;background:#e6f2e4;object-fit:contain"><div>Partner di Lumi<br><b style="color:#fff0a6">@luminerasardegna</b></div></div></div>'
                  + (f'<style>.trattino text{{font-size:34px}}</style><div style="width:300px;align-self:flex-end;margin-bottom:-14px">{trattino(a)}</div>' if len(a["places"]) > 1 else "") + '</div></div>', 1080, 1350, dove)
        return
    scatta(b, f'<body style="width:1080px;height:1350px;background:#0d2a1f;color:#e6f2e4;padding:84px;display:flex;flex-direction:column">'
              f'<div style="display:flex;align-items:center;gap:28px;font:500 34px/1.3 M"><img src="{LOGO}" style="width:120px;height:120px;border-radius:22px;background:#e6f2e4;object-fit:contain">Partner di Lumi,<br>la mappa degli eventi in Sardegna</div>'
              f'<h1 style="font:900 {170 if corpo < 12 else 136 if corpo < 18 else 118}px/.95 D;color:#fff0a6;margin-top:84px">{e(a["name"])}</h1><p style="font:500 36px/1.4 M;margin-top:28px">{e(a["kind"])}, {e(a["town"])}</p>'
              f'<div style="flex:1;display:flex;align-items:center;justify-content:center;min-height:0;padding:30px 0"><div style="width:{620 if len(a["places"]) > 2 else 912}px">{trattino(a)}</div></div>'
              f'<p style="font:500 34px/1.5 M">Un filo che unisce luoghi ed eventi.<br><b style="color:#fff0a6">@luminerasardegna</b></p>', 1080, 1350, dove)


def anteprima(b, a: dict, app: str, dove: Path):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *x: None}), directory=str(PUB)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    g = b.new_page(viewport={"width": 390, "height": 840}, device_scale_factor=2)
    g.goto(f"http://127.0.0.1:{srv.server_port}{percorso_azienda(a)}/", wait_until="domcontentloaded")
    g.wait_for_timeout(1200)
    g.evaluate("scrollTo(0, document.querySelector('.azienda').getBoundingClientRect().top - 8)")
    g.wait_for_timeout(300)
    sito = dove.with_name("sito.png")
    g.screenshot(path=str(sito))
    srv.shutdown()
    quadri = [("Sul sito", sito)] + ([("Nella web app", Path(app))] if app else [])
    html = "".join(f'<figure style="width:440px"><figcaption style="font:900 46px/1.2 D;margin-bottom:18px">{t}</figcaption><div style="height:900px;overflow:hidden;border-radius:34px;border:10px solid #0d2a1f;background:#fff"><img src="{dentro(p, "image/png")}" style="width:100%;display:block"></div></figure>' for t, p in quadri)
    scatta(b, f'<body style="background:#cfe6d6;padding:48px;display:flex;gap:48px">{html}', 96 + 440 * len(quadri) + 48 * (len(quadri) - 1), 1070, dove)


def testi(a: dict, chi: str, idee: list) -> dict:
    """Le stesse domande nei due formati. Chiede solo quello che manca davvero nella scheda."""
    sito, mappa = SITE + percorso_azienda(a), f'{APP}/map?azienda={a["id"]}'
    manca = []
    if not a["photos"]:
        manca.append("3 foto orizzontali che posso usare, senza bambini riconoscibili")
    if len(a["places"]) < 2:
        manca.append("gli altri paesi dove lavorate: allungano il vostro filo sulla mappa")
    if not a["events"]:
        manca.append("i prossimi eventi con una data, se ne avete")
    if "ospitalita" in a["services"]:
        manca.append("il codice CIN, da mostrare nella pagina")
    saluto = f"Ciao {chi}," if chi else "Ciao,"
    elenco = lambda v: "\n".join(f"- {x}" for x in v)
    righe_idee = "\n".join(f"{i}. {x}" for i, x in enumerate(idee, 1))
    codice = f'<a href="{SITE}/" rel="nofollow"><img src="{SITE}/img/partner/partner-di-lumi-scuro.png" width="320" height="96" alt="Siamo partner di Lumi, eventi in Sardegna"></a>'
    email = (f"Oggetto: {a['name']} su Lumi: vi piace la vostra pagina?\n\n{saluto}\n\n"
             f"sono Chiara, di Lumi, la mappa degli eventi in Sardegna. Ho preparato una vetrina per {a['name']}: una pagina sul sito, una scheda nella web app e un filo sulla mappa che unisce i luoghi dove lavorate. In allegato vedete come appare.\n\n"
             f"La pagina: {sito}\nLa mappa: {mappa}\n\n"
             "Mi dite se va bene?\n- i testi sono giusti?\n- telefono e contatti sono quelli da pubblicare?\n- volete cambiare o togliere qualcosa?\n\n"
             + (f"Per completarla mi servono:\n{elenco(manca)}\n\n" if manca else "")
             + "Vorrei anche creare una rete tra le aziende del territorio, con eventi fatti insieme. "
             + (f"Ho pensato a:\n{righe_idee}\n\nVi piacerebbe? Avete altre idee, o un'azienda con cui vi trovereste bene? " if idee else "Con chi vi piacerebbe lavorare? Avete un'idea per un evento insieme? ")
             + "Non pubblico nessuna proposta senza il vostro sì.\n\n"
             "In cambio vi chiedo due cose:\n- un post su Instagram, con l'immagine allegata e il tag @luminerasardegna\n- il banner \"Siamo partner di Lumi\" sul vostro sito. Questo è il codice da incollare:\n\n"
             f"{codice}\n\nSe non avete un sito, basta il link a Lumi nella bio di Instagram.\n\nRispondete pure a questa email, anche con due righe.\n\nGrazie,\nChiara Mela\nLumi, {SITE.split('//')[1]}\n")
    wa = (f"{saluto[:-1]}! Sono Chiara, di Lumi, la mappa degli eventi in Sardegna 💛\n\nHo preparato la vostra vetrina, sul sito e nella web app. Nella foto vedete come appare:\n{sito}\n\nSulla mappa siete un filo che unisce i luoghi dove lavorate:\n{mappa}\n\n"
          "Mi dite se testi e contatti vanno bene, o cosa cambiare?\n\n" + (f"Mi servono anche:\n{elenco(manca)}\n\n" if manca else "")
          + (f"Vorrei creare una rete tra le aziende del territorio. Ho pensato a:\n{righe_idee}\nVi piacerebbe? Avete altre idee?\n\n" if idee else "Vorrei creare una rete tra le aziende del territorio: con chi vi piacerebbe fare un evento insieme?\n\n")
          + "In cambio vi chiedo un post su Instagram con il tag @luminerasardegna e, se avete un sito, il banner \"Siamo partner di Lumi\". Vi mando io immagine e codice.\n\nNon pubblico nessuna proposta senza il vostro sì. Grazie! Chiara\n")
    return {"email.txt": email, "whatsapp.txt": wa}


if __name__ == "__main__":
    q = argparse.ArgumentParser()
    q.add_argument("id", nargs="?")
    q.add_argument("--banner", action="store_true")
    q.add_argument("--app", default="")
    q.add_argument("--a", default="")
    q.add_argument("--foto", default="", help="foto dell'azienda per il post, meglio l'originale")
    q.add_argument("--idea", action="append", default=[])
    o = q.parse_args()
    with sync_playwright() as p:
        chrome = next((c for c in ("/usr/bin/google-chrome", "/usr/bin/chromium") if Path(c).exists()), None)
        b = p.chromium.launch(executable_path=chrome)
        if o.banner:
            banner(b)
        if o.id:
            a = next((x for x in AZIENDE if x["id"] == o.id), None) or q.error(f"«{o.id}» non c'è. Ci sono: {', '.join(x['id'] for x in AZIENDE)}")
            kit = Path(f"/tmp/kit-{o.id}")
            kit.mkdir(exist_ok=True)
            anteprima(b, a, o.app, kit / "anteprima.png")
            post(b, a, kit / "post-instagram.png", o.foto)
            for nome, testo in testi(a, o.a, o.idea).items():
                (kit / nome).write_text(testo, encoding="utf-8")
            print("\n".join(str(x) for x in sorted(kit.iterdir())))
