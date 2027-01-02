"""Costruisce il sito luminerasardegna.it in sito/pubblico (cartella da pubblicare su Vercel).

    python3 sito/genera.py

- home, privacy e regole: dai file in origine/, con i dati per i motori di ricerca
- chi siamo, feste, pubblica un evento: da testi.py
- articoli: da articoli.py e dalla cartella articoli/
- le pagine degli eventi non sono qui: le scrive il server (backend/seo.py) e vercel.json le collega al sito
Non serve installare niente: usa solo Python."""
import hashlib
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

QUI = Path(__file__).parent
sys.path[:0] = [str(QUI), str(QUI.parent / "backend")]
from seo_layout import (ARTICLES, BUSINESS, EMAIL, FIXED, FLAT, INSTAGRAM, LANGS, LIST, LOCALES, ONE, ORG, SITE, T, THEMES, WHEN, add_button, app_link, business_path, crumbs, day_text, e, fixed_path, footer, home, layout,  # noqa: E402
                        ld, list_path, root, search_box)
from comuni import COMUNI_POS  # noqa: E402
from luoghi import MOTTO, NAME, PATH, STORIES  # noqa: E402
from seo_zones import W, ZONE_OF, ZONE_TEXT, ZONES, zone_part  # noqa: E402
from articoli import ARTICOLI, GUIDE, LUOGHI, MESA, PAROLE, SOCIAL, TAVOLE, copertina, leggi, lingue, riga, percorsi, percorso  # noqa: E402
from aziende import AZIENDE, SU as SU_AZIENDE, fai_aziende, percorso_azienda, rete  # noqa: E402
from testi import ABOUT, FEASTS, FESTE, FONTE_FESTE, FONTE_TURISMO, HOME, HOW, REEL, L, PUBLISH  # noqa: E402

NOMI_ZONE = {"sassari": "Sassari", "gallura": "Olbia", "nuoro": "Nuoro", "oristano": "Oristano", "sud": "Cagliari"}
FUORI = QUI / "pubblico"
API = "https://lumi-backend-w4ic.onrender.com/api/pagine"
CITTA = [("Cagliari", "cagliari"), ("Sassari", "sassari"), ("Alghero", "alghero"), ("Olbia", "olbia"), ("Nuoro", "nuoro"), ("Oristano", "oristano"), ("Bosa", "bosa"), ("Carbonia", "carbonia")]
# vecchi indirizzi e indirizzi facili da scrivere: portano alla pagina vera, che resta una sola. Non togliere quelli già usciti
SCORCIATOIE = {f"/eventi/{vecchio}": f"/{nuovo}" for vecchio, nuovo in FLAT.items()} | {"/pubblica-evento": "/segnala-evento", "/eventi-sardegna": "/eventi", "/eventi-alghero": "/eventi/alghero"}
MINIMO = 30_000  # byte sotto cui l'immagine di anteprima e' sicuramente sbagliata


def foto_di(nome, lang, formato):
    """Copertina con la versione nell'indirizzo: chi aveva salvato la vecchia (WhatsApp, browser) riprende la nuova."""
    su = copertina(nome, lang, formato)
    return su + "?v=" + hashlib.md5((QUI / su.lstrip("/")).read_bytes()).hexdigest()[:8]


def scrivi(path: str, html: str):
    f = FUORI / path.strip("/")
    f = f if f.suffix else f / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(html, encoding="utf-8")


def alternati(paths: dict) -> str:
    return "".join(f'<link rel="alternate" hreflang="{k}" href="{SITE}{p}">\n' for k, p in paths.items()) + f'<link rel="alternate" hreflang="x-default" href="{SITE}{paths["en"]}">\n'


# --------------------- home e privacy ---------------------

def pulisci(html: str) -> str:
    """Toglie quello che serviva solo all'anteprima e mette gli indirizzi veri."""
    html = re.sub(r'<meta name="claude:search"[^>]*>\n', "", html)
    html = re.sub(r"<script>addEventListener\('click',async e=>.*?</script>\n?", "", html, flags=re.S)
    html = html.replace('<script src="foto.js"></script>\n', "")
    html = re.sub(r'(href|src)="(stile\.css|sito\.js|ricerca\.js|img/|data/)', r'\1="/\2', html)
    html = html.replace("?v=6", "?v=22")
    html = re.sub(r"(/img/app-\w+\.webp)", r"\1?v=8", html)  # le immagini restano un giorno in memoria: cambiare il numero quando cambiano
    for k in LANGS:
        html = html.replace(f'href="{"index" if k == "it" else k}.html"', f'href="{home(k)}"').replace(f'href="privacy-{k}.html"', f'href="{root(k)}/privacy.html"').replace(f'href="regole-{k}.html"', f'href="{root(k)}/regole.html"')
    return html


