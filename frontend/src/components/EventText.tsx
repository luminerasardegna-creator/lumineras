import React from "react";
import { View, Text, Pressable, StyleSheet, StyleProp, ViewStyle } from "react-native";
import { colors, font, INK, mottoFont, titleFont } from "@/src/theme";
import { hasTime } from "@/src/eventTime";
import { t, Lang } from "@/src/i18n";

// Events are shown with words only (Lumi's choice, 31/12/2026): no photos, no posters, no drawn covers.
const BLUE = "#1F5697";
const TINTS = ["#E4F2F1", "#FCEFF2", "#EEF3E9", "#E8EEF6"];
const TZ = { timeZone: "Europe/Rome" } as const;
const LOCALES: Record<string, string> = { en: "en-GB", de: "de-DE", fr: "fr-FR", es: "es-ES" };

export const tintOf = (id: string) => TINTS[(id || "").split("").reduce((a, c) => a + c.charCodeAt(0), 0) % TINTS.length];

/** The day to write large: the first one, or the last one when the event has already begun and goes on for days. */
function dayOf(start: string, end: string | null | undefined, lang: string) {
  const day = (d: Date) => d.toLocaleDateString("en-CA", TZ);
  const a = new Date(start), b = end ? new Date(end) : null, now = new Date();
  const until = !!b && b > now && day(a) < day(now) && day(b) > day(a);
  const d = until && b ? b : a;
  const loc = LOCALES[lang] || "it-IT";
  return {
    until, number: Number(day(d).slice(8)),
    month: d.toLocaleDateString(loc, { month: "long", ...TZ }), short: d.toLocaleDateString(loc, { month: "short", ...TZ }).replace(".", ""),
    time: !until && hasTime(start) ? a.toLocaleTimeString(loc, { hour: "2-digit", minute: "2-digit", ...TZ }) : "",
  };
}

/** Small square with the day, at the start of a row. */
export function EventDay({ id, start, end, lang, style }: { id: string; start?: string | null; end?: string | null; lang: string; style?: StyleProp<ViewStyle> }) {
  if (!start) return null;
  const d = dayOf(start, end, lang);
  return (
    <View style={[styles.day, { backgroundColor: tintOf(id) }, style]}>
      {d.until && <Text style={styles.until} numberOfLines={1}>{t(lang as Lang, "home_until")}</Text>}
      <Text style={styles.dayN}>{d.number}</Text>
      <Text style={styles.dayM} numberOfLines={1}>{d.short}</Text>
    </View>
  );
}

type CardProps = {
  id: string; title: string; start?: string | null; end?: string | null; place?: string | null; lang: string;
  tag?: string; tagColor?: string; note?: string; onPress: () => void; style?: StyleProp<ViewStyle>; testID?: string;
};

/** Card of an event: large day, title, time and place. */
export function EventCard({ id, title, start, end, place, lang, tag, tagColor, note, onPress, style, testID }: CardProps) {
  const d = start ? dayOf(start, end, lang) : null;
  return (
    <Pressable onPress={onPress} style={[styles.card, { backgroundColor: tintOf(id) }, style]} testID={testID}>
      {d && (
        <View style={styles.head}>
          {d.until && <Text style={[styles.month, { width: "100%" }]}>{t(lang as Lang, "home_until")}</Text>}
          <Text style={styles.number}>{d.number}</Text>
          <Text style={styles.month}>{d.month}</Text>
        </View>
      )}
      <Text style={styles.title} numberOfLines={5}>{title}</Text>
      <Text style={styles.meta} numberOfLines={4}>{[d?.time, place].filter(Boolean).join("\n")}</Text>
      {note ? <Text style={styles.note} numberOfLines={3}>{note}</Text> : null}
      {tag ? <Text style={[styles.tag, { color: tagColor || BLUE }]}>{tag}</Text> : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  day: { width: 64, minHeight: 68, borderRadius: 10, alignItems: "center", justifyContent: "center", paddingVertical: 6, paddingHorizontal: 3 },
  dayN: { fontFamily: titleFont(), fontSize: 26, lineHeight: 31, color: BLUE },
  dayM: { fontFamily: mottoFont(), fontSize: 14, lineHeight: 18, color: BLUE },
  until: { fontFamily: mottoFont(), fontSize: 12, lineHeight: 15, color: BLUE },
  card: { borderRadius: 14, padding: 14 },
  head: { flexDirection: "row", flexWrap: "wrap", alignItems: "baseline", columnGap: 6, borderBottomWidth: 1, borderBottomColor: "#1F569733", paddingBottom: 8 },
  number: { fontFamily: titleFont(), fontSize: 36, lineHeight: 42, color: BLUE },
  month: { fontFamily: mottoFont(), fontSize: 16, lineHeight: 21, color: BLUE },
  title: { fontFamily: titleFont(), fontSize: 19, lineHeight: 24, color: INK, marginTop: 9 },
  meta: { fontFamily: font(400), fontSize: 13, lineHeight: 18, color: colors.onSurfaceTertiary, marginTop: 6 },
  note: { fontFamily: font(400), fontSize: 13, lineHeight: 18, color: INK, marginTop: 6 },
  tag: { fontFamily: font(600), fontSize: 12.5, lineHeight: 17, marginTop: 8 },
});
