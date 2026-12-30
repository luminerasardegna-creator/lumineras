import React, { useCallback, useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, INK, monoFont, LIME, accentFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { useDropDeleted } from "@/src/deletedEvents";
import EventCover from "@/src/components/EventCover";

const DAYS = ["domenica", "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato"];
const MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"];

/** "Oggi a ...": today's events of one area, opened from the Instagram story link. */
export default function TodayZone() {
  const { zona, giorni } = useLocalSearchParams<{ zona: string; giorni?: string }>();
  const two = giorni === "2";
  const router = useRouter();
  const { apiFetch } = useAuth();
  const [data, setData] = useState<{ label: string; events: any[] } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const r = await apiFetch(`/api/today/${zona}${two ? "?days=2" : ""}`);
        if (r.ok) setData(await r.json());
      } catch { /* shown as empty */ }
      setLoading(false);
    })();
  }, [zona, two, apiFetch]);

  useDropDeleted(useCallback((keep) => setData((p) => p && { ...p, events: p.events.filter(keep) }), []));

  const now = new Date();
  const tm = new Date(now.getTime() + 86400000);
  const dateLabel = two
    ? `${DAYS[now.getDay()]} ${now.getDate()}${now.getMonth() === tm.getMonth() ? "" : " " + MONTHS[now.getMonth()]} e ${DAYS[tm.getDay()]} ${tm.getDate()} ${MONTHS[tm.getMonth()]}`
    : `${DAYS[now.getDay()]} ${now.getDate()} ${MONTHS[now.getMonth()]}`;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="today-zone">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn}>
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.kicker}>{two ? "OGGI E DOMANI IN AGENDA" : "OGGI IN AGENDA"}</Text>
      </View>
      {loading ? <ActivityIndicator style={{ marginTop: 60 }} color={BRAND_GREEN} /> : (
        <ScrollView contentContainerStyle={styles.scroll}>
          <Text style={styles.title}>{two ? "Oggi e domani a" : "Oggi a"} {data?.label || "…"}</Text>
          <Text style={styles.date}>{dateLabel} · {data?.events.length || 0} eventi</Text>
          {(data?.events || []).map((e, i, arr) => (
            <React.Fragment key={e.id}>
            {two && (i === 0 || arr[i - 1]._day !== e._day) ? (
              <Text style={styles.day}>{e._day ? "Domani" : "Oggi"}</Text>
            ) : null}
            <Pressable onPress={() => router.push({ pathname: "/event/[id]", params: { id: e.id } })} style={styles.row} testID={`today-ev-${e.id}`}>
              <EventCover uri={e.image_url} seed={e.id} moodId={e.mood_ids?.[0]} style={styles.thumb} small />
              <View style={{ flex: 1 }}>
                <Text style={styles.time}>{e._time}</Text>
                <Text style={styles.evTitle} numberOfLines={2}>{e.title_it || e.title}</Text>
                <Text style={styles.town} numberOfLines={1}>{e.location_name}</Text>
              </View>
              <Ionicons name="chevron-forward" size={18} color={colors.muted} />
            </Pressable>
            </React.Fragment>
          ))}
          {!loading && (data?.events.length || 0) === 0 && (
            <Text style={styles.date}>Oggi non ci sono eventi in questa zona. Guarda i prossimi giorni nella home.</Text>
          )}
          <Pressable onPress={() => router.replace("/discover")} style={styles.cta}>
            <Text style={styles.ctaText}>Scopri tutti gli eventi su LUMI</Text>
          </Pressable>
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  kicker: { fontFamily: monoFont(), fontSize: 14, color: INK },
  scroll: { paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: 60 },
  title: { fontFamily: titleFont(700), fontSize: 31, lineHeight: 37, color: TITLE },
  date: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary, marginTop: 4, marginBottom: spacing.lg },
  day: { fontFamily: accentFont(), fontSize: 17, color: TITLE, marginTop: spacing.lg, marginBottom: 2 },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingVertical: spacing.sm, borderBottomWidth: 1, borderBottomColor: colors.border },
  thumb: { width: 72, height: 72, borderRadius: radius.md },
  time: { fontFamily: font(700), fontSize: 12, color: BRAND_GREEN, textTransform: "uppercase" },
  evTitle: { fontFamily: font(600), fontSize: 15, color: colors.onSurface, marginTop: 2 },
  town: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: 2 },
  cta: { marginTop: spacing.xl, alignItems: "center", paddingVertical: 14, borderRadius: radius.pill, backgroundColor: BRAND_GREEN },
  ctaText: { fontFamily: font(600), fontSize: 15, color: "#fff" },
});