def testata(html: str, lang: str, title: str, desc: str, path: str, paths: dict, data: list) -> str:
    html = re.sub(r"<title>.*?</title>", lambda _: f"<title>{e(title)}</title>", html)
    html = re.sub(r'<meta name="description" content="[^"]*">', lambda _: f'<meta name="description" content="{e(desc)}">', html)
    extra = (f'<script src="/visite.js?v=2" defer></script>\n<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">\n<link rel="canonical" href="{SITE}{path}">\n' + alternati(paths)
             + f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="Lumi">\n<meta property="og:locale" content="{LOCALES[lang]}">\n'
             + f'<meta property="og:title" content="{e(title)}">\n<meta property="og:description" content="{e(desc)}">\n<meta property="og:url" content="{SITE}{path}">\n'
             + f'<meta property="og:image" content="{SITE}/img/anteprima.jpg">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
             + '<meta name="twitter:card" content="summary_large_image">\n' + "".join(ld(d) + "\n" for d in data))
    return html.replace("</head>", extra + "</head>", 1)


def words_home(t: str, lang: str) -> str:
    """[parole] = collegamento alla pagina del weekend."""
    return re.sub(r"\[(.+?)\]", lambda m: f'<a href="{list_path(lang, WHEN["weekend"][lang])}">{m[1]}</a>', e(t))


def mappa_zone(lang: str) -> str:
    """La Sardegna divisa nelle cinque zone: si tocca il disegno o il nome. I nomi sono i link veri; il disegno li ripete e i lettori di schermo lo saltano.
    I confini (sito/zone.json) seguono i comuni di backend/comuni.py."""
    z = json.loads((QUI / "zone.json").read_text(encoding="utf-8"))
    su = {k: list_path(lang, zone_part(k, lang)) for k in ZONES}
    ordine = sorted(ZONES, key=lambda k: z[k]["y"])
    forme = "".join(f'<a href="{su[k]}" tabindex="-1" class="z-{k}"><path d="{z[k]["d"]}"/></a>' for k in ordine)
    nomi = "".join(f'<text x="{z[k]["x"]}" y="{z[k]["y"]}" class="z-{k}">{NOMI_ZONE[k]}</text>' for k in ordine)
    voci = "".join(f'<li class="z-{k}"><a href="{su[k]}">{e(ZONE_TEXT[lang][k][0])}</a><p>'
                   + "".join(f'<a href="{list_path(lang, s)}">{n}</a>' for n, s in CITTA if ZONE_OF[COMUNI_POS[n][0]] == k) + "</p></li>\n" for k in ordine)
    return f'<div class="zone">\n<svg viewBox="{" ".join(map(str, z["vista"]))}" aria-hidden="true">{forme}{nomi}</svg>\n<ul>\n{voci}</ul>\n</div>\n'


def fai_home(lang: str):
    w, h = T[lang], HOME[lang]
    html = pulisci((QUI / "origine" / f'{"index" if lang == "it" else lang}.html').read_text(encoding="utf-8"))
    cerca = (f'<section id="cerca" data-sez>\n  <div>\n  <h2>{e(h["h2"])}</h2>\n  <p>{e(h["app"])}</p>\n  <p>{words_home(h["weekend"], lang)}</p>\n  </div>\n'
             f'  <h3>{e(h["cerca"])}</h3>\n  {mappa_zone(lang)}</section>\n\n')
    assert html.count('href="https://lumi.luminerasardegna.it/create-event') == 1
    html = re.sub(r'href="https://lumi\.luminerasardegna\.it/create-event[^"]*"', f'href="{fixed_path(lang, "publish")}"', html)
    assert '<section id="app">' in html
    html, n = re.subn(r'(<p class="oggi">.*?</p>\n)', lambda m: m[1] + "  " + add_button(lang) + "\n", html, count=1)   # dopo il conto: il "+" non deve contare come link del modulo qui sopra
    assert n == 1
    voce = (f'<a href="{business_path(lang)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12v8h14v-8M4.5 4h15L21.5 9.5c0 3-4.5 3-4.75 0-.3 3-4.45 3-4.75 0-.3 3-4.45 3-4.75 0-.3 3-4.75 3-4.75 0zM10 20v-4.5h4V20"/></svg>'
            f'{e(BUSINESS[lang])}</a>')
    for segno, dentro in (("  <!--ricerca-->\n", search_box(lang, True)), ("<!--eventi-->", list_path(lang)), ("<!--aziende-->", voce), ("<!--come-->", fixed_path(lang, "how"))):
        assert html.count(segno) == 1, segno
        html = html.replace(segno, dentro)
    if lang == "it":   # gli articoli di Sa Mesa, con il titolo in evidenza (chiesto da Lumi il 2/1/2027)
        assert html.count("<!--tavole-->") == 1
        html = html.replace("<!--tavole-->", '<div class="letture"><h3>Leggi prima di sederti</h3>\n<ul>' + "".join(f'<li><a href="{percorso(lang, n)}">{e(leggi(n, lang)[0])}</a></li>' for n in TAVOLE) + "</ul></div>")
    html = html.replace('<section id="app">', cerca + '<section id="app">', 1)
    html, n = re.subn(r"<footer>.*?</footer>", lambda _: footer(lang, home(lang), {k: home(k) for k in LANGS}), html, count=1, flags=re.S)   # lo stesso fondo delle altre pagine
    assert n == 1
    if lang == "it":   # prima visita: si apre la lingua del telefono; i motori di ricerca restano qui
        html = html.replace('<link rel="icon"', (QUI / "origine" / "lingua.html").read_text(encoding="utf-8") + '<link rel="icon"', 1)
        assert "location.replace" in html
    html, n = re.subn(r'(?=<script src="/sito\.js)', lambda _: rete(), html, count=1)   # le aziende accese sulla cartina
    assert n == 1, "manca sito.js nella home"
    paths = {k: home(k) for k in LANGS}
    data = [{"@context": "https://schema.org", "@graph": [
        {**ORG, "description": T[lang]["foot"], "slogan": "Stelle luminose sulla Sardegna, tutto l’anno"},
        {"@type": "WebSite", "@id": f"{SITE}/#sito", "name": "Lumi", "alternateName": ["LUMI", "Lumineras", "Lumi Sardegna"], "url": f"{SITE}/", "inLanguage": LANGS, "publisher": {"@id": ORG["@id"]}},
        {"@type": "WebApplication", "name": "Lumi", "url": "https://lumi.luminerasardegna.it/", "applicationCategory": "TravelApplication", "operatingSystem": "Web", "inLanguage": LANGS,
         "description": h["desc"], "offers": {"@type": "Offer", "price": 0, "priceCurrency": "EUR"}, "publisher": {"@id": ORG["@id"]}}]}]
    scrivi(home(lang), testata(html, lang, h["title"], h["desc"], home(lang), paths, data))


