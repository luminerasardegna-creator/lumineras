#!/usr/bin/env python3
"""Rebuilds public/sentieri.json, the trails found by the search of LUMI: python3 frontend/scripts/sentieri.py
Source: sardegnasentieri.it (Agenzia Forestas, Regione Sardegna). Only name, number, town, length, climb, time and
link: texts, photos and GPS tracks stay on their site. Their data is CC BY-NC-SA: always name the source."""
import json, re, sys, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "backend"))
from comuni import COMUNI_POS  # noqa: E402

API = "https://www.sardegnasentieri.it/wp-json/wmwp/v1/tracks?"
OUT = Path(__file__).parent.parent / "public" / "sentieri.json"
LISTS = [("sentieri", "s"), ("itinerari", "i"), ("cammini", "c")]

# areas people search for -> towns of the trails
ZONES = {
    "supramonte": "Oliena,Orgosolo,Dorgali,Urzulei,Baunei", "golfo di orosei": "Dorgali,Baunei,Orosei",
    "gennargentu": "Desulo,Fonni,Arzana,Villagrande Strisaili,Aritzo,Tonara", "montalbo": "Lodè,Lula,Siniscola",
    "ogliastra": "Arzana,Baunei,Cardedu,Elini,Gairo,Ilbono,Jerzu,Lanusei,Loceri,Osini,Perdasdefogu,Talana,Tertenia,Triei,Ulassai,Urzulei,Ussassai,Villagrande Strisaili",
    "gallura": "Arzachena,Budoni,Calangianus,Monti,Padru,Sant'Antonio di Gallura,Santa Teresa Gallura,Tempio Pausania",
    "barbagia": "Aritzo,Austis,Belvì,Bitti,Desulo,Fonni,Gadoni,Gavoi,Lodine,Mamoiada,Meana Sardo,Nuoro,Oliena,Ollolai,Olzai,Orani,Orgosolo,Ovodda,Sadali,Sarule,Seui,Seulo,Teti,Tiana,Tonara,Esterzili",
    "mandrolisai": "Atzara,Ortueri,Sorgono,Meana Sardo", "baronia": "Galtellì,Irgoli,Lodè,Onanì,Orosei,Siniscola,Torpè",
    "goceano": "Anela,Bono,Bottidda,Bultei,Burgos,Esporlatu,Illorai", "nurra": "Stintino", "planargia": "Bosa",
    "sulcis iglesiente": "Arbus,Buggerru,Carbonia,Carloforte,Domusnovas,Fluminimaggiore,Gonnesa,Iglesias,Masainas,Musei,Narcao,Nuxis,Santadi,Tratalias,Villamassargia,Villaperuccio",
    "sarrabus gerrei": "Armungia,Ballao,Burcei,Castiadas,Muravera,San Nicolò Gerrei,San Vito,Villasalto",
    "costa verde": "Arbus", "capo testa": "Santa Teresa Gallura", "isola di san pietro": "Carloforte",
}
# places named in the description of a trail (searched on their site), kept only for the towns where they are
NAMED = {
    "limbara": "Tempio Pausania,Berchidda,Calangianus", "sette fratelli": "Sinnai,Burcei,Castiadas,Quartu Sant'Elena",
    "marganai": "Iglesias,Domusnovas,Fluminimaggiore", "linas": "Gonnosfanadiga,Villacidro,Domusnovas,Fluminimaggiore",
    "cala luna": "Dorgali,Baunei,Urzulei", "gorropu": "Dorgali,Urzulei,Orgosolo", "tiscali": "Dorgali,Oliena", "lanaitho": "Oliena,Dorgali",
    "ortobene": "Nuoro", "corrasi": "Oliena", "punta la marmora": "Desulo,Arzana,Fonni,Villagrande Strisaili", "bruncu spina": "Fonni,Desulo",
    "montarbu": "Seui,Ussassai", "perda liana": "Gairo,Seui,Arzana", "piscinamanna": "Pula,Villa San Pietro",
    "cascata": "", "grotta": "", "nuraghe": "", "miniera": "", "foresta": "", "spiaggia": "", "lago": "", "tomba dei giganti": "", "domus de janas": "",
}
ROUTES = {"CMSB": ("Santa Barbara", "cammino minerario di santa barbara cmsb"), "C100T": ("100 Torri", "cammino 100 cento torri c100t"),
          "CSJ": ("Santu Jacu", "cammino di santu jacu san giacomo csj")}
