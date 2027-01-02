import React, { useEffect, useState, useCallback, useMemo, useRef } from "react";
import {
  View, Text, StyleSheet, ScrollView, FlatList, Pressable,
  ActivityIndicator, RefreshControl, TextInput, Linking, Platform, useWindowDimensions } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import * as Location from "expo-location";
import { colors, spacing, radius, font, titleFont, mottoFont, monoFont, moodColor, INK, LUCE, SEA, WINE, ON_DARK, BRAND_GREEN, LIME, LOGO_SMALL } from "@/src/theme";
import { EventCard, EventDay } from "@/src/components/EventText";
import TitleText from "@/src/components/TitleText";
import LumiIsland from "@/src/components/LumiIsland";
import TownTile from "@/src/components/TownTile";
import Sheet from "@/src/components/Sheet";
import { toLights, Light } from "@/src/island/lights";
import { TOWN_POINTS } from "@/src/island/towns";
import { useAuth } from "@/src/auth";
import { openOut } from "@/src/open-out";
import { findTrails, trailFacts, Trail } from "@/src/sentieri";
import { useDropDeleted } from "@/src/deletedEvents";
import { hasTime, lastDay, romeDay, ROME, priceText } from "@/src/eventTime";
import { guessTowns } from "@/src/town-guess";
import { t, localizedTitle, localizedDesc, localizedMood, isAutoTranslated, Lang } from "@/src/i18n";
import { DropPanel, DropRow, anchorOf, type Anchor } from "@/src/components/DropMenu";


const LANGS: { code: Lang; label: string; flag: string }[] = [
  { code: "it", label: "Italiano", flag: "🇮🇹" },
  { code: "en", label: "English", flag: "🇬🇧" },
  { code: "de", label: "Deutsch", flag: "🇩🇪" },
  { code: "fr", label: "Français", flag: "🇫🇷" },
  { code: "es", label: "Español", flag: "🇪🇸" },
];

