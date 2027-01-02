"""Gli articoli del sito. I testi sono in articoli/<articolo>/<lingua>.md; qui ci sono indirizzi, copertine (titolo, data, una riga), date, fonti e il lettore dei file.

Nei testi: # titolo, > descrizione per i motori di ricerca, ## e ###, elenchi, tabelle, **grassetto**, [parole](collegamento).
Collegamenti interni, uguali in ogni lingua: lista:<comune> (lista: da sola per tutti gli eventi), tema:<genere>, evento:<nome>/<id>, articolo:<articolo>, quando:<today|weekend>, pagina:<feasts|about|publish>, mesa: (la pagina di Sa Mesa).
Non collegare le pagine dei mesi: spariscono quando il mese finisce."""
import re
from pathlib import Path

from luoghi import NAME, STORIES
from seo_layout import FIXED, LANGS, ONE, THEMES, WHEN, e, fixed_path, list_path, root

QUI = Path(__file__).parent / "articoli"
ST = "https://sardegnaturismo.it/it/"
SC = "https://www.sardegnacultura.it/en/articles/"
MAMOIADA = ("Sardegna Cultura, Mamoiada", SC + "carnevale-di-mamoiada")

ARTICOLI = {
    "fuochi": {"slug": {"it": "fuochi-sant-antonio-sardegna-2027", "en": "saint-anthony-bonfires-sardinia-2027", "de": "antoniusfeuer-sardinien-2027",
                        "fr": "feux-saint-antoine-sardaigne-2027", "es": "hogueras-san-antonio-cerdena-2027"},
               "copertina": {"it": ("Fuochi di Sant’Antonio", "16-17 gennaio 2027", "In Sardegna, paese per paese: dove e quando vederli"),
                "en": ("St Anthony’s bonfires", "16-17 January 2027", "In Sardinia, village by village: where and when to see them"),
                "de": ("Antoniusfeuer auf Sardinien", "16.-17. Januar 2027", "Dorf für Dorf: wo und wann man sie sieht"),
                "fr": ("Feux de Saint-\u2060Antoine", "16-17 janvier 2027", "En Sardaigne, village par village : où et quand les voir"),
                "es": ("Hogueras de San Antonio", "16-17 de enero de 2027", "En Cerdeña, pueblo a pueblo: dónde y cuándo verlas")},
               "uscito": "2026-12-30", "aggiornato": "2026-12-30",
               "fonti": [("SardegnaTurismo", ST + "scintille-di-fuoco-nelle-notti-di-meta-gennaio"), ("Mamoiada.org", "https://www.mamoiada.org/paese/mamoiada/sagre-feste-riti/"), MAMOIADA,
                         ("L’Unione Sarda", "https://www.unionesarda.it/bella-sardegna/ricorrenze/santantonio-abate-che-rubo-il-fuoco-agli-inferi-il-rito-in-sardegna-e-il-programma-del-2024-rqazad5r")]},
    "sartiglia": {"slug": {"it": "sartiglia-oristano-2027", "en": "sartiglia-oristano-2027", "de": "sartiglia-oristano-2027", "fr": "sartiglia-oristano-2027", "es": "sartiglia-oristano-2027"},
                  "copertina": {"it": ("Sartiglia di Oristano", "7 e 9 febbraio 2027", "La corsa alla stella: date, programma e come funziona"),
                   "en": ("Sartiglia in Oristano", "7 and 9 February 2027", "Sardinia’s race for the star: dates, programme and how it works"),
                   "de": ("Sartiglia in Oristano", "7. und 9. Februar 2027", "Der Ritt zum Stern auf Sardinien: Termine, Programm und Ablauf"),
                   "fr": ("Sartiglia d’Oristano", "7 et 9 février 2027", "La course à l’étoile en Sardaigne : dates, programme et déroulement"),
                   "es": ("Sartiglia de Oristano", "7 y 9 de febrero de 2027", "La carrera a la estrella en Cerdeña: fechas, programa y cómo funciona")},
                  "uscito": "2026-12-30", "aggiornato": "2026-12-30",
                  "fonti": [("SardegnaTurismo", "https://www.sardegnaturismo.it/it/sartiglia-emozioni-senza-tempo"),
                            ("Oristanonoi", "https://www.oristanonoi.it/2026/12/tribune-decreto-abodi-e-conti-tutto-quello-che-ce-da-sapere-a-meno-di-due-mesi-dalla-sartiglia"),
                            ("LinkOristano", "https://www.linkoristano.it/2026/10/31/sartiglia-fabio-chessa-componidori-per-il-gremio-dei-falegnami/"),
                            ("L’Unione Sarda", "https://www.unionesarda.it/news-sardegna/oristano-provincia/sartiglia-tore-pau-sara-il-componidori-dei-contadini-bw82pevg"),
                            ("Sa Sartiglia, 2026", "https://www.sartiglia.info/oristano-pronta-a-vivere-unaltra-edizione-da-record-della-sartiglia-tra-tradizione-identita-e-spettacolo/")]},
    "carnevale": {"slug": {"it": "carnevale-sardegna-2027", "en": "carnival-sardinia-2027", "de": "karneval-sardinien-2027", "fr": "carnaval-sardaigne-2027", "es": "carnaval-cerdena-2027"},
                  "copertina": {"it": ("Carnevale in Sardegna", "4-9 febbraio 2027", "Date, maschere e paesi. In alcuni si festeggia fino al 20"),
                   "en": ("Carnival in Sardinia", "4-9 February 2027", "Dates, masks and villages. Some celebrate until the 20th"),
                   "de": ("Karneval auf Sardinien", "4.-9. Februar 2027", "Termine, Masken und Dörfer. Manche feiern bis zum 20."),
                   "fr": ("Carnaval en Sardaigne", "4-9 février 2027", "Dates, masques et villages. Certains font la fête jusqu’au 20"),
                   "es": ("Carnaval en Cerdeña", "4-9 de febrero de 2027", "Fechas, máscaras y pueblos. Algunos lo celebran hasta el 20")},
                  "uscito": "2026-12-30", "aggiornato": "2026-12-30",
                  "fonti": [("SardegnaTurismo", "https://www.sardegnaturismo.it/it/il-fascino-misterioso-del-carnevale-sardegna"), MAMOIADA, ("Sardegna Cultura, Ovodda", SC + "carnevale-di-ovodda"),
                            ("Olbia.it, Tempio 2027", "https://www.olbia.it/tempio-pausania-il-comune-sceglie-la-pro-loco-per-il-carnevale-2027")]},
    "settimana": {"slug": {"it": "settimana-santa-sardegna-2027", "en": "holy-week-sardinia-2027", "de": "karwoche-sardinien-2027", "fr": "semaine-sainte-sardaigne-2027", "es": "semana-santa-cerdena-2027"},
                  "copertina": {"it": ("Settimana Santa in Sardegna", "21-28 marzo 2027", "Riti, giorni e paesi, da Castelsardo a Cagliari"),
                   "en": ("Holy Week in Sardinia", "21-28 March 2027", "Rites, days and towns, from Castelsardo to Cagliari"),
                   "de": ("Karwoche auf Sardinien", "21.-28. März 2027", "Bräuche, Tage und Orte, von Castelsardo bis Cagliari"),
                   "fr": ("Semaine sainte en Sardaigne", "21-28 mars 2027", "Rites, jours et communes, de Castelsardo à Cagliari"),
                   "es": ("Semana Santa en Cerdeña", "21-28 de marzo de 2027", "Ritos, días y pueblos, de Castelsardo a Cagliari")},
                  "uscito": "2026-12-30", "aggiornato": "2026-12-30",
                  "fonti": [("SardegnaTurismo", "https://www.sardegnaturismo.it/it/pasqua-sardegna-tradizione-autentica"), ("Castelsardo", ST + "eventi/settimana-santa-castelsardo"),
                            ("Alghero", "https://www.sardegnaturismo.it/it/eventi/setmana-santa-lalguer-1"), ("Cagliari", "https://www.sardegnaturismo.it/it/eventi/settimana-santa-cagliari"),
                            ("Iglesias", ST + "node/283766"), ("Oliena", "https://www.sardegnaturismo.it/it/node/269291"),
                            ("Sardegna Live, Sassari", "https://www.sardegnalive.net/in-sardegna/sassari/tutto-pronto-a-sassari-per-i-riti-della-settimana-santa-tra-fede-e-identita-dbdwm609"),
                            ("Sardiniapost", "https://www.sardiniapost.it/culture/misteri-e-devozione-la-sardegna-celebra-la-settimana-santa-con-riti-e-processioni/"),
                            ("L’Unione Sarda", "https://www.unionesarda.it/bella-sardegna/la-settimana-santa-i-riti-della-sardegna-devota-wudt4eto")]},
    "mostre": {"slug": {"it": "mostre-sardegna-2027", "en": "exhibitions-sardinia-2027", "de": "ausstellungen-sardinien-2027", "fr": "expositions-sardaigne-2027", "es": "exposiciones-cerdena-2027"},
               "copertina": {"it": ("Mostre in Sardegna", "Gennaio-giugno 2027", "Sassari, Nuoro, Orani e Cagliari: dove andare e fino a quando"),
                "en": ("Exhibitions in Sardinia", "January-June 2027", "Sassari, Nuoro, Orani and Cagliari: where to go and until when"),
                "de": ("Ausstellungen auf Sardinien", "Januar-Juni 2027", "Sassari, Nuoro, Orani und Cagliari: wohin und bis wann"),
                "fr": ("Expositions en Sardaigne", "Janvier-juin 2027", "Sassari, Nuoro, Orani et Cagliari : où aller et jusqu’à quand"),
                "es": ("Exposiciones en Cerdeña", "Enero-junio de 2027", "Sassari, Nuoro, Orani y Cagliari: adónde ir y hasta cuándo")},
               "uscito": "2026-12-30", "aggiornato": "2026-12-30",
               "fonti": [("Tutankhamon Sassari", "https://tutankhamonsassari.it/"), ("Museo Nivola", "https://museonivola.it/mostra-evento/munari-e-regina-le-affinita-concrete/"),
                         ("Musei Civici di Cagliari", "https://sistemamuseale.museicivicicagliari.it/"), ("Artribune", "https://www.artribune.com/arti-visive/2026/12/mostre-natale-2026-sicilia-sardegna/"),
                         ("Jazzitalia", "https://www.jazzitalia.net/miles-davis-100-listen-to-this-al-palazzo-di-citta-di-cagliari-la-mostra-del-centenario-fino-al-2-maggio-2027/"),
                         ("Sardiniapost", "https://www.sardiniapost.it/culture/nuoro-da-venerdi-al-man-due-nuove-mostre-che-omaggiano-zaza-calzia-e-ugo-la-pietra/"),
                         ("ISRE", "https://www.cronacheturistiche.it/2026/11/26/sardegna-istituto-superiore-regionale-etnografico-di-nuoro-le-mostre-dellautunno/"),
                         ("SardegnaTurismo, Edina Altara", "https://www.sardegnaturismo.it/it/node/1956029")]},
    "lumi": {"slug": {"it": "come-trovare-eventi-sardegna-lumi", "en": "find-events-sardinia-lumi", "de": "veranstaltungen-sardinien-finden-lumi", "fr": "trouver-evenements-sardaigne-lumi", "es": "encontrar-eventos-cerdena-lumi"},
             "copertina": {"it": ("Trova gli eventi in Sardegna", "Gratis, in 5 lingue", "Oggi, nel weekend o nel paese dove sei: come si usa Lumi"),
              "en": ("Find events in Sardinia", "Free, in 5 languages", "Today, this weekend or in the town you’re in: how to use Lumi"),
              "de": ("Was ist los auf Sardinien?", "Gratis, in 5 Sprachen", "Heute, am Wochenende oder in deinem Ort: So nutzt du Lumi"),
              "fr": ("Que faire en Sardaigne ?", "Gratuit, en 5 langues", "Aujourd’hui, ce week-end, près de vous : comment utiliser Lumi"),
              "es": ("Encuentra eventos en Cerdeña", "Gratis, en 5 idiomas", "Hoy, el fin de semana o cerca de ti: cómo se usa Lumi")},
             "uscito": "2026-12-30", "aggiornato": "2026-12-30", "fonti": []},
}

