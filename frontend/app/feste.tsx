import React, { useCallback, useEffect, useState } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { EventDay } from "@/src/components/EventText";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, INK, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { useDropDeleted } from "@/src/deletedEvents";
import { t, localizedTitle, Lang } from "@/src/i18n";

type Tab = "capodanno" | "feste";

// Holiday page (New Year's Eve + events from 20 December): also a link to share, /feste
export default function FesteScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const { tab: initial } = useLocalSearchParams<{ tab?: string }>();
  const [tab, setTab] = useState<Tab>(initial === "feste" ? "feste" : "capodanno");
  const [data, setData] = useState<Record<Tab, any[]> | null>(null);
  const [failed, setFailed] = useState(false);

  const load = useCallback(async () => {
    setFailed(false);
    try {
      const r = await apiFetch("/api/events/holidays");
      if (r.ok) setData(await r.json());
      else setFailed(true);
    } catch { setFailed(true); }
  }, [apiFetch]);
  useEffect(() => { load(); }, [load]);
  useDropDeleted(useCallback((keep) => setData((p) => p && { capodanno: p.capodanno.filter(keep), feste: p.feste.filter(keep) }), []));

  const locale = lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT";

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="feste-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="feste-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.title}>{t(lang, "feste_title")}</Text>
      </View>
      <View style={styles.tabs}>
        {(["capodanno", "feste"] as Tab[]).map((k) => (
          <Pressable key={k} onPress={() => setTab(k)} style={[styles.tab, tab === k && styles.tabOn]} testID={`feste-tab-${k}`}>
            <Text style={[styles.tabText, tab === k && { color: "#fff" }]}>{t(lang, k === "capodanno" ? "feste_newyear" : "feste_from20")}</Text>
          </Pressable>
        ))}
      </View>
      {!data && !failed ? (
        <ActivityIndicator style={{ marginTop: spacing.xxl }} color={colors.brandPrimary} />
      ) : (
        <FlatList
          data={data?.[tab] || []}
          keyExtractor={(e) => e.id}
          contentContainerStyle={styles.list}
          ListEmptyComponent={
            <Pressable onPress={load} disabled={!failed}><Text style={styles.empty}>{t(lang, failed ? "pwd_error" : "empty_events")}</Text></Pressable>
          }
          renderItem={({ item }) => {
            const d = new Date(item.start_datetime);
            return (
              <Pressable onPress={() => router.push({ pathname: "/event/[id]", params: { id: item.id } })} style={styles.row} testID={`feste-event-${item.id}`}>
                <EventDay id={item.id} start={item.start_datetime} lang={lang} style={styles.img} />
                <View style={{ flex: 1, paddingVertical: 11 }}>
                  <Text style={styles.date}>{d.toLocaleDateString(locale, { weekday: "short", day: "numeric", month: "short", timeZone: "Europe/Rome" })}</Text>
                  <Text style={styles.name} numberOfLines={2}>{localizedTitle(lang as Lang, item)}</Text>
                  <Text style={styles.place} numberOfLines={1}>{item.location_name}</Text>
                </View>
              </Pressable>
            );
          }}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  tabs: { flexDirection: "row", gap: spacing.sm, paddingHorizontal: spacing.lg, paddingBottom: spacing.sm },
  tab: { flex: 1, alignItems: "center", paddingVertical: 10, borderRadius: radius.pill, borderWidth: 1, borderColor: TITLE },
  tabOn: { backgroundColor: TITLE },
  tabText: { fontFamily: font(600), fontSize: 13.5, color: TITLE },
  list: { padding: spacing.lg, paddingTop: spacing.sm, paddingBottom: 60, gap: spacing.md, width: "100%", maxWidth: 760, alignSelf: "center" },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, overflow: "hidden", paddingRight: spacing.md },
  img: { width: 76, alignSelf: "stretch", borderRadius: 0 },
  date: { fontFamily: font(600), fontSize: 12, color: BRAND_GREEN, textTransform: "capitalize" },
  name: { fontFamily: font(600), fontSize: 14.5, lineHeight: 19, color: colors.onSurface, marginTop: 1 },
  place: { fontFamily: font(400), fontSize: 12.5, color: colors.onSurfaceTertiary, marginTop: 2 },
  empty: { textAlign: "center", marginTop: spacing.xxl, fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
});