const NEW_YEAR = "mood-newyear";
const NEAR_KM = 80;
// where the picture of each area is centred: lat, lon, zoom
const AREAS: Record<string, [number, number, number]> = {
  "provincia-sassari": [40.72, 8.75, 95], "provincia-cagliari": [39.3, 9.15, 95], "provincia-nuoro": [40.3, 9.4, 95], "provincia-gallura": [40.95, 9.35, 110],
  "provincia-oristano": [39.95, 8.65, 110], "provincia-sulcis": [39.2, 8.5, 120], "provincia-ogliastra": [39.85, 9.6, 120], "provincia-medio-campidano": [39.55, 8.75, 120],
};
const locale = (lang: string) => (lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT");

const DEFAULT_LOC = { lat: 40.5580, lon: 8.3180, label: "Alghero" }; // Sardinia default
const WHEN_OPTIONS = ["when_today", "when_tonight", "when_tomorrow", "when_weekend", "when_week", "when_all"] as const;
const USUAL = "when_week";   // what the home shows when nobody has chosen
const WHEN_MAP: Record<string, string> = {
  when_all: "all",
  when_today: "today",
  when_tonight: "tonight",
  when_tomorrow: "tomorrow",
  when_weekend: "weekend",
  when_week: "week",
};

type Mood = { id: string; slug: string; name_it: string; name_en: string; name_de: string; icon: string; color: string };
type EventT = {
  id: string; title_it: string; title_en?: string; title_de?: string;
  location_name: string; start_datetime: string; end_datetime?: string;
  is_free: boolean; price?: number; image_url?: string;
  mood_ids: string[]; distance_km?: number;
  latitude: number; longitude: number; address_complete?: string; description_it?: string;
};


export default function DiscoverScreen() {
  const router = useRouter();
  const { lang, setLang, apiFetch, user, unreadCount, refreshNotifications } = useAuth();
  const [moods, setMoods] = useState<Mood[]>([]);
  const [menuOpen, setMenuOpen] = useState(false);
  const [langOpen, setLangOpen] = useState(false);
  const [selectedMoods, setSelectedMoods] = useState<string[]>([]);
  const [activeFilter, setActiveFilter] = useState<"cosa" | "dove" | "quando" | null>(null);
  const [anchor, setAnchor] = useState<Anchor | null>(null);
  const [whenKey, setWhenKey] = useState<string>(USUAL);
  const [allEvents, setEvents] = useState<EventT[]>([]);   // the whole island: the lights and the list come from here
  const [nearby, setNearby] = useState(true);              // the list keeps to 80 km around you, the lights do not
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loc, setLoc] = useState<{ lat: number; lon: number; label: string }>(DEFAULT_LOC);
  // "none": we do not know where you are, so the list shows the whole island and no distances
  const [place, setPlace] = useState<"none" | "asking" | "here" | "denied">("none");
  const [viewMode, setViewMode] = useState<"list" | "grid">("grid");
  const [city, setCity] = useState<string | null>(null);
  const [recos, setRecos] = useState<any[]>([]);
  // holiday season: New Year section on the home, and it opens the "what" filter
  const now0 = new Date();
  const festive = now0.getMonth() === 11;   // "Verso Capodanno" shows in December only and comes back by itself every year
  const [nye, setNye] = useState<any[]>([]);
  useEffect(() => {
    if (!festive) return;
    (async () => {
      try {
        const r = await apiFetch("/api/events/holidays");
        if (r.ok) setNye((await r.json()).capodanno || []);
      } catch { /* the section stays hidden */ }
    })();
  }, [festive, apiFetch]);
  // weekly recap of the towns and provinces with many events
  const [recap, setRecap] = useState<{ dates: string; towns: any[]; areas: any[] } | null>(null);
  useEffect(() => {
    apiFetch("/api/recap").then((r) => (r.ok ? r.json() : null)).then((d) => d && setRecap(d)).catch(() => { /* the section stays hidden */ });
  }, [apiFetch]);
  const [search, setSearch] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [poiResults, setPoiResults] = useState<any[]>([]);
  const [trails, setTrails] = useState<Trail[]>([]);
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const [calMonth, setCalMonth] = useState(() => { const n = new Date(); return new Date(n.getFullYear(), n.getMonth(), 1); });
  const [weekCount, setWeekCount] = useState<number | null>(null);
  const [townCounts, setTownCounts] = useState<Record<string, number>>({});
  const listRef = useRef<FlatList<any>>(null);
  const searchRef = useRef<any>(null);
  const [heroH, setHeroH] = useState(600);
  const [stuck, setStuck] = useState(false);
  const [zoomed, setZoomed] = useState(false);
  const [replay, setReplay] = useState(0);
  const [resetMap, setResetMap] = useState(0);
  const [openLight, setOpenLight] = useState<Light<EventT> | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const r = await apiFetch("/api/events/town-counts?when=week");
        if (r.ok) {
          const list: { name: string; count: number }[] = await r.json();
          setTownCounts(Object.fromEntries(list.map((x) => [x.name, x.count])));
        }
      } catch { /* silent: the map simply shows no stars */ }
    })();
  }, [apiFetch]);

  useEffect(() => {
    (async () => {
      try {
        const r = await apiFetch("/api/events/count?when=week");
        if (r.ok) { const d = await r.json(); setWeekCount(d.count ?? null); }
      } catch { /* silent */ }
    })();
  }, [apiFetch]);

  const { width: winW, height: winH } = useWindowDimensions();
  const cols = viewMode === "list" ? 1 : winW >= 1100 ? 4 : winW >= 760 ? 3 : 2;
  const cellW = (Math.min(winW, 1240) - spacing.lg * 2 - 12 * (cols - 1)) / cols;
  // "Installa l'app": the browser offers installing only once by itself; keep its offer and show our own button
  const [installEvt, setInstallEvt] = useState<any>(null);
  useEffect(() => {
    if (Platform.OS !== "web" || typeof window === "undefined") return;
    const w: any = window;
    if (w.matchMedia?.("(display-mode: standalone)").matches) return;
    if (w.__lumiInstall) setInstallEvt(w.__lumiInstall);
    const onPrompt = (e: any) => { e.preventDefault(); w.__lumiInstall = e; setInstallEvt(e); };
    const onDone = () => { w.__lumiInstall = null; setInstallEvt(null); };
    window.addEventListener("beforeinstallprompt", onPrompt);
    window.addEventListener("appinstalled", onDone);
    return () => { window.removeEventListener("beforeinstallprompt", onPrompt); window.removeEventListener("appinstalled", onDone); };
  }, []);
  const doInstall = async () => {
    if (!installEvt) return;
    installEvt.prompt();
    try { await installEvt.userChoice; } catch { /* */ }
    (window as any).__lumiInstall = null;
    setInstallEvt(null);
  };
  const findMe = useCallback(async (ask: boolean) => {
    try {
      if (ask) setPlace("asking");
      const { status } = ask ? await Location.requestForegroundPermissionsAsync() : await Location.getForegroundPermissionsAsync();
      if (status !== "granted") { if (ask) setPlace("denied"); return; }
      const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
      setLoc({ lat: pos.coords.latitude, lon: pos.coords.longitude, label: "" });
      setNearby(true);
      setPlace("here");
    } catch { if (ask) setPlace("denied"); }
  }, []);
  // who already said yes is placed at once; the others are asked only when they tap "Usa la mia posizione"
  useEffect(() => { findMe(false); }, [findMe]);

  useEffect(() => {
    (async () => {
      const r = await apiFetch("/api/moods");
      if (r.ok) setMoods(await r.json());
    })();
  }, [apiFetch]);

  const asked = useRef(0);
  const loadEvents = useCallback(async () => {
    const when = WHEN_MAP[whenKey] || "week";
    const here = place === "here";
    const params = new URLSearchParams(here ? { lat: String(loc.lat), lon: String(loc.lon), radius_km: "500", when } : { when });
    if (selectedMoods.length) params.set("mood_id", selectedMoods.join(","));
    // New Year's Eve is on one date all over the island: no distance or "this week" limits
    if (selectedMoods.includes(NEW_YEAR) && whenKey === USUAL) params.set("when", "all");
    if (city) params.set("city", city);
    if (debouncedQ) params.set("q", debouncedQ);
    if (selectedDate) params.set("date", selectedDate);
    params.set("light", "1");   // the first lines of the texts are enough here
    const mine = ++asked.current;
    let found: EventT[] | null = null;
    try {
      const r = await apiFetch(`/api/events?${params.toString()}`);
      if (r.ok) found = await r.json();
    } catch { /* offline: what is on screen stays */ }
    if (mine !== asked.current) return;   // the filters changed while waiting: a newer answer is coming
    if (found) setEvents(here ? found : bySoonest(found));
    setLoading(false);
    setRefreshing(false);
  }, [loc, place === "here", whenKey, selectedMoods, city, debouncedQ, selectedDate, apiFetch]);

  // full-screen spinner only the first time: afterwards the list (and the search bar inside it)
  // stays on screen while new results load, otherwise typing lost focus at every letter
  useEffect(() => { loadEvents(); }, [loadEvents]);

  const onRefresh = () => { setRefreshing(true); loadEvents(); };

  useEffect(() => {
    const id = setTimeout(() => setDebouncedQ(search.trim()), 400);
    return () => clearTimeout(id);
  }, [search]);

  useEffect(() => {
    if (!debouncedQ) { setPoiResults([]); return; }
    (async () => {
      try {
        const params = new URLSearchParams({ q: debouncedQ, lat: String(loc.lat), lon: String(loc.lon) });
        const r = await apiFetch(`/api/pois?${params.toString()}`);
        if (r.ok) setPoiResults((await r.json()).slice(0, 10));
      } catch { /* silent */ }
    })();
  }, [debouncedQ, loc.lat, loc.lon, apiFetch]);

  // trails with the words of the search, next to the places
  useEffect(() => {
    setTrails([]);
    if (debouncedQ.length < 3) return;
    let on = true;
    findTrails(debouncedQ, false).then((f) => { if (on) setTrails([...f.trails, ...f.near]); }).catch(() => { /* the events stay */ });
    return () => { on = false; };
  }, [debouncedQ]);

  useDropDeleted(useCallback((keep) => {
    setOpenLight((p) => p && { ...p, events: p.events.filter(keep) });
    setEvents((p) => p.filter(keep));
    setNye((p) => p.filter(keep));
    setRecos((p) => p.filter((r) => keep({ id: r.event_id })));
  }, []));
  useFocusEffect(useCallback(() => { refreshNotifications(); }, [refreshNotifications]));

  useEffect(() => {
    if (!user) { setRecos([]); return; }
    (async () => {
      try {
        const params = new URLSearchParams({ lat: String(loc.lat), lon: String(loc.lon), lang });
        const r = await apiFetch(`/api/ai/recommendations?${params.toString()}`);
        if (r.ok) { const d = await r.json(); setRecos(d.items || []); }
      } catch { /* silent */ }
    })();
  }, [loc.lat, loc.lon, lang, apiFetch, user]);

  // after the first sign-in, invite once to create the community profile
  useEffect(() => {
    if (!user) return;
    let key = "";
    try { key = `lumi_profile_asked_${user.id}`; if (typeof localStorage !== "undefined" && localStorage.getItem(key)) return; } catch { /* no storage */ }
    apiFetch("/api/auth/me").then((r) => (r.ok ? r.json() : null)).then((d) => {
      if (d && !d.profile_done) {
        try { if (key && typeof localStorage !== "undefined") localStorage.setItem(key, "1"); } catch { /* ignore */ }
        router.push({ pathname: "/profilo-modifica", params: { first: "1" } });
      }
    }).catch(() => {});
  }, [user?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const LOCALE = locale(lang);
  const fmtISO = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const todayISO = romeDay(new Date());
  const openEvent = (id: string) => { setOpenLight(null); router.push({ pathname: "/event/[id]", params: { id } }); };

  const filtersActive = selectedMoods.length > 0 || !!city || whenKey !== USUAL || !!selectedDate;
  const resetFilters = () => { setSelectedMoods([]); setCity(null); setWhenKey(USUAL); setSelectedDate(null); setActiveFilter(null); };
  const toggleMood = (id: string) => setSelectedMoods((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]);

  // Same rule as always: 80 km around you, except when searching, for a town, for a day and for New Year's Eve
  const nearRule = !debouncedQ && !city && !selectedDate && !selectedMoods.includes(NEW_YEAR);
  const events = useMemo(() => (nearRule && nearby && place === "here" ? allEvents.filter((e) => (e.distance_km ?? 0) <= NEAR_KM) : allEvents), [allEvents, nearRule, nearby, place]);
  const lights = useMemo(() => toLights<EventT>(allEvents), [allEvents]);
  const focus = useMemo(() => {
    if (!city) return null;
    const p = TOWN_POINTS.find((x) => x[0] === city), l = lights.find((x) => x.name === city);
    return p ? { lat: p[1], lon: p[2] } : l ? { lat: l.lat, lon: l.lon } : null;
  }, [city, lights]);
  // the lights of this week stay behind the pictures of the towns while the filters change
  const [weekLights, setWeekLights] = useState<Light<EventT>[]>([]);
  useEffect(() => { if (!filtersActive && !debouncedQ && lights.length) setWeekLights(lights); }, [lights]); // eslint-disable-line react-hooks/exhaustive-deps

  const guesses = useMemo(() => (debouncedQ && !allEvents.length ? guessTowns(debouncedQ) : []), [debouncedQ, allEvents]);
  const plain = !filtersActive && !debouncedQ;
  const shownCount = plain && weekCount != null ? weekCount : allEvents.length;
  const many = shownCount === 1 ? t(lang, "home_event") : t(lang, "recap_events");
  const countLabel = selectedDate
    ? `${many} ${new Date(selectedDate + "T12:00:00").toLocaleDateString(LOCALE, { weekday: "short", day: "numeric", month: "short" })}`
    : debouncedQ || whenKey === "when_all" || selectedMoods.includes(NEW_YEAR) ? `${many} ${t(lang, "home_coming")}`
    : whenKey === USUAL ? (shownCount === 1 ? `${many} ${t(lang, "events_this_week").split(" ").slice(1).join(" ")}` : t(lang, "events_this_week"))
    : `${many} ${t(lang, whenKey).toLowerCase()}`;

  // days of the calendar shine more when they have more events; asked only when the calendar opens
  const [dayCounts, setDayCounts] = useState<Record<string, number> | null>(null);
  useEffect(() => {
    if (activeFilter !== "quando" || dayCounts) return;
    apiFetch(`/api/events?${new URLSearchParams({ lat: String(DEFAULT_LOC.lat), lon: String(DEFAULT_LOC.lon), radius_km: "500", when: "all", light: "1" })}`)
      .then((r) => (r.ok ? r.json() : null))
      .then((l: EventT[] | null) => {
        if (!l) return;
        const n: Record<string, number> = {};
        for (const e of l) { const d = romeDay(e.start_datetime); n[d] = (n[d] || 0) + 1; }
        setDayCounts(n);
      }).catch(() => { /* the calendar works without */ });
  }, [activeFilter, dayCounts, apiFetch]);

  const calCells: (Date | null)[] = (() => {
    const y = calMonth.getFullYear(), m = calMonth.getMonth();
    const lead = (new Date(y, m, 1).getDay() + 6) % 7;
    const nDays = new Date(y, m + 1, 0).getDate();
    return [...Array(lead).fill(null), ...Array.from({ length: nDays }, (_, i) => new Date(y, m, i + 1))];
  })();
  const weekDayLabels = Array.from({ length: 7 }, (_, i) =>
    new Date(2024, 0, 1 + i).toLocaleDateString(LOCALE, { weekday: "narrow" }));
  const canPrevMonth = calMonth > new Date(new Date().getFullYear(), new Date().getMonth(), 1);

  // in the holiday season New Year comes first
  const shownMoods = festive
    ? [...moods.filter((m) => m.id === NEW_YEAR), ...moods.filter((m) => m.id !== NEW_YEAR)]
    : moods.filter((m) => m.id !== NEW_YEAR);
  const towns = Object.entries(townCounts).sort((x, y) => y[1] - x[1]).slice(0, 24);
  const goTop = () => listRef.current?.scrollToOffset({ offset: 0, animated: true });

  /* ---------- pieces of the page ---------- */
  const chip = (label: string, on: boolean, press: () => void, testID: string, extra?: { n?: number; dot?: string }) => (
    <DropRow key={testID} item={{ key: testID, label, on, ...extra }} onPress={press} testID={testID} />
  );

  const filterSheet = (
    <DropPanel anchor={activeFilter ? anchor : null} onClose={() => setActiveFilter(null)} testID={`dropdown-${activeFilter || "none"}`}>
      {activeFilter === "cosa" && (
        <View>
          {chip(t(lang, "all_moods"), selectedMoods.length === 0, () => { setSelectedMoods([]); setActiveFilter(null); }, "opt-cosa-all")}
          {shownMoods.map((m) => chip(localizedMood(lang as Lang, m), selectedMoods.includes(m.id), () => { toggleMood(m.id); setActiveFilter(null); goTop(); }, `opt-cosa-${m.id}`, { dot: moodColor(m.id) }))}
          {chip(t(lang, "biz_title"), false, () => { setActiveFilter(null); router.push("/aziende"); }, "opt-cosa-aziende", { dot: INK })}
        </View>
      )}
      {activeFilter === "dove" && (
        <View>
          {chip(t(lang, "home_island"), !city, () => { setCity(null); setActiveFilter(null); }, "opt-dove-all")}
          {towns.map(([c, n]) => chip(c, city === c, () => { setCity(c); setActiveFilter(null); goTop(); }, `opt-dove-${c}`, { n }))}
        </View>
      )}
      {activeFilter === "quando" && (
        <>
          <View>
            {WHEN_OPTIONS.map((k) => chip(t(lang, k), !selectedDate && whenKey === k, () => { setWhenKey(k); setSelectedDate(null); setActiveFilter(null); goTop(); }, `opt-quando-${k}`))}
          </View>
          <View style={styles.calBox}>
          <View style={styles.calNavRow} testID="quando-calendar">
            <Pressable disabled={!canPrevMonth} onPress={() => setCalMonth(new Date(calMonth.getFullYear(), calMonth.getMonth() - 1, 1))} style={styles.calArrow} testID="cal-prev">
              <Ionicons name="chevron-back" size={22} color={canPrevMonth ? INK : colors.border} />
            </Pressable>
            <Text style={styles.calMonthText}>{calMonth.toLocaleDateString(LOCALE, { month: "long", year: "numeric" })}</Text>
            <Pressable onPress={() => setCalMonth(new Date(calMonth.getFullYear(), calMonth.getMonth() + 1, 1))} style={styles.calArrow} testID="cal-next">
              <Ionicons name="chevron-forward" size={22} color={INK} />
            </Pressable>
          </View>
          <View style={styles.calGrid}>
            {weekDayLabels.map((w, i) => <View key={`h${i}`} style={styles.calCell}><Text style={styles.calWeekDay}>{w}</Text></View>)}
            {calCells.map((d, i) => {
              if (!d) return <View key={`e${i}`} style={styles.calCell} />;
              const iso = fmtISO(d), past = iso < todayISO, sel = selectedDate === iso;
              const light = past ? 0 : Math.min(1, (dayCounts?.[iso] || 0) / 18);
              return (
                <Pressable key={iso} disabled={past} onPress={() => { setSelectedDate(sel ? null : iso); setActiveFilter(null); goTop(); }} style={styles.calCell} testID={`cal-day-${iso}`}>
                  <View style={[styles.calDay, light > 0 && ({ backgroundColor: `rgba(255,240,166,${(0.12 + light * 0.5).toFixed(2)})`, boxShadow: `0px 0px ${Math.round(4 + light * 10)}px rgba(255,240,166,${(light * 0.6).toFixed(2)})` } as any), iso === todayISO && styles.calToday, sel && styles.calSel]}>
                    <Text style={[styles.calCellText, past && { color: "rgba(253,240,243,0.4)" }, sel && { color: INK }]}>{d.getDate()}</Text>
                  </View>
                </Pressable>
              );
            })}
          </View>
          <Text style={styles.calHint}>{t(lang, "home_more_light")}</Text>
          </View>
        </>
      )}
    </DropPanel>
  );

  const moodLabel = selectedMoods.length === 1 ? localizedMood(lang as Lang, moods.find((m) => m.id === selectedMoods[0]) || ({} as any)) : "";
  const filterButtons = (tag: string) => (
    <View style={styles.filterBar}>
      {([
        ["cosa", selectedMoods.length > 0, moodLabel || (selectedMoods.length ? `${t(lang, "filter_what")} ${selectedMoods.length}` : t(lang, "filter_what"))],
        ["dove", !!city, city || t(lang, "filter_where")],
        ["quando", !!selectedDate || whenKey !== USUAL, selectedDate
          ? new Date(selectedDate + "T12:00:00").toLocaleDateString(LOCALE, { day: "numeric", month: "short" })
          : whenKey !== USUAL ? t(lang, whenKey) : t(lang, "filter_when")],
      ] as ["cosa" | "dove" | "quando", boolean, string][]).map(([k, on, label]) => (
        <Pressable key={k} onPress={(e) => anchorOf(e, (a) => { setAnchor(a); setActiveFilter(k); })} style={[styles.filterBtn, on && styles.filterBtnOn]} testID={`filter-${k}${tag}`}>
          <Text style={[styles.filterLabel, on && { color: "#FFFFFF" }]} numberOfLines={1}>{label}</Text>
          <Ionicons name="chevron-down" size={14} color={on ? "#FFFFFF" : INK} />
        </Pressable>
      ))}
    </View>
  );

  const wide = winW > 760;
  const addEvent = () => router.push(user ? "/create-event" : "/auth?next=/create-event");
  const hero = (
    <View onLayout={(e) => setHeroH(e.nativeEvent.layout.height)} testID="discover-hero">
      <View style={{ height: Math.max(wide ? 460 : 350, winH - 300) }}>
        <LumiIsland lights={loading ? null : lights} focus={focus} replay={replay} reset={resetMap} label={t(lang, "home_map_label")} onZoomed={setZoomed}
          onSelect={(key) => key.startsWith("biz:") ? router.push({ pathname: "/azienda/[id]", params: { id: key.slice(4) } }) : setOpenLight(lights.find((l) => l.key === key) || null)} />
        <Pressable style={[styles.brand, { maxWidth: Math.min(222, winW - 180) }]} onPress={() => { setCity(null); setReplay((n) => n + 1); }} accessibilityRole="button" accessibilityLabel="LUMI" testID="header-brand">
          <Image source={LOGO_SMALL} style={styles.logo} contentFit="contain" alt="LUMI" accessibilityLabel="LUMI" testID="header-logo" />
          <Text style={[styles.brandText, winW < 390 && { fontSize: 13.5, lineHeight: 17 }]} testID="header-tagline">{t(lang, "home_tagline")}</Text>
        </Pressable>
        <View style={styles.topBtns}>
          <Pressable onPress={() => setLangOpen(true)} style={styles.topBtn} accessibilityRole="button" accessibilityLabel={t(lang, "language")} testID="header-lang-btn">
            <Text style={styles.topBtnText}>{lang.toUpperCase()}</Text>
          </Pressable>
          <Pressable onPress={() => Linking.openURL("https://www.instagram.com/luminerasardegna/")} style={styles.topBtn} accessibilityRole="button" accessibilityLabel="Instagram" testID="header-instagram-btn">
            <Ionicons name="logo-instagram" size={20} color={INK} />
          </Pressable>
          <Pressable onPress={() => { refreshNotifications(); setMenuOpen(true); }} style={styles.topBtn} accessibilityRole="button" accessibilityLabel="Menu" testID="header-menu-btn">
            <Ionicons name="ellipsis-vertical" size={20} color={INK} />
            {user && unreadCount > 0 && <View style={styles.badgeDot} testID="notif-dot" />}
          </Pressable>
        </View>
        <Pressable onPress={addEvent} style={styles.addBtn} accessibilityRole="button" testID="hero-add-event">
          <Ionicons name="add" size={24} color={INK} />
          <Text style={styles.addText}>{t(lang, "add_event")}</Text>
        </Pressable>
        {!loading && (
          <View style={styles.count} pointerEvents="none" testID="hero-week-count">
            <CountUp value={shownCount} />
            <Text style={styles.countText}>{countLabel}</Text>
          </View>
        )}
        {(zoomed || !!city) && (
          <Pressable onPress={() => { if (city) setCity(null); else setResetMap((n) => n + 1); }} style={styles.wholeBtn} testID="map-whole">
            <Text style={styles.wholeText}>{t(lang, "home_island")}</Text>
          </Pressable>
        )}
        {installEvt && !zoomed && !city && (
          <Pressable onPress={doInstall} style={styles.installBtn} accessibilityRole="button" testID="header-install-btn">
            <Ionicons name="download-outline" size={18} color={INK} />
            <Text style={styles.installText}>{t(lang, "install_app")}</Text>
          </Pressable>
        )}
      </View>
      <View style={styles.bar}>
        <View style={styles.inner}>
          <TitleText style={[styles.invite, { fontSize: Math.min(20, (winW < 380 ? 18 : 20) * (lang === "es" ? 0.9 : 1)) }]} numberOfLines={1} testID="hero-title">{t(lang, "hero_events_title").replace(/\n/g, " ")}</TitleText>
          <View style={styles.searchBar} testID="discover-search-bar">
            <Ionicons name="search" size={18} color={INK} />
            <TextInput ref={searchRef} value={search} onChangeText={setSearch} placeholder={t(lang, "search_placeholder")} placeholderTextColor="#5A6C88"
              style={styles.searchInput} returnKeyType="search" autoCorrect={false} testID="discover-search-input" />
            {search.length > 0 && (
              <Pressable onPress={() => setSearch("")} hitSlop={12} testID="discover-search-clear"><Ionicons name="close-circle" size={20} color={INK} /></Pressable>
            )}
          </View>
          {filterButtons("")}
        </View>
      </View>
    </View>
  );

  const placesHeader = debouncedQ && poiResults.length > 0 ? (
    <View style={[styles.section, { backgroundColor: "#E9F4F3" }]} testID="search-places">
      <View style={styles.inner}>
        <TitleText style={styles.h2}>{t(lang, "search_places")}</TitleText>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.rowWrap} contentContainerStyle={styles.row}>
          {poiResults.map((p) => (
            <Pressable
              key={p.id}
              onPress={() => router.push({ pathname: "/poi/[id]", params: { id: p.id, name: p.name, kind: p.kind, description: p.description || "", source_name: p.source_name || "", source_url: p.source_url || "", distance_km: p.distance_km != null && place === "here" ? String(p.distance_km) : "", lat: String(p.latitude), lon: String(p.longitude) } })}
              style={[styles.miniCard, styles.placeCard, { backgroundColor: "#FFFFFF" }]}
              testID={`place-${p.id}`}
            >
              <Text style={styles.cardTitle} numberOfLines={3}>{p.name}</Text>
              {p.distance_km != null && place === "here" ? <Text style={styles.meta}>{Number(p.distance_km).toFixed(1)} km</Text> : null}
            </Pressable>
          ))}
        </ScrollView>
      </View>
    </View>
  ) : null;

  const trailsHeader = debouncedQ && trails.length > 0 ? (
    <View style={[styles.section, { backgroundColor: "#EEF3E9" }]} testID="search-trails">
      <View style={styles.inner}>
        <TitleText style={styles.h2}>{t(lang, "trail_title")}</TitleText>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.rowWrap} contentContainerStyle={styles.row}>
          {trails.slice(0, 10).map((x) => (
            <Pressable key={x.url} onPress={() => openOut(x.url)} accessibilityRole="link" style={[styles.miniCard, styles.placeCard, { backgroundColor: "#FFFFFF" }]} testID="home-trail">
              <Text style={styles.cardTitle} numberOfLines={3}>{x.title}</Text>
              <Text style={styles.meta}>{x.closed ? t(lang, "trail_closed") : trailFacts(x, LOCALE)}</Text>
            </Pressable>
          ))}
        </ScrollView>
        <Pressable onPress={() => router.push({ pathname: "/itinerari", params: { q: debouncedQ } })} style={styles.share} testID="home-trails-all">
          <Text style={styles.shareText}>{t(lang, "trail_see_all")}</Text><Ionicons name="chevron-forward" size={14} color={INK} />
        </Pressable>
      </View>
    </View>
  ) : null;

  const recapHeader = recap && recap.towns.length + recap.areas.length > 0 ? (
    <View style={[styles.section, { paddingTop: 14 }]} testID="home-recap">
      <View style={styles.inner}>
        <TitleText style={styles.h2}>{t(lang, "recap_title")}</TitleText>
        <Text style={styles.sub}>{t(lang, "recap_sub")}</Text>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.rowWrap} contentContainerStyle={styles.row}>
          {[...recap.towns.slice(0, 6), ...recap.areas].map((z) => {
            const town = TOWN_POINTS.find((x) => x[0] === z.name), area = AREAS[z.zone];
            const at = town ? { lat: town[1], lon: town[2] } : area ? { lat: area[0], lon: area[1], scale: area[2] } : { lat: 40.07, lon: 8.98, scale: 60 };
            const page = () => router.push({ pathname: "/settimana/[zona]", params: { zona: z.zone } });
            return (
              <View key={z.zone}>
                <Pressable onPress={() => { if (town) { setCity(z.name); goTop(); } else page(); }} style={styles.tile} testID={`home-recap-${z.zone}`}>
                  <TownTile name={z.name} {...at} lights={weekLights} />
                  <View style={styles.tileText}>
                    <Text style={styles.tileName} numberOfLines={2}>{z.name}</Text>
                    <Text style={styles.tileCount}>{z.count} {t(lang, z.count === 1 ? "home_event" : "recap_events")}</Text>
                  </View>
                </Pressable>
                <Pressable onPress={page} style={styles.share} testID={`home-recap-share-${z.zone}`}>
                  <Text style={styles.shareText}>{t(lang, "home_share")}</Text><Ionicons name="chevron-forward" size={14} color={INK} />
                </Pressable>
              </View>
            );
          })}
        </ScrollView>
      </View>
    </View>
  ) : null;

  const festiveHeader = festive && nye.length > 0 ? (
    <View style={[styles.section, { backgroundColor: "#EEF3E9" }]} testID="home-feste">
      <View style={styles.inner}>
        <TitleText style={styles.h2}>{t(lang, "feste_title")}</TitleText>
        <Text style={styles.sub}>{t(lang, "feste_sub")}</Text>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.rowWrap} contentContainerStyle={styles.row}>
          {nye.slice(0, 12).map((ev) => (
            <EventCard key={ev.id} id={ev.id} title={localizedTitle(lang as Lang, ev)} start={ev.start_datetime} place={ev.location_name} lang={lang}
              onPress={() => openEvent(ev.id)} style={[styles.miniCard, { backgroundColor: "#FFFFFF" }]} testID={`feste-${ev.id}`} />
          ))}
        </ScrollView>
        <View style={styles.festeBtns}>
          <Pressable onPress={() => router.push({ pathname: "/feste", params: { tab: "capodanno" } })} style={styles.festeBtn} testID="feste-all">
            <Text style={styles.festeBtnText}>{t(lang, "feste_newyear")} ({nye.length})</Text>
          </Pressable>
          <Pressable onPress={() => router.push({ pathname: "/feste", params: { tab: "feste" } })} style={styles.festeBtn} testID="feste-from20">
            <Text style={styles.festeBtnText}>{t(lang, "feste_from20")}</Text>
          </Pressable>
        </View>
      </View>
    </View>
  ) : null;

  const recoHeader = recos.length > 0 ? (
    <View style={[styles.section, { backgroundColor: "#E9F4F3" }]} testID="ai-recos">
      <View style={styles.inner}>
        <TitleText style={styles.h2}>{t(lang, "ai_recommended")}</TitleText>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.rowWrap} contentContainerStyle={styles.row}>
          {recos.map((rc) => (
            <EventCard key={rc.event_id} id={rc.event_id} title={rc.title} start={rc.start_datetime} place={rc.location_name} note={rc.reason} lang={lang}
              onPress={() => openEvent(rc.event_id)} style={[styles.miniCard, { backgroundColor: "#FFFFFF" }]} testID={`reco-${rc.event_id}`} />
          ))}
        </ScrollView>
      </View>
    </View>
  ) : null;

  const listTop = (
    <View style={[styles.section, { paddingBottom: spacing.md }]}>
      <View style={styles.inner}>
        <View style={styles.listHead}>
          <TitleText style={[styles.h2, { flex: 1 }]} testID="featured-title">{t(lang, filtersActive || debouncedQ ? "home_lit" : "featured_events")}</TitleText>
          <Pressable onPress={() => setViewMode((v) => (v === "grid" ? "list" : "grid"))} style={styles.viewBtn} accessibilityRole="button" accessibilityLabel={t(lang, viewMode === "grid" ? "view_list" : "home_island")} testID="view-toggle">
            <Ionicons name={viewMode === "grid" ? "list" : "grid"} size={20} color={INK} />
          </Pressable>
        </View>
        {nearRule && place !== "here" && (
          <View style={styles.nearRow}>
            <Text style={styles.nearText}>{t(lang, "home_island")}</Text>
            {place === "denied" ? <Text style={[styles.nearText, { color: colors.onSurfaceTertiary }]}>{t(lang, "location_off")}</Text> : (
              <Pressable onPress={() => findMe(true)} disabled={place === "asking"} style={styles.nearBtn} accessibilityRole="button" testID="use-location">
                <Ionicons name="locate-outline" size={18} color={INK} />
                <Text style={[styles.nearText, styles.nearLink]}>{t(lang, "use_location")}</Text>
              </Pressable>
            )}
          </View>
        )}
        {nearRule && place === "here" && (
          <Pressable onPress={() => setNearby((v) => !v)} style={styles.nearRow} testID="near-toggle">
            <Text style={styles.nearText}>{t(lang, nearby ? "home_radius" : "home_island")}</Text>
            <Text style={[styles.nearText, styles.nearLink]}>{t(lang, nearby ? "home_island" : "home_radius")}</Text>
          </Pressable>
        )}
        {filtersActive && (
          <Pressable onPress={resetFilters} style={styles.resetRow} testID="filter-reset">
            <Ionicons name="close" size={18} color={INK} />
            <Text style={styles.resetText}>{t(lang, "reset_filters")}</Text>
          </Pressable>
        )}
      </View>
    </View>
  );

  const listHeader = <>{hero}{loading ? null : <>{placesHeader}{trailsHeader}{debouncedQ || filtersActive ? null : <>{recapHeader}{festiveHeader}</>}{debouncedQ ? null : recoHeader}{listTop}</>}</>;

  // rows are built here (not with numColumns) so that switching grid and list never redraws the island
  const rows = useMemo(() => {
    const out: EventT[][] = [];
    for (let i = 0; i < events.length; i += cols) out.push(events.slice(i, i + cols));
    return out;
  }, [events, cols]);

  const menuItem = (icon: string, label: string, go: string, testID: string, badge?: number) => (
    <Pressable onPress={() => { setMenuOpen(false); router.push(go as any); }} style={styles.menuItem} testID={testID}>
      <Ionicons name={icon as any} size={22} color={INK} />
      <Text style={styles.menuItemText}>{label}</Text>
      {badge ? <View style={styles.menuBadge}><Text style={styles.menuBadgeText}>{badge}</Text></View> : null}
    </Pressable>
  );

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="discover-screen">
      <Sheet open={menuOpen} title="Menu" onClose={() => setMenuOpen(false)} testID="header-menu">
        {menuItem("business-outline", t(lang, "biz_title"), "/aziende", "menu-aziende-btn")}
        {menuItem("notifications-outline", t(lang, "notifications"), user ? "/notifications" : "/auth", "menu-notifications-btn", user ? unreadCount : 0)}
        {menuItem("sparkles-outline", t(lang, "ai_assistant"), "/assistant", "menu-assistant-btn")}
        {menuItem("compass-outline", t(lang, "perc_title"), "/itinerari", "menu-itinerari-btn")}
        {menuItem("library-outline", t(lang, "cult_title"), "/cultura", "menu-cultura-btn")}
        {menuItem("trail-sign-outline", t(lang, "ai_itinerary"), "/itinerary", "menu-itinerary-btn")}
      </Sheet>
      <Sheet open={langOpen} title={t(lang, "language")} onClose={() => setLangOpen(false)} testID="lang-menu">
        <View>{LANGS.map((l) => chip(`${l.flag} ${l.label}`, lang === l.code, () => { setLang(l.code); setLangOpen(false); }, `lang-${l.code}`))}</View>
      </Sheet>
      {filterSheet}
      <Sheet open={!!openLight} title={openLight?.name || ""} onClose={() => setOpenLight(null)} testID="light-sheet">
        {(openLight?.events || []).slice(0, 60).map((e) => (
          <Pressable key={e.id} onPress={() => openEvent(e.id)} style={styles.lightRow} testID={`light-event-${e.id}`}>
            <EventDay id={e.id} start={e.start_datetime} end={e.end_datetime} lang={lang} />
            <View style={{ flex: 1 }}>
              <Text style={styles.lightTitle} numberOfLines={3}>{localizedTitle(lang as Lang, e)}</Text>
              <Text style={styles.meta} numberOfLines={2}>{whenLabel(e, lang)}{e.location_name && e.location_name !== openLight?.name ? ` · ${e.location_name}` : ""}</Text>
            </View>
          </Pressable>
        ))}
      </Sheet>

      <FlatList
        ref={listRef}
        data={loading ? [] : rows}
        extraData={`${lang}${viewMode}${moods.length}`}
        keyExtractor={(r) => r[0].id}
        contentContainerStyle={{ paddingBottom: 120 }}
        keyboardShouldPersistTaps="handled"
        ListHeaderComponent={listHeader}
        ListEmptyComponent={loading
          ? <View style={styles.emptyWrap}><ActivityIndicator color={INK} /></View>
          : <View style={styles.emptyWrap}>
              <Text style={styles.emptyText}>{t(lang, "home_empty")}</Text>
              {guesses.length > 0 && (
                <View style={styles.guess} testID="search-guess">
                  <Text style={styles.emptyText}>{t(lang, "maybe_town")}</Text>
                  {guesses.map((g) => (
                    <Pressable key={g} onPress={() => { setSearch(g); goTop(); }} style={styles.resetRow} accessibilityRole="button" testID={`guess-${g}`}><Text style={styles.resetText}>{g}</Text></Pressable>
                  ))}
                </View>
              )}
            </View>}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        scrollEventThrottle={32}
        onScroll={(e: any) => { const s = e.nativeEvent.contentOffset.y > heroH - 70; if (s !== stuck) setStuck(s); }}
        renderItem={({ item }) => (
          <View style={styles.cards}>
            {item.map((e) => viewMode === "list"
              ? <EventRow key={e.id} event={e} moods={moods} lang={lang as Lang} onPress={() => openEvent(e.id)} />
              : <GridCard key={e.id} event={e} moods={moods} lang={lang as Lang} size={cellW} onPress={() => openEvent(e.id)} />)}
          </View>
        )}
      />

      {stuck && (
        <View style={styles.stuck} testID="filters-stuck">
          <View style={[styles.inner, { flexDirection: "row", alignItems: "center", gap: 6 }]}>
            <Pressable onPress={() => { goTop(); setTimeout(() => searchRef.current?.focus(), 450); }} style={styles.stuckSearch} accessibilityRole="button" accessibilityLabel={t(lang, "search_placeholder")} testID="stuck-search">
              <Ionicons name="search" size={20} color={debouncedQ ? WINE : INK} />
            </Pressable>
            <View style={{ flex: 1 }}>{filterButtons("-stuck")}</View>
          </View>
        </View>
      )}

      {stuck && (
        <Pressable onPress={addEvent} style={styles.fab} accessibilityRole="button" accessibilityLabel={t(lang, "add_event")} testID="discover-fab-create">
          <Ionicons name="add" size={30} color={INK} />
        </Pressable>
      )}
    </SafeAreaView>
  );
}

