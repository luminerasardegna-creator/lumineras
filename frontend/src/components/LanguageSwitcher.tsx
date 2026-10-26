import React, { useState } from "react";
import { View, Text, StyleSheet, Pressable, Modal } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors, spacing, radius, font } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { Lang, t } from "@/src/i18n";

const LANGS: { code: Lang; label: string; flag: string }[] = [
  { code: "it", label: "Italiano", flag: "🇮🇹" },
  { code: "en", label: "English", flag: "🇬🇧" },
  { code: "de", label: "Deutsch", flag: "🇩🇪" },
  { code: "fr", label: "Français", flag: "🇫🇷" },
  { code: "es", label: "Español", flag: "🇪🇸" },
];

export default function LanguageSwitcher() {
  const { lang, setLang } = useAuth();
  const [open, setOpen] = useState(false);

  return (
    <>
      <Pressable onPress={() => setOpen(true)} style={styles.trigger} testID="lang-switcher-btn">
        <Ionicons name="globe-outline" size={16} color={colors.onSurface} />
        <Text style={styles.triggerText}>{lang.toUpperCase()}</Text>
      </Pressable>

      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <Pressable style={styles.backdrop} onPress={() => setOpen(false)} testID="lang-modal-backdrop">
          <Pressable style={styles.sheet} onPress={(e) => e.stopPropagation?.()} testID="lang-modal">
            <View style={styles.handle} />
            <Text style={styles.sheetTitle}>{t(lang, "language")}</Text>
            {LANGS.map((l) => {
              const active = lang === l.code;
              return (
                <Pressable
                  key={l.code}
                  onPress={() => { setLang(l.code); setOpen(false); }}
                  style={[styles.row, active && styles.rowActive]}
                  testID={`lang-option-${l.code}`}
                >
                  <Text style={styles.flag}>{l.flag}</Text>
                  <Text style={[styles.label, active && styles.labelActive]}>{l.label}</Text>
                  {active && <Ionicons name="checkmark-circle" size={20} color={colors.brandPrimary} />}
                </Pressable>
              );
            })}
          </Pressable>
        </Pressable>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  trigger: {
    flexDirection: "row", alignItems: "center", gap: 4,
    height: 38, paddingHorizontal: spacing.md, borderRadius: radius.pill,
    backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border,
  },
  triggerText: { fontFamily: font(500), fontSize: 12, color: colors.onSurface, letterSpacing: 0.5 },
  backdrop: { flex: 1, backgroundColor: "rgba(0,0,0,0.35)", justifyContent: "flex-end" },
  sheet: {
    backgroundColor: colors.surface, borderTopLeftRadius: radius.lg, borderTopRightRadius: radius.lg,
    padding: spacing.lg, paddingBottom: spacing.xxl, gap: spacing.sm,
  },
  handle: { alignSelf: "center", width: 40, height: 4, borderRadius: 2, backgroundColor: colors.border, marginBottom: spacing.md },
  sheetTitle: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1, marginBottom: spacing.sm },
  row: {
    flexDirection: "row", alignItems: "center", gap: spacing.md,
    paddingVertical: spacing.md, paddingHorizontal: spacing.md, borderRadius: radius.md,
    borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary,
  },
  rowActive: { borderColor: colors.brandPrimary, backgroundColor: colors.brandTertiary + "22" },
  flag: { fontSize: 22 },
  label: { flex: 1, fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  labelActive: { color: colors.brandPrimary },
});
