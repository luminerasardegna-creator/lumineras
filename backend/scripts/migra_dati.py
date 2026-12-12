"""Copia tutti i dati di LUMI dal vecchio database (Emergent) al nuovo (MongoDB Atlas).

Cosa fa:
  1. copia ogni collezione (utenti, eventi, tavoli, preferiti, ...) nel nuovo database;
  2. scarica le foto caricate (indirizzi "/api/files/...") dal vecchio server
     e le salva nel nuovo database (GridFS), così restano visibili.

Si può rilanciare più volte senza creare doppioni (aggiorna invece di duplicare).

Uso (da far eseguire all'agente di Emergent, dove il vecchio database è raggiungibile):

    cd /app/backend
    python scripts/migra_dati.py \
        --da "$MONGO_URL" --db-origine "$DB_NAME" \
        --a "mongodb+srv://...atlas..." --db-destinazione lumi \
        --foto-da https://mood-tourism-hub.preview.emergentagent.com

Aggiungi --prova per vedere cosa verrebbe copiato senza scrivere nulla.
Quando il nuovo server su Render è online, rilancia con
    --nuovo-server https://<nome>.onrender.com
per far puntare i link delle foto al nuovo server.
"""
import argparse
import sys

import requests
from pymongo import MongoClient, ReplaceOne
import gridfs

FILES_PREFIX = "/api/files/"


def find_file_paths(value, found):
    """Raccoglie le foto caricate: sia "/api/files/..." sia "https://vecchio-server/api/files/..."."""
    if isinstance(value, str):
        if FILES_PREFIX in value and (value.startswith(FILES_PREFIX) or value.startswith("http")):
            found.add(value.split(FILES_PREFIX, 1)[1].split("?")[0])
    elif isinstance(value, dict):
        for v in value.values():
            find_file_paths(v, found)
    elif isinstance(value, list):
        for v in value:
            find_file_paths(v, found)


def replace_base(value, old, new):
    """Sostituisce l'indirizzo del vecchio server con quello nuovo in tutti i testi."""
    if isinstance(value, str):
        return value.replace(old, new) if old in value else value
    if isinstance(value, dict):
        return {k: replace_base(v, old, new) for k, v in value.items()}
    if isinstance(value, list):
        return [replace_base(v, old, new) for v in value]
    return value


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--da", required=True, help="MONGO_URL del vecchio database")
    ap.add_argument("--db-origine", required=True)
    ap.add_argument("--a", required=True, help="MONGO_URL del nuovo database (Atlas)")
    ap.add_argument("--db-destinazione", default="lumi")
    ap.add_argument("--foto-da", default="", help="indirizzo del vecchio server, per scaricare le foto")
    ap.add_argument("--nuovo-server", default="",
                    help="indirizzo del nuovo server (es. https://lumi-backend.onrender.com): "
                         "i link alle foto vengono aggiornati da --foto-da a questo indirizzo")
    ap.add_argument("--prova", action="store_true", help="non scrive nulla, mostra solo i numeri")
    args = ap.parse_args()

    src = MongoClient(args.da)[args.db_origine]
    dst_client = MongoClient(args.a)
    dst = dst_client[args.db_destinazione]
    dst_client.admin.command("ping")  # errore subito se la stringa Atlas è sbagliata

    old_base = args.foto_da.rstrip("/")
    new_base = args.nuovo_server.rstrip("/")
    file_paths = set()
    links_updated = 0
    for name in sorted(src.list_collection_names()):
        if name.startswith("system.") or name.startswith("files."):
            continue
        docs = list(src[name].find({}))
        for i, d in enumerate(docs):
            find_file_paths(d, file_paths)
            if old_base and new_base:
                nd = replace_base(d, old_base, new_base)
                if nd != d:
                    links_updated += 1
                    docs[i] = nd
        print(f"  {name}: {len(docs)} documenti")
        if args.prova or not docs:
            continue
        ops = [ReplaceOne({"_id": d["_id"]}, d, upsert=True) for d in docs]
        for i in range(0, len(ops), 500):
            dst[name].bulk_write(ops[i:i + 500], ordered=False)
        # ricrea gli indici (escluso quello predefinito su _id)
        for idx_name, info in src[name].index_information().items():
            if idx_name == "_id_":
                continue
            keys = info.pop("key")
            info.pop("v", None)
            info.pop("ns", None)
            try:
                dst[name].create_index(keys, name=idx_name, **info)
            except Exception as e:
                print(f"    indice {idx_name} non ricreato: {e}")

    if new_base:
        print(f"Documenti con link aggiornati al nuovo server: {links_updated}")
    print(f"Foto da copiare: {len(file_paths)}")
    if args.prova or not file_paths:
        return
    if not args.foto_da:
        print("ATTENZIONE: manca --foto-da, le foto non sono state copiate.")
        return
    fs = gridfs.GridFSBucket(dst, bucket_name="files")
    base = args.foto_da.rstrip("/")
    ok = fail = 0
    for path in sorted(file_paths):
        if dst["files.files"].find_one({"filename": path}):
            ok += 1
            continue
        try:
            r = requests.get(f"{base}{FILES_PREFIX}{path}", timeout=60)
            r.raise_for_status()
            fs.upload_from_stream(path, r.content,
                                  metadata={"content_type": r.headers.get("Content-Type", "image/jpeg")})
            ok += 1
        except Exception as e:
            fail += 1
            print(f"    foto non copiata {path}: {e}")
    print(f"Foto copiate: {ok}, non riuscite: {fail}")
    if fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