def fai_legale(lang: str, nome: str):
    """nome: privacy o regole. Se le regole cambiano: nuova RULES_VERSION in backend/server.py, così vengono richieste a tutti."""
    html = pulisci((QUI / "origine" / f"{nome}-{lang}.html").read_text(encoding="utf-8"))
    title = re.search(r"<title>(.*?)</title>", html)[1]
    desc = re.search(r'<meta name="description" content="([^"]*)"', html)[1]
    from html import unescape
    scrivi(f"{root(lang)}/{nome}.html", testata(html, lang, unescape(title), unescape(desc), f"{root(lang)}/{nome}.html", {k: f"{root(k)}/{nome}.html" for k in LANGS}, []))


# --------------------- pagine fisse ---------------------

def testo(t: str) -> str:
    return e(t).replace("{turismo}", f'<a href="{FONTE_TURISMO}">Centro studi Confindustria Sardegna, Sardegnagol</a>').replace("{email}", f'<a href="mailto:{EMAIL}">{EMAIL}</a>')


def blocchi(bs: list) -> str:
    return "\n".join(f"<{k}>" + "".join(f"<li>{testo(v)}</li>" for v in x) + f"</{k}>" if k in ("ul", "ol") else f"<{k}>{testo(x)}</{k}>" for k, x in bs)


def fissa(lang: str, page: str, titolo: str, desc: str, corpo: str, tipo: str = "WebPage"):
    path = fixed_path(lang, page)
    dati = {"@context": "https://schema.org", "@type": tipo, "name": titolo, "description": desc, "url": SITE + path, "inLanguage": lang,
            "publisher": {"@id": ORG["@id"]}, "about": {"@type": "Place", "name": T[lang]["island"], "sameAs": "https://www.wikidata.org/wiki/Q1462"}}
    briciole = f'<p class="briciole"><a href="{home(lang)}">Lumi</a></p>\n'
    scrivi(path, layout(lang, f"{titolo} | Lumi" if "Lumi" not in titolo else titolo, desc, path, {k: fixed_path(k, page) for k in LANGS}, briciole + corpo,
                        [{"@context": "https://schema.org", **ORG}, dati, crumbs([("Lumi", home(lang)), (titolo, path)])]))


