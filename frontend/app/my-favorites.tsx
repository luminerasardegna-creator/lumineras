import React, { useCallback, useState } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { EventDay } from "@/src/components/EventText";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, INK, LIME } from "@/src/theme";
import { useNeedsLogin } from "@/src/needs-login";
import { hasTime, localeOf, romeDay, ROME } from "@/src/eventTime";
import { useAuth } from "@/src/auth";
import { t, localizedTitle, Lang } from "@/src/i18n";

export default function MyFavoritesScreen() {
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    const r = await apiFetch("/api/me/favorites");
    if (r.ok) {
      const d = await r.json();
      const evs = (d.events || []).sort((a: any, b: any) => (a.start_datetime || "").localeCompare(b.start_datetime || ""));
      setEvents(evs);
    }
    setLoading(false);
    setRefreshing(false);
  }, [apiFetch]);

  useFocusEffect(useCallback(() => { if (user) load(); else setLoading(false); }, [user, load]));

  const gate = useNeedsLogin("/my-favorites");
  if (gate) return gate;

  const now = new Date();
  const todayStr = romeDay(now);
  const tomorrowStr = romeDay(new Date(now.getTime() + 86400000));
  const upcoming = events.filter((e) => new Date(e.end_datetime || e.start_datetime).getTime() >= now.getTime() - 3 * 3600 * 1000);
  const past = events.filter((e) => new Date(e.end_datetime || e.start_datetime).getTime() < now.getTime() - 3 * 3600 * 1000);

  const badge = (e: any): { label: string; hot: boolean } | null => {
    const d = new Date(e.start_datetime);
    if (romeDay(d) === todayStr) return { label: t(lang, "fav_today"), hot: true };
    if (romeDay(d) === tomorrowStr) return { label: t(lang, "fav_tomorrow"), hot: true };
    return null;
  };

  const LOCALE = localeOf(lang);

  const renderRow = (e: any, dim = false) => {
    const d = new Date(e.start_datetime);
    const b = dim ? null : badge(e);
    return (
      <Pressable
        key={e.id}
        onPress={() => router.push({ pathname: "/event/[id]", params: { id: e.id } })}
        style={[styles.row, dim && { opacity: 0.55 }]}
        testID={`fav-event-${e.id}`}
      >
        <EventDay id={e.id} start={e.start_datetime} end={e.end_datetime} lang={lang} />
        <View style={{ flex: 1, gap: 3 }}>
          <Text style={styles.title} numberOfLines={2}>{localizedTitle(lang as Lang, e)}</Text>
          <View style={styles.metaRow}>
            <Ionicons name="calendar-outline" size={12} color={BRAND_GREEN} />
            <Text style={styles.date}>{d.toLocaleDateString(LOCALE, { day: "2-digit", month: "short", ...ROME })}{hasTime(e.start_datetime) ? ` · ${d.toLocaleTimeString(LOCALE, { hour: "2-digit", minute: "2-digit", ...ROME })}` : ""}</Text>
          </View>
          <View style={styles.metaRow}>
            <Ionicons name="location-outline" size={12} color={colors.onSurfaceTertiary} />
            <Text style={styles.place} numberOfLines={1}>{e.location_name}</Text>
          </View>
        </View>
        {b && (
          <View style={styles.hotBadge} testID={`fav-badge-${e.id}`}>
            <Ionicons name="alarm-outline" size={12} color="#fff" />
            <Text style={styles.hotBadgeText}>{b.label}</Text>
          </View>
        )}
      </Pressable>
    );
  };

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="my-favorites-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="myfav-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.headerTitle}>{t(lang, "my_favorites")}</Text>
        <View style={{ width: 40 }} />
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : (
        <FlatList
          data={upcoming}
          keyExtractor={(e) => e.id}
          contentContainerStyle={{ padding: spacing.lg, paddingBottom: 60, gap: spacing.md }}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          renderItem={({ item }) => renderRow(item)}
          ListEmptyComponent={
            <View style={styles.center}>
              <Ionicons name="heart-outline" size={56} color={colors.muted} />
              <Text style={styles.emptyText}>{t(lang, "fav_none")}</Text>
            </View>
          }
          ListFooterComponent={
            past.length > 0 ? (
              <View style={{ gap: spacing.md, marginTop: spacing.lg }}>
                <Text style={styles.pastLabel}>{t(lang, "fav_past")} · {past.length}</Text>
                {past.slice(-10).reverse().map((e) => renderRow(e, true))}
              </View>
            ) : null
          }
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  headerTitle: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  center: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: spacing.xxxl, paddingHorizontal: spacing.xl },
  emptyText: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary, textAlign: "center" },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.sm },
  title: { fontFamily: font(600), fontSize: 14, color: colors.onSurface },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 4 },
  date: { fontFamily: font(500), fontSize: 12, color: BRAND_GREEN },
  place: { flex: 1, fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  hotBadge: { flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: BRAND_GREEN, paddingHorizontal: spacing.sm, paddingVertical: 5, borderRadius: radius.pill },
  hotBadgeText: { fontFamily: font(600), fontSize: 11, color: "#fff" },
  pastLabel: { fontFamily: font(500), fontSize: 11, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1 },
});