# titolo, descrizione e introduzione dell'elenco, poi le parole attorno agli articoli
# «Luoghi accesi»: titoli, sommari e indirizzi stanno in backend/luoghi.py, perché li legge anche la web app. Solo in italiano finché Lumi non approva le traduzioni.
GUIDE = list(ARTICOLI)
LUOGHI = list(STORIES)
ARTICOLI |= {n: {"slug": {"it": s["slug"]}, "copertina": {"it": (s["title"], NAME, s["summary"])}, "uscito": s["out"], "aggiornato": s["out"], "fonti": []} for n, s in STORIES.items()}

# Sa Mesa: la pagina /sa-mesa (testo in articoli/sa-mesa/it.md) e gli articoli che ci portano. Solo in italiano finché Lumi non approva le traduzioni.
# Nei testi solo quello che la web app fa già: se Sa Mesa cambia, vanno riletti tutti.
MESA = "/sa-mesa"
TAVOLE = ["social-eating", "conoscere-persone", "viaggio-da-soli", "mangiare-insieme"]
ARTICOLI |= {n: {"slug": {"it": slug}, "copertina": {"it": cop}, "uscito": "2027-01-02", "aggiornato": "2027-01-02", "fonti": []} for n, slug, cop in (
    ("social-eating", "social-eating-sardegna", ("Cenare con persone nuove", "Social eating", "In Sardegna: come funziona, chi prenota e chi paga")),
    ("conoscere-persone", "conoscere-persone-sardegna", ("Conoscere persone nuove", "In Sardegna", "Idee concrete, in città e nei paesi")),
    ("viaggio-da-soli", "viaggiare-da-soli-sardegna", ("In Sardegna da soli", "Ma non sempre a cena", "Dove dormire, come muoversi e come trovare compagnia")),
    ("mangiare-insieme", "feste-sardegna-mangiare-insieme", ("Dove si mangia tutti insieme", "Feste in Sardegna", "Da Lula a Muravera, mese per mese")))}