def fai_fisse(lang: str):
    w = T[lang]
    titolo, desc, intro, bs = ABOUT[lang]
    fissa(lang, "about", titolo, desc, f'<h1>{e(titolo)}</h1>\n<p class="intro">{testo(intro)}</p>\n{blocchi(bs)}\n<p class="tasti"><a class="tasto" href="{list_path(lang)}">{e(w["all"])}</a>'
          f'<a class="tasto chiaro" href="{fixed_path(lang, "publish")}">{e(w["submit"])}</a></p>', "AboutPage")

    titolo, desc, intro, bottone, bs = PUBLISH[lang]
    tasto = f'<p><a class="tasto" href="{app_link(lang, "/create-event")}">{e(bottone)}</a></p>'
    badge = f'<p><img src="/img/badge-{lang}.png" width="240" height="72" alt="{e(W[lang]["badge_alt"])}"></p>'
    corpo = blocchi(bs).replace("<bottone></bottone>", tasto).replace("<badge></badge>", badge)
    fissa(lang, "publish", titolo, desc, f'<h1>{e(titolo)}</h1>\n<p class="intro">{testo(intro)}</p>\n{tasto}\n{corpo}')

    c = HOW[lang]   # i reel: quando ci sono gli indirizzi dei post, immagine nostra con il link, mai il riquadro di Instagram (porta cookie)
    passi = "".join(f"<li><h2>{e(a)}</h2><p>{e(b)}</p></li>" for a, b in c["voci"])
    ig = c["ig"]
    film = (QUI / "video" / f"come-funziona-{lang}.mp4").exists()   # il reel c'è solo in italiano; si scarica quando si tocca play
    guarda = (f'<video controls playsinline preload="none" poster="/video/come-funziona-{lang}.webp" width="720" height="1280" aria-label="{e(c["titolo"])}"><source src="/video/come-funziona-{lang}.mp4" type="video/mp4"></video>' if film
              else f'<img src="/img/app-{lang}.webp?v=8" width="780" height="1400" alt="{e(c["alt"])}">')
    fissa(lang, "how", c["titolo"], c["intro"], f'<div class="come"><div>\n<h1>{e(c["titolo"])}</h1>\n<p class="intro">{e(c["intro"])}</p>\n'
          f'<p class="tasti"><a class="tasto" href="{app_link(lang)}">{e(w["open"])}</a><a class="tasto chiaro" href="{list_path(lang)}">{e(c["cerca"])}</a></p>\n</div>\n'
          f'{guarda}\n</div>\n<ol class="passi">{passi}</ol>\n'
          f'<section class="insta"><h2>{e(ig[0])}</h2><p>{e(ig[1])}</p><p class="tasti"><a class="tasto luce" href="{REEL}">{e(c["reel"])}</a><a class="tasto chiaro" href="{INSTAGRAM}">{e(ig[2])}</a></p></section>\n'
          f'<p><a href="{percorso(lang, "lumi")}">{e(c["guida"])}</a></p>')

    i = L.index(lang)
    titolo, desc, intro, teste, avviso, fonte, ora = FEASTS[lang]
    righe = "".join(f'<tr><td lang="it"><strong>{e(nome)}</strong></td><td><a href="{list_path(lang, slug)}">{e(luogo)}</a></td><td>{e(quando[i])}</td><td class="cosa">{e(cosa[i])}</td></tr>\n'
                    for nome, luogo, slug, quando, cosa in FESTE)
    fissa(lang, "feasts", titolo, desc, f'<h1>{e(titolo)}</h1>\n<p class="intro">{e(intro)}</p>\n<p><a class="tasto" href="{list_path(lang, THEMES["tradition"][lang])}">{e(ora)}</a></p>\n'
          f'<div class="tabella"><table><thead><tr>{"".join(f"<th>{e(t)}</th>" for t in teste)}</tr></thead><tbody>\n{righe}</tbody></table></div>\n<h2>{e(w["articles"])}</h2>\n{elenco(lang)}\n'
          f'<p class="nota">{e(avviso)} {e(fonte)}<a href="{FONTE_FESTE[lang]}">SardegnaTurismo</a>.</p>', "CollectionPage")


def fai_link():
    """/link: la pagina per la bio di Instagram, solo quattro tasti. Fuori dai motori di ricerca: non dice niente di nuovo."""
    voci = [("Eventi di questo weekend", list_path("it", "weekend")), ("Cerca per zona o paese", list_path("it") + "#zone"), ("Segnala il tuo evento, gratis", fixed_path("it", "publish")),
            ("Calendario completo", list_path("it"))]
    corpo = '<h1>Lumi, eventi in Sardegna</h1>\n<p class="link">' + "".join(f'<a class="tasto{" luce" if not i else ""}" href="{p}">{e(n)}</a>' for i, (n, p) in enumerate(voci)) + "</p>"
    scrivi("/link", layout("it", "Lumi, eventi in Sardegna: i link", "Eventi del weekend, zone, calendario completo e segnalazione gratuita: da qui parti per tutto Lumi.", "/link", {}, corpo, robots="noindex,follow"))


NON_TROVATA = {"it": ("Questa pagina non c’è", "L’indirizzo è sbagliato, oppure la pagina è stata spostata. Cerca un evento o un paese, o guarda che cosa c’è questo weekend.", "Questo weekend"),
               "en": ("This page isn’t here", "The address is wrong, or the page has moved. Search for an event or a town, or see what’s on this weekend.", "This weekend"),
               "de": ("Diese Seite gibt es nicht", "Die Adresse ist falsch oder die Seite wurde verschoben. Suche eine Veranstaltung oder einen Ort, oder sieh dir das Wochenende an.", "Dieses Wochenende"),
               "fr": ("Cette page n’existe pas", "L’adresse est erronée ou la page a été déplacée. Cherchez un événement ou une commune, ou regardez ce week-end.", "Ce week-end"),
               "es": ("Esta página no existe", "La dirección es incorrecta o la página se ha movido. Busca un evento o un pueblo, o mira qué hay este fin de semana.", "Este fin de semana")}


