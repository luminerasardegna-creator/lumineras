# Sito luminerasardegna.it

`python3 sito/genera.py` ricrea la cartella `sito/pubblico`, che è quella da pubblicare. Non si modifica a mano.

- `testi.py`: i testi delle pagine Chi siamo, Feste, Pubblica, nelle cinque lingue.
- `articoli.py` e `articoli/`: gli articoli, un file per lingua. Per un articolo nuovo: i cinque file .md, una voce in `ARTICOLI` e poi `python3 sito/copertine.py nome` (serve Chrome).
- Sa Mesa: la pagina `/sa-mesa` (`articoli/sa-mesa/it.md`, `fai_mesa()` in `genera.py`) e i suoi articoli (`TAVOLE` in `articoli.py`), solo in italiano. Descrivono la web app: se Sa Mesa cambia, vanno aggiornati.
- Trattini accesi sulla cartina della home: dati da `rete()` in `aziende.py`, disegno in `sito.js` e, per la web app, in `frontend/src/island/net.ts`. Le aziende con una proposta (`proposte.json`) o un evento in comune sono legate da puntini.
- `kit_partner.py`: per ogni azienda prepara anteprima, post Instagram, email e WhatsApp. I banner «Partner di Lumi» sono in `img/partner/`.
- `aziende.py`, `aziende.js`: le aziende (`/aziende` e una pagina ciascuna). I dati sono in `frontend/src/data/aziende.json`, gli stessi della web app.
- `origine/`: la home, la privacy e le regole. `data/`, `img/`, `fonts/`, `sito.js`, `stile.css`: usati dalla home.
- Le pagine degli eventi (`/eventi`, `/evento/…` e traduzioni) le scrive il backend: `backend/seo.py` e `backend/seo_layout.py`. `vercel.json` le collega al dominio.
- `condividi.js`: tasti Condividi di articoli ed eventi. Le copertine degli eventi (`/copertine/…`: link, post e storia) le disegna il backend al momento, in `backend/event_covers.py`.

## Mettere online
1. Prima il backend (Render) e la web app: senza, `/eventi` non risponde. Prova: `https://lumi-backend-w4ic.onrender.com/api/pagine/it/lista`.
2. Poi il sito: su Vercel il progetto `sito-lumineras` va collegato a questo repository con Root Directory `sito/pubblico`, nessun comando di build. In alternativa si trascina la cartella `sito/pubblico`.
3. Infine Google Search Console e Bing Webmaster Tools: verificare il dominio e inviare `https://luminerasardegna.it/sitemap.xml` e `https://luminerasardegna.it/sitemap-eventi.xml`.

**Il sito si pubblica solo da qui**: modifica in `sito/`, `python3 sito/genera.py`, push su `indipendenza`. Niente `vercel deploy` di altre copie: il push successivo le cancellerebbe.

## Grafica scelta da Lumi, da non cambiare
- Solo due font: Big Shoulders per titoli e scritta, Spline Sans Mono per tutto il resto. Niente Poppins.
- `img/app-xx.webp`: la schermata della web app, una per lingua, 780x1400. Quando cambia, aumentare `?v=` in `pulisci()`.
- Le aziende possono avere foto proprie (`img/aziende/`), date da loro: lo ha deciso Lumi il 2/1/2027.
- Niente foto o locandine di altri (scelta di Lumi, 31/12/2026): gli eventi si mostrano solo con le scritte. Restano le copertine da condividere, disegnate da noi.
- `origine/lingua.html`: alla prima visita apre la home nella lingua del telefono.

Le date delle feste in `testi.py` vanno riviste ogni anno.

## Zone, weekend e indirizzi (1 gennaio 2027)

- I testi delle cinque zone, del weekend, del calendario e delle schede sono in `backend/seo_zones.py`, in cinque lingue.
- Gli indirizzi corti italiani (`/eventi-weekend-sardegna`, `/eventi-sassari`, `/concerti-sardegna`...) sono in `FLAT` di `backend/seo_layout.py`. I vecchi ci portano con un redirect scritto da `genera.py`: non toglierli.
- Una scheda resta a `/evento/<nome>/<id>`. `/eventi/<nome>-<paese>` porta alla scheda. Le feste finite restano online e portano all'edizione nuova quando c'è; gli altri eventi, dopo 30 giorni, portano alla pagina del paese.
- `/link` è la pagina per la bio di Instagram. Il badge per gli organizzatori è `img/badge-<lingua>.png`.

## Ordine del sito (gennaio 2027, chiesto da Lumi)

- Home: logo, mappa, ricerca, cinque zone, «Come funziona Lumi», poi Sa Mesa, Manifesto e inviti. Niente elenco di eventi: «Cerca» ed «Eventi» aprono la pagina degli eventi.
- Ricerca: il modulo è `search_box()` in `backend/seo_layout.py` (parole in `SEARCH`), il comportamento è `ricerca.js`, l'aspetto `ricerca.css`; valgono per home e pagina eventi. I filtri stanno nell'indirizzo: `?q=&cosa=&dove=&quando=&giorno=`.
- Fondo pagina: `footer()` in `backend/seo_layout.py` e `fondo.css`, uguale ovunque. I gruppi (Eventi, Lumi, Articoli, Zone, Categorie) si aprono e si chiudono con + e −; gli articoli arrivano da `backend/articoli_menu.json`, scritto da `genera.py`: va messo nel commit insieme al resto. Menu color vino, l'unico elemento di quel colore in alto e in basso.
- `zone.json`: confini delle cinque zone, ricavati dai comuni di `backend/comuni.py`.
- `LUOGHI` in `backend/seo_layout.py` accende la voce «Luoghi accesi» nel menu e nel fondo pagina, solo in italiano.
- `tavolata.py`: il disegno di Sa Mesa (tavola apparecchiata a linee, stile scelto da Lumi il 2/1/2027), per la home (`img/sa-mesa.webp`) e per la copertina dei tavoli condivisi (`backend/static/story/sa-mesa.png`, usata da `_render_mesa_card` in `backend/server.py`). Dopo una modifica: `python3 sito/tavolata.py`, poi `genera.py`.
- `video/`: il reel «Come funziona Lumi», compresso. Se esiste `come-funziona-<lingua>.mp4` la pagina lo mostra, altrimenti resta l'immagine del telefono.

## Modifiche dal controllo UX (2 gennaio 2027, approvate da Lumi)

- Menu: le stesse cinque voci della home (Mappa, Eventi, Partner, Sa Mesa, Manifesto), poi Zone, Categorie e, in italiano, Luoghi accesi. Il weekend è tra le scorciatoie in cima agli elenchi (`shortcuts()` in `backend/seo.py`).
- Elenchi: schede affiancate sul computer, numero del giorno grande, al massimo sei eventi per gruppo e poi «Mostra altri» (`FIRST` e `FIRST_DAYS`).
- «Segnala un evento»: su tutte le pagine solo il "+" rosa; il primo tocco apre la scritta, il secondo porta al modulo (`piu.js`, `piu.css`). Niente pulsante largo: lo ha chiesto Lumi il 2/1/2027.
- `404.html`: la pagina degli indirizzi che non esistono, nelle cinque lingue (`fai_404()` in `genera.py`).
- Ricerca: con un errore di battitura propone il paese giusto (`forse()` in `ricerca.js`, `frontend/src/town-guess.ts` nella web app).
