import React, { useCallback, useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { openOut } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { EventDay } from "@/src/components/EventText";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, INK, LIME, accentFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { useDropDeleted } from "@/src/deletedEvents";
import { t, localizedTitle, Lang } from "@/src/i18n";

const SC = "https://www.sardegnacultura.it/categoria/";
const STEP = 12;

// Sardegna Cultura topics; the titles stay in Italian like the pages they open
const TOPICS: { title: string; url: string; icon: string }[] = [
  { title: "Storia", url: `${SC}storia`, icon: "hourglass-outline" },
  { title: "Siti archeologici", url: `${SC}luoghi/siti-archeologici`, icon: "prism-outline" },
  { title: "Letteratura", url: `${SC}arti/letteratura`, icon: "book-outline" },
  { title: "Arti", url: `${SC}arti`, icon: "color-palette-outline" },
  { title: "Lingua sarda", url: `${SC}lingua`, icon: "chatbubbles-outline" },
  { title: "Feste e tradizioni", url: `${SC}tradizioni`, icon: "flame-outline" },
];

// Culture section: upcoming cultural events, museums, themed itineraries and Sardegna Cultura. Link to share: /cultura
export default function CulturaScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [events, setEvents] = useState<any[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [shown, setShown] = useState(STEP);

  const load = useCallback(async () => {
    setFailed(false);
    try {
      const r = await apiFetch("/api/events?mood_id=mood-culture&when=all&light=1");
      if (r.ok) setEvents(await r.json());
      else setFailed(true);
    } catch { setFailed(true); }
  }, [apiFetch]);
  useEffect(() => { load(); }, [load]);
  useDropDeleted(useCallback((keep) => setEvents((p) => p && p.filter(keep)), []));

  const locale = lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT";
  const day = (iso: string) => new Date(iso).toLocaleDateString(locale, { weekday: "short", day: "numeric", month: "short", timeZone: "Europe/Rome" });
  // exhibitions already open: the closing day says more than the first one
  const when = (ev: any) => (new Date(ev.start_datetime) < new Date() && ev.end_datetime ? `${t(lang, "cult_until")} ${day(ev.end_datetime)}` : day(ev.start_datetime));

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="cultura-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="cultura-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.title}>{t(lang, "cult_title")}</Text>
      </View>

      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.quick}>
          <Pressable onPress={() => router.push("/museums")} style={[styles.quickBtn, { backgroundColor: "#0E7282" }]} testID="cultura-museums">
            <Ionicons name="business-outline" size={24} color="#fff" />
            <Text style={styles.quickText}>{t(lang, "museums_title")}</Text>
          </Pressable>
          <Pressable onPress={() => router.push({ pathname: "/itinerari", params: { tema: "letterari" } })} style={[styles.quickBtn, { backgroundColor: "#0A6875" }]} testID="cultura-letterari">
            <Ionicons name="book-outline" size={24} color="#fff" />
            <Text style={styles.quickText}>{t(lang, "perc_letterari")}</Text>
          </Pressable>
          <Pressable onPress={() => router.push({ pathname: "/itinerari", params: { tema: "storia" } })} style={[styles.quickBtn, { backgroundColor: "#1F5697" }]} testID="cultura-storia">
            <Ionicons name="hourglass-outline" size={24} color="#fff" />
            <Text style={styles.quickText}>{t(lang, "perc_storia")}</Text>
          </Pressable>
        </View>

        <Text style={styles.section}>{t(lang, "cult_events")}</Text>
        {!events && !failed ? <ActivityIndicator style={{ marginVertical: spacing.xl }} color={colors.brandPrimary} /> : null}
        {failed ? <Pressable onPress={load}><Text style={styles.empty}>{t(lang, "pwd_error")}</Text></Pressable> : null}
        {events && events.length === 0 ? <Text style={styles.empty}>{t(lang, "empty_events")}</Text> : null}
        {(events || []).slice(0, shown).map((ev) => (
          <Pressable key={ev.id} onPress={() => router.push({ pathname: "/event/[id]", params: { id: ev.id } })} style={styles.row} testID={`cultura-event-${ev.id}`}>
            <EventDay id={ev.id} start={ev.start_datetime} end={ev.end_datetime} lang={lang} style={styles.img} />
            <View style={{ flex: 1, paddingVertical: spacing.sm }}>
              <Text style={styles.date}>{when(ev)}</Text>
              <Text style={styles.name} numberOfLines={2}>{localizedTitle(lang as Lang, ev)}</Text>
              <Text style={styles.place} numberOfLines={1}>{ev.location_name}</Text>
            </View>
          </Pressable>
        ))}
        {events && events.length > shown && (
          <Pressable onPress={() => setShown((n) => n + STEP)} style={styles.more} testID="cultura-more">
            <Text style={styles.moreText}>{t(lang, "cult_more")}</Text>
          </Pressable>
        )}

        <Text style={styles.section}>{t(lang, "cult_read")}</Text>
        <Text style={styles.text}>{t(lang, "cult_read_sub")}</Text>
        <View style={styles.topics}>
          {TOPICS.map((x) => (
            <Pressable key={x.url} onPress={() => openOut(x.url)} style={styles.topic} testID="cultura-topic">
              <Ionicons name={x.icon as any} size={18} color={TITLE} />
              <Text style={styles.topicText}>{x.title}</Text>
              <Ionicons name="open-outline" size={14} color={colors.muted} />
            </Pressable>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  scroll: { padding: spacing.lg, paddingTop: spacing.sm, paddingBottom: 60, width: "100%", maxWidth: 760, alignSelf: "center" },
  quick: { flexDirection: "row", gap: spacing.sm },
  quickBtn: { flex: 1, minHeight: 96, borderRadius: radius.lg, padding: spacing.md, justifyContent: "space-between" },
  quickText: { fontFamily: font(600), fontSize: 13.5, lineHeight: 17, color: "#fff" },
  section: { fontFamily: accentFont(), fontSize: 18, color: TITLE, marginTop: spacing.xl, marginBottom: spacing.sm },
  text: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurfaceTertiary, marginBottom: spacing.md },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, overflow: "hidden", paddingRight: spacing.md, marginBottom: spacing.md },
  img: { width: 76, alignSelf: "stretch", borderRadius: 0 },
  date: { fontFamily: font(600), fontSize: 12.5, color: BRAND_GREEN },
  name: { fontFamily: font(600), fontSize: 14.5, lineHeight: 19, color: colors.onSurfaceTertiary, marginTop: 1 },
  place: { fontFamily: font(400), fontSize: 12.5, color: colors.onSurfaceTertiary, marginTop: 2 },
  more: { alignSelf: "center", paddingHorizontal: spacing.lg, paddingVertical: 11, borderRadius: radius.pill, borderWidth: 1, borderColor: TITLE },
  moreText: { fontFamily: font(600), fontSize: 13.5, color: TITLE },
  topics: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  topic: { flexDirection: "row", alignItems: "center", gap: 7, paddingHorizontal: spacing.md, paddingVertical: 11, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  topicText: { fontFamily: font(600), fontSize: 13.5, color: colors.onSurfaceTertiary },
  empty: { textAlign: "center", marginVertical: spacing.xl, fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
});