/** The number runs up while the lights come on. */
function CountUp({ value }: { value: number }) {
  const [n, setN] = useState(0);
  const from = useRef(0), first = useRef(true);
  useEffect(() => {
    if (Platform.OS !== "web" || window.matchMedia("(prefers-reduced-motion: reduce)").matches) { setN(value); return; }
    const a = from.current, ms = first.current ? 2700 : 450, t0 = performance.now();
    let id = 0;
    const step = (now: number) => {
      const k = Math.max(0, Math.min(1, (now - t0) / ms));
      from.current = Math.round(a + (value - a) * k); setN(from.current);
      if (k < 1) id = requestAnimationFrame(step); else first.current = false;
    };
    id = requestAnimationFrame(step);
    return () => cancelAnimationFrame(id);
  }, [value]);
  return <Text style={styles.countN}>{n}</Text>;
}

/** Today first, then the next days; what has been on for days comes after the events of today. */
function bySoonest(list: EventT[]): EventT[] {
  const today = romeDay(new Date());
  const key = (e: EventT) => (romeDay(e.start_datetime) < today ? `${today}~` : `${romeDay(e.start_datetime)}${e.start_datetime}`);
  return list.map((e) => [key(e), e] as const).sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0)).map((x) => x[1]);
}

function whenLabel(e: EventT, lang: string): string {
  const d = (x: string) => new Date(x).toLocaleDateString(locale(lang), { weekday: "short", day: "numeric", month: "short", ...ROME });
  const first = romeDay(e.start_datetime), last = lastDay(e.start_datetime, e.end_datetime), today = romeDay(new Date());
  if (last > first) return first < today ? `${t(lang as Lang, "home_until")} ${d(`${last}T12:00:00Z`)}` : `${d(e.start_datetime)} - ${d(`${last}T12:00:00Z`)}`;
  const day = first === today ? t(lang as Lang, "when_today").toLowerCase() : d(e.start_datetime);
  return hasTime(e.start_datetime) ? `${day}, ${new Date(e.start_datetime).toLocaleTimeString(locale(lang), { hour: "2-digit", minute: "2-digit", ...ROME })}` : day;
}

