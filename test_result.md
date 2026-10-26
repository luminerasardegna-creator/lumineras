#====================================================================================================
# START - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================

# THIS SECTION CONTAINS CRITICAL TESTING INSTRUCTIONS FOR BOTH AGENTS
# BOTH MAIN_AGENT AND TESTING_AGENT MUST PRESERVE THIS ENTIRE BLOCK

# Communication Protocol:
# If the `testing_agent` is available, main agent should delegate all testing tasks to it.
#
# You have access to a file called `test_result.md`. This file contains the complete testing state
# and history, and is the primary means of communication between main and the testing agent.
#
# Main and testing agents must follow this exact format to maintain testing data. 
# The testing data must be entered in yaml format Below is the data structure:
# 
## user_problem_statement: {problem_statement}
## backend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.py"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## frontend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.js"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## metadata:
##   created_by: "main_agent"
##   version: "1.0"
##   test_sequence: 0
##   run_ui: false
##
## test_plan:
##   current_focus:
##     - "Task name 1"
##     - "Task name 2"
##   stuck_tasks:
##     - "Task name with persistent issues"
##   test_all: false
##   test_priority: "high_first"  # or "sequential" or "stuck_first"
##
## agent_communication:
##     -agent: "main"  # or "testing" or "user"
##     -message: "Communication message between agents"

# Protocol Guidelines for Main agent
#
# 1. Update Test Result File Before Testing:
#    - Main agent must always update the `test_result.md` file before calling the testing agent
#    - Add implementation details to the status_history
#    - Set `needs_retesting` to true for tasks that need testing
#    - Update the `test_plan` section to guide testing priorities
#    - Add a message to `agent_communication` explaining what you've done
#
# 2. Incorporate User Feedback:
#    - When a user provides feedback that something is or isn't working, add this information to the relevant task's status_history
#    - Update the working status based on user feedback
#    - If a user reports an issue with a task that was marked as working, increment the stuck_count
#    - Whenever user reports issue in the app, if we have testing agent and task_result.md file so find the appropriate task for that and append in status_history of that task to contain the user concern and problem as well 
#
# 3. Track Stuck Tasks:
#    - Monitor which tasks have high stuck_count values or where you are fixing same issue again and again, analyze that when you read task_result.md
#    - For persistent issues, use websearch tool to find solutions
#    - Pay special attention to tasks in the stuck_tasks list
#    - When you fix an issue with a stuck task, don't reset the stuck_count until the testing agent confirms it's working
#
# 4. Provide Context to Testing Agent:
#    - When calling the testing agent, provide clear instructions about:
#      - Which tasks need testing (reference the test_plan)
#      - Any authentication details or configuration needed
#      - Specific test scenarios to focus on
#      - Any known issues or edge cases to verify
#
# 5. Call the testing agent with specific instructions referring to test_result.md
#
# IMPORTANT: Main agent must ALWAYS update test_result.md BEFORE calling the testing agent, as it relies on this file to understand what to test next.

#====================================================================================================
# END - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================



#====================================================================================================
# Testing Data - Main Agent and testing sub agent both should log testing data below this section
#====================================================================================================
## Session update (fork): FR/ES i18n + site importer + Google login + language switcher
user_problem_statement: "Multilingual site (IT/EN/DE/FR/ES) for all events/articles/pages/headers; automatic periodic import of events from 4 tourism sites (published directly); Emergent Google login alongside email/password; visible working language-switch buttons."

backend:
  - task: "Multilingual: FR/ES translations for events, moods, badges, sustainability, leaderboard"
    implemented: true
    working: true
    file: "backend/server.py"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: true
        agent: "main"
        comment: "translate_event_bg now fills en/de/fr/es (gemini-3-flash-preview). EventOut has title_fr/es + description_fr/es. moods name_fr/es, BADGE_LEVELS name_fr/es. /api/sustainability?lang= and /api/leaderboard?lang= localized. Backfill on startup. Verified 20/20 events translated, 0 corrupted."
  - task: "Automatic site importer (Sardegna Turismo, Turismo Sassari, Hello Olbia, Salude&Trigu)"
    implemented: true
    working: true
    file: "backend/server.py"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: true
        agent: "main"
        comment: "run_site_import scrapes listing pages, extracts detail links, parses JSON-LD Event or AI-extracts, geocodes, dedupes, inserts status=approved, translates. Scheduler every 12h + startup. Manual admin trigger POST /api/admin/import-sites/run, status GET /api/admin/import-sites/status. Verified: Turismo Sassari 8, Sardegna Turismo 11 imported. Hello Olbia & Salude&Trigu unreachable server-side (bot protection)."
  - task: "Emergent Google login via POST /api/auth/session (mints LUMI JWT, coexists with email/password)"
    implemented: true
    working: true
    file: "backend/server.py"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: true
        agent: "main"
        comment: "Exchanges session_id with Emergent, upserts user by email (role tourist), returns AuthOut with our JWT. Invalid session_id -> 401. Email/password login still 200. Real OAuth needs a Google account (cannot fully automate)."

