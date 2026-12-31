import React from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors, font, spacing } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { openOut } from "@/src/open-out";
import { privacyUrl, rulesUrl } from "@/src/site-pages";

/** "I am at least 14 and I accept the rules", with the links to read them. */
export default function RulesBox({ checked, onChange }: { checked: boolean; onChange: (v: boolean) => void }) {
  const { lang } = useAuth();
  return (
    <View style={styles.box}>
      <Pressable onPress={() => onChange(!checked)} style={styles.row} accessibilityRole="checkbox" accessibilityState={{ checked }} testID="rules-check">
        <Ionicons name={checked ? "checkbox" : "square-outline"} size={26} color={colors.brandPrimary} />
        <Text style={styles.text}>{t(lang, "rules_accept")}</Text>
      </Pressable>
      <View style={styles.links}>
        <Pressable onPress={() => openOut(rulesUrl(lang))} hitSlop={8} accessibilityRole="link" testID="rules-link"><Text style={styles.link}>{t(lang, "rules_link")}</Text></Pressable>
        <Pressable onPress={() => openOut(privacyUrl(lang))} hitSlop={8} accessibilityRole="link" testID="privacy-link"><Text style={styles.link}>{t(lang, "privacy_link")}</Text></Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  box: { gap: spacing.sm, marginTop: spacing.sm },
  row: { flexDirection: "row", alignItems: "flex-start", gap: spacing.md, minHeight: 44 },
  text: { flex: 1, fontFamily: font(400), fontSize: 14, lineHeight: 21, color: colors.onSurface },
  links: { flexDirection: "row", flexWrap: "wrap", gap: spacing.xl, paddingLeft: 38 },
  link: { fontFamily: font(500), fontSize: 14, lineHeight: 24, color: colors.brandPrimary, textDecorationLine: "underline" },
});