PAROLE = {
    "it": {"titolo": "Articoli sugli eventi in Sardegna", "desc": "Guide alle feste e agli eventi della Sardegna: date, paesi, usanze e consigli prima di partire, con le fonti.",
           "intro": "Le feste della Sardegna raccontate prima che comincino: quando sono, dove andare e che cosa sapere.", "fonti": "Fonti:", "dopo": "Leggi anche",
           "nota": "Gli altri appuntamenti hanno la fonte nella loro pagina su Lumi. I programmi possono cambiare.",
           "altro": "Cerchi altro per gli stessi giorni? Su Lumi trovi gli [eventi in Sardegna](lista:), paese per paese."},
    "en": {"titolo": "Articles on events in Sardinia", "desc": "Guides to Sardinia’s festivals and events: dates, villages, customs and advice before you travel, with sources.",
           "intro": "Sardinia’s festivals, explained before they begin: when they are, where to go and what to know.", "fonti": "Sources:", "dopo": "Read also",
           "nota": "Other events show their source on their own Lumi page. Programmes can change.",
           "altro": "Looking for more on the same days? On Lumi you’ll find [events in Sardinia](lista:), town by town."},
    "de": {"titolo": "Artikel über Veranstaltungen auf Sardinien", "desc": "Wegweiser zu Festen und Veranstaltungen auf Sardinien: Termine, Dörfer, Bräuche und Tipps vor der Fahrt, mit Quellen.",
           "intro": "Sardiniens Feste, erklärt, bevor sie beginnen: wann sie sind, wohin man fährt und was man wissen sollte.", "fonti": "Quellen:", "dopo": "Lies auch",
           "nota": "Bei den übrigen Terminen steht die Quelle auf ihrer Seite bei Lumi. Programme können sich ändern.",
           "altro": "Du suchst noch mehr für dieselben Tage? Auf Lumi findest du die [Veranstaltungen auf Sardinien](lista:), Ort für Ort."},
    "fr": {"titolo": "Articles sur les événements en Sardaigne", "desc": "Guides des fêtes et des événements de Sardaigne : dates, villages, usages et conseils avant de partir, avec les sources.",
           "intro": "Les fêtes de Sardaigne racontées avant qu’elles commencent : quand elles ont lieu, où aller et ce qu’il faut savoir.", "fonti": "Sources :", "dopo": "À lire aussi",
           "nota": "Les autres rendez-vous indiquent leur source sur leur page Lumi. Les programmes peuvent changer.",
           "altro": "Vous cherchez autre chose aux mêmes dates ? Sur Lumi, vous trouverez les [événements en Sardaigne](lista:), commune par commune."},
    "es": {"titolo": "Artículos sobre eventos en Cerdeña", "desc": "Guías de las fiestas y los eventos de Cerdeña: fechas, pueblos, costumbres y consejos antes de salir, con las fuentes.",
           "intro": "Las fiestas de Cerdeña contadas antes de que empiecen: cuándo son, adónde ir y qué hay que saber.", "fonti": "Fuentes:", "dopo": "Lee también",
           "nota": "Las demás citas indican su fuente en su página de Lumi. Los programas pueden cambiar.",
           "altro": "¿Buscas algo más para esos días? En Lumi encuentras los [eventos en Cerdeña](lista:), pueblo a pueblo."},
}


