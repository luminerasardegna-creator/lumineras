import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { useAuth } from "@/src/auth";
import { EventDay } from "@/src/components/EventText";
import { daysText, hasTime, romeTime } from "@/src/eventTime";
import { t, localizedTitle, Lang } from "@/src/i18n";
import { colors, font, INK, monoFont, spacing, titleFont } from "@/src/theme";

/** An address that leads nowhere: says so, with a way out and the next events. */
export default function NotHere({ title, text }: { title: string; text: string }) {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [next, setNext] = useState<any[]>([]);
  useEffect(() => {
    apiFetch("/api/events?when=week&light=1").then((r) => (r.ok ? r.json() : [])).then((l: any[]) => {
      const now = Date.now();
      setNext(l.filter((e) => Date.parse(e.start_datetime) >= now).slice(0, 5));
    }).catch(() => { /* the button is enough */ });
  }, [apiFetch]);
  return (
    <SafeAreaView edges={["top", "bottom"]} style={styles.page} testID="not-here">
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.title} accessibilityRole="header">{title}</Text>
        <Text style={styles.text}>{text}</Text>
        <Pressable onPress={() => router.replace("/discover")} style={styles.btn} accessibilityRole="button" testID="not-here-go">
          <Text style={styles.btnText}>{t(lang, "nf_go")}</Text>
        </Pressable>
        {next.length > 0 && <Text style={styles.sub}>{t(lang, "nf_next")}</Text>}
        {next.map((e) => (
          <Pressable key={e.id} onPress={() => router.replace({ pathname: "/event/[id]", params: { id: e.id } })} style={styles.row} accessibilityRole="link" testID={`not-here-${e.id}`}>
            <EventDay id={e.id} start={e.start_datetime} end={e.end_datetime} lang={lang} />
            <View style={{ flex: 1 }}>
              <Text style={styles.rowTitle} numberOfLines={3}>{localizedTitle(lang as Lang, e)}</Text>
              <Text style={styles.meta} numberOfLines={2}>{daysText(e.start_datetime, e.end_datetime, lang)}{hasTime(e.start_datetime) ? `, ${romeTime(e.start_datetime)}` : ""} · {e.location_name}</Text>
            </View>
          </Pressable>
        ))}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.surface },
  content: { padding: spacing.lg, paddingTop: 56, paddingBottom: 60, width: "100%", maxWidth: 640, alignSelf: "center" },
  title: { fontFamily: titleFont(700), fontSize: 32, lineHeight: 39, color: INK },
  text: { fontFamily: font(400), fontSize: 16, lineHeight: 24, color: INK, marginTop: spacing.md },
  btn: { alignSelf: "flex-start", minHeight: 50, justifyContent: "center", paddingHorizontal: 24, borderRadius: 25, backgroundColor: INK, marginTop: spacing.lg },
  btnText: { fontFamily: font(600), fontSize: 16, color: "#FFFFFF" },
  sub: { fontFamily: titleFont(), fontSize: 23, lineHeight: 29, color: INK, marginTop: 40, marginBottom: 8 },
  row: { flexDirection: "row", gap: 12, alignItems: "center", paddingVertical: 10, borderTopWidth: 1, borderTopColor: colors.border },
  rowTitle: { fontFamily: font(600), fontSize: 16, lineHeight: 21, color: INK },
  meta: { fontFamily: monoFont(), fontSize: 13, lineHeight: 18, color: colors.onSurfaceTertiary, marginTop: 3 },
});
