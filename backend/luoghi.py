"""«Luoghi accesi», the stories of the site: title, summary and address in one place (no database here).

Used by sito/articoli.py (the full stories, on luminerasardegna.it) and by server.py (cards of the web app, which open the site).
The full texts are in sito/articoli/<name>/it.md. Italian only until the owner approves the translations.
A new story: an entry here, its it.md, then `python3 sito/copertine.py <name>` and `python3 sito/genera.py`."""

NAME = "Luoghi accesi"
MOTTO = "Storie e pratiche di chi rigenera il territorio"
PATH = "/luoghi-accesi"

# name of the folder in sito/articoli -> title, summary, address, minutes to read, day of publication
STORIES = {
    "luoghi-accesi": {"title": "Un luogo è acceso quando qualcuno lo abita", "slug": "luoghi-accesi", "minutes": 2, "out": "2027-01-01",
                      "summary": "Perché Lumi parte da chi abita: i fuochi di Nuoro, le finestre spente e il viaggio più corto."},
    "turista-a-casa-tua": {"title": "Quando sei stato turista a casa tua?", "slug": "turista-a-casa-tua", "minutes": 2, "out": "2027-01-01",
                           "summary": "I sardi sono i primi a viaggiare in Sardegna. Eppure il paese accanto spesso non lo conosciamo."},
    "sostenibile-non-basta": {"title": "Sostenibile non basta più", "slug": "sostenibile-non-basta", "minutes": 2, "out": "2027-01-01",
                              "summary": "Una parola che va bene per tutto non dice più niente. Tre esempi e cinque impegni."},
}


def cards(lang: str) -> list:
    """What the web app shows. Empty in the languages that have no stories yet."""
    if lang != "it":
        return []
    return [{"title": s["title"], "summary": s["summary"], "minutes": s["minutes"], "url": f"https://luminerasardegna.it/articoli/{s['slug']}"} for s in STORIES.values()]