SOCIAL = {
    "it": {"condividi": "Condividi", "copia": "Copia il link", "copiato": "Link copiato", "invito": "Fai girare la voce", "come": "Manda il link a chi verrebbe con te, oppure usa una delle copertine. Nelle storie di Instagram aggiungi l’adesivo Link e incolla l’indirizzo.", "post": "Copertina per un post", "storia": "Copertina per una storia"},
    "en": {"condividi": "Share", "copia": "Copy the link", "copiato": "Link copied", "invito": "Spread the word", "come": "Send the link to someone who’d come with you, or use one of the covers. In an Instagram story, add the Link sticker and paste the address.", "post": "Cover for a post", "storia": "Cover for a story"},
    "de": {"condividi": "Teilen", "copia": "Link kopieren", "copiato": "Link kopiert", "invito": "Weitersagen", "come": "Schick den Link an jemanden, der mitkommen würde, oder nimm eines der Titelbilder. In einer Instagram-Story fügst du den Link-Sticker hinzu und setzt die Adresse ein.", "post": "Titelbild für einen Beitrag", "storia": "Titelbild für eine Story"},
    "fr": {"condividi": "Partager", "copia": "Copier le lien", "copiato": "Lien copié", "invito": "Faites passer le mot", "come": "Envoyez le lien à quelqu’un qui viendrait avec vous, ou utilisez l’une des couvertures. Dans une story Instagram, ajoutez l’autocollant Lien et collez l’adresse.", "post": "Couverture pour une publication", "storia": "Couverture pour une story"},
    "es": {"condividi": "Compartir", "copia": "Copiar el enlace", "copiato": "Enlace copiado", "invito": "Corre la voz", "come": "Envía el enlace a quien vendría contigo o usa una de las portadas. En una historia de Instagram, añade el sticker Enlace y pega la dirección.", "post": "Portada para una publicación", "storia": "Portada para una historia"},
}


