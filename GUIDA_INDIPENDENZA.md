# Rendere LUMI indipendente da Emergent

Guida passo passo per spostare LUMI su servizi a tuo nome.
Il codice è già pronto nel ramo **`indipendenza`**: qui trovi solo quello che va fatto a mano.

Tempo stimato: 2-3 ore, da fare con calma in uno o due pomeriggi.

---

## Cosa è già stato fatto nel codice

- **Intelligenza artificiale:** non usa più la chiave e la libreria di Emergent, ma una chiave Google Gemini tua (`GEMINI_API_KEY`).
- **Foto caricate:** ora si salvano dentro il tuo database MongoDB (GridFS), senza servizi esterni.
- **Login con Google:** non passa più da Emergent, ma parla direttamente con Google. Va attivato con il passo 5-bis.
- **Password:** tolta "admin123" dai file di test. Le email degli admin ora si impostano con `ADMIN_EMAILS`.
- **Bug corretti:**
  - gli eventi di esempio avevano orari strani (per esempio Museo Sanna alle 01:00): ora seguono la fascia (mattina 10:00, pomeriggio 16:00, aperitivo 19:00, sera 21:00, ora italiana);
  - nel Profilo c'erano due voci "Preferiti": ora ce n'è una sola, quella che mostra sia eventi sia tavoli;
  - "Discover Events in Sardinia", "Events in Sardinia" e "ABOUT US" ora sono tradotti in tutte e 5 le lingue.
- **File di configurazione pronti:** `render.yaml` (server), `frontend/vercel.json` (app web), `.env.example` (elenco delle impostazioni), `backend/scripts/migra_dati.py` (copia dei dati).

---

## Passo 0 — Sicurezza (subito, 5 minuti)

1. Nell'app vai su **Profilo → Cambia password** e cambia la password dell'account admin.
   La vecchia password "admin123" resta comunque leggibile nella cronologia del repository.
2. Su GitHub: **Impostazioni → Danger Zone → Change visibility → Private**.

---

## Passo 1 — Database: MongoDB Atlas (gratis)

1. Vai su **mongodb.com/atlas** e crea un account.
2. Crea un cluster **M0 (Free)** con regione **Frankfurt** o **Milan**.
3. In **Database Access** crea un utente con una password lunga e **salvala** in un posto sicuro.
4. In **Network Access** aggiungi `0.0.0.0/0` (serve perché Render possa collegarsi).
5. In **Connect → Drivers** copia la stringa che inizia con `mongodb+srv://...` e sostituisci `<password>` con la password dell'utente.
   Questa stringa è il tuo **MONGO_URL**: non incollarla in chat né su GitHub.

## Passo 2 — Chiave AI: Google AI Studio (gratis per iniziare)

1. Vai su **aistudio.google.com** ed entra con il tuo account Google.
2. Clicca **Get API key → Create API key**.
3. Copia la chiave: è la tua **GEMINI_API_KEY**.

Costi: c'è un piano gratuito con dei limiti. Se l'app cresce, si paga a consumo (pochi euro al mese per un uso normale).

## Passo 3 — Copiare i dati da Emergent ad Atlas

Il vecchio database è raggiungibile solo dall'interno di Emergent, quindi questa operazione la fa l'agente di Emergent.
Nella chat del progetto su Emergent scrivi (sostituendo la stringa Atlas):

> Prendi il file `backend/scripts/migra_dati.py` dal ramo `indipendenza` del repository GitHub collegato (luminerasardegna-creator/lumineras) e mettilo in `/app/backend/scripts/`. Non modificare nessun altro file. Poi esegui e mostrami l'output completo:
> `cd /app/backend && python scripts/migra_dati.py --da "$MONGO_URL" --db-origine "$DB_NAME" --a "LA_TUA_STRINGA_ATLAS" --db-destinazione lumi --foto-da https://mood-tourism-hub.preview.emergentagent.com --prova`

Con `--prova` vedi solo quanti utenti, eventi e foto ci sono, senza copiare niente. Se i numeri tornano, ripeti il comando **senza** `--prova`.

