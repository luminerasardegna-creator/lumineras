import React from "react";
import { View, Text, StyleSheet, ScrollView, Pressable } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { colors, spacing, font, displayFont, LOGO, BRAND_GREEN } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

export default function MissioneScreen() {
  const router = useRouter();
  const { lang } = useAuth();
  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="missione-screen">
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} testID="missione-back">
          <Ionicons name="chevron-back" size={24} color={colors.onSurface} />
        </Pressable>
      </View>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <Image source={LOGO} style={styles.logo} contentFit="contain" />
        <Text style={styles.aboutTag}>{t(lang, "about_tag")}</Text>
        <Text style={styles.tagline}>{t(lang, "mission_tagline")}</Text>

        <View style={styles.divider} />

        <Text style={styles.missionTitle}>{t(lang, "mission_title")}</Text>
        <Text style={styles.missionText}>{t(lang, "mission_body")}</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#2F4A44" },
  header: { flexDirection: "row", alignItems: "center", paddingHorizontal: spacing.md, paddingVertical: spacing.sm },
  backBtn: { width: 40, height: 40, alignItems: "center", justifyContent: "center", borderRadius: 20 },
  content: { paddingHorizontal: spacing.xl, paddingBottom: spacing.xxxl, alignItems: "center" },
  logo: { width: 150, height: 150, marginTop: spacing.xs },
  aboutTag: { fontFamily: displayFont(), fontSize: 20, letterSpacing: 4, color: BRAND_GREEN, textAlign: "center", marginTop: spacing.xs },
  tagline: { fontFamily: font(400), fontSize: 14, lineHeight: 22, color: colors.onSurfaceTertiary, textAlign: "center", marginTop: spacing.md },
  divider: { width: 60, height: 3, borderRadius: 2, backgroundColor: BRAND_GREEN, marginVertical: spacing.lg },
  missionTitle: { fontFamily: displayFont(), fontSize: 22, color: BRAND_GREEN, letterSpacing: 0.5, textAlign: "center", marginBottom: spacing.md },
  missionText: { fontFamily: font(400), fontSize: 14, lineHeight: 23, color: colors.onSurface, textAlign: "center" },
});
