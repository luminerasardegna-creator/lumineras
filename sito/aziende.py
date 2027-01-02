"""Le aziende su Lumi: /aziende e una pagina vetrina per ciascuna. Solo in italiano finché Lumi non approva le traduzioni.
I dati sono in frontend/src/data/aziende.json, gli stessi della web app: un'azienda nuova si aggiunge lì, poi `python3 sito/genera.py`.
Sulla mappa un'azienda non è un punto ma un trattino che unisce i luoghi dove lavora. Il disegno qui usa le posizioni vere."""
import json
from math import cos, radians
from urllib.parse import quote
from pathlib import Path

from seo_layout import APP, EMAIL, ORG, SITE, crumbs, e, fixed_path, layout, list_path
from icone import icona

AZIENDE = json.loads((Path(__file__).parent.parent / "frontend" / "src" / "data" / "aziende.json").read_text(encoding="utf-8"))
# proposte di Lumi, non ancora eventi: quando le aziende confermano la data si pubblica l'evento e la proposta si toglie da qui
PROPOSTE = json.loads((Path(__file__).parent.parent / "frontend" / "src" / "data" / "proposte.json").read_text(encoding="utf-8"))
SU = "/aziende"
SERVIZI = {"sport": "Sport", "mare": "Mare", "artigianato": "Artigianato e workshop", "ospitalita": "Ospitalità", "lavoro": "Lavoro e coworking"}   # gli stessi filtri della web app (biz_<servizio> in i18n.ts)
LENTA = ' loading="lazy"'
LARGO, ALTO, BORDO = 480, 480, 48


def controlla():
    """Ferma la generazione se una scheda è incompleta: meglio un errore qui che una pagina sbagliata online."""
    errori, visti = [], set()
    for a in AZIENDE:
        def no(cosa):
            errori.append(f"{a.get('id', '?')}: {cosa}")
        for k in ("id", "name", "kind", "town", "summary", "about", "offers", "places", "towns", "events", "address", "phone", "email", "website", "more", "instagram", "facebook", "photos", "services", "grow"):
            if k not in a:
                no(f"manca «{k}»")
        if errori and errori[-1].startswith(f"{a.get('id', '?')}: manca"):
            continue
        if a["id"] in visti:
            no("id ripetuto")
        visti.add(a["id"])
        if len(a["summary"]) > 165:
            no(f"descrizione per Google troppo lunga ({len(a['summary'])}, massimo 165)")
        if sum(bool(p.get("base")) for p in a["places"]) != 1:
            no("serve una sola sede (base)")
        for p in a["places"]:
            if not (38.8 < p["lat"] < 41.4 and 8 < p["lon"] < 9.9):
                no(f"«{p['name']}» è fuori dalla Sardegna")
        if not (a["phone"].startswith("+39") and a["phone"][1:].isdigit()):
            no("telefono: serve +39 e solo cifre")
        if a.get("cin") and not (len(a["cin"]) == 18 and a["cin"].startswith("IT") and a["cin"].isalnum()):
            no("CIN: servono 18 caratteri, comincia con IT")
        for s in a["services"]:
            if s not in SERVIZI:
                no(f"servizio sconosciuto «{s}»")
        for f, alt in a["photos"]:
            if not (Path(__file__).parent / "img" / "aziende" / f).exists() or not alt:
                no(f"foto {f}: manca il file o la descrizione")
    for x in PROPOSTE:
        for i in x["businesses"]:
            if i not in visti:
                errori.append(f"proposta {x['id']}: azienda «{i}» inesistente")
    if errori:
        raise SystemExit("Schede da correggere:\n- " + "\n- ".join(errori))


def percorso_azienda(a: dict) -> str:
    return f"{SU}/{a['id']}"


