import React, { useEffect, useState, useCallback, useRef } from "react";
import {
  View, Text, StyleSheet, ScrollView, FlatList, Pressable,
  ActivityIndicator, RefreshControl, Dimensions, Modal, TextInput, Linking, Animated, Easing, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import EventCover from "@/src/components/EventCover";
import { LinearGradient } from "expo-linear-gradient";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import * as Location from "expo-location";
import { colors, spacing, radius, font, titleFont, oswald, moodColor, LOGO, BRAND_GREEN, NIGHT, NIGHT_CARD, SAND, GOLD, PALETTE, HERO_ART, TITLE, heroFont, TERRA_DEEP } from "@/src/theme";
import { THEMES } from "@/src/percorsi";
import JustifiedLines from "@/src/components/JustifiedLines";
const LOGO_T = require("../../assets/images/lumi-logo-outline.png");
const TERRA = TERRA_DEEP;      // header band (deep terracotta)
const TERRA_INK = "#238659"; // same green as "LUMI" inside the logo  // dark green text on it
import { useAuth } from "@/src/auth";
import { useDropDeleted } from "@/src/deletedEvents";
import { hasTime } from "@/src/eventTime";
import { t, localizedTitle, localizedDesc, localizedMood, isAutoTranslated, Lang } from "@/src/i18n";

// Compact hero: small illustration + title, search, and the towns with events this week as chips

const LANGS: { code: Lang; label: string; flag: string }[] = [
  { code: "it", label: "Italiano", flag: "🇮🇹" },
  { code: "en", label: "English", flag: "🇬🇧" },
  { code: "de", label: "Deutsch", flag: "🇩🇪" },
  { code: "fr", label: "Français", flag: "🇫🇷" },
  { code: "es", label: "Español", flag: "🇪🇸" },
];

const NEW_YEAR = "mood-newyear";
const GOLD_LIGHT = "#F2D08A";

const DEFAULT_LOC = { lat: 40.5580, lon: 8.3180, label: "Alghero" }; // Sardinia default
const WHEN_OPTIONS = ["when_all", "when_now", "when_today", "when_tonight", "when_tomorrow", "when_week"] as const;
const WHEN_MAP: Record<string, string> = {
  when_all: "all",
  when_now: "week",
  when_today: "today",
  when_tonight: "tonight",
  when_tomorrow: "tomorrow",
  when_week: "week",
};

type Mood = { id: string; slug: string; name_it: string; name_en: string; name_de: string; icon: string; color: string };
type EventT = {
  id: string; title_it: string; title_en?: string; title_de?: string;
  location_name: string; start_datetime: string; end_datetime?: string;
  is_free: boolean; price?: number; image_url?: string;
  mood_ids: string[]; distance_km?: number;
  latitude: number; longitude: number;
};

export default function DiscoverScreen() {
  const router = useRouter();
  const { lang, setLang, apiFetch, user, unreadCount, refreshNotifications } = useAuth();
  const [moods, setMoods] = useState<Mood[]>([]);
  const [menuOpen, setMenuOpen] = useState(false);
  const [langOpen, setLangOpen] = useState(false);
  const [selectedMoods, setSelectedMoods] = useState<string[]>([]);
  const [activeFilter, setActiveFilter] = useState<"cosa" | "dove" | "quando" | null>(null);
  const [barBottom, setBarBottom] = useState(0);
  const [whenKey, setWhenKey] = useState<string>("when_now");
  const [events, setEvents] = useState<EventT[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loc, setLoc] = useState<{ lat: number; lon: number; label: string }>(DEFAULT_LOC);
  const [viewMode, setViewMode] = useState<"list" | "grid">("grid");
  const [city, setCity] = useState<string | null>(null);
  const [recos, setRecos] = useState<any[]>([]);
  // holiday season (until 1 January): New Year section on the home, and it opens the "what" filter
  const now0 = new Date();
  const festive = now0.getMonth() === 11 || (now0.getMonth() === 0 && now0.getDate() === 1);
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
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const [calMonth, setCalMonth] = useState(() => { const n = new Date(); return new Date(n.getFullYear(), n.getMonth(), 1); });
  const [weekCount, setWeekCount] = useState<number | null>(null);
  const [townCounts, setTownCounts] = useState<Record<string, number>>({});
  const [heroH, setHeroH] = useState(260);
  const gridRef = useRef<FlatList<any>>(null);
  const emptyScrollRef = useRef<ScrollView>(null);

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

  const GRID_COLS = 2;
  const GRID_GAP = spacing.sm;
  const cellW = (Dimensions.get("window").width - spacing.lg * 2 - GRID_GAP * (GRID_COLS - 1)) / GRID_COLS;
  const LOGO_W = Math.min(96, Math.round(Dimensions.get("window").width / 4.6));
  const TAG_W = Math.min(250, Dimensions.get("window").width - LOGO_W - 72);
  // Opening: logo + tagline, the tagline folds away and the logo glides to the centre, then everything comes back and stays.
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
  const tagAnim = useRef(new Animated.Value(1)).current;
  useEffect(() => {
    const ease = Easing.inOut(Easing.cubic);
    Animated.sequence([
      Animated.delay(900),
      Animated.timing(tagAnim, { toValue: 0, duration: 750, easing: ease, useNativeDriver: false }),
      Animated.delay(700),
      Animated.timing(tagAnim, { toValue: 1, duration: 750, easing: ease, useNativeDriver: false }),
    ]).start();
  }, [tagAnim]);

  useEffect(() => {
    (async () => {
      try {
        const { status } = await Location.requestForegroundPermissionsAsync();
        if (status === "granted") {
          const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
          setLoc({ lat: pos.coords.latitude, lon: pos.coords.longitude, label: "" });
        }
      } catch { /* silent */ }
    })();
  }, []);

  useEffect(() => {
    (async () => {
      const r = await apiFetch("/api/moods");
      if (r.ok) setMoods(await r.json());
    })();
  }, [apiFetch]);

  const loadEvents = useCallback(async () => {
    const when = WHEN_MAP[whenKey] || "week";
    const params = new URLSearchParams({
      lat: String(loc.lat), lon: String(loc.lon),
      radius_km: "80", when,
    });
    if (selectedMoods.length) params.set("mood_id", selectedMoods.join(","));
    // New Year's Eve is on one date all over the island: no distance or "this week" limits
    if (selectedMoods.includes(NEW_YEAR)) { params.set("radius_km", "500"); if (whenKey === "when_now") params.set("when", "all"); }
    if (city) params.set("city", city);
    if (debouncedQ) { params.set("q", debouncedQ); params.set("radius_km", "500"); }
    if (selectedDate) { params.set("date", selectedDate); params.set("radius_km", "500"); }
    const r = await apiFetch(`/api/events?${params.toString()}`);
    if (r.ok) setEvents(await r.json());
    setLoading(false);
    setRefreshing(false);
  }, [loc, whenKey, selectedMoods, city, debouncedQ, selectedDate, apiFetch]);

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

  useDropDeleted(useCallback((keep) => {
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

  const recoHeader = recos.length > 0 ? (
    <View style={styles.recoWrap} testID="ai-recos">
      <View style={styles.recoHead}>
        <Ionicons name="sparkles" size={14} color={BRAND_GREEN} />
        <Text style={styles.recoTitle}>{t(lang, "ai_recommended")}</Text>
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.recoRow}>
        {recos.map((rc) => (
          <Pressable key={rc.event_id} onPress={() => router.push({ pathname: "/event/[id]", params: { id: rc.event_id } })} style={styles.recoCard} testID={`reco-${rc.event_id}`}>
            <EventCover uri={rc.image_url} seed={rc.event_id} label={rc.location_name || ""} style={styles.recoImg} small />
            <Text style={styles.recoCardTitle} numberOfLines={2}>{rc.title}</Text>
            {rc.reason ? <Text style={styles.recoReason} numberOfLines={2}>{rc.reason}</Text> : null}
          </Pressable>
        ))}
      </ScrollView>
    </View>
  ) : null;

  const festiveHeader = festive && nye.length > 0 ? (
    <View style={styles.recoWrap} testID="home-feste">
      <View style={styles.festeCard}>
        <View style={styles.recoHead}>
          <Ionicons name="sparkles" size={20} color={GOLD_LIGHT} />
          <View style={{ flex: 1 }}>
            <Text style={styles.festeTitle}>{t(lang, "feste_title")}</Text>
            <Text style={styles.festeSub}>{t(lang, "feste_sub")}</Text>
          </View>
        </View>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.recoRow}>
          {nye.slice(0, 12).map((ev) => (
            <Pressable key={ev.id} onPress={() => router.push({ pathname: "/event/[id]", params: { id: ev.id } })} style={styles.recoCard} testID={`feste-${ev.id}`}>
              <EventCover uri={ev.image_url} seed={ev.id} label={ev.location_name} moodId={NEW_YEAR} style={styles.recoImg} small />
              <Text style={styles.recoCardTitle} numberOfLines={3}>{localizedTitle(lang as Lang, ev)}</Text>
            </Pressable>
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

  const recapHeader = recap && recap.towns.length + recap.areas.length > 0 ? (
    <View style={styles.recoWrap} testID="home-recap">
      <Text style={styles.percTitle}>{t(lang, "recap_title")}</Text>
      <Text style={[styles.percSub, { marginBottom: spacing.sm }]}>{t(lang, "recap_sub")}</Text>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.recoRow}>
        {[...recap.towns.slice(0, 6), ...recap.areas].map((z) => (
          <Pressable key={z.zone} onPress={() => router.push({ pathname: "/settimana/[zona]", params: { zona: z.zone } })} style={styles.recapCard} testID={`home-recap-${z.zone}`}>
            <View style={styles.recapSun} />
            <Text style={styles.recapName} numberOfLines={2}>{z.name}</Text>
            <View>
              <Text style={styles.recapCount}>{z.count} {t(lang, "recap_events")}</Text>
              <Text style={styles.recapDates}>{recap.dates}</Text>
            </View>
          </Pressable>
        ))}
      </ScrollView>
    </View>
  ) : null;

  // itineraries by theme + the culture section, always on the home page
  const percorsiHeader = (
    <View style={styles.recoWrap} testID="home-itinerari">
      <Pressable onPress={() => router.push("/itinerari")} style={styles.percHead} testID="home-itinerari-open">
        <View style={{ flex: 1 }}>
          <Text style={styles.percTitle}>{t(lang, "perc_title")}</Text>
          <Text style={styles.percSub}>{t(lang, "perc_home_sub")}</Text>
        </View>
        <Text style={styles.percAll}>{t(lang, "perc_all")}</Text>
        <Ionicons name="chevron-forward" size={16} color={TITLE} />
      </Pressable>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.recoRow}>
        {THEMES.map((x) => (
          <Pressable key={x.id} onPress={() => router.push({ pathname: "/itinerari", params: { tema: x.id } })} style={[styles.percTile, { backgroundColor: x.color }]} testID={`home-tema-${x.id}`}>
            <Ionicons name={x.icon as any} size={26} color="#fff" />
            <Text style={styles.percTileText}>{t(lang, `perc_${x.id}`)}</Text>
          </Pressable>
        ))}
      </ScrollView>
      <View style={styles.festeBtns}>
        <Pressable onPress={() => router.push("/itinerary")} style={[styles.percBtn, { backgroundColor: BRAND_GREEN }]} testID="home-itin-create">
          <Ionicons name="sparkles-outline" size={16} color="#fff" />
          <Text style={styles.percBtnText}>{t(lang, "ai_itinerary")}</Text>
        </Pressable>
        <Pressable onPress={() => router.push("/cultura")} style={[styles.percBtn, { backgroundColor: "#2F5F80" }]} testID="home-cultura">
          <Ionicons name="library-outline" size={16} color="#fff" />
          <Text style={styles.percBtnText}>{t(lang, "cult_title")}</Text>
        </Pressable>
      </View>
    </View>
  );

  // in the holiday season New Year comes first and the category with the fewest events makes room for it
  const shownMoods = festive
    ? [...moods.filter((m) => m.id === NEW_YEAR), ...moods.filter((m) => m.id !== NEW_YEAR && m.id !== "mood-wild")]
    : moods.filter((m) => m.id !== NEW_YEAR);

  const placesHeader = debouncedQ && poiResults.length > 0 ? (
    <View style={styles.recoWrap} testID="search-places">
      <View style={styles.recoHead}>
        <Ionicons name="location" size={14} color={BRAND_GREEN} />
        <Text style={styles.recoTitle}>{t(lang, "search_places")}</Text>
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.recoRow}>
        {poiResults.map((p) => (
          <Pressable
            key={p.id}
            onPress={() => router.push({ pathname: "/poi/[id]", params: { id: p.id, name: p.name, kind: p.kind, description: p.description || "", source_name: p.source_name || "", source_url: p.source_url || "", distance_km: p.distance_km != null ? String(p.distance_km) : "", image_url: p.image_url || "", lat: String(p.latitude), lon: String(p.longitude) } })}
            style={styles.recoCard}
            testID={`place-${p.id}`}
          >
            <Image source={{ uri: p.image_url || "https://images.unsplash.com/photo-1620745272999-a22511077298?w=600" }} style={styles.recoImg} contentFit="cover" />
            <Text style={styles.recoCardTitle} numberOfLines={2}>{p.name}</Text>
            {p.distance_km != null ? <Text style={styles.recoReason}>{Number(p.distance_km).toFixed(1)} km</Text> : null}
          </Pressable>
        ))}
      </ScrollView>
    </View>
  ) : null;

  const scrollToEvents = () => {
    gridRef.current?.scrollToOffset({ offset: heroH, animated: true });
    emptyScrollRef.current?.scrollTo({ y: heroH, animated: true });
  };

  const topTowns = Object.entries(townCounts).sort((x, y) => y[1] - x[1]).slice(0, 8);
  const onTownPress = (name: string) => {
    if (city === name) { setCity(null); return; }
    setCity(name); setSearch(""); setActiveFilter(null); scrollToEvents();
  };

  const DOVE_CITIES = ["Cagliari", "Sassari", "Nuoro", "Oristano", "Pula", "Porto Torres"];
  const toggleMood = (id: string) => setSelectedMoods((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]);
  const filtersActive = selectedMoods.length > 0 || !!city || whenKey !== "when_now" || !!selectedDate;
  const resetFilters = () => { setSelectedMoods([]); setCity(null); setWhenKey("when_now"); setSelectedDate(null); setActiveFilter(null); };

  const LOCALE = lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT";
  const fmtISO = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const todayISO = fmtISO(new Date());
  const calCells: (Date | null)[] = (() => {
    const y = calMonth.getFullYear(), m = calMonth.getMonth();
    const lead = (new Date(y, m, 1).getDay() + 6) % 7;
    const nDays = new Date(y, m + 1, 0).getDate();
    return [...Array(lead).fill(null), ...Array.from({ length: nDays }, (_, i) => new Date(y, m, i + 1))];
  })();
  const weekDayLabels = Array.from({ length: 7 }, (_, i) =>
    new Date(2024, 0, 1 + i).toLocaleDateString(LOCALE, { weekday: "narrow" }));
  const canPrevMonth = calMonth > new Date(new Date().getFullYear(), new Date().getMonth(), 1);

  const filtersSection = (
    <View style={styles.filtersWrap}>
        <View style={styles.filterBar}>
          <Pressable
            onPress={() => setActiveFilter(activeFilter === "cosa" ? null : "cosa")}
            style={[styles.filterBtn, (activeFilter === "cosa" || selectedMoods.length > 0) && styles.filterBtnActive]}
            testID="filter-cosa"
          >
            <Text style={[styles.filterLabel, (activeFilter === "cosa" || selectedMoods.length > 0) && styles.filterLabelActive]}>{t(lang, "filter_what")}</Text>
            <View style={styles.filterEnd}>
              {selectedMoods.length > 0 && <View style={styles.filterCount}><Text style={styles.filterCountText}>{selectedMoods.length}</Text></View>}
              <Ionicons name={activeFilter === "cosa" ? "chevron-up" : "chevron-down"} size={14} color={colors.onSurfaceTertiary} />
            </View>
          </Pressable>
          <Pressable
            onPress={() => setActiveFilter(activeFilter === "dove" ? null : "dove")}
            style={[styles.filterBtn, (activeFilter === "dove" || !!city) && styles.filterBtnActive]}
            testID="filter-dove"
          >
            <Text style={[styles.filterLabel, (activeFilter === "dove" || !!city) && styles.filterLabelActive]} numberOfLines={1}>{city || t(lang, "filter_where")}</Text>
            <Ionicons name={activeFilter === "dove" ? "chevron-up" : "chevron-down"} size={14} color={colors.onSurfaceTertiary} />
          </Pressable>
          <Pressable
            onPress={() => setActiveFilter(activeFilter === "quando" ? null : "quando")}
            style={[styles.filterBtn, activeFilter === "quando" && styles.filterBtnActive]}
            testID="filter-quando"
          >
            <Text style={[styles.filterLabel, (activeFilter === "quando" || !!selectedDate) && styles.filterLabelActive]} numberOfLines={1}>
              {selectedDate
                ? new Date(selectedDate + "T12:00:00").toLocaleDateString(LOCALE, { day: "numeric", month: "short" })
                : whenKey !== "when_now" ? t(lang, whenKey) : t(lang, "filter_when")}
            </Text>
            <Ionicons name={activeFilter === "quando" ? "chevron-up" : "chevron-down"} size={14} color={colors.onSurfaceTertiary} />
          </Pressable>
          <Pressable onPress={() => setViewMode((v) => (v === "grid" ? "list" : "grid"))} style={styles.viewToggleBtn} testID="view-toggle">
            <Ionicons name={viewMode === "grid" ? "list" : "grid"} size={16} color={colors.onSurface} />
          </Pressable>
        </View>

        {filtersActive && (
          <Pressable onPress={resetFilters} style={styles.resetRow} testID="filter-reset">
            <Ionicons name="close-circle" size={16} color={BRAND_GREEN} />
            <Text style={styles.resetText}>{t(lang, "reset_filters")}</Text>
          </Pressable>
        )}

        {activeFilter && (
          <>
            <View style={styles.dropdownInline} testID={`dropdown-${activeFilter}`}>
              {activeFilter === "cosa" && (
                <>
                  <Pressable onPress={() => { setSelectedMoods([]); setActiveFilter(null); }} style={styles.dropItem} testID="opt-cosa-all">
                    <Ionicons name="apps-outline" size={16} color={colors.onSurfaceTertiary} />
                    <Text style={styles.dropText}>{t(lang, "all_moods")}</Text>
                    {selectedMoods.length === 0 && <Ionicons name="checkmark" size={18} color={BRAND_GREEN} />}
                  </Pressable>
                  {shownMoods.map((m) => {
                    const on = selectedMoods.includes(m.id);
                    return (
                      <Pressable key={m.id} onPress={() => { toggleMood(m.id); setActiveFilter(null); }} style={styles.dropItem} testID={`opt-cosa-${m.id}`}>
                        <View style={[styles.dropDot, { backgroundColor: moodColor(m.id) }]} />
                        <Text style={styles.dropText}>{localizedMood(lang as Lang, m)}</Text>
                        {on && <Ionicons name="checkmark" size={18} color={BRAND_GREEN} />}
                      </Pressable>
                    );
                  })}
                </>
              )}
              {activeFilter === "dove" && [null, ...DOVE_CITIES].map((c) => (
                <Pressable key={c ?? "all"} onPress={() => { setCity(c); setActiveFilter(null); }} style={styles.dropItem} testID={`opt-dove-${c ?? "all"}`}>
                  <Ionicons name="location-outline" size={16} color={colors.onSurfaceTertiary} />
                  <Text style={styles.dropText}>{c ?? t(lang, "city_all")}</Text>
                  {city === c && <Ionicons name="checkmark" size={18} color={BRAND_GREEN} />}
                </Pressable>
              ))}
              {activeFilter === "quando" && (
                <>
                  {WHEN_OPTIONS.map((k) => (
                    <Pressable key={k} onPress={() => { setWhenKey(k); setSelectedDate(null); setActiveFilter(null); }} style={styles.dropItem} testID={`opt-quando-${k}`}>
                      <Ionicons name={k === "when_all" ? "infinite-outline" : "time-outline"} size={16} color={colors.onSurfaceTertiary} />
                      <Text style={styles.dropText}>{t(lang, k)}</Text>
                      {!selectedDate && whenKey === k && <Ionicons name="checkmark" size={18} color={BRAND_GREEN} />}
                    </Pressable>
                  ))}
                  <View style={styles.calWrap} testID="quando-calendar">
                    <View style={styles.calNavRow}>
                      <Pressable
                        disabled={!canPrevMonth}
                        onPress={() => setCalMonth(new Date(calMonth.getFullYear(), calMonth.getMonth() - 1, 1))}
                        hitSlop={8}
                        testID="cal-prev"
                      >
                        <Ionicons name="chevron-back" size={18} color={canPrevMonth ? colors.onSurface : colors.muted} />
                      </Pressable>
                      <Text style={styles.calMonthText}>{calMonth.toLocaleDateString(LOCALE, { month: "long", year: "numeric" })}</Text>
                      <Pressable
                        onPress={() => setCalMonth(new Date(calMonth.getFullYear(), calMonth.getMonth() + 1, 1))}
                        hitSlop={8}
                        testID="cal-next"
                      >
                        <Ionicons name="chevron-forward" size={18} color={colors.onSurface} />
                      </Pressable>
                    </View>
                    <View style={styles.calGrid}>
                      {weekDayLabels.map((w, i) => (
                        <View key={`h${i}`} style={styles.calCell}><Text style={styles.calWeekDay}>{w}</Text></View>
                      ))}
                      {calCells.map((d, i) => {
                        if (!d) return <View key={`e${i}`} style={styles.calCell} />;
                        const iso = fmtISO(d);
                        const past = iso < todayISO;
                        const sel = selectedDate === iso;
                        return (
                          <Pressable
                            key={iso}
                            disabled={past}
                            onPress={() => { setSelectedDate(sel ? null : iso); setActiveFilter(null); }}
                            style={[styles.calCell, sel && styles.calCellSelected]}
                            testID={`cal-day-${iso}`}
                          >
                            <Text style={[styles.calCellText, past && { color: colors.muted }, sel && { color: "#fff" }, iso === todayISO && !sel && { color: BRAND_GREEN, fontFamily: font(600) }]}>
                              {d.getDate()}
                            </Text>
                          </Pressable>
                        );
                      })}
                    </View>
                  </View>
                </>
              )}
            </View>
          </>
        )}
    </View>
  );

  const heroSection = (
    <View style={styles.hero} testID="discover-hero" onLayout={(e) => setHeroH(e.nativeEvent.layout.height)}>
      <View style={styles.heroRow}>
        <Image source={HERO_ART} style={styles.heroArt} contentFit="contain" />
        <View style={{ flex: 1, minWidth: 0 }}>
          <JustifiedLines text={t(lang, "hero_events_title")} style={styles.heroTitle} testID="hero-title" />
          {weekCount != null && weekCount > 0 && (
            <View style={styles.heroCountPill} testID="hero-week-count">
              <Ionicons name="sparkles" size={12} color={PALETTE.onAccentSoft} />
              <Text style={styles.heroCountText}>{weekCount} {t(lang, "events_this_week")}</Text>
            </View>
          )}
        </View>
      </View>

      <View style={styles.searchBar} testID="discover-search-bar">
        <Ionicons name="search" size={16} color={BRAND_GREEN} />
        <TextInput
          value={search}
          onChangeText={setSearch}
          placeholder={t(lang, "search_placeholder")}
          placeholderTextColor={colors.muted}
          style={styles.searchInput}
          returnKeyType="search"
          autoCorrect={false}
          testID="discover-search-input"
        />
        {search.length > 0 && (
          <Pressable onPress={() => setSearch("")} hitSlop={8} testID="discover-search-clear">
            <Ionicons name="close-circle" size={18} color={colors.muted} />
          </Pressable>
        )}
      </View>

      {filtersSection}
    </View>
  );

  const featuredTitle = (
    <Text style={styles.sectionTitle} testID="featured-title">{t(lang, "featured_events")}</Text>
  );

  const headerEl = (
        <View style={styles.header}>
          <View style={styles.topBar}>
          {installEvt && (
            <Pressable onPress={doInstall} style={styles.installBtn} testID="header-install-btn">
              <Ionicons name="download-outline" size={15} color="#fff" />
              <Text style={styles.installText}>{t(lang, "install_app")}</Text>
            </Pressable>
          )}
          <Pressable onPress={() => setLangOpen(true)} style={styles.langBtn} testID="header-lang-btn">
            <Text style={styles.langBtnFlag}>{(LANGS.find((l) => l.code === lang) || LANGS[0]).flag}</Text>
            <Text style={styles.langBtnCode}>{lang.toUpperCase()}</Text>
          </Pressable>
          <Pressable
            onPress={() => Linking.openURL("https://www.instagram.com/luminerasardegna/")}
            style={styles.menuBtn}
            testID="header-instagram-btn"
          >
            <Ionicons name="logo-instagram" size={20} color={colors.onSurface} />
          </Pressable>
          <Pressable
            onPress={() => { refreshNotifications(); setMenuOpen(true); }}
            style={styles.menuBtn}
            testID="header-menu-btn"
          >
            <Ionicons name="ellipsis-vertical" size={20} color={colors.onSurface} />
            {user && unreadCount > 0 && <View style={styles.badgeDot} testID="notif-dot" />}
          </Pressable>
          </View>
          <View style={styles.brandRow} testID="header-brand">
            <View><Image source={LOGO_T} style={{ width: LOGO_W, height: LOGO_W * 1.07 }} contentFit="contain" testID="header-logo" /></View>
            <Animated.View style={[styles.headerTaglineWrap, { width: tagAnim.interpolate({ inputRange: [0, 1], outputRange: [0, TAG_W] }), opacity: tagAnim }]}><View style={{ width: TAG_W }}><JustifiedLines text={t(lang, "header_tagline")} style={styles.headerTagline} testID="header-tagline" /></View></Animated.View>
          </View>
        </View>
  );

  const listHeader = <>{headerEl}{heroSection}<View style={styles.sectionsWrap}>{placesHeader}{debouncedQ || filtersActive ? null : <>{recapHeader}{festiveHeader}</>}{debouncedQ ? null : recoHeader}{featuredTitle}</View></>;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="discover-screen">
      <Modal visible={menuOpen} transparent animationType="fade" onRequestClose={() => setMenuOpen(false)}>
        <Pressable style={styles.menuBackdrop} onPress={() => setMenuOpen(false)} testID="header-menu-backdrop">
          <Pressable style={styles.menuCard} onPress={(e) => e.stopPropagation?.()} testID="header-menu">
            <Pressable
              onPress={() => { setMenuOpen(false); router.push(user ? "/notifications" : "/auth"); }}
              style={styles.menuItem}
              testID="menu-notifications-btn"
            >
              <Ionicons name="notifications-outline" size={20} color={colors.onSurface} />
              <Text style={styles.menuItemText}>{t(lang, "notifications")}</Text>
              {user && unreadCount > 0 && <View style={styles.menuBadge}><Text style={styles.menuBadgeText}>{unreadCount}</Text></View>}
            </Pressable>
            <Pressable
              onPress={() => { setMenuOpen(false); router.push("/assistant"); }}
              style={styles.menuItem}
              testID="menu-assistant-btn"
            >
              <Ionicons name="sparkles-outline" size={20} color={colors.onSurface} />
              <Text style={styles.menuItemText}>{t(lang, "ai_assistant")}</Text>
            </Pressable>
            <Pressable
              onPress={() => { setMenuOpen(false); router.push("/itinerari"); }}
              style={styles.menuItem}
              testID="menu-itinerari-btn"
            >
              <Ionicons name="compass-outline" size={20} color={colors.onSurface} />
              <Text style={styles.menuItemText}>{t(lang, "perc_title")}</Text>
            </Pressable>
            <Pressable
              onPress={() => { setMenuOpen(false); router.push("/cultura"); }}
              style={styles.menuItem}
              testID="menu-cultura-btn"
            >
              <Ionicons name="library-outline" size={20} color={colors.onSurface} />
              <Text style={styles.menuItemText}>{t(lang, "cult_title")}</Text>
            </Pressable>
            <Pressable
              onPress={() => { setMenuOpen(false); router.push("/itinerary"); }}
              style={styles.menuItem}
              testID="menu-itinerary-btn"
            >
              <Ionicons name="trail-sign-outline" size={20} color={colors.onSurface} />
              <Text style={styles.menuItemText}>{t(lang, "ai_itinerary")}</Text>
            </Pressable>
          </Pressable>
        </Pressable>
      </Modal>

      <Modal visible={langOpen} transparent animationType="fade" onRequestClose={() => setLangOpen(false)}>
        <Pressable style={styles.menuBackdrop} onPress={() => setLangOpen(false)} testID="lang-backdrop">
          <Pressable style={styles.menuCard} onPress={(e) => e.stopPropagation?.()} testID="lang-menu">
            <Text style={styles.menuSectionLabel}>{t(lang, "language")}</Text>
            {LANGS.map((l) => {
              const active = lang === l.code;
              return (
                <Pressable
                  key={l.code}
                  onPress={() => { setLang(l.code); setLangOpen(false); }}
                  style={[styles.menuItem, active && styles.langItemActive]}
                  testID={`lang-${l.code}`}
                >
                  <Text style={styles.langFlag}>{l.flag}</Text>
                  <Text style={styles.menuItemText}>{l.label}</Text>
                  {active && <Ionicons name="checkmark" size={18} color={BRAND_GREEN} />}
                </Pressable>
              );
            })}
          </Pressable>
        </Pressable>
      </Modal>

      <View style={styles.listWrap}>
      {loading ? (
        <View style={{ flex: 1 }}>{headerEl}<View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View></View>
      ) : viewMode === "grid" ? (
        <FlatList
          ref={gridRef}
          key="grid"
          data={events}
          keyExtractor={(e) => e.id}
          numColumns={GRID_COLS}
          columnWrapperStyle={events.length ? { gap: GRID_GAP, paddingHorizontal: spacing.lg } : undefined}
          contentContainerStyle={styles.gridContent}
          ListHeaderComponent={listHeader}
          ListEmptyComponent={
            <View style={styles.emptyWrap}>
              <Ionicons name="compass-outline" size={56} color={colors.muted} />
              <Text style={styles.emptyText}>{t(lang, "empty_events")}</Text>
            </View>
          }
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
          renderItem={({ item }) => (
            <GridCard event={item} moods={moods} lang={lang as Lang} size={cellW} onPress={() => router.push({ pathname: "/event/[id]", params: { id: item.id } })} />
          )}
          ItemSeparatorComponent={() => <View style={{ height: GRID_GAP }} />}
        />
      ) : (
        <FlatList
          ref={gridRef}
          key="list"
          data={events}
          keyExtractor={(e) => e.id}
          contentContainerStyle={styles.listContent}
          ListHeaderComponent={listHeader}
          ListEmptyComponent={
            <View style={styles.emptyWrap}>
              <Ionicons name="compass-outline" size={56} color={colors.muted} />
              <Text style={styles.emptyText}>{t(lang, "empty_events")}</Text>
            </View>
          }
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
          renderItem={({ item }) => (
            <View style={{ paddingHorizontal: spacing.lg }}>
              <EventCard event={item} moods={moods} lang={lang as Lang} onPress={() => router.push({ pathname: "/event/[id]", params: { id: item.id } })} />
            </View>
          )}
          ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
        />
      )}
      </View>

      <Pressable
        onPress={() => router.push(user ? "/create-event" : "/auth?next=/create-event")}
        style={styles.fab}
        testID="discover-fab-create"
      >
        <Ionicons name="add" size={28} color={colors.onBrandPrimary} />
      </Pressable>
    </SafeAreaView>
  );
}

function EventCard({ event, moods, lang, onPress }: { event: EventT; moods: Mood[]; lang: Lang; onPress: () => void }) {
  const start = new Date(event.start_datetime);
  const timeLabel = start.toLocaleString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", {
    day: "2-digit", month: "short", ...(hasTime(event.start_datetime) ? { hour: "2-digit", minute: "2-digit" } as const : {}),
  });
  const primaryMood = event.mood_ids?.[0];
  const moodObj = moods.find(m => m.id === primaryMood);

  return (
    <Pressable onPress={onPress} style={styles.card} testID={`event-card-${event.id}`}>
      <EventCover uri={event.image_url} seed={event.id} moodId={event.mood_ids?.[0]} style={styles.cardImage} transition={200} />
      <LinearGradient
        colors={["transparent", "rgba(28,28,26,0.15)", "rgba(28,28,26,0.85)"]}
        locations={[0, 0.45, 1]}
        style={StyleSheet.absoluteFill}
      />
      {moodObj && (
        <View style={[styles.moodBadge, { backgroundColor: moodObj.color }]}>
          <Text style={styles.moodBadgeText}>{localizedMood(lang, moodObj)}</Text>
        </View>
      )}
      {event.is_free ? (
        <View style={styles.freeBadge}><Text style={styles.freeBadgeText}>{lang === "de" ? "Gratis" : lang === "en" ? "Free" : "Gratis"}</Text></View>
      ) : event.price ? (
        <View style={styles.freeBadge}><Text style={styles.freeBadgeText}>€ {event.price}</Text></View>
      ) : null}
      <View style={styles.cardOverlay}>
        <Text style={styles.cardTitle} numberOfLines={2}>{localizedTitle(lang, event)}</Text>
        {isAutoTranslated(lang, event) && (
          <View style={styles.transBadge} testID={`auto-translated-${event.id}`}>
            <Ionicons name="language-outline" size={11} color="#FAFAF7" />
            <Text style={styles.transBadgeText}>{t(lang, "auto_translated")}</Text>
          </View>
        )}
        {localizedDesc(lang, event) ? (
          <Text style={styles.cardDesc} numberOfLines={2}>{localizedDesc(lang, event)}</Text>
        ) : null}
        <View style={styles.cardMeta}>
          <Ionicons name="time-outline" size={14} color="#FAFAF7" />
          <Text style={styles.cardMetaText}>{timeLabel}</Text>
          <Text style={styles.cardDot}>·</Text>
          <Ionicons name="location-outline" size={14} color="#FAFAF7" />
          <Text style={styles.cardMetaText} numberOfLines={1}>
            {event.location_name}{event.distance_km != null ? ` · ${event.distance_km.toFixed(1)} km` : ""}
          </Text>
        </View>
      </View>
    </Pressable>
  );
}