frontend:
  - task: "Language switcher (globe) on Discover header + 5-lang profile selector"
    implemented: true
    working: true
    file: "frontend/src/components/LanguageSwitcher.tsx, frontend/app/(tabs)/discover.tsx, frontend/app/(tabs)/profile.tsx"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: true
        agent: "main"
        comment: "Verified via screenshot: switching to FR updates tabs, moods, when-pills, headers AND event titles/descriptions (incl. imported events). testID lang-switcher-btn, lang-option-{it,en,de,fr,es}."
  - task: "Google sign-in button on auth screen"
    implemented: true
    working: true
    file: "frontend/app/auth.tsx, frontend/src/auth.tsx"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: true
        agent: "main"
        comment: "testID auth-google. loginWithGoogle uses window.location redirect on web, WebBrowser.openAuthSessionAsync on mobile; session_id detected on mount (web) + Linking (mobile) and exchanged via /api/auth/session."

metadata:
  created_by: "main_agent"
  run_ui: false

test_plan:
  current_focus:
    - "Multilingual endpoints and event translations"
    - "Site importer admin endpoints (RBAC + status)"
    - "Google login endpoint contract + email/password coexistence"
    - "Language switcher UI on Discover + profile"
  stuck_tasks: []
  test_all: false
  test_priority: "high_first"

agent_communication:
  - agent: "main"
    message: "Please test: (1) Backend multilingual: GET /api/sustainability?lang=fr and ?lang=es (localized tips/articles), GET /api/leaderboard?lang=fr (level localized), GET /api/moods (name_fr/name_es present), GET /api/events returns title_fr/title_es/description_fr/description_es non-empty. (2) Site importer: POST /api/admin/import-sites/run requires admin (tourist token -> 403), GET /api/admin/import-sites/status returns sources+last_result. Do NOT wait for a full new import run (can take minutes); just validate endpoints/RBAC and that previously imported events exist (source_name in Sardegna Turismo/Turismo Sassari). (3) Google auth: POST /api/auth/session {session_id:'invalid'} -> 401; admin@lumi.app/admin123 login still 200. (4) Frontend: language switcher on Discover (testID lang-switcher-btn) opens modal, selecting lang-option-fr/de/es/en/it updates UI + event content; profile shows 5 lang buttons; auth screen shows auth-google button. Credentials in /app/memory/test_credentials.md."

## Session update (fork): multi-source importer + iCal + map list/filters + branding/fonts + mission page
backend:
  - task: "Expanded auto-importer: +Spettacoli Sardegna, Sagritaly, Il Tacco di Bacco (San Pantaleo), BoxOffice Sardegna (concerto/teatro/danza/festival); iCal import for Salude & Trigu from uploaded .ics"
    implemented: true
    working: true
    file: "backend/server.py"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: true
        agent: "main"
        comment: "Generic link-mode + ical-mode importer. Fixed naive/aware datetime bug in _import_one (normalize to Europe/Rome). Captcha guard only rejects short challenge pages. 105 approved events now across 10 sources. Salude&Trigu 30-event .ics parsed (10 imported, rest deduped/geocode-fallback). helloolbia/algheroturismo/santateresa/paradisola/insardegnacondani remain unreachable (server-side block/captcha)."
frontend:
  - task: "Map List/Map toggle + mood category checkbox filters"
    implemented: true
    working: true
    file: "frontend/app/(tabs)/map.tsx"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: true
        agent: "main"
        comment: "Verified via screenshot: toggle-list/toggle-map switch views; category chips (cat-<moodid>) check/uncheck filter events on map+list; list rows navigate to event detail. testIDs: map-view-toggle, toggle-list, toggle-map, map-list, list-event-<id>, cat-<moodid>."
  - task: "Branding & fonts: Lumi logo + Dosis name, Raleway titles, Poppins body, Amiri tagline; button 'Scopri di più'; tab bar raised 5px; Sa Mesa bordeaux bg; Profile pastel-blue bg; La Nostra Missione page"
    implemented: true
    working: true
    file: "frontend/src/theme.ts, frontend/src/fonts.ts, frontend/app/missione.tsx, multiple screens"
    priority: "medium"
    needs_retesting: true
    status_history:
      - working: true
        agent: "main"
        comment: "Verified via screenshots. get_tickets label now 'Scopri di più' (localized). /missione route with logo, Dosis name, Amiri italic tagline, mission text; linked from Profile (profile-missione-btn)."

agent_communication:
  - agent: "main"
    message: "Regression test focus (DO NOT trigger a new /admin/import-sites/run — it takes minutes): (1) GET /api/events?status_filter=approved returns 100+ events incl. source_name values 'Sagritaly Sardegna','Salude & Trigu','BoxOffice Sardegna (concerto)','Il Tacco di Bacco (San Pantaleo)','Spettacoli Sardegna'. (2) GET /api/admin/import-sites/status (admin) lists 10 sources. (3) Frontend: /map toggle-list vs toggle-map; cat-<moodid> checkboxes filter; list-event navigates. (4) /missione page renders logo+mission (via Profile profile-missione-btn). (5) Discover header shows Lumi logo+name. (6) Language switch still works IT/EN/DE/FR/ES. Credentials in /app/memory/test_credentials.md."

