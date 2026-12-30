"""Gli articoli del sito. I testi sono in articoli/<articolo>/<lingua>.md; qui ci sono indirizzi, date, fonti e il lettore dei file.

Nei testi: # titolo, > descrizione per i motori di ricerca, ## e ###, elenchi, tabelle, **grassetto**, [parole](collegamento).
Collegamenti interni, uguali in ogni lingua: lista:<comune>, tema:<genere>, evento:<nome>/<id>, articolo:<articolo>.
Non collegare le pagine dei mesi: spariscono quando il mese finisce."""
import re
from pathlib import Path

from seo_layout import FIXED, LANGS, ONE, THEMES, e, list_path, root

QUI = Path(__file__).parent / "articoli"
ST = "https://sardegnaturismo.it/it/"
SC = "https://www.sardegnacultura.it/en/articles/"
MAMOIADA = ("Sardegna Cultura, Mamoiada", SC + "carnevale-di-mamoiada")

ARTICOLI = {
    "fuochi": {"slug": {"it": "fuochi-sant-antonio-sardegna-2027", "en": "saint-anthony-bonfires-sardinia-2027", "de": "antoniusfeuer-sardinien-2027",
                        "fr": "feux-saint-antoine-sardaigne-2027", "es": "hogueras-san-antonio-cerdena-2027"},
               "uscito": "2026-12-30", "aggiornato": "2026-12-30",
               "fonti": [("SardegnaTurismo", ST + "scintille-di-fuoco-nelle-notti-di-meta-gennaio"), ("Mamoiada.org", "https://www.mamoiada.org/paese/mamoiada/sagre-feste-riti/"), MAMOIADA,
                         ("L’Unione Sarda", "https://www.unionesarda.it/bella-sardegna/ricorrenze/santantonio-abate-che-rubo-il-fuoco-agli-inferi-il-rito-in-sardegna-e-il-programma-del-2024-rqazad5r")]},
    "sartiglia": {"slug": {"it": "sartiglia-oristano-2027", "en": "sartiglia-oristano-2027", "de": "sartiglia-oristano-2027", "fr": "sartiglia-oristano-2027", "es": "sartiglia-oristano-2027"},
                  "uscito": "2026-12-30", "aggiornato": "2026-12-30",
                  "fonti": [("SardegnaTurismo", "https://www.sardegnaturismo.it/it/sartiglia-emozioni-senza-tempo"),
                            ("Oristanonoi", "https://www.oristanonoi.it/2026/12/tribune-decreto-abodi-e-conti-tutto-quello-che-ce-da-sapere-a-meno-di-due-mesi-dalla-sartiglia"),
                            ("LinkOristano", "https://www.linkoristano.it/2026/10/31/sartiglia-fabio-chessa-componidori-per-il-gremio-dei-falegnami/"),
                            ("L’Unione Sarda", "https://www.unionesarda.it/news-sardegna/oristano-provincia/sartiglia-tore-pau-sara-il-componidori-dei-contadini-bw82pevg"),
                            ("Sa Sartiglia, 2026", "https://www.sartiglia.info/oristano-pronta-a-vivere-unaltra-edizione-da-record-della-sartiglia-tra-tradizione-identita-e-spettacolo/")]},
    "carnevale": {"slug": {"it": "carnevale-sardegna-2027", "en": "carnival-sardinia-2027", "de": "karneval-sardinien-2027", "fr": "carnaval-sardaigne-2027", "es": "carnaval-cerdena-2027"},
                  "uscito": "2026-12-30", "aggiornato": "2026-12-30",
                  "fonti": [("SardegnaTurismo", "https://www.sardegnaturismo.it/it/il-fascino-misterioso-del-carnevale-sardegna"), MAMOIADA, ("Sardegna Cultura, Ovodda", SC + "carnevale-di-ovodda"),
                            ("Olbia.it, Tempio 2027", "https://www.olbia.it/tempio-pausania-il-comune-sceglie-la-pro-loco-per-il-carnevale-2027")]},
}