function GridCard({ event, moods, lang, size, onPress }: { event: EventT; moods: Mood[]; lang: Lang; size: number; onPress: () => void }) {
  const primaryMood = event.mood_ids?.[0];
  const moodObj = moods.find(m => m.id === primaryMood);
  const start = new Date(event.start_datetime);
  const dateLabel = start.toLocaleDateString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { day: "2-digit", month: "short" });
  const timeLabel = start.toLocaleTimeString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { hour: "2-digit", minute: "2-digit" });
  return (
    <Pressable onPress={onPress} style={[styles.gridCard, { width: size }]} testID={`event-grid-${event.id}`}>
      <View style={{ height: size * 0.78 }}>
        <EventCover uri={event.image_url} seed={event.id} label={event.location_name} moodId={event.mood_ids?.[0]} style={StyleSheet.absoluteFill} transition={150} small />
        {moodObj && <View style={[styles.gridBadge, { backgroundColor: moodObj.color }]}><Text style={styles.gridBadgeText}>{localizedMood(lang, moodObj)}</Text></View>}
        {event.is_free && <View style={styles.gridFree}><Text style={styles.gridFreeText}>{lang === "en" ? "Free" : "Gratis"}</Text></View>}
      </View>
      <View style={styles.gridInfo}>
        <Text style={styles.gridTitle} numberOfLines={2}>{localizedTitle(lang, event)}</Text>
        <View style={styles.gridMetaRow}>
          <Ionicons name="calendar-outline" size={12} color={BRAND_GREEN} />
          <Text style={styles.gridDate}>{dateLabel}{hasTime(event.start_datetime) ? ` · ${timeLabel}` : ""}</Text>
        </View>
        <View style={styles.gridMetaRow}>
          <Ionicons name="location-outline" size={12} color={colors.onSurfaceTertiary} />
          <Text style={styles.gridPlace} numberOfLines={1}>{event.location_name}</Text>
        </View>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: NIGHT_CARD },
  header: { backgroundColor: NIGHT, borderWidth: 1, borderColor: TERRA_DEEP, borderRadius: radius.lg, marginHorizontal: spacing.sm, marginTop: 4, paddingHorizontal: spacing.md, paddingTop: 2, paddingBottom: spacing.sm },
  installBtn: { flexDirection: "row", alignItems: "center", gap: 5, height: 34, paddingHorizontal: 12, borderRadius: radius.pill, backgroundColor: BRAND_GREEN, marginRight: "auto" },
  installText: { fontFamily: font(600), fontSize: 12.5, color: "#fff" },
  topBar: { flexDirection: "row", justifyContent: "flex-end", alignItems: "center", gap: 6 },
  brandRow: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.md, marginTop: -6, paddingHorizontal: spacing.sm },
  filtersWrap: { marginHorizontal: -spacing.lg },
  dropdownInline: { marginHorizontal: spacing.lg, marginTop: spacing.xs, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, paddingVertical: spacing.xs },
  hero: { backgroundColor: NIGHT, borderWidth: 1, borderColor: TERRA_DEEP, borderRadius: radius.lg, marginHorizontal: spacing.sm, marginTop: spacing.sm, paddingHorizontal: spacing.md, paddingTop: spacing.lg, paddingBottom: spacing.md, marginBottom: spacing.sm, gap: spacing.md },
  heroRow: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  heroArt: { width: 84, height: 70 },
  heroTitle: { fontFamily: heroFont(), fontSize: 19, lineHeight: 23, color: TITLE },
  heroCountPill: { flexDirection: "row", alignItems: "center", gap: 5, alignSelf: "flex-start", backgroundColor: PALETTE.accentSoft, paddingHorizontal: 10, paddingVertical: 4, borderRadius: radius.pill, marginTop: 6 },
  heroCountText: { fontFamily: font(500), fontSize: 12, color: PALETTE.onAccentSoft },
  townRow: { gap: spacing.sm, paddingRight: spacing.lg },
  townChip: { flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: NIGHT_CARD, borderWidth: 1, borderColor: colors.border, paddingHorizontal: 12, paddingVertical: 6, borderRadius: radius.pill },
  townChipOn: { backgroundColor: BRAND_GREEN, borderColor: BRAND_GREEN },
  townChipText: { fontFamily: font(500), fontSize: 12.5, color: SAND },
  headerTaglineWrap: { minWidth: 0, overflow: "hidden" },
  headerTagline: { fontFamily: titleFont(700), fontSize: 17, lineHeight: 19, color: TERRA_INK, ...(Platform.OS === "web" ? ({ WebkitTextStroke: "0.3px rgba(255,255,255,0.4)", paintOrder: "stroke fill", } as any) : { textShadowColor: "#fff", textShadowOffset: { width: 0, height: 0 }, textShadowRadius: 1 }) },
  calWrap: { borderTopWidth: 1, borderTopColor: colors.border, marginTop: spacing.xs, paddingTop: spacing.sm, paddingHorizontal: spacing.xs },
  calNavRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.sm, marginBottom: spacing.xs },
  calMonthText: { fontFamily: font(600), fontSize: 13.5, color: colors.onSurface, textTransform: "capitalize" },
  calGrid: { flexDirection: "row", flexWrap: "wrap" },
  calCell: { width: `${100 / 7}%`, height: 34, alignItems: "center", justifyContent: "center", borderRadius: 17 },
  calCellSelected: { backgroundColor: BRAND_GREEN },
  calCellText: { fontFamily: font(400), fontSize: 13, color: colors.onSurface },
  calWeekDay: { fontFamily: font(600), fontSize: 11, color: colors.onSurfaceTertiary },
  sectionsWrap: { paddingHorizontal: spacing.lg },
  sectionTitle: { fontFamily: titleFont(700), fontSize: 20, color: TITLE, marginBottom: spacing.md, borderTopWidth: 1.5, borderTopColor: TERRA_DEEP, paddingTop: spacing.md },
  searchBar: {
    flexDirection: "row", alignItems: "center", gap: spacing.sm,
    alignSelf: "stretch",
    paddingHorizontal: spacing.md, height: 46,
    borderRadius: radius.pill,
    backgroundColor: NIGHT_CARD,
    borderWidth: 1, borderColor: colors.border,
  },
  searchInput: {
    flex: 1, fontFamily: font(400), fontSize: 14, color: SAND,
    paddingVertical: 0,
  },
  logo: {},
  claimBox: {
    flex: 1,
    backgroundColor: colors.brandTertiary + "40",
    borderWidth: 1,
    borderColor: colors.brandPrimary,
    borderRadius: radius.lg,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
  },
  tagline: { fontFamily: titleFont(700), fontSize: 13, lineHeight: 17, color: TITLE, textAlign: "center", textTransform: "uppercase", letterSpacing: 0.3 },
  langBtn: { flexDirection: "row", alignItems: "center", gap: 4, height: 34, paddingHorizontal: 10, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: NIGHT_CARD, marginRight: 4 },
  langBtnFlag: { fontSize: 15 },
  langBtnCode: { fontFamily: font(600), fontSize: 12.5, color: SAND },
  langItemActive: { backgroundColor: colors.brandTertiary + "33" },
  menuBtn: {
    width: 40, height: 40, borderRadius: radius.pill,
    backgroundColor: colors.surfaceSecondary,
    borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border,
    alignItems: "center", justifyContent: "center",
  },
  badgeDot: { position: "absolute", top: 8, right: 8, width: 9, height: 9, borderRadius: 5, backgroundColor: colors.brandPrimary, borderWidth: 1.5, borderColor: colors.surfaceSecondary },
  menuBackdrop: { flex: 1, backgroundColor: "rgba(0,0,0,0.25)" },
  menuCard: {
    position: "absolute", top: 56, right: spacing.lg,
    minWidth: 220,
    backgroundColor: colors.surfaceSecondary,
    borderRadius: radius.md,
    borderWidth: 1, borderColor: colors.border,
    padding: spacing.sm,
    boxShadow: "0px 6px 16px rgba(0,0,0,0.18)",
    elevation: 8,
  },
  menuItem: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingVertical: spacing.md, paddingHorizontal: spacing.sm, borderRadius: radius.sm },
  menuItemText: { flex: 1, fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  menuBadge: { minWidth: 20, height: 20, paddingHorizontal: 5, borderRadius: 10, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  menuBadgeText: { fontFamily: font(600), fontSize: 11, color: colors.onBrandPrimary },
  menuDivider: { height: StyleSheet.hairlineWidth, backgroundColor: colors.border, marginVertical: spacing.xs },
  menuSectionLabel: { fontFamily: font(500), fontSize: 11, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1, paddingHorizontal: spacing.sm, marginTop: spacing.xs, marginBottom: spacing.xs },
  langRow: { flexDirection: "row", flexWrap: "wrap", gap: spacing.xs, paddingHorizontal: spacing.xs },
  catRow: { flexDirection: "row", flexWrap: "wrap", gap: spacing.xs, paddingHorizontal: spacing.xs, marginBottom: spacing.xs },
  catChip: { flexDirection: "row", alignItems: "center", gap: 5, paddingHorizontal: spacing.sm, paddingVertical: 7, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface },
  catDot: { width: 8, height: 8, borderRadius: 4 },
  catText: { fontFamily: font(500), fontSize: 12, color: colors.onSurface },
  langChip: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: spacing.sm, paddingVertical: 6, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface },
  langChipActive: { borderColor: colors.brandPrimary, backgroundColor: colors.brandTertiary + "33" },
  langFlag: { fontSize: 14 },
  langCode: { fontFamily: font(500), fontSize: 11, color: colors.onSurfaceTertiary, letterSpacing: 0.3 },
  langCodeActive: { color: colors.brandPrimary },
  filterBar: { flexDirection: "row", alignItems: "center", gap: spacing.sm, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm },
  filterBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 4, paddingHorizontal: spacing.md, paddingVertical: 11, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  filterBtnActive: { borderColor: BRAND_GREEN, backgroundColor: colors.brandTertiary + "22" },
  filterLabel: { fontFamily: font(600), fontSize: 13, color: colors.onSurface, textTransform: "uppercase", letterSpacing: 0.3 },
  filterLabelActive: { color: BRAND_GREEN },
  filterEnd: { flexDirection: "row", alignItems: "center", gap: 4 },
  filterCount: { minWidth: 18, height: 18, paddingHorizontal: 4, borderRadius: 9, backgroundColor: BRAND_GREEN, alignItems: "center", justifyContent: "center" },
  filterCountText: { fontFamily: font(700), fontSize: 10, color: "#fff" },
  viewToggleBtn: { width: 40, height: 40, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary, alignItems: "center", justifyContent: "center" },
  resetRow: { flexDirection: "row", alignItems: "center", gap: 5, alignSelf: "flex-start", marginLeft: spacing.lg, marginTop: -2, marginBottom: spacing.xs, paddingHorizontal: spacing.sm, paddingVertical: 5, borderRadius: radius.pill, backgroundColor: colors.brandTertiary + "22" },
  resetText: { fontFamily: font(600), fontSize: 12, color: BRAND_GREEN },
  dropdownOverlay: { position: "absolute", left: 0, right: 0, bottom: 0, zIndex: 10 },
  dropdown: { position: "absolute", left: spacing.lg, right: spacing.lg, zIndex: 11, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, paddingVertical: spacing.xs, boxShadow: "0px 8px 20px rgba(0,0,0,0.16)", elevation: 10 },
  dropItem: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.md, paddingVertical: 12 },
  dropDot: { width: 14, height: 14, borderRadius: 7 },
  dropText: { flex: 1, fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  chipRow: { height: 40, justifyContent: "center" },
  chipRowContent: { paddingHorizontal: spacing.lg, gap: spacing.xs, alignItems: "center" },
  chip: {
    minHeight: 30, paddingHorizontal: spacing.sm, paddingVertical: 4,
    borderRadius: radius.sm,
    borderWidth: 1, borderColor: colors.border,
    backgroundColor: colors.surfaceSecondary,
    alignItems: "center", justifyContent: "center",
    flexShrink: 0,
  },
  chipText: { fontFamily: oswald(500), fontSize: 9, lineHeight: 11, letterSpacing: 0.6, textAlign: "center", color: colors.onSurfaceTertiary },
  whenRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.lg, marginBottom: spacing.xs },
  cityScroll: { flexGrow: 0, flexShrink: 0 },
  cityRow: { paddingHorizontal: spacing.lg, gap: spacing.xs, marginBottom: spacing.xs },
  cityChip: { paddingHorizontal: spacing.md, height: 30, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary, alignItems: "center", justifyContent: "center", marginRight: spacing.xs },
  cityChipActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  cityText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  cityTextActive: { color: colors.onSurfaceInverse },
  whenContent: { paddingHorizontal: spacing.lg, gap: spacing.sm, alignItems: "center" },
  toggleRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.lg, marginBottom: spacing.xs },
  ticketChip: { flexDirection: "row", alignItems: "center", gap: 5, paddingHorizontal: spacing.md, height: 32, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  ticketChipActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  ticketChipText: { fontFamily: font(500), fontSize: 12, color: colors.onSurface },
  viewToggle: { flexDirection: "row", gap: 2, backgroundColor: colors.surfaceSecondary, borderRadius: radius.pill, padding: 3, borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border },
  viewBtn: { width: 34, height: 26, borderRadius: radius.pill, alignItems: "center", justifyContent: "center" },
  viewBtnActive: { backgroundColor: colors.onSurface },
  whenPill: {
    height: 28, paddingHorizontal: 6, borderRadius: radius.pill,
    backgroundColor: "transparent", alignItems: "center", justifyContent: "center", flexShrink: 1,
  },
  whenPillActive: { backgroundColor: colors.onSurface },
  whenText: { fontFamily: oswald(500), fontSize: 10.5, letterSpacing: 0.2, color: colors.onSurfaceTertiary },
  whenTextActive: { color: colors.onSurfaceInverse },
  listWrap: { flex: 1, position: "relative" },
  recoWrap: { marginBottom: spacing.md, borderTopWidth: 1.5, borderTopColor: TERRA_DEEP, paddingTop: spacing.md },
  festeCard: { backgroundColor: TERRA_DEEP, borderRadius: radius.lg, padding: spacing.md },
  festeTitle: { fontFamily: titleFont(700), fontSize: 19, color: GOLD_LIGHT },
  festeSub: { fontFamily: font(400), fontSize: 12.5, color: "#fff" },
  festeBtns: { flexDirection: "row", gap: spacing.sm, marginTop: spacing.md },
  festeBtn: { flex: 1, alignItems: "center", justifyContent: "center", paddingVertical: 10, paddingHorizontal: spacing.sm, borderRadius: radius.pill, backgroundColor: GOLD_LIGHT },
  festeBtnText: { fontFamily: font(600), fontSize: 13, color: TERRA_DEEP, textAlign: "center" },
  recapCard: { width: 158, height: 132, borderRadius: radius.lg, borderWidth: 1, borderColor: "#E3C9A6", backgroundColor: "#FCF4E3", padding: spacing.md, justifyContent: "space-between", overflow: "hidden" },
  recapSun: { position: "absolute", top: -22, right: -22, width: 68, height: 68, borderRadius: 34, backgroundColor: "#F4C95D" },
  recapName: { fontFamily: heroFont(), fontSize: 20, lineHeight: 24, color: "#B5452C", paddingRight: 24 },
  recapCount: { fontFamily: font(600), fontSize: 14, color: "#1F6B57" },
  recapDates: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  percHead: { flexDirection: "row", alignItems: "center", gap: 4, marginBottom: spacing.md },
  percTitle: { fontFamily: titleFont(700), fontSize: 20, color: TITLE },
  percSub: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary },
  percAll: { fontFamily: font(600), fontSize: 13.5, color: TITLE },
  percTile: { width: 140, height: 108, borderRadius: radius.lg, padding: spacing.md, justifyContent: "space-between" },
  percTileText: { fontFamily: titleFont(700), fontSize: 15, lineHeight: 18, color: "#fff" },
  percBtn: { flex: 1, flexDirection: "row", gap: 6, alignItems: "center", justifyContent: "center", paddingVertical: 12, paddingHorizontal: spacing.sm, borderRadius: radius.pill },
  percBtnText: { fontFamily: font(600), fontSize: 13.5, color: "#fff" },
  recoHead: { flexDirection: "row", alignItems: "center", gap: 6, marginBottom: spacing.sm },
  recoTitle: { fontFamily: titleFont(700), fontSize: 15, color: TITLE, textTransform: "uppercase", letterSpacing: 0.3 },
  recoRow: { gap: spacing.md, paddingBottom: 2 },
  recoCard: { width: 160, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, overflow: "hidden", paddingBottom: spacing.sm },
  recoImg: { width: "100%", height: 96, backgroundColor: colors.surfaceTertiary },
  recoCardTitle: { fontFamily: font(600), fontSize: 13, color: colors.onSurface, marginTop: 6, marginHorizontal: spacing.sm },
  recoReason: { fontFamily: font(400), fontSize: 11, color: BRAND_GREEN, marginTop: 2, marginHorizontal: spacing.sm },
  greenFilter: { ...StyleSheet.absoluteFill, backgroundColor: "rgba(98,153,131,0.1)" },
  listContent: { paddingBottom: 120, paddingTop: 0 },
  gridContent: { paddingBottom: 120, paddingTop: 0 },
  gridCard: {
    borderRadius: 16, overflow: "hidden", backgroundColor: NIGHT_CARD,
    borderWidth: 1, borderColor: "#ECECE8",
    boxShadow: "0px 2px 10px rgba(0,0,0,0.06)",
    elevation: 2,
  },
  gridBadge: { position: "absolute", top: 8, left: 8, paddingHorizontal: 8, paddingVertical: 3, borderRadius: radius.pill },
  gridBadgeText: { color: "#FFF", fontFamily: font(500), fontSize: 9.5 },
  gridFree: { position: "absolute", top: 8, right: 8, paddingHorizontal: 8, paddingVertical: 3, borderRadius: radius.pill, backgroundColor: NIGHT_CARD },
  gridFreeText: { color: SAND, fontFamily: font(600), fontSize: 9.5 },
  gridInfo: { padding: spacing.sm, gap: 3 },
  gridTitle: { fontFamily: font(600), fontSize: 13.5, lineHeight: 17, color: SAND, minHeight: 34 },
  gridMetaRow: { flexDirection: "row", alignItems: "center", gap: 4 },
  gridDate: { fontFamily: font(500), fontSize: 11.5, color: BRAND_GREEN },
  gridPlace: { flex: 1, fontFamily: font(400), fontSize: 11.5, color: colors.onSurfaceTertiary },
  gridDot: { position: "absolute", top: 5, left: 5, width: 8, height: 8, borderRadius: 4, borderWidth: 1, borderColor: "rgba(255,255,255,0.85)" },
  emptyWrap: { flexGrow: 1, alignItems: "center", justifyContent: "center", padding: spacing.xl, gap: spacing.md },
  card: {
    height: 220, borderRadius: radius.lg, overflow: "hidden", backgroundColor: colors.surfaceTertiary,
  },
  cardImage: { ...StyleSheet.absoluteFill },
  cardOverlay: { position: "absolute", left: spacing.lg, right: spacing.lg, bottom: spacing.lg },
  cardTitle: { color: "#FAFAF7", fontFamily: titleFont(700), fontSize: 20, lineHeight: 24 },
  transBadge: { flexDirection: "row", alignItems: "center", gap: 3, alignSelf: "flex-start", marginTop: 6, backgroundColor: "rgba(255,255,255,0.18)", paddingHorizontal: 7, paddingVertical: 2, borderRadius: radius.pill },
  transBadgeText: { color: "#FAFAF7", fontFamily: font(500), fontSize: 9, letterSpacing: 0.3 },
  cardDesc: { color: "#FAFAF7", fontFamily: font(400), fontSize: 13, lineHeight: 18, opacity: 0.9, marginTop: 4 },
  cardMeta: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: spacing.sm },
  cardMetaText: { color: "#FAFAF7", fontFamily: font(400), fontSize: 12, opacity: 0.9 },
  cardDot: { color: "#FAFAF7", opacity: 0.6, marginHorizontal: 4 },
  moodBadge: {
    position: "absolute", top: spacing.md, left: spacing.md,
    paddingHorizontal: spacing.md, paddingVertical: 6,
    borderRadius: radius.pill,
  },
  moodBadgeText: { color: "#FFF", fontFamily: font(500), fontSize: 11 },
  freeBadge: {
    position: "absolute", top: spacing.md, right: spacing.md,
    paddingHorizontal: spacing.md, paddingVertical: 6,
    borderRadius: radius.pill, backgroundColor: colors.surfaceSecondary,
  },
  freeBadgeText: { color: colors.onSurface, fontFamily: font(500), fontSize: 11 },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  emptyText: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  fab: {
    position: "absolute", right: spacing.lg, bottom: 112,
    width: 56, height: 56, borderRadius: 28,
    backgroundColor: colors.brandPrimary,
    alignItems: "center", justifyContent: "center",
    boxShadow: "0px 4px 8px rgba(0,0,0,0.2)",
    elevation: 6,
  },
});
