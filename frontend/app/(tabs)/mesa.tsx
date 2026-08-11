import React, { useState, useCallback } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Ionicons } from "@expo/vector-icons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Mesa = {
  id: string; restaurant_name: string; restaurant_address: string;
  datetime: string; seats_total: number; seats_taken: number;
  host_name: string; note: string;
};

export default function MesaScreen() {
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [tables, setTables] = useState<Mesa[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    const r = await apiFetch("/api/mesa");
    if (r.ok) setTables(await r.json());
    setLoading(false);
    setRefreshing(false);
  }, [apiFetch]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="mesa-screen">
      <View style={styles.header}>
        <View>
          <Text style={styles.title}>{t(lang, "mesa_title")}</Text>
          <Text style={styles.subtitle}>{t(lang, "mesa_subtitle")}</Text>
        </View>
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : (
        <FlatList
          data={tables}
          keyExtractor={(m) => m.id}
          contentContainerStyle={{ padding: spacing.lg, paddingBottom: 120, gap: spacing.md }}
          ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          ListEmptyComponent={
            <View style={styles.centerPad}>
              <Ionicons name="restaurant-outline" size={56} color={colors.muted} />
              <Text style={styles.emptyText}>{t(lang, "mesa_empty")}</Text>
            </View>
          }
          renderItem={({ item }) => {
            const dt = new Date(item.datetime);
            const full = item.seats_taken >= item.seats_total;
            return (
              <Pressable onPress={() => router.push({ pathname: "/mesa/[id]", params: { id: item.id } })} style={styles.card} testID={`mesa-card-${item.id}`}>
                <View style={styles.cardIcon}><Ionicons name="restaurant" size={22} color={colors.moodFood} /></View>
                <View style={{ flex: 1 }}>
                  <Text style={styles.cardTitle} numberOfLines={1}>{item.restaurant_name}</Text>
                  <View style={styles.metaRow}>
                    <Ionicons name="calendar-outline" size={13} color={colors.onSurfaceTertiary} />
                    <Text style={styles.metaText}>{dt.toLocaleString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}</Text>
                  </View>
                  <View style={styles.metaRow}>
                    <Ionicons name="person-outline" size={13} color={colors.onSurfaceTertiary} />
                    <Text style={styles.metaText} numberOfLines={1}>{item.host_name}</Text>
                  </View>
                  <View style={styles.seatsRow}>
                    <View style={[styles.seatsBadge, full && { backgroundColor: colors.surfaceTertiary }]}>
                      <Ionicons name="people-outline" size={13} color={full ? colors.muted : colors.success} />
                      <Text style={[styles.seatsText, { color: full ? colors.muted : colors.success }]}>
                        {full ? t(lang, "mesa_full") : `${item.seats_taken}/${item.seats_total} ${t(lang, "mesa_seats")}`}
                      </Text>
                    </View>
                  </View>
                </View>
                <Ionicons name="chevron-forward" size={18} color={colors.muted} />
              </Pressable>
            );
          }}
        />
      )}

      <Pressable onPress={() => router.push(user ? "/create-mesa" : "/auth")} style={styles.fab} testID="mesa-fab-create">
        <Ionicons name="add" size={28} color={colors.onBrandPrimary} />
      </Pressable>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md },
  title: { fontFamily: font(500), fontSize: 22, color: colors.onSurface },
  subtitle: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: 2 },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  centerPad: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: 64 },
  emptyText: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  card: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  cardIcon: { width: 44, height: 44, borderRadius: radius.md, backgroundColor: colors.moodFood + "18", alignItems: "center", justifyContent: "center" },
  cardTitle: { fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: 3 },
  metaText: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, flex: 1 },
  seatsRow: { flexDirection: "row", marginTop: spacing.sm },
  seatsBadge: { flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: colors.success + "18", paddingHorizontal: spacing.sm, paddingVertical: 4, borderRadius: radius.pill },
  seatsText: { fontFamily: font(500), fontSize: 11 },
  fab: { position: "absolute", right: spacing.lg, bottom: 96, width: 56, height: 56, borderRadius: 28, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center", shadowColor: "#000", shadowOffset: { width: 0, height: 4 }, shadowOpacity: 0.2, shadowRadius: 8, elevation: 6 },
});
