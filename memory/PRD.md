# LUMI — Product Requirements Document

## Overview
**LUMI** is a mobile app (Expo React Native) that connects residents and tourists in Sardinia via **mood-based, last-minute experiential tourism** — replacing the traditional calendar model.

## Core Features (MVP)
1. **Mood-based Discovery** — Feed of last-minute events filtered by 4 moods: Tradizione & Cultura, Wild & Active, Enogastronomia, Nightlife.
2. **Interactive Geolocated Map** — OpenStreetMap (Leaflet in WebView) with mood-colored pins, user location, radius selector (10/30/50/100 km).
3. **Event Detail + Nearby POIs** — Beaches, coves, restaurants within 15km form a "Last-Minute Itinerary".
4. **Quick Event Submission (<60s)** — Nominatim autocomplete address, day-of-week card row, time preset pills (Mattina / Pomeriggio / Aperitivo / Sera / Tutto il giorno), max-2 mood chips, conditional price/ticket fields.
5. **Automatic Translation IT → EN / DE** — Background via Emergent LLM (Gemini 2.5 flash-lite).
6. **Custom JWT Authentication** — bcrypt hashed passwords, roles: tourist / promoter / admin.
7. **Admin Moderation Panel** — Approve or reject pending events.
8. **Multilanguage UI** — IT / EN / DE toggle in profile.

## Tech
- **Backend:** FastAPI, MongoDB (motor), JWT + bcrypt, emergentintegrations (Gemini for translations), Haversine geo query, Nominatim proxy.
- **Frontend:** Expo Router, expo-image, expo-linear-gradient, expo-location, react-native-webview (Leaflet map), Plus Jakarta Sans via expo-font.
- **Storage:** SecureStore (mobile) / localStorage (web) for JWT and language.