> Nota: la stringa Atlas passerà dalla chat di Emergent. Finita la copia, puoi cambiare la password dell'utente del database su Atlas e aggiornare MONGO_URL su Render.

## Passo 4 — Server: Render (circa 7 $/mese)

1. Vai su **render.com** e accedi con GitHub.
2. **New + → Blueprint** e scegli il repository `lumineras`, ramo **`indipendenza`**.
3. Render legge `render.yaml` e ti chiede i valori mancanti:
   - `MONGO_URL` → la stringa di Atlas
   - `GEMINI_API_KEY` → la chiave di AI Studio
   - `GOOGLE_API_KEY` / `GOOGLE_CX` → lasciali vuoti se non usi la ricerca eventi con Google
   - `SEED_ADMIN_PASSWORD` → una password nuova e lunga
4. Aspetta che diventi **Live**, poi apri `https://<nome>.onrender.com/api/`: deve comparire `{"app":"LUMI","status":"ok"}`.

Il piano gratuito di Render esiste, ma mette in pausa il server dopo 15 minuti senza visite: la prima apertura diventa lenta e l'importazione automatica degli eventi si ferma. Per un'app pubblica conviene il piano **Starter**.

## Passo 5 — App web: Vercel (gratis)

1. Vai su **vercel.com** e accedi con GitHub.
2. **Add New → Project** e scegli `lumineras`.
3. **Root Directory:** `frontend`. Le impostazioni di build le prende da `vercel.json`.
4. In **Environment Variables** aggiungi:
   - `EXPO_PUBLIC_BACKEND_URL` = l'indirizzo Render del passo 4 (senza `/` finale)
5. In **Settings → Git** imposta come ramo di produzione **`indipendenza`**, poi **Deploy**.

## Passo 5-bis — Login con Google (gratis, 15 minuti)

Finché non completi questo passo il pulsante "Continua con Google" resta nascosto; email e password funzionano sempre.

1. Vai su **console.cloud.google.com**, entra con il tuo account Google e crea un progetto "LUMI".
2. Apri **Google Auth Platform** (schermata di consenso OAuth): nome app "LUMI", la tua email, pubblico **Esterno**. Poi **pubblica** l'app, altrimenti entrano solo gli utenti di prova.
3. In **Client → Crea client** scegli **Applicazione web** e aggiungi sia in "Origini JavaScript autorizzate" sia in "URI di reindirizzamento autorizzati" l'indirizzo dell'app:
   - origine: `https://lumineras-frontend.vercel.app`
   - reindirizzamento: `https://lumineras-frontend.vercel.app/` (con la `/` finale)
4. Copia l'**ID client** (finisce con `.apps.googleusercontent.com`). Non è segreto. Il "client secret" invece non serve.
5. Su **Render** aggiungi `GOOGLE_CLIENT_ID`, su **Vercel** aggiungi `EXPO_PUBLIC_GOOGLE_CLIENT_ID`: stesso valore. Poi rilancia il deploy su Vercel.

Chi era già registrato con Google ritrova il suo account, perché viene riconosciuto dall'email.
Se più avanti usi un dominio tuo, aggiungilo al punto 3.

## Passo 6 — Dominio (facoltativo, circa 10-15 €/anno)

Compra per esempio `lumisardegna.it` (Aruba, Register.it o Namecheap) e collegalo:
- su Vercel (**Settings → Domains**) per l'app: `lumisardegna.it`
- su Render (**Settings → Custom Domain**) per il server: `api.lumisardegna.it`

Poi aggiorna `EXPO_PUBLIC_BACKEND_URL` su Vercel con il nuovo indirizzo del server.

## Passo 7 — Prova e passaggio definitivo

Prova sul nuovo indirizzo: login, elenco eventi, mappa, creazione di un tavolo, assistente AI, caricamento di una foto evento.
Se tutto funziona, dal ramo `indipendenza` si crea una "pull request" verso `main` e si unisce.

---

## Da fare più avanti

- **App sugli store** (Play Store / App Store): si fa dopo, con Expo EAS. Servono un account Google Play (25 $ una tantum) e un account Apple Developer (99 $/anno).