def fai_404(lang: str):
    """404.html: Vercel la mostra per ogni indirizzo che non esiste. Da /en/, /de/... porta a quella nella lingua giusta."""
    w, (titolo, testo_, weekend) = T[lang], NON_TROVATA[lang]
    lingua = ("<script>{const l=location.pathname.match(/^\\/(en|de|fr|es)\\//);if(l&&!location.pathname.endsWith('/404.html'))location.replace('/'+l[1]+'/404.html')}</script>\n" if lang == "it" else "")
    corpo = (f'{lingua}<h1>{e(titolo)}</h1>\n<p class="intro">{e(testo_)}</p>\n{search_box(lang)}<script src="/ricerca.js?v=4"></script>\n'
             f'<section id="fine" hidden><h2>{e(weekend)}</h2><ul class="righe"></ul></section>\n<p class="tasti"><a class="tasto" href="{list_path(lang)}">{e(w["all"])}</a><a class="tasto chiaro" href="{home(lang)}">Lumi</a></p>\n'
             "<script>{const {$,h,st,filtrati,quando,luogo,link,carica}=LUMI;LUMI.cambia=()=>{const c={...st};Object.assign(st,{q:'',cosa:'',dove:'',quando:'weekend',giorno:''});const l=filtrati().slice(0,6);Object.assign(st,c);"
             "$('#fine').hidden=!l.length;$('#fine ul').replaceChildren(...l.map(e=>h('li',{},h('a',{href:link(e)},h('strong',{},e.t),h('span',{},h('time',{datetime:e.g1},quando(e)),' · '+luogo(e))))))};carica()}</script>")
    scrivi(f"{root(lang)}/404.html", layout(lang, f"{titolo} | Lumi", testo_, f"{root(lang)}/404.html", {}, corpo, robots="noindex,follow"))


# --------------------- articoli ---------------------

def elenco(lang: str, tranne: str = "", nomi: list = GUIDE) -> str:
    return '<ul class="righe">' + "".join(f'<li><a href="{percorso(lang, n)}"><strong>{e(leggi(n, lang)[0])}</strong><span>{e(leggi(n, lang)[1])}</span></a></li>' for n in nomi if n != tranne) + "</ul>"


def condividi(nome: str, lang: str) -> str:
    s = SOCIAL[lang]
    come = s["come"] if nome not in LUOGHI else "Manda la storia a chi ci si riconoscerebbe, oppure usa una delle copertine. Nelle storie di Instagram aggiungi l’adesivo Link e incolla l’indirizzo."
    foto = "".join(f'<a href="{foto_di(nome, lang, f)}" download="lumi-{ARTICOLI[nome]["slug"][lang]}-{f}.jpg"><img src="{foto_di(nome, lang, f)}" width="1080" height="{h}" alt="" loading="lazy">{e(s[f])}</a>'
                   for f, h in (("post", 1350), ("storia", 1920)))
    return (f'<section class="condividi" data-copiato="{e(s["copiato"])}">\n<h2>{e(s["invito"])}</h2>\n<p>{e(come)}</p>\n'
            f'<p class="tasti"><button class="tasto" type="button" data-condividi hidden>{e(s["condividi"])}</button><button class="tasto chiaro" type="button" data-copia hidden>{e(s["copia"])}</button></p>\n'
            f'<p class="nota" role="status"></p>\n<div class="copertine">{foto}</div>\n</section>\n<script src="/condividi.js?v=3" defer></script>')


def fai_articoli(lang: str):
    w, p = T[lang], PAROLE[lang]
    luoghi = (f'\n<section class="accesi"><h2><a href="{PATH}">{e(NAME)}</a></h2>\n<p class="motto">{e(MOTTO)}</p>\n{storie()}\n<p><a class="tasto luce" href="{PATH}">Entra in {e(NAME)}</a></p></section>\n'
              if lang == "it" else "")
    guide = f'<h2>Guide alle feste</h2>\n{elenco(lang)}' if luoghi else elenco(lang)
    if lang == "it":
        guide += f'\n<h2><a href="{MESA}">Sa Mesa</a>, mangiare in compagnia</h2>\n{elenco(lang, nomi=TAVOLE)}'
    fissa(lang, "articles", p["titolo"], p["desc"], f'<h1>{e(p["titolo"])}</h1>\n<p class="intro">{e(p["intro"])}</p>\n{guide}{luoghi}', "CollectionPage")
    for nome in GUIDE + (TAVOLE if lang == "it" else []):
        tavola = nome in TAVOLE
        a = ARTICOLI[nome]
        titolo, desc, corpo = leggi(nome, lang)
        path, su = percorso(lang, nome), fixed_path(lang, "articles")
        dati = {"@context": "https://schema.org", "@type": "Article", "headline": titolo, "description": desc, "url": SITE + path, "mainEntityOfPage": SITE + path, "inLanguage": lang,
                "datePublished": a["uscito"], "dateModified": a["aggiornato"], "image": [SITE + foto_di(nome, lang, "link")], "author": {"@id": ORG["@id"]}, "publisher": {"@id": ORG["@id"]},
                "about": {"@type": "Place", "name": w["island"], "sameAs": "https://www.wikidata.org/wiki/Q1462"}, "citation": [u for _, u in a["fonti"]] or [u.replace("&amp;", "&") for u in re.findall(r'href="(https://[^"]+)"', corpo) if u != INSTAGRAM and "luminerasardegna.it" not in u]}
        fonti = ", ".join(f'<a href="{e(u)}">{e(n)}</a>' for n, u in a["fonti"])
        fonti = f'<p class="nota">{e(p["fonti"])} {fonti}. {e(p["nota"])}</p>\n' if fonti else ""
        altro = "" if f'href="{list_path(lang)}"' in corpo else f'<p>{riga(p["altro"], lang)}</p>\n'
        html = (f'<p class="briciole"><a href="{home(lang)}">Lumi</a> / <a href="{su}">{e(w["articles"])}</a></p>\n<article>\n<h1>{e(titolo)}</h1>\n'
                f'<p class="nota">{e(w["updated"].format(d=day_text(date.fromisoformat(a["aggiornato"]), lang, year=True, weekday=False)))}</p>\n<p><button class="tasto" type="button" data-condividi hidden>{e(SOCIAL[lang]["condividi"])}</button></p>\n{corpo}\n{altro}{tasti_mesa() if tavola else ""}'
                f'{fonti}</article>\n{condividi(nome, lang)}\n<h2>{e(p["dopo"])}</h2>\n{elenco(lang, nome, TAVOLE if tavola else GUIDE)}')
        scrivi(path, layout(lang, f"{titolo} | Lumi", desc, path, percorsi(nome), html,
                            [{"@context": "https://schema.org", **ORG}, dati, crumbs([("Lumi", home(lang)), (w["articles"], su), (titolo, path)])], image=SITE + foto_di(nome, lang, "link"), og_type="article"))