function Tags({ event, moods, lang }: { event: EventT; moods: Mood[]; lang: Lang }) {
  const mood = moods.find((m) => m.id === event.mood_ids?.[0]);
  return (
    <View style={styles.tags} pointerEvents="none">
      {mood && <View style={[styles.tag, { backgroundColor: "#FFFFFF" }]}><Text style={[styles.tagText, { color: moodColor(mood.id) }]}>{localizedMood(lang, mood)}</Text></View>}
      {event.is_free ? <View style={[styles.tag, { backgroundColor: LUCE }]}><Text style={[styles.tagText, { color: INK }]}>{t(lang, "free")}</Text></View>
        : event.price ? <View style={[styles.tag, { backgroundColor: LUCE }]}><Text style={[styles.tagText, { color: INK }]}>{priceText(event.price, lang)}</Text></View> : null}
    </View>
  );
}

function Translated({ event, lang }: { event: EventT; lang: Lang }) {
  if (!isAutoTranslated(lang, event)) return null;
  return (
    <View style={styles.translated} testID={`auto-translated-${event.id}`}>
      <Ionicons name="language-outline" size={13} color={colors.onSurfaceTertiary} /><Text style={styles.translatedText}>{t(lang, "auto_translated")}</Text>
    </View>
  );
}

function EventRow({ event, moods, lang, onPress }: { event: EventT; moods: Mood[]; lang: Lang; onPress: () => void }) {
  const desc = localizedDesc(lang, event);
  return (
    <Pressable onPress={onPress} style={styles.eventRow} testID={`event-card-${event.id}`}>
      <EventDay id={event.id} start={event.start_datetime} end={event.end_datetime} lang={lang} style={{ width: 76, alignSelf: "flex-start", minHeight: 84 }} />
      <View style={{ flex: 1 }}>
        <Tags event={event} moods={moods} lang={lang} />
        <Text style={[styles.cardTitle, { marginTop: 30 }]} numberOfLines={3}>{localizedTitle(lang, event)}</Text>
        <Text style={styles.meta} numberOfLines={3}>{whenLabel(event, lang)}{"\n"}{event.location_name}{event.distance_km != null ? ` · ${event.distance_km.toFixed(1)} km` : ""}</Text>
        {desc ? <Text style={styles.desc} numberOfLines={2}>{desc}</Text> : null}
        <Translated event={event} lang={lang} />
      </View>
    </Pressable>
  );
}

