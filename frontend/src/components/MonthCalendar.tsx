import React, { useState } from "react";
import { View, Text, StyleSheet, Pressable } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors, spacing, radius, font } from "@/src/theme";

export const isoDay = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

// Small month calendar (weeks start on Monday). value and onChange use "YYYY-MM-DD"; past days are disabled.
export default function MonthCalendar({ value, onChange, locale, min }: { value: string; onChange: (iso: string) => void; locale: string; min?: string }) {
  const start = new Date(`${value}T12:00:00`);
  const [month, setMonth] = useState(() => new Date(start.getFullYear(), start.getMonth(), 1));
  const y = month.getFullYear(), m = month.getMonth();
  const now = new Date();
  const today = isoDay(now);
  const first = min && min > today ? min : today;
  const canPrev = month > new Date(now.getFullYear(), now.getMonth(), 1);
  const lead = (month.getDay() + 6) % 7;
  const cells: (Date | null)[] = [
    ...Array(lead).fill(null),
    ...Array.from({ length: new Date(y, m + 1, 0).getDate() }, (_, i) => new Date(y, m, i + 1)),
  ];
  const weekdays = Array.from({ length: 7 }, (_, i) => new Date(2024, 0, 1 + i).toLocaleDateString(locale, { weekday: "narrow" }));

  return (
    <View style={styles.box} testID="month-calendar">
      <View style={styles.head}>
        <Pressable disabled={!canPrev} onPress={() => setMonth(new Date(y, m - 1, 1))} hitSlop={12} style={{ opacity: canPrev ? 1 : 0.25 }} testID="month-prev">
          <Ionicons name="chevron-back" size={18} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.title}>{month.toLocaleDateString(locale, { month: "long", year: "numeric" })}</Text>
        <Pressable onPress={() => setMonth(new Date(y, m + 1, 1))} hitSlop={12} testID="month-next">
          <Ionicons name="chevron-forward" size={18} color={colors.onSurface} />
        </Pressable>
      </View>
      <View style={styles.grid}>
        {weekdays.map((w, i) => <Text key={`w${i}`} style={[styles.cell, styles.weekday]}>{w}</Text>)}
        {cells.map((d, i) => {
          if (!d) return <View key={`e${i}`} style={styles.cell} />;
          const iso = isoDay(d);
          const past = iso < first;
          const on = iso === value;
          return (
            <Pressable key={iso} disabled={past} onPress={() => onChange(iso)} style={styles.cell} testID={`month-day-${iso}`}>
              <View style={[styles.day, on && styles.dayOn]}>
                <Text style={[styles.dayText, past && { color: colors.borderStrong }, on && { color: "#fff" }]}>{d.getDate()}</Text>
              </View>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  box: { borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, padding: spacing.md, marginTop: spacing.sm, width: "100%", maxWidth: 320, alignSelf: "center" },
  head: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginBottom: spacing.sm },
  title: { fontFamily: font(600), fontSize: 14, color: colors.onSurface, textTransform: "capitalize" },
  grid: { flexDirection: "row", flexWrap: "wrap" },
  cell: { width: `${100 / 7}%`, alignItems: "center", paddingVertical: 2 },
  weekday: { textAlign: "center", fontFamily: font(500), fontSize: 11, color: colors.muted, textTransform: "uppercase" },
  day: { width: 32, height: 32, borderRadius: 16, alignItems: "center", justifyContent: "center" },
  dayOn: { backgroundColor: colors.onSurface },
  dayText: { fontFamily: font(500), fontSize: 13.5, color: colors.onSurfaceTertiary },
});