def rete() -> str:
    """I trattini accesi della cartina in home: i luoghi di ogni azienda e le coppie legate da una proposta o da un evento in comune."""
    posto = {a["id"]: i for i, a in enumerate(AZIENDE)}
    legami = {tuple(sorted((posto[x], posto[y]))) for p in PROPOSTE for x in p["businesses"] for y in p["businesses"] if x != y}
    legami |= {(i, j) for i, a in enumerate(AZIENDE) for j, b in enumerate(AZIENDE) if i < j and set(a["events"]) & set(b["events"])}
    dati = {"aziende": [{"nome": a["name"], "su": percorso_azienda(a), "punti": [[p["lon"], p["lat"]] for p in linea(a)], "corto": len(a["places"]) == 1} for a in AZIENDE], "legami": sorted(legami)}
    return '<script type="application/json" id="rete">' + json.dumps(dati, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + "</script>\n"


def linea(a: dict) -> list:
    """I punti del trattino. Chi lavora in un solo luogo ne ha uno corto lì, finché non si unisce ad altri (come lineOf nella web app)."""
    p = a["places"]
    return p if len(p) > 1 else [{"lat": p[0]["lat"] - .002, "lon": p[0]["lon"] - .012}, {"lat": p[0]["lat"] + .002, "lon": p[0]["lon"] + .012}]


def trattino(a: dict) -> str:
    """I luoghi uniti da una linea, con le distanze vere tra loro."""
    if len(a["places"]) == 1:
        m = LARGO // 2
        return (f'<svg class="trattino" viewBox="0 0 {LARGO} 170" aria-hidden="true"><path class="luce" d="M{m - 70} 96L{m + 70} 74"/><path d="M{m - 70} 96L{m + 70} 74"/><circle cx="{m}" cy="85" r="13" class="base"/>'
                f'<text x="{m}" y="134" text-anchor="middle">{e(a["places"][0]["name"])}</text></svg>')
    k = cos(radians(a["places"][0]["lat"]))
    xs, ys = [p["lon"] * k for p in a["places"]], [-p["lat"] for p in a["places"]]
    ampio, alto = max(xs) - min(xs), max(ys) - min(ys)
    scala = min((LARGO - 2 * BORDO) / (ampio or 1), (ALTO - 2 * BORDO) / (alto or 1))
    h, di_lato = alto * scala + 2 * BORDO, (LARGO - ampio * scala) / 2
    pts = [(di_lato + (x - min(xs)) * scala, BORDO + (y - min(ys)) * scala) for x, y in zip(xs, ys)]
    d = f"M{pts[0][0]:.0f} {pts[0][1]:.0f}"
    for i in range(len(pts) - 1):   # curva morbida (Catmull-Rom), come sulla mappa della web app
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        c = [p1[n] + (p2[n] - p0[n]) / 6 for n in (0, 1)] + [p2[n] - (p3[n] - p1[n]) / 6 for n in (0, 1)]
        d += " C" + " ".join(f"{v:.0f}" for v in (*c, *p2))
    nodi = ""
    for (x, y), p in zip(pts, a["places"]):   # il nome va verso il centro: a destra dei luoghi a sinistra e viceversa
        sinistra, base = x < LARGO / 2 - 10, bool(p.get("base"))
        classe = ' class="base"' if base else ""
        nodi += (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{13 if base else 8}"{classe}/>'
                 f'<text x="{x + (20 if sinistra else -20):.0f}" y="{y + ((6 if base else 28) if sinistra else -14):.0f}" text-anchor="{"start" if sinistra else "end"}">{e(p["name"])}</text>')
    return f'<svg class="trattino" viewBox="0 0 {LARGO} {h:.0f}" aria-hidden="true"><path class="luce" d="{d}"/><path d="{d}"/>{nodi}</svg>'


def _elenco(v: list) -> str:
    return " e ".join([", ".join(v[:-1]), v[-1]]) if len(v) > 1 else v[0]


def proposte(di: str = "") -> str:
    nomi = {a["id"]: a for a in AZIENDE}
    voci = ""
    for x in PROPOSTE:
        if di and di not in x["businesses"]:
            continue
        con = _elenco([f'<a href="{percorso_azienda(nomi[i])}">{e(nomi[i]["name"])}</a>' for i in x["businesses"] if i != di])
        voci += (f'<li><em>Proposta</em><h3>{e(x["title"])}</h3><p>{e(x["text"])}</p><p class="nota">{e(x["when"])}<br>Con {con}</p>'
                 f'<a class="tasto chiaro" href="mailto:{EMAIL}?subject={quote("Mi interessa: " + x["title"])}">Mi interessa</a></li>')
    return (f'<h2 id="idee">Idee per fare rete</h2>\n<p>Sono proposte di Lumi, in attesa della conferma delle aziende. Non sono ancora eventi in calendario.</p>\n<ul class="proposte">{voci}</ul>\n' if voci else "")


def _pagina(a: dict) -> tuple:
    su, n = percorso_azienda(a), a["address"]
    wa = f'https://wa.me/{a["phone"].lstrip("+")}'
    numero = f'{a["phone"][:3]} {a["phone"][3:6]} {a["phone"][6:9]} {a["phone"][9:]}'
    foto = "".join(f'<img src="/img/aziende/{f}" width="1004" height="665" alt="{e(alt)}"{"" if not i else LENTA}>' for i, (f, alt) in enumerate(a["photos"]))   # foto date dall'azienda
    offerte = "".join(f'<li><h3>{e(o["name"])}</h3><p>{e(o["text"])}</p></li>' for o in a["offers"])
    luoghi = "".join(f'<li{" class=base" if p.get("base") else ""}><strong>{e(p["name"])}</strong><span>{e(p["text"])}</span></li>' for p in a["places"])
    paesi = "".join(f'<a class="tasto chiaro" href="{list_path("it", s)}">Eventi a {e(nome)}</a>' for nome, s in a["towns"])
    punti = json.dumps([[p["lat"], p["lon"]] for p in a["places"] if not p.get("area")])
    siti = "".join(f'<a class="tasto chiaro" href="{e(u)}"><span>{icona(i)}{e(nome)}</span></a>' for i, nome, u in [("sito", "Sito", a["website"]), *(("sito", *m) for m in a["more"]), ("instagram", "Instagram", a["instagram"]), ("facebook", "Facebook", a["facebook"])] if u)
    corpo = (f'<p class="briciole"><a href="/">Lumi</a> / <a href="{SU}">Partner del territorio</a></p>\n'
             f'<section class="azienda"><div>\n<h1>{e(a["name"])}</h1>\n<p class="motto">{e(a["kind"])}, {e(a["town"])}</p>\n'
             f'<p class="tasti"><a class="tasto luce" href="{wa}"><span>{icona("whatsapp")}Scrivi su WhatsApp</span></a><a class="tasto chiaro" href="{APP}/map?azienda={a["id"]}">Vedi sulla mappa</a></p>\n</div>\n{trattino(a)}</section>\n'
             + (f'<div class="foto">{foto}</div>\n' if foto else "") + "".join(f'<p class="intro">{e(p)}</p>\n' for p in a["about"])
             + f'<h2>Cosa puoi fare</h2>\n<ul class="offerte">{offerte}</ul>\n'
             f'<h2>Cosa porta al territorio</h2>\n<ul class="porta">{"".join(f"<li>{e(g)}</li>" for g in a["grow"])}</ul>\n'
             f'<h2>I luoghi che unisce</h2>\n<ol class="fermate">{luoghi}</ol>\n'
             f'<section class="vicini" data-punti="{e(punti)}" data-suoi="{e(" ".join(a["events"]))}"><div class="suoi" hidden><h2>I suoi eventi</h2>\n<ul class="righe"></ul></div><h2>Eventi in zona</h2>\n<ul class="righe" hidden></ul>\n<p class="tasti">{paesi}</p></section>\n'
             + proposte(a["id"]) + f'<h2>Contatti</h2>\n<dl><div><dt>Dove</dt><dd>{e(n["street"]) + ", " if n["street"] else ""}{n["zip"]} {e(n["town"])} ({n["province"]})</dd></div>'
             f'<div><dt>Telefono</dt><dd><a href="tel:{a["phone"]}">{numero}</a></dd></div>' + (f'<div><dt>Email</dt><dd><a href="mailto:{a["email"]}">{a["email"]}</a></dd></div>' if a["email"] else "") + (f'<div><dt>CIN</dt><dd>{e(a["cin"])}</dd></div>' if a.get("cin") else "") + '</dl>\n'
             f'<p class="tasti">{siti}</p>\n<script src="/aziende.js?v=4" defer></script>')
    base = next(p for p in a["places"] if p.get("base"))
    dati = {"@context": "https://schema.org", "@type": "LocalBusiness", "name": a["name"], "description": a["summary"], "url": a["website"] or SITE + su, "mainEntityOfPage": SITE + su,
            "telephone": a["phone"], **({"email": a["email"]} if a["email"] else {}), "geo": {"@type": "GeoCoordinates", "latitude": base["lat"], "longitude": base["lon"]},
            "address": {"@type": "PostalAddress", **({"streetAddress": n["street"]} if n["street"] else {}), "postalCode": n["zip"], "addressLocality": n["town"], "addressRegion": n["province"], "addressCountry": "IT"},
            **({"image": [f"{SITE}/img/aziende/{f}" for f, _ in a["photos"]]} if a["photos"] else {}),
            "sameAs": [u for u in (a["instagram"], a["facebook"], *[u for _, u in a["more"]]) if u]}
    return corpo, dati


def fai_aziende(scrivi):
    controlla()
    org = {"@context": "https://schema.org", **ORG}
    desc = "Le aziende sarde su Lumi: che cosa fanno, quali luoghi uniscono e quali eventi hanno intorno."
    schede = "".join(f'<li data-servizi="{" ".join(a["services"])}"><a href="{percorso_azienda(a)}"><em>{", ".join(SERVIZI[x] for x in a["services"])}</em>{trattino(a)}<strong>{e(a["name"])}</strong><span>{e(a["kind"])}, {e(a["town"])}</span></a></li>' for a in AZIENDE)
    filtri = '<option value="">Tutte le categorie</option>' + "".join(f'<option value="{k}">{e(n)}</option>' for k, n in SERVIZI.items() if any(k in a["services"] for a in AZIENDE))
    corpo = ('<p class="briciole"><a href="/">Lumi</a></p>\n<h1>Partner del territorio</h1>\n'
             '<p class="intro">Sulla mappa di Lumi un evento è un punto. Un’azienda è un filo: unisce i luoghi dove lavora e, quando lo tocchi, arriva agli eventi che ha intorno. Quando due aziende partecipano allo stesso evento, i fili si incontrano lì.</p>\n'
             f'<div class="filtri3 servizi" hidden><label><span>Categorie</span><select aria-label="Categorie" autocomplete="off">{filtri}</select></label></div>\n<ul class="schede">{schede}</ul>\n'
             + proposte() + f'<h2 id="diventa-partner">Vuoi diventare partner?</h2>\n<p>Mandaci una richiesta: raccontaci che cosa fai e quali luoghi unisci. Cerchiamo aziende legate al territorio sardo e attente alla sostenibilità. Leggiamo ogni richiesta e ti rispondiamo con le condizioni.</p>\n<ul class="porta"><li>Una pagina sul sito, una scheda nella web app e il tuo filo sulla mappa.</li><li>I tuoi eventi collegati alla scheda.</li><li>Idee per lavorare con gli altri partner.</li></ul>\n<p>In cambio ti chiediamo un post su Instagram e il banner «Siamo partner di Lumi» sul tuo sito. Pubblicare eventi resta gratuito per enti e associazioni.</p>\n<p class="tasti"><a class="tasto" href="{APP}/aziende">Candidati come partner</a>'
             f'<a class="tasto chiaro" href="{fixed_path("it", "publish")}">Segnala un evento</a></p>\n<script src="/aziende.js?v=4" defer></script>')
    dati = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Partner del territorio", "description": desc, "url": SITE + SU, "inLanguage": "it", "publisher": {"@id": ORG["@id"]}}
    scrivi(SU, layout("it", "Partner del territorio in Sardegna | Lumi", desc, SU, {"it": SU}, corpo, [org, dati, crumbs([("Lumi", "/"), ("Partner del territorio", SU)])]))
    for a in AZIENDE:
        su = percorso_azienda(a)
        corpo, dati = _pagina(a)
        scrivi(su, layout("it", f'{a["name"]}, {a["kind"].lower()} a {a["town"]} | Lumi', a["summary"], su, {"it": su}, corpo, [org, dati, crumbs([("Lumi", "/"), ("Partner del territorio", SU), (a["name"], su)])]))