## Session update (fork): event-tag classification fix + branding tweaks
backend:
  - task: "BUG FIX: wrong event mood tags (many events mis-tagged, e.g. concerts as Nightlife)"
    implemented: true
    working: "NA"
    file: "backend/server.py (_guess_moods) + one-off re-tag of source=site_import events"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Rewrote _guess_moods: concerts/theatre/dance/festival/jazz/cinema -> mood-tradition (Culture); Nightlife only for explicit party/dj terms; food & wild expanded. Re-tagged 86 imported events (59 changed). Distribution nightlife 36->3, tradition 70->80, food 10->21, wild 15->23. NEEDS testing_agent verification."
frontend:
  - task: "Branding tweaks: tab bar raised (+10px, bottom:15), single Lumi logo enlarged to 60px, name 'Lumi' in Dosis ExtraBold 800 beside logo"
    implemented: true
    working: "NA"
    file: "frontend/app/(tabs)/_layout.tsx, frontend/app/(tabs)/discover.tsx, frontend/src/theme.ts, frontend/src/fonts.ts"
    priority: "medium"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Removed duplicate logo (only one header-logo now). Verify single logo + bold name render and no duplicate."

agent_communication:
  - agent: "main"
    message: "Verify BUG FIX for event tags: (1) GET /api/events?status_filter=approved — count events per mood_ids; mood-nightlife should be small (~3) and mood-tradition largest. (2) Specific imported events must be culture not nightlife: find events whose title contains 'Mario Biondi', 'Branduardi', 'Jazz', or 'Teatro'/'concerto' — assert 'mood-tradition' in their mood_ids and 'mood-nightlife' NOT in them. (3) Frontend Discover header shows exactly ONE Lumi logo image (testID header-logo) + the name 'Lumi', and the bottom tab bar is visible/raised. (4) Regression: discover feed + mood filter still work; map list/map toggle + category chips still work. Do NOT trigger /admin/import-sites/run. Credentials in /app/memory/test_credentials.md."

## Session update (fork): tag classifier refinement + stacked category labels + 500km radius + intro page
backend:
  - task: "BUG FIX (refined): event mood tags — concerts/theatre/jazz => Culture, Nightlife only explicit party terms; removed generic 'musica'/'notte'/' dj ' false triggers; re-tagged all 113 events"
    implemented: true
    working: "NA"
    file: "backend/server.py (_guess_moods)"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Final distribution: tradition 102, food 28, wild 17, nightlife 0. No event wrongly tagged nightlife. NEEDS testing_agent verification of specific concert/theatre events being mood-tradition (not nightlife)."
frontend:
  - task: "Map: radius up to 500km (30/100/200/300/500) to cover all Sardinia; stacked UPPERCASE two-line category labels"
    implemented: true
    working: "NA"
    file: "frontend/app/(tabs)/map.tsx, frontend/app/(tabs)/discover.tsx, frontend/src/i18n.ts (moodLabelStacked)"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "radius pills radius-30/100/200/300/500. Category chips render stacked uppercase (e.g. TRADIZIONE / CULTURA). Verified via screenshot."
  - task: "Initial intro/landing page (what is Lumi + mission) shown on first launch with gating"
    implemented: true
    working: "NA"
    file: "frontend/app/intro.tsx, frontend/app/index.tsx, frontend/app/_layout.tsx"
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "index.tsx checks lumi_intro_seen (SecureStore/localStorage); first launch -> /intro; 'Inizia' (intro-start) sets flag and routes to tabs. Verified via screenshot on fresh browser."

agent_communication:
  - agent: "main"
    message: "Verify: (1) TAGS — GET /api/events?status_filter=approved: mood-nightlife count is 0 (or tiny); every event whose title contains 'Concerto','Teatro','Jazz','Branduardi','Biondi','Capossela' has 'mood-tradition' and NOT 'mood-nightlife'. (2) MAP radius — /map radius-200, radius-300, radius-500 pills exist and selecting radius-500 shows more/all events; category chips (cat-mood-*) show stacked uppercase labels and filter. (3) INTRO — on a FRESH browser (no localStorage), root '/' shows the intro screen (testID intro-screen) with 'Mappa turistica per una Sardegna sostenibile' and 'La Nostra Missione'; tapping intro-start navigates into the tabs (Discover). After that, reloading should go straight to tabs. (4) Regression: discover feed, event detail, language switch, admin login admin@lumi.app/admin123. Do NOT trigger /admin/import-sites/run. Creds in /app/memory/test_credentials.md."

  - agent: "main"
    message: "SDK 54→58 upgrade completed + iteration_28 fixes applied: event detail non-blocking POIs w/ overpass cache+mirror, auth closeAuth fallback, anonymous recos skipped. Icons migrated to @react-native-vector-icons. All verified on web."