# --------------------- Sa Mesa ---------------------

def tasti_mesa(pagina: bool = False) -> str:
    come = "" if pagina else f'<a class="tasto chiaro" href="{MESA}">Come funziona Sa Mesa</a>'
    return f'<p class="tasti"><a class="tasto" href="{app_link("it", "/mesa")}">Trova una tavolata</a>{come}</p>\n'


def fai_mesa():
    """/sa-mesa: la pagina che i motori di ricerca possono mostrare per Sa Mesa (sulla home è solo una sezione, e la web app non si legge senza JavaScript)."""
    titolo, desc, testo_html = leggi("sa-mesa", "it")
    intro, resto = testo_html.split("\n", 1)
    alt = re.search(r'id="tavola"[^>]*alt="([^"]+)"', (QUI / "origine" / "index.html").read_text(encoding="utf-8"))[1]
    corpo = (f'<p class="briciole"><a href="/">Lumi</a></p>\n<article>\n<h1>{e(titolo)}</h1>\n{intro}\n{tasti_mesa(True)}'
             f'<p><img src="/img/sa-mesa.webp" width="1000" height="900" alt="{alt}" style="width:min(100%,460px);height:auto"></p>\n{resto}\n{tasti_mesa(True)}</article>\n'
             f'<h2>Leggi anche</h2>\n{elenco("it", nomi=TAVOLE)}')
    dati = {"@context": "https://schema.org", "@type": "WebPage", "name": titolo, "description": desc, "url": SITE + MESA, "inLanguage": "it", "publisher": {"@id": ORG["@id"]},
            "about": {"@type": "Service", "name": "Sa Mesa", "serviceType": "Social eating", "url": "https://lumi.luminerasardegna.it/mesa", "provider": {"@id": ORG["@id"]},
                      "areaServed": {"@type": "Place", "name": T["it"]["island"], "sameAs": "https://www.wikidata.org/wiki/Q1462"}, "offers": {"@type": "Offer", "price": 0, "priceCurrency": "EUR"}},
            "hasPart": [{"@type": "Article", "headline": leggi(n, "it")[0], "url": SITE + percorso("it", n)} for n in TAVOLE]}
    scrivi(MESA, layout("it", f"{titolo} | Lumi", desc, MESA, {"it": MESA}, corpo, [{"@context": "https://schema.org", **ORG}, dati, crumbs([("Lumi", "/"), ("Sa Mesa", MESA)])]))


# --------------------- Luoghi accesi ---------------------

def icona_luogo(nome: str, testo: bool = False) -> str:
    """L'icona di una storia: img/luoghi/<nome>.svg (scelta di Lumi, al posto delle foto). Nell'articolo la descrive il suo <title>; nelle schede c'e' gia' il titolo accanto."""
    dati = (QUI / "img" / "luoghi" / f"{nome}.svg").read_bytes()
    alt = re.search(r"<title[^>]*>([^<]+)</title>", dati.decode())[1] if testo else ""   # gia' pronto per l'HTML
    return f'<img class="icona" src="/img/luoghi/{nome}.svg?v={hashlib.md5(dati).hexdigest()[:8]}" width="240" height="240" alt="{alt}">'


def storie(tranne: str = "") -> str:
    return '<ul class="storie">' + "".join(
        f'<li><a href="{percorso("it", n)}">{icona_luogo(n)}<strong>{e(STORIES[n]["title"])}</strong><span>{e(STORIES[n]["summary"])}</span><em>Leggi la storia, {STORIES[n]["minutes"]} minuti</em></a></li>'
        for n in LUOGHI if n != tranne) + "</ul>"