NO_TOWN = re.compile(r"^R\d+$")     # a few towns come as OpenStreetMap numbers


def page(**q):
    url = API + urllib.parse.urlencode({"lang": "it", **q})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (trail list)"}), timeout=40) as r:
                d = json.load(r)
            time.sleep(0.3)
            return d
        except Exception:
            if attempt == 3:
                raise
            time.sleep(3)


def everything(**q):
    first = page(**q)
    items = list(first["items"])
    for n in range(2, first["pages"] + 1):
        items += page(**q, pg=n)["items"]
    assert len({x["id"] for x in items}) == first["total"], (q, len(items), first["total"])
    return items


def clean(title):
    """"CMSB – TAPPA 13: DA SU MANNAU A SAN BENEDETTO" -> "Santa Barbara, tappa 13: da Su Mannau a San Benedetto"."""
    t = re.sub(r"\s+", " ", re.sub(r"\bGPX\b", "", title)).strip()
    words = ""
    for code, (name, kw) in ROUTES.items():
        m = re.match(rf"{code}\s*[-–]?\s*", t)
        if m:
            t, words = t[m.end():], kw
            if re.search(r"[A-Z]{4}", t):
                t = re.sub(r"[^\W\d_]+", lambda w: w[0].lower() if w[0].lower() in ("da", "a", "ad", "tappa") else w[0].capitalize(), t)
            t = re.sub(r"\bdella Miniere", "delle Miniere", t)
            t = f"{name}, {t[0].lower() + t[1:]}"
    return t, words


def minutes(s):
    h, m = re.search(r"(\d+) h", s), re.search(r"(\d+) min", s)
    return (int(h[1]) * 60 if h else 0) + (int(m[1]) if m else 0)


def main():
    rows, by_id = [], {}
    for grid, kind in LISTS:
        for x in everything(grid=grid):
            town, km, up, dur = x["meta"]
            town = "" if NO_TOWN.match(town) else town
            title, words = clean(x["title"])
            closed = (x.get("badge") or {}).get("key") == "walkability-status-0"
            num = lambda s: float(re.sub(r"[^\d,]", "", s).replace(",", ".") or 0)
            row = {"k": kind, "t": title, "n": x.get("code") or "", "c": town, "km": num(km), "up": int(num(up)), "m": minutes(dur),
                   "u": x["url"].split("sardegnasentieri.it/")[1].strip("/"), "x": int(closed), "w": {words} if words else set()}
            row["w"] |= {z for z, towns in ZONES.items() if town in towns.split(",")}
            rows.append(row)
            by_id[x["id"]] = row
        for word, towns in NAMED.items():
            for x in everything(grid=grid, q=word):
                row = by_id.get(x["id"])
                if row and (not towns or row["c"] in towns.split(",")):
                    row["w"].add(word)
    rows.sort(key=lambda r: (r["t"].lower(), r["u"]))
    for r in rows:
        r["w"] = " ".join(sorted(r["w"]))
    # position of every town: "near Cagliari" when a town has few trails of its own
    towns = {name: [round(la, 2), round(lo, 2)] for name, (_, la, lo) in COMUNI_POS.items()}
    out = {"date": date.today().isoformat(), "towns": towns, "items": [[r[k] for k in ("k", "t", "n", "c", "km", "up", "m", "u", "x", "w")] for r in rows]}
    text = json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("],[", "],\n[")
    OUT.write_text(text + "\n", encoding="utf-8")
    print(len(rows), "trails,", len(text) // 1024, "KB")


if __name__ == "__main__":
    main()