# titolo, descrizione e introduzione dell'elenco, poi le parole attorno agli articoli
PAROLE = {
    "it": {"titolo": "Articoli sugli eventi in Sardegna", "desc": "Guide alle feste e agli eventi della Sardegna: date, paesi, usanze e consigli prima di partire, con le fonti.",
           "intro": "Le feste della Sardegna raccontate prima che comincino: quando sono, dove andare e che cosa sapere.", "fonti": "Fonti:", "dopo": "Leggi anche",
           "nota": "Gli altri appuntamenti hanno la fonte nella loro pagina su Lumi. I programmi possono cambiare."},
    "en": {"titolo": "Articles on events in Sardinia", "desc": "Guides to Sardinia’s festivals and events: dates, villages, customs and advice before you travel, with sources.",
           "intro": "Sardinia’s festivals, explained before they begin: when they are, where to go and what to know.", "fonti": "Sources:", "dopo": "Read also",
           "nota": "Other events show their source on their own Lumi page. Programmes can change."},
    "de": {"titolo": "Artikel über Veranstaltungen auf Sardinien", "desc": "Wegweiser zu Festen und Veranstaltungen auf Sardinien: Termine, Dörfer, Bräuche und Tipps vor der Fahrt, mit Quellen.",
           "intro": "Sardiniens Feste, erklärt, bevor sie beginnen: wann sie sind, wohin man fährt und was man wissen sollte.", "fonti": "Quellen:", "dopo": "Lies auch",
           "nota": "Bei den übrigen Terminen steht die Quelle auf ihrer Seite bei Lumi. Programme können sich ändern."},
    "fr": {"titolo": "Articles sur les événements en Sardaigne", "desc": "Guides des fêtes et des événements de Sardaigne : dates, villages, usages et conseils avant de partir, avec les sources.",
           "intro": "Les fêtes de Sardaigne racontées avant qu’elles commencent : quand elles ont lieu, où aller et ce qu’il faut savoir.", "fonti": "Sources :", "dopo": "À lire aussi",
           "nota": "Les autres rendez-vous indiquent leur source sur leur page Lumi. Les programmes peuvent changer."},
    "es": {"titolo": "Artículos sobre eventos en Cerdeña", "desc": "Guías de las fiestas y los eventos de Cerdeña: fechas, pueblos, costumbres y consejos antes de salir, con las fuentes.",
           "intro": "Las fiestas de Cerdeña contadas antes de que empiecen: cuándo son, adónde ir y qué hay que saber.", "fonti": "Fuentes:", "dopo": "Lee también",
           "nota": "Las demás citas indican su fuente en su página de Lumi. Los programas pueden cambiar."},
}


def percorso(lang: str, nome: str) -> str:
    return f"{root(lang)}/{FIXED['articles'][lang]}/{ARTICOLI[nome]['slug'][lang]}"


def percorsi(nome: str) -> dict:
    return {k: percorso(k, nome) for k in LANGS}


def _indirizzo(dove: str, lang: str) -> str:
    tipo, _, resto = dove.partition(":")
    if tipo == "https":
        return dove
    return {"lista": lambda: list_path(lang, resto), "tema": lambda: list_path(lang, THEMES[resto][lang]),
            "evento": lambda: f"{root(lang)}/{ONE[lang]}/{resto}", "articolo": lambda: percorso(lang, resto)}[tipo]()


def _riga(t: str, lang: str) -> str:
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(t))
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{_indirizzo(m[2], lang)}">{m[1]}</a>', t)


def leggi(nome: str, lang: str) -> tuple:
    """(titolo, descrizione, html del testo)."""
    titolo, desc, *pezzi = [b.strip() for b in re.split(r"\n\n|\n(?=> )", (QUI / nome / f"{lang}.md").read_text(encoding="utf-8")) if b.strip()]
    assert titolo.startswith("# ") and desc.startswith("> "), (nome, lang)
    html = []
    for i, b in enumerate(pezzi):
        righe = b.split("\n")
        if b.startswith("#"):
            livello, _, t = b.partition(" ")
            html.append(f"<h{len(livello)}>{_riga(t, lang)}</h{len(livello)}>")
        elif b.startswith("|"):
            testa, *corpo = [[c.strip() for c in r.strip("| ").split(" | ")] for r in righe]
            assert all(len(r) == len(testa) for r in corpo), (nome, lang, corpo)
            html.append('<div class="tabella"><table><thead><tr>' + "".join(f"<th>{e(c)}</th>" for c in testa) + "</tr></thead><tbody>\n"
                        + "".join("<tr>" + "".join(f"<td>{_riga(c, lang)}</td>" for c in r) + "</tr>\n" for r in corpo) + "</tbody></table></div>")
        elif re.match(r"- |\d+\. ", b):
            k = "ul" if b.startswith("-") else "ol"
            html.append(f"<{k}>" + "".join(f"<li>{_riga(re.sub(r'^(- |[0-9]+[.] )', '', r), lang)}</li>" for r in righe) + f"</{k}>")
        else:
            html.append(f'<p{" class=intro" if i == 0 else ""}>{_riga(b, lang)}</p>')
    return titolo[2:], desc[2:], "\n".join(html)