## Endpoints (`/api` prefix)
- Auth: `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- Moods: `GET /moods`
- Events: `GET /events?lat&lon&radius_km&mood_id&when`, `GET /events/{id}`, `POST /events`, `GET /events/{id}/nearby-pois`
- Geo: `GET /geo/search?q` (Nominatim proxy)
- Admin: `GET /admin/events/pending`, `POST /admin/events/{id}/moderate`

## Seeded Data
- 4 moods
- 8 POIs across Sardinia (Alghero, Stintino, Baunei)
- 8 demo events in Alghero, Sassari, Cagliari, Olbia, Tempio, Torralba
- Admin (`admin@lumi.app`) + demo tourist

## Business Enhancement
Ticket click-through (Linking) opens external ticketing URLs — a natural affiliate/commission entry point for LUMI monetization.

## Session Additions (fork)
- **Full multilingual site (IT / EN / DE / FR / ES)** — UI strings, event titles/descriptions, moods, badge levels, sustainability tips/articles and the Green Leaderboard are all localized. Event content auto-translated IT→EN/DE/FR/ES in background via Emergent LLM (`gemini-3-flash-preview`). Startup backfill translates any events missing a language.
- **Visible language switcher** — globe button in the Discover header (`lang-switcher-btn`) opens a modal with all 5 languages; Profile also has a 5-language selector.
- **Automatic site event importer** — background scheduler (every 12h) + admin manual trigger (`POST /api/admin/import-sites/run`, status `GET /api/admin/import-sites/status`). Scrapes Sardegna Turismo, Turismo Sassari, Hello Olbia, Salude & Trigu: extracts detail links, parses JSON-LD `Event` or AI-extracts, geocodes (Nominatim), dedupes, and PUBLISHES directly (status=approved) + translates. Note: Hello Olbia and Salude & Trigu are currently unreachable server-side (bot protection) so yield 0.
- **Emergent Google login** — `POST /api/auth/session` exchanges an Emergent `session_id`, upserts the user by email (role: tourist), and returns a LUMI JWT so Google users work identically to email/password across the app. "Continua con Google" button on the auth screen (`auth-google`). Coexists with email/password.
- **Auto-translation indicator** — event cards + detail show a small "Traduzione automatica" badge when displaying a machine-translated language.
- **Expanded event importer** — now 10 sources incl. Spettacoli Sardegna, Sagritaly, Il Tacco di Bacco (San Pantaleo), BoxOffice Sardegna (concerto/teatro/danza/festival), and **iCal import** for Salude & Trigu from an uploaded .ics. ~105 events published. Fixed a naive/aware datetime bug in `_import_one`. Some sources remain unreachable server-side (helloolbia, algheroturismo, santateresa, paradisola, insardegnacondani — network block / SiteGround captcha).
- **Map screen** — List/Map toggle + mood-category checkbox filters + radius pills; list rows open event detail.
- **Onboarding intro** — first-launch landing page (`/intro`) with logo, "Lumi" (Dosis 800), the "what is Lumi" tagline (Amiri italic) and mission; gated via `lumi_intro_seen`. Also reachable as `/missione` from Profile.
- **Category labels** — mood chips on Discover & Map render as stacked UPPERCASE two-line labels (e.g. TRADIZIONE / CULTURA).
- **Map radius** — options up to 500km (30/100/200/300/500) to cover all Sardinia.
- **Event mood classifier** — refined `_guess_moods`: concerts/theatre/dance/jazz → Culture; Nightlife only for explicit party/DJ terms. All events re-tagged.

### Pending (needs user input / constraints)
- Sa Mesa: restaurant name verification + auto restaurant photo → Google Places needs a paid API key; keyless alternative is OSM/Nominatim (no real Google photo). Awaiting decision.
- Sa Mesa: add-to-calendar + 1-week booking reminder → needs `expo-calendar` (installed) and a native build to test.
- "Luoghi da scoprire" (musei/archeologia/natura/parchi): source sites blocked; need data file or reachable source.

### Session Additions (fork 2)
- **Sa Mesa OSM restaurant search** — `create-mesa.tsx` now has a debounced name search field backed by `GET /api/restaurants/search?q=&lat=&lon=` (Nominatim, free OSM). Returns exact place name + address + coords; user selects a result (shown in a green "selected" box) or picks from the nearby list. i18n keys added (it/en/de/fr/es): mesa_search_restaurant, mesa_search_ph, mesa_nearby, mesa_no_results.
- **Admin .ics calendar import** — new block in `admin.tsx` (testID `ical-import-box`) lets admin paste raw `.ics` text and import via `POST /api/admin/import-ical` (published as approved). Built for Salude & Trigu whose live feed is CAPTCHA-blocked. Backend refactored: `_import_ical` now delegates to reusable `_import_ical_text`.
- **Admin blocked-site guidance** — the AI social import hint now instructs admins to paste page TEXT for CAPTCHA-blocked sites (Alghero Turismo, Hello Olbia).

### Session Additions (fork 2b)
- **Sa Mesa distance filter** — `(tabs)/mesa.tsx` now requests location and sends `lat/lon/radius_km` to `GET /api/mesa`; backend computes `distance_km` and sorts nearest-first. Radius pills [30/100/200/300/500]km (testID `mesa-radius-<r>`), default 100.
- **OSM static map previews** — new `src/components/OsmMapPreview.tsx` renders a single free OpenStreetMap tile with a pin placed at the exact fractional coordinate (no API key). Used as a 56px thumbnail on Sa Mesa cards and a 160px banner on the Sa Mesa detail. (staticmap.openstreetmap.de and Wikimedia static maps are unreachable/403; single-tile approach is reliable.)
- **Sa Mesa add-to-calendar** — `mesa/[id].tsx` "Aggiungi al calendario" button (testID `mesa-add-calendar`) uses `expo-calendar` to create the reservation with alarms at -1 week and -2h. Full permission flow (check→request→Open Settings on denial). NATIVE ONLY — shows an info alert on web. app.json: added expo-calendar plugin + iOS NSCalendars usage descriptions + Android READ/WRITE_CALENDAR.
- **Admin .ics file picker** — `admin.tsx` "Carica file .ics dal telefono" (testID `ical-pick-btn`) via `expo-document-picker`; reads the file text and auto-imports through `POST /api/admin/import-ical`. Pasting still supported.

### Session Additions (fork 2c)
- **Custom reminder** — Sa Mesa detail reminder selector (1 giorno / 3 giorni / 1 settimana, testID `reminder-1`/`-3`/`-7`, default 7) drives the expo-calendar alarm offset (`-days*24*60` min, plus a -2h alarm).
- **Interactive Sa Mesa map** — `(tabs)/mesa.tsx` has a List/Mappa toggle (testID `mesa-toggle-list`/`mesa-toggle-map`); the map (testID `mesa-map`) is a Leaflet WebView (native) / `LumiWebMap` iframe (web) with bordeaux restaurant pins; tapping a pin opens the table detail.
- **Share table** — Sa Mesa detail "Condividi" button (testID `mesa-share-btn`) uses RN `Share` (native) and `navigator.share`→WhatsApp fallback (web).
- **Real venue photo** — backend `GET /api/place/photo?lat=&lon=&name=` returns a real Wikimedia (it.wikipedia geosearch → pageimages) photo when available (UA must include a URL to satisfy Wikimedia policy). `create_mesa` stores it as `restaurant_image`; detail lazily fetches for older tables. Shown as a banner (detail) and card thumbnail (list) alongside the OSM mini-map.

### Session Additions (fork 2e)
- **Bigger Discover logo** (96→132) centered; header icons row above.
- **Events grid view** — Discover has a list/grid toggle (testID `view-list`/`view-grid`); grid renders 4 square cards/row (`event-grid-<id>`).
- **Tab bar fix** — `(tabs)/_layout.tsx` now uses `useSafeAreaInsets`; bar height = 62 + max(inset,12)+6, so labels/icons are no longer clipped by the home indicator.
- **Sa Mesa header** — List/Map toggle moved to top-left; title `SA MESA` centered, one line (`adjustsFontSizeToFit`), subtitle centered below.
- **Km stepper** — replaced radius pills with `[-] [<n> km] [+]` stepper (testIDs `mesa-radius-minus`/`mesa-radius-value`/`mesa-radius-plus`); ±50 km, range 50–500, center tap resets to 100.
- **Edit/Delete Sa Mesa (host + admin)** — backend `PATCH /api/mesa/{id}` and `DELETE /api/mesa/{id}` (host or admin only; delete notifies attendees + removes chat). Detail shows Modifica/Elimina (`mesa-edit-btn`/`mesa-delete-btn`) for host/admin; edit reuses `create-mesa` via `editId` param (prefills + PATCH). Detail reloads on focus. Web: delete uses `window.confirm`; edit save uses `router.replace` back to detail.

### Session Additions (fork 2f)
- Discover logo enlarged to 168.
- Tab bar made fully opaque (`tabBg`) to stop content bleeding through (clean bar); safe-area aware height.
- Sa Mesa km stepper now renders ONLY in map view.
- Map screen: radius pills replaced by the same km stepper (`map-radius-minus`/`map-radius-value`/`map-radius-plus`, 50–500 step 50, default 100, tap value → 100).
- Mission content moved to i18n keys `about_tag`/`mission_tagline`/`mission_title`/`mission_body` (it/en/de/fr/es). `missione.tsx` and `intro.tsx` now use them, the local transparent `LOGO`, a single font (Poppins) and fully centered text — so the "La Nostra Missione" page translates in all languages.

### Session Additions (fork 2g)
- **Event discussion thread** — backend `GET /api/events/{id}/messages` (public) + `POST` (auth); notifies prior participants. UI: a "Discussione" section on the event detail (`event-thread`, `thread-input`, `thread-send`, or `thread-login` when logged out). Anyone with an account can ask questions.
- **Photo contest** — backend singleton `GET /api/contest` (public) + `PUT /api/contest` (admin) with fields instagram_handle/prize/active/winner_name/winner_photo/winner_week. UI: dedicated `/contest` page (rules, IG handle, "Partecipa su Instagram" → instagram.com/<handle>, prize, weekly winner), a Discover banner (`discover-contest-banner`), a Profile entry (`profile-contest-btn`), and an Admin management block (`admin-contest-box`, testIDs contest-handle-input/contest-prize-input/contest-winner-input/contest-photo-input/contest-week-input/contest-save-btn). Default handle "@lumi" — admin sets the real one.



### Session Additions (fork brand overhaul)
- **Global brand overhaul (cosmetic)** — Typography is now **Poppins only** (Light/Regular/Bold) loaded locally from `assets/fonts/Poppins-*.ttf`; all font helpers in `src/theme.ts` (font/oswald/displayFont/titleFont/brandFont/serifFont) map to Poppins. Palette: text/titles/menus **#629983** (onSurface, BRAND_GREEN, active tab tint), links/buttons **#8EBCA4** (brandPrimary/brand). Discover logo shrunk to 88px; brand claim now localized via i18n key `brand_claim` (IT/EN/DE/FR/ES). Bottom tab bar cleaned (no top border, elevation/shadow 0, pushed down). Verified via testing_agent iteration_17 — no regressions.

### Session Additions (fork — Sa Mesa sustainability, My Tables, Google import, UI polish)
- **Sa Mesa sustainability rating**: users vote a venue 1–5 stars. Backend: `POST /api/mesa/{id}/rate` (auth, upsert, recomputes `sustainability_avg`/`sustainability_count`); `GET /api/mesa/{id}` returns `my_rating` when authed. Shown on Sa Mesa cards + a "Sostenibilità del locale" eco card on the detail (testIDs `mesa-eco-card`, `mesa-star-1..5`).
- **Local/seasonal food flag**: host toggles `local_food` in create-mesa (`mesa-local-food`). Attendees of local_food tables earn +5 green points (added to `/me/sustainability` breakdown key `local_food` and to the monthly leaderboard).
- **My Tables (I Miei Tavoli)**: `GET /api/me/mesas` → `{hosting, attending}` (with `is_past`). New screen `/app/frontend/app/my-tables.tsx`, linked from Profile (`profile-mytables-btn`).
- **Map clustering**: leaflet.markercluster added to BOTH the Events map and the Sa Mesa map.
- **Google event discovery (gated)**: `_import_google` uses Google Custom Search JSON API to find Sardinia events, AI-extracts them, stores as **pending** with the origin page saved (`source_name`/`source_url`). Gated on `GOOGLE_API_KEY`+`GOOGLE_CX` env (empty placeholders in backend/.env — feature no-ops until filled, no mock data). Auto-import interval now **6h**. Manual trigger: `POST /api/admin/import-google/run`. Status flag `google_enabled` in `/api/admin/import-sites/status`.
- **UI polish**: Discover logo+claim enlarged (~1/3 width) with claim beside logo; event cards have thicker green (#629983) border, light/readable titles, and a 10%-opacity #629983 tint over the grid/list; bottom tab bar labels hidden and bar restored to default lower position; weekly photo contest hidden (Discover banner + Profile entry removed; `/contest` route kept).

### Session Additions (fork — new event sources + nearby POIs + claim centering)
- **New event sources (AI listing mode)**: added generic `ai_listing` importer mode (`_import_listing_ai`) that fetches a listing/news page and AI-extracts multiple events, stored as APPROVED with the origin page saved (`source_name`/`source_url`). New sources: Porto San Paolo Turismo, Cagliari Turismo, Nuoro App, Oristano Info, Fondazione Pula Cultura, Ecomuseo Seulo, Orientare Biglietti, Musei Sardegna. Verified: a run created 72 approved events across these (Nuoro App / Fondazione Pula yielded 0 this run — pages had little extractable text; retried every 6h). Source page shown on event detail as "Fonte: …".
- **Nearby POIs augmented**: `/api/events/{id}/nearby-pois` now merges seeded `db.pois` with real nearby beaches / viewpoints / museums / historic attractions from OSM Overpass (`_overpass_pois`), deduped by name, top 10. POIOut gained `source_name`/`source_url` (Sardegna Turismo search link). Event detail POI cards handle null images with a kind icon placeholder and are tappable (open source_url).
- **Discover claim centered** next to the logo (`tagline` textAlign center).

### Session Additions (fork — verified links, museums, ticket category, POI cards)
- **Linkless cleanup**: demo event seeding disabled; on startup any approved event without a `source_url` is deleted. Nearby-POIs and `/api/pois` only return items with a verified `source_url` (seeded beaches now get a Sardegna Turismo link).
- **Museums category**: 16 Sardinian museums/archaeological sites seeded into `db.pois` (kind="museum") with official site links + short IT descriptions. New `GET /api/pois?kind=&lat=&lon=` endpoint. New Museums browse screen `/app/frontend/app/museums.tsx` (opened from a museum icon in the Discover header).
- **POI info card**: new `/app/frontend/app/poi/[id].tsx` scheda (image/icon, kind, distance, description, "Sito ufficiale" + "Apri nella mappa" buttons). Reached by tapping any nearby-POI card (data passed via router params, works for db + OSM POIs) and from the Museums list.
- **Ticket category**: events from ticketing sources (BoxOffice / Orientare) are classified as category "ticket". `GET /api/events` excludes them by default and returns only them when `category=ticket`. Discover has a "Biglietti" toggle chip in the toggle row to show/hide them (57 ticket events).

### Session Additions (fork — demo purge, exact POI links, museum map category, Google admin)
- **Demo purge**: seeded demo POIs (poi-*) deleted on startup; only real museums remain in db.pois. Demo/linkless events already removed. Nearby places now come from real OSM data.
- **Exact source pages**: `_overpass_pois` now sets source_url to the place's official `website` tag when present, otherwise the exact OSM node page (openstreetmap.org/node/{id}) — no more generic search links.
- **Museum icon**: switched to MaterialCommunityIcons `bank` (classical/Parthenon 🏛️ style) in Discover header, Museums list, POI card and event nearby-POI placeholder; map museum markers use a green 🏛️ pin.
- **Museums on map**: map has a "Musei" category chip placed FIRST (before Tradizione e Cultura) via ListHeaderComponent; toggling it renders all museum POIs as markers (tap → /poi info card). `buildMapHtml` now takes a museums array.
- **Google admin**: backend `ADMIN_EMAILS = {infochiaramela@gmail.com, admin@lumi.app}`; `/auth/session` (Emergent Google login) grants role=admin to these emails (existing users are elevated too). Admins can already edit/delete events, mesas, and manage imports.

### Session Additions (fork — Wikimedia photos, city filter, admin places CRUD)
- **Wikimedia photos**: `_place_photo` + new `_wiki_photo_by_name` (title-search fallback) + `_poi_photo` (persistent cache in `place_photos`) + `_enrich_pois_photos` (parallel). Museums get photos persisted on startup via `_enrich_museum_photos` (14/16 have real images). nearby-pois and /api/pois enrich photos in parallel.
- **City filter**: `GET /api/events?city=` (matches location_name/address_complete/city, bypasses radius) and `GET /api/pois?kind=&city=`. Museums seeded with a `city` field (from description prefix). Frontend: city chips on Discover (events) and Museums screen (verified: Nuoro shows only 2 museums). POIOut has `city`.
- **Admin Places CRUD**: `GET/POST/PATCH/DELETE /api/admin/pois` (admin-only, PoiUpsert). New screen `/app/frontend/app/admin-places.tsx` (list + add/edit modal + delete), opened via a location button in the Admin panel header. Delete uses window.confirm on web (Alert on native).
- Museum cards + POI cards + POI info screen now render real photo thumbnails (icon placeholder as fallback).

### Session Additions (fork — Discover header redesign + tab labels)
- **Discover header restyled**: logo moved top-left; the localized brand claim (`brand_claim`) now sits in a rounded palette box (brandTertiary bg + brandPrimary border) center-aligned; museum/notification/location icons removed from the header row and replaced by a single top-right 3-dot menu (`header-menu-btn`).
- **Header dropdown menu** (`header-menu`): top-right card with Mappa (`menu-location-btn`), Notifiche (`menu-notifications-btn`, shows unread count badge), Musei (`menu-museums-btn`), plus a LINGUA row of 5 language chips (`menu-lang-<code>`) that call setLang. Notification dot still shown on the menu trigger. LanguageSwitcher component no longer used on Discover.
- **Reduced whitespace**: header logo shrunk (width/5), mood chip row 40px, filter rows marginBottom→xs, grid/list paddingTop→0, and the city ScrollView constrained (`flexGrow:0`) to fix a web layout gap.
- **Bottom tab labels restored**: `(tabs)/_layout.tsx` `tabBarShowLabel: true` with Scopri / Mappa / Sa Mesa / Sostenibile / Profilo under each icon (bar height 62 + safe-area inset).

### Session Additions (fork — cinema category, weather, POI info card, admin event management, new sources)
- **Cinema category**: 5th mood `mood-cinema` (icon film-outline, #5B4B8A) seeded; `_guess_moods` now classifies cinema/film first (removed from Tradition); startup `retag_cinema_events` moves existing film events to Cinema. Appears automatically as a Discover mood chip.
- **Discover menu cleanup**: removed "Musei" from the top-right dropdown (only Mappa, Notifiche, Lingua remain).
- **Nearby POI info card enriched** (`poi/[id].tsx`): OSM mini-map section (`poi-map-section`), current weather via `GET /api/weather?lat=&lon=` (Open-Meteo, free, no key; returns temperature + WMO condition key localized), and "Consigliato per" audience chips (adults/children/schools/teachers/families) computed by POI kind. Backend POIOut gained `recommended_for` (populated in nearby-pois & /api/pois via `_recommended_for`).
- **More specific place photos**: `_poi_photo` now searches Wikimedia by exact name FIRST for museums/attractions (strips parentheses as fallback), then geosearch. Fixed `_wiki_photo_by_name` User-Agent (added contact URL) which was returning 403. Startup clears + re-enriches museum photos → 14-16/16 have real images.
- **Admin: manage published events**: `GET /api/admin/events/all?q=` (approved, searchable) + `DELETE /api/admin/events/{id}`; PATCH already edited any event. New screen `/admin-events.tsx` (search + edit→/edit-event/[id] + delete with confirm), opened via `admin-events-btn` in the Admin header.
- **New event sources**: added Florinas in Giallo, Cityplex Moderno, Cinema Teatro Olbia, Cinema Miramare Alghero, NuoroApp (Teatro/Mostre/Musica/Cinema/Convegni/Feste + Multiplex), The Space Quartucciu, Organica Museo, Musica sulle Bocche (all `ai_listing`; cinema sources carry `force_mood: mood-cinema`), plus new `gsheet` mode (reads a public Google Sheet as CSV → AI extract) and `gdrive` mode (downloads a public Drive file, AI-extracts only if text/CSV, skips binary). Shared `_ai_store_from_text` helper; `run_site_import` dispatches gsheet/gdrive. Verified via testing_agent iteration_20 — all pass, no regressions.

### Session Additions (fork — Gemini AI features)
- **Gemini 3 Flash** (`gemini-3-flash-preview`) via Emergent Universal key powers 4 features (all 5 langs). Helpers: `_gemini_ask`, `_extract_json`, `_upcoming_events_near`, `_events_brief`.
- **Assistant chatbot**: `POST /api/ai/chat` (nearby events + history in `db.ai_chats`). UI `/app/frontend/app/assistant.tsx`, menu `menu-assistant-btn`.
- **Itinerary generator**: `POST /api/ai/itinerary` (one-day plan from real events, timeline). UI `/app/frontend/app/itinerary.tsx`, menu `menu-itinerary-btn`.
- **Smart recommendations**: `GET /api/ai/recommendations` → "Consigliati per te" carousel (ListHeaderComponent `ai-recos`) on Discover.
- **AI descriptions**: `POST /api/ai/describe` → "Genera descrizione con AI" button (`ai-desc-btn`) on event detail when description missing.
- All AI endpoints no-op gracefully without EMERGENT_LLM_KEY. Verified end-to-end via screenshots + curl.

### Session Additions (fork — Discover filter redesign: COSA / DOVE / QUANDO)
- **Discover filters replaced** with 3 dropdown buttons + a grid/list view toggle icon (`filter-cosa`, `filter-dove`, `filter-quando`, `view-toggle`). Old mood/city/when chip rows and the tickets toggle were removed; the CATEGORIE section was removed from the top-right hamburger menu (now redundant).
- **COSA = multi-select categories** (`selectedMoods: string[]`, toggle, count badge). Sends comma-separated `mood_id` to `/api/events`; backend `list_events` now splits `mood_id` on commas → `$in` query for multiple ids (single id kept as exact match). Options: Tutti + all 5 moods with colored dots (`opt-cosa-<id>`, `opt-cosa-all`).
- **DOVE = single city**: Tutte, Cagliari, Sassari, Nuoro, Oristano, Pula, Porto Torres (`opt-dove-<city>`). Selecting closes the dropdown.
- **QUANDO = single time**: Adesso/Oggi/Stasera/Domani/Settimana (`opt-quando-<key>`). Selecting closes the dropdown.
- Dropdown is an absolute panel positioned under the filter bar via `onLayout` (`barBottom`) with a full-width tap-outside overlay (`dropdown-overlay`). New i18n keys: `filter_what/where/when` (5 langs). Verified via screenshots (multi-select count, all 3 dropdowns).

### Session Additions (fork — per-event source images)
- **Events now use the image from their source site.** Root cause fixed: `_fetch_url_meta` previously stripped HTML to plain text, so the AI never saw `<img>` tags and every event from a page fell back to the single page-level og:image (or the generic frontend fallback).
- `_fetch_url_meta` now also extracts a list of content images `{url, alt}` (absolute URLs via `urljoin`, filters logos/icons/svg/tiny), and returns them alongside og:image.
- New helpers: `_clean_image_url` (accept only real http(s) image URLs) and `_image_catalog` (builds an "IMMAGINI DISPONIBILI" block). `_ai_store_from_text` appends the catalog to the AI input and validates the AI-chosen `image_url` against the page's real image set; the extraction prompt instructs Gemini to match each event to its own image (e.g. cinema poster by film title). `_build_pending_event` cleans image_url too.
- **Backfill** `backfill_event_images` (startup background task) fills the source page's og:image for existing approved events missing an image (cached per source_url). Result: 299/319 events now carry a source-site image (was mostly a shared generic photo). No frontend change needed.

## Iteration 22 — Ricerca testuale + Ritaglio banner da impostazioni (giugno 2026)
- **Ricerca testuale**: `GET /api/events?q=` (regex case-insensitive su title_it/en, description_it/en, location_name; combinata in AND col filtro city; con q attivo il filtro raggio è disattivato) e `GET /api/pois?q=` (name/description). UI: barra di ricerca con debounce 400ms in Scopri (testID discover-search-input, sotto il banner) e in Mappa (map-search-input, filtra anche i musei client-side). In Scopri i luoghi trovati appaiono in una sezione orizzontale "Luoghi" (search-places, card place-<id> → /poi/[id]); i "Consigliati per te" AI sono nascosti durante la ricerca. i18n: search_placeholder, search_places (5 lingue).
- **Ritaglio banner globale**: `GET /api/settings/ui` (pubblico, default banner_crop=7) + `PUT /api/admin/settings/ui` (admin, 0–60, doc db.settings id="ui"). Profilo (solo admin): card "Ritaglio banner" (banner-crop-card) con anteprima live e stepper ±2px (banner-crop-minus/plus/value). Scopri rilegge il valore in useFocusEffect e applica margini negativi dinamici al banner. i18n: banner_crop, banner_crop_hint.
- Test: /app/test_reports/iteration_22.json — backend 14/14 pytest, frontend flussi guest 100% OK, nessun fix richiesto.

## Iteration 23 — Import staging, sorgenti custom, locandina AI, share ricco, itinerari multi-giorno (giugno 2026)
- **Anteprima Import (staging)**: TUTTI gli eventi importati automaticamente (links/_import_one, ai_listing/_ai_store_from_text, ical/_import_ical_text) ora nascono con status="pending" e compaiono nel pannello Admin "In attesa di approvazione" con foto, Modifica, Approva/Rifiuta. Nuovo POST /api/admin/events/approve-all (bulk, solo source importati) + bottone "Approva tutti" (approve-all-btn).
- **Sorgenti import personalizzate**: collection db.import_sources; CRUD /api/admin/import-sources (GET builtin+custom / POST con validazione URL e anti-duplicato / DELETE); run_site_import include le custom come ai_listing; UI in admin.tsx (source-name-input/source-url-input/source-add-btn, lista custom-sources-list con cestino).
- **Bug link Instagram**: /api/admin/import-social/preview ora rifiuta con 422 e messaggio chiaro i link instagram/facebook (login wall) e i link con pagina vuota, suggerendo testo o locandina.
- **Locandina AI**: POST /api/admin/import-poster (multipart, admin) → salva la locandina su Object Storage, Gemini vision (gemini-3-flash-preview + ImageContent base64) estrae bozze evento (titolo/data/luogo geocodificato); la locandina diventa la foto. UI: poster-upload-btn in admin, bozze confluiscono nell'anteprima esistente. Playbook test immagini: /app/image_testing.md.
- **Share ricco**: GET /api/share/event/{id} e /api/share/mesa/{id} (pubblici) = pagine HTML con og:title/og:description/og:image (foto reale) + redirect all'app → anteprima ricca su WhatsApp. Event detail ha nuovo bottone condividi (event-share-btn); Sa Mesa share include ora il link.
- **Itinerari multi-giorno**: /api/ai/itinerary accetta days 1-3 (Pydantic ge/le), step con campo "day", ordinati; UI itinerary.tsx con chips Durata (itin-days-1/2/3) e header "Giorno X" (itin-day-N).
- **Header Scopri**: logo +4px, tagline "Events in Sardinia" (header-tagline) sulla stessa riga; banner ridotto in altezza (container clipped, taglio 8% sopra/sotto = padding blu ridotto a 1/3).
- Test: /app/test_reports/iteration_23.json — backend 20/20 pytest, frontend tutti i flussi OK, nessun fix richiesto.

## Iteration 25-26 — Home redesign, card Sa Mesa PNG server-side, refactoring backend (giugno 2026)
- **Home ridisegnata (discover.tsx)**: hero full-width a rotazione automatica (3 foto utente in /frontend/assets/hero: goloritze.jpg, alghero.jpg, bosa.jpg; crossfade expo-image transition 900ms ogni 4.5s, dots indicatori), overlay scuro, titolo bianco centrato "Events in Sardinia", sottotitolo i18n hero_subtitle ("Scopri la Sardegna autentica"), barra di ricerca bianca NEL hero, bottone verde #629983 hero_cta ("Esplora gli eventi") che scrolla alla griglia. Griglia pulita 2 colonne "Eventi in primo piano" (featured_events): card bianche con foto grande, titolo quasi nero, data verde, luogo grigio. Sfondo bianco, niente greenFilter. RIMOSSI: vecchio banner, testID discover-banner/header-tagline, controllo "Ritaglio banner" nel Profilo (endpoint /api/settings/ui restano ma inutilizzati).
- **Card Sa Mesa server-side**: la card condivisibile è ora un PNG generato dal backend con PIL: GET /api/share/mesa/{id}/card.png (1080x1350, bianco + curve salvia + logo LUMI trasparente + titolo bold Poppins + partecipanti + pill link auto-shrink; font in /frontend/assets/fonts). MesaShareCard.tsx mostra il PNG come anteprima; su nativo scarica via expo-file-system/legacy e apre lo share sheet nativo con expo-sharing (funziona per Instagram Stories SOLO su dispositivo reale/build, non testabile su web); su web navigator.share con files → fallback testo/wa.me. og:image della pagina share mesa ora usa la card.
- **Refactoring backend**: server.py (~3900 righe) diviso in moduli: core.py (env, db, log, auth deps, haversine), translate.py (translate_text/translate_event_bg), scraping.py (geocode, fetch URL, AI extraction, drafts), importer.py (IMPORT_SOURCES, engine import siti/ical/google/gsheet, scheduler), ai.py (_gemini_ask, _extract_json, contesto eventi). server.py tiene rotte+modelli e importa dai moduli. Backup pre-refactor: /app/backend/.server_backup_prerefactor.py. Test regressione: 112+ pytest passati (iteration 22/23/24/25 + lumi_api aggiornato a 5 moods).
- Test: /app/test_reports/iteration_25.json (9/9 backend, 9/9 frontend).

## Iteration 26-27 — Filtro data calendario, contatore hero, card evento, header (giugno 2026)
- **Filtro data precisa**: /api/events accetta `date=YYYY-MM-DD` (giorno Europe/Rome, 400 se invalido); nel dropdown QUANDO c'è un mini calendario (quando-calendar, nav mese cal-prev/cal-next, giorni passati disabilitati, oggi in verde, cal-day-<iso>); il giorno scelto compare sul bottone QUANDO, ricerca island-wide (radius 500), azzera filtri lo pulisce.
- **Contatore hero**: GET /api/events/count (approved, 7 giorni, esclusi BoxOffice/Orientare) → pill verde nel hero "N eventi questa settimana" (hero-week-count, i18n events_this_week).
- **Card social eventi**: renderer generalizzato _render_share_card(brand,title,sub1,pill,link,photo) usato da /api/share/mesa/{id}/card.png e dal nuovo /api/share/event/{id}/card.png (con foto evento incorporata arrotondata se scaricabile). MesaShareCard.tsx ora esporta ShareCardModal generico (props cardUrl/link/message/title/testPrefix); event/[id].tsx apre il modal (event-sharecard) dal bottone condividi.
- **Header**: logo LUMI ingrandito (LOGO_W*0.92) + testo "Discover Events in Sardinia" (header-tagline) sulla stessa riga.
- Test: /app/test_reports/iteration_26.json — 7/7 backend, 7/7 flussi frontend, zero fix.

## Iteration 27 — Preferiti in evidenza, card itinerario, Instagram (giugno 2026)
- **Preferiti in evidenza**: nuova schermata /my-favorites (fav-event-<id>) che elenca gli eventi col cuore ordinati per data, badge verde "Oggi!/Domani" (fav-badge-<id>) per quelli imminenti, sezione "Passati" attenuata; riga "I miei preferiti" (profile-myfavorites-btn) nel Profilo. Usa GET/POST /api/me/favorites esistenti. i18n: my_favorites, fav_none, fav_today, fav_tomorrow, fav_past.
- **Card itinerario condivisibile**: _render_share_card esteso con extra_lines (max 6 righe tappe); GET /api/share/itinerary/{id}/card.png (steps con prefisso G1/G2 se multi-day) + pagina og /api/share/itinerary/{id}. Share button dopo il salvataggio in itinerary.tsx (itinerary-share, richiede savedId) e su ogni card in my-itineraries.tsx (saved-itin-share-<id>), entrambi via ShareCardModal (itin-sharecard).
- **Instagram**: link a https://www.instagram.com/luminerasardegna/ — icona nel header Scopri (header-instagram-btn) e riga "Seguici su Instagram" nel Profilo (profile-instagram-btn). i18n: follow_instagram.
- Test: /app/test_reports/iteration_27.json — 9/9 backend, 10/10 frontend, zero fix.

## Iteration 28 — Attivazione Importer Google (giugno 2026)
- Chiavi utente salvate in /app/backend/.env: GOOGLE_API_KEY=AIzaSyCSy... e GOOGLE_CX=f36aa8d20938c4a3c → google_enabled: true nello status admin.
- PROBLEMA APERTO (lato utente): Google risponde 403 "Requests to this API customsearch ... are blocked" → la chiave ha restrizioni API che escludono la Custom Search API (o API non abilitata nel progetto giusto). L'utente deve, su console.cloud.google.com → Credenziali → chiave → "Restrizioni relative alle API", includere "Custom Search API" (o non limitare la chiave) e salvare.
- Migliorato POST /api/admin/import-google/run: prima di avviare il job fa un probe alla CSE API e restituisce 422 con il messaggio d'errore Google chiaro (invece di fallire silenziosamente). Lo scheduler ignora con log.warning gli errori Google, quindi gli import dai siti continuano a funzionare.
- Appena la chiave sarà sbloccata, l'import Google partirà automaticamente ad ogni run schedulato (eventi creati come PENDING da approvare).

## Iteration 29 — Suggerimenti AI basati sui Preferiti (giugno 2026)
- /api/ai/recommendations ora accetta auth opzionale (get_current_user_optional): se l'utente è loggato costruisce un "profilo gusti" dai suoi eventi preferiti (titoli + mood da db.favorites), lo inserisce nel prompt Gemini con priorità a eventi affini, esclude dai suggerimenti gli eventi già salvati; le reason spiegano il legame coi gusti. Anonimi: comportamento invariato. Nessuna modifica frontend (apiFetch invia già il token).
- Verificato con curl: 5 items personalizzati (lean cinema dopo aver salvato un evento cinema) e 5 items anonimi.
- GOOGLE IMPORTER: ancora bloccato lato utente (403 API key restrictions) — riprovare quando l'utente salva le restrizioni della chiave su console.cloud.google.com.

## Iteration 30 — Barra "Approva tutti" in cima alla Moderazione (giugno 2026)
- Aggiunta barra prominente in testa alla schermata /admin (approve-all-topbar, visibile se ci sono pending): "N eventi in attesa" + bottone verde "Approva tutti" (approve-all-top-btn, stesso POST /api/admin/events/approve-all). Il bottone esistente vicino alla lista resta. Verificato via screenshot da admin loggato.
- Nota: l'utente ha aggiunto una sorgente custom "Innois connessioni future" (mantenuta); rimossa sorgente di test TEST_dup.

## Iteration 31 — Sezione moderazione "Senza link esterno (no link)" (giugno 2026)
- Controllo interno: gli eventi senza un link esterno valido (né source_url né ticket_link che inizino con http/https, case-insensitive) vengono spostati in status "no_link" (tolti dalla pubblicazione) e raccolti in una sezione dedicata in /admin.
- Backend: GET /api/admin/events/no-link (esegue il check idempotente + ritorna {flagged_now, events}), DELETE /api/admin/events/no-link (elimina tutti). Route registrate PRIMA di /admin/events/{event_id} per evitare conflitti. Ripristino singolo via moderate approve; eliminazione singola via DELETE /admin/events/{id}.
- Frontend admin.tsx: box rosso "Senza link esterno (no link) · N" tra Contest e Import Social, con "Esegui controllo", "Elimina tutti (N)", e per ogni evento bottoni ripristina (arrow-undo) ed elimina (trash). Check automatico al caricamento della schermata.
- Verificato e2e: 8 vecchi eventi test flagged e eliminati in bulk; evento demo flagged dal check e cancellato singolarmente via UI.

## Iteration 32 — Verifica link rotti nella sezione "no link" (giugno 2026)
- Nuovo bottone "Verifica link rotti" (broken-check-btn) nella sezione no-link di /admin: POST /api/admin/events/no-link/check-broken avvia un task in background (httpx, 12 concorrenti, UA browser) che controlla tutti i link distinti degli eventi approved/pending (~286 link in ~35s).
- Criterio conservativo: rotto solo per errore DNS/connessione o 404/410 confermato con GET; timeout/403/429/5xx = ok (evita falsi positivi). Un evento è flaggato solo se TUTTI i suoi link (source_url + ticket_link) sono morti → status "no_link" + link_broken=True.
- Progresso live in GET /admin/events/no-link (campo broken_check: running/checked/total/flagged); la UI fa polling ogni 3s e mostra "X/Y controllati", poi messaggio di esito. Badge rosso "link rotto" sulle righe flaggate. Il ripristino (moderate approve) rimuove link_broken ($unset).
- Verificato e2e: demo NXDOMAIN + demo 404 flaggati correttamente; trovati 2 eventi reali con dominio morto (salutetrigu.it) lasciati in sezione per decisione admin.

## Iteration 33 — Health check deploy: PASS (giugno 2026)
- Deployment agent: tutti i blocker risolti, stato finale PASS.
- Fix applicati: (1) rimossi tutti i delete_many/update_many distruttivi da seed_db (startup ora solo upsert idempotenti + backfill foto musei); (2) credenziali seed spostate in env (SEED_ADMIN_EMAIL/SEED_ADMIN_PASSWORD/SEED_DEMO_PASSWORD in backend/.env, niente password hardcoded nel codice); (3) pillow>=12.0.0 aggiunto a requirements.txt; (4) METRO_CACHE_ROOT quotato in frontend/.env; (5) /api/leaderboard rifattorizzato da N+1 a 3 query bulk; (6) aggiunta eliminazione account (DELETE /api/auth/me: rimuove user, mesas host, presenze, ratings, favorites, itineraries, notifications) + UI "Elimina account" con conferma in profile.tsx (testID delete-account-btn / delete-account-confirm) + chiavi i18n in 5 lingue — requisito App Store.

## Iteration 34 — Rimosse credenziali demo dalla schermata di accesso (giugno 2026)
- Eliminato il riquadro hintBox con "Demo: admin@lumi.app / admin123" e "Demo: turista@lumi.app / turista123" da frontend/app/auth.tsx (+ stili hintBox/hintText). Verificato con screenshot: /auth pulita, solo login email/password + Google. Gli account demo restano attivi (seed da env), semplicemente non più mostrati.

## Iteration 35 — Profilo admin personale per l'utente (giugno 2026)
- Creato account admin: luminerasardegna@gmail.com (password in test_credentials.md), role=admin, verificato login + accesso endpoint admin.
- Email aggiunta ad ADMIN_EMAILS in core.py → anche il login Google con questa Gmail assegna automaticamente ruolo admin.

## Iteration 36 — Cambio password dal profilo (giugno 2026)
- Backend: PATCH /api/auth/me/password (ChangePasswordIn: current_password, new_password min 6, limite 72 byte bcrypt). Verifica password attuale, rifiuta password uguale, update compare-and-set atomico (vecchio hash nel filtro), 204 su successo. Account Google senza password_hash → 409 con messaggio dedicato. Implementato secondo playbook integration_expert.
- Frontend profile.tsx: riga "Cambia password" (testID change-password-btn) che espande box inline con 3 campi secure (pwd-current/pwd-new/pwd-confirm), validazione match lato client, messaggio esito (pwd-msg), bottone Salva (pwd-save). Chiavi i18n in 5 lingue.
- Testato e2e: tutti i casi backend (400/422/204, vecchia password invalidata) + flusso UI completo su web.

## Iteration 37 — Security audit + hardening (giugno 2026)
- Audit security_audit_agent: PASS condizionato, nessuna falla critica. Correzioni applicate (scelte utente: AI solo per registrati + limite; tutte le altre correzioni):
- SEC-001: tutti gli endpoint /api/ai/* (chat, itinerary, describe, recommendations) ora richiedono get_current_user + rate limit in-memory _rate_limit() (10/min, 150/giorno per utente). Frontend: assistant.tsx e itinerary.tsx reindirizzano a /auth se non loggati; discover/describe degradano in silenzio.
- SEC-002 SSRF: nuovo is_public_url() in scraping.py (risolve DNS, solo IP globali) applicato a _fetch_url_meta, importer._http_get, broken-link checker (_url_is_dead → host non pubblico = flaggato), e validazione admin/import-sources (400 se host interno/metadata).
- SEC-003: re.escape su filtri city (/events, /pois) e ricerca admin.
- Hardening: rate limit login (10/min/IP) e register (5/min/IP) → 429; status_filter pubblico forzato ad "approved" (solo admin vede pending/rejected/all); /api/files rifiuta ".." e path assoluti; rimosso .server_backup_prerefactor.py.
- Verificato: 401 su AI anonimi, 429 su flood login/AI, 400 su URL interni (169.254.169.254, localhost), pending nascosti al pubblico, regex city innocua, app renderizza.

## Iteration 38 — Package name aggiornato (giugno 2026)
- app.json: android.package e ios.bundleIdentifier cambiati da com.emergent.moodtourismhub.z2ofcb a com.lumineras.lumi (su richiesta utente, prima della prima pubblicazione negli store).
- NOTA: expo.name è ancora "frontend" (nome visualizzato sotto l'icona) — suggerito all'utente di cambiarlo in "LUMI".

## Iteration 39 — Nome visualizzato app (giugno 2026)
- app.json: expo.name cambiato da "frontend" a "LUMI" (nome sotto l'icona e negli store). slug e scheme lasciati "frontend" di proposito per non rompere preview e deep-link OAuth.

## Iteration 40 — Upgrade Expo SDK 54 → 58 (giugno 2026)
- expo ^58.0.0, react-native 0.88.0, react 19.3.0 via yarn expo install + --fix; expo-doctor 20/20 OK.
- Migrazione icone: rimosso @expo/vector-icons; installati @react-native-vector-icons/ionicons e @react-native-vector-icons/material-design-icons; import riscritti in 32 file (default import, MaterialCommunityIcons → material-design-icons); config plugins aggiunti in app.json; src/hooks/use-icon-fonts.ts riscritto (CDN jsDelivr in Expo Go, require locale su web, mappa vuota su build native; famiglie "Ionicons" e "MaterialDesignIcons").
- app.json: rimossi newArchEnabled, android.edgeToEdgeEnabled.
- Fix testing agent (RN 0.88): StyleSheet.absoluteFillObject → StyleSheet.absoluteFill in discover.tsx, map.tsx, event/[id].tsx (fatto dal testing agent).
- Bug fix post-test: (1) event/[id].tsx non blocca più il rendering su nearby-pois (fetch in background con try/catch); backend _overpass_pois con cache in-memory _OVERPASS_CACHE (6h hit / 10min empty), timeout 8s, fallback mirror overpass.kumi.systems; (2) auth.tsx closeAuth() con router.canGoBack() fallback a /(tabs)/discover; (3) discover.tsx salta /api/ai/recommendations se non loggato (niente 401 anonimi).
- Verificato: bundle web 1527 moduli, icone ovunque, pagina evento istantanea. Report: /app/test_reports/iteration_28.json.
- Noti non bloccanti: 20 errori tsc (tipi RN 0.88, app funziona), piccoli ritocchi layout a 375px (conferma eliminazione, QUANDO troncato, FAB su empty-state Sa Mesa).
