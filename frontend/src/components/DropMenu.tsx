import React, { useRef, useState } from "react";
import { Modal, Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions, type StyleProp, type ViewStyle } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors, font, INK, WINE } from "@/src/theme";

// The drop-down menus of the app. Lumi does not want rows of labels: a button says what it filters, and it opens to show what is inside.
export type Anchor = { x: number; y: number; w: number; h: number };
export type DropItem = { key: string; label: string; on: boolean; n?: number; dot?: string; group?: string };

/** The colours of a section that has its own (Sa Mesa). */
export type DropTone = { main: string; ink: string; soft: string; line: string; font?: (weight?: 400 | 500 | 600) => string; title?: () => string };
const BLUE: DropTone = { main: WINE, ink: INK, soft: "#FCEFF2", line: "#8FA3BD" };

/** Where the touched button is on the screen. */
export const anchorOf = (e: any, done: (a: Anchor) => void) => e.currentTarget.measureInWindow((x: number, y: number, w: number, h: number) => done({ x, y, w, h }));

/** The panel under the button (above it when there is more room). */
export function DropPanel({ anchor, onClose, children, testID }: { anchor: Anchor | null; onClose: () => void; children: React.ReactNode; testID?: string }) {
  const { width, height } = useWindowDimensions();
  const last = useRef<Anchor>({ x: 0, y: 0, w: 0, h: 0 });
  if (anchor) last.current = anchor;
  const a = last.current, below = height - a.y - a.h - 20, above = a.y - 20, down = below >= 300 || below >= above;
  const w = Math.min(width - 28, 420), left = Math.max(14, Math.min(a.x, width - 14 - w));
  return (
    <Modal visible={!!anchor} transparent animationType="fade" onRequestClose={onClose}>
      <Pressable style={[StyleSheet.absoluteFill, styles.back]} onPress={onClose} accessibilityLabel="×" testID={testID ? `${testID}-backdrop` : undefined} />
      <View style={[styles.panel, { left, width: w, maxHeight: Math.min(down ? below : above, 520) }, down ? { top: a.y + a.h + 6 } : { bottom: height - a.y + 6 }]} testID={testID}>
        <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ paddingVertical: 6 }}>{children}</ScrollView>
      </View>
    </Modal>
  );
}

/** One line of the menu. With "multi" more than one can be on, and every line has its box. */
export function DropRow({ item, multi, onPress, testID, tone = BLUE }: { item: DropItem; multi?: boolean; tone?: DropTone; onPress: () => void; testID?: string }) {
  return (
    <Pressable onPress={onPress} style={[styles.row, item.on && !multi && { backgroundColor: tone.soft }]} accessibilityRole={multi ? "checkbox" : "menuitem"} accessibilityState={multi ? { checked: item.on } : { selected: item.on }} testID={testID}>
      {multi ? <Ionicons name={item.on ? "checkbox" : "square-outline"} size={21} color={item.on ? tone.main : tone === BLUE ? "#7C8CA6" : tone.line} /> : null}
      {item.dot ? <View style={[styles.dot, { backgroundColor: item.dot }]} /> : null}
      <Text style={[styles.rowText, { color: tone.ink, fontFamily: (tone.font || font)(item.on ? 600 : 400) }]}>{item.label}</Text>
      {item.n != null ? <Text style={[styles.n, tone.font && { fontFamily: tone.font(400), color: tone.ink }]}>{item.n}</Text> : null}
      {item.on && !multi ? <Ionicons name="checkmark" size={20} color={tone.main} /> : null}
    </Pressable>
  );
}

export const DropTitle = ({ children }: { children: React.ReactNode }) => <Text style={styles.group}>{children}</Text>;

/** The button with its menu. */
export default function DropMenu({ label, items, onPick, multi, lit, style, testID, itemID, tone = BLUE }: {
  label: string; items: DropItem[]; onPick: (key: string) => void; multi?: boolean; lit?: boolean; style?: StyleProp<ViewStyle>; testID: string; itemID?: (key: string) => string; tone?: DropTone;
}) {
  const [anchor, setAnchor] = useState<Anchor | null>(null);
  return (
    <>
      <Pressable onPress={(e) => anchorOf(e, setAnchor)} style={[styles.btn, { borderColor: tone.line }, lit && { backgroundColor: tone.main, borderColor: tone.main }, style]} accessibilityRole="button" accessibilityState={{ expanded: !!anchor }} testID={testID}>
        <Text style={[styles.btnText, { color: lit ? "#FFFFFF" : tone.ink, fontFamily: (tone.font || font)(500) }, tone.title && { fontFamily: tone.title(), fontSize: 22, lineHeight: 27, letterSpacing: 0.3 }]} numberOfLines={1}>{label}</Text>
        <Ionicons name={anchor ? "chevron-up" : "chevron-down"} size={16} color={lit ? "#FFFFFF" : tone.ink} />
      </Pressable>
      <DropPanel anchor={anchor} onClose={() => setAnchor(null)} testID={`${testID}-panel`}>
        {items.map((i, k) => (
          <React.Fragment key={i.key}>
            {i.group && i.group !== items[k - 1]?.group ? <DropTitle>{i.group}</DropTitle> : null}
            <DropRow item={i} multi={multi} tone={tone} onPress={() => { onPick(i.key); if (!multi) setAnchor(null); }} testID={itemID ? itemID(i.key) : `${testID}-${i.key || "all"}`} />
          </React.Fragment>
        ))}
      </DropPanel>
    </>
  );
}

const styles = StyleSheet.create({
  back: { backgroundColor: "rgba(11,37,71,0.28)" },
  panel: { position: "absolute", backgroundColor: "#FFFFFF", borderRadius: 18, overflow: "hidden", boxShadow: "0px 10px 34px rgba(20,58,104,0.28)" },
  row: { flexDirection: "row", alignItems: "center", gap: 11, minHeight: 48, paddingHorizontal: 18, paddingVertical: 8 },
  rowText: { flex: 1, fontFamily: font(400), fontSize: 16, lineHeight: 21, color: INK },
  n: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
  dot: { width: 11, height: 11, borderRadius: 6 },
  group: { fontFamily: font(600), fontSize: 13, lineHeight: 18, color: colors.onSurfaceTertiary, paddingHorizontal: 18, paddingTop: 12, paddingBottom: 4 },
  btn: { minWidth: 0, height: 46, flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8, paddingHorizontal: 16, borderRadius: 23, borderWidth: 1, backgroundColor: "#FFFFFF" },
  btnText: { flexShrink: 1, fontFamily: font(500), fontSize: 15, lineHeight: 20, color: INK },
});