def fai_luoghi():
    """La sezione e le sue storie, per ora solo in italiano."""
    isola = {"@type": "Place", "name": T["it"]["island"], "sameAs": "https://www.wikidata.org/wiki/Q1462"}
    org = {"@context": "https://schema.org", **ORG}
    desc = "Storie e pratiche di chi rigenera il territorio in Sardegna: chi resta, chi torna e chi si prende cura dei paesi, con esempi veri e fonti."
    corpo = (f'<p class="briciole"><a href="/">Lumi</a></p>\n<section class="accesi apertura"><h1>{e(NAME)}</h1>\n<p class="motto">{e(MOTTO)}</p>\n'
             '<p>Sulla mappa di Lumi ogni luce è un evento. Qui ogni luce è un luogo tenuto vivo da qualcuno: chi accende il forno prima dell’alba, chi rimette a posto un muro, chi spegne le luci per ultimo quando la festa è finita.</p>\n'
             '<p>A questi luoghi non chiediamo che cosa hanno da mostrare. Chiediamo a chi ci vive: <strong>che cosa ti fa stare bene qui?</strong></p>\n'
             f'{storie()}</section>\n<p class="intro dopo">Se abiti in Sardegna, parliamo prima di tutto a te. Se arrivi da fuori, sei il benvenuto: entra piano, e fatti raccontare.</p>\n'
             f'<h2>Guide alle feste</h2>\n{elenco("it")}')
    dati = {"@context": "https://schema.org", "@type": "CollectionPage", "name": NAME, "description": desc, "url": SITE + PATH, "inLanguage": "it", "publisher": {"@id": ORG["@id"]}, "about": isola,
            "hasPart": [{"@type": "Article", "headline": STORIES[n]["title"], "url": SITE + percorso("it", n)} for n in LUOGHI]}
    scrivi(PATH, layout("it", f"{NAME}, storie di chi rigenera il territorio | Lumi", desc, PATH, {"it": PATH}, corpo, [org, dati, crumbs([("Lumi", "/"), (NAME, PATH)])]))
    for nome in LUOGHI:
        a, s = ARTICOLI[nome], STORIES[nome]
        titolo, desc, testo_html = leggi(nome, "it")
        assert (titolo, desc) == (s["title"], s["summary"]), f"{nome}: titolo o sommario diversi tra it.md e backend/luoghi.py"
        path = percorso("it", nome)
        giorno = day_text(date.fromisoformat(a["aggiornato"]), "it", year=True, weekday=False)
        dati = {"@context": "https://schema.org", "@type": "Article", "headline": titolo, "description": desc, "url": SITE + path, "mainEntityOfPage": SITE + path, "inLanguage": "it", "articleSection": NAME,
                "datePublished": a["uscito"], "dateModified": a["aggiornato"], "image": [SITE + foto_di(nome, "it", "link")], "author": {"@id": ORG["@id"]}, "publisher": {"@id": ORG["@id"]}, "about": isola,
                "citation": [u.replace("&amp;", "&") for u in re.findall(r'href="(https://[^"]+)"', testo_html) if u != INSTAGRAM]}
        html = (f'<p class="briciole"><a href="/">Lumi</a> / <a href="{PATH}">{e(NAME)}</a></p>\n<article class="storia">\n<h1>{e(titolo)}</h1>\n<p class="nota">{giorno}, {s["minutes"]} minuti di lettura</p>\n'
                f'{icona_luogo(nome, True)}\n{testo_html}\n</article>\n<section class="accesi"><h2>Altri {e(NAME.lower())}</h2>\n{storie(nome)}\n<p><a class="tasto luce" href="{PATH}">Tutte le storie</a></p></section>\n{condividi(nome, "it")}')
        scrivi(path, layout("it", f"{titolo} | Lumi", desc, path, percorsi(nome), html,
                            [org, dati, crumbs([("Lumi", "/"), (NAME, PATH), (titolo, path)])], image=SITE + foto_di(nome, "it", "link"), og_type="article"))


# --------------------- file per i motori di ricerca e per Vercel ---------------------

