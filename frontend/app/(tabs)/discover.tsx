import React, { useEffect, useMemo, useState, useCallback } from "react";
import {
  View, Text, StyleSheet, ScrollView, FlatList, Pressable,
  ActivityIndicator, RefreshControl, Dimensions, Modal,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";
import { useRouter, useFocusEffect } from "expo-router";
import * as Location from "expo-location";
import { colors, spacing, radius, font, titleFont, oswald, moodColor, LOGO, BRAND_GREEN } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, localizedTitle, localizedDesc, localizedMood, moodLabelStacked, isAutoTranslated, Lang } from "@/src/i18n";

const LANGS: { code: Lang; label: string; flag: string }[] = [
  { code: "it", label: "Italiano", flag: "🇮🇹" },
  { code: "en", label: "English", flag: "🇬🇧" },
  { code: "de", label: "Deutsch", flag: "🇩🇪" },
  { code: "fr", label: "Français", flag: "🇫🇷" },
  { code: "es", label: "Español", flag: "🇪🇸" },
];

const DEFAULT_LOC = { lat: 40.5580, lon: 8.3180, label: "Alghero" }; // Sardinia default
const WHEN_OPTIONS = ["when_now", "when_today", "when_tonight", "when_tomorrow", "when_week"] as const;
const WHEN_MAP: Record<string, string> = {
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
  const [selectedMood, setSelectedMood] = useState<string | null>(null);
  const [whenKey, setWhenKey] = useState<string>("when_now");
  const [events, setEvents] = useState<EventT[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loc, setLoc] = useState<{ lat: number; lon: number; label: string }>(DEFAULT_LOC);
  const [viewMode, setViewMode] = useState<"list" | "grid">("grid");
  const [showTickets, setShowTickets] = useState(false);
  const [city, setCity] = useState<string | null>(null);
  const [recos, setRecos] = useState<any[]>([]);

  const GRID_COLS = 4;
  const GRID_GAP = spacing.sm;
  const cellW = (Dimensions.get("window").width - spacing.lg * 2 - GRID_GAP * (GRID_COLS - 1)) / GRID_COLS;
  const LOGO_W = Math.round(Dimensions.get("window").width / 5);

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
    if (selectedMood) params.set("mood_id", selectedMood);
    if (showTickets) params.set("category", "ticket");
    if (city) params.set("city", city);
    const r = await apiFetch(`/api/events?${params.toString()}`);
    if (r.ok) setEvents(await r.json());
    setLoading(false);
    setRefreshing(false);
  }, [loc, whenKey, selectedMood, showTickets, city, apiFetch]);

  useEffect(() => { setLoading(true); loadEvents(); }, [loadEvents]);

  const onRefresh = () => { setRefreshing(true); loadEvents(); };

  useFocusEffect(useCallback(() => { refreshNotifications(); }, [refreshNotifications]));

  useEffect(() => {
    (async () => {
      try {
        const params = new URLSearchParams({ lat: String(loc.lat), lon: String(loc.lon), lang });
        const r = await apiFetch(`/api/ai/recommendations?${params.toString()}`);
        if (r.ok) { const d = await r.json(); setRecos(d.items || []); }
      } catch { /* silent */ }
    })();
  }, [loc.lat, loc.lon, lang, apiFetch]);

  const recoHeader = recos.length > 0 ? (
    <View style={styles.recoWrap} testID="ai-recos">
      <View style={styles.recoHead}>
        <Ionicons name="sparkles" size={14} color={BRAND_GREEN} />
        <Text style={styles.recoTitle}>{t(lang, "ai_recommended")}</Text>
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.recoRow}>
        {recos.map((rc) => (
          <Pressable key={rc.event_id} onPress={() => router.push({ pathname: "/event/[id]", params: { id: rc.event_id } })} style={styles.recoCard} testID={`reco-${rc.event_id}`}>
            <Image source={{ uri: rc.image_url || "https://images.unsplash.com/photo-1620745272999-a22511077298?w=600" }} style={styles.recoImg} contentFit="cover" />
            <Text style={styles.recoCardTitle} numberOfLines={2}>{rc.title}</Text>
            {rc.reason ? <Text style={styles.recoReason} numberOfLines={2}>{rc.reason}</Text> : null}
          </Pressable>
        ))}
      </ScrollView>
    </View>
  ) : null;

  const moodChips = useMemo(() => [{ id: null, label: t(lang, "all_moods") }, ...moods.map(m => ({ id: m.id, label: localizedMood(lang as Lang, m) }))], [moods, lang]);

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="discover-screen">
      <View style={styles.header}>
        <Image source={LOGO} style={[styles.logo, { width: LOGO_W, height: LOGO_W }]} contentFit="contain" testID="header-logo" />
        <View style={styles.claimBox}>
          <Text style={styles.tagline} numberOfLines={2}>{t(lang, "brand_claim")}</Text>
        </View>
        <Pressable
          onPress={() => { refreshNotifications(); setMenuOpen(true); }}
          style={styles.menuBtn}
          testID="header-menu-btn"
        >
          <Ionicons name="ellipsis-vertical" size={20} color={colors.onSurface} />
          {user && unreadCount > 0 && <View style={styles.badgeDot} testID="notif-dot" />}
        </Pressable>
      </View>

      <Modal visible={menuOpen} transparent animationType="fade" onRequestClose={() => setMenuOpen(false)}>
        <Pressable style={styles.menuBackdrop} onPress={() => setMenuOpen(false)} testID="header-menu-backdrop">
          <Pressable style={styles.menuCard} onPress={(e) => e.stopPropagation?.()} testID="header-menu">
            <Pressable
              onPress={() => { setMenuOpen(false); router.push("/(tabs)/map"); }}
              style={styles.menuItem}
              testID="menu-location-btn"
            >
              <Ionicons name="location-outline" size={20} color={colors.onSurface} />
              <Text style={styles.menuItemText}>{t(lang, "tab_map")}</Text>
            </Pressable>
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
              onPress={() => { setMenuOpen(false); router.push("/itinerary"); }}
              style={styles.menuItem}
              testID="menu-itinerary-btn"
            >
              <Ionicons name="trail-sign-outline" size={20} color={colors.onSurface} />
              <Text style={styles.menuItemText}>{t(lang, "ai_itinerary")}</Text>
            </Pressable>
            <View style={styles.menuDivider} />
            <Text style={styles.menuSectionLabel}>{t(lang, "categories")}</Text>
            <View style={styles.catRow}>
              {moodChips.map((c) => {
                const active = selectedMood === c.id;
                const color = c.id ? moodColor(c.id) : colors.onSurface;
                return (
                  <Pressable
                    key={String(c.id)}
                    onPress={() => { setSelectedMood(c.id as any); setMenuOpen(false); }}
                    style={[styles.catChip, active && { borderColor: color, backgroundColor: color + "18" }]}
                    testID={`menu-cat-${c.id ?? "all"}`}
                  >
                    {c.id ? <View style={[styles.catDot, { backgroundColor: color }]} /> : null}
                    <Text style={[styles.catText, active && { color }]}>{c.label}</Text>
                  </Pressable>
                );
              })}
            </View>
            <View style={styles.menuDivider} />
            <Text style={styles.menuSectionLabel}>{t(lang, "language")}</Text>
            <View style={styles.langRow}>
              {LANGS.map((l) => {
                const active = lang === l.code;
                return (
                  <Pressable
                    key={l.code}
                    onPress={() => { setLang(l.code); setMenuOpen(false); }}
                    style={[styles.langChip, active && styles.langChipActive]}
                    testID={`menu-lang-${l.code}`}
                  >
                    <Text style={styles.langFlag}>{l.flag}</Text>
                    <Text style={[styles.langCode, active && styles.langCodeActive]}>{l.code.toUpperCase()}</Text>
                  </Pressable>
                );
              })}
            </View>
          </Pressable>
        </Pressable>
      </Modal>

      <View style={styles.chipRow}>
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.chipRowContent}
        >
          {moodChips.map((c) => {
            const active = selectedMood === c.id;
            const color = c.id ? moodColor(c.id) : colors.onSurface;
            return (
              <Pressable
                key={String(c.id)}
                onPress={() => setSelectedMood(c.id as any)}
                style={[styles.chip, active && { borderColor: color, backgroundColor: color + "12" }]}
                testID={`mood-chip-${c.id ?? "all"}`}
              >
                <Text style={[styles.chipText, active && { color }]}>{moodLabelStacked(c.label)}</Text>
              </Pressable>
            );
          })}
        </ScrollView>
      </View>

      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.cityScroll} contentContainerStyle={styles.cityRow}>
        {[null, "Cagliari", "Sassari", "Nuoro", "Oristano", "Olbia", "Alghero", "Pula", "Porto Torres"].map((c) => {
          const active = city === c;
          return (
            <Pressable key={c ?? "all"} onPress={() => setCity(c)} style={[styles.cityChip, active && styles.cityChipActive]} testID={`city-${c ?? "all"}`}>
              <Text style={[styles.cityText, active && styles.cityTextActive]}>{c ?? t(lang, "city_all")}</Text>
            </Pressable>
          );
        })}
      </ScrollView>

      <View style={styles.whenRow}>
        {WHEN_OPTIONS.map((k) => {
          const active = whenKey === k;
          return (
            <Pressable
              key={k}
              onPress={() => setWhenKey(k)}
              style={[styles.whenPill, active && styles.whenPillActive]}
              testID={`when-${k}`}
            >
              <Text style={[styles.whenText, active && styles.whenTextActive]} numberOfLines={1}>{t(lang, k)}</Text>
            </Pressable>
          );
        })}
      </View>

      <View style={styles.toggleRow}>
        <Pressable onPress={() => setShowTickets((v) => !v)} style={[styles.ticketChip, showTickets && styles.ticketChipActive]} testID="toggle-tickets">
          <Ionicons name="ticket-outline" size={14} color={showTickets ? colors.onSurfaceInverse : colors.onSurface} />
          <Text style={[styles.ticketChipText, showTickets && { color: colors.onSurfaceInverse }]}>{t(lang, "tickets_category")}</Text>
        </Pressable>
        <View style={styles.viewToggle}>
          <Pressable onPress={() => setViewMode("list")} style={[styles.viewBtn, viewMode === "list" && styles.viewBtnActive]} testID="view-list">
            <Ionicons name="list" size={16} color={viewMode === "list" ? colors.onSurfaceInverse : colors.onSurfaceTertiary} />
          </Pressable>
          <Pressable onPress={() => setViewMode("grid")} style={[styles.viewBtn, viewMode === "grid" && styles.viewBtnActive]} testID="view-grid">
            <Ionicons name="grid" size={14} color={viewMode === "grid" ? colors.onSurfaceInverse : colors.onSurfaceTertiary} />
          </Pressable>
        </View>
      </View>

      <View style={styles.listWrap}>
      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : events.length === 0 ? (
        <ScrollView
          contentContainerStyle={styles.emptyWrap}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        >
          <Ionicons name="compass-outline" size={56} color={colors.muted} />
          <Text style={styles.emptyText}>{t(lang, "empty_events")}</Text>
        </ScrollView>
      ) : viewMode === "grid" ? (
        <FlatList
          key="grid"
          data={events}
          keyExtractor={(e) => e.id}
          numColumns={GRID_COLS}
          columnWrapperStyle={{ gap: GRID_GAP }}
          contentContainerStyle={styles.gridContent}
          ListHeaderComponent={recoHeader}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
          renderItem={({ item }) => (
            <GridCard event={item} moods={moods} lang={lang as Lang} size={cellW} onPress={() => router.push({ pathname: "/event/[id]", params: { id: item.id } })} />
          )}
          ItemSeparatorComponent={() => <View style={{ height: GRID_GAP }} />}
        />
      ) : (
        <FlatList
          key="list"
          data={events}
          keyExtractor={(e) => e.id}
          contentContainerStyle={styles.listContent}
          ListHeaderComponent={recoHeader}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
          renderItem={({ item }) => (
            <EventCard event={item} moods={moods} lang={lang as Lang} onPress={() => router.push({ pathname: "/event/[id]", params: { id: item.id } })} />
          )}
          ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
        />
      )}
        <View pointerEvents="none" style={styles.greenFilter} />
      </View>

      <Pressable
        onPress={() => router.push(user ? "/create-event" : "/auth")}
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
    day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit",
  });
  const primaryMood = event.mood_ids?.[0];
  const moodObj = moods.find(m => m.id === primaryMood);

  return (
    <Pressable onPress={onPress} style={styles.card} testID={`event-card-${event.id}`}>
      <Image
        source={{ uri: event.image_url || "https://images.unsplash.com/photo-1620745272999-a22511077298?w=1200" }}
        style={styles.cardImage}
        contentFit="cover"
        transition={200}
      />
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
  return (
    <Pressable onPress={onPress} style={[styles.gridCard, { width: size, height: size }]} testID={`event-grid-${event.id}`}>
      <Image
        source={{ uri: event.image_url || "https://images.unsplash.com/photo-1620745272999-a22511077298?w=600" }}
        style={StyleSheet.absoluteFill}
        contentFit="cover"
        transition={150}
      />
      <LinearGradient colors={["transparent", "rgba(28,28,26,0.9)"]} locations={[0.4, 1]} style={StyleSheet.absoluteFill} />
      {moodObj && <View style={[styles.gridDot, { backgroundColor: moodObj.color }]} />}
      <Text style={styles.gridTitle} numberOfLines={2}>{localizedTitle(lang, event)}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
    paddingHorizontal: spacing.lg,
    paddingTop: spacing.xs,
    paddingBottom: spacing.xs,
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
  tagline: { fontFamily: titleFont(700), fontSize: 13, lineHeight: 17, color: BRAND_GREEN, textAlign: "center", textTransform: "uppercase", letterSpacing: 0.3 },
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
  recoWrap: { marginBottom: spacing.md },
  recoHead: { flexDirection: "row", alignItems: "center", gap: 6, marginBottom: spacing.sm },
  recoTitle: { fontFamily: titleFont(700), fontSize: 15, color: BRAND_GREEN, textTransform: "uppercase", letterSpacing: 0.3 },
  recoRow: { gap: spacing.md, paddingBottom: 2 },
  recoCard: { width: 160, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, overflow: "hidden", paddingBottom: spacing.sm },
  recoImg: { width: "100%", height: 96, backgroundColor: colors.surfaceTertiary },
  recoCardTitle: { fontFamily: font(600), fontSize: 13, color: colors.onSurface, marginTop: 6, marginHorizontal: spacing.sm },
  recoReason: { fontFamily: font(400), fontSize: 11, color: BRAND_GREEN, marginTop: 2, marginHorizontal: spacing.sm },
  greenFilter: { ...StyleSheet.absoluteFillObject, backgroundColor: "rgba(98,153,131,0.1)" },
  listContent: { paddingHorizontal: spacing.lg, paddingBottom: 120, paddingTop: 0 },
  gridContent: { paddingHorizontal: spacing.lg, paddingBottom: 120, paddingTop: 0 },
  gridCard: { borderRadius: radius.md, overflow: "hidden", backgroundColor: colors.surfaceTertiary, borderWidth: 3, borderColor: BRAND_GREEN },
  contestBanner: { flexDirection: "row", alignItems: "center", gap: spacing.md, marginHorizontal: spacing.lg, marginBottom: spacing.sm, paddingVertical: 10, paddingHorizontal: spacing.md, borderRadius: radius.lg, backgroundColor: "#DD2A7B14", borderWidth: 1, borderColor: "#DD2A7B44" },
  contestIcon: { width: 34, height: 34, borderRadius: 12, backgroundColor: "#DD2A7B", alignItems: "center", justifyContent: "center" },
  contestTitle: { fontFamily: font(600), fontSize: 14, color: colors.onSurface },
  contestSub: { fontFamily: font(400), fontSize: 12, color: "#DD2A7B" },
  gridDot: { position: "absolute", top: 5, left: 5, width: 8, height: 8, borderRadius: 4, borderWidth: 1, borderColor: "rgba(255,255,255,0.85)" },
  gridTitle: { position: "absolute", left: 4, right: 4, bottom: 4, color: "#FAFAF7", fontFamily: oswald(500), fontSize: 8.5, lineHeight: 10 },
  card: {
    height: 220, borderRadius: radius.lg, overflow: "hidden", backgroundColor: colors.surfaceTertiary,
    borderWidth: 3, borderColor: BRAND_GREEN,
  },
  cardImage: { ...StyleSheet.absoluteFillObject },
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
  emptyWrap: { flexGrow: 1, alignItems: "center", justifyContent: "center", padding: spacing.xl, gap: spacing.md },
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
