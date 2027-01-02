import React, { useState, useCallback, useEffect } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, INK, titleFont, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { localeOf, ROME } from "@/src/eventTime";
import { useNeedsLogin } from "@/src/needs-login";
import { t } from "@/src/i18n";
import { clearFromPhone, onPush } from "@/src/push";
import PushCard from "@/src/components/PushCard";

const ICON: Record<string, string> = { mesa_join: "person-add-outline", mesa_leave: "person-remove-outline", mesa_removed: "person-remove-outline", mesa_changed: "create-outline", mesa_cancel: "close-circle-outline", event_approved: "checkmark-circle-outline", mesa_chat: "chatbubble-ellipses-outline", event_thread: "chatbubble-ellipses-outline", event_pending: "shield-checkmark-outline", photo_report: "flag-outline", content_report: "flag-outline", content_removed: "alert-circle-outline", report_closed: "checkmark-circle-outline", photo_removed: "image-outline", partner_lead: "business-outline" };

export default function NotificationsScreen() {
  const router = useRouter();
  const { lang, apiFetch, refreshNotifications, user } = useAuth();
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    const r = await apiFetch("/api/me/notifications");
    if (r.ok) { const d = await r.json(); setItems(d.notifications || []); }
    setLoading(false);
    // mark read
    await apiFetch("/api/me/notifications/read", { method: "POST" });
    refreshNotifications();
  }, [apiFetch, refreshNotifications]);

  // one that arrives while the list is open appears at once (and stays on top of the phone: closing it would cut its sound)
  useEffect(() => onPush((m) => { if (m.type === "arrived") load(); }), [load]);

  const open = (item: any) => {
    setItems((all) => all.filter((n) => n.id !== item.id));       // opened: it leaves the list
    apiFetch(`/api/me/notifications/${item.id}`, { method: "DELETE" }).catch(() => { /* still there next time */ });
    if (item.url && item.url !== "/notifications") router.push(item.url);
  };

  const clearAll = async () => {
    const before = items;
    setItems([]);
    const ok = await apiFetch("/api/me/notifications", { method: "DELETE" }).then((r) => r.ok, () => false);
    if (!ok) setItems(before);
  };

  useFocusEffect(useCallback(() => { if (!user) return; setLoading(true); load(); clearFromPhone(); }, [user, load]));

  const gate = useNeedsLogin("/notifications");
  if (gate) return gate;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="notifications-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="notif-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>{t(lang, "notifications")}</Text>
        {items.length > 0 && !loading
          ? <Pressable onPress={clearAll} style={styles.clear} testID="notif-clear"><Text style={styles.clearText}>{t(lang, "notif_clear")}</Text></Pressable>
          : <View style={{ width: 40 }} />}
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : (
        <FlatList
          data={items}
          keyExtractor={(n) => n.id}
          contentContainerStyle={{ padding: spacing.lg, gap: spacing.sm }}
          ItemSeparatorComponent={() => <View style={{ height: spacing.sm }} />}
          ListHeaderComponent={<PushCard />}
          ListEmptyComponent={<View style={styles.center}><Ionicons name="notifications-off-outline" size={52} color={colors.muted} /><Text style={styles.empty}>{t(lang, "no_notifications")}</Text></View>}
          renderItem={({ item }) => (
            <Pressable
              onPress={() => open(item)}
              style={[styles.row, !item.read && styles.rowUnread]}
              testID={`notif-${item.id}`}
            >
              <View style={styles.nIcon}><Ionicons name={(ICON[item.type] || "notifications-outline") as any} size={18} color={colors.brandPrimary} /></View>
              <View style={{ flex: 1 }}>
                <Text style={styles.nTitle} numberOfLines={1}>{item.title}</Text>
                <Text style={styles.nBody} numberOfLines={3}>{item.body}</Text>
                <Text style={styles.nTime}>{new Date(item.created_at).toLocaleString(localeOf(lang), { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", ...ROME })}</Text>
              </View>
              {!item.read && <View style={styles.dot} />}
            </Pressable>
          )}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  clear: { minHeight: 44, justifyContent: "center", paddingHorizontal: 4 },
  clearText: { fontFamily: font(500), fontSize: 14, color: colors.brandPrimary, textDecorationLine: "underline" },
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: 64 },
  empty: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  rowUnread: { borderColor: colors.brandSecondary, backgroundColor: colors.brandTertiary + "25" },
  nIcon: { width: 40, height: 40, borderRadius: radius.md, backgroundColor: "#E9F0E2", alignItems: "center", justifyContent: "center" },
  nTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  nBody: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: 2 },
  nTime: { fontFamily: font(400), fontSize: 11, color: colors.muted, marginTop: 4 },
  dot: { width: 8, height: 8, borderRadius: 4, backgroundColor: colors.brandPrimary },
});
