import React, { useEffect, useState, useCallback } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, moodColor } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, localizedTitle, Lang } from "@/src/i18n";

export default function AdminScreen() {
  const router = useRouter();
  const { user, lang, apiFetch } = useAuth();
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    const r = await apiFetch("/api/admin/events/pending");
    if (r.ok) setEvents(await r.json());
    else setEvents([]);
    setLoading(false);
    setRefreshing(false);
  }, [apiFetch]);

  useEffect(() => { load(); }, [load]);

  const moderate = async (id: string, action: "approve" | "reject") => {
    const r = await apiFetch(`/api/admin/events/${id}/moderate`, { method: "POST", body: JSON.stringify({ action }) });
    if (r.ok) setEvents((prev) => prev.filter((e) => e.id !== id));
  };

  if (user?.role !== "admin") {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.center}>
          <Text style={styles.errorText}>Admin only</Text>
          <Pressable onPress={() => router.back()} style={styles.backBtn}><Text style={styles.backText}>{t(lang, "close")}</Text></Pressable>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="admin-screen">
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.iconBtn} testID="admin-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>{t(lang, "admin_panel")}</Text>
          <Text style={styles.subtitle}>{events.length} pending</Text>
        </View>
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : events.length === 0 ? (
        <View style={styles.center}>
          <Ionicons name="checkmark-done-circle-outline" size={64} color={colors.success} />
          <Text style={styles.emptyText}>{t(lang, "empty_pending")}</Text>
        </View>
      ) : (
        <FlatList
          data={events}
          keyExtractor={(e) => e.id}
          contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}
          ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          renderItem={({ item }) => (
            <View style={styles.card} testID={`pending-${item.id}`}>
              <Image source={{ uri: item.image_url || "https://images.unsplash.com/photo-1620745272999-a22511077298?w=400" }} style={styles.cardImg} contentFit="cover" />
              <View style={styles.cardBody}>
                <Text style={styles.cardTitle} numberOfLines={2}>{localizedTitle(lang as Lang, item)}</Text>
                <Text style={styles.cardMeta} numberOfLines={1}>{item.location_name}</Text>
                <View style={styles.moodRow}>
                  {(item.mood_ids || []).map((mid: string) => (
                    <View key={mid} style={[styles.moodDot, { backgroundColor: moodColor(mid) }]} />
                  ))}
                </View>
                <View style={styles.actions}>
                  <Pressable onPress={() => moderate(item.id, "reject")} style={[styles.actBtn, { borderColor: colors.error }]} testID={`reject-${item.id}`}>
                    <Ionicons name="close" size={18} color={colors.error} />
                    <Text style={[styles.actText, { color: colors.error }]}>{t(lang, "reject")}</Text>
                  </Pressable>
                  <Pressable onPress={() => moderate(item.id, "approve")} style={[styles.actBtn, { backgroundColor: colors.success, borderColor: colors.success }]} testID={`approve-${item.id}`}>
                    <Ionicons name="checkmark" size={18} color="#fff" />
                    <Text style={[styles.actText, { color: "#fff" }]}>{t(lang, "approve")}</Text>
                  </Pressable>
                </View>
              </View>
            </View>
          )}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md },
  iconBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  title: { fontFamily: font(500), fontSize: 22, color: colors.onSurface },
  subtitle: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: spacing.md, padding: spacing.xl },
  errorText: { fontFamily: font(500), fontSize: 15, color: colors.error },
  backBtn: { paddingHorizontal: spacing.lg, paddingVertical: spacing.sm, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary },
  backText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  emptyText: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  card: { flexDirection: "row", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  cardImg: { width: 80, height: 80, borderRadius: radius.sm, backgroundColor: colors.surfaceTertiary },
  cardBody: { flex: 1, gap: 4 },
  cardTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  cardMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  moodRow: { flexDirection: "row", gap: 4, marginTop: 4 },
  moodDot: { width: 8, height: 8, borderRadius: 4 },
  actions: { flexDirection: "row", gap: spacing.sm, marginTop: spacing.sm },
  actBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 4, paddingVertical: 8, borderRadius: radius.pill, borderWidth: 1, backgroundColor: colors.surfaceSecondary },
  actText: { fontFamily: font(500), fontSize: 12 },
});
