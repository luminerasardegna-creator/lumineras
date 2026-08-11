import React, { useEffect, useState, useCallback } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, RefreshControl, TextInput, KeyboardAvoidingView, Platform } from "react-native";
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
  const [importText, setImportText] = useState("");
  const [importing, setImporting] = useState(false);
  const [importMsg, setImportMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [bulk, setBulk] = useState(false);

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

  const runImport = async () => {
    if (importText.trim().length < 5) return;
    setImporting(true);
    setImportMsg(null);
    try {
      const endpoint = bulk ? "/api/admin/import-social/bulk" : "/api/admin/import-social";
      const r = await apiFetch(endpoint, { method: "POST", body: JSON.stringify({ content: importText.trim() }) });
      if (r.ok) {
        const data = await r.json();
        setImportText("");
        if (bulk) {
          setImportMsg({ ok: true, text: `✓ Create ${data.count} bozze` });
        } else {
          setImportMsg({ ok: true, text: `✓ "${data.event.title_it}" ${data.geocoded ? "" : "· luogo da verificare"}` });
        }
        await load();
      } else {
        const err = await r.json().catch(() => ({}));
        setImportMsg({ ok: false, text: err.detail || "Errore import" });
      }
    } catch {
      setImportMsg({ ok: false, text: "Errore di rete" });
    } finally {
      setImporting(false);
    }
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

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <FlatList
          data={loading ? [] : events}
          keyExtractor={(e) => e.id}
          contentContainerStyle={{ padding: spacing.lg, paddingBottom: 40, gap: spacing.md }}
          keyboardShouldPersistTaps="handled"
          ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          ListHeaderComponent={
            <View style={styles.importBox} testID="import-social-box">
              <View style={styles.importHead}>
                <Ionicons name="sparkles" size={16} color={colors.brandPrimary} />
                <Text style={styles.importTitle}>Import da Social (AI)</Text>
              </View>
              <Text style={styles.importHint}>Incolla il testo di un post Facebook/Instagram o un link. L&apos;AI crea le bozze evento.</Text>
              <View style={styles.modeRow}>
                <Pressable onPress={() => setBulk(false)} style={[styles.modeBtn, !bulk && styles.modeBtnActive]} testID="import-mode-single">
                  <Text style={[styles.modeText, !bulk && styles.modeTextActive]}>Singolo</Text>
                </Pressable>
                <Pressable onPress={() => setBulk(true)} style={[styles.modeBtn, bulk && styles.modeBtnActive]} testID="import-mode-bulk">
                  <Text style={[styles.modeText, bulk && styles.modeTextActive]}>Multiplo</Text>
                </Pressable>
              </View>
              <TextInput
                value={importText}
                onChangeText={setImportText}
                style={styles.importInput}
                multiline
                placeholder={bulk ? "Incolla piu post insieme (uno per riga o separati da spazio). L'AI li divide e crea tutte le bozze..." : "Es: Sabato sera festa in spiaggia al Poetto, Cagliari. DJ dalle 22, ingresso 15€..."}
                placeholderTextColor={colors.muted}
                testID="import-input"
              />
              <Pressable onPress={runImport} disabled={importing || importText.trim().length < 5} style={[styles.importBtn, (importing || importText.trim().length < 5) && { opacity: 0.5 }]} testID="import-run-btn">
                {importing ? <ActivityIndicator color="#fff" /> : (
                  <>
                    <Ionicons name="download-outline" size={16} color="#fff" />
                    <Text style={styles.importBtnText}>{bulk ? "Estrai tutti gli eventi" : "Estrai e crea bozza"}</Text>
                  </>
                )}
              </Pressable>
              {importMsg && (
                <View style={[styles.importToast, { backgroundColor: importMsg.ok ? colors.success + "18" : colors.error + "18" }]}>
                  <Text style={[styles.importToastText, { color: importMsg.ok ? colors.success : colors.error }]}>{importMsg.text}</Text>
                </View>
              )}
              <Text style={styles.pendingLabel}>In attesa di approvazione · {events.length}</Text>
            </View>
          }
          ListEmptyComponent={
            loading ? (
              <View style={styles.centerPad}><ActivityIndicator color={colors.brandPrimary} /></View>
            ) : (
              <View style={styles.centerPad}>
                <Ionicons name="checkmark-done-circle-outline" size={56} color={colors.success} />
                <Text style={styles.emptyText}>{t(lang, "empty_pending")}</Text>
              </View>
            )
          }
          renderItem={({ item }) => (
            <View style={styles.card} testID={`pending-${item.id}`}>
              <Image source={{ uri: item.image_url || "https://images.unsplash.com/photo-1620745272999-a22511077298?w=400" }} style={styles.cardImg} contentFit="cover" />
              <View style={styles.cardBody}>
                <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
                  <Text style={[styles.cardTitle, { flex: 1 }]} numberOfLines={2}>{localizedTitle(lang as Lang, item)}</Text>
                  {item.source === "social_import" && (
                    <View style={styles.sourceBadge}><Ionicons name="sparkles" size={9} color={colors.brandPrimary} /><Text style={styles.sourceText}>AI</Text></View>
                  )}
                </View>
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
                  <Pressable onPress={() => router.push({ pathname: "/edit-event/[id]", params: { id: item.id } })} style={[styles.actBtn, { borderColor: colors.border }]} testID={`edit-${item.id}`}>
                    <Ionicons name="create-outline" size={18} color={colors.onSurface} />
                    <Text style={[styles.actText, { color: colors.onSurface }]}>Modifica</Text>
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
      </KeyboardAvoidingView>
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
  centerPad: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: spacing.xxxl },
  importBox: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.lg, marginBottom: spacing.sm },
  importHead: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  importTitle: { fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  importHint: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 4, lineHeight: 17 },
  modeRow: { flexDirection: "row", backgroundColor: colors.surfaceTertiary, borderRadius: radius.pill, padding: 3, marginTop: spacing.md },
  modeBtn: { flex: 1, paddingVertical: 7, borderRadius: radius.pill, alignItems: "center" },
  modeBtnActive: { backgroundColor: colors.surfaceSecondary },
  modeText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  modeTextActive: { color: colors.onSurface },
  importInput: { backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, padding: spacing.md, minHeight: 90, textAlignVertical: "top", fontFamily: font(400), fontSize: 14, color: colors.onSurface, marginTop: spacing.md },
  importBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 12, marginTop: spacing.md },
  importBtnText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 14 },
  importToast: { padding: spacing.md, borderRadius: radius.md, marginTop: spacing.md },
  importToastText: { fontFamily: font(500), fontSize: 13 },
  pendingLabel: { fontFamily: font(500), fontSize: 11, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1, marginTop: spacing.lg },
  sourceBadge: { flexDirection: "row", alignItems: "center", gap: 2, backgroundColor: colors.brandTertiary, paddingHorizontal: 6, paddingVertical: 2, borderRadius: radius.pill },
  sourceText: { fontFamily: font(500), fontSize: 9, color: colors.onBrandTertiary },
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
  actions: { flexDirection: "row", gap: 6, marginTop: spacing.sm },
  actBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 3, paddingVertical: 8, paddingHorizontal: 4, borderRadius: radius.pill, borderWidth: 1, backgroundColor: colors.surfaceSecondary },
  actText: { fontFamily: font(500), fontSize: 11 },
});