function GridCard({ event, moods, lang, size, onPress }: { event: EventT; moods: Mood[]; lang: Lang; size: number; onPress: () => void }) {
  const mood = moods.find((m) => m.id === event.mood_ids?.[0]);
  return (
    <EventCard id={event.id} title={localizedTitle(lang, event)} start={event.start_datetime} end={event.end_datetime} place={event.location_name} lang={lang}
      tag={[mood && localizedMood(lang, mood), event.is_free ? t(lang, "free") : event.price ? priceText(event.price, lang) : ""].filter(Boolean).join(" · ")} tagColor={mood && moodColor(mood.id)}
      note={isAutoTranslated(lang, event) ? t(lang, "auto_translated") : undefined}
      onPress={onPress} style={{ width: size, marginBottom: 14 }} testID={`event-grid-${event.id}`} />
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  inner: { width: "100%", maxWidth: 1240, alignSelf: "center" },
  brand: { position: "absolute", left: 8, top: 8, height: 76, flexDirection: "row", alignItems: "center", gap: 7, paddingLeft: 6, paddingRight: 8, borderRadius: 20, backgroundColor: "#FFFFFF" },
  logo: { width: 62, height: 66 },
  brandText: { flexShrink: 1, fontFamily: mottoFont(), fontSize: 15, lineHeight: 19, color: INK },
  topBtns: { position: "absolute", right: 8, top: 8, flexDirection: "row", gap: 4 },
  topBtn: { width: 44, height: 44, borderRadius: 22, backgroundColor: "#FFFFFF", alignItems: "center", justifyContent: "center" },
  addBtn: { position: "absolute", right: 8, top: 60, height: 46, flexDirection: "row", alignItems: "center", gap: 3, paddingLeft: 9, paddingRight: 14, borderRadius: 23, backgroundColor: "#FFFFFF" },
  addText: { fontFamily: font(600), fontSize: 14, lineHeight: 20, color: INK },
  topBtnText: { fontFamily: monoFont(), fontSize: 14, color: INK },
  badgeDot: { position: "absolute", top: 8, right: 9, width: 10, height: 10, borderRadius: 5, backgroundColor: LUCE, borderWidth: 1, borderColor: INK },
  count: { position: "absolute", left: 8, bottom: 8, maxWidth: 114, backgroundColor: "#FFFFFF", borderRadius: 14, paddingHorizontal: 10, paddingTop: 8, paddingBottom: 9 },
  countN: { fontFamily: titleFont(), fontSize: 30, lineHeight: 38, color: INK },
  countText: { fontFamily: monoFont(), fontSize: 13, lineHeight: 17, color: INK },
  wholeBtn: { position: "absolute", right: 10, bottom: 12, minHeight: 44, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: 16, borderRadius: 22, backgroundColor: LUCE, borderWidth: 1, borderColor: INK },
  installBtn: { position: "absolute", right: 8, bottom: 8, width: 84, minHeight: 72, justifyContent: "center", gap: 3, paddingHorizontal: 10, paddingVertical: 8, borderRadius: 14, backgroundColor: LUCE },
  installText: { fontFamily: monoFont(), fontSize: 13, lineHeight: 17, color: INK },
  wholeText: { fontFamily: monoFont(), fontSize: 14, color: INK },
  bar: { backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8", paddingHorizontal: 14, paddingTop: 16, paddingBottom: 18 },
  invite: { fontFamily: titleFont(), fontSize: 21, lineHeight: 27, color: INK, marginBottom: 10 },
  searchBar: { flexDirection: "row", alignItems: "center", gap: 10, height: 48, borderRadius: 24, borderWidth: 1, borderColor: "#E9D3DA", backgroundColor: "#FFFFFF", paddingHorizontal: 14, marginBottom: 8 },
  searchInput: { flex: 1, minWidth: 0, height: 48, fontFamily: font(400), fontSize: 16, color: INK, paddingVertical: 0, ...(Platform.OS === "web" ? ({ outlineStyle: "none" } as any) : null) },
  filterBar: { flexDirection: "row", gap: 6 },
  filterBtn: { flex: 1, minWidth: 0, height: 44, flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 2, paddingHorizontal: 11, borderRadius: 22, borderWidth: 1, borderColor: "#B9C6D6" },
  filterBtnOn: { backgroundColor: WINE, borderColor: WINE },
  filterLabel: { flexShrink: 1, fontFamily: monoFont(), fontSize: 14, color: INK },
  stuck: { position: "absolute", top: 0, left: 0, right: 0, zIndex: 5, backgroundColor: LIME, paddingHorizontal: 14, paddingVertical: 8 },
  stuckSearch: { width: 44, height: 44, borderRadius: 22, borderWidth: 1, borderColor: "#B9C6D6", alignItems: "center", justifyContent: "center" },
  section: { paddingHorizontal: 14, paddingTop: 34, paddingBottom: 36 },
  h2: { fontFamily: titleFont(), fontSize: 26, lineHeight: 33, color: INK },
  sub: { fontFamily: mottoFont(), fontSize: 16, lineHeight: 21, color: colors.onSurfaceTertiary, marginTop: 4 },
  rowWrap: { marginHorizontal: -14, marginTop: 14 },
  row: { gap: 10, paddingHorizontal: 14 },
  tile: { width: 156, height: 196, borderRadius: 8, overflow: "hidden", backgroundColor: INK },
  tileText: { position: "absolute", left: 12, right: 10, bottom: 10 },
  tileName: { fontFamily: titleFont(), fontSize: 22, lineHeight: 28, color: LUCE },
  tileCount: { fontFamily: monoFont(), fontSize: 13, lineHeight: 18, color: ON_DARK },
  share: { flexDirection: "row", alignItems: "center", gap: 2, minHeight: 44 },
  shareText: { fontFamily: monoFont(), fontSize: 13, color: INK, textDecorationLine: "underline" },
  miniCard: { width: 180 },
  placeCard: { borderRadius: 14, padding: 14 },
  festeBtns: { flexDirection: "row", gap: 8, marginTop: 18 },
  festeBtn: { flex: 1, minHeight: 48, alignItems: "center", justifyContent: "center", borderRadius: 24, borderWidth: 1, borderColor: WINE, paddingHorizontal: 8 },
  festeBtnText: { fontFamily: monoFont(), fontSize: 14, color: WINE, textAlign: "center" },
  listHead: { flexDirection: "row", alignItems: "center", gap: 12 },
  viewBtn: { width: 46, height: 46, borderRadius: 23, borderWidth: 1, borderColor: "#C9D3E0", alignItems: "center", justifyContent: "center" },
  nearRow: { flexDirection: "row", flexWrap: "wrap", columnGap: 14, minHeight: 44, alignItems: "center" },
  nearText: { fontFamily: monoFont(), fontSize: 13.5, lineHeight: 20, color: INK },
  nearBtn: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44 },
  nearLink: { textDecorationLine: "underline" },
  resetRow: { flexDirection: "row", alignItems: "center", gap: 6, alignSelf: "flex-start", minHeight: 44, paddingHorizontal: 16, marginTop: 10, borderRadius: 22, borderWidth: 1, borderColor: INK },
  resetText: { fontFamily: monoFont(), fontSize: 14, color: INK },
  cards: { flexDirection: "row", gap: 14, paddingHorizontal: spacing.lg, width: "100%", maxWidth: 1240, alignSelf: "center" },
  cardTitle: { fontFamily: titleFont(), fontSize: 19, lineHeight: 24, color: INK, marginTop: 9 },
  meta: { fontFamily: monoFont(), fontSize: 12.5, lineHeight: 17, color: colors.onSurfaceTertiary, marginTop: 3 },
  desc: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurfaceTertiary, marginTop: 6 },
  tags: { position: "absolute", left: 6, right: 6, top: 6, flexDirection: "row", flexWrap: "wrap", gap: 4 },
  tag: { height: 22, justifyContent: "center", paddingHorizontal: 8, borderRadius: 11 },
  tagText: { fontFamily: font(500), fontSize: 11.5, lineHeight: 15, color: "#fff" },
  translated: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: 4 },
  translatedText: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  eventRow: { flex: 1, flexDirection: "row", gap: 10, paddingVertical: 14, borderTopWidth: 1, borderTopColor: "#C9D3E0" },
  lightRow: { flexDirection: "row", gap: 12, alignItems: "center", paddingVertical: 10, borderTopWidth: 1, borderTopColor: colors.border },
  lightTitle: { fontFamily: font(600), fontSize: 15, lineHeight: 20, color: INK },
  calBox: { paddingHorizontal: 14, paddingBottom: 12 },
  calNavRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: 16, borderTopWidth: 1, borderTopColor: colors.border, paddingTop: 8 },
  calArrow: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  calMonthText: { fontFamily: titleFont(), fontSize: 20, lineHeight: 24, color: INK },
  calGrid: { flexDirection: "row", flexWrap: "wrap", backgroundColor: INK, borderRadius: 16, padding: 8 },
  calCell: { width: `${100 / 7}%`, height: 44, alignItems: "center", justifyContent: "center" },
  calDay: { width: 38, height: 38, borderRadius: 19, alignItems: "center", justifyContent: "center" },
  calToday: { borderWidth: 1, borderColor: LUCE },
  calSel: { backgroundColor: LUCE },
  calCellText: { fontFamily: monoFont(), fontSize: 15, color: "#fff" },
  calWeekDay: { fontFamily: monoFont(), fontSize: 13, color: ON_DARK },
  calHint: { fontFamily: monoFont(), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: 8 },
  menuItem: { flexDirection: "row", alignItems: "center", gap: 14, minHeight: 54, borderTopWidth: 1, borderTopColor: colors.border },
  menuItemText: { flex: 1, fontFamily: font(600), fontSize: 17, color: INK },
  menuBadge: { minWidth: 24, height: 24, paddingHorizontal: 6, borderRadius: 12, backgroundColor: INK, alignItems: "center", justifyContent: "center" },
  menuBadgeText: { fontFamily: font(600), fontSize: 12, color: LUCE },
  emptyWrap: { alignItems: "center", justifyContent: "center", padding: spacing.xl },
  guess: { alignItems: "center", marginTop: 18 },
  emptyText: { fontFamily: font(400), fontSize: 16, lineHeight: 24, color: colors.onSurfaceTertiary, textAlign: "center", maxWidth: 420 },
  fab: { position: "absolute", right: 14, bottom: 84, zIndex: 5, width: 56, height: 56, borderRadius: 28, backgroundColor: "#E691A8", borderWidth: 1.5, borderColor: INK, alignItems: "center", justifyContent: "center", boxShadow: "0px 4px 16px rgba(20,58,104,0.22)", elevation: 6 },
});
