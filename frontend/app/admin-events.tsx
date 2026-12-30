import React, { useCallback, useEffect, useState } from "react";
import {
  View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator,
  RefreshControl, TextInput,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, moodColor, INK, titleFont, LIME, HEAD_SOFT, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { confirmDeleteEvent } from "@/src/deletedEvents";
import { t, localizedTitle, Lang } from "@/src/i18n";

const EDIT_LABEL: Record<string, string> = { it: "Modifica", en: "Edit", de: "Bearbeiten", fr: "Modifier", es: "Editar" };

export default function AdminEventsScreen() {
  const router = useRouter();
  const { user, lang, apiFetch } = useAuth();
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [query, setQuery] = useState("");
  const [importedOnly, setImportedOnly] = useState(false);

  const load = useCallback(async (q?: string, imp?: boolean) => {
    const params = new URLSearchParams();
    if (q && q.trim()) params.set("q", q.trim());
    if (imp) params.set("imported", "1");
    const qs = params.toString() ? `?${params.toString()}` : "";
    const r = await apiFetch(`/api/admin/events/all${qs}`);
    if (r.ok) setEvents(await r.json());
    else setEvents([]);
    setLoading(false);
    setRefreshing(false);
  }, [apiFetch]);

  useEffect(() => { load(); }, [load]);
  useFocusEffect(useCallback(() => { load(query, importedOnly); }, [load, query, importedOnly]));

  useEffect(() => {
    const tm = setTimeout(() => load(query, importedOnly), 350);
    return () => clearTimeout(tm);
  }, [query, importedOnly, load]);

  const [reports, setReports] = useState<Record<string, any>>({});
  const loadReport = async (id: string) => {
    if (reports[id]) { setReports((p) => ({ ...p, [id]: null })); return; }
    const r = await apiFetch(`/api/admin/events/${id}/report`);
    if (r.ok) { const d = await r.json(); setReports((p) => ({ ...p, [id]: d })); }
  };
  const setFeatured = async (item: any, on: boolean) => {
    const r = await apiFetch(`/api/admin/events/${item.id}/featured`, { method: on ? "PUT" : "DELETE" });
    if (r.ok) { const ev = await r.json(); setEvents((p) => p.map((e) => (e.id === ev.id ? ev : e))); }
  };
  const day = (iso: string) => new Date(iso).toLocaleDateString("it-IT", { day: "numeric", month: "long" });
  const beforeAfter = (label: string, b: number | null, d: number) => `${label}: ${d}${b == null ? "" : ` (prima ${b})`}`;

  const askDelete = (item: any) =>
    confirmDeleteEvent(apiFetch, lang as Lang, item, () => setEvents((prev) => prev.filter((e) => e.id !== item.id)));

  if (user?.role !== "admin") {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.center}>
          <Text style={styles.errorText}>Admin only</Text>
          <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.backBtn}><Text style={styles.backText}>{t(lang, "close")}</Text></Pressable>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="admin-events-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="admin-events-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>{t(lang, "admin_published")}</Text>
          <Text style={styles.subtitle}>{events.length}</Text>
        </View>
      </View>

      <View style={styles.searchWrap}>
        <Ionicons name="search-outline" size={18} color={colors.muted} />
        <TextInput
          value={query}
          onChangeText={setQuery}
          style={styles.searchInput}
          placeholder={t(lang, "admin_search_events")}
          placeholderTextColor={colors.muted}
          autoCapitalize="none"
          testID="admin-events-search"
        />
        {query.length > 0 && (
          <Pressable onPress={() => setQuery("")} testID="admin-events-clear"><Ionicons name="close-circle" size={18} color={colors.muted} /></Pressable>
        )}
      </View>

      <View style={styles.toggleWrap}>
        <Pressable onPress={() => setImportedOnly((v) => !v)} style={[styles.impChip, importedOnly && styles.impChipActive]} testID="admin-events-imported-toggle">
          <Ionicons name="cloud-download-outline" size={15} color={importedOnly ? "#fff" : colors.onSurface} />
          <Text style={[styles.impChipText, importedOnly && { color: "#fff" }]}>{t(lang, "admin_imported_only")}</Text>
        </Pressable>
      </View>

      <FlatList
        data={loading ? [] : events}
        keyExtractor={(e) => e.id}
        contentContainerStyle={{ padding: spacing.lg, paddingBottom: 40, gap: spacing.md }}
        ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(query, importedOnly); }} />}
        ListEmptyComponent={
          loading ? (
            <View style={styles.centerPad}><ActivityIndicator color={colors.brandPrimary} /></View>
          ) : (
            <View style={styles.centerPad}>
              <Ionicons name="calendar-outline" size={56} color={colors.muted} />
              <Text style={styles.emptyText}>{t(lang, "admin_no_events")}</Text>
            </View>
          )
        }
        renderItem={({ item }) => {
          const dt = item.start_datetime ? new Date(item.start_datetime) : null;
          const isFeatured = !!item.featured_until && new Date(item.featured_until) > new Date();
          const rep = reports[item.id];
          return (
            <View style={styles.card} testID={`published-${item.id}`}>
              <Pressable onPress={() => router.push({ pathname: "/edit-event/[id]", params: { id: item.id } })} testID={`img-published-${item.id}`}>
                <Image source={{ uri: item.image_url || "https://images.unsplash.com/photo-1620745272999-a22511077298?w=400" }} style={styles.cardImg} contentFit="cover" />
                <View style={styles.imgEditBadge}><Ionicons name="camera" size={11} color="#fff" /></View>
              </Pressable>
              <View style={styles.cardBody}>
                <Text style={styles.cardTitle} numberOfLines={2}>{localizedTitle(lang as Lang, item)}</Text>
                <Text style={styles.cardMeta} numberOfLines={1}>
                  {item.location_name}{dt ? ` · ${dt.toLocaleDateString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { day: "2-digit", month: "short" })}` : ""}
                </Text>
                <View style={styles.moodRow}>
                  {(item.mood_ids || []).map((mid: string) => (
                    <View key={mid} style={[styles.moodDot, { backgroundColor: moodColor(mid) }]} />
                  ))}
                  {item.source_name ? <Text style={styles.srcText} numberOfLines={1}>{item.source_name}</Text> : null}
                </View>
                <View style={styles.actions}>
                  <Pressable onPress={() => askDelete(item)} style={[styles.actBtn, { borderColor: colors.error }]} testID={`del-published-${item.id}`}>
                    <Ionicons name="trash-outline" size={16} color={colors.error} />
                    <Text style={[styles.actText, { color: colors.error }]}>{t(lang, "admin_delete")}</Text>
                  </Pressable>
                  <Pressable onPress={() => router.push({ pathname: "/edit-event/[id]", params: { id: item.id } })} style={[styles.actBtn, { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary }]} testID={`edit-published-${item.id}`}>
                    <Ionicons name="create-outline" size={16} color="#fff" />
                    <Text style={[styles.actText, { color: "#fff" }]}>{EDIT_LABEL[lang] || "Modifica"}</Text>
                  </Pressable>
                </View>
                <View style={styles.actions}>
                  <Pressable onPress={() => setFeatured(item, !isFeatured)} style={[styles.actBtn, { borderColor: colors.moodTradition }, isFeatured && { backgroundColor: "#FFF0A6" }]} testID={`feature-${item.id}`}>
                    <Ionicons name={isFeatured ? "star" : "star-outline"} size={16} color="#1F5697" />
                    <Text style={[styles.actText, { color: "#1F5697" }]}>{isFeatured ? "Togli evidenza" : "In evidenza 7 giorni"}</Text>
                  </Pressable>
                  {item.featured_from ? (
                    <Pressable onPress={() => loadReport(item.id)} style={[styles.actBtn, { borderColor: colors.moodTradition, flexGrow: 0, flexShrink: 0, flexBasis: "auto", paddingHorizontal: spacing.md }]} testID={`report-${item.id}`}>
                      <Text style={[styles.actText, { color: "#1F5697" }]}>Numeri</Text>
                    </Pressable>
                  ) : null}
                </View>
                {isFeatured ? <Text style={styles.cardMeta}>In cima alla mappa fino al {day(item.featured_until)}</Text> : null}
                {rep ? (
                  <View style={styles.report} testID={`report-box-${item.id}`}>
                    <Text style={styles.reportHead}>In evidenza dal {day(rep.from)} al {day(rep.until)}</Text>
                    <Text style={styles.reportText}>{beforeAfter("Aperture della scheda", rep.before.views, rep.during.views)}</Text>
                    <Text style={styles.reportText}>{beforeAfter("Tocchi dalla mappa", null, rep.during.map)}</Text>
                    <Text style={styles.reportText}>{beforeAfter("Tocchi sul link", rep.before.links, rep.during.links)}</Text>
                    <Text style={styles.reportText}>{beforeAfter("Salvataggi", rep.before.saves, rep.during.saves)}</Text>
                  </View>
                ) : null}
              </View>
            </View>
          );
        }}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flexShrink: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  subtitle: { fontFamily: mottoFont(), fontSize: 13, color: HEAD_SOFT},
  searchWrap: { flexDirection: "row", alignItems: "center", gap: spacing.sm, marginHorizontal: spacing.lg, marginBottom: spacing.sm, paddingHorizontal: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border },
  searchInput: { flex: 1, paddingVertical: 11, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: spacing.md, padding: spacing.xl },
  centerPad: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: spacing.xxxl },
  errorText: { fontFamily: font(500), fontSize: 15, color: colors.error },
  backBtn: { paddingHorizontal: spacing.lg, paddingVertical: spacing.sm, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary },
  backText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  emptyText: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  card: { flexDirection: "row", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  cardImg: { width: 80, height: 80, borderRadius: radius.sm, backgroundColor: colors.surfaceTertiary },
  imgEditBadge: { position: "absolute", right: 4, bottom: 4, width: 22, height: 22, borderRadius: 11, backgroundColor: "rgba(0,0,0,0.55)", alignItems: "center", justifyContent: "center" },
  toggleWrap: { paddingHorizontal: spacing.lg, marginBottom: spacing.sm },
  impChip: { flexDirection: "row", alignItems: "center", gap: 6, alignSelf: "flex-start", paddingHorizontal: spacing.md, paddingVertical: 7, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  impChipActive: { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary },
  impChipText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  cardBody: { flex: 1, gap: 4 },
  cardTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  cardMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  moodRow: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: 4 },
  moodDot: { width: 8, height: 8, borderRadius: 4 },
  srcText: { fontFamily: font(400), fontSize: 10, color: colors.muted, marginLeft: 4, flex: 1 },
  actions: { flexDirection: "row", gap: 6, marginTop: spacing.sm },
  actBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 4, paddingVertical: 8, borderRadius: radius.pill, borderWidth: 1, backgroundColor: colors.surfaceSecondary },
  report: { marginTop: spacing.sm, padding: spacing.md, borderRadius: radius.sm, backgroundColor: colors.surfaceTertiary, gap: 2 },
  reportHead: { fontFamily: font(600), fontSize: 13, color: colors.onSurfaceTertiary },
  reportText: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary },
  actText: { fontFamily: font(500), fontSize: 12 },
});