def fai_servizio():
    gruppi = [{k: home(k) for k in LANGS}] + [{k: fixed_path(k, p) for k in LANGS} for p in FIXED] + [{"it": PATH}, {"it": MESA}] + [percorsi(n) for n in ARTICOLI] + [{"it": SU_AZIENDE}] + [{"it": percorso_azienda(a)} for a in AZIENDE]
    urls = "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{date.today()}</lastmod>" + "".join(f'<xhtml:link rel="alternate" hreflang="{k}" href="{SITE}{q}"/>' for k, q in g.items()) + "</url>\n"
                   for g in gruppi for p in g.values())
    scrivi("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "</urlset>\n")
    scrivi("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\nSitemap: {SITE}/sitemap-eventi.xml\n")
    voci = [("Eventi in Sardegna, prossimi 30 giorni", list_path("it")), ("Eventi di oggi", list_path("it", "oggi")), ("Eventi del weekend", list_path("it", "weekend")),
            *[("Eventi " + ZONE_TEXT["it"][z][0], list_path("it", zone_part(z, "it"))) for z in ZONES],
            ("Calendario delle feste tradizionali", fixed_path("it", "feasts")), (f"{NAME}: {MOTTO.lower()}", PATH), ("Sa Mesa, tavolate aperte nei locali della Sardegna", MESA), *[(leggi(n, "it")[0], percorso("it", n)) for n in ARTICOLI], ("Partner del territorio", SU_AZIENDE), *[(f"{a['name']}, {a['town']}", percorso_azienda(a)) for a in AZIENDE], ("Chi siamo, valori e regole", fixed_path("it", "about")), ("Pubblicare un evento gratis", fixed_path("it", "publish")),
            ("Events in Sardinia (English)", list_path("en")), ("Veranstaltungen auf Sardinien (Deutsch)", list_path("de")), ("Événements en Sardaigne (Français)", list_path("fr")), ("Eventos en Cerdeña (Español)", list_path("es"))]
    scrivi("llms.txt", "# Lumi\n\n> Lumi è la mappa gratuita degli eventi in Sardegna: sagre, serate, concerti, mostre e feste, paese per paese, in cinque lingue. Fa parte della rete Lumineras.\n\n"
           "Ogni evento ha una pagina con data, luogo e fonte. Ogni comune ha una pagina all'indirizzo /eventi/nome-del-comune.\n\n## Pagine\n\n"
           + "".join(f"- [{n}]({SITE}{p})\n" for n, p in voci) + f"\n## Contatti\n\n- {EMAIL}\n- {INSTAGRAM}\n")
    regole = [{"source": "/sitemap-eventi.xml", "destination": f"{API}/sitemap.xml"}]
    for k in LANGS:
        regole += [{"source": f"{root(k)}/{LIST[k]}", "destination": f"{API}/{k}/lista"}, {"source": f"{root(k)}/{LIST[k]}/:parte", "destination": f"{API}/{k}/lista/:parte"},
                   {"source": f"{root(k)}/{ONE[k]}/:nome/:id", "destination": f"{API}/{k}/evento/:nome/:id"}]
    regole += [{"source": f"/{nuovo}", "destination": f"{API}/it/lista/{parte}"} for parte, nuovo in FLAT.items()]
    # copertine degli eventi: stesso dominio delle pagine, altrimenti il telefono non le passa a Instagram
    regole.append({"source": "/copertine/:lingua/:id/:file", "destination": f"{API}/:lingua/copertina/:id/:file"})
    # tavoli, eventi e itinerari condivisi: indirizzo corto con il nome (backend/server.py, _short_link).
    # Per primi: /evento/:nome/card.png deve vincere su /evento/:nome/:id
    regole = [{"source": f"/{cosa}/:nome{f}", "destination": f"{API.removesuffix('/pagine')}/share/{cosa}/:nome{f}"}
              for cosa in ("tavolo", "evento", "itinerario") for f in ("/card.png", "")] + regole
    scrivi("vercel.json", json.dumps({
        "$schema": "https://openapi.vercel.sh/vercel.json", "framework": None, "buildCommand": None, "installCommand": None, "outputDirectory": ".",
        "redirects": [{"source": a, "destination": b, "permanent": True} for a, b in SCORCIATOIE.items()],
        "rewrites": regole,
        "headers": [{"source": "/fonts/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]},
                    {"source": "/img/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=86400"}]}],
    }, indent=2) + "\n")


def main():
    if FUORI.exists():
        shutil.rmtree(FUORI)
    FUORI.mkdir()
    for nome in ("data", "fonts", "img", "video"):
        shutil.copytree(QUI / nome, FUORI / nome)
    for nome in ("sito.js", "ricerca.js", "condividi.js", "visite.js", "aziende.js", "piu.js", "google1ee6ce3c0044a2f1.html"):  # l'ultimo: verifica di Google, non togliere
        shutil.copy(QUI / nome, FUORI / nome)
    (FUORI / "stile.css").write_text("".join((QUI / f"{n}.css").read_text(encoding="utf-8") for n in ("stile", "ricerca", "piu", "cerca", "fondo")), encoding="utf-8")
    (FUORI / "pagine.css").write_text((QUI / "pagine.css").read_text(encoding="utf-8") + (QUI / "piu.css").read_text(encoding="utf-8") + (QUI / "fondo.css").read_text(encoding="utf-8") + (QUI / "ricerca.css").read_text(encoding="utf-8"), encoding="utf-8")
    foto = QUI / "img" / "anteprima.jpg"
    assert foto.exists() and foto.stat().st_size > MINIMO, "manca img/anteprima.jpg (1200x630)"
    for n in ARTICOLI:
        for k in lingue(n):
            assert (QUI / copertina(n, k, "link").lstrip("/")).exists(), f"manca la copertina di {n}: python3 sito/copertine.py {n}"
    menu = {k: [[ARTICOLI[n]["copertina"][k][0], percorso(k, n)] for n in ARTICOLI if k in lingue(n)] for k in LANGS}   # gli articoli nel fondo pagina, anche per le pagine scritte dal backend
    ARTICLES.update(menu)
    (QUI.parent / "backend" / "articoli_menu.json").write_text(json.dumps(menu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for k in LANGS:
        fai_home(k)
        fai_legale(k, "privacy")
        fai_legale(k, "regole")
        fai_fisse(k)
        fai_404(k)
        fai_articoli(k)
    fai_luoghi()
    fai_mesa()
    fai_aziende(scrivi)
    shutil.copytree(QUI / "img" / "aziende", QUI.parent / "frontend" / "public" / "foto-aziende", dirs_exist_ok=True)   # le stesse foto nella web app
    fai_link()
    fai_servizio()
    print(sum(1 for f in FUORI.rglob("*") if f.is_file()), "file in", FUORI)


if __name__ == "__main__":
    main()
