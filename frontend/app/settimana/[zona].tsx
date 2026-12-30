import React, { useCallback, useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, heroFont, BRAND_GREEN, NIGHT_CARD, TITLE, TERRA_DEEP, INK, monoFont, LIME, accentFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { useDropDeleted } from "@/src/deletedEvents";
import { t, Lang } from "@/src/i18n";
import EventCover from "@/src/components/EventCover";
import RecapShare from "@/src/components/RecapShare";

type Ev = { id: string; title: string; town: string | null; place: string; day: string | null; time: string; until: string | null; image_url: string | null; mood_ids: string[] };
type Recap = { zone: string; name: string; kind: string; dates: string; events: Ev[]; pictures: number };
type Zone = { zone: string; name: string; count: number };

/** The week of a town or a province, day by day, with the pictures to share on Instagram. */
export default function WeekRecap() {
  const { zona } = useLocalSearchParams<{ zona: string }>();
  const router = useRouter();
  const { apiFetch, lang: l } = useAuth();
  const lang = l as Lang;
  const [data, setData] = useState<Recap | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "failed">("loading");
  const [zones, setZones] = useState<{ towns: Zone[]; areas: Zone[] }>({ towns: [], areas: [] });
  const [share, setShare] = useState(false);

  const load = useCallback(async (alive: () => boolean = () => true) => {
    setState("loading");
    try {
      const r = await apiFetch(`/api/recap/${zona}`);
      if (!r.ok) throw new Error(String(r.status));
      const d = await r.json();
      if (alive()) { setData(d); setState("ready"); }
    } catch { if (alive()) setState("failed"); }
  }, [zona, apiFetch]);

  useEffect(() => {
    let on = true;
    load(() => on);
    return () => { on = false; };
  }, [load]);

  useEffect(() => {
    apiFetch("/api/recap").then((r) => (r.ok ? r.json() : null)).then((d) => d && setZones(d)).catch(() => {});
  }, [apiFetch]);

  useDropDeleted(useCallback((keep) => setData((p) => p && { ...p, events: p.events.filter(keep) }), []));

  const locale = lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT";
  const long = (iso: string) => {
    const d = new Date(`${iso}T12:00:00`).toLocaleDateString(locale, { weekday: "long", day: "numeric", month: "long" });
    return d.charAt(0).toUpperCase() + d.slice(1);
  };
  const short = (iso: string) => new Date(`${iso}T12:00:00`).toLocaleDateString(locale, { day: "numeric", month: "short" });
  const events = data?.events || [];

  const chips = (title: string, list: Zone[]) => list.length > 0 && (
    <View style={{ marginTop: spacing.lg }}>
      <Text style={styles.chipsTitle}>{title}</Text>
      <View style={styles.chips}>
        {list.map((z) => (
          <Pressable key={z.zone} onPress={() => router.replace({ pathname: "/settimana/[zona]", params: { zona: z.zone } })}
            style={[styles.chip, z.zone === zona && styles.chipOn]} testID={`recap-zone-${z.zone}`}>
            <Text style={[styles.chipText, z.zone === zona && { color: "#fff" }]}>{z.name} · {z.count}</Text>
          </Pressable>
        ))}
      </View>
    </View>
  );

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="week-recap">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="recap-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.kicker}>{t(lang, "recap_kicker")}</Text>
      </View>
      {state === "loading" ? <ActivityIndicator style={{ marginTop: 60 }} color={BRAND_GREEN} /> : state === "failed" ? (
        <Pressable onPress={() => load()} style={{ padding: spacing.xl }} testID="recap-retry">
          <Text style={styles.date}>{t(lang, "recap_fail")}</Text>
        </Pressable>
      ) : (
        <ScrollView contentContainerStyle={styles.scroll}>
          <Text style={styles.title}>{data?.name}</Text>
          <View style={styles.rule} />
          <Text style={styles.date}>{data?.dates} · {events.length} {t(lang, "recap_events")}</Text>
          {events.length > 0 && (
            <Pressable onPress={() => setShare(true)} style={styles.shareBtn} testID="recap-share">
              <Ionicons name="logo-instagram" size={20} color="#fff" />
              <Text style={styles.shareText}>{t(lang, "recap_share")}</Text>
            </Pressable>
          )}
          {events.map((e, i) => (
            <React.Fragment key={e.id}>
              {(i === 0 || events[i - 1].day !== e.day) && <Text style={styles.day}>{e.day ? long(e.day) : t(lang, "recap_all_week")}</Text>}
              <Pressable onPress={() => router.push({ pathname: "/event/[id]", params: { id: e.id } })} style={styles.row} testID={`recap-ev-${e.id}`}>
                <EventCover uri={e.image_url} seed={e.id} moodId={e.mood_ids?.[0]} style={styles.thumb} small />
                <View style={{ flex: 1 }}>
                  {!!(e.time || e.until) && (
                    <Text style={styles.time}>{[e.time, e.until && `${t(lang, "recap_until")} ${short(e.until)}`].filter(Boolean).join(" · ")}</Text>
                  )}
                  <Text style={styles.evTitle}>{e.title}</Text>
                  <Text style={styles.place} numberOfLines={1}>
                    {e.town && data?.kind !== "comune" && !e.place.toLowerCase().includes(e.town.toLowerCase()) ? `${e.place}, ${e.town}` : e.place}
                  </Text>
                </View>
                <Ionicons name="chevron-forward" size={18} color={colors.muted} />
              </Pressable>
            </React.Fragment>
          ))}
          {events.length === 0 && <Text style={[styles.date, { marginTop: spacing.lg }]}>{t(lang, "recap_empty")}</Text>}
          {chips(t(lang, "recap_towns"), zones.towns)}
          {chips(t(lang, "recap_areas"), zones.areas)}
        </ScrollView>
      )}
      {data && share && <RecapShare recap={data} lang={lang} onClose={() => setShare(false)} />}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  kicker: { flex: 1, fontFamily: monoFont(), fontSize: 14, color: INK },
  scroll: { paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: 60 },
  title: { fontFamily: heroFont(), fontSize: 42, lineHeight: 48, color: TITLE },
  rule: { width: 72, height: 3, backgroundColor: TERRA_DEEP, marginTop: 4, marginBottom: spacing.sm },
  date: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary },
  shareBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8, minHeight: 48, borderRadius: radius.pill, backgroundColor: TITLE, marginTop: spacing.lg },
  shareText: { fontFamily: font(600), fontSize: 15, color: "#fff" },
  day: { fontFamily: accentFont(), fontSize: 24, lineHeight: 30, color: TITLE, marginTop: spacing.xl, marginBottom: 2 },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingVertical: spacing.md, borderBottomWidth: 1, borderBottomColor: colors.border },
  thumb: { width: 72, height: 72, borderRadius: radius.md },
  time: { fontFamily: font(600), fontSize: 13.5, color: BRAND_GREEN },
  evTitle: { fontFamily: font(600), fontSize: 16, lineHeight: 21, color: "#143A68" },
  place: { fontFamily: font(400), fontSize: 13.5, color: colors.onSurfaceTertiary, marginTop: 1 },
  chipsTitle: { fontFamily: accentFont(), fontSize: 18, color: TITLE, marginTop: spacing.md, marginBottom: spacing.sm },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  chip: { minHeight: 40, justifyContent: "center", paddingHorizontal: 14, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: NIGHT_CARD },
  chipOn: { backgroundColor: BRAND_GREEN, borderColor: BRAND_GREEN },
  chipText: { fontFamily: font(500), fontSize: 13.5, color: "#143A68" },
});