def percorso(lang: str, nome: str) -> str:
    return f"{root(lang)}/{FIXED['articles'][lang]}/{ARTICOLI[nome]['slug'][lang]}"


FORMATI = ("link", "post", "storia")


def copertina(nome: str, lang: str, formato: str) -> str:
    """Indirizzo della copertina, disegnata da copertine.py."""
    return f"/img/copertine/{nome}-{lang}-{formato}.jpg"


def lingue(nome: str) -> list:
    return [k for k in LANGS if k in ARTICOLI[nome]["slug"]]


def percorsi(nome: str) -> dict:
    return {k: percorso(k, nome) for k in lingue(nome)}


def _indirizzo(dove: str, lang: str) -> str:
    tipo, _, resto = dove.partition(":")
    if tipo in ("https", "mailto"):
        return dove
    return {"lista": lambda: list_path(lang, resto), "tema": lambda: list_path(lang, THEMES[resto][lang]),
            "evento": lambda: f"{root(lang)}/{ONE[lang]}/{resto}", "articolo": lambda: percorso(lang, resto),
            "quando": lambda: list_path(lang, WHEN[resto][lang]), "pagina": lambda: fixed_path(lang, resto), "mesa": lambda: MESA}[tipo]()


def riga(t: str, lang: str) -> str:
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
            html.append(f"<h{len(livello)}>{riga(t, lang)}</h{len(livello)}>")
        elif b.startswith("|"):
            testa, *corpo = [[c.strip() for c in r.strip("| ").split(" | ")] for r in righe]
            assert all(len(r) == len(testa) for r in corpo), (nome, lang, corpo)
            html.append('<div class="tabella"><table><thead><tr>' + "".join(f"<th>{e(c)}</th>" for c in testa) + "</tr></thead><tbody>\n"
                        + "".join("<tr>" + "".join(f"<td>{riga(c, lang)}</td>" for c in r) + "</tr>\n" for r in corpo) + "</tbody></table></div>")
        elif b.startswith("> "):
            html.append(f'<blockquote class="domanda">{riga(b[2:], lang)}</blockquote>')
        elif re.match(r"- |\d+\. ", b):
            k = "ul" if b.startswith("-") else "ol"
            html.append(f"<{k}>" + "".join(f"<li>{riga(re.sub(r'^(- |[0-9]+[.] )', '', r), lang)}</li>" for r in righe) + f"</{k}>")
        else:
            html.append(f'<p{" class=intro" if i == 0 else ""}>{riga(b, lang)}</p>')
    return titolo[2:], desc[2:], "\n".join(html)
