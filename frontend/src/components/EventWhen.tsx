import React, { useState } from "react";
import { View, Text, StyleSheet, Pressable, TextInput } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors, spacing, radius, font, BRAND_GREEN } from "@/src/theme";
import { t } from "@/src/i18n";
import MonthCalendar from "@/src/components/MonthCalendar";
import { parseTime, When } from "@/src/eventTime";

// "When?" of an event: day from a calendar, exact time (or all day) and an optional last day.
export default function EventWhen({ value, onChange, lang }: { value: When; onChange: (w: When) => void; lang: any }) {
  const [open, setOpen] = useState<"start" | "end" | null>(null);
  const locale = lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT";
  const label = (iso: string) => new Date(`${iso}T12:00:00`).toLocaleDateString(locale, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  const badTime = !value.allDay && value.time.trim() !== "" && !parseTime(value.time);

  const setStart = (date: string) => {
    onChange({ ...value, date, endDate: value.endDate && value.endDate > date ? value.endDate : null });
    setOpen(null);
  };

  return (
    <View style={{ gap: spacing.sm }}>
      <Pressable onPress={() => setOpen(open === "start" ? null : "start")} style={styles.field} testID="when-date">
        <Ionicons name="calendar-outline" size={18} color={BRAND_GREEN} />
        <Text style={styles.text}>{label(value.date)}</Text>
        <Ionicons name={open === "start" ? "chevron-up" : "chevron-down"} size={16} color={colors.muted} />
      </Pressable>
      {open === "start" && <MonthCalendar value={value.date} locale={locale} onChange={setStart} />}

      <View style={styles.row}>
        <View style={[styles.field, { flex: 1 }, value.allDay && { opacity: 0.45 }, badTime && { borderColor: colors.error }]}>
          <Ionicons name="time-outline" size={18} color={BRAND_GREEN} />
          <TextInput
            value={value.allDay ? "" : value.time}
            editable={!value.allDay}
            onChangeText={(time) => onChange({ ...value, time })}
            onBlur={() => { const ok = parseTime(value.time); if (ok) onChange({ ...value, time: ok }); }}
            placeholder={t(lang, "ev_time_ph")}
            placeholderTextColor={colors.muted}
            maxLength={5}
            style={styles.input}
            testID="when-time"
          />
        </View>
        <Pressable onPress={() => onChange({ ...value, allDay: !value.allDay })} style={[styles.pill, value.allDay && styles.pillOn]} testID="when-allday">
          <Text style={[styles.pillText, value.allDay && { color: "#fff" }]}>{t(lang, "tutto_il_giorno")}</Text>
        </Pressable>
      </View>
      {badTime && <Text style={styles.error}>{t(lang, "ev_time_bad")}</Text>}

      {value.endDate ? (
        <View style={styles.field}>
          <Ionicons name="flag-outline" size={18} color={BRAND_GREEN} />
          <Pressable onPress={() => setOpen(open === "end" ? null : "end")} style={{ flex: 1, minWidth: 0 }} testID="when-end">
            <Text style={styles.text}>{t(lang, "ev_until")} {label(value.endDate)}</Text>
          </Pressable>
          <Pressable onPress={() => { onChange({ ...value, endDate: null }); setOpen(null); }} hitSlop={10} testID="when-end-clear">
            <Ionicons name="close-circle" size={20} color={colors.muted} />
          </Pressable>
        </View>
      ) : (
        <Pressable onPress={() => setOpen(open === "end" ? null : "end")} style={styles.addEnd} testID="when-add-end">
          <Ionicons name="add" size={16} color={BRAND_GREEN} />
          <Text style={styles.addEndText}>{t(lang, "ev_add_end")}</Text>
        </Pressable>
      )}
      {open === "end" && (
        <MonthCalendar value={value.endDate || value.date} min={value.date} locale={locale}
          onChange={(d) => { onChange({ ...value, endDate: d > value.date ? d : null }); setOpen(null); }} />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  field: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, minHeight: 48 },
  text: { flex: 1, fontFamily: font(500), fontSize: 15, color: colors.onSurfaceTertiary },
  row: { flexDirection: "row", gap: spacing.sm },
  input: { flex: 1, minWidth: 0, paddingVertical: 10, fontFamily: font(400), fontSize: 16, color: colors.onSurfaceTertiary },
  pill: { justifyContent: "center", paddingHorizontal: spacing.lg, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  pillOn: { backgroundColor: BRAND_GREEN, borderColor: BRAND_GREEN },
  pillText: { fontFamily: font(500), fontSize: 13.5, color: colors.onSurfaceTertiary },
  error: { fontFamily: font(500), fontSize: 12.5, color: colors.error },
  addEnd: { flexDirection: "row", alignItems: "center", gap: 4, alignSelf: "flex-start", paddingVertical: 8 },
  addEndText: { fontFamily: font(500), fontSize: 13.5, color: BRAND_GREEN, textDecorationLine: "underline" },
});
