import React, { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, titleFont, BORDEAUX, INK, TITLE, LIME, accentFont } from "@/src/theme";
import { useNeedsLogin } from "@/src/needs-login";
import { localeOf, ROME } from "@/src/eventTime";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Mesa = {
  id: string; restaurant_name: string; restaurant_address: string;
  datetime: string; seats_total: number; seats_taken: number;
  local_food?: boolean; sustainability_avg?: number; sustainability_count?: number;
  is_past?: boolean;
};

export default function MyTablesScreen() {
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [hosting, setHosting] = useState<Mesa[]>([]);
  const [attending, setAttending] = useState<Mesa[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    const r = await apiFetch("/api/me/mesas");
    if (r.ok) {
      const d = await r.json();
      setHosting(d.hosting || []);
      setAttending(d.attending || []);
    }
    setLoading(false);
    setRefreshing(false);
  }, [apiFetch]);

  useFocusEffect(useCallback(() => { if (user) load(); }, [user, load]));

  const fmt = (iso: string) =>
    new Date(iso).toLocaleString(localeOf(lang),
      { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", ...ROME });

  const Card = ({ m }: { m: Mesa }) => (
    <Pressable onPress={() => router.push({ pathname: "/mesa/[id]", params: { id: m.id } })} style={[styles.card, m.is_past && { opacity: 0.55 }]} testID={`mytable-${m.id}`}>
      <View style={styles.cardIcon}><Ionicons name="restaurant" size={20} color={colors.moodFood} /></View>
      <View style={{ flex: 1 }}>
        <Text style={styles.cardTitle} numberOfLines={1}>{m.restaurant_name}</Text>
        <View style={styles.metaRow}>
          <Ionicons name="calendar-outline" size={13} color={colors.onSurfaceTertiary} />
          <Text style={styles.metaText}>{fmt(m.datetime)}{m.is_past ? ` · ${t(lang, "mytables_past")}` : ""}</Text>
        </View>
        <View style={styles.badgeRow}>
          <View style={styles.seatsBadge}><Ionicons name="people-outline" size={12} color={colors.success} /><Text style={styles.seatsText}>{m.seats_taken}/{m.seats_total}</Text></View>
          {m.local_food ? <View style={styles.leafBadge}><Ionicons name="leaf" size={11} color={colors.success} /><Text style={styles.leafText}>{t(lang, "mesa_local_short")}</Text></View> : null}
          {(m.sustainability_count || 0) > 0 ? <View style={styles.ratingBadge}><Ionicons name="star" size={11} color="#E0A93B" /><Text style={styles.ratingText}>{m.sustainability_avg}</Text></View> : null}
        </View>
      </View>
      <Ionicons name="chevron-forward" size={18} color={colors.muted} />
    </Pressable>
  );

  const gate = useNeedsLogin("/my-tables");
  if (gate) return gate;

  const empty = !loading && hosting.length === 0 && attending.length === 0;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="my-tables-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="mytables-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.headerTitle}>{t(lang, "my_tables")}</Text>
        <View style={{ width: 40 }} />
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : (
        <ScrollView
          contentContainerStyle={styles.scroll}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
        >
          {empty && (
            <View style={styles.emptyWrap}>
              <Ionicons name="restaurant-outline" size={56} color={colors.muted} />
              <Text style={styles.emptyText}>{t(lang, "mytables_empty")}</Text>
              <Pressable onPress={() => router.push("/create-mesa")} style={styles.createBtn} testID="mytables-create">
                <Text style={styles.createText}>{t(lang, "mesa_create")}</Text>
              </Pressable>
            </View>
          )}

          {hosting.length > 0 && (
            <>
              <Text style={styles.sectionTitle}>{t(lang, "mytables_hosting")}</Text>
              {hosting.map((m) => <Card key={m.id} m={m} />)}
            </>
          )}

          {attending.length > 0 && (
            <>
              <Text style={styles.sectionTitle}>{t(lang, "mytables_attending")}</Text>
              {attending.map((m) => <Card key={m.id} m={m} />)}
            </>
          )}
          <View style={{ height: 40 }} />
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  headerTitle: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  scroll: { padding: spacing.lg, paddingBottom: 40, width: "100%", maxWidth: 760, alignSelf: "center" },
  sectionTitle: { fontFamily: accentFont(), fontSize: 20, lineHeight: 24, color: TITLE, marginTop: spacing.lg, marginBottom: spacing.sm },
  card: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.md, marginBottom: spacing.sm },
  cardIcon: { width: 42, height: 42, borderRadius: radius.md, backgroundColor: "#FBE1E8", alignItems: "center", justifyContent: "center" },
  cardTitle: { fontFamily: font(600), fontSize: 15, color: colors.onSurface },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: 3 },
  metaText: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  badgeRow: { flexDirection: "row", alignItems: "center", flexWrap: "wrap", gap: spacing.xs, marginTop: spacing.sm },
  seatsBadge: { flexDirection: "row", alignItems: "center", gap: 3, backgroundColor: colors.success + "18", paddingHorizontal: spacing.sm, paddingVertical: 3, borderRadius: radius.pill },
  seatsText: { fontFamily: font(500), fontSize: 10, color: colors.success },
  leafBadge: { flexDirection: "row", alignItems: "center", gap: 3, backgroundColor: colors.success + "18", paddingHorizontal: spacing.sm, paddingVertical: 3, borderRadius: radius.pill },
  leafText: { fontFamily: font(500), fontSize: 10, color: colors.success },
  ratingBadge: { flexDirection: "row", alignItems: "center", gap: 3, backgroundColor: "#E0A93B22", paddingHorizontal: spacing.sm, paddingVertical: 3, borderRadius: radius.pill },
  ratingText: { fontFamily: font(500), fontSize: 10, color: "#B07E1E" },
  emptyWrap: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: 64 },
  emptyText: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  createBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 12, paddingHorizontal: spacing.xxl, marginTop: spacing.sm },
  createText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 14 },
});
