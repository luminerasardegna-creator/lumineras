# Sito luminerasardegna.it

`python3 sito/genera.py` ricrea la cartella `sito/pubblico`, che è quella da pubblicare. Non si modifica a mano.

- `testi.py`: i testi delle pagine Chi siamo, Feste, Pubblica, nelle cinque lingue.
- `articoli.py` e `articoli/`: gli articoli, un file per lingua. Per un articolo nuovo: i cinque file .md, una voce in `ARTICOLI`, una figura in `copertine.py` e poi `python3 sito/copertine.py nome` (serve Chrome).
- `origine/`: la home e la privacy. `data/`, `img/`, `fonts/`, `sito.js`, `stile.css`: usati dalla home.
- Le pagine degli eventi (`/eventi`, `/evento/…` e traduzioni) le scrive il backend: `backend/seo.py` e `backend/seo_layout.py`. `vercel.json` le collega al dominio.

## Mettere online
1. Prima il backend (Render) e la web app: senza, `/eventi` non risponde. Prova: `https://lumi-backend-w4ic.onrender.com/api/pagine/it/lista`.
2. Poi il sito: su Vercel il progetto `sito-lumineras` va collegato a questo repository con Root Directory `sito/pubblico`, nessun comando di build. In alternativa si trascina la cartella `sito/pubblico`.
3. Infine Google Search Console e Bing Webmaster Tools: verificare il dominio e inviare `https://luminerasardegna.it/sitemap.xml` e `https://luminerasardegna.it/sitemap-eventi.xml`.

Le date delle feste in `testi.py` vanno riviste ogni anno.
