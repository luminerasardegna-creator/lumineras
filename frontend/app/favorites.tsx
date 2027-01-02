import React, { useState, useCallback } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { EventDay } from "@/src/components/EventText";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, INK, TITLE, titleFont, LIME, accentFont } from "@/src/theme";
import { useNeedsLogin } from "@/src/needs-login";
import { daysText, hasTime, localeOf, ROME, romeTime } from "@/src/eventTime";
import { useAuth } from "@/src/auth";
import { t, localizedTitle, Lang } from "@/src/i18n";

export default function FavoritesScreen() {
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [events, setEvents] = useState<any[]>([]);
  const [mesa, setMesa] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!user) { setLoading(false); return; }
    const r = await apiFetch("/api/me/favorites");
    if (r.ok) { const d = await r.json(); setEvents(d.events || []); setMesa(d.mesa || []); }
    setLoading(false);
  }, [apiFetch, user]);

  useFocusEffect(useCallback(() => { setLoading(true); load(); }, [load]));

  // the next ones first, what is over at the end
  const now = Date.now();
  const over = (e: any) => Date.parse(e.end_datetime || e.start_datetime || e.datetime) < now - 3 * 3600000;
  const inOrder = (l: any[]) => [...l].sort((a, b) => Number(over(a)) - Number(over(b)) || (over(a) ? -1 : 1) * (Date.parse(a.start_datetime || a.datetime) - Date.parse(b.start_datetime || b.datetime)));

  const gate = useNeedsLogin("/favorites");
  if (gate) return gate;

  const empty = events.length === 0 && mesa.length === 0;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="favorites-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="fav-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>{t(lang, "favorites")}</Text>
        <View style={{ width: 40 }} />
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : empty ? (
        <View style={styles.center}>
          <Ionicons name="heart-outline" size={56} color={colors.muted} />
          <Text style={styles.emptyText}>{t(lang, "no_favorites")}</Text>
        </View>
      ) : (
        <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: 40 }}>
          {events.length > 0 && (
            <>
              <Text style={styles.sectionTitle}>{t(lang, "fav_events")}</Text>
              <View style={{ gap: spacing.md, marginBottom: spacing.xl }}>
                {inOrder(events).map((e) => (
                  <Pressable key={e.id} onPress={() => router.push({ pathname: "/event/[id]", params: { id: e.id } })} style={[styles.row, over(e) && { opacity: 0.55 }]} testID={`fav-event-${e.id}`}>
                    <EventDay id={e.id} start={e.start_datetime} end={e.end_datetime} lang={lang} />
                    <View style={{ flex: 1 }}>
                      <Text style={styles.rowTitle} numberOfLines={2}>{localizedTitle(lang as Lang, e)}</Text>
                      <Text style={styles.rowMeta} numberOfLines={2}>{over(e) ? `${t(lang, "fav_past")} · ` : ""}{daysText(e.start_datetime, e.end_datetime, lang)}{hasTime(e.start_datetime) ? `, ${romeTime(e.start_datetime)}` : ""} · {e.location_name}</Text>
                    </View>
                    <Ionicons name="chevron-forward" size={18} color={colors.muted} />
                  </Pressable>
                ))}
              </View>
            </>
          )}
          {mesa.length > 0 && (
            <>
              <Text style={styles.sectionTitle}>{t(lang, "fav_mesa")}</Text>
              <View style={{ gap: spacing.md }}>
                {inOrder(mesa).map((m) => (
                  <Pressable key={m.id} onPress={() => router.push({ pathname: "/mesa/[id]", params: { id: m.id } })} style={[styles.row, over(m) && { opacity: 0.55 }]} testID={`fav-mesa-${m.id}`}>
                    <View style={styles.mesaIcon}><Ionicons name="restaurant" size={20} color={colors.moodFood} /></View>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.rowTitle} numberOfLines={1}>{m.restaurant_name}</Text>
                      <Text style={styles.rowMeta} numberOfLines={1}>{new Date(m.datetime).toLocaleString(localeOf(lang), { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", ...ROME })} · {m.seats_taken}/{m.seats_total}</Text>
                    </View>
                    <Ionicons name="chevron-forward" size={18} color={colors.muted} />
                  </Pressable>
                ))}
              </View>
            </>
          )}
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: spacing.md, padding: spacing.xl },
  emptyText: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  sectionTitle: { fontFamily: accentFont(), fontSize: 20, lineHeight: 24, color: TITLE, marginBottom: spacing.md },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.sm },
  mesaIcon: { width: 60, height: 60, borderRadius: radius.sm, backgroundColor: "#FBE1E8", alignItems: "center", justifyContent: "center" },
  rowTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  rowMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
});
