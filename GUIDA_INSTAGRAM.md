# Eventi dai profili Instagram dei locali

Stato: **fase 1, prova con 5 locali**. Gli eventi letti restano nella pagina di prova e non vanno su Lumi.

## Preparazione (una volta sola)

Nomi dei menu presi dalla documentazione Meta il 2 gennaio 2027. Meta può mostrarli in modo un po' diverso.

**Instagram e Meta**
1. Instagram, profilo @luminerasardegna: passa all'account **professionale**, se non lo è già.
2. Apri business.facebook.com e crea un **portfolio business**, se non c'è già.
3. Apri developers.facebook.com/apps/creation e crea l'app "Lumi Eventi".
4. Scegli il caso d'uso **Manage messaging & content on Instagram**.
5. Collega l'app al portfolio business.
6. Nell'app apri **Use cases → Manage messaging & content on Instagram → Customize → API setup with Unified login**.
7. Premi **Create new configuration**. Come scadenza del token scegli **mai** (never), se c'è.
8. In **Edit permissions** controlla che ci siano `instagram_basic` e `instagram_manage_insights`.
9. In **Redirect URL** scrivi `https://lumi.luminerasardegna.it` e salva.
10. In **Generate access tokens** premi **Add account** e invita @luminerasardegna.
11. Su instagram.com accetta l'invito: **Impostazioni → Permessi sito web → App e siti web → Inviti tester**.
12. Torna su Meta, premi **Generate token** e copialo. Si vede una volta sola: non incollarlo in chat.

**Render**

13. Apri **lumi-backend → Environment** e aggiungi `INSTAGRAM_TOKEN` con il token copiato.
14. Premi **Save changes**.

**Lumi**

15. Apri **Admin → Prova Instagram** e premi **Avvia la prova**.
16. Per gli eventi senza risposta: **Apri il post**, poi **Giusto** o **Sbagliato**.

## Se qualcosa non va

| Messaggio | Cosa fare |
|---|---|
| Token non valido | Ripeti i passaggi 12-14 |
| Meta non dà il permesso | Meta chiede altri permessi o la revisione dell'app: fermarsi e decidere |
| Non trovo l'ID del nostro account | Aggiungi su Render `INSTAGRAM_USER_ID` |
| Profilo non leggibile | Il profilo è personale, privato, rinominato o con limite di età |
| Letture AI finite per oggi | Riavvia la prova il giorno dopo |

## Impostazioni su Render

- `INSTAGRAM_ON` = `0` spegne questa funzione. Il resto di Lumi continua.
- `INSTAGRAM_AI_DAILY` = letture AI al giorno (100 se manca).
- `INSTAGRAM_API_VERSION` = versione di Meta (v27.0 se manca).

## Regole

- Solo API ufficiale di Meta (Business Discovery). Nessuno scraping.
- Si salvano i dati dell'evento, l'identificativo e il link del post. Mai testo del post, foto o commenti.
- La fase 2 parte con almeno 3 profili leggibili su 5 e 9 eventi giusti su 10, su almeno 10 eventi.

Codice: `backend/instagram.py`, `frontend/app/admin-instagram.tsx`, `backend/tests/test_instagram.py`.
